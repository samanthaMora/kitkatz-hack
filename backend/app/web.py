"""Plantillas HTML: panel embebido en Shopify Admin y pantalla en vivo para la demo."""
import html as _html

APP_NAME = "Cobrito"

_BASE_CSS = """
:root{--navy:#0b1736;--ink:#1a2238;--muted:#6b7385;--line:#e6e8ef;--bg:#f6f7fb;--rosa:#e4007c;--verde:#0a9d63;--amarillo:#ffc72c}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
"""

_ADMIN_TEMPLATE = """<!DOCTYPE html>
<html lang="es"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="shopify-api-key" content="__API_KEY__">
<script src="https://cdn.shopify.com/shopifycloud/app-bridge.js"></script>
<title>__APP__</title>
<style>__CSS__
main{max-width:1100px;margin:0 auto;padding:24px}
h1{font-size:22px;margin:0}h2{font-size:15px;margin:0 0 12px}
.sub{color:var(--muted);font-size:13px;margin-top:4px}
.grid{display:grid;gap:16px}.g4{grid-template-columns:repeat(4,1fr)}.g2{grid-template-columns:1.2fr 1fr}
@media(max-width:900px){.g4,.g2{grid-template-columns:1fr 1fr}}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px}
.stat .v{font-size:26px;font-weight:700;margin-top:6px}.stat .l{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.stat.hl{background:var(--navy);color:#fff;border:0}.stat.hl .l{color:#c9cfe0}.stat.hl .v{color:var(--amarillo)}
header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px}
.pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:12px;font-weight:600}
.ok{background:#e3f6ee;color:var(--verde)}.pend{background:#fff4d6;color:#8a5a00}.no{background:#fde7f1;color:var(--rosa)}
.ch{background:#eef0f6;color:#3b4560}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:9px 6px;border-bottom:1px solid var(--line)}th{color:var(--muted);font-weight:600;font-size:12px}
.step{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px dashed var(--line);font-size:13px}.step:last-child{border:0}
.dot{width:20px;height:20px;border-radius:50%;flex:none;display:grid;place-items:center;font-size:12px;color:#fff;background:#c3c8d6}.dot.done{background:var(--verde)}
code,.copy{font-family:ui-monospace,Menlo,monospace;font-size:12px;background:#f1f2f6;padding:3px 6px;border-radius:6px;word-break:break-all}
.copy{cursor:pointer;display:inline-block;margin-top:4px}.copy:hover{background:#e7e9f1}
label{display:block;font-size:12px;font-weight:600;margin:12px 0 4px}
input,textarea{width:100%;padding:9px 10px;border:1px solid var(--line);border-radius:9px;font:inherit;font-size:13px}
textarea{min-height:70px}
button{background:var(--navy);color:#fff;border:0;border-radius:9px;padding:10px 16px;font-weight:600;cursor:pointer;font-size:13px}
button.sec{background:#fff;color:var(--navy);border:1px solid var(--line)}
.row{display:flex;gap:10px}.row>*{flex:1}
.empty{color:var(--muted);text-align:center;padding:30px;font-size:13px}
.toast{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:var(--ink);color:#fff;padding:10px 16px;border-radius:9px;font-size:13px;display:none}
</style></head>
<body><main>
<header><div><h1>__APP__ · La lista del súper de la casa</h1><div class="sub">Tus clientes arman su lista platicando con un asistente de IA y cada quien paga su parte con CoDi. Tú recibes un solo pedido, ya pagado.</div></div>
</header>

<section class="grid g4" id="stats">
<div class="card stat hl"><div class="l">Cobrado con CoDi</div><div class="v" id="s-total">—</div></div>
<div class="card stat"><div class="l">Pagos confirmados</div><div class="v" id="s-count">—</div></div>
<div class="card stat"><div class="l">Comisiones ahorradas*</div><div class="v" id="s-fees">—</div></div>
<div class="card stat"><div class="l">Por canal</div><div class="v" style="font-size:14px;line-height:1.6" id="s-ch">—</div></div>
</section>
<div class="sub" style="margin:6px 2px 18px">*Contra una comisión típica de tarjeta en México (3.6% + $3 + IVA).</div>

<div class="card" style="margin-bottom:16px"><h2>🛒 Tu página: el súper de la casa</h2><div class="sub" style="margin:-6px 0 10px">Compártela en tus redes o ponla en tu tienda. Ahí cada familia o depa crea su lista compartida con el asistente y pide cuando quiere.</div><div id="gstore"></div><div id="groups" style="margin-top:12px"><div class="empty">Cargando…</div></div></div>

<section class="grid g2">
<div class="card"><h2>Pagos recientes</h2><div id="payments"><div class="empty">Cargando…</div></div></div>
<div class="grid">
<div class="card"><h2>Configuración</h2><div id="setup"></div></div>
<div class="card"><h2>Ajustes</h2>
<form id="settings" onsubmit="return saveSettings(event)">
<label>API key de pey</label><input name="pey_api_key" autocomplete="off" placeholder="Pega tu API key">
<label>Secreto del webhook de pey</label><input name="pey_webhook_secret" autocomplete="off" placeholder="whsec_…">
<label>Nombre de tu tienda (aparece en la etiqueta y la pantalla del repartidor)</label><input name="display_name" placeholder="Nombre de tu tienda">
<div class="row" style="margin-top:14px"><button type="submit">Guardar</button><button type="button" class="sec" onclick="testPey()">Probar conexión con pey</button></div>
</form></div>
</div></section>
</main><div class="toast" id="toast"></div>
<script>
const fmt=n=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN'}).format(Number(n||0));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const CH={grupo:'Súper de la casa',checkout:'Checkout',puerta:'En la puerta',whatsapp:'WhatsApp',web:'Chat web',mcp:'Asistente IA'};
let data=null;
function toast(t){const e=document.getElementById('toast');e.textContent=t;e.style.display='block';setTimeout(()=>e.style.display='none',2600)}
async function api(path,opts={}){const token=await shopify.idToken();const r=await fetch(path,{...opts,headers:{'Authorization':'Bearer '+token,'Content-Type':'application/json'}});const j=await r.json();if(!r.ok)throw new Error(j.error?.message||'Error');return j}
function copy(t){navigator.clipboard.writeText(t);toast('Copiado ✓')}
function render(d){data=d;const s=d.stats;const u0=d.urls.base;
document.getElementById('s-total').textContent=fmt(s.paid_total);
document.getElementById('s-count').textContent=s.paid_count;
document.getElementById('s-fees').textContent=fmt(s.fees_saved);
document.getElementById('s-ch').innerHTML=Object.entries(s.by_channel).filter(([k,v])=>v||k==='grupo').map(([k,v])=>`${CH[k]}: <b>${v}</b>`).join('<br>');
document.getElementById('gstore').innerHTML=`<div class="row" style="align-items:center"><span class="copy" style="flex:3" onclick="copy('${d.urls.super_store}')">${esc(d.urls.super_store)}</span><button style="flex:0 0 auto" onclick="window.open('${d.urls.super_store}','_blank')">Abrir mi página ↗</button></div>`;
const gs=d.groups||[];document.getElementById('groups').innerHTML=!gs.length?'<div class="empty">Aún no hay pedidos. Abre tu página, crea una casa de prueba y pide el súper.</div>':
`<table><tr><th>Pedido</th><th>Pagaron</th><th>Juntado</th><th>Estado</th><th></th></tr>${gs.map(g=>`<tr><td><b>${esc(g.title)}</b><div class="sub">Lo pidió ${esc(g.organizer)}</div></td><td>${esc(g.paid_count||0)}</td><td>${fmt(g.paid_total||0)}</td><td>${g.status==='CLOSED'?`<span class="pill ok">Pedido ${esc(g.order_name||'')}</span>`:g.status==='CANCELLED'?'<span class="pill ch">Cancelado</span>':'<span class="pill pend">Pagándose</span>'}${g.late_payments?' <span class="pill no">Pago tardío: devolver</span>':''}</td><td></td></tr>`).join('')}</table>`;
const p=d.payments;document.getElementById('payments').innerHTML=!p.length?'<div class="empty">Aún no hay cobros. ¡Haz tu primera venta con CoDi!</div>':
`<table><tr><th>Pedido</th><th>Canal</th><th>Monto</th><th>Estado</th><th>Confirmación</th></tr>${p.map(x=>`<tr><td><b>${esc(x.name)}</b><div class="sub">${esc((x.items||[]).join(', '))}</div></td><td><span class="pill ch">${CH[x.channel]||esc(x.channel)}</span></td><td>${fmt(x.amount)}</td><td>${x.status==='PAID'?'<span class="pill ok">Pagado</span>':'<span class="pill pend">Pendiente</span>'}</td><td>${x.seconds_to_pay!=null?esc(x.seconds_to_pay)+' s':'—'}</td></tr>`).join('')}</table>`;
const u=d.urls,st=d.setup;const step=(done,title,body)=>`<div class="step"><div class="dot ${done?'done':''}">${done?'✓':''}</div><div><b>${title}</b><div class="sub">${body}</div></div></div>`;
document.getElementById('setup').innerHTML=
step(st.pey_api_key,'API key de pey',st.pey_api_key?`Conectada (${st.pey_key_source}).`:'Pégala en Ajustes. Se crea en portal.pey.mx → Developer.')+
step(st.pey_webhook_secret,'Webhook de pey',`En portal.pey.mx → Developer → ⚙️ de tu API key, registra:<br><span class="copy" onclick="copy('${u.pey_webhook}')">${esc(u.pey_webhook)}</span>`)+
step((d.groups||[]).length>0,'Tu primer súper',`Abre <span class="copy" onclick="copy('${u.super_store}')">${esc(u.super_store)}</span>, crea una casa, dile al asistente qué falta y pide. Cada quien paga su parte con CoDi y recibes un solo pedido pagado en Shopify.`);
const f=document.getElementById('settings');if(!f.dataset.loaded){for(const[k,v]of Object.entries(d.settings)){if(f.elements[k])f.elements[k].value=v||''}f.dataset.loaded='1'}}
async function load(){try{render(await api('/api/admin/overview'))}catch(e){toast(e.message)}}
async function saveSettings(ev){ev.preventDefault();const body=Object.fromEntries(new FormData(ev.target).entries());try{const d=await api('/api/admin/settings',{method:'POST',body:JSON.stringify(body)});ev.target.dataset.loaded='';render(d);toast('Ajustes guardados ✓')}catch(e){toast(e.message)}return false}
async function testPey(){try{const r=await api('/api/admin/test-pey',{method:'POST'});toast(r.ok?'Conexión con pey OK ✓':'pey: '+r.error)}catch(e){toast(e.message)}}
function openLive(){if(data)window.open(data.urls.live,'_blank')}
load();setInterval(load,5000);
</script></body></html>"""

_LIVE_TEMPLATE = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>En vivo · __APP__</title>
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js"></script>
<style>__CSS__
body{background:radial-gradient(1200px 600px at 10% -10%,#1d2b5c 0,var(--navy) 55%);color:#fff;min-height:100vh;overflow:hidden}
.wrap{display:grid;grid-template-columns:1.5fr 1fr;gap:28px;padding:36px 44px;height:100vh}
h1{font-size:34px;margin:0}.tag{color:var(--amarillo);font-weight:700;letter-spacing:.08em;font-size:13px;text-transform:uppercase}
.big{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:26px 0}
.k{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:18px;padding:20px}
.k .l{color:#b7c0dc;font-size:13px}.k .v{font-size:40px;font-weight:800;margin-top:6px;font-variant-numeric:tabular-nums}
.k.r .v{color:var(--amarillo)}
.feed{display:flex;flex-direction:column;gap:12px;overflow:hidden}
.it{display:flex;align-items:center;gap:16px;background:rgba(255,255,255,.07);border-radius:16px;padding:16px 18px;border-left:5px solid #56607e}
.it.paid{border-left-color:#22d39a}.it.new{animation:pop 1.2s ease}
@keyframes pop{0%{transform:scale(.96);background:rgba(228,0,124,.55)}100%{transform:none}}
.it .ic{font-size:28px}.it .t{flex:1}.it .n{font-weight:700;font-size:18px}.it .d{color:#b7c0dc;font-size:13px;margin-top:2px}
.it .a{font-size:24px;font-weight:800;font-variant-numeric:tabular-nums}
.side{display:flex;flex-direction:column;gap:18px}
.qr{background:#fff;color:var(--ink);border-radius:22px;padding:24px;text-align:center}
.qr #q img{width:100%;max-width:300px;height:auto}.qr h2{margin:0 0 6px;font-size:22px}.qr p{margin:0;color:var(--muted)}
.how{background:rgba(255,255,255,.06);border-radius:18px;padding:20px;font-size:15px;line-height:1.7}
.how b{color:var(--amarillo)}
.banner{position:fixed;inset:0;display:none;place-items:center;background:rgba(10,157,99,.92);z-index:9;text-align:center}
.banner div{font-size:44px;font-weight:800}.banner small{display:block;font-size:22px;font-weight:500;margin-top:10px}
</style></head><body>
<div class="wrap"><div>
<div class="tag">● En vivo · Paga al recibir con CoDi</div><h1 id="shop">—</h1>
<div class="big"><div class="k r"><div class="l">Cobrado sin efectivo</div><div class="v" id="tot">$0</div></div>
<div class="k"><div class="l">Pagos CoDi</div><div class="v" id="cnt">0</div></div>
<div class="k"><div class="l">Comisiones ahorradas</div><div class="v" id="fee">$0</div></div></div>
<div class="feed" id="feed"></div></div>
<div class="side"><div class="qr" id="qrcard" style="display:none"><div id="q"></div><h2>Escanea y cobra</h2><p>Pantalla del repartidor</p></div>
<div class="how" style="font-size:18px">🚚 <b>Paga al recibir con CoDi</b><br><br>1. Compras en línea y eliges <b>pagar al recibir</b><br>2. Llega el repartidor y <b>escanea tu paquete</b><br>3. Te llega el <b>cobro CoDi</b> a tu app bancaria<br>4. Lo apruebas con tu huella → <b>✅ Pagado</b> en su pantalla<br>5. Te entrega el paquete y la tienda lo ve <b>pagado y entregado</b><br><br><span style="color:#b7c0dc;font-size:14px">Sin efectivo en la calle. Sin comprobantes falsos. Sin terminal ni comisiones.</span></div></div></div>
<div class="banner" id="banner"><div>💸 ¡Pago recibido!<small id="bmsg"></small></div></div>
<script>
const fmt=n=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN',maximumFractionDigits:0}).format(Number(n||0));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const joinText=c=>{c=(c||'').trim();return !c?'Hola 👋 quiero comprar':(/^join /i.test(c)?c:'join '+c)};
const IC={checkout:'🛒',puerta:'🚚',whatsapp:'💬',web:'💬',mcp:'🤖'},CH={checkout:'Pago en línea',puerta:'Cobrado en la puerta',whatsapp:'WhatsApp + IA',web:'Chat con IA',mcp:'Asistente de IA'};
const parts=location.pathname.split('/');const shop=parts[parts.length-1];const t=new URLSearchParams(location.search).get('t');
let seen=null,qrDone=false;
function anim(el,to,money){const from=Number(el.dataset.v||0);el.dataset.v=to;const st=performance.now();const f=x=>{const p=Math.min(1,(x-st)/900);const v=from+(to-from)*(1-Math.pow(1-p,3));el.textContent=money?fmt(v):Math.round(v);if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)}
async function tick(){try{const r=await fetch(`/api/live/${shop}?t=${encodeURIComponent(t)}`);if(!r.ok)return;const d=await r.json();
document.getElementById('shop').textContent=d.shop_name;
const qrUrl=d.door_url||(d.whatsapp_number?'https://wa.me/'+d.whatsapp_number.replace(/\\D/g,'')+'?text='+encodeURIComponent(joinText(d.whatsapp_join_code)):'');
if(!qrDone&&qrUrl){const q=qrcode(0,'M');q.addData(qrUrl);q.make();document.getElementById('q').innerHTML=q.createImgTag(8,8);document.getElementById('qrcard').style.display='block';qrDone=true}
anim(document.getElementById('tot'),Number(d.stats.paid_total),true);anim(document.getElementById('cnt'),Number(d.stats.paid_count),false);anim(document.getElementById('fee'),Number(d.stats.fees_saved),true);
const paidKeys=d.payments.filter(p=>p.status==='PAID').map(p=>p.name+p.paid_at);
const fresh=seen?d.payments.filter(p=>p.status==='PAID'&&!seen.has(p.name+p.paid_at)):[];
if(fresh.length){const p=fresh[0];document.getElementById('bmsg').textContent=`${p.name} · ${fmt(p.amount)} · ${CH[p.channel]||''}${p.seconds_to_pay!=null?' · confirmado en '+p.seconds_to_pay+' s':''}`;const b=document.getElementById('banner');b.style.display='grid';setTimeout(()=>b.style.display='none',3200)}
seen=new Set(paidKeys);
document.getElementById('feed').innerHTML=d.payments.slice(0,7).map(p=>`<div class="it ${p.status==='PAID'?'paid':''} ${fresh.some(f=>f.name===p.name)?'new':''}"><div class="ic">${IC[p.channel]||'💳'}</div><div class="t"><div class="n">${esc(p.name)} · ${CH[p.channel]||esc(p.channel)}</div><div class="d">${esc((p.items||[]).join(', ')||'')}${p.status==='PAID'?' · ✅ pagado':' · ⏳ esperando pago'}</div></div><div class="a">${fmt(p.amount)}</div></div>`).join('')}catch(e){}}
tick();setInterval(tick,2000);
</script></body></html>"""


def admin_page(api_key: str) -> str:
    return (_ADMIN_TEMPLATE.replace("__API_KEY__", _html.escape(api_key))
            .replace("__APP__", APP_NAME).replace("__CSS__", _BASE_CSS))


def live_page() -> str:
    return _LIVE_TEMPLATE.replace("__APP__", APP_NAME).replace("__CSS__", _BASE_CSS)


_PRIVACY_TEMPLATE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Aviso de privacidad · __APP__</title>
<style>body{font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:760px;margin:40px auto;padding:0 20px;color:#1f2533}
h1{font-size:28px}h2{font-size:19px;margin-top:28px}small{color:#667}</style></head><body>
<h1>Aviso de privacidad de __APP__</h1>
<p>__APP__ es una app web con la que las personas que viven juntas comparten <b>la lista del súper de su casa</b>: le dicen a un asistente de inteligencia artificial qué falta, piden en una tienda en línea que usa Shopify y cada quien paga su parte con CoDi (Banco de México) desde la app de su banco. Este aviso explica qué datos tratamos cuando alguien crea una casa, se une a una o hace un pedido.</p>

<h2>Qué datos tratamos</h2>
<ul>
<li><b>De la casa:</b> el nombre que le ponen y la dirección de entrega (calle y número, colonia, ciudad, estado y código postal).</li>
<li><b>De cada persona:</b> el nombre que escribe y el número de celular al que se envían sus cobros CoDi.</li>
<li><b>El chat de la casa:</b> los mensajes que escriben al asistente y las fotos de listas que le mandan.</li>
<li><b>La lista y los pedidos:</b> qué productos agregó cada quien, el monto de la parte de cada persona y el estado de su pago (pendiente o pagado).</li>
<li><b>Llaves de acceso</b> que se guardan en el navegador de cada persona para reconocerla. En nuestros servidores solo guardamos una huella cifrada (hash) de esas llaves.</li>
</ul>
<p>__APP__ <b>no recibe ni guarda</b> datos de tarjetas, contraseñas, CLABEs ni claves bancarias. Cada persona aprueba su pago en la app de su propio banco.</p>

<h2>Quién ve qué</h2>
<ul>
<li><b>Las personas de la casa</b> (quien tenga el link y se una) ven el chat, la lista, quién agregó cada producto, el monto de cada parte y quién ya pagó.</li>
<li><b>La dirección de entrega</b> la ven las personas de la casa y la tienda.</li>
<li><b>Nadie ve el celular de otra persona.</b> Cada quien ve solo los últimos 4 dígitos del suyo.</li>
</ul>

<h2>Para qué los usamos</h2>
<p>Únicamente para mantener la lista compartida, generar las respuestas del asistente, enviar a cada persona la solicitud de cobro CoDi de su parte, confirmar los pagos y entregar a la tienda un solo pedido pagado. No vendemos datos ni los usamos para publicidad.</p>

<h2>Con quién se comparten</h2>
<ul>
<li><b>Anthropic</b> (Claude): procesa los mensajes del chat, las fotos de listas, los nombres de las personas de la casa y la lista actual para generar las respuestas del asistente. No recibe celulares ni direcciones.</li>
<li><b>La tienda</b> donde se hace el pedido (vía Shopify): recibe el pedido con los productos, el nombre de quien pidió cada cosa, lo que pagó cada quien y la dirección de entrega.</li>
<li><b>pey</b>, proveedor de cobros CoDi: recibe el celular y el monto para generar y confirmar cada cobro.</li>
<li><b>Amazon Web Services</b>, donde se aloja el servicio.</li>
</ul>

<h2>Cuánto tiempo los conservamos</h2>
<ul>
<li>Las <b>fotos de listas</b> se borran automáticamente a las 24 horas.</li>
<li>El <b>celular</b> de cada persona se conserva mientras exista la casa, para poder enviarle sus siguientes cobros.</li>
<li>La <b>casa completa</b> (chat, lista, personas) se borra automáticamente 180 días después de crearse, y el detalle de cada pedido a los 60 días.</li>
<li>El pedido que recibe la tienda queda en su cuenta de Shopify según sus propias políticas.</li>
<li>Cuando una tienda desinstala la app, dejamos de acceder a sus datos.</li>
</ul>

<h2>Otras funciones de __APP__</h2>
<p>Algunas tiendas también usan __APP__ para recibir pedidos en grupo sin asistente, para cobrar con CoDi al terminar la compra en su checkout, al entregar el paquete (pago al recibir) o mediante un asistente por chat web o WhatsApp. En esos casos tratamos los mismos tipos de datos: nombre, productos, celular para el cobro (que en estas funciones se guarda solo hasta que se paga) y, si hay conversación, los mensajes, que procesa Anthropic y que pueden enviarse por Meta / WhatsApp o Twilio. El historial de esas conversaciones se borra 7 días después del último mensaje.</p>

<h2>Tus derechos</h2>
<p>Puedes pedir acceso, corrección o eliminación de tus datos a la tienda donde hiciste el pedido, por sus canales de contacto. La tienda nos hará llegar la solicitud y la atenderemos.</p>
<p><small>Última actualización: __DATE__</small></p>
</body></html>"""


def privacy_page() -> str:
    return _PRIVACY_TEMPLATE.replace("__APP__", APP_NAME).replace("__DATE__", "11 de diciembre de 2026")


_HOME_TEMPLATE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>__APP__ · La lista del súper de tu casa, con IA y CoDi</title>
<meta name="description" content="__APP__: la lista del súper compartida de tu casa. Díganle al asistente de IA qué falta, pidan en una tienda Shopify y cada quien paga su parte con CoDi.">
<style>body{margin:0;font:17px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1f2533;background:#fbf7f2}
.w{max-width:920px;margin:0 auto;padding:56px 24px}h1{font-size:46px;line-height:1.05;letter-spacing:-.02em;margin:0 0 14px}h1 em{font-style:normal;color:#e4007c}
.lead{font-size:20px;color:#4a5268;margin:0 0 28px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}
.c{background:#fff;border-radius:16px;padding:22px;box-shadow:0 1px 3px #0001}.c h3{margin:0 0 6px;font-size:18px}
.c p{margin:0;color:#4a5268;font-size:15px}.hero{background:#0b1736;color:#fff;border-radius:20px;padding:26px 28px;margin:0 0 28px}
.hero h2{margin:0 0 10px;font-size:22px}.hero ol{margin:0;padding-left:22px;color:#d5dbef;font-size:18px}.hero b{color:#ffc72c}
.cta{display:inline-block;background:#e4007c;color:#fff;font-weight:700;padding:14px 22px;border-radius:14px;text-decoration:none;margin:0 0 30px}
footer{margin-top:48px;color:#778;font-size:14px}a{color:#2453d4}</style></head><body><div class="w">
<h1>La lista del súper de tu casa, <em>platicando.</em></h1>
<p class="lead">Con __APP__, quienes viven juntos comparten una sola lista del súper con un <b>asistente de inteligencia artificial</b>. Cualquiera escribe "se acabó la leche" y queda apuntado. Cuando quieren, piden en su tienda y a cada quien le llega <b>su cobro CoDi</b> a la app de su banco.</p>
<a class="cta" href="/super/kitkatz-qqxbczsy">Probar con la tienda de demostración →</a>
<div class="hero"><h2>🛒 Así funciona</h2><ol>
<li>Crean su casa y comparten el link. Se abre desde el celular, sin descargar nada.</li>
<li>Cualquiera le dice al asistente qué falta, por escrito o con <b>foto de la lista del refri</b>.</li>
<li>El asistente encuentra los productos reales de la tienda y mantiene <b>una sola lista</b>.</li>
<li>Al pedir eligen: uno paga todo, parejo o cada quien lo suyo. Llega <b>el cobro CoDi</b> al banco de cada quien.</li>
<li>Cuando todos aprueban, la tienda recibe <b>un solo pedido, ya pagado</b>. La próxima vez: "lo de siempre".</li></ol></div>
<div class="grid">
<div class="c"><h3>🧾 Adiós al papelito del refri</h3><p>La lista vive en el celular de todos y se arma sola con lo que van diciendo.</p></div>
<div class="c"><h3>💸 Nadie persigue a nadie</h3><p>Sin pasar CLABEs ni revisar capturas: el banco confirma cada pago CoDi al instante.</p></div>
<div class="c"><h3>🏪 Para cualquier tienda Shopify</h3><p>El súper, la tiendita o la cremería reciben pedidos más grandes, ya pagados y sin comisiones de tarjeta.</p></div>
</div>
<footer>__APP__ · Proyecto para el Hackatón México 2026 · <a href="/privacy">Aviso de privacidad</a></footer>
</div></body></html>"""


def home_page(base_url: str = "") -> str:
    return _HOME_TEMPLATE.replace("__APP__", APP_NAME).replace("__BASE__", _html.escape(base_url))


_CHAT_TEMPLATE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0b1736">
<title>Chat · __SHOP_NAME__</title>
<meta name="description" content="Platica con la vendedora con IA de __SHOP_NAME__ y paga con CoDi desde tu app bancaria.">
<style>__CSS__
html,body{height:100%}body{display:flex;flex-direction:column;background:#eef0f6}
header{background:var(--navy);color:#fff;padding:12px 16px calc(12px) 16px;display:flex;align-items:center;gap:12px;flex:none}
.av{width:40px;height:40px;border-radius:50%;background:var(--amarillo);display:grid;place-items:center;font-size:22px;flex:none}
header .t{flex:1;min-width:0}header .n{font-weight:700;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
header .s{font-size:12px;color:#b7c0dc}header button{background:transparent;color:#b7c0dc;border:1px solid #2c3a66;border-radius:8px;padding:6px 9px;font:inherit;font-size:12px;cursor:pointer}
#log{flex:1;overflow-y:auto;padding:16px 12px 8px;display:flex;flex-direction:column;gap:8px;max-width:760px;width:100%;margin:0 auto}
.m{max-width:84%;padding:9px 12px;border-radius:16px;font-size:15px;line-height:1.45;white-space:pre-wrap;word-wrap:break-word;box-shadow:0 1px 1px #0000000d}
.m.a{background:#fff;align-self:flex-start;border-bottom-left-radius:5px}
.m.u{background:var(--navy);color:#fff;align-self:flex-end;border-bottom-right-radius:5px}
.m.ok{background:#e3f6ee;border:1px solid #b9e8d3}
.m img{display:block;max-width:100%;border-radius:10px;margin:-2px -4px 6px}
.m a{color:inherit}
.typing{align-self:flex-start;background:#fff;border-radius:16px;padding:12px 14px;display:none;gap:4px}
.typing i{width:7px;height:7px;border-radius:50%;background:#9aa3b8;animation:b 1.2s infinite}.typing i:nth-child(2){animation-delay:.2s}.typing i:nth-child(3){animation-delay:.4s}
@keyframes b{0%,60%,100%{opacity:.3;transform:none}30%{opacity:1;transform:translateY(-3px)}}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 6px}
.chips button{background:#fff;border:1px solid #d5d9e5;color:var(--navy);border-radius:999px;padding:7px 12px;font:inherit;font-size:14px;cursor:pointer}
.chips button:hover{border-color:var(--rosa);color:var(--rosa)}
form{flex:none;display:flex;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:#fff;border-top:1px solid var(--line)}
form .in{max-width:760px;width:100%;margin:0 auto;display:flex;gap:8px}
textarea{flex:1;resize:none;border:1px solid #d5d9e5;border-radius:20px;padding:10px 14px;font:inherit;font-size:16px;max-height:120px;outline:none}
textarea:focus{border-color:var(--navy)}
form button{background:var(--rosa);color:#fff;border:0;border-radius:50%;width:44px;height:44px;font-size:19px;cursor:pointer;flex:none}
form button:disabled{opacity:.45;cursor:default}
.foot{text-align:center;font-size:11.5px;color:var(--muted);padding:2px 12px 8px;background:#fff}.foot a{color:var(--muted)}
</style></head><body>
<header><div class="av">🛍️</div><div class="t"><div class="n">__SHOP_NAME__</div><div class="s">Vendedora con IA · pagas con CoDi</div></div>
<button type="button" onclick="reset()" title="Empezar una conversación nueva">Nueva</button></header>
<div id="log"><div class="m a">¡Hola! 👋 Soy la vendedora con IA de <b>__SHOP_NAME__</b>. Te ayudo a encontrar lo que buscas, armo tu pedido y te mando el cobro <b>CoDi</b> a tu app bancaria. ¿Qué se te antoja hoy?</div>
<div class="chips" id="chips"><button>¿Qué me recomiendas para regalar?</button><button>Quiero un café</button><button>Quiero comprar la Prueba CoDi de $0.01</button></div>
<div class="typing" id="typing"><i></i><i></i><i></i></div></div>
<form id="f"><div class="in"><textarea id="t" rows="1" placeholder="Escribe un mensaje…" maxlength="800" autocomplete="off"></textarea><button id="b" aria-label="Enviar">➤</button></div></form>
<div class="foot">La IA nunca toca tu dinero: tú apruebas el pago en tu banco. · <a href="/privacy" target="_blank">Privacidad</a></div>
<script>
const SHOP=__SHOP_JSON__,API='/api/chat/'+encodeURIComponent(SHOP),KEY='cobrito-chat:'+SHOP;
const $=id=>document.getElementById(id),log=$('log'),typing=$('typing'),ta=$('t'),btn=$('b');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=s=>esc(s).replace(/\\*([^*\\n]+)\\*/g,'<b>$1</b>').replace(/(https:\\/\\/[^\\s<]+)/g,'<a href="$1" target="_blank" rel="noopener">$1</a>');
function newSession(){const s=(crypto.randomUUID?crypto.randomUUID():Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join(''));localStorage.setItem(KEY,s);return s}
let session=localStorage.getItem(KEY)||newSession(),after='',waitingSince=0,fastUntil=0,timer=null,loaded=false;
function scroll(){log.scrollTop=log.scrollHeight}
function add(m){const d=document.createElement('div');d.className='m '+(m.role==='user'?'u':'a')+(/^✅/.test(m.text||'')?' ok':'');
let h='';if(m.image&&/^https:\\/\\//.test(m.image))h+=`<img src="${esc(m.image)}" alt="" loading="lazy" onload="scroll()">`;h+=fmt(m.text||'');d.innerHTML=h;log.insertBefore(d,typing);scroll()}
function setWaiting(on){waitingSince=on?Date.now():0;typing.style.display=on?'flex':'none';btn.disabled=on;if(on)scroll()}
async function poll(){clearTimeout(timer);try{const r=await fetch(`${API}?s=${session}&after=${after}`);if(r.ok){const d=await r.json();
for(const m of d.messages){after=m.id;if(m.role==='user'){if(!loaded)add(m);continue}add(m);if(!m.image&&waitingSince){setWaiting(false);fastUntil=Date.now()+8000}}
if(!loaded&&d.messages.length)$('chips')?.remove();loaded=true}}catch(e){}
if(waitingSince&&Date.now()-waitingSince>150000){setWaiting(false);add({role:'assistant',text:'No alcancé a responder 😅 ¿Me lo repites?'})}
timer=setTimeout(poll,(waitingSince||Date.now()<fastUntil)?1200:(document.hidden?15000:4000))}
async function send(text){text=text.trim();if(!text||waitingSince)return;$('chips')?.remove();add({role:'user',text});ta.value='';grow();setWaiting(true);
try{const r=await fetch(API,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({session,text})});
if(!r.ok){const d=await r.json().catch(()=>({}));setWaiting(false);add({role:'assistant',text:(typeof d.error==='string'?d.error:d.error?.message)||'No pude enviar tu mensaje, intenta de nuevo.'});return}}
catch(e){setWaiting(false);add({role:'assistant',text:'Sin conexión. Intenta de nuevo.'});return}poll()}
function grow(){ta.style.height='auto';ta.style.height=Math.min(ta.scrollHeight,120)+'px'}
function reset(){if(!confirm('¿Empezar una conversación nueva?'))return;newSession();location.reload()}
$('f').onsubmit=e=>{e.preventDefault();send(ta.value)};
ta.addEventListener('input',grow);ta.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send(ta.value)}});
document.querySelectorAll('#chips button').forEach(b=>b.onclick=()=>send(b.textContent));
document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll()});
poll();
</script></body></html>"""


def chat_page(shop: str, shop_name: str) -> str:
    import json as _json
    return (_CHAT_TEMPLATE.replace("__CSS__", _BASE_CSS)
            .replace("__SHOP_NAME__", _html.escape(shop_name))
            .replace("__SHOP_JSON__", _json.dumps(shop).replace("<", "\\u003c")))


_DOOR_TEMPLATE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0b1736">
<title>Cobro en la puerta · __APP__</title>
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js"></script>
<style>__CSS__
body{min-height:100vh;display:flex;flex-direction:column}
header{background:var(--navy);color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center}
header b{font-size:17px}header span{font-size:12px;color:#b7c0dc}
main{flex:1;padding:18px;max-width:520px;width:100%;margin:0 auto}
.card{background:#fff;border-radius:18px;padding:20px;box-shadow:0 1px 3px #0001;margin-bottom:14px}
.ord{font-size:14px;color:var(--muted)}.amt{font-size:44px;font-weight:800;margin:4px 0 6px;font-variant-numeric:tabular-nums}
.items{font-size:14px;color:#3b4560;margin:0;padding-left:18px}
.btn{display:block;width:100%;border:0;border-radius:14px;padding:17px;font:inherit;font-size:18px;font-weight:700;cursor:pointer;margin-top:10px}
.pri{background:var(--rosa);color:#fff}.sec{background:#fff;color:var(--navy);border:1.5px solid #d5d9e5}
.link{background:none;border:0;color:var(--muted);text-decoration:underline;font:inherit;font-size:14px;margin-top:14px;cursor:pointer;width:100%}
input{width:100%;font:inherit;font-size:22px;padding:14px;border:1.5px solid #d5d9e5;border-radius:12px;text-align:center;letter-spacing:.06em}
.wait{display:flex;gap:12px;align-items:center;background:#fff4d6;color:#7a5200;border-radius:14px;padding:14px 16px;font-weight:600}
.sp{width:20px;height:20px;border:3px solid #e8c36a;border-top-color:#7a5200;border-radius:50%;animation:r 1s linear infinite;flex:none}
@keyframes r{to{transform:rotate(360deg)}}
#qr{text-align:center}#qr img{width:100%;max-width:300px;height:auto}
.err{color:#b00045;font-weight:600;margin-top:10px}
.full{position:fixed;inset:0;display:none;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:24px;color:#fff;z-index:5}
.full.ok{background:var(--verde)}.full.done{background:var(--navy)}.full.no{background:#5b6275}
.full .big{font-size:76px;line-height:1}.full h1{font-size:34px;margin:14px 0 6px}.full p{font-size:19px;margin:0 0 6px;opacity:.95}
.full .btn{max-width:420px;background:#fff;color:var(--verde)}
</style></head><body>
<header><b>🚚 Cobro en la puerta</b><span>__APP__ · CoDi</span></header>
<main>
<div class="card"><div class="ord" id="shop">Cargando…</div><div class="amt" id="amt">—</div><ul class="items" id="items"></ul></div>
<div id="act"></div>
<div class="card" id="qrbox" style="display:none"><div id="qr"></div><p style="text-align:center;color:var(--muted);margin:10px 0 0">El cliente lo escanea desde la app de su banco</p></div>
<div class="err" id="err"></div>
<button class="link" id="refuse" onclick="refuse()">El cliente no recibió el paquete</button>
</main>
<div class="full ok" id="paid"><div class="big">✅</div><h1>¡Pagado!</h1><p id="paidmsg"></p><p><b>Entrega el paquete</b></p><button class="btn" onclick="deliver()">Confirmar entrega 📦</button></div>
<div class="full done" id="done"><div class="big">📦</div><h1>Entregado</h1><p id="donemsg"></p><p style="opacity:.75;font-size:15px">Pagado con CoDi y marcado como entregado en la tienda.</p></div>
<div class="full no" id="refused"><div class="big">↩️</div><h1>No entregado</h1><p>Regresa el paquete a la tienda.</p></div>
<script>
const TOKEN=__TOKEN_JSON__,API='/api/entrega/'+encodeURIComponent(TOKEN);
const $=id=>document.getElementById(id);let d=null,other=false,busy=false,timer=null;
const fmt=n=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN'}).format(Number(n||0));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function call(path,body){$('err').textContent='';busy=true;render();try{const r=await fetch(API+path,{method:body?'POST':'GET',headers:{'content-type':'application/json'},body:body?JSON.stringify(body):undefined});const j=await r.json();if(!r.ok)throw new Error(j.error?.message||'Error');d=j}catch(e){$('err').textContent=e.message}finally{busy=false;render()}}
function render(){if(!d)return;$('shop').textContent=`${d.shop_name} · Pedido ${d.name}`;$('amt').textContent=fmt(d.amount);
$('items').innerHTML=d.items.map(i=>`<li>${esc(i)}</li>`).join('');
const show=(id,on)=>$(id).style.display=on?'flex':'none';
show('paid',d.status==='PAID'&&!d.delivered);show('done',d.delivered);show('refused',d.refused&&d.status!=='PAID');
$('paidmsg').textContent=`${fmt(d.amount)} · ${d.name}`+(d.seconds_to_pay!=null?` · en ${d.seconds_to_pay} s`:'');
$('donemsg').textContent=`${d.name} · ${fmt(d.amount)}`;
if(d.status==='PAID'||d.refused){$('act').innerHTML='';$('qrbox').style.display='none';$('refuse').style.display='none';return}
let h='';if(d.push_sent_to)h+=`<div class="wait"><div class="sp"></div><div>Cobro enviado a ${esc(d.push_sent_to)}.<br><small style="font-weight:500">El cliente lo aprueba en la app de su banco…</small></div></div>`;
if(d.cod_phone&&!other)h+=`<button class="btn pri" ${busy?'disabled':''} onclick="charge()">📲 ${d.push_sent_to?'Reenviar':'Cobrar'} a ${esc(d.cod_phone)}</button><button class="link" onclick="other=true;render()">Usar otro celular</button>`;
else h+=`<div class="card" style="margin:10px 0 0"><input id="ph" inputmode="numeric" maxlength="14" placeholder="Celular del cliente"><button class="btn pri" ${busy?'disabled':''} onclick="charge($('ph').value)">📲 Enviar cobro CoDi</button></div>`;
h+=`<button class="btn sec" ${busy?'disabled':''} onclick="showQr()">🔳 Mostrar QR para escanear</button>`;
if($('act').dataset.h!==h){const keep=$('ph')?.value;$('act').innerHTML=h;$('act').dataset.h=h;if(keep&&$('ph'))$('ph').value=keep}
if(d.qr_string&&qrShown&&$('qr').dataset.s!==d.qr_string){const q=qrcode(0,'M');q.addData(d.qr_string);q.make();$('qr').innerHTML=q.createImgTag(7,8);$('qr').dataset.s=d.qr_string;$('qrbox').style.display='block'}}
let qrShown=false;
function charge(phone){call('/cobrar',{phone:phone||''})}
function showQr(){qrShown=true;call('/qr',{})}
function deliver(){call('/entregado',{})}
function refuse(){if(confirm('¿Marcar que el cliente no recibió el paquete?'))call('/rechazado',{})}
async function poll(){clearTimeout(timer);if(!busy){try{const r=await fetch(API);if(r.ok){d=await r.json();render()}}catch(e){}}
timer=setTimeout(poll,d&&d.status!=='PAID'&&(d.push_sent_to||qrShown)?2000:6000)}
poll();
</script></body></html>"""


def door_page(token: str) -> str:
    import json as _json
    return (_DOOR_TEMPLATE.replace("__CSS__", _BASE_CSS).replace("__APP__", APP_NAME)
            .replace("__TOKEN_JSON__", _json.dumps(token).replace("<", "\\u003c")))


_LABEL_TEMPLATE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Etiqueta __ORDER__ · __APP__</title>
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js"></script>
<style>__CSS__
body{background:#e9ebf1;padding:24px}.lab{width:4in;min-height:6in;background:#fff;margin:0 auto;border:2px dashed #b9bfcd;border-radius:12px;padding:.3in;display:flex;flex-direction:column;align-items:center;text-align:center}
.tag{background:var(--rosa);color:#fff;font-weight:800;border-radius:999px;padding:6px 14px;font-size:15px}
h1{font-size:30px;margin:14px 0 2px}.shop{color:var(--muted);font-size:15px}.amt{font-size:38px;font-weight:800;margin:8px 0}
#q img{width:2.6in;height:auto}.how{font-size:13px;color:#3b4560;margin-top:10px;line-height:1.5}
.bar{text-align:center;margin:18px}button{background:var(--navy);color:#fff;border:0;border-radius:10px;padding:12px 18px;font:inherit;font-weight:700;cursor:pointer}
@media print{body{background:#fff;padding:0}.bar{display:none}.lab{border:0;margin:0}}
</style></head><body>
<div class="bar"><button onclick="print()">🖨️ Imprimir etiqueta</button></div>
<div class="lab"><span class="tag">PAGA AL RECIBIR · CoDi</span><h1>Pedido __ORDER__</h1><div class="shop">__SHOP__</div>
<div class="amt">__AMOUNT__</div><div id="q"></div>
<div class="how"><b>Repartidor:</b> escanea este código con la cámara de tu celular para cobrar.<br>Entrega el paquete solo cuando tu pantalla diga <b>✅ Pagado</b>.</div></div>
<script>const q=qrcode(0,'M');q.addData(__URL_JSON__);q.make();document.getElementById('q').innerHTML=q.createImgTag(6,4);</script>
</body></html>"""


def label_page(url: str, shop_name: str, record: dict) -> str:
    import json as _json
    amount = f"${float(record.get('amount') or 0):,.2f} MXN"
    return (_LABEL_TEMPLATE.replace("__CSS__", _BASE_CSS).replace("__APP__", APP_NAME)
            .replace("__ORDER__", _html.escape(str(record.get("name", ""))))
            .replace("__SHOP__", _html.escape(shop_name)).replace("__AMOUNT__", amount)
            .replace("__URL_JSON__", _json.dumps(url).replace("<", "\\u003c")))
