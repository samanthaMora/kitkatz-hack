"""Páginas de la lista del súper de la casa: la página de la tienda y la app (chat + lista)."""
import html as _html
import json as _json

from .group_pages import _CSS

APP = "Cobrito"

_STORE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#fbf7f2">
<title>El súper de tu casa · __SHOP__</title>
<meta name="description" content="La lista del súper de tu casa en __SHOP__: díganle al asistente qué falta, pidan juntos y cada quien paga su parte con CoDi.">
<meta property="og:title" content="El súper de tu casa, platicando · __SHOP__"><meta property="og:description" content="Una lista compartida con un asistente de IA. Cada quien paga su parte con CoDi.">
<style>__CSS__
.hero{padding:52px 0 30px;display:grid;grid-template-columns:1.1fr .9fr;gap:36px;align-items:center}
.hero h1{font-size:clamp(36px,6vw,58px);line-height:1.03;letter-spacing:-.03em;margin:14px 0 16px}
.hero h1 em{font-style:normal;color:var(--rosa)}.lead{font-size:19px;line-height:1.55;color:#454d63;margin:0 0 24px;max-width:540px}
.phone{background:#fff;border-radius:28px;padding:16px;box-shadow:0 20px 50px #0b17361a;transform:rotate(1.5deg);max-width:380px;margin:0 auto}
.phone .h{display:flex;gap:10px;align-items:center;padding-bottom:12px;border-bottom:1px solid var(--line);margin-bottom:12px}
.av{width:34px;height:34px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-weight:800;color:#fff;font-size:14px;flex:none}
.bub{background:#f3f4f8;border-radius:16px 16px 16px 4px;padding:9px 12px;margin:7px 0;font-size:14.5px;max-width:86%}
.bub b{font-size:12.5px;display:block}.bub.me{background:#dcf8c6;margin-left:auto;border-radius:16px 16px 4px 16px}
.bub.ai{background:var(--rosa2);border:1px solid #ffd3e8}.note{text-align:center;font-size:12.5px;font-weight:700;color:#05643f;background:var(--verde2);border-radius:99px;padding:5px 10px;margin:8px auto;width:fit-content}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:10px 0 48px}
.steps .card{padding:20px}.steps b{display:inline-flex;width:30px;height:30px;border-radius:50%;background:var(--rosa2);color:var(--rosa);align-items:center;justify-content:center;margin-bottom:8px}
.steps h3{margin:0 0 4px;font-size:17px}.steps p{margin:0;color:var(--muted);font-size:15px;line-height:1.45}
h2{font-size:28px;letter-spacing:-.02em;margin:0 0 6px}.sub{color:var(--muted);margin:0 0 18px}
.create{display:grid;grid-template-columns:.9fr 1.1fr;gap:28px;align-items:start;margin:56px 0 20px}
.why{list-style:none;padding:0;margin:18px 0 0}.why li{display:flex;gap:12px;margin:0 0 14px;font-size:16px;line-height:1.45}.why li span{font-size:22px}
@media(max-width:820px){.hero,.create{grid-template-columns:1fr}.steps{grid-template-columns:1fr}.phone{transform:none}.hero{padding-top:28px}}
</style></head><body>
<div class="nav"><div class="in"><div class="brand">__SHOP__<small>El súper de tu casa</small></div><span class="pill"><span class="dot"></span>Pagos con CoDi</span></div></div>
<div class="wrap">
<section class="hero"><div>
<span class="pill">✨ Con asistente de inteligencia artificial</span>
<h1>La lista del súper de tu casa, <em>platicando.</em></h1>
<p class="lead">Compartan una sola lista con quienes viven contigo. Cualquiera escribe <b>"se acabó la leche"</b> y el asistente lo apunta. Cuando quieran, piden en __SHOP__ y a cada quien le llega <b>su cobro CoDi</b> a la app de su banco.</p>
<a class="btn pri" href="#crear">Crear la lista de mi casa →</a>
</div>
<div class="phone" aria-hidden="true">
<div class="h"><span class="av" style="background:#e4007c">🛒</span><div><b>Depa de Reforma</b><div style="font-size:12px;color:var(--muted)">Ana, Luis, Caro y el asistente</div></div></div>
<div class="bub"><b style="color:#7c4dff">Luis</b>se acabó la leche y ya no hay huevo</div>
<div class="bub ai"><b style="color:var(--rosa)">✨ Asistente</b>Listo, apunté leche y huevo. Van 6 productos, $214.</div>
<div class="bub me">agrega lo del desayuno ☕</div>
<div class="bub ai"><b style="color:var(--rosa)">✨ Asistente</b>Agregué café, pan y plátano.</div>
<div class="note">✅ Caro pagó su parte ($86)</div>
<div class="note">📦 ¡Listo el súper! Pedido #1042 pagado</div>
</div></section>

<div class="steps">
<div class="card"><b>1</b><h3>Crea tu casa y comparte el link</h3><p>Se abre desde el celular como una app. No hay nada que descargar.</p></div>
<div class="card"><b>2</b><h3>Díganle qué falta</h3><p>Por escrito o con foto de la lista del refri. El asistente encuentra los productos de la tienda y los apunta.</p></div>
<div class="card"><b>3</b><h3>Pidan y paguen con CoDi</h3><p>Uno paga todo, parejo o cada quien lo suyo. El cobro llega solo al banco de cada quien.</p></div>
</div>

<h2>Lo que hay en la tienda</h2><p class="sub">Precios de __SHOP__, sin comisiones extra.</p>
<div class="grid" id="cat"><p class="sub">Cargando catálogo…</p></div>

<section class="create" id="crear"><div>
<h2>Crea la lista de tu casa</h2><p class="sub">Toma 30 segundos.</p>
<ul class="why">
<li><span>🧾</span><div><b>Una sola lista para todos.</b> Adiós al papelito del refri y a los mensajes regados.</div></li>
<li><span>✨</span><div><b>El asistente entiende como hablan.</b> "Lo de siempre", "lo del desayuno", "mejor dos".</div></li>
<li><span>💸</span><div><b>Nadie persigue a nadie.</b> El cobro CoDi de cada quien llega a su banco, sin pasar CLABEs.</div></li>
<li><span>📦</span><div><b>Un solo pedido</b> llega pagado a la tienda.</div></li></ul>
</div>
<form class="card" id="f" autocomplete="on">
<label for="n">¿Cómo se llama tu casa?</label><input id="n" maxlength="40" placeholder="Ej. Depa de Reforma, Familia López">
<div class="row"><div><label for="o">Tu nombre</label><input id="o" maxlength="30" autocomplete="given-name" required></div>
<div><label for="ph">Tu celular (para tu cobro CoDi)</label><input id="ph" inputmode="tel" autocomplete="tel-national" maxlength="14" placeholder="10 dígitos" required></div></div>
<label for="a1">¿A dónde llega el súper?</label><input id="a1" maxlength="120" autocomplete="address-line1" placeholder="Calle y número" required>
<input id="a2" maxlength="120" autocomplete="address-line2" placeholder="Colonia" style="margin-top:8px">
<div class="row" style="margin-top:8px"><input id="c" maxlength="60" autocomplete="address-level2" placeholder="Ciudad" required><input id="z" maxlength="5" inputmode="numeric" autocomplete="postal-code" placeholder="Código postal" required></div>
<select id="s" style="margin-top:8px" autocomplete="address-level1"><option value="">Estado</option></select>
<button class="btn pri full" style="margin-top:18px" id="go">Crear mi casa</button>
<div class="err" id="e"></div>
</form></section>
</div>
<footer>__APP__ · La lista del súper de la casa, con CoDi, para tiendas Shopify · <a href="/privacy">Aviso de privacidad</a></footer>
<script>
const SHOP=__SHOP_JSON__;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:2,maximumFractionDigits:2});
fetch('/api/super/'+SHOP).then(r=>r.json()).then(d=>{
  const ps=d.products||[];
  $('cat').innerHTML=ps.length?ps.slice(0,12).map(p=>`<div class="prod"><div class="img" style="${p.image?`background-image:url('${esc(p.image)}')`:''}">${p.image?'':'🛒'}</div><div class="b"><h4>${esc(p.title)}</h4><div class="price">${money(Math.min(...p.variants.map(v=>+v.price)))}</div></div></div>`).join(''):'<p class="sub">La tienda aún no tiene productos.</p>';
  const s=$('s');Object.entries(d.states||{}).sort((a,b)=>a[1].localeCompare(b[1])).forEach(([k,v])=>{const o=document.createElement('option');o.value=k;o.textContent=v;s.appendChild(o)});
}).catch(()=>{$('cat').innerHTML='<p class="sub">No se pudo cargar el catálogo.</p>'});
$('f').onsubmit=async e=>{e.preventDefault();$('e').textContent='';$('go').disabled=true;
  try{const r=await fetch('/api/super/'+SHOP,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({
    name:$('n').value,person:$('o').value,phone:$('ph').value,address:{address1:$('a1').value,address2:$('a2').value,city:$('c').value,zip:$('z').value,province:$('s').value}})});
    const d=await r.json();if(!r.ok)throw new Error(d.error?.message||'No se pudo crear');
    localStorage.setItem('c:'+d.id+':k',d.key);location.href='/c/'+d.id;
  }catch(err){$('e').textContent=err.message;$('go').disabled=false}};
</script></body></html>"""

_APP = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-content"><meta name="theme-color" content="#0b1736">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Súper">
<title>__NAME__ · Lista del súper</title>
<meta property="og:title" content="Únete a la lista del súper de «__NAME__»"><meta property="og:description" content="Dile al asistente qué falta y paga tu parte con CoDi. Súper en __SHOP__.">
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js"></script>
<style>__CSS__
html,body{height:100%}body{background:#efe9e1;overflow:hidden}
#app{height:100dvh;display:flex;flex-direction:column;max-width:1100px;margin:0 auto;background:var(--bg)}
.hd{background:var(--navy);color:#fff;padding:calc(10px + env(safe-area-inset-top)) 14px 10px;display:flex;align-items:center;gap:12px}
.hd .ic{width:40px;height:40px;border-radius:50%;background:var(--rosa);display:flex;align-items:center;justify-content:center;font-size:20px;flex:none}
.hd .t{flex:1;min-width:0}.hd b{display:block;font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hd small{color:#b7c0dc;font-size:12.5px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hd button{background:#ffffff1f;color:#fff;border:0;border-radius:99px;padding:8px 14px;font-weight:700;font-size:14px;cursor:pointer}
.tabs{display:flex;background:#fff;border-bottom:1px solid var(--line)}
.tabs button{flex:1;background:none;border:0;padding:12px;font-weight:700;font-size:15px;color:var(--muted);border-bottom:3px solid transparent;cursor:pointer}
.tabs button.on{color:var(--rosa);border-color:var(--rosa)}.bdg{background:var(--rosa);color:#fff;border-radius:99px;font-size:12px;padding:1px 7px;margin-left:4px}
.cols{flex:1;display:flex;min-height:0}
.pane{flex:1;display:none;flex-direction:column;min-width:0;min-height:0}.pane.on{display:flex}
#log{flex:1;overflow-y:auto;padding:14px 12px 6px;background:#efe9e1;-webkit-overflow-scrolling:touch}
.m{max-width:84%;margin:4px 0;padding:8px 12px;border-radius:16px 16px 16px 4px;background:#fff;font-size:15.5px;line-height:1.4;box-shadow:0 1px 1px #0000000d;white-space:pre-wrap;word-wrap:break-word;width:fit-content}
.m .n{display:block;font-size:12.5px;font-weight:800;margin-bottom:1px}
.m.me{margin-left:auto;background:#dcf8c6;border-radius:16px 16px 4px 16px}
.m.ai{background:#fff;border:1.5px solid #ffd3e8}.m.ai .n{color:var(--rosa)}
.nt{margin:10px auto;width:fit-content;max-width:92%;text-align:center;background:#fff8;color:#454d63;border-radius:12px;padding:6px 12px;font-size:13px;font-weight:600}
.nt.ok{background:var(--verde2);color:#05643f}
.typ{display:none;gap:4px;align-items:center}.typ.on{display:flex}.typ i{width:7px;height:7px;border-radius:50%;background:#c9a;animation:b 1.2s infinite}.typ i:nth-child(2){animation-delay:.2s}.typ i:nth-child(3){animation-delay:.4s}
@keyframes b{0%,60%,100%{opacity:.3;transform:translateY(0)}30%{opacity:1;transform:translateY(-3px)}}
.chips{display:flex;gap:8px;overflow-x:auto;padding:8px 12px;background:#efe9e1;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.chips button{flex:none;background:#fff;border:1px solid var(--line);border-radius:99px;padding:8px 14px;font-size:14px;font-weight:600;color:var(--navy);cursor:pointer}
.cmp{display:flex;gap:8px;align-items:flex-end;padding:8px 10px calc(8px + env(safe-area-inset-bottom));background:#f6f1ea;border-top:1px solid var(--line)}
.cmp textarea{flex:1;resize:none;border:1.5px solid var(--line);border-radius:22px;padding:11px 16px;font:inherit;font-size:16px;max-height:110px;background:#fff}
.cmp textarea:focus{outline:none;border-color:var(--rosa)}
.cmp button,.cmp label{width:46px;height:46px;border-radius:50%;border:0;display:flex;align-items:center;justify-content:center;font-size:20px;cursor:pointer;flex:none;margin:0}
.cmp .snd{background:var(--rosa);color:#fff}.cmp .cam{background:#fff;border:1.5px solid var(--line)}
#items{flex:1;overflow-y:auto;padding:12px}
.it{display:flex;gap:12px;align-items:center;background:#fff;border-radius:16px;padding:10px;margin-bottom:8px;box-shadow:0 1px 2px #0b17360d}
.it .im{width:54px;height:54px;border-radius:12px;background:#f1ece5 center/cover no-repeat;flex:none;display:flex;align-items:center;justify-content:center;font-size:24px}
.it .w{flex:1;min-width:0}.it .w b{display:block;font-size:15px;line-height:1.25}.it .w span{color:var(--muted);font-size:13px}
.st{display:flex;align-items:center;gap:2px;background:var(--bg);border-radius:12px;padding:3px}
.st button{width:36px;height:36px;border:0;border-radius:9px;background:#fff;font-size:20px;font-weight:700;cursor:pointer;color:var(--navy)}.st b{min-width:26px;text-align:center}
.st button:disabled{opacity:.35}
.empty{text-align:center;color:var(--muted);padding:36px 18px}.empty .e{font-size:44px}
.foot{padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:#fff;border-top:1px solid var(--line)}
.foot .r{display:flex;align-items:center;gap:12px}.foot .tot{flex:1}.foot small{display:block;color:var(--muted);font-weight:600;font-size:13px}.foot .tot b{font-size:22px}
.lnk{background:none;border:0;color:var(--navy);font-weight:700;text-decoration:underline;cursor:pointer;font-size:14.5px;padding:8px 0}
#round{background:#fff;border-bottom:1px solid var(--line);max-height:46dvh;overflow-y:auto}
.rd{padding:12px 14px}.rd h3{margin:0 0 2px;font-size:16px}.rd .s{color:var(--muted);font-size:13px;margin-bottom:6px}
.sh{display:flex;align-items:center;gap:10px;padding:7px 0;border-top:1px solid var(--line)}
.sh .av{width:32px;height:32px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:14px;flex:none}
.sh .w{flex:1;min-width:0;font-weight:700}.sh .w small{display:block;font-weight:500;color:var(--muted);font-size:12.5px}
.chip{display:inline-block;font-size:12px;font-weight:700;border-radius:99px;padding:3px 9px}
.chip.PAID{background:var(--verde2);color:#05643f}.chip.WAITING{background:var(--amar2);color:#7a5200}.chip.EXPIRED{background:#f0f1f5;color:var(--muted)}
.mini{border:1.5px solid var(--line);background:#fff;border-radius:99px;padding:6px 12px;font-weight:700;font-size:13px;cursor:pointer;color:var(--navy)}
.mini.p{background:var(--rosa);border-color:var(--rosa);color:#fff}
.acts{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 2px}
.okc{background:var(--verde);color:#fff;padding:12px 14px;display:flex;gap:10px;align-items:center;font-weight:700}.okc button{margin-left:auto;background:#ffffff33;border:0;color:#fff;border-radius:99px;width:28px;height:28px;cursor:pointer}
#qr{text-align:center}#qr img{width:200px;height:200px}
.sheet{position:fixed;inset:0;background:#0b173680;display:none;align-items:flex-end;justify-content:center;z-index:40}.sheet.on{display:flex}
.sheet .card{width:100%;max-width:520px;border-radius:24px 24px 0 0;padding:22px 18px calc(22px + env(safe-area-inset-bottom));max-height:88dvh;overflow-y:auto}
.sheet h3{margin:0 0 4px;font-size:22px}.opt{display:flex;gap:12px;align-items:flex-start;border:2px solid var(--line);border-radius:16px;padding:14px;margin-top:10px;cursor:pointer}
.opt.on{border-color:var(--rosa);background:var(--rosa2)}.opt b{display:block}.opt span{color:var(--muted);font-size:14px}.opt .e{font-size:24px}
.cg{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:10px;margin-top:12px}
.cg .prod .b{padding:10px}.cg .prod h4{font-size:14px}.cg .prod button{border:0;background:var(--rosa);color:#fff;border-radius:10px;padding:9px;font-weight:700;cursor:pointer}
@media(min-width:900px){.tabs{display:none}.pane{display:flex!important}#pl{max-width:400px;border-left:1px solid var(--line)}}
</style></head><body>
<div id="app">
<div class="hd"><div class="ic">🛒</div><div class="t"><b id="hn">__NAME__</b><small id="hs">Súper en __SHOP__</small></div><button id="inv">Invitar</button></div>
<div id="round"></div>
<div class="tabs"><button class="on" data-t="pc">💬 Chat</button><button data-t="pl">🧺 Lista<span class="bdg" id="bdg" style="display:none"></span></button></div>
<div class="cols">
<div class="pane on" id="pc"><div id="log"><div class="m ai typ" id="typ"><i></i><i></i><i></i></div></div>
<div class="chips" id="chips"></div>
<form class="cmp" id="cmp"><label class="cam" title="Foto de la lista">📷<input type="file" id="file" accept="image/*" hidden></label><textarea id="tx" rows="1" maxlength="800" placeholder="Se acabó la leche…"></textarea><button class="snd" aria-label="Enviar">➤</button></form></div>
<div class="pane" id="pl"><div id="items"></div>
<div class="foot"><div class="r"><div class="tot"><small id="cnt">Lista vacía</small><b id="tot">$0.00</b></div><button class="btn pri" id="pay" disabled>Pedir y pagar</button></div>
<div style="display:flex;gap:16px"><button class="lnk" id="addc">＋ Agregar del catálogo</button><button class="lnk" id="usual" style="display:none">↻ Lo de siempre</button></div></div></div>
</div></div>

<div class="sheet" id="sjoin"><form class="card" id="jf"><h3>Únete a «<span id="jn"></span>»</h3><div style="color:var(--muted)" id="jw"></div>
<label for="jnm">Tu nombre</label><input id="jnm" maxlength="30" autocomplete="given-name" required>
<label for="jph">Tu celular (ahí te llega tu cobro CoDi)</label><input id="jph" inputmode="tel" autocomplete="tel-national" maxlength="14" placeholder="10 dígitos" required>
<button class="btn pri full" style="margin-top:18px">Entrar a la casa</button><div class="err" id="je"></div></form></div>

<div class="sheet" id="spay"><div class="card"><h3>Pedir el súper · <span id="ptot"></span></h3><div style="color:var(--muted)">¿Cómo lo pagan? A cada quien le llega su cobro CoDi a la app de su banco.</div>
<div id="opts"></div><div id="pphone"></div>
<button class="btn pri full" style="margin-top:16px" id="pgo">Mandar cobros</button><button class="btn ghost full" style="margin-top:8px" id="pno">Todavía no</button><div class="err" id="pe"></div></div></div>

<div class="sheet" id="scat"><div class="card"><h3>Catálogo</h3><div style="color:var(--muted)">Toca para agregar a la lista.</div><div class="cg" id="cg"></div>
<button class="btn ghost full" style="margin-top:14px" id="cno">Listo</button></div></div>
<div class="toast" id="toast"></div>
<script>
const CID=__CID_JSON__;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:2,maximumFractionDigits:2});
const COLORS=['#7c4dff','#0a9d63','#ff7a00','#1e88e5','#c2185b','#00897b','#6d4c41','#5e35b1'];
const color=s=>COLORS[[...String(s)].reduce((a,c)=>a+c.charCodeAt(0),0)%COLORS.length];
const KK='c:'+CID+':k';let key=localStorage.getItem(KK)||'';
let D=null,P=[],last=0,seen=new Set(),busy=false,fast=0,left=0,listSig='',roundSig='',mode='cada_quien',hideOrder=+localStorage.getItem('c:'+CID+':ho')||0;
const url=location.origin+'/c/'+CID;
function toast(t){const e=$('toast');e.textContent=t;e.classList.add('show');clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove('show'),3200)}
async function api(path,body){const h={'content-type':'application/json'};if(key)h['x-member']=key;
  const r=await fetch('/api/c/'+CID+path,{method:body?'POST':'GET',headers:h,body:body?JSON.stringify({...body,after:last}):undefined});
  const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error?.message||'Algo salió mal');return d}
async function act(path,body,okMsg){if(busy)return;busy=true;try{render(await api(path,body||{}));fast=Date.now()+60000;if(okMsg)toast(okMsg);return true}catch(e){toast('⚠️ '+e.message);return false}finally{busy=false}}

// pestañas
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tabs button').forEach(x=>x.classList.toggle('on',x===b));
  document.querySelectorAll('.pane').forEach(p=>p.classList.toggle('on',p.id===b.dataset.t));if(b.dataset.t==='pc')scrollEnd()});
const logEl=$('log');function scrollEnd(){logEl.scrollTop=logEl.scrollHeight}

$('inv').onclick=async()=>{const text=`🛒 Únete a la lista del súper de «${D?D.name:''}». Dile al asistente qué falta y cada quien paga su parte con CoDi:`;
  if(navigator.share){try{await navigator.share({title:'Lista del súper',text,url});return}catch(_){}}
  window.open('https://wa.me/?text='+encodeURIComponent(text+' '+url),'_blank')};

function render(d){
  if(d.key){key=d.key;localStorage.setItem(KK,key)}
  if(d.need_join){$('jn').textContent=d.name;$('jw').textContent=d.people.length?'Ya están: '+d.people.map(p=>p.name).join(', '):'';$('sjoin').classList.add('on');D=d;return}
  $('sjoin').classList.remove('on');const first=!D||D.need_join;D=d;if(d.products)P=d.products;
  $('hn').textContent=d.name;$('hs').textContent=`Súper en ${d.shop_name} · ${d.people.map(p=>p.name).join(', ')}`;
  // mensajes
  let added=false;const near=logEl.scrollHeight-logEl.scrollTop-logEl.clientHeight<120;
  (d.messages||[]).forEach(m=>{if(seen.has(m.ts))return;seen.add(m.ts);last=Math.max(last,m.ts);added=true;
    const el=document.createElement('div');
    if(m.role==='notice'){el.className='nt'+(/^(✅|📦)/.test(m.text)?' ok':'');el.textContent=m.text;if(!first&&/^(✅|📦|🧾)/.test(m.text))toast(m.text)}
    else{const mine=m.pid===d.me.id;el.className='m'+(m.role==='assistant'?' ai':mine?' me':'');
      const who=m.role==='assistant'?'✨ Asistente':mine?'':m.name;
      el.innerHTML=(who?`<span class="n" style="${m.role==='assistant'?'':'color:'+color(m.name)}">${esc(who)}</span>`:'')+(m.image?'📷 Foto de la lista'+(m.text?'\\n':''):'')+esc(m.text)}
    logEl.insertBefore(el,$('typ'))});
  $('typ').classList.toggle('on',!!d.typing);
  if(added&&(near||first))scrollEnd();if(d.typing&&near)scrollEnd();
  renderChips(d);renderList(d);renderRound(d);
}

function renderChips(d){const c=[];if(!d.round){if(d.usual&&!d.list.count)c.push('Lo de siempre');
  if(!d.list.count)c.push('Se acabó la leche y el huevo','Agrega lo del desayuno');else c.push('¿Qué llevamos en la lista?','Quita lo último que agregué')}
  const sig=c.join('|');const el=$('chips');if(el.dataset.s===sig)return;el.dataset.s=sig;el.style.display=c.length?'flex':'none';
  el.innerHTML=c.map(t=>`<button type="button">${esc(t)}</button>`).join('');el.querySelectorAll('button').forEach(b=>b.onclick=()=>send(b.textContent))}

function renderList(d){const l=d.list;const locked=!!d.round;const sig=JSON.stringify([l,locked,d.usual]);
  $('bdg').style.display=l.count?'':'none';$('bdg').textContent=l.count;
  $('cnt').textContent=l.count?`${l.count} ${l.count===1?'producto':'productos'} en la lista`:'Lista vacía';$('tot').textContent=money(l.total);
  $('pay').disabled=!l.count||locked;$('pay').textContent=locked?'Pagando…':'Pedir y pagar';
  $('usual').style.display=d.usual&&!locked?'':'none';$('addc').style.display=locked?'none':'';
  if(sig===listSig)return;listSig=sig;
  $('items').innerHTML=l.items.length?l.items.map(r=>`<div class="it"><div class="im" style="${r.image?`background-image:url('${esc(r.image)}')`:''}">${r.image?'':'🛒'}</div>
    <div class="w"><b>${esc(r.title)}${r.variant?' · '+esc(r.variant):''}</b><span>${money(r.price)} · ${esc(r.by.map(b=>b.name+(r.by.length>1||b.qty>1?' '+b.qty:'')).join(', '))}</span></div>
    <div class="st"><button data-v="${esc(r.variant_id)}" data-d="-1" ${locked?'disabled':''} aria-label="Quitar uno">−</button><b>${r.qty}</b><button data-v="${esc(r.variant_id)}" data-d="1" ${locked?'disabled':''} aria-label="Agregar uno">+</button></div></div>`).join('')
   :`<div class="empty"><div class="e">🧺</div><p><b>La lista está vacía</b></p><p>Dile al asistente qué falta en el chat, mándale foto de tu lista o agrega del catálogo.</p></div>`;
  $('items').querySelectorAll('.st button').forEach(b=>b.onclick=()=>act('/lista',{variant_id:b.dataset.v,delta:+b.dataset.d}))}

function renderRound(d){const el=$('round');const r=d.round;
  if(!r){roundSig='';const o=d.last_order;
    if(o&&o.at>hideOrder&&Date.now()/1000-o.at<6*3600){el.innerHTML=`<div class="okc">📦 <div>¡Listo el súper! Pedido ${esc(o.name||'')} · ${money(o.total)} pagado</div><button aria-label="Cerrar" id="ho">✕</button></div>`;
      $('ho').onclick=()=>{hideOrder=o.at;localStorage.setItem('c:'+CID+':ho',o.at);el.innerHTML=''}}
    else el.innerHTML='';return}
  const me=r.me;left=me?me.seconds_left||0:0;
  const sig=JSON.stringify([r.members,me&&[me.status,left>0,me.qr_string,me.phone]]);if(sig===roundSig){tick();return}roundSig=sig;
  const paid=r.members.filter(m=>m.status==='PAID').length;const waiting=r.members.some(m=>m.status==='WAITING');
  const MODE={uno:'paga una persona',parejo:'parejo entre todos',cada_quien:'cada quien lo suyo'}[r.mode]||'';
  el.innerHTML=`<div class="rd"><h3>🧾 Pagando el súper · ${money(r.total)}</h3><div class="s">${esc(MODE)} · ${paid} de ${r.members.length} ${r.members.length===1?'parte pagada':'partes pagadas'}. El pedido sale cuando ${r.mode==='cada_quien'?'paguen':'esté todo pagado'}.</div>
   ${r.members.map(m=>`<div class="sh"><span class="av" style="background:${color(m.name)}">${esc((m.name[0]||'?').toUpperCase())}</span>
     <div class="w">${esc(m.name)}${m.me?' (tú)':''}<small>${money(m.amount)}${m.me&&m.status==='WAITING'?' · revisa la app de tu banco · vence en <b id="cd"></b>':''}</small></div>
     ${m.status==='PAID'?'<span class="chip PAID">✅ Pagó</span>':m.me?`<button class="mini p" data-a="re">${m.status==='WAITING'?'Reenviar':'Mandar mi cobro'}</button>`:`<span class="chip ${m.status}">${m.status==='WAITING'?'⏳ Pagando':'Sin pagar'}</span><button class="mini" data-a="cv" data-p="${esc(m.id)}">Pagar su parte</button>`}</div>`).join('')}
   <div class="acts">${me&&me.status!=='PAID'?'<button class="mini" data-a="qr">Pagar con QR</button>':''}${paid===0?'<button class="mini" data-a="cx">Cancelar pedido</button>':''}${r.mode==='cada_quien'&&paid>0&&paid<r.members.length&&!waiting?'<button class="mini" data-a="cl">Mandar con lo pagado</button>':''}</div>
   <div id="qr"></div></div>`;
  el.querySelectorAll('[data-a]').forEach(b=>b.onclick=()=>{const a=b.dataset.a;
    if(a==='re')act('/cobrar',{},'📲 Cobro enviado: revisa tu banco');
    else if(a==='cv'){if(confirm('¿Mandar a tu celular el cobro de esta parte?'))act('/cobrar',{pid:b.dataset.p},'📲 Te mandamos su cobro')}
    else if(a==='qr')act('/qr',{},'🔳 QR listo');
    else if(a==='cx'){if(confirm('¿Cancelar el pedido? La lista se queda igual.'))act('/cancelar',{})}
    else if(a==='cl'){if(confirm('¿Mandar el pedido solo con lo de quienes ya pagaron?'))act('/cerrar',{})}});
  if(me&&me.qr_string&&me.status!=='PAID'){const q=qrcode(0,'M');q.addData(me.qr_string);q.make();$('qr').innerHTML=q.createImgTag(5,8)+'<div style="color:var(--muted);font-size:13px">Escanéalo desde la app de tu banco (CoDi)</div>'}
  tick()}
function tick(){const e=$('cd');if(e)e.textContent=Math.floor(left/60)+':'+String(left%60).padStart(2,'0')}
setInterval(()=>{if(left>0){left--;tick();if(left===0){roundSig='';if(D&&D.round)renderRound(D)}}},1000);

// chat
const tx=$('tx');function grow(){tx.style.height='auto';tx.style.height=Math.min(tx.scrollHeight,110)+'px'}tx.oninput=grow;
tx.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!/Mobi|Android|iPhone/i.test(navigator.userAgent)){e.preventDefault();$('cmp').requestSubmit()}};
async function send(text,image){text=(text||'').trim();if(!text&&!image)return;tx.value='';grow();
  $('typ').classList.add('on');scrollEnd();
  try{render(await api('/mensaje',{text,image}));fast=Date.now()+90000;scrollEnd()}catch(e){toast('⚠️ '+e.message);$('typ').classList.remove('on');if(!tx.value)tx.value=text}}
$('cmp').onsubmit=e=>{e.preventDefault();send(tx.value)};
$('file').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;toast('📷 Preparando la foto…');
  try{const b64=await shrink(f);await send(tx.value||'Esta es mi lista',b64)}catch(_){toast('⚠️ No se pudo leer la foto')}};
function shrink(file){return new Promise((ok,no)=>{const img=new Image();img.onload=()=>{let side=1280,q=.72,out='';
    for(let i=0;i<6;i++){const s=Math.min(1,side/Math.max(img.width,img.height));const c=document.createElement('canvas');c.width=Math.round(img.width*s);c.height=Math.round(img.height*s);
      c.getContext('2d').drawImage(img,0,0,c.width,c.height);out=c.toDataURL('image/jpeg',q).split(',')[1];if(out.length*0.75<300000)break;side*=.8;q-=.07}
    URL.revokeObjectURL(img.src);out.length*0.75<320000?ok(out):no()};img.onerror=no;img.src=URL.createObjectURL(file)})}

// lista
$('usual').onclick=()=>act('/siempre',{},'↻ Agregué lo de siempre');
$('addc').onclick=()=>{$('cg').innerHTML=P.map(p=>p.variants.map(v=>`<div class="prod"><div class="img" style="${p.image?`background-image:url('${esc(p.image)}')`:''}">${p.image?'':'🛒'}</div><div class="b"><h4>${esc(p.title)}${v.title?' · '+esc(v.title):''}</h4><div class="price">${money(v.price)}</div><button data-v="${esc(v.id)}">＋ Agregar</button></div></div>`).join('')).join('');
  $('cg').querySelectorAll('button').forEach(b=>b.onclick=async()=>{b.disabled=true;if(await act('/lista',{variant_id:b.dataset.v,delta:1})){b.textContent='✓ Agregado';setTimeout(()=>{b.textContent='＋ Agregar';b.disabled=false},900)}else b.disabled=false});
  $('scat').classList.add('on')};
$('cno').onclick=()=>$('scat').classList.remove('on');

// pagar
$('pay').onclick=()=>{const l=D.list,n=D.people.length,tot=Math.round(+l.total*100);const per={};
  l.items.forEach(r=>r.by.forEach(b=>{per[b.name]=(per[b.name]||0)+b.qty*+r.price}));
  const O=[['cada_quien','🙋','Cada quien lo suyo',Object.entries(per).map(([k,v])=>k+' '+money(v)).join(' · ')],
           ['parejo','⚖️',`Parejo entre ${n===1?'1 persona':'los '+n}`,tot<n?'El total es muy bajo para dividirlo':money(Math.floor(tot/n)/100)+(tot%n?' a '+money(Math.ceil(tot/n)/100):'')+' cada quien'],
           ['uno','💳','Yo pago todo',money(l.total)+' a mi celular']];
  if(n===1)mode='uno';
  const draw=()=>{$('opts').innerHTML=O.map(o=>`<div class="opt ${mode===o[0]?'on':''}" data-m="${o[0]}"><div class="e">${o[1]}</div><div><b>${esc(o[2])}</b><span>${esc(o[3])}</span></div></div>`).join('');
    $('opts').querySelectorAll('.opt').forEach(x=>x.onclick=()=>{mode=x.dataset.m;draw()});
    const miss=mode==='uno'?[]:D.people.filter(p=>!p.has_phone&&p.id!==D.me.id&&(mode==='parejo'||per[p.name])).map(p=>p.name);
    $('pe').textContent=miss.length?`Falta el celular de ${miss.join(', ')}: lo registran al entrar a la casa.`:''};
  draw();$('ptot').textContent=money(l.total);
  $('pphone').innerHTML=D.me.phone?'':'<label for="pph">Tu celular (10 dígitos)</label><input id="pph" inputmode="tel" maxlength="14" placeholder="Ahí te llega tu cobro CoDi">';
  $('spay').classList.add('on')};
$('pno').onclick=()=>$('spay').classList.remove('on');
$('pgo').onclick=async()=>{$('pgo').disabled=true;const body={mode};const ph=$('pph');if(ph&&ph.value)body.phone=ph.value;
  try{render(await api('/pagar',body));fast=Date.now()+120000;$('spay').classList.remove('on');toast('📲 Cobros enviados: revisen su banco')}catch(e){$('pe').textContent=e.message}finally{$('pgo').disabled=false}};
document.querySelectorAll('.sheet').forEach(s=>s.onclick=e=>{if(e.target===s&&s.id!=='sjoin')s.classList.remove('on')});

// unirse
$('jf').onsubmit=async e=>{e.preventDefault();$('je').textContent='';try{render(await api('/entrar',{name:$('jnm').value,phone:$('jph').value}));scrollEnd()}catch(err){$('je').textContent=err.message}};

async function poll(){if(!busy){try{render(await api(`?after=${last}${P.length?'':'&catalog=1'}`))}catch(e){if(!D)document.body.innerHTML='<p style="padding:40px;text-align:center">'+esc(e.message)+'</p>'}}
  const hot=D&&(D.typing||D.round||Date.now()<fast);setTimeout(poll,document.hidden?9000:hot?1600:3500)}
poll();
</script></body></html>"""

_MISSING = """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>No encontrado</title><style>__CSS__ main{max-width:520px;margin:12vh auto;padding:24px;text-align:center}</style></head><body>
<main><div style="font-size:54px">🛒</div><h1>__MSG__</h1><p style="color:var(--muted)">Revisa que el link esté completo.</p></main></body></html>"""


def _j(value) -> str:
    return _json.dumps(value).replace("<", "\\u003c")


def store_page(shop: str, shop_name: str) -> str:
    return (_STORE.replace("__CSS__", _CSS).replace("__APP__", APP)
            .replace("__SHOP_JSON__", _j(shop.split(".")[0])).replace("__SHOP__", _html.escape(shop_name)))


def app_page(cid: str, name: str, shop_name: str) -> str:
    return (_APP.replace("__CSS__", _CSS).replace("__CID_JSON__", _j(cid))
            .replace("__NAME__", _html.escape(name)).replace("__SHOP__", _html.escape(shop_name)))


def missing_page(message: str) -> str:
    return _MISSING.replace("__CSS__", _CSS).replace("__MSG__", _html.escape(message))
