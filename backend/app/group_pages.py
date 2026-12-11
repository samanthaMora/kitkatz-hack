"""Páginas públicas del pedido en grupo: la página propia de cada tienda y la página de cada grupo."""
import html as _html
import json as _json

APP = "Cobrito"

_CSS = """
:root{--navy:#0b1736;--ink:#1a2238;--muted:#6b7385;--line:#e6e8ef;--bg:#fbf7f2;--rosa:#e4007c;--rosa2:#fff0f7;
--verde:#0a9d63;--verde2:#e6f7ef;--amarillo:#ffc72c;--amar2:#fff6db}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg);-webkit-font-smoothing:antialiased}
a{color:inherit}button{font:inherit}
.nav{position:sticky;top:0;z-index:20;background:rgba(251,247,242,.92);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.nav .in{max-width:1080px;margin:0 auto;padding:12px 20px;display:flex;align-items:center;justify-content:space-between;gap:12px}
.brand{font-weight:800;font-size:18px;letter-spacing:-.01em}.brand small{display:block;font-weight:600;font-size:12px;color:var(--muted);letter-spacing:0}
.pill{display:inline-flex;align-items:center;gap:6px;background:#fff;border:1px solid var(--line);border-radius:999px;padding:6px 12px;font-size:13px;font-weight:600;color:var(--muted)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--rosa)}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;border:0;border-radius:14px;padding:15px 22px;font-weight:700;font-size:17px;cursor:pointer;text-decoration:none;transition:transform .08s}
.btn:active{transform:scale(.98)}.btn[disabled]{opacity:.45;cursor:not-allowed}
.pri{background:var(--rosa);color:#fff}.dark{background:var(--navy);color:#fff}.ghost{background:#fff;color:var(--navy);border:1.5px solid var(--line)}
.wa{background:#25d366;color:#fff}.full{width:100%}
.card{background:#fff;border-radius:20px;box-shadow:0 1px 2px #0b17360d,0 8px 24px #0b17360a;padding:22px}
label{display:block;font-size:13px;font-weight:700;color:var(--muted);margin:14px 0 6px}
input,select{width:100%;font:inherit;font-size:16px;padding:13px 14px;border:1.5px solid var(--line);border-radius:12px;background:#fff;color:var(--ink)}
input:focus,select:focus{outline:none;border-color:var(--rosa);box-shadow:0 0 0 3px #e4007c22}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}.err{color:#b00045;font-weight:600;margin-top:12px;min-height:1px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px}
.prod{background:#fff;border-radius:18px;overflow:hidden;box-shadow:0 1px 2px #0b17360d;display:flex;flex-direction:column}
.prod .img{aspect-ratio:1/1;background:#f1ece5 center/cover no-repeat;display:flex;align-items:center;justify-content:center;font-size:42px}
.prod .b{padding:12px 14px 14px;display:flex;flex-direction:column;gap:8px;flex:1}
.prod h4{margin:0;font-size:15px;line-height:1.3}.price{font-weight:800;font-size:17px}
.prod select{padding:8px 10px;font-size:14px}
.step{display:flex;align-items:center;justify-content:space-between;background:var(--bg);border-radius:12px;padding:4px;margin-top:auto}
.step button{width:40px;height:40px;border:0;border-radius:10px;background:#fff;font-size:22px;font-weight:700;cursor:pointer;color:var(--navy)}
.step button.add{background:var(--rosa);color:#fff}.step b{font-size:17px;min-width:30px;text-align:center}
.prod.on{box-shadow:0 0 0 2.5px var(--rosa)}
.toast{position:fixed;left:50%;top:16px;transform:translateX(-50%) translateY(-120%);background:var(--navy);color:#fff;padding:12px 18px;border-radius:14px;font-weight:700;z-index:50;transition:transform .3s;box-shadow:0 8px 24px #0003;max-width:92vw}
.toast.show{transform:translateX(-50%) translateY(0)}
footer{color:var(--muted);font-size:13px;text-align:center;padding:40px 20px 120px}
"""

_STORE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#fbf7f2">
<title>Pedido en grupo · __SHOP__</title>
<meta name="description" content="Pidan juntos en __SHOP__: cada quien elige lo suyo y paga su parte con CoDi. La tienda recibe un solo pedido, ya pagado.">
<meta property="og:title" content="Pidan juntos en __SHOP__"><meta property="og:description" content="Cada quien elige lo suyo y paga su parte con CoDi.">
<style>__CSS__
.hero{padding:56px 0 34px;display:grid;grid-template-columns:1.15fr .85fr;gap:36px;align-items:center}
.hero h1{font-size:clamp(36px,6vw,60px);line-height:1.02;letter-spacing:-.03em;margin:14px 0 16px}
.hero h1 em{font-style:normal;color:var(--rosa)}.lead{font-size:19px;line-height:1.55;color:#454d63;margin:0 0 24px;max-width:540px}
.chat{background:#fff;border-radius:24px;padding:18px;box-shadow:0 20px 50px #0b17361a;transform:rotate(1.5deg)}
.chat .h{display:flex;gap:10px;align-items:center;padding-bottom:12px;border-bottom:1px solid var(--line);margin-bottom:12px}
.av{width:34px;height:34px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-weight:800;color:#fff;font-size:14px;flex:none}
.bub{background:#f3f4f8;border-radius:16px 16px 16px 4px;padding:10px 13px;margin:8px 0;font-size:14.5px;max-width:88%}
.bub.me{background:#dcf8c6;margin-left:auto;border-radius:16px 16px 4px 16px}
.paid{display:flex;justify-content:space-between;align-items:center;background:var(--verde2);color:#05643f;border-radius:12px;padding:9px 12px;margin:6px 0;font-weight:700;font-size:14px}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:10px 0 48px}
.steps .card{padding:20px}.steps b{display:inline-flex;width:30px;height:30px;border-radius:50%;background:var(--rosa2);color:var(--rosa);align-items:center;justify-content:center;margin-bottom:8px}
.steps h3{margin:0 0 4px;font-size:17px}.steps p{margin:0;color:var(--muted);font-size:15px;line-height:1.45}
h2{font-size:28px;letter-spacing:-.02em;margin:0 0 6px}.sub{color:var(--muted);margin:0 0 18px}
.create{display:grid;grid-template-columns:.9fr 1.1fr;gap:28px;align-items:start;margin:56px 0 20px}
.why{list-style:none;padding:0;margin:18px 0 0}.why li{display:flex;gap:12px;margin:0 0 14px;font-size:16px;line-height:1.45}.why li span{font-size:22px}
@media(max-width:820px){.hero,.create{grid-template-columns:1fr}.steps{grid-template-columns:1fr}.chat{transform:none}.hero{padding-top:30px}}
</style></head><body>
<div class="nav"><div class="in"><div class="brand">__SHOP__<small>Pedido en grupo</small></div><span class="pill"><span class="dot"></span>Pagos con CoDi</span></div></div>
<div class="wrap">
<section class="hero"><div>
<span class="pill">🛍️ Para la oficina, la familia o los vecinos</span>
<h1>Pidan juntos.<br><em>Cada quien paga lo suyo.</em></h1>
<p class="lead">Arma un pedido en grupo en __SHOP__ y comparte el link. Cada quien elige lo suyo y le llega <b>su cobro CoDi</b> a la app de su banco. Nadie pone dinero por los demás, nadie persigue a nadie, y llega <b>un solo envío</b>.</p>
<a class="btn pri" href="#crear">Crear pedido en grupo →</a>
</div>
<div class="chat" aria-hidden="true">
<div class="h"><span class="av" style="background:#7c4dff">O</span><div><b>Oficina 🍱</b><div style="font-size:12px;color:var(--muted)">Ana, Luis, Caro, Beto</div></div></div>
<div class="bub"><b>Ana:</b> ¿Pedimos juntos? Aquí está el link, cada quien elige lo suyo 👇</div>
<div class="bub" style="color:var(--rosa);font-weight:600">🔗 Pedido en grupo · __SHOP__</div>
<div class="bub me">Listo, ya pagué mi parte 🙌</div>
<div class="paid"><span>✅ Luis pagó su parte</span><span>$185</span></div>
<div class="paid"><span>✅ Caro pagó su parte</span><span>$240</span></div>
</div></section>

<div class="steps">
<div class="card"><b>1</b><h3>Crea y comparte</h3><p>Pon a dónde se envía y manda el link al grupo de WhatsApp.</p></div>
<div class="card"><b>2</b><h3>Cada quien elige y paga</h3><p>Le llega su cobro CoDi al celular y lo aprueba con su huella. Sin tarjeta, sin capturas.</p></div>
<div class="card"><b>3</b><h3>Un solo pedido</h3><p>Cierras y la tienda recibe un pedido ya pagado, con lo de cada quien separado.</p></div>
</div>

<h2>Lo que puedes pedir</h2><p class="sub">Precios de la tienda, sin comisiones extra.</p>
<div class="grid" id="cat"><p class="sub">Cargando catálogo…</p></div>

<section class="create" id="crear"><div>
<h2>Crea tu pedido en grupo</h2><p class="sub">Toma 30 segundos. Tú también eliges lo tuyo después.</p>
<ul class="why">
<li><span>💸</span><div><b>Nadie pone dinero por los demás.</b> Cada quien paga exactamente lo suyo.</div></li>
<li><span>🔔</span><div><b>El cobro llega solo.</b> CoDi manda la solicitud a la app del banco: nada de pasar CLABEs.</div></li>
<li><span>👀</span><div><b>Ves en vivo quién ya pagó.</b> Se acabó el "¿quién me debe?".</div></li>
<li><span>📦</span><div><b>Un solo envío</b> para todos.</div></li></ul>
</div>
<form class="card" id="f" autocomplete="on">
<label for="t">¿Qué van a pedir?</label><input id="t" maxlength="60" placeholder="Ej. Despensa de la oficina">
<label for="o">Tu nombre</label><input id="o" maxlength="40" autocomplete="given-name" placeholder="Quien organiza" required>
<label for="a1">¿A dónde lo enviamos?</label><input id="a1" maxlength="120" autocomplete="address-line1" placeholder="Calle y número" required>
<input id="a2" maxlength="120" autocomplete="address-line2" placeholder="Colonia" style="margin-top:8px">
<div class="row" style="margin-top:8px"><input id="c" maxlength="60" autocomplete="address-level2" placeholder="Ciudad" required><input id="z" maxlength="5" inputmode="numeric" autocomplete="postal-code" placeholder="Código postal" required></div>
<select id="s" style="margin-top:8px" autocomplete="address-level1"><option value="">Estado</option></select>
<button class="btn pri full" style="margin-top:18px" id="go">Crear y compartir el link</button>
<div class="err" id="e"></div>
</form></section>
</div>
<footer>__APP__ · Pedido en grupo con CoDi para tiendas Shopify · <a href="/privacy">Aviso de privacidad</a></footer>
<script>
const SHOP=__SHOP_JSON__;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:Number(n)%1?2:0,maximumFractionDigits:2});
fetch('/api/grupo/'+SHOP).then(r=>r.json()).then(d=>{
  const ps=d.products||[];
  $('cat').innerHTML=ps.length?ps.slice(0,8).map(p=>{const min=Math.min(...p.variants.map(v=>+v.price));
    return `<div class="prod"><div class="img" style="${p.image?`background-image:url('${esc(p.image)}')`:''}">${p.image?'':'🛍️'}</div><div class="b"><h4>${esc(p.title)}</h4><div class="price">${p.variants.length>1?'desde ':''}${money(min)}</div></div></div>`}).join(''):'<p class="sub">La tienda aún no tiene productos.</p>';
  const s=$('s');Object.entries(d.states||{}).sort((a,b)=>a[1].localeCompare(b[1])).forEach(([k,v])=>{const o=document.createElement('option');o.value=k;o.textContent=v;s.appendChild(o)});
}).catch(()=>{$('cat').innerHTML='<p class="sub">No se pudo cargar el catálogo.</p>'});
$('f').onsubmit=async e=>{e.preventDefault();$('e').textContent='';$('go').disabled=true;
  try{const r=await fetch('/api/grupo/'+SHOP,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({
    title:$('t').value,organizer:$('o').value,address:{address1:$('a1').value,address2:$('a2').value,city:$('c').value,zip:$('z').value,province:$('s').value}})});
    const d=await r.json();if(!r.ok)throw new Error(d.error?.message||'No se pudo crear');
    localStorage.setItem('g:'+d.id+':admin',d.admin_key);localStorage.setItem('g:'+d.id+':name',$('o').value);location.href='/g/'+d.id;
  }catch(err){$('e').textContent=err.message;$('go').disabled=false}};
</script></body></html>"""

_GROUP = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#fbf7f2">
<title>__TITLE__ · Pedido en grupo</title>
<meta property="og:title" content="__TITLE__ · pedido en grupo en __SHOP__"><meta property="og:description" content="Elige lo tuyo y paga tu parte con CoDi desde la app de tu banco.">
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js"></script>
<style>__CSS__
main{max-width:760px;margin:0 auto;padding:18px 16px 140px}
.top h1{font-size:clamp(28px,6vw,40px);letter-spacing:-.02em;line-height:1.08;margin:6px 0 6px}
.meta{color:var(--muted);font-size:15px}.share{display:flex;gap:10px;margin-top:16px;flex-wrap:wrap}.share .btn{flex:1;min-width:150px;padding:13px 16px;font-size:16px}
.prog{display:flex;align-items:flex-end;justify-content:space-between;gap:10px;margin-bottom:12px}
.prog .big{font-size:36px;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums}.prog .small{color:var(--muted);font-weight:600}
.bar{height:10px;background:#f0ebe4;border-radius:99px;overflow:hidden}.bar i{display:block;height:100%;background:var(--verde);border-radius:99px;transition:width .5s}
.ppl{list-style:none;padding:0;margin:16px 0 0}.ppl li{display:flex;gap:12px;align-items:center;padding:12px 0;border-top:1px solid var(--line)}
.ppl .av{width:40px;height:40px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#fff;font-weight:800;flex:none}
.ppl .who{flex:1;min-width:0}.ppl .who b{display:block}.ppl .who span{color:var(--muted);font-size:13.5px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ppl .amt{font-weight:800;text-align:right;font-variant-numeric:tabular-nums}
.chip{display:inline-block;font-size:12px;font-weight:700;border-radius:99px;padding:3px 9px;margin-top:3px}
.chip.PAID{background:var(--verde2);color:#05643f}.chip.WAITING{background:var(--amar2);color:#7a5200}.chip.EXPIRED{background:#f0f1f5;color:var(--muted)}
.ppl li.new{animation:pop .9s}@keyframes pop{0%{background:#e6f7ef}100%{background:transparent}}
h2{font-size:22px;margin:28px 0 12px;letter-spacing:-.01em}
.wait{display:flex;gap:14px;align-items:center;background:var(--amar2);color:#5c3d00;border-radius:16px;padding:16px}
.sp{width:22px;height:22px;border:3px solid #e8c36a;border-top-color:#7a5200;border-radius:50%;animation:r 1s linear infinite;flex:none}@keyframes r{to{transform:rotate(360deg)}}
.ok{background:var(--verde);color:#fff;border-radius:20px;padding:22px;text-align:center}.ok .e{font-size:48px}.ok h3{margin:6px 0 4px;font-size:24px}.ok p{margin:0;opacity:.95}
.closed{background:var(--navy);color:#fff;border-radius:20px;padding:22px;text-align:center;margin-bottom:14px}.closed h3{margin:6px 0 4px;font-size:24px}
.links{display:flex;gap:16px;justify-content:center;margin-top:12px;flex-wrap:wrap}.links button{background:none;border:0;color:var(--navy);text-decoration:underline;cursor:pointer;font-size:15px}
#qr{text-align:center;margin-top:14px}#qr img{width:100%;max-width:260px;height:auto}
.dock{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid var(--line);padding:12px 16px calc(12px + env(safe-area-inset-bottom));z-index:30;display:none}
.dock .in{max-width:760px;margin:0 auto;display:flex;gap:12px;align-items:center}.dock .tot{flex:1}.dock .tot small{display:block;color:var(--muted);font-weight:600;font-size:13px}.dock .tot b{font-size:22px}
.sheet{position:fixed;inset:0;background:#0b173666;display:none;align-items:flex-end;justify-content:center;z-index:40}
.sheet .card{width:100%;max-width:520px;border-radius:24px 24px 0 0;padding:24px 20px calc(24px + env(safe-area-inset-bottom))}
.sheet ul{margin:6px 0 0;padding-left:18px;color:#454d63}
.adm{border:2px dashed #d9cfc2;background:transparent;box-shadow:none}
</style></head><body>
<div class="nav"><div class="in"><div class="brand" id="shopn">__SHOP__<small>Pedido en grupo</small></div><span class="pill"><span class="dot"></span>CoDi</span></div></div>
<main>
<section class="top"><span class="pill" id="badge">🛍️ Pedido en grupo</span><h1 id="title">__TITLE__</h1><div class="meta" id="meta">Cargando…</div>
<div class="share" id="share"><a class="btn wa" id="wa" target="_blank" rel="noopener">Compartir por WhatsApp</a><button class="btn ghost" id="copy">Copiar link</button></div></section>
<div id="closed"></div>
<section class="card" style="margin-top:18px"><div class="prog"><div><div class="big" id="tot">$0</div><div class="small" id="cnt">juntos</div></div><div class="small" id="cntp"></div></div><div class="bar"><i id="barv" style="width:0"></i></div><ul class="ppl" id="ppl"></ul></section>
<div id="mine"></div>
<div id="admin"></div>
<section id="shopsec" style="display:none"><h2>Elige lo tuyo</h2><div class="grid" id="cat"></div></section>
</main>
<div class="dock" id="dock"><div class="in"><div class="tot"><small>Tu parte</small><b id="sub">$0</b></div><button class="btn pri" id="cont">Pagar mi parte</button></div></div>
<div class="sheet" id="sheet"><form class="card" id="jf">
<h3 style="margin:0 0 4px;font-size:22px">Paga tu parte con CoDi</h3><div style="color:var(--muted)">Te llega el cobro a la app de tu banco. Lo apruebas y listo.</div>
<ul id="sumry"></ul>
<label for="nm">Tu nombre (lo verá el grupo)</label><input id="nm" maxlength="30" autocomplete="given-name" required>
<label for="ph">Tu celular (10 dígitos)</label><input id="ph" inputmode="tel" autocomplete="tel-national" maxlength="14" placeholder="55 1234 5678" required>
<button class="btn pri full" style="margin-top:18px" id="pay">Mandar cobro de <span id="pamt"></span></button>
<button type="button" class="btn ghost full" style="margin-top:8px" id="cancel">Seguir eligiendo</button>
<div class="err" id="je"></div></form></div>
<div class="toast" id="toast"></div>
<footer>__APP__ · Cada quien paga su parte con CoDi · <a href="/privacy">Aviso de privacidad</a></footer>
<script>
const GID=__GID_JSON__;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:Number(n)%1?2:0,maximumFractionDigits:2});
const COLORS=['#e4007c','#7c4dff','#0a9d63','#ff7a00','#1e88e5','#c2185b','#00897b','#6d4c41'];
const color=s=>COLORS[[...String(s)].reduce((a,c)=>a+c.charCodeAt(0),0)%COLORS.length];
const KM='g:'+GID+':m',KA='g:'+GID+':admin';
let mkey=localStorage.getItem(KM)||'',akey=localStorage.getItem(KA)||'';
let D=null,P=[],cart={},seen=null,left=0,lastQR='',busy=false,fast=0;
const H=()=>{const h={'content-type':'application/json'};if(mkey)h['x-member']=mkey;if(akey)h['x-admin']=akey;return h};
async function api(path,body){const r=await fetch('/api/g/'+GID+path,{method:body?'POST':'GET',headers:H(),body:body?JSON.stringify(body):undefined});
  const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error?.message||'Algo salió mal');return d}
function toast(t){const e=$('toast');e.textContent=t;e.classList.add('show');clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove('show'),3200)}
const url=location.origin+'/g/'+GID;
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(url);toast('🔗 Link copiado')}catch(_){prompt('Copia el link:',url)}};

function render(d){
  const first=!D;D=d;
  $('title').textContent=d.title;document.title=d.title+' · Pedido en grupo';
  $('meta').innerHTML=`Organiza <b>${esc(d.organizer)}</b>${d.city?' · Se envía a '+esc(d.city):''}`;
  $('wa').href='https://wa.me/?text='+encodeURIComponent(`🛍️ Armemos pedido juntos: «${d.title}» en ${d.shop_name}. Elige lo tuyo y paga tu parte con CoDi desde la app de tu banco 👉 ${url}`);
  const open=d.status==='OPEN';
  $('share').style.display=open?'':'none';
  $('badge').textContent=open?'🛍️ Pedido en grupo · abierto':'📦 Pedido en grupo · cerrado';
  // avance
  const people=d.members||[];const paid=people.filter(p=>p.status==='PAID'&&!p.late);
  $('tot').textContent=money(d.paid_total);$('cnt').textContent=paid.length===1?'pagado por 1 persona':`pagado por ${paid.length} personas`;
  $('cntp').textContent=people.length?`${paid.length} de ${people.length} pagaron`:'';
  $('barv').style.width=(people.length?Math.round(100*paid.length/people.length):0)+'%';
  const prev=seen;seen={};people.forEach(p=>seen[p.id]=p.status);
  $('ppl').innerHTML=people.length?people.map(p=>`<li class="${prev&&p.status==='PAID'&&prev[p.id]!=='PAID'?'new':''}"><span class="av" style="background:${color(p.name)}">${esc(p.name[0]||'?').toUpperCase()}</span>
    <div class="who"><b>${esc(p.name)}${p.me?' (tú)':''}</b><span>${esc(p.items.join(', '))}</span></div>
    <div class="amt">${money(p.amount)}<br><span class="chip ${p.status}">${p.status==='PAID'?(p.late?'Pagó tarde':'✅ Pagó'):p.status==='WAITING'?'⏳ Pagando…':'Sin pagar'}</span></div></li>`).join('')
    :'<li style="color:var(--muted)">Aún nadie se une. ¡Sé la primera persona!</li>';
  if(prev)people.forEach(p=>{if(p.status==='PAID'&&prev[p.id]&&prev[p.id]!=='PAID'&&!p.me)toast(`🎉 ${p.name} pagó su parte`)});
  // cerrado
  $('closed').innerHTML=open?'':`<div class="closed"><div style="font-size:44px">📦</div><h3>¡Pedido enviado a ${esc(d.shop_name)}!</h3><p>Pedido <b>${esc(d.order_name||'')}</b>, ya pagado, con lo de ${paid.length} ${paid.length===1?'persona':'personas'}. Un solo envío para todos.</p></div>`;
  renderMine(d);renderAdmin(d);
  const canShop=open&&!d.me;
  $('shopsec').style.display=canShop?'':'none';
  if(canShop&&first&&d.products)renderCatalog(d.products);
  if(d.products)P=d.products;
  updateDock();
}

let mineSig='';
function renderMine(d,force){
  const m=d.me;const el=$('mine');
  if(!m){el.innerHTML='';mineSig='';return}
  left=m.seconds_left||0;
  const sig=JSON.stringify([m.status,left>0,m.qr_string,m.phone,d.status,d.order_name]);
  if(sig===mineSig&&!force){tick();return}
  mineSig=sig;
  if(m.status==='PAID'){el.innerHTML=`<h2>Tu parte</h2><div class="ok"><div class="e">✅</div><h3>¡Pagaste tu parte!</h3><p>${money(m.amount)} · ${esc(m.lines.map(l=>l.qty+' × '+l.title).join(', '))}</p><p style="margin-top:8px">${d.status==='OPEN'?'Cuando '+esc(d.organizer)+' cierre el pedido, la tienda lo envía.':'Ya va en el pedido '+esc(d.order_name||'')+'.'}</p></div>`;lastQR='';return}
  if(d.status!=='OPEN'){el.innerHTML=`<h2>Tu parte</h2><div class="card">El pedido se cerró sin tu parte porque no se pagó a tiempo. No se te cobró nada.</div>`;return}
  const waiting=left>0;
  el.innerHTML=`<h2>Tu parte · ${money(m.amount)}</h2><div class="card">
   ${waiting?`<div class="wait"><div class="sp"></div><div><b>Revisa la app de tu banco</b><br>Te llegó el cobro CoDi${m.phone?' a '+esc(m.phone):''}. Vence en <b id="cd"></b>.</div></div>`
   :`<div class="wait" style="background:#f0f1f5;color:#454d63"><div>⌛</div><div><b>Tu cobro venció sin pagarse.</b><br>Pídelo de nuevo cuando estés lista o listo.</div></div>`}
   <div style="color:var(--muted);font-size:14px;margin-top:12px">${esc(m.lines.map(l=>l.qty+' × '+l.title+(l.variant?' ('+l.variant+')':'')).join(' · '))}</div>
   <button class="btn pri full" style="margin-top:14px" id="resend">${waiting?'Reenviar cobro a mi celular':'Mandar cobro a mi celular'}</button>
   <div class="links"><button id="showqr">¿Abriste esto en la computadora? Paga con QR</button><button id="other">Usar otro celular</button></div>
   <div id="qr"></div><div class="err" id="me"></div></div>`;
  $('resend').onclick=()=>act('/cobrar',{});
  $('showqr').onclick=()=>act('/qr',{});
  $('other').onclick=()=>{const p=prompt('Celular de 10 dígitos:');if(p)act('/cobrar',{phone:p})};
  if(m.qr_string){const q=qrcode(0,'M');q.addData(m.qr_string);q.make();$('qr').innerHTML=q.createImgTag(6,8)+'<div style="color:var(--muted);font-size:14px">Escanéalo desde la app de tu banco (CoDi)</div>'}
  tick();
}
async function act(path,body){if(busy)return;busy=true;try{render(await api(path,body));fast=Date.now()+60000;toast(path==='/qr'?'🔳 QR listo':'📲 Cobro enviado: revisa tu banco')}catch(e){const x=$('me');if(x)x.textContent=e.message}finally{busy=false}}
function tick(){const e=$('cd');if(e)e.textContent=Math.floor(left/60)+':'+String(left%60).padStart(2,'0')}
setInterval(()=>{if(left>0){left--;tick();if(left===0&&D)renderMine(D,true)}},1000);

let admSig='';
function renderAdmin(d){
  const el=$('admin');if(!d.admin||d.status!=='OPEN'){el.innerHTML='';admSig='';return}
  const people=d.members||[];const paid=people.filter(p=>p.status==='PAID').length;const waiting=people.filter(p=>p.status==='WAITING').length;
  const sig=paid+'/'+waiting+'/'+people.length;if(sig===admSig)return;admSig=sig;
  el.innerHTML=`<h2>Organizas tú</h2><div class="card adm"><div style="color:var(--muted)">Se envía a: <b style="color:var(--ink)">${esc(d.address||'')}</b></div>
   <p style="margin:12px 0 0">Cuando estén todos, cierra el pedido. La tienda recibe <b>un solo pedido ya pagado</b> con lo de quienes pagaron; a quien no pagó no se le cobra nada.</p>
   <button class="btn dark full" style="margin-top:14px" id="close" ${paid?'':'disabled'}>📦 Cerrar y mandar a ${esc(d.shop_name)} (${paid} ${paid===1?'parte pagada':'partes pagadas'})</button>
   ${waiting?`<div style="color:#7a5200;font-size:14px;margin-top:8px">⏳ ${waiting} ${waiting===1?'persona está':'personas están'} pagando ahorita.</div>`:''}
   <div class="err" id="ae"></div></div>`;
  $('close').onclick=async()=>{const pend=people.filter(p=>p.status!=='PAID').map(p=>p.name);
    if(!confirm(`¿Cerrar el pedido?\\n\\nEntra lo de ${paid} ${paid===1?'persona':'personas'}.`+(pend.length?`\\nQuedan fuera (no se les cobra): ${pend.join(', ')}`:'')))return;
    $('close').disabled=true;$('close').textContent='Mandando el pedido a la tienda…';
    try{render(await api('/cerrar',{}));toast('📦 ¡Pedido enviado a la tienda!')}catch(e){admSig='';renderAdmin(D);$('ae').textContent=e.message}};
}

function renderCatalog(ps){
  $('cat').innerHTML=ps.map((p,i)=>`<div class="prod" id="p${i}"><div class="img" style="${p.image?`background-image:url('${esc(p.image)}')`:''}">${p.image?'':'🛍️'}</div><div class="b">
    <h4>${esc(p.title)}</h4>${p.variants.length>1?`<select data-i="${i}">${p.variants.map(v=>`<option value="${esc(v.id)}">${esc(v.title)} · ${money(v.price)}</option>`).join('')}</select>`:''}
    <div class="price" id="pr${i}">${money(p.variants[0].price)}</div>
    <div class="step"><button type="button" data-i="${i}" data-d="-1" aria-label="Quitar">−</button><b id="q${i}">0</b><button type="button" class="add" data-i="${i}" data-d="1" aria-label="Agregar">+</button></div></div></div>`).join('');
  $('cat').querySelectorAll('select').forEach(s=>s.onchange=()=>{const i=+s.dataset.i;const v=ps[i].variants.find(v=>v.id===s.value);$('pr'+i).textContent=money(v.price);syncQty(i)});
  $('cat').querySelectorAll('.step button').forEach(b=>b.onclick=()=>{const i=+b.dataset.i;const vid=curVariant(i);cart[vid]=Math.max(0,Math.min(20,(cart[vid]||0)+(+b.dataset.d)));if(!cart[vid])delete cart[vid];syncQty(i);updateDock()});
}
function curVariant(i){const s=document.querySelector(`#p${i} select`);return s?s.value:P[i].variants[0].id}
function syncQty(i){const vid=curVariant(i);$('q'+i).textContent=cart[vid]||0;$('p'+i).classList.toggle('on',P[i].variants.some(v=>cart[v.id]))}
function cartLines(){const out=[];P.forEach(p=>p.variants.forEach(v=>{if(cart[v.id])out.push({p,v,qty:cart[v.id]})}));return out}
function updateDock(){const ls=cartLines();const tot=ls.reduce((a,l)=>a+l.qty*+l.v.price,0);
  $('dock').style.display=D&&D.status==='OPEN'&&!D.me&&ls.length?'block':'none';$('sub').textContent=money(tot);return tot}
$('cont').onclick=()=>{const ls=cartLines();const tot=updateDock();
  $('sumry').innerHTML=ls.map(l=>`<li>${l.qty} × ${esc(l.p.title)}${l.v.title?' ('+esc(l.v.title)+')':''} — ${money(l.qty*+l.v.price)}</li>`).join('');
  $('pamt').textContent=money(tot);$('nm').value=$('nm').value||localStorage.getItem(KA.replace('admin','name'))||'';$('sheet').style.display='flex';$('je').textContent=''};
$('cancel').onclick=()=>$('sheet').style.display='none';
$('sheet').onclick=e=>{if(e.target.id==='sheet')$('sheet').style.display='none'};
$('jf').onsubmit=async e=>{e.preventDefault();$('je').textContent='';$('pay').disabled=true;
  try{const d=await api('/unirme',{name:$('nm').value,phone:$('ph').value,lines:cartLines().map(l=>({variant_id:l.v.id,qty:l.qty}))});
    mkey=d.member_key;localStorage.setItem(KM,mkey);cart={};$('sheet').style.display='none';render(d);fast=Date.now()+90000;
    toast(d.warning?d.warning:'📲 Revisa la app de tu banco');scrollTo({top:0,behavior:'smooth'})}
  catch(err){$('je').textContent=err.message}finally{$('pay').disabled=false}};

async function poll(){try{const d=await api(D?'':'?catalog=1');render(d)}catch(e){if(!D)$('meta').textContent=e.message}
  const waitingMe=D&&D.me&&D.me.status!=='PAID'&&left>0;
  setTimeout(poll,document.hidden?8000:(waitingMe||Date.now()<fast?1500:3000))}
poll();
</script></body></html>"""

_MISSING = """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>No encontrado</title><style>__CSS__ main{max-width:520px;margin:12vh auto;padding:24px;text-align:center}</style></head><body>
<main><div style="font-size:54px">🛍️</div><h1>__MSG__</h1><p style="color:var(--muted)">Revisa que el link esté completo.</p></main></body></html>"""


def _j(value) -> str:
    return _json.dumps(value).replace("<", "\\u003c")


def group_store_page(shop: str, shop_name: str) -> str:
    return (_STORE.replace("__CSS__", _CSS).replace("__APP__", APP)
            .replace("__SHOP_JSON__", _j(shop.split(".")[0]))
            .replace("__SHOP__", _html.escape(shop_name)))


def group_page(gid: str, shop_name: str, title: str) -> str:
    return (_GROUP.replace("__CSS__", _CSS).replace("__APP__", APP).replace("__GID_JSON__", _j(gid))
            .replace("__TITLE__", _html.escape(title)).replace("__SHOP__", _html.escape(shop_name)))


def group_missing_page(message: str) -> str:
    return _MISSING.replace("__CSS__", _CSS).replace("__MSG__", _html.escape(message))
