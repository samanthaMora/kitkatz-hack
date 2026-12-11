"""Pedido en grupo: cada quien elige lo suyo y paga su parte con CoDi; la tienda recibe UN solo pedido pagado.

Modelo en DynamoDB:
  pk=GROUP#{gid} sk=META        el grupo: tienda, título, quién organiza, dirección, estado
  pk=GROUP#{gid} sk=M#{mid}     una persona: nombre, lo que pidió, monto, estado de su cobro
  pk=SHOP#{shop} sk=GRP#{gid}   índice para el panel de la tienda

El link del grupo es público para quien lo recibe (así se comparte en WhatsApp). Quien organiza tiene una
llave aparte (solo se guarda su hash) para cerrar el pedido; cada persona tiene la suya para su cobro.
"""
import hashlib
import logging
import re
import secrets as pysecrets
import time
from decimal import Decimal

from . import db, directory, payments, pey, shopify

log = logging.getLogger()

KIND_GROUP = "group"
OPEN, CLOSED = "OPEN", "CLOSED"
PENDING, PAID = payments.PENDING, payments.PAID

PUSH_TTL = 6 * 60          # mínimo que acepta CoDi: el cobro vence solo a los 6 minutos
QR_TTL = 10 * 60
MAX_MEMBERS = 40
MAX_LINES = 15
MAX_QTY = 20
CATALOG_TTL = 120
GROUP_TTL_DAYS = 60
MAX_PUSH_PER_PHONE_PER_HOUR = 10

# Códigos de estado de Shopify para México.
STATES = {
    "AGS": "Aguascalientes", "BC": "Baja California", "BCS": "Baja California Sur", "CAMP": "Campeche",
    "CHIS": "Chiapas", "CHIH": "Chihuahua", "DF": "Ciudad de México", "COAH": "Coahuila", "COL": "Colima",
    "DGO": "Durango", "GTO": "Guanajuato", "GRO": "Guerrero", "HGO": "Hidalgo", "JAL": "Jalisco",
    "MEX": "Estado de México", "MICH": "Michoacán", "MOR": "Morelos", "NAY": "Nayarit", "NL": "Nuevo León",
    "OAX": "Oaxaca", "PUE": "Puebla", "QRO": "Querétaro", "Q ROO": "Quintana Roo", "SLP": "San Luis Potosí",
    "SIN": "Sinaloa", "SON": "Sonora", "TAB": "Tabasco", "TAMPS": "Tamaulipas", "TLAX": "Tlaxcala",
    "VER": "Veracruz", "YUC": "Yucatán", "ZAC": "Zacatecas",
}
GID_RE = re.compile(r"^[A-Za-z0-9_-]{8,20}$")


class GroupError(Exception):
    def __init__(self, status: int, message: str, code: str = "bad_request"):
        super().__init__(message)
        self.status, self.message, self.code = status, message, code


def _hash(key: str) -> str:
    return hashlib.sha256((key or "").encode()).hexdigest()


def _clean(value, limit: int) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _pk(gid: str) -> str:
    return f"GROUP#{gid}"


def normalize_shop(value: str) -> str:
    value = (value or "").strip().lower()
    if value and "." not in value:
        value += ".myshopify.com"
    return shopify.valid_shop(value)


# --- Catálogo (cacheado: la página del grupo lo pide seguido) -----------------------

def catalog(shop: str) -> list[dict]:
    now = int(time.time())
    cached = db.get(f"CATALOG#{shop}", "META")
    if cached and now - int(cached.get("at") or 0) < CATALOG_TTL:
        return cached.get("products") or []
    products = []
    for p in shopify.all_products(shop):
        variants = [
            {"id": v["variant_id"], "title": "" if v["title"] == "Default Title" else v["title"],
             "price": str(v["price"])}
            for v in p["variants"] if v["available"]
        ]
        if variants:
            products.append({"id": p["product_id"], "title": p["title"], "image": p.get("image") or "",
                             "type": p.get("type") or "", "description": (p.get("description") or "")[:160],
                             "variants": variants})
    products.sort(key=lambda p: (p["type"].lower() or "~", p["title"].lower()))  # por pasillo; sin pasillo, al final
    db.put({"pk": f"CATALOG#{shop}", "sk": "META", "at": now, "products": products, "ttl": now + 3600})
    return products


def _price_lines(shop: str, lines: list) -> tuple[list[dict], Decimal]:
    """Valida lo que eligió la persona contra el catálogo real: el precio nunca viene del navegador."""
    by_variant = {}
    for p in catalog(shop):
        for v in p["variants"]:
            by_variant[v["id"]] = (p, v)
    out, total = [], Decimal("0")
    merged: dict[str, int] = {}
    for line in (lines or [])[:MAX_LINES]:
        vid = str((line or {}).get("variant_id") or "")
        try:
            qty = int((line or {}).get("qty") or 0)
        except (TypeError, ValueError):
            qty = 0
        if vid in by_variant and 0 < qty <= MAX_QTY:
            merged[vid] = min(MAX_QTY, merged.get(vid, 0) + qty)
    for vid, qty in merged.items():
        p, v = by_variant[vid]
        price = Decimal(v["price"])
        out.append({"variant_id": vid, "qty": qty, "title": p["title"], "variant": v["title"],
                    "price": str(price), "image": p.get("image") or ""})
        total += price * qty
    if not out:
        raise GroupError(400, "Elige al menos un producto", "empty")
    return out, total.quantize(Decimal("0.01"))


def _line_text(line: dict) -> str:
    return f"{line['qty']} × {line['title']}" + (f" ({line['variant']})" if line.get("variant") else "")


# --- Crear y leer ------------------------------------------------------------------

def clean_address(addr: dict | None) -> dict:
    addr = addr if isinstance(addr, dict) else {}  # un texto suelto se rechaza con 400, no con un error interno
    address = {
        "address1": _clean(addr.get("address1"), 120),
        "address2": _clean(addr.get("address2"), 120),
        "city": _clean(addr.get("city"), 60),
        "province": _clean(addr.get("province"), 6).upper(),
        "zip": re.sub(r"\D", "", str(addr.get("zip") or ""))[:5],
    }
    if not (address["address1"] and address["city"] and len(address["zip"]) == 5):
        raise GroupError(400, "Completa la dirección de entrega: calle y número, ciudad y código postal", "address")
    if address["province"] not in STATES:
        address["province"] = ""
    return address


def address_text(a: dict) -> str:
    return ", ".join(x for x in [a.get("address1"), a.get("address2"), a.get("city"),
                                 STATES.get(a.get("province"), ""), a.get("zip")] if x)


def require_codi(shop: str) -> None:
    api_key, secret = payments.pey_credentials(shop)
    if not (api_key and secret):
        raise GroupError(409, "Esta tienda todavía no activa sus cobros CoDi", "not_ready")


def create_raw(shop: str, title: str, organizer: str, address: dict, **extra) -> tuple[str, str]:
    gid = pysecrets.token_urlsafe(8)
    admin_key = pysecrets.token_urlsafe(18)
    now = int(time.time())
    ttl = now + GROUP_TTL_DAYS * 86400
    db.put({
        "pk": _pk(gid), "sk": "META", "gid": gid, "shop": shop, "title": title, "organizer": organizer,
        "address": address, "admin_hash": _hash(admin_key), "status": OPEN, "created_at": now, "ttl": ttl, **extra,
    })
    db.put({"pk": f"SHOP#{shop}", "sk": f"GRP#{gid}", "gid": gid, "title": title, "organizer": organizer,
            "created_at": now, "status": OPEN, "paid_count": 0, "paid_total": Decimal("0"), "ttl": ttl})
    return gid, admin_key


def create(shop: str, body: dict) -> tuple[str, str]:
    title = _clean(body.get("title"), 60) or "Pedido en grupo"
    organizer = _clean(body.get("organizer"), 40)
    if not organizer:
        raise GroupError(400, "Escribe tu nombre", "missing_name")
    address = clean_address(body.get("address"))
    require_codi(shop)
    return create_raw(shop, title, organizer, address)


def add_member(group: dict, mid: str, name: str, key_hash: str, lines: list[dict], amount: Decimal,
               phone: str = "") -> dict:
    """Agrega a una persona con su parte ya calculada (lo usa la lista del súper de la casa)."""
    member = {
        "pk": _pk(group["gid"]), "sk": f"M#{mid}", "mid": mid, "name": name, "key_hash": key_hash,
        "lines": lines, "amount": str(amount), "status": PENDING, "created_at": int(time.time()),
        "phone": phone, "phone_masked": payments.mask_phone(phone) if phone else "", "ttl": group["ttl"],
    }
    db.put(member)
    return member


def load(gid: str) -> dict:
    if not GID_RE.match(gid or ""):
        raise GroupError(404, "Este pedido en grupo no existe", "not_found")
    group = db.get(_pk(gid), "META")
    if not group:
        raise GroupError(404, "Este pedido en grupo no existe", "not_found")
    return group


def members(gid: str) -> list[dict]:
    items = db.query_prefix(_pk(gid), "M#", limit=MAX_MEMBERS + 5)
    items.sort(key=lambda m: int(m.get("created_at") or 0))
    return items


def is_admin(group: dict, key: str) -> bool:
    return bool(key) and pysecrets.compare_digest(group.get("admin_hash", ""), _hash(key))


def member_for(gid: str, mid: str, key: str) -> dict | None:
    if not (mid and key) or not re.match(r"^[A-Za-z0-9_-]{6,20}$", mid):
        return None
    m = db.get(_pk(gid), f"M#{mid}")
    if m and pysecrets.compare_digest(m.get("key_hash", ""), _hash(key)):
        return m
    return None


def _active_charge_left(m: dict, now: int) -> int:
    """Segundos que le quedan al cobro vigente de una persona que aún no paga (0 si ya venció)."""
    if m.get("status") == PAID:
        return 0
    left = max(int(m.get("push_sent_at") or 0) + PUSH_TTL, int(m.get("qr_created_at") or 0) + QR_TTL) - now
    return max(0, left)


def view(group: dict, me: dict | None = None, admin: bool = False) -> dict:
    now = int(time.time())
    people = []
    paid_total = Decimal("0")
    for m in members(group["gid"]):
        paid = m.get("status") == PAID
        if paid and not m.get("late"):
            paid_total += Decimal(m["amount"])
        left = _active_charge_left(m, now)
        people.append({
            "id": m["mid"], "name": m["name"], "amount": m["amount"],
            "items": [_line_text(li) for li in m.get("lines") or []],
            "status": "PAID" if paid else ("WAITING" if left else "EXPIRED"),
            "late": bool(m.get("late")), "in_order": bool(m.get("in_order")),
            "me": bool(me and me["mid"] == m["mid"]),
        })
    out = {
        "id": group["gid"], "title": group["title"], "organizer": group["organizer"],
        "shop_name": directory.shop_name(group["shop"]),
        "status": group["status"], "city": group["address"].get("city"),
        "order_name": group.get("order_name"), "closed_at": group.get("closed_at"),
        "mode": group.get("mode"), "total": group.get("total"),
        "members": people, "paid_count": sum(1 for p in people if p["status"] == "PAID" and not p["late"]),
        "paid_total": str(paid_total), "admin": admin,
    }
    if admin:
        out["address"] = address_text(group["address"])
    if me:
        out["me"] = {
            "id": me["mid"], "name": me["name"], "amount": me["amount"], "status": me.get("status"),
            "lines": me.get("lines") or [], "phone": me.get("phone_masked"),
            "seconds_left": _active_charge_left(me, now),
            "qr_string": me.get("qr_string") if me.get("status") != PAID and
            now - int(me.get("qr_created_at") or 0) < QR_TTL else None,
        }
    return out


# --- Unirse y cobrar ------------------------------------------------------------------

def join(group: dict, body: dict) -> tuple[dict, str]:
    if group["status"] != OPEN:
        raise GroupError(409, "Este pedido ya se cerró", "closed")
    name = _clean(body.get("name"), 30)
    if not name:
        raise GroupError(400, "Escribe tu nombre", "missing_name")
    phone = payments.normalize_mx_phone(body.get("phone") or "")
    if not phone:
        raise GroupError(400, "Tu celular debe tener 10 dígitos", "invalid_phone")
    if db.increment(f"RATE#groupjoin#{group['gid']}", "RATE", 86400 * 30) > MAX_MEMBERS:
        raise GroupError(409, "Este pedido ya está lleno", "full")
    lines, amount = _price_lines(group["shop"], body.get("lines"))
    mid = pysecrets.token_urlsafe(6)
    key = pysecrets.token_urlsafe(16)
    member = {
        "pk": _pk(group["gid"]), "sk": f"M#{mid}", "mid": mid, "name": name, "key_hash": _hash(key),
        "lines": lines, "amount": str(amount), "status": PENDING, "created_at": int(time.time()),
        "phone": phone, "phone_masked": payments.mask_phone(phone), "ttl": group["ttl"],
    }
    db.put(member)
    return member, key


def _metadata(group: dict, member: dict) -> dict:
    return {"shop": group["shop"], "kind": KIND_GROUP, "ref": f"{group['gid']}~{member['mid']}",
            "channel": "grupo"}


def charge(group: dict, member: dict, phone: str = "") -> dict:
    """Manda la solicitud de cobro CoDi de su parte a la app bancaria de la persona."""
    if member.get("status") == PAID:
        return member
    if group["status"] != OPEN:
        raise GroupError(409, "Este pedido ya se cerró", "closed")
    phone = payments.normalize_mx_phone(phone) or member.get("phone", "")
    if not phone:
        raise GroupError(400, "Tu celular debe tener 10 dígitos", "invalid_phone")
    hour = time.strftime("%Y%m%d%H")
    if db.increment(f"RATE#push#{phone}#{hour}", "RATE", 7200) > MAX_PUSH_PER_PHONE_PER_HOUR or \
            db.increment(f"RATE#grouppush#{group['gid']}#{hour}", "RATE", 7200) > 60:
        raise GroupError(429, "Se mandaron demasiados cobros. Usa el QR o intenta en unos minutos.", "rate_limited")
    api_key, _ = payments.pey_credentials(group["shop"])
    try:
        resp = pey.create_push(api_key, float(Decimal(member["amount"])), phone=phone,
                               concept=f"Tu parte: {group['title']}", num_ref=pey.num_ref_from(member["created_at"]),
                               metadata=_metadata(group, member), expiration=PUSH_TTL)
    except pey.PeyError as exc:
        raise GroupError(502, f"No se pudo mandar el cobro: {exc.message}", "pey_error") from exc
    now = int(time.time())
    values = {"push_tx_ids": list(member.get("push_tx_ids") or []) + [resp.get("transactionId")],
              "push_sent_at": now, "phone": phone, "phone_masked": payments.mask_phone(phone)}
    db.update(member["pk"], member["sk"], values)
    member.update(values)
    return member


def qr(group: dict, member: dict) -> dict:
    """QR CoDi de su parte, para quien abrió el link en la computadora."""
    if member.get("status") == PAID or group["status"] != OPEN:
        return member
    now = int(time.time())
    if member.get("qr_string") and now - int(member.get("qr_created_at") or 0) < QR_TTL - 60:
        return member
    api_key, _ = payments.pey_credentials(group["shop"])
    try:
        resp = pey.create_qr(api_key, float(Decimal(member["amount"])), f"Tu parte: {group['title']}",
                             num_ref=pey.num_ref_from(member["created_at"]), metadata=_metadata(group, member),
                             expiration=QR_TTL)
    except pey.PeyError as exc:
        raise GroupError(502, f"No se pudo generar el QR: {exc.message}", "pey_error") from exc
    values = {"qr_ids": list(member.get("qr_ids") or []) + [resp["id"]], "qr_string": resp["qrString"],
              "qr_created_at": now}
    db.update(member["pk"], member["sk"], values)
    member.update(values)
    return member


# --- Confirmación del pago ------------------------------------------------------------

def handle_payment(shop: str, payload: dict) -> dict | None:
    """Webhook de pey (o conciliación): la parte de una persona quedó pagada. Idempotente."""
    meta = payments.our_metadata(payload)
    gid, _, mid = str(meta.get("ref") or "").partition("~")
    if meta.get("shop") != shop or meta.get("kind") != KIND_GROUP or not (gid and mid):
        return None
    group = db.get(_pk(gid), "META")
    member = db.get(_pk(gid), f"M#{mid}")
    if not group or not member or group.get("shop") != shop:
        log.warning("Pago de grupo desconocido: %s", meta.get("ref"))
        return None
    if member.get("status") == PAID:
        return member
    paid_amount = Decimal(str(payload.get("amount", "0")))
    if paid_amount + Decimal("0.01") < Decimal(member["amount"]):
        log.warning("Pago incompleto en grupo %s: %s de %s", gid, paid_amount, member["amount"])
        return member
    now = int(time.time())
    late = group.get("status") != OPEN
    won = db.update(member["pk"], member["sk"], {
        "status": PAID, "paid_at": now, "paid_amount": str(paid_amount), "late": late, "phone": "",
        "pey_transaction_id": payload.get("transactionId", ""),
        "seconds_to_pay": now - int(member.get("push_sent_at") or member.get("qr_created_at") or now),
    }, condition="#k0 <> :paid", condition_values={":paid": PAID})
    if not won:
        return None
    member.update({"status": PAID, "paid_at": now, "late": late})
    if late:
        # Pagó después de que se cerró el pedido: la tienda lo ve en su panel para devolverle el dinero.
        log.warning("Pago tardío en el grupo %s (%s): requiere devolución", gid, member["name"])
        db.update(f"SHOP#{shop}", f"GRP#{gid}", {"late_payments": True})
        if group.get("casa"):
            from . import casa
            casa.post(group["casa"], "notice", f"⚠️ Llegó un pago de {member['name']} cuando el pedido ya estaba "
                                               f"cerrado o cancelado. La tienda se lo va a devolver.")
        return member
    amount = Decimal(member["amount"])
    db.add_counters(f"SHOP#{shop}", f"GRP#{gid}", {"paid_count": 1, "paid_total": amount})
    db.update(f"SHOP#{shop}", f"GRP#{gid}", {"last_paid_at": now})
    db.add_counters(f"SHOP#{shop}", "STATS", {"paid_count": 1, "paid_total": amount,
                                              "fees_saved": payments.card_fee(amount), "channel_grupo": 1})
    if group.get("casa"):
        from . import casa  # import tardío: casa usa este módulo
        casa.on_paid(group, member)
    return member


RECONCILE_EVERY = 6


def reconcile(group: dict, member: dict) -> dict:
    """Red de seguridad si el webhook de pey se pierde."""
    now = int(time.time())
    if member.get("status") == PAID or now - int(member.get("reconciled_at") or 0) < RECONCILE_EVERY:
        return member
    if not (member.get("push_tx_ids") or member.get("qr_ids")):
        return member
    if now - max(int(member.get("push_sent_at") or 0), int(member.get("qr_created_at") or 0)) > 3600:
        return member
    db.update(member["pk"], member["sk"], {"reconciled_at": now})
    member["reconciled_at"] = now
    api_key, _ = payments.pey_credentials(group["shop"])
    paid = []
    try:
        for qr_id in member.get("qr_ids") or []:
            paid += [t for t in pey.list_qr_payments(api_key, qr_id) if t.get("status") == "PAID"]
        for tx_id in member.get("push_tx_ids") or []:
            if tx_id and pey.get_transaction(api_key, tx_id).get("status") == "PAID":
                paid.append({"amount": member["amount"]})
    except pey.PeyError as exc:
        log.warning("No se pudo conciliar el grupo %s: %s", group["gid"], exc)
        return member
    if not paid:
        return member
    total = sum(Decimal(str(t.get("amount") or 0)) for t in paid)
    handle_payment(group["shop"], {"amount": str(total), "metadata": {
        "shop": group["shop"], "kind": KIND_GROUP, "ref": f"{group['gid']}~{member['mid']}"}})
    return db.get(member["pk"], member["sk"]) or member


# --- Cerrar: un solo pedido pagado en Shopify ----------------------------------------------

def close(group: dict) -> dict:
    if group["status"] == CLOSED:
        return group
    people = [reconcile(group, m) for m in members(group["gid"])]
    now = int(time.time())
    waiting = [m for m in people if m.get("status") != PAID and _active_charge_left(m, now)]
    if waiting:
        secs = max(_active_charge_left(m, now) for m in waiting)
        names = ", ".join(m["name"] for m in waiting[:3])
        raise GroupError(409, f"{names} tiene un cobro activo. Espera a que pague o a que venza "
                              f"(máximo {secs // 60 + 1} min).", "charge_active")
    paid = [m for m in people if m.get("status") == PAID]
    if not paid:
        raise GroupError(400, "Nadie ha pagado todavía", "nobody_paid")
    if group.get("all_or_nothing") and len(paid) < len(people):
        raise GroupError(409, "Falta que paguen todos para mandar el pedido", "not_all_paid")
    lock = f"group-close-{group['gid']}"
    if not db.acquire_lock(lock, seconds=60, wait=10):
        raise GroupError(409, "Ya se está cerrando el pedido", "busy")
    try:
        group = db.get(group["pk"], "META") or group
        if group["status"] == CLOSED:
            return group
        draft_gid = group.get("draft_gid")
        if not draft_gid:
            draft_input = _draft_input(group, paid)
            try:
                draft = shopify.create_draft_order(group["shop"], draft_input)
            except shopify.ShopifyGraphQLError:
                # Si Shopify rechaza la dirección, el pedido sale igual y la dirección queda en la nota.
                log.warning("Shopify rechazó la dirección del grupo %s; va en la nota", group["gid"])
                draft_input.pop("shippingAddress", None)
                draft = shopify.create_draft_order(group["shop"], draft_input)
            draft_gid = draft["id"]
            db.update(group["pk"], "META", {"draft_gid": draft_gid})
        order = shopify.complete_draft_order(group["shop"], draft_gid)
        total = sum(Decimal(m["amount"]) for m in paid)
        now = int(time.time())
        values = {"status": CLOSED, "closed_at": now, "order_gid": order["id"], "order_name": order["name"],
                  "paid_total": str(total)}
        db.update(group["pk"], "META", values)
        db.update(f"SHOP#{group['shop']}", f"GRP#{group['gid']}", {
            "status": CLOSED, "order_name": order["name"], "closed_at": now})
        for m in paid:
            db.update(m["pk"], m["sk"], {"in_order": True})
        try:
            shopify.add_tags(group["shop"], order["id"], ["pedido-en-grupo", "codi"])
        except Exception:  # noqa: BLE001
            log.warning("No se pudo etiquetar el pedido del grupo %s", group["gid"])
        group.update(values)
        if group.get("casa"):
            from . import casa
            casa.on_closed(group, paid)
        return group
    finally:
        db.release_lock(lock)


def all_paid(group: dict) -> bool:
    people = members(group["gid"])
    return bool(people) and all(m.get("status") == PAID for m in people)


def _draft_input(group: dict, paid: list[dict]) -> dict:
    a = group["address"]
    first, _, last = group["organizer"].partition(" ")
    lines, note = [], [f"Pedido en grupo «{group['title']}», organizado por {group['organizer']}.",
                       f"Enviar a: {address_text(a)}", "Cada persona pagó su parte con CoDi:"]
    for li in group.get("order_lines") or []:
        # Pedido completo (lista del súper): las partes pueden no coincidir con productos (pago parejo).
        line = {"variantId": li["variant_id"], "quantity": int(li["qty"])}
        if li.get("for"):
            line["customAttributes"] = [{"key": "Para", "value": li["for"]}]
        lines.append(line)
    for m in paid:
        if not group.get("order_lines"):
            for li in m.get("lines") or []:
                lines.append({"variantId": li["variant_id"], "quantity": int(li["qty"]),
                              "customAttributes": [{"key": "Para", "value": m["name"]}]})
        detail = ", ".join(_line_text(li) for li in m.get("lines") or [])
        note.append(f"• {m['name']}: {detail + ' ' if detail else ''}(${Decimal(m['amount']):,.2f})")
    address = {"firstName": first, "lastName": last or "-", "address1": a["address1"],
               "address2": a.get("address2") or "", "city": a["city"], "zip": a["zip"], "countryCode": "MX"}
    if a.get("province"):
        address["provinceCode"] = a["province"]
    return {"lineItems": lines, "note": "\n".join(note), "shippingAddress": address,
            "tags": ["pedido-en-grupo", "codi"] + (["lista-del-super"] if group.get("casa") else [])}


def recent(shop: str, limit: int = 20) -> list[dict]:
    items = db.query_prefix(f"SHOP#{shop}", "GRP#", limit=200)
    items.sort(key=lambda g: int(g.get("created_at") or 0), reverse=True)
    return [{k: g.get(k) for k in ("gid", "title", "organizer", "created_at", "status", "paid_count",
                                    "paid_total", "order_name", "closed_at", "late_payments")}
            for g in items[:limit]]
