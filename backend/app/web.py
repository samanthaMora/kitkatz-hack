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
<header><div><h1>__APP__ · Cobros CoDi con IA</h1><div class="sub">Checkout, WhatsApp y asistentes de IA: cobros instantáneos, sin comisiones.</div></div>
<button class="sec" onclick="openLive()">Abrir pantalla en vivo ↗</button></header>

<section class="grid g4" id="stats">
<div class="card stat hl"><div class="l">Cobrado con CoDi</div><div class="v" id="s-total">—</div></div>
<div class="card stat"><div class="l">Pagos confirmados</div><div class="v" id="s-count">—</div></div>
<div class="card stat"><div class="l">Comisiones ahorradas*</div><div class="v" id="s-fees">—</div></div>
<div class="card stat"><div class="l">Por canal</div><div class="v" style="font-size:14px;line-height:1.6" id="s-ch">—</div></div>
</section>
<div class="sub" style="margin:6px 2px 18px">*Contra una comisión típica de tarjeta en México (3.6% + $3 + IVA).</div>

<section class="grid g2">
<div class="card"><h2>Pagos recientes</h2><div id="payments"><div class="empty">Cargando…</div></div></div>
<div class="grid">
<div class="card"><h2>Configuración</h2><div id="setup"></div></div>
<div class="card"><h2>Ajustes</h2>
<form id="settings" onsubmit="return saveSettings(event)">
<label>API key de pey</label><input name="pey_api_key" autocomplete="off" placeholder="Pega tu API key">
<label>Secreto del webhook de pey</label><input name="pey_webhook_secret" autocomplete="off" placeholder="whsec_…">
<label>Nombre que usa el agente</label><input name="display_name" placeholder="Nombre de tu tienda">
<div class="row"><div><label>Envío (MXN)</label><input name="shipping_flat" placeholder="99.00"></div>
<div><label>Envío gratis desde</label><input name="free_shipping_over" placeholder="0 = nunca"></div></div>
<label>Dirección para recoger (opcional)</label><input name="pickup_address">
<label>WhatsApp de la tienda (para el QR de la pantalla en vivo)</label><input name="whatsapp_number" placeholder="52155… (sandbox de Twilio: 14155238886)">
<label>Código del sandbox de Twilio (opcional, p. ej. join palabra-clave)</label><input name="whatsapp_join_code" placeholder="join …">
<label>Instrucciones extra para el agente</label><textarea name="agent_instructions" placeholder="Ej. Somos artesanos de Puebla; tiempo de entrega 3-5 días."></textarea>
<div class="row" style="margin-top:14px"><button type="submit">Guardar</button><button type="button" class="sec" onclick="testPey()">Probar conexión con pey</button></div>
</form></div>
</div></section>
</main><div class="toast" id="toast"></div>
<script>
const fmt=n=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN'}).format(Number(n||0));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const CH={checkout:'Checkout',whatsapp:'WhatsApp',mcp:'Asistente IA'};
let data=null;
function toast(t){const e=document.getElementById('toast');e.textContent=t;e.style.display='block';setTimeout(()=>e.style.display='none',2600)}
async function api(path,opts={}){const token=await shopify.idToken();const r=await fetch(path,{...opts,headers:{'Authorization':'Bearer '+token,'Content-Type':'application/json'}});const j=await r.json();if(!r.ok)throw new Error(j.error?.message||'Error');return j}
function copy(t){navigator.clipboard.writeText(t);toast('Copiado ✓')}
function render(d){data=d;const s=d.stats;
document.getElementById('s-total').textContent=fmt(s.paid_total);
document.getElementById('s-count').textContent=s.paid_count;
document.getElementById('s-fees').textContent=fmt(s.fees_saved);
document.getElementById('s-ch').innerHTML=Object.entries(s.by_channel).map(([k,v])=>`${CH[k]}: <b>${v}</b>`).join('<br>');
const p=d.payments;document.getElementById('payments').innerHTML=!p.length?'<div class="empty">Aún no hay cobros. ¡Haz tu primera venta con CoDi!</div>':
`<table><tr><th>Pedido</th><th>Canal</th><th>Monto</th><th>Estado</th><th>Confirmación</th></tr>${p.map(x=>`<tr><td><b>${esc(x.name)}</b><div class="sub">${esc((x.items||[]).join(', '))}</div></td><td><span class="pill ch">${CH[x.channel]||esc(x.channel)}</span></td><td>${fmt(x.amount)}</td><td>${x.status==='PAID'?'<span class="pill ok">Pagado</span>':'<span class="pill pend">Pendiente</span>'}</td><td>${x.seconds_to_pay!=null?esc(x.seconds_to_pay)+' s':'—'}</td></tr>`).join('')}</table>`;
const u=d.urls,st=d.setup;const step=(done,title,body)=>`<div class="step"><div class="dot ${done?'done':''}">${done?'✓':''}</div><div><b>${title}</b><div class="sub">${body}</div></div></div>`;
document.getElementById('setup').innerHTML=
step(st.pey_api_key,'API key de pey',st.pey_api_key?`Conectada (${st.pey_key_source}).`:'Pégala en Ajustes. Se crea en portal.pey.mx → Developer.')+
step(st.pey_webhook_secret,'Webhook de pey',`En portal.pey.mx → Developer → ⚙️ de tu API key, registra:<br><span class="copy" onclick="copy('${u.pey_webhook}')">${esc(u.pey_webhook)}</span>`)+
step(false,'Método de pago en el checkout','En Shopify → Configuración → Pagos → Métodos de pago manuales, crea uno llamado <b>Paga con CoDi</b>.')+
step(st.whatsapp,'Vendedor por WhatsApp',st.whatsapp?(st.whatsapp_provider==='twilio'?`Activo vía Twilio. Webhook: <span class="copy" onclick="copy('${u.twilio_webhook}')">${esc(u.twilio_webhook)}</span>`:'Activo en tu número de WhatsApp Business.'):`Webhook de Twilio: <span class="copy" onclick="copy('${u.twilio_webhook}')">${esc(u.twilio_webhook)}</span> · o de Meta: <span class="copy" onclick="copy('${u.whatsapp_webhook}')">${esc(u.whatsapp_webhook)}</span>`)+
step(true,'Asistentes de IA (MCP)',`Cualquier asistente puede comprar aquí:<br><span class="copy" onclick="copy('${u.mcp}')">${esc(u.mcp)}</span>`);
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
<div class="tag">● En vivo · Pagos CoDi</div><h1 id="shop">—</h1>
<div class="big"><div class="k r"><div class="l">Cobrado con CoDi</div><div class="v" id="tot">$0</div></div>
<div class="k"><div class="l">Pagos</div><div class="v" id="cnt">0</div></div>
<div class="k"><div class="l">Comisiones ahorradas</div><div class="v" id="fee">$0</div></div></div>
<div class="feed" id="feed"></div></div>
<div class="side"><div class="qr"><div id="q"></div><h2>Cómprale a la IA 🤖</h2><p>Escanea, pide por WhatsApp y paga con CoDi</p></div>
<div class="how">1. Le escribes a la tienda por <b>WhatsApp</b><br>2. La IA te recomienda y arma tu pedido<br>3. Te llega un <b>cobro CoDi</b> a tu app bancaria<br>4. Lo apruebas con tu huella → <b>listo en segundos</b><br><span style="color:#b7c0dc;font-size:13px">La IA nunca toca tu dinero. Sin tarjetas, sin comisiones.</span></div></div></div>
<div class="banner" id="banner"><div>💸 ¡Pago recibido!<small id="bmsg"></small></div></div>
<script>
const fmt=n=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN',maximumFractionDigits:0}).format(Number(n||0));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const joinText=c=>{c=(c||'').trim();return !c?'Hola 👋 quiero comprar':(/^join /i.test(c)?c:'join '+c)};
const IC={checkout:'🛒',whatsapp:'💬',mcp:'🤖'},CH={checkout:'Tienda en línea',whatsapp:'WhatsApp + IA',mcp:'Asistente de IA'};
const parts=location.pathname.split('/');const shop=parts[parts.length-1];const t=new URLSearchParams(location.search).get('t');
let seen=null,qrDone=false;
function anim(el,to,money){const from=Number(el.dataset.v||0);el.dataset.v=to;const st=performance.now();const f=x=>{const p=Math.min(1,(x-st)/900);const v=from+(to-from)*(1-Math.pow(1-p,3));el.textContent=money?fmt(v):Math.round(v);if(p<1)requestAnimationFrame(f)};requestAnimationFrame(f)}
async function tick(){try{const r=await fetch(`/api/live/${shop}?t=${encodeURIComponent(t)}`);if(!r.ok)return;const d=await r.json();
document.getElementById('shop').textContent=d.shop_name;
if(!qrDone&&d.whatsapp_number){const q=qrcode(0,'M');q.addData('https://wa.me/'+d.whatsapp_number.replace(/\\D/g,'')+'?text='+encodeURIComponent(joinText(d.whatsapp_join_code)));q.make();document.getElementById('q').innerHTML=q.createImgTag(8,8);qrDone=true}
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
