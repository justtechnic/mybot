# ============ catalog_web.py — веб-витрина JustTrade ============
import os, io, json, html, time, re
from datetime import datetime
import aiohttp, aiosqlite
from aiohttp import web

SECTIONS = [("electronics", "Электроника", "📱"), ("clothes", "Одежда", "👕"), ("art", "Искусство", "🎨")]
SEC_RU = {"electronics": "Электроника", "clothes": "Одежда", "art": "Искусство"}
RU_SEC = {v: k for k, v in SEC_RU.items()}
SEC_ICON = {k: i for k, _, i in SECTIONS}

CSS = '''
*,*::before,*::after{box-sizing:border-box}
:root{--ink:#0b0718;--ink2:#150e2e;--ink3:#1d1440;--lime:#c8ff3c;--magenta:#ff2f87;--cyan:#35e0ff;--amber:#ffb43d;
--violet:#8b5cf6;--cream:#f7f2e8;--muted:#a89fc9;--line:rgba(200,255,60,.16);--ok:#3ddc97;--warn:#ffb43d;--danger:#ff4d5e;
--surf:rgba(255,255,255,.045);--surf2:rgba(255,255,255,.075);--nav:64px;--r:18px;
--f-d:"Unbounded","Manrope",system-ui,-apple-system,"Segoe UI",sans-serif;--f-b:"Manrope",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
html{scroll-behavior:smooth}
body{margin:0;background:var(--ink);color:var(--cream);font-family:var(--f-b);font-size:16px;line-height:1.55;overflow-x:hidden;-webkit-font-smoothing:antialiased}
body.lock{overflow:hidden}
img{max-width:100%;display:block}
a{color:inherit;text-decoration:none}
button,input,select{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--lime);outline-offset:3px;border-radius:8px}
::selection{background:var(--lime);color:#100a22}
*{scrollbar-width:thin;scrollbar-color:var(--lime) var(--ink2)}
::-webkit-scrollbar{width:11px;height:11px}
::-webkit-scrollbar-track{background:var(--ink2);border-left:1px solid rgba(255,255,255,.05)}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,var(--lime),var(--cyan));border-radius:99px;border:3px solid var(--ink2)}
::-webkit-scrollbar-thumb:hover{background:linear-gradient(180deg,var(--magenta),var(--amber))}
.grain{position:fixed;inset:0;z-index:2;pointer-events:none;opacity:.055;mix-blend-mode:overlay;
background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3'/%3E%3C/filter%3E%3Crect width='200' height='200' filter='url(%23n)'/%3E%3C/svg%3E")}
.aurora{position:fixed;inset:-20vh -10vw;z-index:0;pointer-events:none;filter:blur(70px);opacity:.55}
.aurora i{position:absolute;display:block;border-radius:50%}
.a1{width:52vw;height:52vw;left:-8vw;top:-6vh;background:radial-gradient(circle at 30% 30%,var(--violet),transparent 65%);animation:dr1 26s ease-in-out infinite alternate}
.a2{width:46vw;height:46vw;right:-6vw;top:8vh;background:radial-gradient(circle at 60% 40%,var(--magenta),transparent 62%);animation:dr2 31s ease-in-out infinite alternate}
.a3{width:40vw;height:40vw;left:28vw;top:52vh;background:radial-gradient(circle at 50% 50%,var(--cyan),transparent 60%);animation:dr3 37s ease-in-out infinite alternate}
@keyframes dr1{to{transform:translate3d(9vw,7vh,0) scale(1.15)}}
@keyframes dr2{to{transform:translate3d(-8vw,10vh,0) scale(1.1)}}
@keyframes dr3{to{transform:translate3d(6vw,-9vh,0) scale(.9)}}
.mesh{position:fixed;inset:0;z-index:1;pointer-events:none;opacity:.35;
background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);
background-size:64px 64px;mask-image:radial-gradient(circle at 50% 20%,#000,transparent 78%)}
.wrap{width:min(1280px,92vw);margin-inline:auto;position:relative;z-index:3}
.nav{position:fixed;top:0;left:0;right:0;height:var(--nav);z-index:60;display:flex;align-items:center;
background:rgba(11,7,24,.72);backdrop-filter:blur(16px) saturate(150%);border-bottom:1px solid rgba(255,255,255,.07);transition:box-shadow .3s,background .3s}
.nav.on{box-shadow:0 12px 40px rgba(0,0,0,.55);background:rgba(11,7,24,.92)}
.nav .wrap{display:flex;align-items:center;gap:18px;width:min(1280px,94vw)}
.brand{display:flex;align-items:center;gap:10px;font-family:var(--f-d);font-weight:800;letter-spacing:-.02em;font-size:19px;white-space:nowrap}
.brand .dot{width:26px;height:26px;border-radius:9px;background:conic-gradient(from 210deg,var(--lime),var(--cyan),var(--magenta),var(--amber),var(--lime));box-shadow:0 0 22px rgba(200,255,60,.45)}
.brand b{background:linear-gradient(92deg,var(--lime),var(--cyan));-webkit-background-clip:text;background-clip:text;color:transparent}
.nlinks{display:flex;gap:4px;margin-left:8px;overflow-x:auto;scrollbar-width:none}
.nlinks::-webkit-scrollbar{display:none}
.nlinks a{padding:8px 13px;border-radius:99px;font-size:14px;font-weight:600;color:var(--muted);white-space:nowrap;transition:.22s;border:1px solid transparent}
.nlinks a:hover{color:var(--cream);background:var(--surf)}
.nlinks a.act{color:#120a26;background:linear-gradient(92deg,var(--lime),var(--cyan));font-weight:800}
.nav .cta{margin-left:auto;display:inline-flex;align-items:center;gap:8px;padding:10px 17px;border-radius:99px;font-weight:800;font-size:14px;
background:linear-gradient(92deg,var(--magenta),var(--amber));color:#1a0a1c;white-space:nowrap;box-shadow:0 8px 26px rgba(255,47,135,.32);transition:.22s}
.nav .cta:hover{transform:translateY(-2px);box-shadow:0 14px 34px rgba(255,47,135,.45)}
.prog{position:fixed;top:var(--nav);left:0;height:3px;width:0;z-index:61;background:linear-gradient(90deg,var(--lime),var(--cyan),var(--magenta));box-shadow:0 0 14px rgba(53,224,255,.6)}
main{position:relative;z-index:3;padding-top:var(--nav)}
section{scroll-margin-top:calc(var(--nav) + 26px)}
.hero{padding:64px 0 26px}
.kick{display:inline-flex;align-items:center;gap:9px;padding:7px 15px;border-radius:99px;border:1px solid var(--line);background:var(--surf);
font-size:12.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--lime)}
.kick i{width:7px;height:7px;border-radius:50%;background:var(--lime);box-shadow:0 0 12px var(--lime);animation:pulse 1.9s infinite}
@keyframes pulse{50%{opacity:.35;transform:scale(.7)}}
h1{font-family:var(--f-d);font-weight:800;font-size:clamp(34px,6.4vw,74px);line-height:1.02;letter-spacing:-.035em;margin:18px 0 14px}
h1 em{font-style:normal;background:linear-gradient(96deg,var(--lime) 8%,var(--cyan) 46%,var(--magenta) 92%);-webkit-background-clip:text;background-clip:text;color:transparent}
.lead{max-width:60ch;color:var(--muted);font-size:clamp(15px,1.6vw,18px)}
.stats{display:flex;flex-wrap:wrap;gap:12px;margin:26px 0 8px}
.stat{flex:1 1 150px;padding:16px 18px;border-radius:var(--r);border:1px solid rgba(255,255,255,.08);background:linear-gradient(150deg,var(--surf2),transparent)}
.stat b{display:block;font-family:var(--f-d);font-size:30px;line-height:1.1;background:linear-gradient(92deg,var(--cream),var(--cyan));-webkit-background-clip:text;background-clip:text;color:transparent}
.stat span{font-size:12.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em;font-weight:700}
.marq{margin:22px 0 6px;overflow:hidden;border-block:1px solid rgba(255,255,255,.07);padding:11px 0;mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.marq div{display:flex;gap:34px;width:max-content;animation:mv 34s linear infinite;font-family:var(--f-d);font-size:14px;color:var(--muted);letter-spacing:.04em}
.marq span{display:inline-flex;gap:10px;align-items:center;white-space:nowrap}
.marq b{color:var(--lime)}
@keyframes mv{to{transform:translateX(-50%)}}
.searchbig{display:flex;gap:10px;margin:24px 0 6px;flex-wrap:wrap}
.searchbig .box{flex:1 1 340px;display:flex;align-items:center;gap:12px;padding:15px 20px;border-radius:99px;background:var(--surf2);border:1px solid rgba(255,255,255,.12);transition:.25s}
.searchbig .box:focus-within{border-color:var(--lime);box-shadow:0 0 0 4px rgba(200,255,60,.13)}
.searchbig input{flex:1;background:none;border:0;outline:0;font-size:17px}
.searchbig input::placeholder{color:#7d74a0}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;padding:14px 22px;border-radius:99px;border:1px solid rgba(255,255,255,.14);
background:var(--surf2);font-weight:700;cursor:pointer;transition:.2s;white-space:nowrap}
.btn:hover{background:rgba(255,255,255,.13);transform:translateY(-2px)}
.btn.p{background:linear-gradient(92deg,var(--lime),var(--cyan));color:#100a22;border-color:transparent;font-weight:800;box-shadow:0 10px 28px rgba(200,255,60,.24)}
.btn.m{background:linear-gradient(92deg,var(--magenta),var(--violet));color:#fff;border-color:transparent;font-weight:800}
.btn.s{padding:9px 15px;font-size:13.5px}
.btn.on{background:linear-gradient(92deg,var(--magenta),var(--amber));color:#fff;border-color:transparent}
.filters{position:sticky;top:var(--nav);z-index:40;margin:18px 0 22px;padding:14px;border-radius:20px;
background:rgba(21,14,46,.86);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.09);box-shadow:0 18px 44px rgba(0,0,0,.4)}
.frow{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.frow+.frow{margin-top:11px;padding-top:11px;border-top:1px dashed rgba(255,255,255,.09)}
.chip{padding:8px 14px;border-radius:99px;border:1px solid rgba(255,255,255,.13);background:transparent;color:var(--muted);font-size:13.5px;font-weight:700;cursor:pointer;transition:.2s}
.chip:hover{color:var(--cream);border-color:var(--cyan)}
.chip.on{background:linear-gradient(92deg,var(--lime),var(--cyan));color:#100a22;border-color:transparent}
.fld{display:flex;align-items:center;gap:8px;padding:8px 13px;border-radius:13px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1)}
.fld label{font-size:11.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.09em;font-weight:800}
.fld input,.fld select{background:none;border:0;outline:0;font-size:14px;font-weight:600;max-width:150px}
.fld select option{background:#150e2e}
.fld input[type=number]{width:88px}
.sw{display:inline-flex;align-items:center;gap:9px;font-size:13.5px;font-weight:700;color:var(--muted);cursor:pointer;user-select:none}
.sw i{width:40px;height:22px;border-radius:99px;background:rgba(255,255,255,.13);position:relative;transition:.24s;flex:none}
.sw i::after{content:"";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:var(--cream);transition:.24s}
.sw.on{color:var(--cream)}
.sw.on i{background:linear-gradient(92deg,var(--lime),var(--cyan))}
.sw.on i::after{left:21px;background:#100a22}
.views{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.view{display:inline-flex;align-items:center;gap:7px;padding:6px 8px 6px 13px;border-radius:99px;background:rgba(139,92,246,.18);border:1px solid rgba(139,92,246,.4);font-size:13px;font-weight:700}
.view button{background:none;border:0;color:inherit;cursor:pointer;font-size:13px;font-weight:700;padding:0}
.view .del{color:var(--muted);font-size:15px;line-height:1;padding:0 3px}
.view .del:hover{color:var(--danger)}
.vform{display:none;gap:7px;align-items:center}
.vform.show{display:flex}
.vform input{padding:7px 12px;border-radius:99px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16);outline:0;font-size:13px;width:150px}
.resline{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 16px}
.resline b{font-family:var(--f-d);font-size:22px}
.resline span{color:var(--muted);font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(248px,1fr));gap:18px}
.grid.list{grid-template-columns:1fr}
.card{position:relative;border-radius:var(--r);overflow:hidden;background:linear-gradient(165deg,var(--surf2),rgba(255,255,255,.02));
border:1px solid rgba(255,255,255,.09);cursor:pointer;transition:transform .28s cubic-bezier(.2,.8,.3,1),box-shadow .28s,border-color .28s;display:flex;flex-direction:column}
.card:hover{transform:translateY(-6px);border-color:var(--line);box-shadow:0 22px 50px rgba(0,0,0,.55),0 0 0 1px rgba(200,255,60,.18)}
.ph{position:relative;aspect-ratio:4/3;background:linear-gradient(140deg,var(--ink3),var(--ink2));overflow:hidden}
.ph img{width:100%;height:100%;object-fit:cover;transition:transform .5s}
.card:hover .ph img{transform:scale(1.06)}
.ph-fallback{position:absolute;inset:0;display:none;align-items:center;justify-content:center;font-size:52px;opacity:.5}
.ph.noimg .ph-fallback{display:flex}
.price{position:absolute;left:10px;bottom:10px;padding:7px 13px;border-radius:99px;background:linear-gradient(92deg,var(--lime),var(--cyan));color:#100a22;font-weight:800;font-size:15px;box-shadow:0 6px 18px rgba(0,0,0,.4)}
.tag{position:absolute;left:10px;top:10px;padding:5px 11px;border-radius:99px;font-size:11.5px;font-weight:800;letter-spacing:.04em;backdrop-filter:blur(8px)}
.t-electronics{background:rgba(53,224,255,.22);border:1px solid rgba(53,224,255,.55);color:#bff4ff}
.t-clothes{background:rgba(255,47,135,.22);border:1px solid rgba(255,47,135,.55);color:#ffc7dd}
.t-art{background:rgba(255,180,61,.22);border:1px solid rgba(255,180,61,.55);color:#ffe1b3}
.fav{position:absolute;right:9px;top:9px;width:36px;height:36px;border-radius:50%;border:1px solid rgba(255,255,255,.18);
background:rgba(11,7,24,.6);backdrop-filter:blur(8px);color:#fff;cursor:pointer;font-size:16px;line-height:1;transition:.2s;display:grid;place-items:center}
.fav:hover{transform:scale(1.12);border-color:var(--magenta)}
.fav.on{background:linear-gradient(92deg,var(--magenta),var(--amber));border-color:transparent;color:#fff;box-shadow:0 0 18px rgba(255,47,135,.6)}
.badge{position:absolute;right:9px;bottom:10px;padding:5px 10px;border-radius:99px;font-size:11px;font-weight:800;background:rgba(11,7,24,.72);border:1px solid rgba(255,255,255,.2)}
.badge.top{background:linear-gradient(92deg,var(--amber),var(--magenta));color:#20100a;border-color:transparent}
.badge.res{background:rgba(255,180,61,.9);color:#241503;border-color:transparent}
.cb{padding:14px 15px 15px;display:flex;flex-direction:column;gap:9px;flex:1}
.cb h3{margin:0;font-size:15.5px;font-weight:700;line-height:1.32;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.meta{display:flex;gap:9px;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}
.row{display:flex;gap:8px;margin-top:auto}
.tg{flex:1;text-align:center;padding:9px 12px;border-radius:12px;background:rgba(53,224,255,.14);border:1px solid rgba(53,224,255,.36);color:#cdf5ff;font-size:13px;font-weight:700;transition:.2s}
.tg:hover{background:rgba(53,224,255,.26)}
.more{padding:9px 13px;border-radius:12px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);font-size:13px;font-weight:700;cursor:pointer;transition:.2s}
.more:hover{background:rgba(200,255,60,.18);border-color:var(--lime)}
.grid.list .card{flex-direction:row}
.grid.list .ph{width:230px;flex:none;aspect-ratio:auto}
.grid.list .cb{padding:18px 20px}
.grid.list .cb h3{font-size:18px;-webkit-line-clamp:1}
.empty{display:none;padding:64px 24px;text-align:center;border-radius:22px;border:1px dashed rgba(255,255,255,.16);background:var(--surf)}
.empty.show{display:block}
.empty .em{font-size:56px;margin-bottom:12px}
.empty h3{font-family:var(--f-d);font-size:23px;margin:0 0 8px}
.empty p{color:var(--muted);margin:0 0 20px}
.how{margin:74px 0 30px;padding:38px;border-radius:26px;border:1px solid rgba(255,255,255,.09);
background:linear-gradient(150deg,rgba(139,92,246,.16),rgba(53,224,255,.07) 55%,transparent)}
.how h2{font-family:var(--f-d);font-size:clamp(24px,3.4vw,36px);margin:0 0 8px;letter-spacing:-.02em}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:16px;margin:24px 0}
.step{padding:20px;border-radius:18px;background:rgba(11,7,24,.5);border:1px solid rgba(255,255,255,.09)}
.step b{display:grid;place-items:center;width:36px;height:36px;border-radius:12px;background:linear-gradient(135deg,var(--lime),var(--cyan));color:#100a22;font-family:var(--f-d);margin-bottom:11px}
.step h4{margin:0 0 6px;font-size:16px}
.step p{margin:0;color:var(--muted);font-size:14px}
.lotwrap{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:28px;padding:34px 0 10px}
.crumbs{display:flex;gap:8px;flex-wrap:wrap;font-size:13px;color:var(--muted);padding:18px 0 0}
.crumbs a:hover{color:var(--lime)}
.gal{border-radius:22px;overflow:hidden;border:1px solid rgba(255,255,255,.1);background:var(--ink2)}
.gal .main{aspect-ratio:4/3;background:linear-gradient(140deg,var(--ink3),var(--ink2));display:grid;place-items:center}
.gal .main img{width:100%;height:100%;object-fit:cover}
.thumbs{display:flex;gap:9px;padding:11px;overflow-x:auto}
.thumbs img{width:74px;height:58px;object-fit:cover;border-radius:11px;border:2px solid transparent;cursor:pointer;opacity:.62;transition:.2s;flex:none}
.thumbs img:hover,.thumbs img.on{opacity:1;border-color:var(--lime)}
.lotinfo h1{font-size:clamp(25px,3.6vw,40px);margin:10px 0 12px}
.bigprice{font-family:var(--f-d);font-size:clamp(28px,4vw,42px);background:linear-gradient(92deg,var(--lime),var(--cyan));-webkit-background-clip:text;background-clip:text;color:transparent;margin:6px 0 16px}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:11px;margin:16px 0}
.kv div{padding:13px 15px;border-radius:14px;background:var(--surf);border:1px solid rgba(255,255,255,.08)}
.kv span{display:block;font-size:11.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.09em;font-weight:800;margin-bottom:4px}
.desc{white-space:pre-wrap;color:#ded7f0;padding:18px;border-radius:16px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);margin:16px 0}
.acts{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}
.rel{margin:52px 0 20px}
.rel h2{font-family:var(--f-d);font-size:24px;margin:0 0 18px}
footer{position:relative;z-index:3;margin-top:70px;padding:44px 0 60px;border-top:1px solid rgba(255,255,255,.08);background:linear-gradient(180deg,transparent,rgba(139,92,246,.09))}
.fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:26px}
footer h5{font-family:var(--f-d);font-size:14px;margin:0 0 12px;letter-spacing:.04em}
footer a{display:block;color:var(--muted);font-size:14px;padding:4px 0;transition:.2s}
footer a:hover{color:var(--lime);transform:translateX(3px)}
.fnote{margin-top:28px;color:#7d74a0;font-size:12.5px;max-width:80ch}
.drawer{position:fixed;inset:0;z-index:80;display:none}
.drawer.open{display:block}
.dback{position:absolute;inset:0;background:rgba(6,3,16,.72);backdrop-filter:blur(6px);animation:fade .25s}
@keyframes fade{from{opacity:0}}
.dpanel{position:absolute;right:0;top:0;bottom:0;width:min(520px,100%);background:linear-gradient(180deg,#160f31,#0d0820);
border-left:1px solid rgba(255,255,255,.12);overflow-y:auto;padding:22px;animation:slide .32s cubic-bezier(.2,.85,.3,1);box-shadow:-30px 0 70px rgba(0,0,0,.6)}
@keyframes slide{from{transform:translateX(40px);opacity:.4}}
.dclose{position:sticky;top:0;float:right;width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.16);cursor:pointer;font-size:18px;z-index:2}
.dclose:hover{background:var(--danger);border-color:transparent}
.dgal{border-radius:18px;overflow:hidden;margin:8px 0 14px;background:var(--ink2);aspect-ratio:4/3;display:grid;place-items:center}
.dgal img{width:100%;height:100%;object-fit:cover}
.dthumbs{display:flex;gap:8px;overflow-x:auto;margin-bottom:14px;padding-bottom:4px}
.dthumbs img{width:66px;height:52px;object-fit:cover;border-radius:10px;border:2px solid transparent;opacity:.6;cursor:pointer;flex:none}
.dthumbs img.on,.dthumbs img:hover{opacity:1;border-color:var(--lime)}
.dpanel h2{font-family:var(--f-d);font-size:23px;margin:6px 0 8px;line-height:1.2}
.toast{position:fixed;left:50%;bottom:26px;transform:translate(-50%,26px);z-index:120;display:flex;align-items:center;gap:14px;
padding:13px 20px;border-radius:99px;background:rgba(21,14,46,.96);border:1px solid var(--line);box-shadow:0 18px 44px rgba(0,0,0,.6);
opacity:0;pointer-events:none;transition:.28s;font-size:14px;font-weight:600;max-width:92vw}
.toast.show{opacity:1;transform:translate(-50%,0);pointer-events:auto}
.toast button{background:none;border:0;color:var(--lime);font-weight:800;cursor:pointer;text-decoration:underline}
.totop{position:fixed;right:20px;bottom:22px;z-index:70;width:46px;height:46px;border-radius:50%;border:1px solid rgba(255,255,255,.16);
background:linear-gradient(135deg,var(--lime),var(--cyan));color:#100a22;font-size:19px;font-weight:800;cursor:pointer;opacity:0;pointer-events:none;transition:.28s;box-shadow:0 12px 30px rgba(0,0,0,.5)}
.totop.show{opacity:1;pointer-events:auto}
.totop:hover{transform:translateY(-4px)}
.reveal{opacity:0;transform:translateY(22px)}
.reveal.in{opacity:1;transform:none;transition:opacity .6s ease,transform .6s cubic-bezier(.2,.8,.3,1)}
@media (max-width:900px){.lotwrap{grid-template-columns:1fr}.nav .cta span{display:none}.grid.list .ph{width:150px}}
@media (max-width:620px){
.hero{padding:38px 0 14px}.filters{padding:11px;border-radius:16px}
.grid{grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:12px}
.cb{padding:11px 12px 12px}.cb h3{font-size:14px}.row{flex-direction:column}
.grid.list .card{flex-direction:column}.grid.list .ph{width:100%;aspect-ratio:4/3}
.dpanel{width:100%;top:auto;height:92vh;border-radius:22px 22px 0 0;border-left:0;border-top:1px solid rgba(255,255,255,.14);animation:up .32s cubic-bezier(.2,.85,.3,1)}
@keyframes up{from{transform:translateY(60px);opacity:.5}}
.how{padding:22px}.brand span{display:none}}
.ftoggle{display:none}
@media (max-width:900px){
.filters{position:static;top:auto;z-index:auto}
.ftoggle{display:inline-flex;width:100%;justify-content:center}
.filters.collapsed .frow{display:none}
.filters.collapsed .ftoggle{margin-bottom:0}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.reveal{opacity:1;transform:none}}
'''

JS = '''
(function(){
"use strict";
var P={};try{P=JSON.parse(document.getElementById("payload").textContent||"{}")}catch(e){P={}}
var LOTS=P.lots||[],BOT=P.bot||"",MODE=P.mode||"catalog",BASESEC=P.section||"";
var FK="jt_fav_v1",VK="jt_views_v1",UK="jt_ui_v1";
function ls(k,d){try{var v=localStorage.getItem(k);return v?JSON.parse(v):d}catch(e){return d}}
function sv(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
var fav=new Set(ls(FK,[])),views=ls(VK,[]),ui=ls(UK,{view:"grid"});
var S={q:"",sec:BASESEC,city:"",min:"",max:"",sort:"new",fav:false,photo:false,view:ui.view||"grid"};
function $(s){return document.querySelector(s)}
function $$(s){return Array.prototype.slice.call(document.querySelectorAll(s))}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
function money(n){return (Number(n)||0).toLocaleString("ru-RU")+" \\u20bd"}
function dt(s){if(!s)return"";var d=new Date(s);return isNaN(d)?"":("0"+d.getDate()).slice(-2)+"."+("0"+(d.getMonth()+1)).slice(-2)}
function tgUrl(l){return l.channel&&l.mid?"https://t.me/"+String(l.channel).replace(/^@/,"")+"/"+l.mid:(BOT?"https://t.me/"+BOT:"https://t.me")}
var tT;
function toast(msg,undo){var t=$("#toast");if(!t)return;t.innerHTML="<span>"+esc(msg)+"</span>";
 if(undo){var b=document.createElement("button");b.textContent="Отменить";b.onclick=function(){undo();t.classList.remove("show")};t.appendChild(b)}
 t.classList.add("show");clearTimeout(tT);tT=setTimeout(function(){t.classList.remove("show")},undo?5200:2600)}
function card(l){
 var sec=l.sec||"electronics",img=l.photos&&l.photos[0];
 var ph=img?'<img loading="lazy" src="/photo/'+encodeURIComponent(img)+'" alt="'+esc(l.model)+'" onerror="this.parentNode.classList.add(\\'noimg\\');this.remove()">':'';
 var badges="";if(l.promo)badges='<span class="badge top">\\ud83d\\udd25 ТОП</span>';else if(l.status==="RESERVED")badges='<span class="badge res">\\ud83d\\udd12 Резерв</span>';
 return '<article class="card reveal" data-id="'+l.id+'"><div class="ph'+(img?"":" noimg")+'">'+ph+
 '<span class="ph-fallback">'+(l.icon||"\\ud83d\\udce6")+'</span>'+
 '<button class="fav'+(fav.has(l.id)?" on":"")+'" data-fav="'+l.id+'" aria-label="В избранное">\\u2665</button>'+
 '<span class="tag t-'+sec+'">'+esc(l.secname)+'</span><span class="price">'+money(l.price)+'</span>'+badges+'</div>'+
 '<div class="cb"><h3>'+esc(l.model)+'</h3><div class="meta"><span>\\ud83c\\udf07 '+esc(l.city||"—")+'</span><span>· '+dt(l.created)+'</span>'+
 (l.rating?'<span>· \\u2b50 '+l.rating+'</span>':'')+'</div>'+
 '<div class="row"><a class="tg" href="'+tgUrl(l)+'" target="_blank" rel="noopener">Открыть в Telegram</a>'+
 '<button class="more" data-open="'+l.id+'">Подробнее</button></div></div></article>';
}
function filtered(){
 var q=S.q.trim().toLowerCase(),mn=S.min===""?null:Number(S.min),mx=S.max===""?null:Number(S.max);
 var r=LOTS.filter(function(l){
  if(S.sec&&l.sec!==S.sec)return false;
  if(S.city&&l.city!==S.city)return false;
  if(S.fav&&!fav.has(l.id))return false;
  if(S.photo&&!(l.photos&&l.photos.length))return false;
  if(mn!==null&&l.price<mn)return false;
  if(mx!==null&&l.price>mx)return false;
  if(q){var hay=(l.model+" "+l.desc+" "+l.city+" "+l.cat+" "+l.sub).toLowerCase();if(hay.indexOf(q)<0)return false}
  return true});
 var s=S.sort;
 r.sort(function(a,b){
  if(s==="cheap")return a.price-b.price;
  if(s==="exp")return b.price-a.price;
  if(s==="az")return String(a.model).localeCompare(String(b.model),"ru");
  if(s==="pop")return (b.promo?1:0)-(a.promo?1:0)||b.id-a.id;
  return b.id-a.id});
 return r;
}
function syncURL(){
 if(MODE!=="catalog")return;var p=new URLSearchParams();
 if(S.q)p.set("q",S.q);
 if(S.sec&&S.sec!==BASESEC)p.set("sec",S.sec);
 if(S.city)p.set("city",S.city);
 if(S.min!=="")p.set("min",S.min);
 if(S.max!=="")p.set("max",S.max);
 if(S.sort!=="new")p.set("sort",S.sort);
 history.replaceState(null,"",location.pathname+(p.toString()?"?"+p:""));
}
var io;
function observe(){
 if(!("IntersectionObserver" in window)){$$(".reveal").forEach(function(e){e.classList.add("in")});return}
 if(!io)io=new IntersectionObserver(function(en){en.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}})},{rootMargin:"0px 0px -40px 0px"});
 $$(".reveal:not(.in)").forEach(function(e){io.observe(e)});
}
function render(){
 var g=$("#grid");if(!g)return;var r=filtered();
 g.className="grid"+(S.view==="list"?" list":"");
 g.innerHTML=r.map(card).join("");
 $("#count").textContent=r.length;
 $("#empty").classList.toggle("show",r.length===0);
 var w=$("#word");if(w)w.textContent=(r.length%10===1&&r.length%100!==11)?"объявление":([2,3,4].indexOf(r.length%10)>=0&&[12,13,14].indexOf(r.length%100)<0)?"объявления":"объявлений";
 $$(".chip[data-sec]").forEach(function(c){c.classList.toggle("on",(c.dataset.sec||"")===S.sec)});
 var fc=$("#favcount");if(fc)fc.textContent=fav.size;
 observe();syncURL();
}
function paintDrawerFav(){var b=$("#dfav");if(b&&cur)b.classList.toggle("on",fav.has(cur.id))}
function toggleFav(id){
 var was=fav.has(id);
 if(was){fav.delete(id);toast("Убрано из избранного",function(){fav.add(id);sv(FK,Array.from(fav));render();paintDrawerFav();toast("Возвращено в избранное")})}
 else{fav.add(id);toast("Добавлено в избранное \\u2b50")}
 sv(FK,Array.from(fav));render();paintDrawerFav();
}
var cur=null;
function openLot(id){
 var l=null;for(var i=0;i<LOTS.length;i++){if(LOTS[i].id===id){l=LOTS[i];break}}
 if(!l)return;cur=l;
 var d=$("#drawer"),p=$("#dpanel"),imgs=l.photos||[];
 var gal=imgs.length?'<img id="dmain" src="/photo/'+encodeURIComponent(imgs[0])+'" alt="'+esc(l.model)+'" onerror="this.style.display=\\'none\\'">':'<span style="font-size:60px;opacity:.5">'+(l.icon||"\\ud83d\\udce6")+'</span>';
 var th=imgs.length>1?'<div class="dthumbs">'+imgs.map(function(f,i){return '<img class="'+(i?"":"on")+'" data-th="'+encodeURIComponent(f)+'" src="/photo/'+encodeURIComponent(f)+'" alt="">'}).join("")+'</div>':"";
 p.innerHTML='<button class="dclose" id="dclose" aria-label="Закрыть">\\u2715</button>'+
 '<span class="tag t-'+l.sec+'" style="position:static;display:inline-block">'+esc(l.secname)+'</span>'+
 (l.status==="RESERVED"?' <span class="badge res" style="position:static;display:inline-block">\\ud83d\\udd12 Резерв</span>':'')+
 '<div class="dgal">'+gal+'</div>'+th+
 '<h2>'+esc(l.model)+'</h2><div class="bigprice">'+money(l.price)+'</div>'+
 '<div class="kv"><div><span>Город</span>'+esc(l.city||"—")+'</div><div><span>Категория</span>'+esc(l.cat||"—")+(l.sub?" / "+esc(l.sub):"")+'</div>'+
 '<div><span>Доставка</span>'+esc(l.delivery||"—")+'</div><div><span>Размещено</span>'+dt(l.created)+'</div>'+
 (l.rating?'<div><span>Рейтинг продавца</span>\\u2b50 '+l.rating+' ('+l.rcount+')</div>':'')+'</div>'+
 '<div class="desc">'+esc(l.desc||"Описание не указано.")+'</div>'+
 '<div class="acts"><a class="btn p" href="'+tgUrl(l)+'" target="_blank" rel="noopener">Открыть в Telegram</a>'+
 '<button class="btn" id="dfav">\\u2665 В избранное</button>'+
 '<button class="btn" id="dshare">Поделиться</button>'+
 '<a class="btn" href="/lot/'+l.id+'">Отдельная страница</a></div>'+
 '<p style="color:var(--muted);font-size:13px">Связь с продавцом — в Telegram. JustTrade не хранит контакты и не участвует в оплате.</p>';
 d.classList.add("open");document.body.classList.add("lock");
 $("#dclose").onclick=closeLot;
 $("#dfav").classList.toggle("on",fav.has(l.id));
 $("#dfav").onclick=function(){toggleFav(l.id)};
 $("#dshare").onclick=function(){share(l)};
 $$("#dpanel [data-th]").forEach(function(t){t.onclick=function(){
  var m=$("#dmain");if(m)m.src="/photo/"+t.dataset.th;
  $$("#dpanel [data-th]").forEach(function(x){x.classList.remove("on")});t.classList.add("on")}});
}
function closeLot(){var d=$("#drawer");if(d)d.classList.remove("open");document.body.classList.remove("lock");cur=null}
function share(l){
 var url=location.origin+"/lot/"+l.id,txt=l.model+" — "+money(l.price)+" · "+(l.city||"")+" · JustTrade";
 if(navigator.share){navigator.share({title:l.model,text:txt,url:url}).catch(function(){})}
 else if(navigator.clipboard){navigator.clipboard.writeText(url).then(function(){toast("Ссылка скопирована \\ud83d\\udd17")},function(){toast(url)})}
 else toast(url);
}
function renderViews(){
 var w=$("#views");if(!w)return;
 w.innerHTML=views.map(function(v,i){return '<span class="view"><button data-vload="'+i+'">'+esc(v.name)+'</button><button class="del" data-vdel="'+i+'" aria-label="Удалить">\\u00d7</button></span>'}).join("")+
 '<button class="chip" id="vadd">+ Сохранить вид</button>'+
 '<span class="vform" id="vform"><input id="vname" placeholder="Название вида" maxlength="24"><button class="btn s p" id="vsave">OK</button></span>';
 $("#vadd").onclick=function(){$("#vform").classList.add("show");$("#vname").focus()};
 $("#vsave").onclick=function(){
  var n=($("#vname").value||"").trim();if(!n){toast("Введите название");return}
  views.push({name:n,s:JSON.parse(JSON.stringify(S))});sv(VK,views);renderViews();toast("Вид сохранён \\ud83d\\udcbe")};
 $("#vname").onkeydown=function(e){if(e.key==="Enter")$("#vsave").click()};
 $$("[data-vload]").forEach(function(b){b.onclick=function(){
  var v=views[+b.dataset.vload];if(!v)return;S=Object.assign(S,v.s);applyToUI();render();toast("Вид «"+v.name+"» применён")}});
 $$("[data-vdel]").forEach(function(b){b.onclick=function(){
  var i=+b.dataset.vdel,old=views[i];views.splice(i,1);sv(VK,views);renderViews();
  toast("Вид удалён",function(){views.splice(i,0,old);sv(VK,views);renderViews()})}});
}
function applyToUI(){
 var q=$("#q");if(q)q.value=S.q;
 var c=$("#city");if(c)c.value=S.city;
 var mn=$("#min");if(mn)mn.value=S.min;
 var mx=$("#max");if(mx)mx.value=S.max;
 var so=$("#sort");if(so)so.value=S.sort;
 var sf=$("#swfav");if(sf)sf.classList.toggle("on",S.fav);
 var sp=$("#swphoto");if(sp)sp.classList.toggle("on",S.photo);
 $$(".chip[data-view]").forEach(function(b){b.classList.toggle("on",b.dataset.view===S.view)});
}
function initCatalog(){
 var qs=new URLSearchParams(location.search);
 S.q=qs.get("q")||"";S.sec=qs.get("sec")||BASESEC||"";S.city=qs.get("city")||"";
 S.min=qs.get("min")||"";S.max=qs.get("max")||"";S.sort=qs.get("sort")||"new";
 var cities={};LOTS.forEach(function(l){if(l.city)cities[l.city]=1});
 var cs=Object.keys(cities).sort(function(a,b){return a.localeCompare(b,"ru")});
 var sel=$("#city");if(sel)sel.innerHTML='<option value="">Все города</option>'+cs.map(function(c){return '<option value="'+esc(c)+'">'+esc(c)+'</option>'}).join("");
 applyToUI();
 var ft=$("#ftoggle");
 if(ft){var fp=ft.closest(".filters");
  ft.onclick=function(){fp.classList.toggle("collapsed");
   ft.textContent=fp.classList.contains("collapsed")?"⚙️ Показать фильтры":"⚙️ Скрыть фильтры"};
  if(window.innerWidth<=900){fp.classList.add("collapsed");ft.textContent="⚙️ Показать фильтры"}}
 var q=$("#q"),t;
 if(q)q.addEventListener("input",function(){clearTimeout(t);t=setTimeout(function(){S.q=q.value;render()},160)});
 $$(".chip[data-sec]").forEach(function(c){c.onclick=function(){S.sec=c.dataset.sec||"";render()}});
 if(sel)sel.onchange=function(){S.city=sel.value;render()};
 ["min","max"].forEach(function(k){var e=$("#"+k);if(e)e.addEventListener("input",function(){S[k]=e.value.replace(/[^0-9]/g,"");render()})});
 var so=$("#sort");if(so)so.onchange=function(){S.sort=so.value;render()};
 var sf=$("#swfav");if(sf)sf.onclick=function(){S.fav=!S.fav;sf.classList.toggle("on",S.fav);render()};
 var sp=$("#swphoto");if(sp)sp.onclick=function(){S.photo=!S.photo;sp.classList.toggle("on",S.photo);render()};
 $$(".chip[data-view]").forEach(function(b){b.onclick=function(){S.view=b.dataset.view;ui.view=S.view;sv(UK,ui);applyToUI();render()}});
 var rs=$("#reset");if(rs)rs.onclick=function(){S={q:"",sec:BASESEC,city:"",min:"",max:"",sort:"new",fav:false,photo:false,view:S.view};applyToUI();render();toast("Фильтры сброшены")};
 var ex=$("#export");if(ex)ex.onclick=function(){
  var r=filtered(),rows=[["ID","Название","Цена","Город","Раздел","Категория","Ссылка"]].concat(r.map(function(l){
   return [l.id,l.model,l.price,l.city,l.secname,l.cat,location.origin+"/lot/"+l.id]}));
  var csv="\\ufeff"+rows.map(function(x){return x.map(function(c){return '"'+String(c).replace(/"/g,'""')+'"'}).join(";")}).join("\\n");
  var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));a.download="justtrade.csv";a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href)},2000);toast("Экспортировано: "+r.length)};
 renderViews();render();
 document.addEventListener("click",function(e){
  var f=e.target.closest("[data-fav]");if(f){e.preventDefault();e.stopPropagation();toggleFav(+f.dataset.fav);return}
  var o=e.target.closest("[data-open]");if(o){e.preventDefault();openLot(+o.dataset.open);return}
  var c=e.target.closest(".card");if(c&&!e.target.closest("a")){openLot(+c.dataset.id)}
 });
 var db=$("#dback");if(db)db.onclick=closeLot;
}
function initLot(){
 var l=P.lot;if(!l)return;
 $$("[data-th]").forEach(function(t){t.onclick=function(){
  var m=$("#mainimg");if(m)m.src="/photo/"+t.dataset.th;
  $$("[data-th]").forEach(function(x){x.classList.remove("on")});t.classList.add("on")}});
 var fb=$("#lfav");
 if(fb){fb.classList.toggle("on",fav.has(l.id));
  fb.onclick=function(){var was=fav.has(l.id);if(was)fav.delete(l.id);else fav.add(l.id);sv(FK,Array.from(fav));
   fb.classList.toggle("on",fav.has(l.id));toast(was?"Убрано из избранного":"Добавлено в избранное \\u2b50")}}
 var sh=$("#lshare");if(sh)sh.onclick=function(){share(l)};
 document.addEventListener("click",function(e){
  var f=e.target.closest("[data-fav]");if(f){e.preventDefault();e.stopPropagation();toggleFav(+f.dataset.fav);return}
  var o=e.target.closest("[data-open]");if(o){e.preventDefault();location.href="/lot/"+o.dataset.open;return}
  var c=e.target.closest(".card");if(c&&!e.target.closest("a")){location.href="/lot/"+c.dataset.id}
 });
}
document.addEventListener("keydown",function(e){
 if(e.key==="Escape")closeLot();
 if(e.key==="/"&&document.activeElement.tagName!=="INPUT"){var q=$("#q");if(q){e.preventDefault();q.focus()}}
});
window.addEventListener("scroll",function(){
 var h=document.documentElement,sc=h.scrollTop||document.body.scrollTop,mx=(h.scrollHeight-h.clientHeight)||1;
 var p=$("#prog");if(p)p.style.width=(sc/mx*100)+"%";
 var n=$("#nav");if(n)n.classList.toggle("on",sc>16);
 var t=$("#totop");if(t)t.classList.toggle("show",sc>620);
},{passive:true});
var tt=$("#totop");if(tt)tt.onclick=function(){window.scrollTo({top:0,behavior:"smooth"})};
function counters(){
 $$("[data-count]").forEach(function(el){
  var to=+el.dataset.count||0,st=performance.now(),du=900;
  function tick(now){var k=Math.min(1,(now-st)/du);el.textContent=Math.round(to*(1-Math.pow(1-k,3))).toLocaleString("ru-RU");if(k<1)requestAnimationFrame(tick)}
  requestAnimationFrame(tick)});
}
document.addEventListener("DOMContentLoaded",function(){
 if(MODE==="catalog")initCatalog();else initLot();
 counters();observe();
 var y=$("#year");if(y)y.textContent=new Date().getFullYear();
});
})();
'''

PAGE = """<!doctype html><html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>%%TITLE%%</title><meta name="description" content="%%DESC%%">
<link rel="canonical" href="%%CANON%%">
<meta property="og:type" content="website"><meta property="og:site_name" content="JustTrade">
<meta property="og:title" content="%%TITLE%%"><meta property="og:description" content="%%DESC%%">
<meta property="og:url" content="%%CANON%%"><meta property="og:image" content="%%OG%%">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0b0718">
%%VERIFY%%
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@400;600;800&family=Manrope:wght@400;500;700;800&display=swap" rel="stylesheet">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%230b0718'/%3E%3Ctext x='16' y='23' font-size='19' text-anchor='middle'%3E%F0%9F%9B%8D%3C/text%3E%3C/svg%3E">
<style>%%CSS%%</style>
<script type="application/ld+json">%%LD%%</script>
</head><body>
<div class="aurora"><i class="a1"></i><i class="a2"></i><i class="a3"></i></div><div class="mesh"></div><div class="grain"></div>
<header class="nav" id="nav"><div class="wrap">
<a class="brand" href="/"><span class="dot"></span><span>JUST<b>TRADE</b></span></a>
<nav class="nlinks">%%NAV%%</nav>
<a class="cta" href="%%BOTURL%%" target="_blank" rel="noopener">✈️ <span>Открыть бота</span></a>
</div></header><div class="prog" id="prog"></div>
<main>%%BODY%%</main>
<footer><div class="wrap"><div class="fgrid">
<div><h5>JUSTTRADE</h5><p style="color:var(--muted);font-size:14px;margin:0">Барахолка в Telegram: техника, одежда, искусство. Модерация, антидубль, реальные отзывы продавцов.</p></div>
<div><h5>Разделы</h5><a href="/c/electronics">📱 Электроника</a><a href="/c/clothes">👕 Одежда</a><a href="/c/art">🎨 Искусство</a><a href="/#how">Как разместить</a></div>
<div><h5>Каналы</h5><a href="https://t.me/JustTechnic" target="_blank" rel="noopener">@JustTechnic</a><a href="https://t.me/JstBranded" target="_blank" rel="noopener">@JstBranded</a><a href="https://t.me/JustArtsell" target="_blank" rel="noopener">@JustArtsell</a><a href="https://t.me/JustNovelty" target="_blank" rel="noopener">@JustNovelty</a></div>
<div><h5>Сервис</h5><a href="%%BOTURL%%" target="_blank" rel="noopener">Опубликовать объявление</a><a href="/sitemap.xml">Карта сайта</a><a href="/robots.txt">robots.txt</a><a href="/health">Статус</a></div>
</div><p class="fnote">© <span id="year">2026</span> JustTrade. Объявления размещают пользователи; сервис не участвует в сделках и оплате. Связь — через Telegram. Витрина обновляется автоматически при публикации в каналах.</p></div></footer>
<div class="drawer" id="drawer"><div class="dback" id="dback"></div><aside class="dpanel" id="dpanel" role="dialog" aria-modal="true"></aside></div>
<div class="toast" id="toast" role="status"></div><button class="totop" id="totop" aria-label="Наверх">↑</button>
<script id="payload" type="application/json">%%DATA%%</script>
<script>%%JS%%</script>
</body></html>"""


def _e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _money(n):
    try:
        return f"{int(n):,}".replace(",", " ") + " ₽"
    except Exception:
        return "Цена по запросу"


def _date(s):
    try:
        return datetime.fromisoformat(str(s)[:19]).strftime("%d.%m")
    except Exception:
        return ""


def _tg(l):
    ch, mid = l.get("channel"), l.get("mid")
    if ch and mid:
        return f"https://t.me/{str(ch).lstrip('@')}/{mid}"
    return l.get("boturl") or "https://t.me"


def _base(request):
    env = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    return env or str(request.url.origin())


def _verify():
    out = []
    y = (os.getenv("YANDEX_VERIFICATION") or "").strip()
    g = (os.getenv("GOOGLE_VERIFICATION") or "").strip()
    if y:
        out.append(f'<meta name="yandex-verification" content="{_e(y)}">')
    if g:
        out.append(f'<meta name="google-site-verification" content="{_e(g)}">')
    return "".join(out)


def _static_text(body):
    async def h(request):
        return web.Response(text=body, content_type="text/plain", charset="utf-8")
    return h


async def indexnow_ping(urls):
    key = (os.getenv("INDEXNOW_KEY") or "").strip()
    base = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    if not key or not base or not urls:
        return 0
    host = base.split("://")[-1]
    sent = 0
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
            for i in range(0, min(len(urls), 1000), 100):
                chunk = urls[i:i + 100]
                payload = {"host": host, "key": key,
                           "keyLocation": f"{base}/{key}.txt", "urlList": chunk}
                try:
                    async with s.post("https://yandex.com/indexnow", json=payload) as r:
                        await r.text()
                        if r.status in (200, 202):
                            sent += len(chunk)
                except Exception:
                    pass
    except Exception:
        pass
    return sent


async def _ratings(app):
    try:
        async with aiosqlite.connect(app["jt_db"]) as db:
            async with db.execute("SELECT target_id, AVG(rating), COUNT(*) FROM reviews WHERE status='APPROVED' GROUP BY target_id") as c:
                return {r[0]: (round(r[1], 1), r[2]) for r in await c.fetchall()}
    except Exception:
        return {}


def _row_to_lot(r, rt):
    sec = RU_SEC.get(r["section"] or "Электроника", "electronics")
    try:
        price = int(str(r["price"] or "0").replace(" ", "").replace(",", ""))
    except Exception:
        price = 0
    avg, cnt = rt.get(r["user_id"], (0.0, 0))
    return {"id": r["id"], "model": (r["model"] or "Без названия").strip(),
            "desc": (r["description"] or "").strip(), "price": price,
            "city": (r["city"] or "").strip(), "sec": sec, "secname": SEC_RU[sec],
            "icon": SEC_ICON[sec], "cat": r["category"] or "", "sub": r["subcategory"] or "",
            "delivery": r["delivery"] or "", "created": r["created_at"] or "",
            "photos": [p for p in (r["photos"] or "").split(",") if p][:10],
            "channel": r["channel"] or "", "mid": r["message_id"] or 0,
            "promo": bool(r["is_promoted"]), "status": r["status"],
            "rating": avg if cnt else 0, "rcount": cnt}


_SQL = ("SELECT id,user_id,section,category,subcategory,model,price,city,delivery,description,photos,"
        "created_at,channel,message_id,is_promoted,status FROM listings ")


async def _lots(app, limit=500):
    async with aiosqlite.connect(app["jt_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(_SQL + "WHERE status IN ('ACTIVE','RESERVED') ORDER BY is_promoted DESC, id DESC LIMIT ?", (limit,)) as c:
            rows = await c.fetchall()
    rt = await _ratings(app)
    return [_row_to_lot(r, rt) for r in rows]


async def _lot_by_id(app, lid):
    async with aiosqlite.connect(app["jt_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(_SQL + "WHERE id=? AND status IN ('ACTIVE','RESERVED')", (lid,)) as c:
            r = await c.fetchone()
    if not r:
        return None
    return _row_to_lot(r, await _ratings(app))


async def _boturl(app):
    if app.get("jt_botname"):
        return "https://t.me/" + app["jt_botname"]
    try:
        me = await app["jt_bot"].get_me()
        app["jt_botname"] = me.username or ""
    except Exception:
        app["jt_botname"] = ""
    return "https://t.me/" + app["jt_botname"] if app["jt_botname"] else "https://t.me"


def _nav(active):
    items = [("/", "Витрина", "")] + [(f"/c/{k}", f"{i} {n}", k) for k, n, i in SECTIONS] + [("/#how", "Как разместить", "how")]
    return "".join(f'<a href="{h}"{" class=\"act\"" if k == active else ""}>{_e(l)}</a>' for h, l, k in items)


def _card_html(l):
    img = l["photos"][0] if l["photos"] else ""
    ph = (f'<img loading="lazy" src="/photo/{_e(img)}" alt="{_e(l["model"])}" '
          f'onerror="this.parentNode.classList.add(\'noimg\');this.remove()">') if img else ""
    badges = '<span class="badge top">🔥 ТОП</span>' if l["promo"] else (
        '<span class="badge res">🔒 Резерв</span>' if l["status"] == "RESERVED" else "")
    rating = f'<span>· ⭐ {l["rating"]}</span>' if l["rating"] else ""
    return (f'<article class="card reveal" data-id="{l["id"]}"><div class="ph{"" if img else " noimg"}">{ph}'
            f'<span class="ph-fallback">{l["icon"]}</span>'
            f'<button class="fav" data-fav="{l["id"]}" aria-label="В избранное">♥</button>'
            f'<span class="tag t-{l["sec"]}">{_e(l["secname"])}</span>'
            f'<span class="price">{_money(l["price"])}</span>{badges}</div>'
            f'<div class="cb"><h3>{_e(l["model"])}</h3>'
            f'<div class="meta"><span>🌇 {_e(l["city"] or "—")}</span><span>· {_date(l["created"])}</span>{rating}</div>'
            f'<div class="row"><a class="tg" href="{_e(_tg(l))}" target="_blank" rel="noopener">Открыть в Telegram</a>'
            f'<button class="more" data-open="{l["id"]}">Подробнее</button></div></div></article>')


def _page(title, desc, canon, og, body, data, ld, nav_active, boturl):
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return (PAGE.replace("%%VERIFY%%", _verify()).replace("%%TITLE%%", _e(title)).replace("%%DESC%%", _e(desc))
            .replace("%%CANON%%", _e(canon)).replace("%%OG%%", _e(og))
            .replace("%%NAV%%", _nav(nav_active)).replace("%%BOTURL%%", _e(boturl))
            .replace("%%BODY%%", body).replace("%%CSS%%", CSS).replace("%%JS%%", JS)
            .replace("%%LD%%", json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c"))
            .replace("%%DATA%%", payload))


def _catalog_body(lots, cities, sec_key, boturl):
    shown = lots if not sec_key else [l for l in lots if l["sec"] == sec_key]
    head = ("Барахолка <em>в Telegram</em>" if not sec_key
            else f'{SEC_ICON[sec_key]} <em>{SEC_RU[sec_key]}</em> — объявления')
    lead = ("Живые объявления из каналов JustTrade: техника, одежда и искусство. "
            "Поиск по названию и городу, фильтр по цене, избранное и связь с продавцом в один клик."
            if not sec_key else
            f"Актуальные объявления раздела «{SEC_RU[sec_key]}». Все лоты прошли модерацию и проверку на дубли. "
            f"Связь с продавцом — прямо в Telegram.")
    cards = "".join(_card_html(l) for l in shown[:120])
    marq = "".join(f'<span>{i} <b>{n}</b></span>' for _, n, i in SECTIONS) * 2
    return f"""
<section class="hero"><div class="wrap">
<span class="kick"><i></i>Витрина обновляется автоматически</span>
<h1>{head}</h1><p class="lead">{_e(lead)}</p>
<div class="stats">
<div class="stat"><b data-count="{len(lots)}">0</b><span>Активных лотов</span></div>
<div class="stat"><b data-count="{len(cities)}">0</b><span>Городов</span></div>
<div class="stat"><b data-count="3">0</b><span>Раздела</span></div>
<div class="stat"><b data-count="24">0</b><span>Часа на модерацию</span></div>
</div>
<div class="marq"><div>{marq}</div></div>
<div class="searchbig">
<div class="box"><span>🔍</span><input id="q" type="search" placeholder="Что ищете? iPhone, куртка, картина…  ( / )" aria-label="Поиск"></div>
<a class="btn p" href="{_e(boturl)}" target="_blank" rel="noopener">＋ Опубликовать</a>
</div>
</div></section>
<section id="lots"><div class="wrap">
<div class="filters">
<button class="chip ftoggle" id="ftoggle" type="button">⚙️ Фильтры и сортировка</button>
<div class="frow">
<button class="chip" data-sec="">Все разделы</button>
<button class="chip" data-sec="electronics">📱 Электроника</button>
<button class="chip" data-sec="clothes">👕 Одежда</button>
<button class="chip" data-sec="art">🎨 Искусство</button>
<div class="fld"><label>Город</label><select id="city"></select></div>
<div class="fld"><label>Цена ₽</label><input id="min" type="number" min="0" placeholder="от"><span style="color:var(--muted)">—</span><input id="max" type="number" min="0" placeholder="до"></div>
<div class="fld"><label>Сортировка</label><select id="sort">
<option value="new">Сначала новые</option><option value="cheap">Дешевле</option>
<option value="exp">Дороже</option><option value="az">По названию</option><option value="pop">Сначала ТОП</option></select></div>
</div>
<div class="frow">
<span class="sw" id="swfav"><i></i>Избранное <b id="favcount">0</b></span>
<span class="sw" id="swphoto"><i></i>Только с фото</span>
<button class="chip" data-view="grid">▦ Плитка</button><button class="chip" data-view="list">☰ Список</button>
<button class="chip" id="export">⭳ CSV</button><button class="chip" id="reset">↺ Сброс</button>
<div class="views" id="views"></div>
</div>
</div>
<div class="resline"><b id="count">{len(shown)}</b><span id="word">объявлений</span><span>· связь с продавцом в Telegram</span></div>
<div class="grid" id="grid">{cards}</div>
<div class="empty" id="empty"><div class="em">🕵️</div><h3>Ничего не нашлось</h3>
<p>Попробуйте убрать фильтры или поискать по другому слову.</p>
<button class="btn p" onclick="document.getElementById('reset').click()">Сбросить фильтры</button></div>
</div></section>
<section class="how" id="how"><div class="wrap">
<h2>Как разместить объявление</h2>
<p class="lead">Первое размещение — бесплатно. Объявление появляется в канале раздела и на этой витрине.</p>
<div class="steps">
<div class="step"><b>1</b><h4>Откройте бота</h4><p>Нажмите «Опубликовать» и выберите раздел: техника, одежда или искусство.</p></div>
<div class="step"><b>2</b><h4>Заполните анкету</h4><p>Название, размер или память, описание, цена, город, доставка и до 10 фото.</p></div>
<div class="step"><b>3</b><h4>Модерация</h4><p>Проверяем фото и текст, отсеиваем дубли. Обычно занимает несколько часов.</p></div>
<div class="step"><b>4</b><h4>Публикация</h4><p>Лот выходит в канал и на витрину, покупатели пишут вам напрямую в Telegram.</p></div>
</div>
<a class="btn m" href="{_e(boturl)}" target="_blank" rel="noopener">✈️ Опубликовать бесплатно</a>
</div></section>"""


async def catalog(request):
    app = request.app
    lots = await _lots(app)
    cities = sorted({l["city"] for l in lots if l["city"]})
    sec = request.match_info.get("sec", "")
    if sec and sec not in SEC_RU:
        raise web.HTTPFound("/")
    base, boturl = _base(request), await _boturl(app)
    shown = [l for l in lots if not sec or l["sec"] == sec]
    canon = base + (f"/c/{sec}" if sec else "/")
    title = (f"{SEC_RU[sec]} — объявления барахолки JustTrade" if sec
             else "JustTrade — барахолка в Telegram: техника, одежда, искусство")
    desc = (f"{len(shown)} актуальных объявлений раздела «{SEC_RU[sec]}»: цены, города, фото. Связь с продавцом в Telegram."
            if sec else
            f"{len(lots)} живых объявлений в {len(cities)} городах. Поиск, фильтры по цене, избранное. Размещение бесплатно.")
    og = (base + "/photo/" + shown[0]["photos"][0]) if shown and shown[0]["photos"] else base + "/catalog-og.png"
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": title, "numberOfItems": len(shown),
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": base + "/lot/" + str(l["id"]), "name": l["model"]}
                              for i, l in enumerate(shown[:40])]}
    data = {"mode": "catalog", "lots": shown, "bot": app.get("jt_botname", ""), "section": sec}
    return web.Response(text=_page(title, desc, canon, og, _catalog_body(lots, cities, sec, boturl),
                                   data, ld, sec, boturl),
                        content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "public, max-age=120"})


async def lot_page(request):
    app = request.app
    try:
        lid = int(request.match_info["lid"])
    except (KeyError, ValueError):
        raise web.HTTPFound("/")
    base, boturl = _base(request), await _boturl(app)
    l = await _lot_by_id(app, lid)
    if not l:
        body = ('<div class="wrap" style="padding:90px 0"><h1>Объявление недоступно</h1>'
                '<p class="lead">Лот продан, снят с публикации или ещё не прошёл модерацию.</p>'
                '<a class="btn p" href="/">← Ко всем объявлениям</a></div>')
        return web.Response(text=_page("Объявление недоступно — JustTrade", "Лот продан или снят с публикации.",
                                       base + "/lot/" + str(lid), base + "/catalog-og.png", body,
                                       {"mode": "lot", "lot": None, "bot": app.get("jt_botname", "")},
                                       {"@context": "https://schema.org", "@type": "WebPage", "name": "Недоступно"},
                                       "", boturl), content_type="text/html", charset="utf-8", status=404)
    l["boturl"] = boturl
    imgs = l["photos"]
    main = (f'<img id="mainimg" src="/photo/{_e(imgs[0])}" alt="{_e(l["model"])}" '
            f'onerror="this.style.display=\'none\'">') if imgs else f'<span style="font-size:70px;opacity:.5">{l["icon"]}</span>'
    thumbs = ('<div class="thumbs">' + "".join(
        f'<img class="{"" if i else "on"}" data-th="{_e(f)}" src="/photo/{_e(f)}" alt="">'
        for i, f in enumerate(imgs)) + "</div>") if len(imgs) > 1 else ""
    rel = [x for x in await _lots(app, 200) if x["sec"] == l["sec"] and x["id"] != l["id"]][:4]
    relhtml = "".join(_card_html(x) for x in rel)
    rating = (f'<div><span>Рейтинг продавца</span>⭐ {l["rating"]} ({l["rcount"]})</div>' if l["rating"] else "")
    resb = ' <span class="badge res" style="position:static;display:inline-block">🔒 Резерв</span>' if l["status"] == "RESERVED" else ""
    body = f"""
<div class="wrap"><div class="crumbs"><a href="/">Витрина</a> › <a href="/c/{l["sec"]}">{_e(l["secname"])}</a> › <span>{_e(l["model"])}</span></div>
<div class="lotwrap">
<div><div class="gal"><div class="main">{main}</div>{thumbs}</div>
<div class="desc">{_e(l["desc"] or "Описание не указано.")}</div></div>
<div class="lotinfo">
<span class="tag t-{l["sec"]}" style="position:static;display:inline-block">{_e(l["secname"])}</span>{resb}
<h1>{_e(l["model"])}</h1><div class="bigprice">{_money(l["price"])}</div>
<div class="kv"><div><span>Город</span>{_e(l["city"] or "—")}</div>
<div><span>Категория</span>{_e(l["cat"] or "—")}</div>
<div><span>Подкатегория</span>{_e(l["sub"] or "—")}</div>
<div><span>Доставка</span>{_e(l["delivery"] or "—")}</div>
<div><span>Размещено</span>{_date(l["created"])}</div>{rating}</div>
<div class="acts"><a class="btn p" href="{_e(_tg(l))}" target="_blank" rel="noopener">✈️ Написать продавцу</a>
<button class="btn" id="lfav">♥ В избранное</button><button class="btn" id="lshare">Поделиться</button></div>
<p style="color:var(--muted);font-size:13.5px">Связь и оплата — напрямую между вами и продавцом в Telegram.
JustTrade проверяет объявления на дубли и спам, но не участвует в сделках.</p>
<a class="btn s" href="/c/{l["sec"]}">← Ещё в разделе «{_e(l["secname"])}»</a>
</div></div>
<div class="rel"><h2>Похожие объявления</h2><div class="grid">{relhtml}</div></div></div>"""
    ld = {"@context": "https://schema.org", "@type": "Product", "name": l["model"],
          "description": (l["desc"] or l["model"])[:400],
          "image": [base + "/photo/" + f for f in imgs[:5]],
          "category": l["cat"] or l["secname"],
          "offers": {"@type": "Offer", "price": l["price"], "priceCurrency": "RUB",
                     "availability": "https://schema.org/InStock" if l["status"] == "ACTIVE" else "https://schema.org/LimitedAvailability",
                     "url": base + "/lot/" + str(l["id"]), "areaServed": l["city"] or "Россия"}}
    og = base + "/photo/" + imgs[0] if imgs else base + "/catalog-og.png"
    desc = f'{l["model"]} — {_money(l["price"])}{", " + l["city"] if l["city"] else ""}. {(l["desc"] or "")[:120]}'
    return web.Response(text=_page(f'{l["model"]} — {_money(l["price"])} | JustTrade', desc,
                                   base + "/lot/" + str(l["id"]), og, body,
                                   {"mode": "lot", "lot": l, "bot": app.get("jt_botname", "")}, ld, l["sec"], boturl),
                        content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "public, max-age=180"})


async def photo(request):
    fid = request.match_info["fid"]
    cache = request.app["jt_cache"]
    now = time.time()
    hit = cache.get(fid)
    if hit and now - hit[0] < 604800:
        data, ct = hit[1], hit[2]
    else:
        bot = request.app["jt_bot"]
        try:
            f = await bot.get_file(fid)
            url = f"https://api.telegram.org/file/bot{bot.token}/{f.file_path}"
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as s:
                async with s.get(url) as r:
                    if r.status != 200:
                        raise web.HTTPNotFound()
                    data = await r.read()
                    ct = r.headers.get("Content-Type", "image/jpeg")
        except web.HTTPNotFound:
            raise
        except Exception:
            raise web.HTTPNotFound()
        if len(cache) > 400:
            cache.clear()
        cache[fid] = (now, data, ct)
    return web.Response(body=data, content_type=ct,
                        headers={"Cache-Control": "public, max-age=604800, immutable"})


async def api_lots(request):
    return web.json_response(await _lots(request.app), headers={"Cache-Control": "public, max-age=60"})


async def sitemap(request):
    base = _base(request)
    lots = await _lots(request.app, 4000)
    urls = [(base + "/", "daily", "1.0", "")] + [(base + "/c/" + k, "daily", "0.8", "") for k, _, _ in SECTIONS]
    for l in lots:
        urls.append((base + "/lot/" + str(l["id"]), "weekly", "0.7", (l["created"] or "")[:10]))
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        parts.append("<url><loc>" + html.escape(u[0]) + "</loc>"
                     + (f"<lastmod>{u[3]}</lastmod>" if u[3] else "")
                     + f"<changefreq>{u[1]}</changefreq><priority>{u[2]}</priority></url>")
    parts.append("</urlset>")
    return web.Response(text="".join(parts), content_type="application/xml", charset="utf-8",
                        headers={"Cache-Control": "public, max-age=600"})


async def robots(request):
    base = _base(request)
    txt = ("User-agent: *\nAllow: /\nDisallow: /webhook\nDisallow: /avito_oauth\n"
           "Disallow: /api/\nDisallow: /health\n\n"
           f"Sitemap: {base}/sitemap.xml\n")
    return web.Response(text=txt, content_type="text/plain", charset="utf-8")


def _og_png():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    im = Image.new("RGB", (1200, 630), (11, 7, 24))
    d = ImageDraw.Draw(im)
    for y in range(630):
        t = y / 629.0
        d.line([(0, y), (1200, y)], fill=(int(11 + 31 * t), int(7 + 14 * t), int(24 + 56 * t)))
    ov = Image.new("RGBA", (1200, 630), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse((820, -110, 1260, 330), fill=(255, 47, 135, 95))
    od.ellipse((-90, 360, 400, 850), fill=(53, 224, 255, 80))
    od.ellipse((420, 430, 900, 910), fill=(200, 255, 60, 45))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)

    def font(sz):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                  "/Library/Fonts/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                continue
        try:
            return ImageFont.load_default(size=sz)
        except Exception:
            return ImageFont.load_default()
    d.text((80, 200), "JUSTTRADE", font=font(96), fill=(200, 255, 60))
    d.text((80, 330), "Барахолка в Telegram", font=font(46), fill=(247, 242, 232))
    d.text((80, 405), "Техника · Одежда · Искусство", font=font(32), fill=(168, 159, 201))
    d.text((80, 500), "Модерация · Антидубль · Отзывы продавцов", font=font(26), fill=(53, 224, 255))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


async def og_image(request):
    app = request.app
    if not app.get("jt_og"):
        app["jt_og"] = _og_png()
    data = app.get("jt_og")
    if data:
        return web.Response(body=data, content_type="image/png",
                            headers={"Cache-Control": "public, max-age=86400"})
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630">'
           '<rect width="1200" height="630" fill="#0b0718"/>'
           '<circle cx="980" cy="120" r="200" fill="#ff2f87" opacity=".35"/>'
           '<circle cx="180" cy="540" r="220" fill="#35e0ff" opacity=".28"/>'
           '<text x="80" y="270" font-family="sans-serif" font-size="92" font-weight="800" fill="#c8ff3c">JUSTTRADE</text>'
           '<text x="80" y="350" font-family="sans-serif" font-size="44" fill="#f7f2e8">Baraholka v Telegram</text></svg>')
    return web.Response(text=svg, content_type="image/svg+xml",
                        headers={"Cache-Control": "public, max-age=86400"})


def _yandex_token():
    t = (os.getenv("YANDEX_TOKEN") or "7daf7d7c3ea76e5e").strip().replace("yandex_", "").replace(".html", "")
    return t if re.fullmatch(r"[0-9a-fA-F]{8,64}", t) else ""


def _google_token():
    t = (os.getenv("GOOGLE_TOKEN") or "").strip().replace(".html", "").replace("google-site-verification:", "").strip()
    if t and not t.startswith("google"):
        t = "google" + t
    return t if re.fullmatch(r"google[0-9a-zA-Z]{8,64}", t) else ""


def _static_html(body):
    async def h(request):
        return web.Response(text=body, content_type="text/html", charset="utf-8")
    return h


async def api_indexnow(request):
    key = (os.getenv("INDEXNOW_KEY") or "").strip()
    if not key or request.query.get("key") != key:
        raise web.HTTPForbidden(text="bad key")
    base = _base(request)
    lots = await _lots(request.app, 1000)
    urls = [base + "/"] + [base + "/c/" + k for k, _, _ in SECTIONS] + [base + "/lot/" + str(l["id"]) for l in lots]
    n = await indexnow_ping(urls)
    return web.json_response({"sent": n, "total": len(urls)})


VCSS = '''
*{box-sizing:border-box}body{margin:0;background:#0b0718;color:#f7f2e8;font:16px/1.55 "Manrope",system-ui,sans-serif;padding:34px 18px}
.w{max-width:860px;margin:0 auto}
h1{font-size:30px;margin:0 0 6px;letter-spacing:-.02em}
p.s{color:#a89fc9;margin:0 0 24px}
.c{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.045);border-radius:16px;padding:16px 18px;margin-bottom:12px;display:flex;gap:14px;align-items:flex-start;flex-wrap:wrap}
.c b{min-width:210px;font-size:14px;text-transform:uppercase;letter-spacing:.08em;color:#a89fc9}
.v{flex:1;min-width:240px;word-break:break-all;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px}
.ok{color:#c8ff3c;font-weight:700}.no{color:#ff4d5e;font-weight:700}
a{color:#35e0ff}
button{margin-top:18px;padding:13px 22px;border-radius:99px;border:0;cursor:pointer;font-weight:800;
background:linear-gradient(92deg,#c8ff3c,#35e0ff);color:#100a22;font-size:15px}
#r{margin-top:14px;color:#a89fc9;font-size:14px}
'''


async def verify_page(request):
    app = request.app
    base = _base(request)
    yt, gt = _yandex_token(), _google_token()
    key = (os.getenv("INDEXNOW_KEY") or "").strip()
    ymeta = (os.getenv("YANDEX_VERIFICATION") or "").strip()
    gmeta = (os.getenv("GOOGLE_VERIFICATION") or "").strip()
    lots = await _lots(app, 5000)

    def row(name, ok, value):
        mark = '<span class="ok">готово</span>' if ok else '<span class="no">не настроено</span>'
        return f'<div class="c"><b>{name}</b><div class="v">{mark}<br>{value}</div></div>'

    rows = [
        row("Витрина", True, f'<a href="/">{base}/</a>'),
        row("Карта сайта", True, f'<a href="/sitemap.xml">{base}/sitemap.xml</a> · страниц: {len(lots) + 4}'),
        row("robots.txt", True, f'<a href="/robots.txt">{base}/robots.txt</a>'),
        row("Яндекс · HTML-файл", bool(yt), (f'<a href="/yandex_{yt}.html">{base}/yandex_{yt}.html</a>' if yt else "задайте YANDEX_TOKEN")),
        row("Яндекс · метатег", bool(ymeta), "тег в head всех страниц" if ymeta else "задайте YANDEX_VERIFICATION"),
        row("Google · метатег", bool(gmeta), "тег в head всех страниц" if gmeta else "задайте GOOGLE_VERIFICATION"),
        row("Google · HTML-файл", bool(gt), (f'<a href="/{gt}.html">{base}/{gt}.html</a>' if gt else "задайте GOOGLE_TOKEN")),
        row("IndexNow", bool(key), (f'<a href="/{key}.txt">{base}/{key}.txt</a>' if key else "задайте INDEXNOW_KEY")),
    ]
    btn = (f'<button id="ping">⚡️ Отправить все URL в IndexNow</button><div id="r"></div>'
           if key else '<div id="r">IndexNow выключен: нет ключа.</div>')
    script = ""
    if key:
        script = ("<script>document.getElementById('ping').onclick=async function(){"
                  "var r=document.getElementById('r');r.textContent='Отправляю…';"
                  f"try{{var x=await fetch('/api/indexnow?key={key}',{{method:'POST'}});"
                  "var j=await x.json();r.textContent='Отправлено '+j.sent+' из '+j.total+' URL.';}"
                  "catch(e){r.textContent='Ошибка: '+e;}}</script>")
    body = ("<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<meta name='robots' content='noindex,nofollow'><title>Диагностика SEO — JustTrade</title>"
            f"<style>{VCSS}</style></head><body><div class='w'>"
            "<h1>Диагностика подключения к поиску</h1>"
            "<p class='s'>Проверьте, что все ссылки открываются без 404, затем подтверждайте права в вебмастерах.</p>"
            + "".join(rows) + btn + "<p class='s' style='margin-top:22px'><a href='/'>← на витрину</a></p>"
            f"</div>{script}</body></html>")
    return web.Response(text=body, content_type="text/html", charset="utf-8")


def setup_catalog(app, db_path, bot):
    app["jt_db"] = db_path
    app["jt_bot"] = bot
    app["jt_cache"] = {}
    app.router.add_get("/", catalog)
    app.router.add_get("/catalog", catalog)
    app.router.add_get("/c/{sec}", catalog)
    app.router.add_get("/lot/{lid}", lot_page)
    app.router.add_get("/photo/{fid}", photo)
    app.router.add_get("/api/lots", api_lots)
    app.router.add_get("/sitemap.xml", sitemap)
    app.router.add_get("/robots.txt", robots)
    app.router.add_get("/catalog-og.png", og_image)
    app.router.add_get("/verify", verify_page)
    app.router.add_post("/api/indexnow", api_indexnow)
    for n_env, b_env in (("YANDEX_FILE_NAME", "YANDEX_FILE_BODY"),
                         ("GOOGLE_FILE_NAME", "GOOGLE_FILE_BODY")):
        n = (os.getenv(n_env) or "").strip().lstrip("/")
        b = (os.getenv(b_env) or "").strip()
        if n and b:
            app.router.add_get("/" + n, _static_text(b))
    yt = _yandex_token()
    if yt:
        ybody = ("<html>\n"
                 "    <head>\n"
                 '        <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">\n'
                 "    </head>\n"
                 f"    <body>Verification: {yt}</body>\n"
                 "</html>")
        app.router.add_get(f"/yandex_{yt}.html", _static_html(ybody))
    gt = _google_token()
    if gt:
        app.router.add_get(f"/{gt}.html", _static_text(f"google-site-verification: {gt}.html"))
    key = (os.getenv("INDEXNOW_KEY") or "").strip()
    if re.fullmatch(r"[0-9a-fA-F]{16,64}", key):
        app.router.add_get(f"/{key}.txt", _static_text(key))