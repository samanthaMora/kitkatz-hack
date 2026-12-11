"""La lista del súper de la casa: una lista compartida que se arma platicando con un asistente de IA.

Quienes viven juntos comparten un link. Cualquiera le dice al asistente qué falta (o lo agrega a mano), y cuando
quieren pedir, el total se paga con CoDi: uno paga todo, parejo entre todos o cada quien lo suyo.

Modelo en DynamoDB (pk=CASA#{cid}):
  META            la casa: tienda, nombre, dirección, ronda de pago vigente, "lo de siempre"
  P#{pid}         persona: nombre, celular para sus cobros, hash de su llave
  I#{pid}#{var}   producto en la lista (quién lo pidió, cuántos y de qué tienda)
  C#{ts}          mensaje del chat compartido (persona, asistente o aviso)
  IMG#{ts}        foto de una lista escrita a mano (se borra sola en 24 h)

Varias tiendas: la casa tiene una tienda activa (META.shop) que cualquiera puede cambiar. Cada tienda guarda su
propia lista y recibe su propio pedido.

El cobro reutiliza el motor de pedidos en grupo (groups.py): una "ronda" es un grupo con las partes ya calculadas.
"""
import logging
import re
import secrets as pysecrets
import time
from decimal import Decimal

from boto3.dynamodb.conditions import Key

from . import db, directory, groups, payments, shopify

log = logging.getLogger()

CASA_TTL_DAYS = 180
MAX_PEOPLE = 12
MAX_QTY = 30
MAX_LIST_ITEMS = 80
CID_RE = re.compile(r"^[A-Za-z0-9_-]{8,20}$")
MODES = {"uno": "una persona paga todo", "parejo": "parejo entre todos", "cada_quien": "cada quien lo suyo"}

CasaError = groups.GroupError


def _pk(cid: str) -> str:
    return f"CASA#{cid}"


def _vnum(variant_id: str) -> str:
    return shopify.numeric_id(variant_id)


def _money(amount) -> str:
    return f"${Decimal(str(amount)):,.2f}"


# --- Tiendas registradas -----------------------------------------------------------------

STORES_TTL = 60


ID_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # sin 0/o, 1/i/l: el link se puede dictar


def short_id(length: int = 8) -> str:
    return "".join(pysecrets.choice(ID_ALPHABET) for _ in range(length))


def handle(shop: str) -> str:
    return shop.removesuffix(".myshopify.com")


def stores() -> list[dict]:
    """Tiendas que instalaron Cobrito y ya cobran con CoDi (cacheado: la app lo consulta en cada polling)."""
    now = int(time.time())
    cached = db.get("DIRCACHE", "META")
    if cached and now - int(cached.get("at") or 0) < STORES_TTL:
        return cached.get("stores") or []
    out = [{"shop": e["tienda"], "id": e.get("slug") or handle(e["tienda"]), "name": e["nombre"],
            "description": e.get("descripcion") or "", "kind": e.get("tipo") or "super"} for e in directory.listed_shops()]
    out.sort(key=lambda e: e["name"].lower())
    db.put({"pk": "DIRCACHE", "sk": "META", "at": now, "stores": out, "ttl": now + 3600})
    return out


def _item_shop(casa: dict, item: dict) -> str:
    return item.get("shop") or casa.get("home_shop") or casa["shop"]


def switch_shop(casa: dict, person: dict, target: str) -> dict:
    """Cambia la tienda activa de la casa. La lista de cada tienda se conserva."""
    target = str(target or "").strip().lower()
    store = next((e for e in stores() if target in (e["id"], e["shop"], handle(e["shop"]))), None)
    if not store:
        raise CasaError(404, "Esa tienda no está registrada", "store_not_found")
    if store["shop"] == casa["shop"]:
        return store
    _require_no_round(casa)
    values = {"shop": store["shop"], "home_shop": casa.get("home_shop") or casa["shop"]}
    db.update(casa["pk"], "META", values)
    casa.update(values)
    db.put({"pk": f"SHOP#{store['shop']}", "sk": f"CASA#{casa['cid']}", "cid": casa["cid"], "name": casa["name"],
            "created_at": int(time.time()), "ttl": casa["ttl"]})
    post(casa["cid"], "notice", f"🏪 {person['name']} cambió de tienda: ahora la lista es de {store['name']}")
    return store


WELCOME = {
    "super": "¡Hola! 👋 Soy el asistente del súper de «{name}». Díganme qué falta "
             "(\"se acabó la leche\", \"agrega huevos y tortillas\") o mándenme foto de la lista, "
             "y yo lo voy apuntando. Cuando quieran, lo pedimos y cada quien paga su parte con CoDi.",
    "cafe": "¡Hola! 👋 Soy el asistente de pedidos de «{name}». Díganme qué se les antoja "
            "(\"un capuchino y una concha\", \"lo mismo que Ana\") y yo lo voy apuntando. "
            "Cuando quieran, lo pedimos y cada quien paga su parte con CoDi.",
}


# --- Casa y personas -------------------------------------------------------------------

def create(shop: str, body: dict) -> tuple[str, str]:
    name = groups._clean(body.get("name"), 40) or "Mi casa"
    address = groups.clean_address(body.get("address"))
    groups.require_codi(shop)
    now = int(time.time())
    for _ in range(5):  # el id es corto: si ya existe, se intenta con otro en vez de pisar una casa
        cid = short_id()
        casa = {"pk": _pk(cid), "sk": "META", "cid": cid, "shop": shop, "name": name, "address": address,
                "created_at": now, "ttl": now + CASA_TTL_DAYS * 86400}
        if db.put(casa, condition="attribute_not_exists(pk)"):
            break
    else:
        raise CasaError(503, "No se pudo crear la casa, intenta de nuevo", "busy")
    db.put({"pk": f"SHOP#{shop}", "sk": f"CASA#{cid}", "cid": cid, "name": name, "created_at": now,
            "ttl": casa["ttl"]})
    _, key = join(casa, body.get("person"), body.get("phone"))
    post(cid, "assistant", WELCOME[directory.kind(shop)].format(name=name))
    return cid, key


def load(cid: str) -> dict:
    casa = db.get(_pk(cid), "META") if CID_RE.match(cid or "") else None
    if not casa:
        raise CasaError(404, "Esta casa no existe", "not_found")
    return casa


def people(cid: str) -> list[dict]:
    items = db.query_prefix(_pk(cid), "P#", limit=MAX_PEOPLE + 5)
    items.sort(key=lambda p: int(p.get("joined_at") or 0))
    return items


def person_for(cid: str, pid: str, key: str) -> dict | None:
    if not (pid and key) or not re.match(r"^[A-Za-z0-9_-]{6,20}$", pid):
        return None
    p = db.get(_pk(cid), f"P#{pid}")
    if p and pysecrets.compare_digest(p.get("key_hash", ""), groups._hash(key)):
        return p
    return None


def join(casa: dict, name, phone) -> tuple[dict, str]:
    name = groups._clean(name, 30)
    if not name:
        raise CasaError(400, "Escribe tu nombre", "missing_name")
    phone10 = payments.normalize_mx_phone(phone or "")
    if phone and not phone10:
        raise CasaError(400, "Tu celular debe tener 10 dígitos", "invalid_phone")
    current = people(casa["cid"])
    if len(current) >= MAX_PEOPLE:
        raise CasaError(409, "Esta casa ya está llena", "full")
    pid = pysecrets.token_urlsafe(6)
    key = pysecrets.token_urlsafe(16)
    person = {"pk": _pk(casa["cid"]), "sk": f"P#{pid}", "pid": pid, "name": name, "key_hash": groups._hash(key),
              "phone": phone10, "phone_masked": payments.mask_phone(phone10) if phone10 else "",
              "joined_at": time.time_ns() // 1000, "ttl": casa["ttl"]}
    db.put(person)
    if current:
        post(casa["cid"], "notice", f"👋 {name} se unió a la casa")
    return person, f"{pid}.{key}"


def set_phone(person: dict, phone) -> dict:
    phone10 = payments.normalize_mx_phone(phone or "")
    if not phone10:
        raise CasaError(400, "Tu celular debe tener 10 dígitos", "invalid_phone")
    values = {"phone": phone10, "phone_masked": payments.mask_phone(phone10)}
    db.update(person["pk"], person["sk"], values)
    person.update(values)
    return person


# --- Chat compartido ---------------------------------------------------------------------

def post(cid: str, role: str, text: str, person: dict | None = None, image: str = "") -> int:
    """role: user (una persona), assistant (la IA) o notice (avisos: pagos, quién se unió)."""
    ts = time.time_ns() // 1000
    item = {"pk": _pk(cid), "sk": f"C#{ts:020d}", "ts": ts, "role": role, "text": text[:4000],
            "ttl": int(time.time()) + CASA_TTL_DAYS * 86400}
    if person:
        item.update({"pid": person["pid"], "name": person["name"]})
    if image:
        item["image"] = image
    db.put(item)
    return ts


def timeline(cid: str, after: int = 0, limit: int = 200) -> list[dict]:
    resp = db.table().query(
        KeyConditionExpression=Key("pk").eq(_pk(cid)) & Key("sk").between(f"C#{after + 1:020d}", "C#~"),
        Limit=limit, ScanIndexForward=True) if after else db.table().query(
        KeyConditionExpression=Key("pk").eq(_pk(cid)) & Key("sk").begins_with("C#"),
        Limit=limit, ScanIndexForward=False)
    items = resp.get("Items", [])
    items.sort(key=lambda m: int(m["ts"]))
    return items


def message_view(m: dict) -> dict:
    return {"ts": int(m["ts"]), "role": m["role"], "text": m.get("text", ""), "pid": m.get("pid"),
            "name": m.get("name"), "image": bool(m.get("image"))}


# --- La lista --------------------------------------------------------------------------

def _catalog_index(shop: str) -> dict:
    index = {}
    for p in groups.catalog(shop):
        for v in p["variants"]:
            index[v["id"]] = {"variant_id": v["id"], "num": _vnum(v["id"]), "title": p["title"],
                              "variant": v["title"], "price": v["price"], "image": p.get("image") or ""}
    return index


def resolve_variant(shop: str, ref: str) -> dict | None:
    """Acepta el gid completo o solo su número (así lo ve el asistente)."""
    ref = str(ref or "").strip()
    for v in _catalog_index(shop).values():
        if ref in (v["variant_id"], v["num"]):
            return v
    return None


def _require_no_round(casa: dict) -> None:
    if current_round(casa):
        raise CasaError(409, "Hay un pedido pagándose: la lista no se puede cambiar hasta que termine o se cancele",
                        "round_open")


def raw_items(cid: str) -> list[dict]:
    return db.query_prefix(_pk(cid), "I#", limit=MAX_LIST_ITEMS * 2)


def add_item(casa: dict, person: dict, variant_ref: str, qty: int) -> dict | None:
    """Suma (o resta, con qty negativo) un producto a la lista a nombre de una persona."""
    variant = resolve_variant(casa["shop"], variant_ref)
    if not variant or not qty:
        return None
    _require_no_round(casa)
    sk = f"I#{person['pid']}#{variant['num']}"
    current = db.get(casa["pk"], sk)
    new_qty = max(0, min(MAX_QTY, int((current or {}).get("qty") or 0) + int(qty)))
    if new_qty <= 0:
        if current:
            db.delete(casa["pk"], sk)
        return variant
    if not current and len(raw_items(casa["cid"])) >= MAX_LIST_ITEMS:
        raise CasaError(409, "La lista ya está muy larga", "list_full")
    db.put({"pk": casa["pk"], "sk": sk, "variant_id": variant["variant_id"], "pid": person["pid"],
            "shop": casa["shop"], "name": person["name"], "qty": new_qty, "added_at": int((current or {}).get("added_at") or time.time()),
            "ttl": casa["ttl"]})
    return variant


def remove_item(casa: dict, person: dict, variant_ref: str, qty: int = 0) -> dict | None:
    """Quita un producto de la lista, sin importar quién lo agregó (qty=0: todo). Empieza por lo de quien lo pide."""
    variant = resolve_variant(casa["shop"], variant_ref)
    if not variant:
        return None
    _require_no_round(casa)
    entries = [i for i in raw_items(casa["cid"]) if i["variant_id"] == variant["variant_id"]]
    entries.sort(key=lambda i: i["pid"] != person["pid"])
    left = int(qty) if qty and qty > 0 else 10 ** 6
    for entry in entries:
        if left <= 0:
            break
        take = min(left, int(entry["qty"]))
        left -= take
        if take >= int(entry["qty"]):
            db.delete(entry["pk"], entry["sk"])
        else:
            db.update(entry["pk"], entry["sk"], {"qty": int(entry["qty"]) - take})
    return variant if entries else None


def list_view(casa: dict) -> dict:
    index = _catalog_index(casa["shop"])
    merged: dict[str, dict] = {}
    for it in sorted(raw_items(casa["cid"]), key=lambda i: int(i.get("added_at") or 0)):
        v = index.get(it["variant_id"])
        if not v:
            continue  # ya no está en el catálogo
        row = merged.setdefault(v["variant_id"], {**v, "qty": 0, "by": []})
        row["qty"] += int(it["qty"])
        row["by"].append({"pid": it["pid"], "name": it.get("name", ""), "qty": int(it["qty"])})
    items = list(merged.values())
    total = Decimal("0")
    for row in items:
        row["subtotal"] = str((Decimal(row["price"]) * row["qty"]).quantize(Decimal("0.01")))
        total += Decimal(row["subtotal"])
    return {"items": items, "total": str(total), "count": sum(r["qty"] for r in items)}


def usual_for(casa: dict) -> list[dict]:
    """El último pedido de la casa en la tienda activa."""
    by_shop = casa.get("usuals") or {}
    if casa["shop"] in by_shop:
        return by_shop[casa["shop"]] or []
    home = casa.get("home_shop") or casa["shop"]
    return (casa.get("usual") or []) if casa["shop"] == home else []


def add_usual(casa: dict, person: dict) -> int:
    added = 0
    for line in usual_for(casa):
        if add_item(casa, person, line["variant_id"], int(line["qty"])):
            added += 1
    return added


# --- Pedir y pagar ---------------------------------------------------------------------

def current_round(casa: dict) -> dict | None:
    gid = casa.get("round_gid")
    if not gid:
        return None
    group = db.get(f"GROUP#{gid}", "META")
    return group if group and group.get("status") == groups.OPEN else None


def checkout(casa: dict, starter: dict, mode: str) -> dict:
    """Arma la ronda de pago con la lista actual y manda a cada quien su cobro CoDi."""
    if mode not in MODES:
        raise CasaError(400, "Elige cómo van a pagar", "mode")
    if current_round(casa):
        raise CasaError(409, "Ya hay un pedido pagándose", "round_open")
    lst = list_view(casa)
    if not lst["items"]:
        raise CasaError(400, "La lista está vacía", "empty")
    total = Decimal(lst["total"])
    everyone = {p["pid"]: p for p in people(casa["cid"])}

    def line(row: dict, qty: int) -> dict:
        return {"variant_id": row["variant_id"], "qty": qty, "title": row["title"], "variant": row["variant"],
                "price": row["price"], "image": row["image"]}

    all_lines = [line(r, r["qty"]) for r in lst["items"]]
    shares: list[tuple[dict, list[dict], Decimal]] = []
    order_lines = None
    if mode == "uno":
        shares = [(starter, all_lines, total)]
    elif mode == "parejo":
        payers = list(everyone.values())
        cents = int(total * 100)
        if cents < len(payers):
            raise CasaError(400, "El total es muy bajo para dividirlo entre todos. Elige otra forma de pago.", "too_small")
        base, extra = divmod(cents, len(payers))
        shares = [(p, [], Decimal(base + (1 if i < extra else 0)) / 100) for i, p in enumerate(payers)]
        order_lines = [{**line(r, r["qty"]), "for": ", ".join(dict.fromkeys(b["name"] for b in r["by"]))}
                       for r in lst["items"]]
    else:
        per: dict[str, list[dict]] = {}
        for r in lst["items"]:
            for b in r["by"]:
                per.setdefault(b["pid"], []).append(line(r, b["qty"]))
        for pid, lines in per.items():
            person = everyone.get(pid)
            if person:
                shares.append((person, lines, sum((Decimal(li["price"]) * li["qty"] for li in lines), Decimal("0"))))
    if not shares:
        raise CasaError(400, "No hay a quién cobrarle", "no_payers")
    missing = [p["name"] for p, _, _ in shares if not p.get("phone")]
    if missing:
        raise CasaError(409, f"Falta el celular de {', '.join(missing)} para mandarle su cobro CoDi. "
                             f"Lo pone desde su app, en la lista.", "missing_phone")

    extra = {"casa": casa["cid"], "mode": mode, "total": str(total), "all_or_nothing": mode != "cada_quien",
             "snapshot": [{"variant_id": r["variant_id"], "qty": r["qty"]} for r in lst["items"]]}
    if order_lines:
        extra["order_lines"] = order_lines
    cafe = directory.kind(casa["shop"]) == "cafe"
    gid, _ = groups.create_raw(casa["shop"], f"{'Pedido' if cafe else 'Súper'} de {casa['name']}"[:60], starter["name"],
                               casa["address"], **extra)
    group = groups.load(gid)
    db.update(casa["pk"], "META", {"round_gid": gid})
    casa["round_gid"] = gid
    post(casa["cid"], "notice", f"🧾 {starter['name']} {'hizo el pedido' if cafe else 'pidió el súper'}: {_money(total)}, {MODES[mode]}. "
                                f"Revisen la app de su banco para aprobar su cobro CoDi.")
    failed = []
    for person, lines, amount in shares:
        member = groups.add_member(group, person["pid"], person["name"], person["key_hash"], lines,
                                   amount.quantize(Decimal("0.01")), person["phone"])
        try:
            groups.charge(group, member)
        except groups.GroupError as err:
            log.warning("No se pudo cobrar a %s en la casa %s: %s", person["pid"], casa["cid"], err.message)
            failed.append(person["name"])
    if failed:
        post(casa["cid"], "notice", f"⚠️ No se pudo mandar el cobro a {', '.join(failed)}. "
                                    f"Puede pedirlo de nuevo desde la lista.")
    return group


def cover(casa: dict, payer: dict, target_pid: str) -> dict:
    """Mandar a mi celular el cobro de la parte de alguien más (o reenviar el mío)."""
    group = current_round(casa)
    if not group:
        raise CasaError(409, "No hay un pedido pagándose", "no_round")
    member = db.get(group["pk"], f"M#{target_pid}")
    if not member:
        raise CasaError(404, "Esa parte no existe", "not_found")
    if not payer.get("phone"):
        raise CasaError(400, "Primero registra tu celular", "missing_phone")
    member = groups.charge(group, member, payer["phone"])
    if payer["pid"] != target_pid:
        post(casa["cid"], "notice", f"🤝 {payer['name']} va a pagar la parte de {member['name']}")
    return member


def cancel_round(casa: dict, person: dict) -> None:
    group = current_round(casa)
    if not group:
        return
    if any(m.get("status") == groups.PAID for m in groups.members(group["gid"])):
        raise CasaError(409, "Ya hay partes pagadas: no se puede cancelar", "already_paid")
    now = int(time.time())
    db.update(group["pk"], "META", {"status": "CANCELLED", "closed_at": now})
    db.update(f"SHOP#{group['shop']}", f"GRP#{group['gid']}", {"status": "CANCELLED", "closed_at": now})
    db.update(casa["pk"], "META", {"round_gid": ""})
    casa["round_gid"] = ""
    post(casa["cid"], "notice", f"↩️ {person['name']} canceló el pedido. La lista sigue igual; "
                                f"si les llegó un cobro al banco, no lo aprueben.")


def close_partial(casa: dict) -> dict:
    """Solo en "cada quien lo suyo": mandar el pedido con lo de quienes ya pagaron."""
    group = current_round(casa)
    if not group:
        raise CasaError(409, "No hay un pedido pagándose", "no_round")
    return groups.close(group)


def try_autoclose(group: dict) -> dict:
    """Cuando ya pagaron todos, el pedido sale solo a la tienda."""
    if group.get("status") == groups.OPEN and groups.all_paid(group):
        try:
            return groups.close(group)
        except groups.GroupError as err:
            log.warning("Aún no se puede cerrar la ronda %s: %s", group["gid"], err.message)
        except Exception:  # noqa: BLE001 - se reintenta en la siguiente consulta de la app
            log.exception("No se pudo cerrar la ronda %s", group["gid"])
    return group


# --- Avisos desde el motor de pagos -----------------------------------------------------------

def on_paid(group: dict, member: dict) -> None:
    cid = group["casa"]
    try:
        post(cid, "notice", f"✅ {member['name']} pagó su parte ({_money(member['amount'])})")
    except Exception:  # noqa: BLE001
        log.exception("No se pudo avisar del pago en la casa %s", cid)
    try_autoclose(group)


def on_closed(group: dict, paid: list[dict]) -> None:
    cid = group["casa"]
    casa = db.get(_pk(cid), "META")
    if not casa:
        return
    paid_pids = {m["mid"] for m in paid}
    full = bool(group.get("all_or_nothing"))
    ordered: dict[str, int] = {}
    for it in raw_items(cid):
        if _item_shop(casa, it) != group["shop"]:
            continue
        if full or it["pid"] in paid_pids:
            ordered[it["variant_id"]] = ordered.get(it["variant_id"], 0) + int(it["qty"])
            db.delete(it["pk"], it["sk"])
    total = sum((Decimal(m["amount"]) for m in paid), Decimal("0"))
    values = {"round_gid": "", "last_order": {"name": group.get("order_name"), "total": str(total),
                                              "at": int(time.time()), "people": len(paid)},
              "orders": int(casa.get("orders") or 0) + 1}
    if ordered:
        values["usuals"] = {**(casa.get("usuals") or {}),
                            group["shop"]: [{"variant_id": v, "qty": q} for v, q in ordered.items()]}
    db.update(casa["pk"], "META", values)
    shop_name = directory.shop_name(group["shop"])
    post(cid, "notice", f"📦 ¡Listo {'el pedido' if directory.kind(group['shop']) == 'cafe' else 'el súper'}! "
                        f"Pedido {group.get('order_name')} por {_money(total)} "
                        f"enviado a {shop_name}, ya pagado.")


# --- Estado para la app ------------------------------------------------------------------

def state(casa: dict, me: dict | None, after: int = 0) -> dict:
    out = {"id": casa["cid"], "name": casa["name"], "shop_name": directory.shop_name(casa["shop"]),
           "people": [{"id": p["pid"], "name": p["name"], "has_phone": bool(p.get("phone"))}
                      for p in people(casa["cid"])]}
    if not me:
        out["need_join"] = True
        return out
    out["me"] = {"id": me["pid"], "name": me["name"], "phone": me.get("phone_masked") or ""}
    out["city"] = casa["address"].get("city")
    out["address"] = groups.address_text(casa["address"])
    out["list"] = list_view(casa)
    out["messages"] = [message_view(m) for m in timeline(casa["cid"], after)]
    out["typing"] = int(casa.get("typing_until") or 0) > int(time.time())
    out["usual"] = bool(usual_for(casa))
    counts: dict[str, int] = {}
    for it in raw_items(casa["cid"]):
        shop = _item_shop(casa, it)
        counts[shop] = counts.get(shop, 0) + int(it["qty"])
    out["shop"] = handle(casa["shop"])
    out["stores"] = [{"id": e["id"], "name": e["name"], "description": e["description"],
                      "count": counts.get(e["shop"], 0), "active": e["shop"] == casa["shop"],
                      "kind": e.get("kind") or "super"} for e in stores()]
    out["last_order"] = casa.get("last_order")
    group = current_round(casa)
    if group:
        member = db.get(group["pk"], f"M#{me['pid']}")
        if member:
            member = groups.reconcile(group, member)
        else:
            now = int(time.time())
            for m in groups.members(group["gid"]):
                if groups._active_charge_left(m, now):
                    groups.reconcile(group, m)
        group = try_autoclose(db.get(group["pk"], "META") or group)
        if group.get("status") == groups.OPEN:
            out["round"] = groups.view(group, member)
        else:
            out["last_order"] = (db.get(casa["pk"], "META") or casa).get("last_order")
            out["list"] = list_view(casa)
    return out
