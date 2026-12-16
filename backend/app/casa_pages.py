"""Páginas de la lista del súper de la casa: la portada con el directorio, la página de cada tienda y la app."""
import html as _html
import json as _json

from .group_pages import _CSS

APP = "Cobrito"

# Portada y página de tienda: cartel de calle en tonos de mercado (terracota, crema, maíz y oliva).
# Campos de color plano, titulares en minúsculas y bordes de 2 px.
_LCSS = """
:root{--tinta:#2B1D16;--tinta-2:#47332A;--barro:#B94B27;--barro-2:#9C3D1E;--barro-3:#FBE4D8;--barro-4:#E27B50;--maiz:#F2C04C;--maiz-2:#E0AC30;
--salvia:#DDE0B6;--crema:#FBF3E7;--crema-2:#F1E2CC;--blanco:#fff;--gris:#6B5A4E;--oliva:#5F6B2D;--borde:#E5D3BA;--trazo:#8A7566;--rojo:#A32A1C;
--m:clamp(16px,2.2vw,28px);--s-sec:clamp(56px,7vw,104px);--s-tit:clamp(24px,3vw,40px);--s-blo:clamp(16px,2vw,28px);
--sale:cubic-bezier(.2,.7,.1,1);color-scheme:light}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scrollbar-color:var(--tinta) var(--crema)}
body{margin:0;font:400 17px/1.55 'Archivo',system-ui,-apple-system,'Segoe UI',sans-serif;color:var(--tinta);background:var(--crema);-webkit-font-smoothing:antialiased}
img{max-width:100%;display:block}[hidden]{display:none!important}
h1,h2,h3,p,figure{margin:0}h1,h2{text-wrap:balance}p{text-wrap:pretty}
h2{font-weight:800;font-stretch:125%;letter-spacing:-.03em;line-height:.94;text-transform:lowercase}
a{color:inherit;text-underline-offset:3px}
:focus-visible{outline:3px solid var(--tinta);outline-offset:3px;border-radius:4px}
.oscuro :focus-visible{outline-color:var(--maiz)}
::selection{background:var(--maiz);color:var(--tinta)}
[id]{scroll-margin-top:16px}
.oculto{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.monto{font-variant-numeric:tabular-nums}

.btn{display:inline-flex;align-items:center;justify-content:center;min-height:60px;padding:0 26px;border-radius:8px;border:2px solid var(--tinta);
background:var(--maiz);color:var(--tinta);font-family:inherit;font-weight:700;font-size:1.15rem;line-height:1.1;text-decoration:none;text-align:center;cursor:pointer;
transition:background-color .15s,transform .1s}
.btn:hover{background:var(--maiz-2)}.btn:active{transform:translateY(1px)}.btn[disabled]{opacity:.6;cursor:progress}
.btn-chico{min-height:48px;padding:0 18px;font-size:1rem}

.barra{display:flex;align-items:center;gap:24px;padding:12px var(--m);background:var(--barro);color:var(--blanco)}
.logo{display:inline-flex;align-items:center;min-height:48px;font-weight:800;font-stretch:125%;font-size:1.6rem;letter-spacing:-.03em;text-decoration:none}
.barra nav{display:flex;gap:24px;margin-left:auto}
.barra nav a{display:inline-flex;align-items:center;min-height:48px;font-weight:700;text-decoration:none}
.barra nav a:hover{text-decoration:underline;text-decoration-thickness:2px}
.barra :focus-visible{outline-color:var(--blanco)}
.miscasas{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:10px var(--m);background:var(--maiz);color:var(--tinta);border-bottom:2px solid var(--tinta)}
.miscasas[hidden]{display:none}.miscasas strong{margin-right:4px;font-weight:800;font-stretch:112%}
.casa{display:inline-flex;align-items:stretch;background:var(--blanco);border:2px solid var(--tinta);border-radius:8px;overflow:hidden}
.casa a{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 12px;color:inherit;font-weight:700;text-decoration:none}.casa a:hover{text-decoration:underline;text-decoration-thickness:2px}
.casa button{width:44px;border:0;border-left:1.5px solid var(--trazo);background:none;color:var(--gris);font:inherit;font-size:1.3rem;line-height:1;cursor:pointer}.casa button:hover{background:var(--barro-3);color:var(--tinta)}

.portada{display:grid;grid-template-rows:1fr auto;min-height:min(calc(100svh - 72px),920px)}
.campo{display:grid;grid-template-columns:minmax(0,1fr) 42vw;background:var(--barro);color:var(--blanco)}
.titular{align-self:center;padding:7vh var(--m)}
.sello{display:inline-flex;align-items:center;gap:8px;min-height:36px;padding:0 14px;margin-bottom:clamp(18px,2.4vw,32px);border:2px solid currentColor;border-radius:999px;font-weight:700;font-size:15px}
.portada h1{font-size:clamp(44px,6.9vw,128px);font-weight:800;font-stretch:125%;line-height:.86;letter-spacing:-.035em;text-transform:lowercase;animation:sube .9s var(--sale) both}
.escena{display:grid;place-items:center;padding:clamp(24px,3.4vw,56px);background:var(--blanco);color:var(--tinta);animation:cortina 1.1s var(--sale) .15s both}
.chat{display:grid;gap:8px;width:min(100%,410px);padding:18px;background:var(--crema);border:2px solid var(--tinta);border-radius:10px;box-shadow:10px 10px 0 var(--tinta)}
.chat-cab{display:grid;padding-bottom:10px;margin-bottom:4px;border-bottom:2px dashed var(--borde)}
.chat-cab strong{font-size:1.15rem;font-stretch:112%;font-weight:800}.chat-cab small{font-size:14px;font-weight:500;color:var(--gris)}
.bur{justify-self:start;max-width:88%;padding:9px 12px;background:var(--blanco);border:1.5px solid var(--borde);border-radius:12px 12px 12px 3px;font-size:15.5px;line-height:1.35}
.bur b{display:block;font-size:12.5px;color:var(--gris)}
.bur.yo{justify-self:end;background:var(--maiz);border-color:var(--tinta);border-radius:12px 12px 3px 12px}
.bur.ia{background:var(--barro-3);border-color:#EFC2AC}.bur.ia b{color:var(--barro-2)}
.aviso{justify-self:center;padding:5px 12px;border-radius:999px;background:var(--crema-2);font-size:13px;font-weight:700}
.aviso.ok{background:var(--oliva);color:var(--blanco)}
.banda{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:var(--s-blo) 48px;padding:clamp(28px,3.4vw,52px) var(--m);background:var(--tinta);color:var(--crema)}
.banda p{max-width:50ch;font-size:clamp(18px,1.6vw,22px)}
.banda-acciones{display:flex;align-items:center;flex-wrap:wrap;gap:12px 20px}
.enlace{display:inline-flex;align-items:center;min-height:48px;font-weight:700}
@keyframes sube{from{opacity:0;transform:translateY(32px)}}
@keyframes cortina{from{clip-path:inset(0 0 100% 0)}to{clip-path:inset(0 0 0 0)}}

.pasos{padding:var(--s-sec) var(--m);background:var(--salvia)}
.pasos h2{font-size:clamp(40px,6vw,100px);margin-bottom:var(--s-tit)}
.pasos-cuerpo{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:var(--s-blo) clamp(32px,5vw,80px);align-items:stretch}
.pasos ol{display:grid;grid-template-rows:repeat(5,1fr);gap:8px;margin:0;padding:0;list-style:none}
.pasos li{display:grid;grid-template-columns:40px minmax(0,1fr) auto;align-items:center;gap:4px 16px;padding:14px 20px;border:2px solid var(--tinta);border-radius:6px}
.pasos li b{display:grid;place-items:center;width:40px;height:40px;border:2px solid currentColor;border-radius:50%;font-weight:800;font-stretch:112%}
.pasos li strong{display:block;font-size:clamp(17px,1.5vw,21px);line-height:1.2}
.pasos li span{display:block;margin-top:2px;font-size:15px;font-weight:500;line-height:1.35}
.pasos li em{padding:4px 10px;border:2px solid currentColor;border-radius:999px;font-style:normal;font-weight:700;font-size:14px;white-space:nowrap}
.pantalla{position:relative;min-height:420px;overflow:hidden;background:var(--blanco);border:2px solid var(--tinta);border-radius:6px}
.esc{position:absolute;inset:0;display:grid;align-content:center;gap:12px;padding:clamp(20px,3vw,32px);opacity:0}
.eti{font-size:14px;font-weight:700;color:var(--gris)}
.grande{font-size:clamp(1.8rem,3vw,2.6rem);font-weight:800;font-stretch:112%;line-height:1}
.liga{display:flex;align-items:center;min-height:56px;padding:0 16px;border:1.5px solid var(--trazo);border-radius:6px;font-size:19px;font-weight:500}
.gente{display:flex;align-items:center;gap:6px;font-weight:700}
.gente i{display:grid;place-items:center;width:34px;height:34px;margin-right:-12px;border:2px solid var(--blanco);border-radius:50%;background:var(--tinta);color:var(--blanco);font-style:normal;font-size:14px}
.gente i:nth-child(2){background:var(--barro)}.gente i:nth-child(3){background:var(--oliva);margin-right:6px}
.fila{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:10px 0;border-bottom:2px dashed var(--borde)}
.fila small{display:block;font-size:14px;font-weight:500;color:var(--gris)}
.tot{display:flex;justify-content:space-between;align-items:baseline;padding-top:4px;font-size:1.8rem;font-weight:800;font-stretch:112%}
.esc-banco{background:var(--tinta);color:var(--crema)}.esc-banco .eti{color:var(--maiz)}
.cobro{display:grid;gap:4px;padding:18px;border-radius:6px;background:var(--blanco);color:var(--tinta)}
.cobro strong{font-size:2.6rem;font-weight:800;font-stretch:112%;line-height:1}.cobro small{font-size:14px;font-weight:500;color:var(--gris)}
.bt{display:grid;place-items:center;min-height:56px;border:2px solid var(--tinta);border-radius:8px;background:var(--maiz);color:var(--tinta);font-weight:700;font-size:1.1rem}
.esc-pagado{justify-items:center;text-align:center;background:var(--oliva);color:var(--blanco)}
.pag{font-size:2rem;font-weight:800;font-stretch:112%}.pag-m{font-size:3.4rem;font-weight:800;font-stretch:125%;line-height:1}
@media (prefers-reduced-motion:no-preference){
.esc{animation:escena 15s linear infinite;animation-delay:calc(var(--i)*3s)}
.pasos li{animation:paso 15s linear infinite;animation-delay:calc(var(--i)*3s)}
.pasos-cuerpo:hover *{animation-play-state:paused}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{animation:none!important;transition:none!important}
.esc-pagado{opacity:1}.pasos li:last-child{background:var(--tinta);color:var(--crema)}}
@keyframes escena{0%{opacity:0}3%,19%{opacity:1}22%,100%{opacity:0}}
@keyframes paso{0%,19%{background:var(--tinta);color:var(--crema)}22%,100%{background:transparent;color:var(--tinta)}}

.reparto{padding:var(--s-sec) var(--m);background:var(--tinta);color:var(--crema)}
.linea{display:flex;align-items:flex-end;min-height:2em;font-size:clamp(34px,5.4vw,88px);font-weight:800;font-stretch:112%;line-height:1;letter-spacing:-.03em;text-wrap:balance}
.opciones{display:flex;flex-wrap:wrap;gap:10px;margin:var(--s-tit) 0 0;padding:0;border:0}
.opciones legend{padding:0;margin-bottom:12px;font-weight:700;font-size:18px;color:var(--maiz)}
.opciones input{position:absolute;opacity:0;width:1px;height:1px}
.opciones span{display:inline-flex;align-items:center;min-height:52px;padding:0 20px;border:2px solid var(--crema);border-radius:6px;font-size:17px;font-weight:700;cursor:pointer;transition:background-color .15s,color .15s}
.opciones label:hover span{background:var(--tinta-2)}
.opciones input:checked+span{background:var(--maiz);border-color:var(--maiz);color:var(--tinta)}
.opciones input:focus-visible+span{outline:3px solid var(--crema);outline-offset:3px}
.respuesta{display:grid;grid-template-columns:minmax(0,560px) minmax(0,1fr);gap:var(--s-blo) clamp(40px,5vw,72px);align-items:start;margin-top:var(--s-tit)}
.ticket{padding:24px 26px 20px;border-radius:6px;background:var(--blanco);color:var(--tinta)}
.ticket header{display:grid;gap:2px;padding-bottom:14px;margin-bottom:4px;border-bottom:2px dashed var(--borde)}
.ticket header strong{font-size:1.2rem}.ticket header span{font-size:14px;font-weight:700;color:var(--oliva)}
.ticket ul{margin:0;padding:0;list-style:none}
.ticket li,.ticket .total{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding-block:10px}
.ticket small{display:block;font-size:14px;font-weight:500;color:var(--gris)}
.ticket .nada{color:var(--gris);font-weight:500}
.ticket .total{padding-top:12px;border-top:2px dashed var(--borde);font-size:1.6rem;font-weight:800;font-stretch:112%}
.lado{display:grid;gap:var(--s-blo);align-content:start;justify-items:start}
.nota{max-width:44ch;font-size:18px;line-height:1.5}

.cat h2{font-size:clamp(40px,6vw,100px)}
.sub{max-width:52ch;margin:16px 0 var(--s-tit);font-size:clamp(18px,1.6vw,22px)}

.cat{padding:var(--s-sec) var(--m)}
.prods{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.prod{display:grid;align-content:start;overflow:hidden;background:var(--blanco);border:2px solid var(--tinta);border-radius:6px}
.prod img,.prod i{width:100%;aspect-ratio:1;object-fit:cover;background:var(--crema-2)}
.prod div{display:grid;gap:2px;padding:10px 12px 12px;border-top:2px solid var(--tinta)}
.prod b{font-size:15px;line-height:1.25}.prod span{font-size:1.15rem;font-weight:800;font-stretch:112%}

.dudas{padding:var(--s-sec) var(--m);background:var(--blanco)}
.dudas>*{max-width:920px;margin-inline:auto}
.dudas h2{font-size:clamp(40px,4.6vw,76px);margin-bottom:var(--s-tit)}
.dudas details{--bg:var(--crema-2);--fg:var(--tinta);margin-top:8px;border-radius:6px;background:var(--bg);color:var(--fg)}
.dudas details:nth-of-type(3n+2){--bg:var(--maiz)}
.dudas details:nth-of-type(3n){--bg:var(--tinta);--fg:var(--crema)}
.dudas summary{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:72px;padding:16px 24px;font-size:20px;font-weight:700;line-height:1.25;cursor:pointer;list-style:none}
.dudas summary::-webkit-details-marker{display:none}
.dudas summary::after{content:'+';flex:none;font-size:30px;font-weight:800;line-height:1}
.dudas details[open] summary::after{content:'\\2212'}
.dudas summary:hover{text-decoration:underline;text-underline-offset:4px}
.dudas details p{max-width:58ch;padding:0 24px 24px;font-size:18px;line-height:1.5}
.dudas details:nth-of-type(3n) :focus-visible{outline-color:var(--maiz)}

.mosaico{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-auto-rows:clamp(84px,7.2vw,108px);gap:12px;padding:var(--s-sec) var(--m)}
.loseta{padding:clamp(22px,2.4vw,36px);overflow:hidden;border-radius:6px}
.l-titulo{grid-column:1/7;grid-row:1/4;display:flex;flex-direction:column;justify-content:flex-end;background:var(--crema-2)}
.l-titulo h2{margin-bottom:16px;font-size:clamp(38px,4.4vw,74px)}
.l-titulo p{max-width:30ch;font-size:clamp(18px,1.6vw,22px)}
.l-panel{grid-column:7/13;grid-row:1/6;display:grid;align-content:center;justify-items:center;gap:14px;background:var(--tinta);color:var(--crema)}
.l-panel figcaption{order:-1;font-size:16px}
.panel{width:min(100%,400px);padding:18px 20px;border-radius:6px;background:var(--blanco);color:var(--tinta)}
.panel p{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding-block:8px}
.panel-cab{padding-bottom:12px!important;border-bottom:2px dashed var(--borde)}
.panel-cab strong{font-size:1.1rem}.panel-cab span{font-size:14px;font-weight:700;color:var(--oliva)}
.panel small{display:block;font-size:14px;font-weight:500;color:var(--gris)}
.panel-total{font-size:1.35rem;font-weight:800;font-stretch:112%}
.panel-estado{position:relative;display:block!important;height:48px;margin-top:4px;padding:0!important;overflow:hidden;border-radius:6px;font-size:15px;font-weight:700}
.panel-estado span{position:absolute;inset:0;display:grid;place-items:center;padding:0 12px;text-align:center;opacity:0}
.panel-estado .e1{background:var(--crema-2);opacity:1}.panel-estado .e2{background:var(--maiz)}.panel-estado .e3{background:var(--oliva);color:var(--blanco)}
@media (prefers-reduced-motion:no-preference){
.panel-estado .e1{animation:estado1 10s linear infinite}.panel-estado .e2{animation:estado2 10s linear infinite}.panel-estado .e3{animation:estado3 10s linear infinite}}
@media (prefers-reduced-motion:reduce){.panel-estado .e1{opacity:0}.panel-estado .e3{opacity:1}}
@keyframes estado1{0%,26%{opacity:1}28%,96%{opacity:0}100%{opacity:1}}
@keyframes estado2{0%,26%{opacity:0}28%,54%{opacity:1}56%,100%{opacity:0}}
@keyframes estado3{0%,54%{opacity:0}56%,94%{opacity:1}96%,100%{opacity:0}}
.l-cifra{grid-column:1/4;grid-row:4/7;display:flex;flex-direction:column;justify-content:space-between;background:var(--barro);color:var(--blanco)}
.cifra{font-size:clamp(72px,7vw,120px);font-weight:800;font-stretch:125%;line-height:.86;letter-spacing:-.03em}
.l-cifra p:last-child{font-size:17px;font-weight:700}
.l-lista{grid-column:4/7;grid-row:4/7;background:var(--oliva);color:var(--blanco)}
.loseta h3{margin-bottom:12px;font-size:17px;font-weight:700}
.l-lista ul{margin:0;padding:0;list-style:none;font-size:clamp(17px,1.5vw,20px);font-weight:700;line-height:1.5}
.l-alta{grid-column:7/13;grid-row:6/9;display:grid;align-content:center;background:var(--blanco);box-shadow:inset 0 0 0 2px var(--tinta)}
.l-alta ol{display:grid;gap:6px;margin:0;padding-left:1.2em;font-size:clamp(17px,1.5vw,20px);font-weight:500}
.l-alta li::marker{font-weight:800}
.l-a,.l-b{display:grid;align-content:center}
.l-a p,.l-b p{max-width:22ch;font-size:clamp(19px,1.8vw,26px);font-weight:700;line-height:1.15;letter-spacing:-.01em}
.l-a{grid-column:1/4;grid-row:7/9;background:var(--tinta);color:var(--crema)}
.l-b{grid-column:4/7;grid-row:7/9;background:var(--maiz)}

.cierre{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:0 24px;align-items:start;padding:var(--s-sec) var(--m);background:var(--barro);color:var(--blanco)}
.cierre-texto{grid-column:1/7}
.cierre-texto h2{margin-bottom:20px;font-size:clamp(52px,6.6vw,108px)}
.cierre-texto p{max-width:34ch;font-size:20px}
.dialogo{grid-column:8/13;justify-self:end;display:grid;gap:18px;width:min(100%,480px);padding:clamp(20px,2.4vw,28px);background:var(--blanco);color:var(--tinta);border:2px solid var(--tinta);border-radius:8px;box-shadow:10px 10px 0 var(--tinta)}
.dialogo-titulo{font-size:1.35rem;font-weight:800;font-stretch:112%}
.dialogo ol{display:grid;gap:8px;margin:0;padding-left:1.2em;font-size:17px}.dialogo li::marker{font-weight:800}
.dialogo .btn{width:100%}
.dialogo label{display:block;margin-bottom:6px;font-size:15px;font-weight:700}
.dialogo input,.dialogo select{width:100%;min-height:52px;padding:0 14px;background:var(--blanco);color:var(--tinta);border:1.5px solid var(--trazo);border-radius:6px;font:inherit}
.dialogo form{display:grid;gap:14px}
.elige{display:grid;gap:8px;min-width:0;margin:0;padding:0;border:0}
.elige legend,.paso-f{padding:0;margin-bottom:8px;font-size:1.05rem;font-weight:800;font-stretch:112%}
.paso-f{margin:6px 0 -4px}
.elige-ops{display:grid;gap:8px}
.dialogo label.op{position:relative;display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:12px;margin:0;padding:10px 12px;border:2px solid var(--borde);border-radius:8px;font-weight:400;cursor:pointer;transition:background-color .15s,border-color .15s}
.dialogo .op input{position:absolute;opacity:0;width:1px;height:1px;min-height:0}
.op:has(input:checked){border-color:var(--tinta);background:var(--maiz)}
.op:has(input:focus-visible){outline:3px solid var(--tinta);outline-offset:2px}
.op .fotos{display:flex;gap:4px}
.op .fotos img,.op .fotos i{width:42px;height:42px;border-radius:4px;object-fit:cover;background:var(--crema-2)}
.op strong{display:block;font-size:1.05rem;line-height:1.2}
.op small{display:block;font-size:14px;font-weight:500;color:var(--gris)}
.op:has(input:checked) small{color:var(--tinta)}
.op:has(input:checked) strong::after{content:'Elegida';margin-left:8px;padding:1px 7px;border-radius:99px;background:var(--tinta);color:var(--maiz);font-size:12px;font-weight:700;font-stretch:100%;vertical-align:2px}
.op::after{content:'';width:22px;height:22px;border:2px solid var(--trazo);border-radius:50%}
.op:has(input:checked)::after{border-color:var(--tinta);background:var(--tinta);box-shadow:inset 0 0 0 4px var(--maiz)}
.pista{font-size:14px;font-weight:500;color:var(--gris)}
.par{display:grid;grid-template-columns:1fr 1fr;gap:8px;align-items:end}.pila{display:grid;gap:8px}
.err{color:var(--rojo);font-weight:700;font-size:15px}.err:empty{display:none}

.pie{padding:40px var(--m) 24px;background:var(--tinta);color:var(--crema)}
.marca{overflow:hidden;color:var(--barro-4);font-size:min(19.5vw,34svh);font-weight:800;font-stretch:125%;line-height:.8;letter-spacing:-.045em;text-transform:lowercase}
.pie-cols{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;margin-top:32px;font-size:16px;line-height:1.5}
.pie-cols nav{grid-column:1/8;display:flex;flex-wrap:wrap;gap:8px 32px}
.pie-cols p{grid-column:8/13}
.pie a{display:inline-flex;align-items:center;min-height:44px}
.pie-fin{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px 16px;margin-top:32px;padding-top:20px;border-top:2px solid var(--tinta-2);font-size:16px}

@supports (animation-timeline:view()){@media (prefers-reduced-motion:no-preference){
.respuesta>*,.loseta,.cierre-texto,.dudas details{animation:entra linear both;animation-timeline:view();animation-range:entry 0% entry 70%}
.loseta:nth-child(2n){animation-range:entry 10% entry 80%}.loseta:nth-child(3n){animation-range:entry 20% entry 90%}}}
@keyframes entra{from{opacity:0;transform:translateY(28px)}}

@media (max-width:860px){.barra nav{display:none}.barra .btn-chico{margin-left:auto}}
@media (max-width:1000px){
.portada{min-height:0}.campo{grid-template-columns:1fr}.titular{padding:6vh var(--m) 4vh}
.portada h1{font-size:clamp(40px,12.2vw,104px)}
.escena{padding:28px var(--m) 36px}
.banda{flex-direction:column;align-items:stretch}.banda-acciones{flex-direction:column;align-items:stretch}
.pasos-cuerpo{grid-template-columns:1fr}.pasos ol{grid-template-rows:none}.pantalla{order:-1;min-height:380px}
.respuesta{grid-template-columns:1fr}
.mosaico{grid-template-columns:1fr;grid-auto-rows:auto}.loseta{grid-column:1/-1!important;grid-row:auto!important}
.l-cifra{gap:24px}
.cierre{grid-template-columns:1fr;gap:var(--s-tit)}.cierre-texto,.dialogo{grid-column:1/-1}.dialogo{justify-self:stretch;width:auto;box-shadow:6px 6px 0 var(--tinta)}
.pie-cols{grid-template-columns:1fr}.pie-cols nav,.pie-cols p{grid-column:1/-1}}
@media (max-width:560px){
.pasos li{grid-template-columns:40px minmax(0,1fr)}.pasos li em{grid-column:2;justify-self:start;margin-top:6px}
.chat{box-shadow:6px 6px 0 var(--tinta)}.par{grid-template-columns:1fr}.op .fotos img:nth-child(n+3),.op .fotos i:nth-child(n+3){display:none}
.prods{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""

_HEAD = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#B94B27">
<title>__TITLE__</title>
<meta name="description" content="__DESC__">
<meta property="og:title" content="__TITLE__"><meta property="og:description" content="__DESC__"><meta property="og:type" content="website">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800&display=swap">
<style>__LCSS__</style></head><body>
"""

_CHAT = """<div class="escena"><div class="chat" role="img" aria-label="__K_CHAT_ARIA__">
<div class="chat-cab"><strong>Depa de Reforma</strong><small>Ana, Luis, Caro y el asistente</small></div>
<p class="bur"><b>Luis</b>__K_MSG1__</p>
<p class="bur ia"><b>Asistente</b>__K_RESP1__ Van 6 productos, <span class="monto">$258.00</span>.</p>
<p class="bur yo">__K_MSG2__</p>
<p class="bur ia"><b>Asistente</b>__K_RESP2__</p>
<p class="aviso">Caro pagó su parte · <span class="monto">$86.00</span></p>
<p class="aviso ok">__K_LISTO__ Pedido #1042 pagado</p>
</div></div>"""

_PASOS = """<section class="pasos" id="como">
<h2>__K_PASOS_H2__</h2>
<div class="pasos-cuerpo">
<ol>
<li style="--i:0"><b>1</b><div><strong>Crea tu casa y comparte el link</strong><span>Se abre en el celular de todos. No hay nada que descargar.</span></div><em>30 segundos</em></li>
<li style="--i:1"><b>2</b><div>__K_PASO2__</div><em>1 mensaje</em></li>
<li style="--i:2"><b>3</b><div>__K_PASO3__</div><em>al momento</em></li>
<li style="--i:3"><b>4</b><div><strong>A cada quien le llega su cobro</strong><span>Lo apruebas en la app de tu banco, con CoDi.</span></div><em>1 toque</em></li>
<li style="--i:4"><b>5</b><div><strong>Sale un solo pedido, ya pagado</strong><span>__K_PASO5__</span></div><em>automático</em></li>
</ol>
<div class="pantalla" aria-hidden="true">
<div class="esc" style="--i:0"><p class="eti">Tu casa</p><p class="grande">Depa de Reforma</p><p class="liga">…/c/k7m2xq9d</p><p class="gente"><i>A</i><i>L</i><i>C</i>Ana, Luis y Caro ya entraron</p></div>
<div class="esc" style="--i:1"><p class="bur"><b>Luis</b>__K_MSG1__</p>__K_ESC1__</div>
<div class="esc" style="--i:2"><p class="eti">La lista de la casa</p>__K_ESC2__<p class="tot"><span>6 productos</span><span class="monto">$258.00</span></p></div>
<div class="esc esc-banco" style="--i:3"><p class="eti">La app de tu banco</p><div class="cobro"><small>Cobro CoDi · tu parte __K_DEL__</small><strong class="monto">$86.00</strong><small>Depa de Reforma</small></div><p class="bt">Aprobar</p></div>
<div class="esc esc-pagado" style="--i:4"><p class="pag">¡Pagado!</p><p class="pag-m monto">$258.00</p><p>Pedido #1042 · ya está en la tienda</p></div>
</div></div></section>"""

# Las casas de este navegador: se guardan en localStorage para poder volver a ellas desde la portada.
_CASAS_JS = """const casas=()=>{try{const l=JSON.parse(localStorage.getItem('c:casas'));return Array.isArray(l)?l:[]}catch(_){return[]}};
const guardaCasa=(id,name)=>{try{const l=casas(),c=l.find(x=>x.id===id);name=name||'Mi casa';if(c&&c.name===name&&!c.off)return;
  localStorage.setItem('c:casas',JSON.stringify([{id,name},...l.filter(x=>x.id!==id)].slice(0,20)))}catch(_){}};
"""

_MISCASAS_JS = _CASAS_JS + """function pintaCasas(){const l=casas().filter(c=>!c.off),e=$('mc');e.hidden=!l.length;
  e.innerHTML=l.length?'<strong>'+(l.length>1?'Tus casas':'Tu casa')+'</strong>'+l.map(c=>`<span class="casa"><a href="/c/${esc(c.id)}">${esc(c.name)} <span aria-hidden="true">→</span></a><button type="button" data-q="${esc(c.id)}" aria-label="Quitar ${esc(c.name)} de este dispositivo" title="Quitar de este dispositivo">×</button></span>`).join(''):'';
  e.querySelectorAll('button').forEach(b=>b.onclick=()=>{const c=casas().find(x=>x.id===b.dataset.q);
    if(!c||!confirm('¿Quitar «'+c.name+'» de este dispositivo? La casa no se borra: puedes volver con su enlace.'))return;
    localStorage.setItem('c:casas',JSON.stringify(casas().map(x=>x.id===c.id?{...x,off:1}:x)));pintaCasas()})}
pintaCasas();
// casas creadas antes de que existiera esta lista: su llave sigue guardada, solo falta el nombre
Object.keys(localStorage).forEach(k=>{const m=/^c:([a-z0-9]+):k$/.exec(k);if(!m||casas().some(c=>c.id===m[1]))return;
  fetch('/api/c/'+m[1],{headers:{'x-member':localStorage.getItem(k)}}).then(r=>{if(r.status===404){localStorage.removeItem(k);return null}return r.ok?r.json():null})
   .then(d=>{if(d&&d.name&&!d.need_join){guardaCasa(m[1],d.name);pintaCasas()}}).catch(()=>{})});
"""

_CAMPOS = """<div><label for="nc">¿Cómo se llama tu casa?</label><input id="nc" maxlength="40" placeholder="Ej. Depa de Reforma, Familia López"></div>
<div class="par"><div><label for="o">Tu nombre</label><input id="o" maxlength="30" autocomplete="given-name" required></div>
<div><label for="ph">Tu celular (para CoDi)</label><input id="ph" inputmode="tel" autocomplete="tel-national" maxlength="14" placeholder="10 dígitos" required></div></div>
<div class="pila"><div><label for="a1">__K_LLEGA__</label><input id="a1" maxlength="120" autocomplete="address-line1" placeholder="Calle y número" required></div>
<input id="a2" maxlength="120" autocomplete="address-line2" placeholder="Colonia" aria-label="Colonia">
<div class="par"><input id="c" maxlength="60" autocomplete="address-level2" placeholder="Ciudad" aria-label="Ciudad" required><input id="z" maxlength="5" inputmode="numeric" autocomplete="postal-code" placeholder="Código postal" aria-label="Código postal" required></div>
<select id="s" autocomplete="address-level1" aria-label="Estado"><option value="">Estado</option></select></div>
<button class="btn" id="go">Crear mi casa</button>
"""

_PIE = """<footer class="pie oscuro">
<p class="marca" aria-hidden="true">__APP__</p>
<div class="pie-cols"><nav aria-label="Pie de página">__PIE_NAV__</nav>
<p>__K_PIE__</p></div>
<div class="pie-fin"><span>__APP__ · Hackatón México 2026</span><a href="/privacy">Aviso de privacidad</a></div>
</footer>"""

_DIRECTORY = _HEAD + """<header class="barra"><a class="logo" href="/">cobrito</a>
<nav aria-label="Secciones"><a href="#como">Cómo funciona</a><a href="#pagar">Cómo se paga</a><a href="#dudas">Dudas</a><a href="#negocio">Para tu tienda</a></nav>
<a class="btn btn-chico" href="#crear">Crear mi casa</a></header>
<div class="miscasas" id="mc" aria-label="Tus casas guardadas en este dispositivo" hidden></div>
<main>
<section class="portada">
<div class="campo"><div class="titular"><p class="sello">Con asistente de IA · Pagos con CoDi</p>
<h1>el súper<br>de tu casa,<br>platicando.</h1></div>
""" + _CHAT + """</div>
<div class="banda oscuro"><p>Una sola lista para todos los de la casa. Cualquiera escribe «se acabó la leche», el asistente lo apunta y, cuando piden, a cada quien le llega su cobro a la app de su banco.</p>
<div class="banda-acciones"><a class="btn" href="#crear">Crear la lista de mi casa</a><a class="enlace" href="#negocio">Tengo una tienda Shopify</a></div></div>
</section>
""" + _PASOS + """
<section class="reparto oscuro" id="pagar">
<h2 class="oculto">Cómo se paga</h2>
<p class="linea" id="linea" aria-live="polite">parejo: $86 cada quien.</p>
<fieldset class="opciones"><legend>¿Cómo pagan en tu casa?</legend>
<label><input type="radio" name="modo" value="parejo" checked><span>Parejo entre todos</span></label>
<label><input type="radio" name="modo" value="cada_quien"><span>Cada quien lo suyo</span></label>
<label><input type="radio" name="modo" value="uno"><span>Uno paga todo</span></label>
</fieldset>
<div class="respuesta">
<div class="ticket"><header><strong>Depa de Reforma</strong><span id="cobros">3 cobros CoDi, uno por persona</span></header>
<ul id="partes"></ul><p class="total"><span>Total del súper</span><span class="monto">$258.00</span></p></div>
<div class="lado"><p class="nota" id="nota"></p><a class="btn" href="#crear">Crear mi casa</a></div>
</div></section>

<section class="dudas" id="dudas">
<h2>antes de pedir</h2>
<details name="duda" open><summary>¿Hay que descargar algo?</summary><p>No. Es una página web: abres el link de tu casa desde el celular y listo. Quien recibe el link entra con su nombre y su celular.</p></details>
<details name="duda"><summary>¿Qué necesito para pagar?</summary><p>La app de tu banco con CoDi activado y el celular que tienes registrado ahí. El cobro te llega como notificación y lo apruebas tú. Nadie tiene que pasar su CLABE.</p></details>
<details name="duda"><summary>¿El asistente puede cobrarme?</summary><p>No. El asistente solo apunta y quita cosas de la lista. El pedido lo inicia una persona de la casa y cada pago lo apruebas tú en tu banco.</p></details>
<details name="duda"><summary>¿Y si alguien no paga?</summary><p>Si van parejo, el pedido sale cuando paga el último, y cualquiera puede cubrir la parte de otro. Si cada quien paga lo suyo, pueden mandar el pedido con lo que ya está pagado. Si nadie ha pagado, se puede cancelar.</p></details>
<details name="duda"><summary>¿Puedo pedir en más de una tienda?</summary><p>Sí. La casa cambia de tienda cuando quiera, desde la app o diciéndoselo al asistente. Cada tienda guarda su propia lista y recibe su propio pedido.</p></details>
<details name="duda"><summary>¿Qué pasa con mis datos?</summary><p>Guardamos lo necesario para el pedido: tu nombre, tu celular para el cobro y la dirección de la casa. Las fotos de listas se borran solas en 24 horas. El detalle está en el <a href="/privacy">aviso de privacidad</a>.</p></details>
</section>

<section class="mosaico" id="negocio">
<div class="loseta l-titulo"><h2>para tu tienda shopify</h2><p>Recibe el súper completo de cada casa: un pedido grande, que llega ya pagado.</p></div>
<figure class="loseta l-panel oscuro"><div class="panel" aria-hidden="true">
<p class="panel-cab"><strong>Pedido #1042</strong><span>Pagado con CoDi</span></p>
<p><span>Depa de Reforma<small>6 productos · entrega a domicilio</small></span></p>
<p><span>Ana, Luis y Caro<small>3 pagos, de banco a banco</small></span><span class="panel-total monto">$258.00</span></p>
<p class="panel-estado"><span class="e1">2 de 3 ya pagaron</span><span class="e2">Caro aprobó en su banco</span><span class="e3">Pedido creado en tu Shopify</span></p>
</div><figcaption>Así llega el súper de una casa a tu Shopify</figcaption></figure>
<div class="loseta l-cifra"><p class="cifra">1</p><p>solo pedido por casa, en vez de varios carritos sueltos</p></div>
<div class="loseta l-lista"><h3>Lo que recibes</h3><ul><li>Pedido pagado en tu Shopify</li><li>El dinero directo en tu cuenta</li><li>Dirección de entrega</li><li>Tus productos y tus precios</li></ul></div>
<div class="loseta l-alta"><h3>Súmate en tres pasos</h3><ol><li>Instala la app __APP__ en tu tienda Shopify.</li><li>Conecta tu cuenta de pey para cobrar con CoDi.</li><li>Tu tienda aparece aquí, con su propio link corto.</li></ol></div>
<div class="loseta l-a"><p>El asistente solo ofrece lo que tú vendes.</p></div>
<div class="loseta l-b"><p>Sin terminal y sin tarjetas.</p></div>
</section>

<section class="cierre" id="crear">
<div class="cierre-texto"><h2>crea tu casa.</h2><p>Elige dónde hacen el súper, ponle nombre a tu casa y comparte el link con quienes viven contigo. Toma medio minuto.</p></div>
<div class="dialogo">
<form id="f" autocomplete="on">
<fieldset class="elige" id="tiendas"><legend>1. ¿Dónde hacen el súper?</legend>
<div class="elige-ops" id="st"><p class="pista">Cargando tiendas…</p></div>
<p class="pista" id="n">Después pueden cambiar de tienda cuando quieran.</p></fieldset>
<p class="paso-f">2. Tu casa</p>
""" + _CAMPOS + """<p class="err" id="e" role="alert"></p>
</form></div>
</section>
</main>
""" + _PIE.replace("__PIE_NAV__", '<a href="#como">Cómo funciona</a><a href="#pagar">Cómo se paga</a><a href="#dudas">Dudas</a><a href="#negocio">Para tu tienda</a><a href="#crear">Crear mi casa</a>') + """
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:2,maximumFractionDigits:2});
const GENTE=[['Ana','leche, huevo, pan y café',112],['Luis','tortillas, frijol y queso',84],['Caro','fruta y jabón',62]];
const MODOS={
 parejo:{linea:'parejo: $86 cada quien.',cobros:'3 cobros CoDi, uno por persona',parte:()=>86,
  nota:'El total se divide parejo y a cada quien le llega su cobro a la app de su banco. Cuando paga el último, el pedido sale solo a la tienda.'},
 cada_quien:{linea:'cada quien paga lo que pidió.',cobros:'3 cobros CoDi, uno por persona',parte:g=>g[2],
  nota:'Cada persona paga solo lo que apuntó en la lista. Si alguien se tarda, pueden mandar el pedido con lo que ya está pagado.'},
 uno:{linea:'hoy invita Ana.',cobros:'1 solo cobro CoDi',parte:(g,i)=>i?0:258,
  nota:'Una persona recibe un solo cobro por todo el súper. Para cuando ya se arreglan entre ustedes o le toca a alguien.'}};
function reparto(m){const M=MODOS[m];$('linea').textContent=M.linea;$('cobros').textContent=M.cobros;$('nota').textContent=M.nota;
 $('partes').innerHTML=GENTE.map((g,i)=>{const p=M.parte(g,i);return `<li><span>${g[0]}<small>${g[1]}</small></span><span class="monto ${p?'':'nada'}">${p?money(p):'no paga'}</span></li>`}).join('')}
document.querySelectorAll('input[name=modo]').forEach(r=>r.onchange=()=>reparto(r.value));reparto('parejo');
""" + _MISCASAS_JS + """
fetch('/api/super').then(r=>r.json()).then(d=>{const ss=(d.stores||[]).slice().sort((a,b)=>(a.kind==='cafe')-(b.kind==='cafe'));
 if(!ss.length){$('st').innerHTML='<p class="pista">Todavía no hay tiendas registradas.</p>';$('go').disabled=true;return}
 $('st').innerHTML=ss.map((s,i)=>`<label class="op"><input type="radio" name="tienda" value="${esc(s.id)}" ${i?'':'checked'}><span class="fotos">${(s.sample||[]).slice(0,3).map(p=>p.image?`<img src="${esc(p.image)}" alt="" loading="lazy">`:'<i></i>').join('')}</span>
  <span><strong>${esc(s.name)}</strong><small>${esc(s.description||'')}${s.description&&s.count?' · ':''}${s.count?s.count+' productos':''}</small></span></label>`).join('');
 const elegida=()=>{const t=document.querySelector('input[name=tienda]:checked');const s=t&&ss.find(x=>x.id===t.value);$('go').textContent=s?'Crear mi casa en '+s.name:'Crear mi casa'};
 document.querySelectorAll('input[name=tienda]').forEach(r=>r.onchange=elegida);elegida();
 if(ss.length>1)$('n').textContent='Hay '+ss.length+' tiendas. Después pueden cambiar de tienda cuando quieran: cada una guarda su propia lista.';
 const e=$('s');Object.entries(d.states||{}).sort((a,b)=>a[1].localeCompare(b[1])).forEach(([k,v])=>{const o=document.createElement('option');o.value=k;o.textContent=v;e.appendChild(o)});
}).catch(()=>{$('st').innerHTML='<p class="pista">No se pudieron cargar las tiendas. Recarga la página.</p>'});
$('f').onsubmit=async e=>{e.preventDefault();$('e').textContent='';
  const t=document.querySelector('input[name=tienda]:checked');if(!t){$('e').textContent='Elige una tienda';return}
  $('go').disabled=true;
  try{const r=await fetch('/api/super/'+encodeURIComponent(t.value),{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({
    name:$('nc').value,person:$('o').value,phone:$('ph').value,address:{address1:$('a1').value,address2:$('a2').value,city:$('c').value,zip:$('z').value,province:$('s').value}})});
    const d=await r.json();if(!r.ok)throw new Error(d.error?.message||'No se pudo crear la casa');
    localStorage.setItem('c:'+d.id+':k',d.key);guardaCasa(d.id,$('nc').value.trim());location.href='/c/'+d.id;
  }catch(err){$('e').textContent=err.message;$('go').disabled=false}};
</script></body></html>"""

_STORE = _HEAD + """<header class="barra"><a class="logo" href="/">cobrito</a>
<nav aria-label="Secciones"><a href="#como">Cómo funciona</a><a href="#catalogo">__K_NAV__</a><a href="/#crear">Otras tiendas</a></nav>
<a class="btn btn-chico" href="#crear">Crear mi casa</a></header>
<div class="miscasas" id="mc" aria-label="Tus casas guardadas en este dispositivo" hidden></div>
<main>
<section class="portada">
<div class="campo"><div class="titular"><p class="sello">Estás en __SHOP__</p>
<h1>__K_H1__</h1></div>
""" + _CHAT + """</div>
<div class="banda oscuro"><p>__K_BANDA__</p>
<div class="banda-acciones"><a class="btn" href="#crear">__K_CTA__</a><a class="enlace" href="#catalogo">__K_VER__</a></div></div>
</section>
""" + _PASOS + """
<section class="cat" id="catalogo">
<h2>__K_CAT_H2__</h2>
<p class="sub"><span id="cuantos"></span>Los precios son los de __SHOP__. No agregamos comisión a tu pedido.</p>
<div class="prods" id="cat"></div>
</section>

<section class="cierre" id="crear">
<div class="cierre-texto"><h2>crea tu casa.</h2><p>__K_CIERRE__</p></div>
<div class="dialogo"><p class="dialogo-titulo">__K_DIALOGO__</p>
<form id="f" autocomplete="on">
""" + _CAMPOS + """<p class="err" id="e" role="alert"></p>
</form></div>
</section>
</main>
""" + _PIE.replace("__PIE_NAV__", '<a href="#como">Cómo funciona</a><a href="#catalogo">__K_VER_PIE__</a><a href="#crear">Crear mi casa</a><a href="/#crear">Otras tiendas</a>') + """
<script>
const SHOP=__SHOP_JSON__;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:2,maximumFractionDigits:2});
""" + _MISCASAS_JS + """fetch('/api/super/'+SHOP).then(r=>r.json()).then(d=>{
  const ps=d.products||[];
  const porPasillo={};ps.forEach(p=>(porPasillo[p.type||'']=porPasillo[p.type||'']||[]).push(p));
  const filas=Object.values(porPasillo),muestra=[];for(let i=0;muestra.length<Math.min(24,ps.length);i++)filas.forEach(f=>{if(f[i]&&muestra.length<24)muestra.push(f[i])});
  if(ps.length>muestra.length)$('cuantos').textContent='Aquí va una probadita de los '+ps.length+' productos; en la app está todo, __K_POR__ y con buscador. ';
  $('cat').innerHTML=ps.length?muestra.map(p=>`<div class="prod">${p.image?`<img src="${esc(p.image)}" alt="" loading="lazy">`:'<i></i>'}<div><b>${esc(p.title)}</b><span class="monto">${money(Math.min(...p.variants.map(v=>+v.price)))}</span></div></div>`).join(''):'<p>La tienda todavía no tiene productos.</p>';
  const s=$('s');Object.entries(d.states||{}).sort((a,b)=>a[1].localeCompare(b[1])).forEach(([k,v])=>{const o=document.createElement('option');o.value=k;o.textContent=v;s.appendChild(o)});
}).catch(()=>{$('cat').innerHTML='<p>No se pudo cargar el catálogo. Recarga la página.</p>'});
$('f').onsubmit=async e=>{e.preventDefault();$('e').textContent='';$('go').disabled=true;
  try{const r=await fetch('/api/super/'+SHOP,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({
    name:$('nc').value,person:$('o').value,phone:$('ph').value,address:{address1:$('a1').value,address2:$('a2').value,city:$('c').value,zip:$('z').value,province:$('s').value}})});
    const d=await r.json();if(!r.ok)throw new Error(d.error?.message||'No se pudo crear la casa');
    localStorage.setItem('c:'+d.id+':k',d.key);guardaCasa(d.id,$('nc').value.trim());location.href='/c/'+d.id;
  }catch(err){$('e').textContent=err.message;$('go').disabled=false}};
</script></body></html>"""

_APP = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-content"><meta name="theme-color" content="#2B1D16">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Súper">
<title>__NAME__ · Lista del súper</title>
<meta property="og:title" content="Únete a la lista del súper de «__NAME__»"><meta property="og:description" content="Dile al asistente qué falta y paga tu parte con CoDi. Súper en __SHOP__.">
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js"></script>
<style>__CSS__
:root{--navy:#2B1D16;--ink:#2B1D16;--muted:#6B5A4E;--line:#E5D3BA;--bg:#FBF3E7;--rosa:#B94B27;--rosa2:#FBE4D8;--verde:#5F6B2D;--verde2:#EDF0D6;--amarillo:#F2C04C;--amar2:#FBEFCF}
html,body{height:100%}body{background:#efe9e1;overflow:hidden}
#app{height:100dvh;display:flex;flex-direction:column;max-width:1100px;margin:0 auto;background:var(--bg)}
.hd{background:var(--navy);color:#fff;padding:calc(10px + env(safe-area-inset-top)) 14px 10px;display:flex;align-items:center;gap:12px}
.hd .ic{width:40px;height:40px;border-radius:50%;background:var(--rosa);display:flex;align-items:center;justify-content:center;font-size:20px;flex:none}
.hd .t{flex:1;min-width:0;cursor:pointer}.hd b{display:block;font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hd small{color:#DCCBBD;font-size:12.5px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hd button{background:#ffffff1f;color:#fff;border:0;border-radius:99px;padding:8px 14px;font-weight:700;font-size:14px;cursor:pointer}
.tabs{display:flex;background:#fff;border-bottom:1px solid var(--line)}
.tabs button{flex:1;background:none;border:0;padding:12px;font-weight:700;font-size:15px;color:var(--muted);border-bottom:3px solid transparent;cursor:pointer}
.tabs button.on{color:var(--rosa);border-color:var(--rosa)}.bdg{background:var(--rosa);color:#fff;border-radius:99px;font-size:12px;padding:1px 7px;margin-left:4px}
.cols{flex:1;display:flex;min-height:0}
.pane{flex:1;display:none;flex-direction:column;min-width:0;min-height:0}.pane.on{display:flex}
#log{flex:1;overflow-y:auto;padding:14px 12px 6px;background:#efe9e1;-webkit-overflow-scrolling:touch}
.m{max-width:84%;margin:4px 0;padding:8px 12px;border-radius:16px 16px 16px 4px;background:#fff;font-size:15.5px;line-height:1.4;box-shadow:0 1px 1px #0000000d;white-space:pre-wrap;word-wrap:break-word;width:fit-content}
.m .n{display:block;font-size:12.5px;font-weight:800;margin-bottom:1px}
.m.me{margin-left:auto;background:#F8E7B0;border-radius:16px 16px 4px 16px}
.m.ai{background:#fff;border:1.5px solid #EFC2AC}.m.ai .n{color:var(--rosa)}
.nt{margin:10px auto;width:fit-content;max-width:92%;text-align:center;background:#fff8;color:#5A4A40;border-radius:12px;padding:6px 12px;font-size:13px;font-weight:600}
.nt.ok{background:var(--verde2);color:#4A5422}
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
.it{display:flex;gap:12px;align-items:center;background:#fff;border-radius:16px;padding:10px;margin-bottom:8px;box-shadow:0 1px 2px #2B1D160d}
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
.chip.PAID{background:var(--verde2);color:#4A5422}.chip.WAITING{background:var(--amar2);color:#7a5200}.chip.EXPIRED{background:#f0f1f5;color:var(--muted)}
.mini{border:1.5px solid var(--line);background:#fff;border-radius:99px;padding:6px 12px;font-weight:700;font-size:13px;cursor:pointer;color:var(--navy)}
.mini.p{background:var(--rosa);border-color:var(--rosa);color:#fff}
.acts{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 2px}
.okc{background:var(--verde);color:#fff;padding:12px 14px;display:flex;gap:10px;align-items:center;font-weight:700}.okc button{margin-left:auto;background:#ffffff33;border:0;color:#fff;border-radius:99px;width:28px;height:28px;cursor:pointer}
#qr{text-align:center}#qr img{width:200px;height:200px}
.sheet{position:fixed;inset:0;background:#2B1D1680;display:none;align-items:flex-end;justify-content:center;z-index:40}.sheet.on{display:flex}
.sheet .card{width:100%;max-width:520px;border-radius:24px 24px 0 0;padding:22px 18px calc(22px + env(safe-area-inset-bottom));max-height:88dvh;overflow-y:auto}
.sheet h3{margin:0 0 4px;font-size:22px}.opt{display:flex;gap:12px;align-items:flex-start;border:2px solid var(--line);border-radius:16px;padding:14px;margin-top:10px;cursor:pointer}
.opt.on{border-color:var(--rosa);background:var(--rosa2)}.opt b{display:block}.opt span{color:var(--muted);font-size:14px}.opt .e{font-size:24px}
.cg{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:10px;margin-top:12px}
.pas{display:flex;gap:6px;overflow-x:auto;margin:10px -4px 0;padding:2px 4px;scrollbar-width:none}.pas::-webkit-scrollbar{display:none}
.pas button{flex:none;background:#fff;border:1px solid var(--line);border-radius:99px;padding:8px 13px;font-size:14px;font-weight:600;color:var(--navy);cursor:pointer}
.pas button.on{background:var(--navy);border-color:var(--navy);color:#fff}
.cg .nada{grid-column:1/-1;color:var(--muted);padding:18px 4px;margin:0}
.cg .prod .b{padding:10px}.cg .prod h4{font-size:14px}.cg .prod button{border:0;background:var(--rosa);color:#fff;border-radius:10px;padding:9px;font-weight:700;cursor:pointer}
@media(min-width:900px){.tabs{display:none}.pane{display:flex!important}#pl{max-width:400px;border-left:1px solid var(--line)}}
</style></head><body>
<div id="app">
<div class="hd"><div class="ic">🛒</div><div class="t" id="hst" role="button" tabindex="0"><b id="hn">__NAME__</b><small id="hs">Súper en __SHOP__</small></div><button id="inv">Invitar</button></div>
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

<div class="sheet" id="spay"><div class="card"><h3>Pedir y pagar · <span id="ptot"></span></h3><div style="color:var(--muted)">¿Cómo lo pagan? A cada quien le llega su cobro CoDi a la app de su banco.</div>
<div id="opts"></div><div id="pphone"></div>
<button class="btn pri full" style="margin-top:16px" id="pgo">Mandar cobros</button><button class="btn ghost full" style="margin-top:8px" id="pno">Todavía no</button><div class="err" id="pe"></div></div></div>

<div class="sheet" id="scat"><div class="card"><h3>Catálogo</h3>
<input id="cq" type="search" placeholder="Buscar: leche, jabón, tortillas…" aria-label="Buscar en el catálogo" autocomplete="off" style="margin-top:10px">
<div class="pas" id="cpas"></div><div class="cg" id="cg"></div>
<button class="btn ghost full" style="margin-top:14px" id="cno">Listo</button></div></div>
<div class="sheet" id="sst"><div class="card"><h3>¿En qué tienda piden?</h3><div style="color:var(--muted)">Cada tienda guarda su propia lista. Pueden cambiar cuando quieran.</div><div id="stl"></div>
<a class="lnk" href="/super" target="_blank" rel="noopener" style="display:inline-block;margin-top:10px">Ver el directorio de tiendas ↗</a>
<button class="btn ghost full" style="margin-top:8px" id="sno">Cerrar</button></div></div>
<div class="toast" id="toast"></div>
<script>
const CID=__CID_JSON__;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-MX',{minimumFractionDigits:2,maximumFractionDigits:2});
const COLORS=['#7c4dff','#5F6B2D','#ff7a00','#1e88e5','#c2185b','#00897b','#6d4c41','#5e35b1'];
const color=s=>COLORS[[...String(s)].reduce((a,c)=>a+c.charCodeAt(0),0)%COLORS.length];
""" + _CASAS_JS + """const KK='c:'+CID+':k';let key=localStorage.getItem(KK)||'';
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
  $('sjoin').classList.remove('on');guardaCasa(CID,d.name);const first=!D||D.need_join;const moved=D&&D.shop&&D.shop!==d.shop;D=d;
  if(d.products)P=d.products;else if(moved){P=[];$('scat').classList.remove('on')}
  const many=(d.stores||[]).length>1;
  $('hn').textContent=d.name;$('hs').textContent=`${many?'🏪 ':'Súper en '}${d.shop_name}${many?' ▾':''} · ${d.people.map(p=>p.name).join(', ')}`;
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
    if(o&&o.at>hideOrder&&Date.now()/1000-o.at<6*3600){el.innerHTML=`<div class="okc">📦 <div>¡Listo! Pedido ${esc(o.name||'')} · ${money(o.total)} pagado</div><button aria-label="Cerrar" id="ho">✕</button></div>`;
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

// tiendas
$('hst').onclick=()=>{if(!D||!D.stores||D.stores.length<2)return;
  $('stl').innerHTML=D.stores.map(s=>`<div class="opt ${s.active?'on':''}" data-s="${esc(s.id)}"><div class="e">🏪</div><div><b>${esc(s.name)}${s.active?' · aquí están':''}</b><span>${esc(s.description||'')}${s.description?' · ':''}${s.count?s.count+(s.count===1?' producto':' productos')+' en su lista':'lista vacía'}</span></div></div>`).join('');
  $('stl').querySelectorAll('.opt').forEach(o=>o.onclick=async()=>{if(o.classList.contains('on')){$('sst').classList.remove('on');return}
    if(await act('/tienda',{shop:o.dataset.s},'🏪 Cambiaron de tienda')){listSig='';$('sst').classList.remove('on')}});
  $('sst').classList.add('on')};
$('sno').onclick=()=>$('sst').classList.remove('on');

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
let PAS='';const norm=t=>String(t||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
function drawCat(){const q=norm($('cq').value.trim());const pas=[...new Set(P.map(p=>p.type||'Otros'))];
  if(!pas.includes(PAS))PAS=pas[0]||'';
  $('cpas').innerHTML=q||pas.length<2?'':pas.map(t=>`<button class="${t===PAS?'on':''}" data-t="${esc(t)}">${esc(t)}</button>`).join('');
  $('cpas').querySelectorAll('button').forEach(b=>b.onclick=()=>{PAS=b.dataset.t;drawCat();$('cg').scrollIntoView({block:'nearest'})});
  const list=P.filter(p=>q?norm(p.title+' '+(p.type||'')).includes(q):(p.type||'Otros')===PAS);
  $('cg').innerHTML=list.length?list.map(p=>p.variants.map(v=>`<div class="prod"><div class="img" style="${p.image?`background-image:url('${esc(p.image)}')`:''}">${p.image?'':'🛒'}</div><div class="b"><h4>${esc(p.title)}${v.title?' · '+esc(v.title):''}</h4><div class="price">${money(v.price)}</div><button data-v="${esc(v.id)}">＋ Agregar</button></div></div>`).join('')).join(''):'<p class="nada">No encontré nada con ese nombre. Prueba con otra palabra o pídeselo al asistente.</p>';
  $('cg').querySelectorAll('button').forEach(b=>b.onclick=async()=>{b.disabled=true;if(await act('/lista',{variant_id:b.dataset.v,delta:1})){b.textContent='✓ Agregado';setTimeout(()=>{b.textContent='＋ Agregar';b.disabled=false},900)}else b.disabled=false})}
$('addc').onclick=()=>{$('cq').value='';drawCat();$('scat').classList.add('on')};
$('cq').oninput=drawCat;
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
<title>No encontrado</title><style>__CSS__
:root{--navy:#2B1D16;--ink:#2B1D16;--muted:#6B5A4E;--line:#E5D3BA;--bg:#FBF3E7;--rosa:#B94B27;--rosa2:#FBE4D8;--verde:#5F6B2D;--verde2:#EDF0D6;--amarillo:#F2C04C;--amar2:#FBEFCF} main{max-width:520px;margin:12vh auto;padding:24px;text-align:center}</style></head><body>
<main><div style="font-size:54px">🛒</div><h1>__MSG__</h1><p style="color:var(--muted)">Revisa que el link esté completo.</p></main></body></html>"""


def _j(value) -> str:
    return _json.dumps(value).replace("<", "\\u003c")


_DIR_TITLE = "Cobrito · El súper de tu casa, platicando"
_DIR_DESC = ("La lista del súper de tu casa: díganle al asistente qué falta, pidan juntos y a cada quien le llega "
             "su cobro CoDi a la app de su banco.")


# Textos que cambian según lo que vende la tienda (ajuste "kind" de la tienda: súper por defecto o cafetería).
_FILA = '<p class="fila"><span>{}<small>{}</small></span><span class="monto">× {}</span></p>'
_COPY = {
    "super": {
        "CHAT_ARIA": "Ejemplo: Luis escribe que se acabó la leche, el asistente lo apunta en la lista, cada quien paga su parte y el pedido queda pagado.",
        "MSG1": "se acabó la leche y ya no hay huevo",
        "RESP1": "Listo, apunté leche y huevo.",
        "MSG2": "agrega lo de siempre para el desayuno",
        "RESP2": "Agregué café, pan y plátano.",
        "LISTO": "¡Listo el súper!",
        "PASOS_H2": "así se hace el súper",
        "PASO2": "<strong>Díganle qué falta</strong><span>Por escrito o con foto de la lista del refri.</span>",
        "PASO3": "<strong>El asistente arma la lista</strong><span>Con los productos y precios reales de la tienda.</span>",
        "PASO5": "La tienda lo recibe en su Shopify y lo surte.",
        "ESC1": '<p class="bur"><b>Caro</b>📷 foto de la lista del refri</p><p class="bur yo">y tortillas, porfa</p>',
        "ESC2": (_FILA.format("Leche entera 1 L", "la pidió Luis", 2) + _FILA.format("Huevo blanco 12 piezas", "lo pidió Luis", 1)
                 + _FILA.format("Tortillas de maíz 1 kg", "las pidió Ana", 1)),
        "DEL": "del súper",
        "LLEGA": "¿A dónde llega el súper?",
        "NAV": "Qué hay",
        "H1": "la lista<br>del súper,<br>entre todos.",
        "BANDA": "Compartan una sola lista con quienes viven contigo. El asistente apunta lo que falta con los productos de __SHOP__ y, cuando piden, a cada quien le llega su cobro CoDi.",
        "CTA": "Crear la lista de mi casa",
        "VER": "Ver qué hay en la tienda",
        "VER_PIE": "Qué hay en la tienda",
        "CAT_H2": "lo que hay en la tienda",
        "POR": "por pasillo",
        "CIERRE": "Toma medio minuto. Después compartes el link con quienes viven contigo y empiezan a apuntar.",
        "DIALOGO": "La lista de tu casa en __SHOP__",
        "PIE": "La lista del súper de la casa: se arma platicando con un asistente de inteligencia artificial, se paga con CoDi y llega como un solo pedido a una tienda Shopify.",
        "TITLE": "El súper de tu casa en {}",
        "DESC": "La lista del súper de tu casa en {}: díganle al asistente qué falta, pidan juntos y cada quien paga su parte con CoDi.",
    },
    "cafe": {
        "CHAT_ARIA": "Ejemplo: Luis pide un capuchino y una concha, el asistente lo apunta en el pedido, cada quien paga su parte y el pedido queda pagado.",
        "MSG1": "a mí un capuchino y una concha",
        "RESP1": "Listo, apunté un capuchino y una concha.",
        "MSG2": "agrega lo de siempre para el desayuno",
        "RESP2": "Agregué chilaquiles, jugo verde y café de olla.",
        "LISTO": "¡Listo el café!",
        "PASOS_H2": "así se pide el café",
        "PASO2": "<strong>Díganle qué se les antoja</strong><span>Cada quien escribe lo suyo, como en cualquier chat.</span>",
        "PASO3": "<strong>El asistente arma el pedido</strong><span>Con el menú y los precios reales de la cafetería.</span>",
        "PASO5": "La cafetería lo recibe en su Shopify y lo prepara.",
        "ESC1": '<p class="bur"><b>Caro</b>para mí un latte helado</p><p class="bur yo">y unos chilaquiles, porfa</p>',
        "ESC2": (_FILA.format("Capuchino 12 oz", "lo pidió Luis", 1) + _FILA.format("Concha de vainilla", "la pidió Luis", 1)
                 + _FILA.format("Chilaquiles verdes", "los pidió Ana", 1)),
        "DEL": "del café",
        "LLEGA": "¿A dónde llega el pedido?",
        "NAV": "Menú",
        "H1": "el pedido<br>del café,<br>entre todos.",
        "BANDA": "Junten en un solo pedido lo que quiere cada quien en tu casa. El asistente lo apunta con el menú de __SHOP__ y, cuando piden, a cada quien le llega su cobro CoDi.",
        "CTA": "Armar el pedido de mi casa",
        "VER": "Ver el menú",
        "VER_PIE": "Menú",
        "CAT_H2": "lo que hay en el menú",
        "POR": "por sección",
        "CIERRE": "Toma medio minuto. Después compartes el link con quienes van a pedir contigo y empiezan a apuntar.",
        "DIALOGO": "El pedido de tu casa en __SHOP__",
        "PIE": "El pedido de la casa: se arma platicando con un asistente de inteligencia artificial, se paga con CoDi y llega como un solo pedido a una tienda Shopify.",
        "TITLE": "Pidan entre todos en {}",
        "DESC": "El pedido de tu casa en {}: díganle al asistente qué se les antoja, pidan juntos y cada quien paga su parte con CoDi.",
    },
}


def _page(template: str, title: str, desc: str, kind: str = "super") -> str:
    page = (template.replace("__LCSS__", _LCSS).replace("__TITLE__", _html.escape(title))
            .replace("__DESC__", _html.escape(desc)).replace("__APP__", APP))
    for key, text in _COPY[kind if kind in _COPY else "super"].items():
        page = page.replace(f"__K_{key}__", text)
    return page


def store_page(shop: str, shop_name: str, kind: str = "super") -> str:
    copy = _COPY[kind if kind in _COPY else "super"]
    page = _page(_STORE, copy["TITLE"].format(shop_name), copy["DESC"].format(shop_name), kind)
    return page.replace("__SHOP_JSON__", _j(shop.split(".")[0])).replace("__SHOP__", _html.escape(shop_name))


def directory_page() -> str:
    return _page(_DIRECTORY, _DIR_TITLE, _DIR_DESC)


def app_page(cid: str, name: str, shop_name: str) -> str:
    return (_APP.replace("__CSS__", _CSS).replace("__CID_JSON__", _j(cid))
            .replace("__NAME__", _html.escape(name)).replace("__SHOP__", _html.escape(shop_name)))


def missing_page(message: str) -> str:
    return _MISSING.replace("__CSS__", _CSS).replace("__MSG__", _html.escape(message))
