# ============ seo_verify.py — верификация поиска, самодостаточный модуль ============
import os, re, html
import aiohttp
from aiohttp import web

YANDEX_DEFAULT = "7daf7d7c3ea76e5e"


def ytoken():
    t = (os.getenv("YANDEX_TOKEN") or YANDEX_DEFAULT).strip().replace("yandex_", "").replace(".html", "")
    return t if re.fullmatch(r"[0-9a-fA-F]{8,64}", t) else ""


def gtoken():
    t = (os.getenv("GOOGLE_TOKEN") or "").strip().replace(".html", "").replace("google-site-verification:", "").strip()
    if t and not t.startswith("google"):
        t = "google" + t
    return t if re.fullmatch(r"google[0-9a-zA-Z]{8,64}", t) else ""


def ikey():
    k = (os.getenv("INDEXNOW_KEY") or "").strip()
    return k if re.fullmatch(r"[0-9a-fA-F]{16,64}", k) else ""


def _base(request):
    env = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    return env or str(request.url.origin())


def _text(body):
    async def h(request):
        return web.Response(text=body, content_type="text/plain", charset="utf-8")
    return h


def _html(body):
    async def h(request):
        return web.Response(text=body, content_type="text/html", charset="utf-8")
    return h


def _add(app, path, handler):
    for r in app.router.routes():
        res = getattr(r, "resource", None)
        if res is not None and getattr(res, "canonical", "") == path:
            return False
    app.router.add_get(path, handler)
    return True


def meta_tags():
    out = []
    y = (os.getenv("YANDEX_VERIFICATION") or "").strip()
    g = (os.getenv("GOOGLE_VERIFICATION") or "").strip()
    if y:
        out.append(f'<meta name="yandex-verification" content="{html.escape(y, quote=True)}">')
    if g:
        out.append(f'<meta name="google-site-verification" content="{html.escape(g, quote=True)}">')
    return "".join(out)


@web.middleware
async def seo_middleware(request, handler):
    resp = await handler(request)
    try:
        if isinstance(resp, web.Response) and resp.content_type == "text/html":
            tags = meta_tags()
            body = resp.text
            if tags and body and "</head>" in body and "google-site-verification" not in body and "yandex-verification" not in body:
                resp.text = body.replace("</head>", tags + "</head>", 1)
    except Exception:
        pass
    return resp


async def ping(urls):
    k, base = ikey(), (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    if not k or not base or not urls:
        return 0
    host, sent = base.split("://")[-1], 0
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
            for i in range(0, min(len(urls), 1000), 100):
                payload = {"host": host, "key": k, "keyLocation": f"{base}/{k}.txt", "urlList": urls[i:i + 100]}
                try:
                    async with s.post("https://yandex.com/indexnow", json=payload) as r:
                        await r.text()
                        if r.status in (200, 202):
                            sent += len(payload["urlList"])
                except Exception:
                    pass
    except Exception:
        pass
    return sent


async def api_ping(request):
    k = ikey()
    if not k or request.query.get("key") != k:
        raise web.HTTPForbidden(text="bad key")
    base = _base(request)
    urls = [base + "/", base + "/c/electronics", base + "/c/clothes", base + "/c/art"]
    try:
        import aiosqlite
        async with aiosqlite.connect(request.app["jt_db"]) as db:
            async with db.execute("SELECT id FROM listings WHERE status IN ('ACTIVE','RESERVED') ORDER BY id DESC LIMIT 900") as c:
                urls += [f"{base}/lot/{r[0]}" for r in await c.fetchall()]
    except Exception:
        pass
    return web.json_response({"sent": await ping(urls), "total": len(urls)})


CSS = ("*{box-sizing:border-box}body{margin:0;background:#0b0718;color:#f7f2e8;"
       "font:16px/1.55 system-ui,-apple-system,'Segoe UI',sans-serif;padding:34px 18px}"
       ".w{max-width:820px;margin:0 auto}h1{font-size:28px;margin:0 0 6px}"
       "p.s{color:#a89fc9;margin:0 0 22px}"
       ".c{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.045);border-radius:14px;"
       "padding:14px 16px;margin-bottom:10px}"
       ".c b{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.09em;color:#a89fc9;margin-bottom:5px}"
       ".ok{color:#c8ff3c;font-weight:800}.no{color:#ff4d5e;font-weight:800}"
       "a{color:#35e0ff;word-break:break-all}"
       "button{margin-top:16px;padding:12px 20px;border-radius:99px;border:0;cursor:pointer;font-weight:800;"
       "background:linear-gradient(92deg,#c8ff3c,#35e0ff);color:#100a22;font-size:15px}"
       "#r{margin-top:12px;color:#a89fc9;font-size:14px}")


async def verify_page(request):
    base = _base(request)
    y, g, k = ytoken(), gtoken(), ikey()
    ym = (os.getenv("YANDEX_VERIFICATION") or "").strip()
    gm = (os.getenv("GOOGLE_VERIFICATION") or "").strip()

    def row(name, ok, val):
        return (f'<div class="c"><b>{name}</b>'
                f'<span class="{"ok" if ok else "no"}">{"готово" if ok else "не настроено"}</span><br>{val}</div>')

    rows = [
        row("Модуль SEO", True, "seo_verify.py v1 активен"),
        row("Яндекс · HTML-файл", bool(y), f'<a href="/yandex_{y}.html">{base}/yandex_{y}.html</a>' if y else "нет токена"),
        row("Яндекс · метатег", bool(ym), "вставлен во все HTML-страницы" if ym else "задайте YANDEX_VERIFICATION"),
        row("Google · метатег", bool(gm), "вставлен во все HTML-страницы" if gm else "задайте GOOGLE_VERIFICATION"),
        row("Google · HTML-файл", bool(g), f'<a href="/{g}.html">{base}/{g}.html</a>' if g else "задайте GOOGLE_TOKEN"),
        row("IndexNow", bool(k), f'<a href="/{k}.txt">{base}/{k}.txt</a>' if k else "задайте INDEXNOW_KEY"),
        row("Карта сайта", True, f'<a href="/sitemap.xml">{base}/sitemap.xml</a>'),
        row("robots.txt", True, f'<a href="/robots.txt">{base}/robots.txt</a>'),
    ]
    btn = (f'<button id="p">⚡️ Отправить URL в IndexNow</button><div id="r"></div>' if k
           else '<div id="r">IndexNow выключен — нет ключа.</div>')
    sc = ""
    if k:
        sc = ("<script>document.getElementById('p').onclick=async function(){"
              "var r=document.getElementById('r');r.textContent='Отправляю…';"
              f"try{{var x=await fetch('/api/indexnow?key={k}',{{method:'POST'}});var j=await x.json();"
              "r.textContent='Отправлено '+j.sent+' из '+j.total;}catch(e){r.textContent='Ошибка: '+e}}</script>")
    return web.Response(
        text=("<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
              "<meta name='viewport' content='width=device-width,initial-scale=1'>"
              "<meta name='robots' content='noindex,nofollow'><title>SEO-диагностика</title>"
              f"<style>{CSS}</style></head><body><div class='w'><h1>Диагностика подключения к поиску</h1>"
              "<p class='s'>Откройте каждую ссылку — она должна отдавать содержимое, а не 404.</p>"
              + "".join(rows) + btn + "<p class='s' style='margin-top:20px'><a href='/'>← на витрину</a></p>"
              f"</div>{sc}</body></html>"),
        content_type="text/html", charset="utf-8")


def setup_seo(app):
    y, g, k = ytoken(), gtoken(), ikey()
    if y:
        body = ("<html>\n"
                "    <head>\n"
                '        <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">\n'
                "    </head>\n"
                f"    <body>Verification: {y}</body>\n"
                "</html>")
        _add(app, f"/yandex_{y}.html", _html(body))
    if g:
        _add(app, f"/{g}.html", _text(f"google-site-verification: {g}.html"))
    if k:
        _add(app, f"/{k}.txt", _text(k))
    _add(app, "/verify", verify_page)
    _add(app, "/seo-status", _text("seo_verify v1 ok"))
    has = False
    for r in app.router.routes():
        res = getattr(r, "resource", None)
        if res is not None and getattr(res, "canonical", "") == "/api/indexnow":
            has = True
    if not has:
        app.router.add_post("/api/indexnow", api_ping)
    app.middlewares.append(seo_middleware)