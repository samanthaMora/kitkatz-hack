"""El asistente de la lista del súper: Claude lee el chat de la casa y mantiene la lista compartida.

Cada turno es independiente: recibe el catálogo, la lista actual y los últimos mensajes del chat. Solo puede
agregar o quitar productos de la lista; el pago siempre lo inicia una persona con un botón de la app.
"""
import base64
import logging

from . import agent, casa, db, groups

log = logging.getLogger()

MAX_TOOL_ROUNDS = 6
HISTORY = 24

TOOLS = [
    {
        "name": "agregar_a_la_lista",
        "description": ("Agrega productos del catálogo a la lista compartida, a nombre de quien escribió el último "
                        "mensaje. Usa solo ids del catálogo. Regresa la lista actualizada."),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"productos": {"type": "array", "items": {
                "type": "object",
                "properties": {"id": {"type": "string", "description": "id del producto en el catálogo"},
                               "cantidad": {"type": "integer", "description": "cuántos agregar (1 si no dicen)"}},
                "required": ["id", "cantidad"], "additionalProperties": False}}},
            "required": ["productos"], "additionalProperties": False,
        },
    },
    {
        "name": "quitar_de_la_lista",
        "description": ("Quita productos de la lista compartida, sin importar quién los agregó. "
                        "cantidad 0 quita todas las piezas de ese producto. Regresa la lista actualizada."),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"productos": {"type": "array", "items": {
                "type": "object",
                "properties": {"id": {"type": "string"},
                               "cantidad": {"type": "integer", "description": "cuántos quitar; 0 = todos"}},
                "required": ["id", "cantidad"], "additionalProperties": False}}},
            "required": ["productos"], "additionalProperties": False,
        },
    },
    {
        "name": "cambiar_de_tienda",
        "description": ("Cambia la tienda activa de la casa a otra de las tiendas registradas. Cada tienda tiene su "
                        "propia lista. Úsala solo cuando alguien lo pida o acepte tu sugerencia. Regresa el catálogo "
                        "y la lista de la nueva tienda: desde ese momento usa solo esos ids."),
        "strict": True,
        "input_schema": {"type": "object",
                         "properties": {"tienda": {"type": "string", "description": "id de la tienda, tal como aparece en el estado de la casa"}},
                         "required": ["tienda"], "additionalProperties": False},
    },
    {
        "name": "agregar_lo_de_siempre",
        "description": "Agrega a la lista lo mismo del último pedido de la casa (\"lo de siempre\").",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
]


def _catalog_text(shop: str) -> str:
    rows, aisle = [], None
    for p in groups.catalog(shop):  # viene ordenado por pasillo
        if p.get("type") and p["type"] != aisle:
            aisle = p["type"]
            rows.append(f"[{aisle}]")
        for v in p["variants"]:
            name = p["title"] + (f" ({v['title']})" if v["title"] else "")
            rows.append(f"- id {casa._vnum(v['id'])}: {name} · ${v['price']}")
    return "\n".join(rows) or "(la tienda no tiene productos)"


def system_prompt(house: dict, shop_name: str, kind: str = "super") -> str:
    cafe = kind == "cafe"
    intro = (f"Eres el asistente de pedidos de la casa «{house['name']}». Las personas de la casa comparten un chat contigo "
             f"y una lista de lo que van a pedir en la cafetería {shop_name}: cada quien dice lo que se le antoja (bebidas, "
             f"pan, comida) y tú lo apuntas. Tu trabajo es mantener esa lista al día con lo que te van diciendo."
             if cafe else
             f"Eres el asistente del súper de la casa «{house['name']}». Las personas que viven ahí comparten un chat "
             f"contigo y una lista del súper de la tienda {shop_name}. Tu trabajo es mantener esa lista al día con lo que "
             f"te van diciendo.")
    return f"""{intro}

Cómo trabajas:
- Cada mensaje viene con el nombre de quien lo escribió. Cuando alguien dice que falta algo, que se acabó o que quiere \
algo, agrégalo con la herramienta. Si piden quitar o cambiar algo, hazlo.
- Solo existen los productos del catálogo de abajo. Nunca inventes productos ni precios. Si piden algo que no hay, dilo \
en una frase y sugiere lo más parecido del catálogo si existe.
- Entiende el habla de todos los días: "lo de las quesadillas", "para el desayuno", "lo mismo que Ana", "mejor 2", \
"sin el pan". Elige los productos que una persona elegiría; si hay duda real entre opciones, pregunta en una línea.
- Si no dicen cantidad, es 1. "Un par" es 2, "media docena" de huevo es 1 paquete si el paquete es de 12.
- Si mandan la foto de una lista escrita a mano, lee lo que puedas y agrega lo que exista en el catálogo; menciona lo \
que no encontraste.
- La casa puede pedir en varias tiendas, una a la vez: hay una tienda activa y cada tienda tiene su propia lista. Si \
piden algo que esta tienda no vende pero otra tienda registrada sí podría tenerlo (por su nombre o descripción), dilo y \
ofrece cambiar de tienda; cambia con cambiar_de_tienda solo si te lo piden o aceptan.
- "Lo de siempre" o "lo mismo de la vez pasada": usa agregar_lo_de_siempre. Si no hay un pedido anterior, dilo.
- Tú no cobras ni haces pedidos. Cuando quieran pedir o pagar, diles que toquen "Pedir y pagar" en la pestaña Lista: \
ahí eligen si paga una persona, parejo entre todos o cada quien lo suyo, y a cada quien le llega su cobro CoDi a la app \
de su banco.
- Responde en español de México, cálido y breve: una o dos líneas, como en un chat de WhatsApp. Confirma lo que hiciste \
("{'Listo, apunté un capuchino y una concha' if cafe else 'Listo, apunté leche y huevo'}") y, si ayuda, el total de la lista. No repitas la lista completa salvo que la pidan.
- Si te hablan de otra cosa, contesta amable en una línea y regresa {'al pedido' if cafe else 'al súper'}.

Catálogo de {shop_name} (precios en MXN):
{_catalog_text(house['shop'])}"""


def _list_text(house: dict) -> str:
    lst = casa.list_view(house)
    if not lst["items"]:
        return "La lista está vacía."
    rows = [f"- {r['qty']} × {r['title']} (id {r['num']}) — pidió: " +
            ", ".join(f"{b['name']} {b['qty']}" for b in r["by"]) for r in lst["items"]]
    return "Lista actual:\n" + "\n".join(rows) + f"\nTotal: ${lst['total']}"


def _context(house: dict) -> str:
    names = ", ".join(p["name"] for p in casa.people(house["cid"]))
    usual = "sí" if casa.usual_for(house) else "no (aún no han pedido en esta tienda)"
    paying = " Hay un pedido pagándose ahora mismo." if casa.current_round(house) else ""
    shops = "; ".join(f"{e['name']} (id {e['id']}{', ACTIVA' if e['shop'] == house['shop'] else ''}"
                      f"{': ' + e['description'] if e['description'] else ''})" for e in casa.stores())
    return (f"[Estado de la casa] Viven aquí: {names}. Tiendas registradas: {shops}. "
            f"¿Hay \"lo de siempre\" en la tienda activa?: {usual}.{paying}\n{_list_text(house)}")


def _history(cid: str) -> tuple[list[dict], list[dict]]:
    """Regresa (mensajes para Claude, mensajes nuevos de personas sin contestar)."""
    items = casa.timeline(cid)[-HISTORY:]
    pending = []
    for m in reversed(items):
        if m["role"] == "assistant":
            break
        if m["role"] == "user":
            pending.insert(0, m)
    turns: list[dict] = []
    for m in items:
        if m["role"] == "assistant":
            role, text = "assistant", m.get("text", "")
        elif m["role"] == "user":
            role, text = "user", f"{m.get('name', 'Alguien')}: {m.get('text') or '(mandó una foto)'}"
        else:
            role, text = "user", f"(aviso de la app) {m.get('text', '')}"
        if turns and turns[-1]["role"] == role:
            turns[-1]["text"] += "\n" + text
        else:
            turns.append({"role": role, "text": text, "image": None})
        if m["role"] == "user" and m.get("image") and m in pending:
            turns[-1]["image"] = m["image"]
    while turns and turns[0]["role"] != "user":
        turns.pop(0)
    return turns, pending


def _image_block(cid: str, sk: str) -> dict | None:
    item = db.get(casa._pk(cid), sk)
    if not item or not item.get("data"):
        return None
    data = item["data"]
    raw = data.value if hasattr(data, "value") else data
    return {"type": "image", "source": {"type": "base64", "media_type": item.get("media_type", "image/jpeg"),
                                        "data": base64.b64encode(bytes(raw)).decode()}}


def _run_tool(house: dict, person: dict, name: str, args: dict) -> str:
    notes = []
    if name == "agregar_a_la_lista":
        for it in args.get("productos") or []:
            v = casa.add_item(house, person, it.get("id"), max(1, min(casa.MAX_QTY, int(it.get("cantidad") or 1))))
            notes.append(f"agregado: {v['title']}" if v else f"id {it.get('id')} no existe en el catálogo")
    elif name == "quitar_de_la_lista":
        for it in args.get("productos") or []:
            v = casa.remove_item(house, person, it.get("id"), int(it.get("cantidad") or 0))
            notes.append(f"quitado: {v['title']}" if v else f"id {it.get('id')} no estaba en la lista")
    elif name == "cambiar_de_tienda":
        store = casa.switch_shop(house, person, args.get("tienda"))
        return (f"Tienda activa: {store['name']}. Catálogo (usa solo estos ids):\n{_catalog_text(house['shop'])}\n"
                + _list_text(house))
    elif name == "agregar_lo_de_siempre":
        n = casa.add_usual(house, person)
        notes.append(f"se agregaron {n} productos del último pedido" if n else "no hay un pedido anterior")
    else:
        return f"Herramienta desconocida: {name}"
    return "; ".join(notes) + "\n" + _list_text(house)


def run_turn(cid: str, pid: str) -> str | None:
    """Contesta los mensajes pendientes del chat de la casa. Regresa el texto o None si no hay nada que contestar."""
    house = casa.load(cid)
    turns, pending = _history(cid)
    if not pending:
        return None
    person = db.get(house["pk"], f"P#{pending[-1].get('pid') or pid}") or db.get(house["pk"], f"P#{pid}")
    if not person:
        return None
    from . import directory
    system = system_prompt(house, directory.shop_name(house["shop"]), directory.kind(house["shop"]))

    messages = []
    for i, t in enumerate(turns):
        content: list[dict] = []
        if t["role"] == "user" and t.get("image"):
            block = _image_block(cid, t["image"])
            if block:
                content.append(block)
        text = t["text"]
        if i == len(turns) - 1 and t["role"] == "user":
            text = _context(house) + "\n\n" + text
        content.append({"type": "text", "text": text})
        messages.append({"role": t["role"], "content": content})

    response = None
    for _ in range(MAX_TOOL_ROUNDS):
        response = agent.client().beta.messages.create(
            model=agent.MODEL,
            max_tokens=2000,
            system=system,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": "low"},
            cache_control={"type": "ephemeral"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        messages.append({"role": "assistant", "content": [b.to_dict() for b in response.content]})
        if response.stop_reason == "refusal":
            return "Con eso no te puedo ayudar, pero dime qué quieres pedir y lo apunto 🛒"
        if response.stop_reason == "pause_turn":
            continue
        if response.stop_reason != "tool_use":
            break
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            try:
                content = _run_tool(house, person, block.name, dict(block.input))
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": content})
            except groups.GroupError as err:
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": err.message,
                                "is_error": True})
        messages.append({"role": "user", "content": results})

    text = "\n\n".join(b.text for b in response.content if b.type == "text").strip() if response else ""
    return text or "Listo 👍"
