# ============ brand.py v2 — свой логотип + синяя айдентика JustTrade ============
import os, io, re, time
from aiohttp import web

DEFAULT_CROP = (0.315, 0.21, 0.685, 0.57)
FILES = ["assets/logo.png", "assets/logo.jpg", "assets/logo.jpeg", "assets/logo.webp", "assets/logo.svg",
         "logo.png", "logo.jpg", "logo.jpeg", "logo.webp", "logo.svg"]
_CACHE = {}


def reset_cache():
    _CACHE.clear()


LOGO_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" role="img" aria-label="JustTrade">
<defs><linearGradient id="jt" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#1533c9"/><stop offset=".52" stop-color="#2f8bff"/><stop offset="1" stop-color="#7ee0ff"/></linearGradient>
<linearGradient id="sh" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff" stop-opacity=".34"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>
<rect x="2" y="2" width="60" height="60" rx="18" fill="url(#jt)"/>
<rect x="2" y="2" width="60" height="31" rx="18" fill="url(#sh)"/>
<rect x="8.5" y="8.5" width="47" height="47" rx="13.5" fill="#050d22" fill-opacity=".93"/>
<g fill="none" stroke="#eaf4ff" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round">
<path d="M19 26h20.5"/><path d="M33.5 20.5l6 5.5-6 5.5"/><path d="M45 38H24.5"/><path d="M30.5 32.5l-6 5.5 6 5.5"/></g>
<circle cx="52.5" cy="11.5" r="3.1" fill="#7ee0ff"/></svg>'''

BRAND_CSS = '''
:root{--ink:#050b1c;--ink2:#0a1430;--ink3:#10214d;--lime:#5ab0ff;--cyan:#35e0ff;--violet:#3f6dff;
--cream:#eef4ff;--muted:#93a6cf;--line:rgba(90,176,255,.24);--surf:rgba(255,255,255,.05);--surf2:rgba(255,255,255,.08)}
body{background:#050b1c;color:#eef4ff}
::selection{background:#5ab0ff;color:#04122b}
*{scrollbar-color:#5ab0ff #0a1430}
::-webkit-scrollbar-track{background:#0a1430}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#1533c9,#5ab0ff,#7ee0ff)}
::-webkit-scrollbar-thumb:hover{background:linear-gradient(180deg,#2f8bff,#35e0ff)}
.a1{background:radial-gradient(circle at 30% 30%,#1533c9,transparent 65%)}
.a2{background:radial-gradient(circle at 60% 40%,#2f8bff,transparent 62%)}
.a3{background:radial-gradient(circle at 50% 50%,#35e0ff,transparent 60%)}
.aurora{opacity:.5}
.mesh{background-image:linear-gradient(rgba(120,180,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(120,180,255,.05) 1px,transparent 1px)}
.nav{background:rgba(5,11,28,.76);border-bottom:1px solid rgba(90,176,255,.16)}
.nav.on{background:rgba(5,11,28,.94);box-shadow:0 12px 40px rgba(0,10,35,.7)}
.brand .dot{background:url(/logo-mark) center/contain no-repeat;box-shadow:none;border-radius:8px}
.brand>span:not(.dot){background:linear-gradient(96deg,#2f6bff 4%,#4aa8ff 46%,#9fe8ff 96%);
-webkit-background-clip:text;background-clip:text;color:transparent;-webkit-text-fill-color:transparent}
.brand b{background:none!important;color:transparent;-webkit-text-fill-color:transparent}
.nlinks a.act{background:linear-gradient(92deg,#1533c9,#1b4dff);color:#fff}
.nlinks a:hover{color:#eef4ff;background:rgba(90,176,255,.14)}
.prog{background:linear-gradient(90deg,#1533c9,#5ab0ff,#35e0ff);box-shadow:0 0 14px rgba(90,176,255,.6)}
.kick{color:#9fc9ff;border-color:rgba(90,176,255,.32)}
.kick i{background:#5ab0ff;box-shadow:0 0 12px #5ab0ff}
h1 em{background:linear-gradient(96deg,#2f6bff 6%,#4aa8ff 44%,#9fe8ff 92%);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero{position:relative}
.hero::before{content:"";position:absolute;right:-30px;top:10px;width:330px;height:330px;
background:url(/logo-mark) center/contain no-repeat;opacity:.08;pointer-events:none}
.stat b{background:linear-gradient(92deg,#eef4ff,#5ab0ff);-webkit-background-clip:text;background-clip:text;color:transparent}
.marq b{color:#9fc9ff}
.searchbig .box:focus-within{border-color:#5ab0ff;box-shadow:0 0 0 4px rgba(90,176,255,.16)}
.btn.p{background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;box-shadow:0 10px 28px rgba(47,139,255,.32)}
.btn.m{background:linear-gradient(92deg,#1533c9,#3f6dff);color:#fff}
.btn.on{background:linear-gradient(92deg,#ff2f87,#ffb43d);color:#fff}
.filters{background:rgba(10,20,48,.88);border-color:rgba(90,176,255,.18)}
.chip:hover{color:#eef4ff;border-color:#5ab0ff}
.chip.on{background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b}
.price{background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b}
.card:hover{border-color:rgba(90,176,255,.4);box-shadow:0 22px 50px rgba(0,8,30,.65),0 0 0 1px rgba(90,176,255,.25)}
.tg{background:rgba(90,176,255,.16);border-color:rgba(90,176,255,.42);color:#d6e9ff}
.tg:hover{background:rgba(90,176,255,.3)}
.more:hover{background:rgba(90,176,255,.2);border-color:#5ab0ff}
.sw.on i{background:linear-gradient(92deg,#1533c9,#5ab0ff)}
.sw.on i::after{background:#eef4ff}
.view{background:rgba(63,109,255,.2);border-color:rgba(63,109,255,.5)}
.step b{background:linear-gradient(135deg,#5ab0ff,#9fe8ff);color:#04122b}
.how{background:linear-gradient(150deg,rgba(21,51,201,.24),rgba(53,224,255,.08) 55%,transparent)}
.bigprice{background:linear-gradient(92deg,#5ab0ff,#9fe8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
.dpanel{background:linear-gradient(180deg,#0a1430,#050b1c);border-left-color:rgba(90,176,255,.22)}
.toast{background:rgba(10,20,48,.97);border-color:rgba(90,176,255,.4)}
.toast button{color:#9fc9ff}
.totop{background:linear-gradient(135deg,#5ab0ff,#9fe8ff);color:#04122b}
footer{background:linear-gradient(180deg,transparent,rgba(21,51,201,.16))}
footer h5{background:linear-gradient(92deg,#4aa8ff,#9fe8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
footer a:hover{color:#9fc9ff}
.fnote{color:#7f92bd}
.crumbs a:hover{color:#9fc9ff}
.thumbs img:hover,.thumbs img.on,.dthumbs img.on,.dthumbs img:hover{border-color:#5ab0ff}
:focus-visible{outline-color:#5ab0ff}
'''

PAGE_CSS = '''
*{box-sizing:border-box}
body{margin:0;background:#050b1c;color:#eef4ff;font:16px/1.55 "Manrope",system-ui,-apple-system,"Segoe UI",sans-serif;padding:0 0 60px}
.wrap{width:min(1000px,92vw);margin:0 auto}
header{padding:32px 0 8px}
a.back{color:#9fc9ff;text-decoration:none;font-weight:700;font-size:14px}
.stage{margin:20px 0 24px;padding:40px;border-radius:28px;border:1px solid rgba(90,176,255,.22);
background:radial-gradient(120% 120% at 20% 0%,rgba(21,51,201,.4),transparent 60%),linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.02));
display:flex;gap:36px;align-items:center;flex-wrap:wrap;box-shadow:0 30px 70px rgba(0,8,30,.6)}
.stage img.full{width:250px;height:250px;object-fit:contain;border-radius:22px;filter:drop-shadow(0 18px 40px rgba(47,139,255,.45))}
.lock h1{margin:0;font-size:clamp(34px,6vw,60px);letter-spacing:-.035em;font-weight:800;
background:linear-gradient(96deg,#2f6bff 4%,#4aa8ff 46%,#9fe8ff 96%);-webkit-background-clip:text;background-clip:text;color:transparent}
.lock p{margin:8px 0 0;color:#93a6cf;max-width:46ch}
.acts{display:flex;gap:10px;flex-wrap:wrap;margin-top:20px}
.btn{display:inline-flex;align-items:center;gap:8px;padding:12px 20px;border-radius:99px;border:1px solid rgba(90,176,255,.3);
background:rgba(255,255,255,.06);color:#eef4ff;font-weight:700;cursor:pointer;text-decoration:none;transition:.2s;font-size:14.5px}
.btn:hover{transform:translateY(-2px);background:rgba(90,176,255,.18)}
.btn.p{background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;border-color:transparent;font-weight:800}
h2{font-size:19px;margin:32px 0 14px}
.sizes{display:flex;gap:22px;align-items:flex-end;flex-wrap:wrap;padding:24px;border-radius:20px;
border:1px solid rgba(255,255,255,.09);background:rgba(255,255,255,.04)}
.sizes figure{margin:0;text-align:center}
.sizes img{display:block;margin:0 auto 8px;image-rendering:auto}
.sizes figcaption{font-size:12px;color:#93a6cf}
.pal{display:grid;grid-template-columns:repeat(auto-fill,minmax(148px,1fr));gap:12px}
.sw{border-radius:16px;border:1px solid rgba(255,255,255,.1);overflow:hidden;cursor:pointer;transition:.2s;background:rgba(255,255,255,.04)}
.sw:hover{transform:translateY(-3px);border-color:rgba(90,176,255,.5)}
.sw i{display:block;height:70px}
.sw div{padding:10px 12px}.sw b{display:block;font-size:13px}
.sw span{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:#93a6cf}
.how{padding:22px;border-radius:20px;border:1px solid rgba(90,176,255,.22);background:rgba(21,51,201,.14)}
.how ol{margin:10px 0 0;padding-left:20px;color:#c6d6f5}
.how code{font-family:ui-monospace,Menlo,Consolas,monospace;background:rgba(255,255,255,.08);padding:2px 7px;border-radius:7px;font-size:13px}
#t{position:fixed;left:50%;bottom:26px;transform:translate(-50%,20px);opacity:0;pointer-events:none;transition:.25s;
padding:12px 20px;border-radius:99px;background:rgba(10,20,48,.97);border:1px solid rgba(90,176,255,.4);font-weight:700;font-size:14px}
#t.on{opacity:1;transform:translate(-50%,0)}
*{scrollbar-width:thin;scrollbar-color:#5ab0ff #0a1430}
::-webkit-scrollbar{width:11px}::-webkit-scrollbar-track{background:#0a1430}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#1533c9,#5ab0ff,#7ee0ff);border-radius:99px;border:3px solid #0a1430}
@media(max-width:620px){.stage{padding:24px;gap:20px}.stage img.full{width:170px;height:170px}}
'''

PALETTE = [("Кобальт", "#1533c9"), ("Электрик", "#1b4dff"), ("Лазурь", "#2f8bff"), ("Небо", "#5ab0ff"),
           ("Лёд", "#9fe8ff"), ("Циан", "#35e0ff"), ("Магента", "#ff2f87"), ("Амбра", "#ffb43d"),
           ("Успех", "#3ddc97"), ("Ошибка", "#ff4d5e"), ("Чернила", "#050b1c"), ("Поверхность", "#0a1430")]


def _base(request):
    env = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    return env or str(request.url.origin())


async def _assets(app):
    now = time.time()
    c = _CACHE.get("assets")
    if c and now - c[0] < 60:
        return c[1]
    out = {"full": None, "mime": None, "crop": DEFAULT_CROP, "src": "generated"}
    try:
        import aiosqlite
        async with aiosqlite.connect(app["brand_db"]) as db:
            await db.execute("CREATE TABLE IF NOT EXISTS brand_assets(key TEXT PRIMARY KEY, data BLOB, mime TEXT, ts TEXT)")
            await db.commit()
            async with db.execute("SELECT data, mime FROM brand_assets WHERE key='logo'") as cur:
                r = await cur.fetchone()
            if r and r[0]:
                out["full"], out["mime"], out["src"] = bytes(r[0]), (r[1] or "image/png"), "bot"
            async with db.execute("SELECT data FROM brand_assets WHERE key='crop'") as cur:
                r = await cur.fetchone()
            if r and r[0]:
                try:
                    out["crop"] = tuple(float(x) for x in bytes(r[0]).decode().split(","))
                except Exception:
                    pass
    except Exception:
        pass
    e = (os.getenv("LOGO_CROP") or "").strip()
    if e:
        try:
            out["crop"] = tuple(float(x) for x in e.split(","))
        except Exception:
            pass
    if not out["full"]:
        for p in FILES:
            if os.path.exists(p):
                try:
                    out["full"] = open(p, "rb").read()
                    out["mime"] = ("image/svg+xml" if p.endswith(".svg") else
                                   "image/webp" if p.endswith(".webp") else
                                   "image/jpeg" if p.endswith((".jpg", ".jpeg")) else "image/png")
                    out["src"] = "file:" + p
                    break
                except Exception:
                    pass
    _CACHE["assets"] = (now, out)
    return out


def _mark_png(data, crop, size=512):
    try:
        from PIL import Image
    except Exception:
        return None
    try:
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        w, h = im.size
        box = (max(0, int(crop[0] * w)), max(0, int(crop[1] * h)),
               min(w, int(crop[2] * w)), min(h, int(crop[3] * h)))
        if box[2] - box[0] > 8 and box[3] - box[1] > 8:
            im = im.crop(box)
        im.thumbnail((size, size))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        return buf.getvalue()
    except Exception:
        return None


def _gen_png(size=512):
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    s = size / 64.0
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    g = Image.new("RGB", (size, size))
    px = g.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2.0 * max(1, size - 1))
            px[x, y] = (int(21 + 105 * t), int(51 + 173 * t), int(201 + 54 * t))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([2 * s, 2 * s, 62 * s, 62 * s], radius=18 * s, fill=255)
    im.paste(g.convert("RGBA"), (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8.5 * s, 8.5 * s, 55.5 * s, 55.5 * s], radius=13.5 * s, fill=(5, 13, 34, 238))
    w, col = max(2, int(round(4.6 * s))), (234, 244, 255, 255)

    def cap(x, y):
        r = w / 2.0
        d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r], fill=col)

    def poly(pts):
        d.line([(x * s, y * s) for x, y in pts], fill=col, width=w, joint="curve")
        cap(*pts[0]); cap(*pts[-1])
    d.line([(19 * s, 26 * s), (39.5 * s, 26 * s)], fill=col, width=w); cap(19, 26); cap(39.5, 26)
    poly([(33.5, 20.5), (39.5, 26), (33.5, 31.5)])
    d.line([(24.5 * s, 38 * s), (45 * s, 38 * s)], fill=col, width=w); cap(24.5, 38); cap(45, 38)
    poly([(30.5, 32.5), (24.5, 38), (30.5, 43.5)])
    d.ellipse([49.4 * s, 8.4 * s, 55.6 * s, 14.6 * s], fill=(126, 224, 255, 255))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _og(a, base):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), (5, 11, 28))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=(int(5 + 12 * t), int(11 + 22 * t), int(28 + 60 * t)))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse((830, -150, 1310, 330), fill=(47, 139, 255, 95))
    od.ellipse((-130, 320, 410, 860), fill=(21, 51, 201, 110))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    art = None
    if a["full"] and a["mime"] != "image/svg+xml":
        try:
            art = Image.open(io.BytesIO(a["full"])).convert("RGBA")
            art.thumbnail((470, 470))
        except Exception:
            art = None
    if art is None:
        gen = _gen_png(360)
        if gen:
            try:
                art = Image.open(io.BytesIO(gen)).convert("RGBA")
            except Exception:
                art = None
    if art:
        im.paste(art, (70, (H - art.height) // 2), art)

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
    d = ImageDraw.Draw(im)
    x = 580
    d.text((x, 200), "Витрина объявлений", font=font(56), fill=(126, 200, 255))
    d.text((x, 285), "Техника · Одежда · Искусство", font=font(32), fill=(238, 244, 255))
    d.text((x, 345), "Модерация · Антидубль · Отзывы", font=font(26), fill=(147, 166, 207))
    d.text((x, 420), base.split("://")[-1], font=font(28), fill=(53, 224, 255))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


async def r_mark(request):
    a = await _assets(request.app)
    if a["full"]:
        if a["mime"] == "image/svg+xml":
            return web.Response(body=a["full"], content_type="image/svg+xml",
                                headers={"Cache-Control": "public, max-age=300"})
        key = ("mark", len(a["full"]), a["crop"])
        if key not in _CACHE:
            _CACHE[key] = _mark_png(a["full"], a["crop"]) or a["full"]
        data = _CACHE[key]
        ct = "image/png" if data[:8] == b"\x89PNG\r\n\x1a\n" else (a["mime"] or "image/png")
        return web.Response(body=data, content_type=ct, headers={"Cache-Control": "public, max-age=300"})
    return web.Response(text=LOGO_SVG, content_type="image/svg+xml", charset="utf-8",
                        headers={"Cache-Control": "public, max-age=86400"})


async def r_full(request):
    a = await _assets(request.app)
    if a["full"]:
        return web.Response(body=a["full"], content_type=a["mime"] or "image/png",
                            headers={"Cache-Control": "public, max-age=300"})
    return web.Response(text=LOGO_SVG, content_type="image/svg+xml", charset="utf-8")


async def r_svg(request):
    a = await _assets(request.app)
    if a["full"] and a["mime"] != "image/svg+xml":
        raise web.HTTPFound("/logo-mark")
    return await r_full(request)


async def r_png(request):
    a = await _assets(request.app)
    data = _mark_png(a["full"], a["crop"]) if a["full"] and a["mime"] != "image/svg+xml" else _gen_png(512)
    if not data:
        raise web.HTTPFound("/logo-mark")
    return web.Response(body=data, content_type="image/png",
                        headers={"Cache-Control": "public, max-age=300"})


async def r_og(request):
    a = await _assets(request.app)
    key = ("og", len(a["full"] or b""), _base(request))
    if key not in _CACHE:
        _CACHE[key] = _og(a, _base(request))
    data = _CACHE[key]
    if not data:
        raise web.HTTPFound("/logo-mark")
    return web.Response(body=data, content_type="image/png",
                        headers={"Cache-Control": "public, max-age=600"})


async def r_favicon(request):
    raise web.HTTPFound("/logo-mark")


async def r_brand(request):
    base = _base(request)
    a = await _assets(request.app)
    src = {"bot": "загружен через бота", "generated": "встроенный знак"}.get(a["src"], a["src"])
    sw = "".join(f'<div class="sw" data-hex="{h}"><i style="background:{h}"></i><div><b>{n}</b><span>{h}</span></div></div>'
                 for n, h in PALETTE)
    doc = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>JustTrade — логотип и палитра</title><link rel="icon" href="/logo-mark">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;700;800&display=swap" rel="stylesheet">
<style>{PAGE_CSS}</style></head><body><div class="wrap">
<header><a class="back" href="/">← на витрину</a></header>
<div class="stage"><img class="full" src="/logo-full" alt="Логотип JustTrade">
<div class="lock"><h1>JUSTTRADE</h1><p>Источник логотипа: {src}. Знак в шапке обрезается по кадру, полная версия идёт в превью ссылок.</p>
<div class="acts"><a class="btn p" href="/logo-full" download="justtrade-logo">⭳ Полный логотип</a>
<a class="btn" href="/logo.png" download="justtrade-mark.png">⭳ Знак PNG 512</a>
<a class="btn" href="/brand-og.png" download="justtrade-og.png">⭳ OG 1200×630</a>
<button class="btn" id="cp">🔗 Ссылка на логотип</button></div></div></div>
<h2>Знак в интерфейсе</h2>
<div class="sizes">
<figure><img src="/logo-mark" width="96" height="96" alt=""><figcaption>96 px</figcaption></figure>
<figure><img src="/logo-mark" width="48" height="48" alt=""><figcaption>48 px</figcaption></figure>
<figure><img src="/logo-mark" width="26" height="26" alt=""><figcaption>26 px — шапка</figcaption></figure>
<figure><img src="/logo-mark" width="16" height="16" alt=""><figcaption>16 px — фавикон</figcaption></figure>
</div>
<h2>Палитра</h2><div class="pal">{sw}</div>
<h2>Как поменять логотип</h2>
<div class="how"><b>Способ 1 — через бота, без деплоя</b>
<ol><li>Откройте бота, отправьте картинку (как фото или файл).</li>
<li>Ответьте на неё командой <code>/setlogo</code>.</li>
<li>Если в шапке виден не тот фрагмент — <code>/logocrop 0.315 0.21 0.685 0.57</code> (доли ширины и высоты).</li>
<li>Убрать: <code>/dellogo</code>.</li></ol>
<b style="display:block;margin-top:14px">Способ 2 — файлом в репозиторий</b>
<ol><li>Положите картинку в папку проекта как <code>assets/logo.png</code>.</li>
<li><code>git add assets/logo.png &amp;&amp; git commit -m "logo" &amp;&amp; git push</code>.</li></ol>
<p style="color:#93a6cf;margin:12px 0 0">Приоритет: загруженное через бота → файл в репозитории → встроенный знак.</p></div>
<p style="color:#7f92bd;font-size:13px;margin-top:24px">{base}/logo-full · {base}/logo-mark · {base}/brand-og.png</p>
</div><div id="t"></div>
<script>
var t=document.getElementById('t'),tm;
function say(m){{t.textContent=m;t.classList.add('on');clearTimeout(tm);tm=setTimeout(function(){{t.classList.remove('on')}},2200)}}
document.querySelectorAll('.sw').forEach(function(s){{s.onclick=function(){{var h=s.dataset.hex;
if(navigator.clipboard){{navigator.clipboard.writeText(h).then(function(){{say('Скопировано '+h)}},function(){{say(h)}})}}else say(h)}}}});
document.getElementById('cp').onclick=function(){{var u=location.origin+'/logo-full';
if(navigator.clipboard){{navigator.clipboard.writeText(u).then(function(){{say('Ссылка скопирована')}},function(){{say(u)}})}}else say(u)}};
</script></body></html>"""
    return web.Response(text=doc, content_type="text/html", charset="utf-8")


@web.middleware
async def brand_middleware(request, handler):
    resp = await handler(request)
    try:
        if isinstance(resp, web.Response) and resp.content_type == "text/html":
            body = resp.text
            if body and "</head>" in body and "jt-brand" not in body:
                base = _base(request)
                body = re.sub(r'<link rel="icon"[^>]*>',
                              '<link rel="icon" href="/logo-mark"><link rel="apple-touch-icon" href="/logo.png">',
                              body, count=1)
                body = re.sub(r'(<meta property="og:image" content=")[^"]*(")',
                              lambda m: m.group(1) + base + "/brand-og.png" + m.group(2), body, count=1)
                body = re.sub(r'(<meta name="theme-color" content=")[^"]*(")',
                              lambda m: m.group(1) + "#050b1c" + m.group(2), body, count=1)
                body = body.replace("</head>",
                                    '<meta name="twitter:image" content="' + base + '/brand-og.png">'
                                    '<style id="jt-brand">' + BRAND_CSS + '</style></head>', 1)
                resp.text = body
    except Exception:
        pass
    return resp


def setup_brand(app, db_path):
    app["brand_db"] = db_path
    for path, h in (("/logo-mark", r_mark), ("/logo-full", r_full), ("/logo.svg", r_svg),
                    ("/logo.png", r_png), ("/brand-og.png", r_og), ("/favicon.ico", r_favicon),
                    ("/brand", r_brand)):
        if not any(getattr(getattr(r, "resource", None), "canonical", "") == path for r in app.router.routes()):
            app.router.add_get(path, h)
    app.middlewares.append(brand_middleware)