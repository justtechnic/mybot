# ============ region_page.py — страница региона и контактов ============
import os, json, html
from aiohttp import web

CITY = "Москва"
REGION = "RU-MOW"
AREA = "Москва и Московская область, доставка по России"
CONTACT = "@justtechnic1"
CHANNELS = [("JustTechnic", "Электроника"), ("JstBranded", "Одежда"),
            ("JustArtsell", "Искусство"), ("JustNovelty", "Новости")]


def _e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _base(request):
    env = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    return env or str(request.url.origin())


CSS = '''
*{box-sizing:border-box}
body{margin:0;background:#050b1c;color:#eef4ff;font:16px/1.65 "Manrope",system-ui,-apple-system,"Segoe UI",sans-serif}
body::before{content:"";position:fixed;inset:-15vh -10vw;z-index:0;pointer-events:none;filter:blur(80px);opacity:.5;
background:radial-gradient(40vw 40vw at 12% 0%,#1533c9,transparent 60%),radial-gradient(36vw 36vw at 88% 18%,#2f8bff,transparent 60%),radial-gradient(32vw 32vw at 46% 92%,#35e0ff,transparent 60%)}
.w{width:min(980px,92vw);margin:0 auto;position:relative;z-index:1}
nav{position:sticky;top:0;z-index:20;background:rgba(5,11,28,.86);backdrop-filter:blur(14px);border-bottom:1px solid rgba(90,176,255,.18)}
nav .w{display:flex;gap:12px;align-items:center;height:62px;flex-wrap:wrap}
nav a{color:#93a6cf;text-decoration:none;font-weight:700;font-size:14px;padding:7px 12px;border-radius:99px}
nav a:hover{color:#eef4ff;background:rgba(90,176,255,.15)}
nav .b{display:flex;align-items:center;gap:9px;font-weight:800;color:#eef4ff;font-size:17px}
nav .b img{width:28px;height:28px}
nav .cta{margin-left:auto;background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;font-weight:800}
header{padding:50px 0 18px}
.crumb{font-size:13px;color:#93a6cf;margin-bottom:12px}.crumb a{color:#9fc9ff;text-decoration:none}
h1{font-size:clamp(30px,5vw,50px);line-height:1.08;letter-spacing:-.03em;margin:0 0 14px;font-weight:800}
h1 em{font-style:normal;background:linear-gradient(96deg,#2f6bff,#4aa8ff 45%,#9fe8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
p.lead{color:#c6d6f5;max-width:68ch;margin:0 0 20px}
h2{font-size:22px;margin:38px 0 14px}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:20px 0}
.kv div{padding:18px 20px;border-radius:18px;border:1px solid rgba(90,176,255,.22);background:rgba(21,51,201,.14)}
.kv span{display:block;font-size:11.5px;text-transform:uppercase;letter-spacing:.1em;color:#93a6cf;font-weight:800;margin-bottom:6px}
.kv b{font-size:17px;font-weight:700;line-height:1.35;display:block}
.kv a{color:#9fe8ff;text-decoration:none}
.box{padding:24px;border-radius:20px;border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.045);color:#c6d6f5}
.box p{margin:0 0 12px}.box p:last-child{margin:0}
.ch{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.ch a{padding:16px 18px;border-radius:16px;border:1px solid rgba(90,176,255,.24);background:rgba(255,255,255,.04);text-decoration:none;color:inherit;transition:.2s;display:block}
.ch a:hover{transform:translateY(-3px);border-color:#5ab0ff;background:rgba(90,176,255,.14)}
.ch b{display:block;margin-bottom:4px}.ch span{font-size:13px;color:#93a6cf}
details{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.04);border-radius:16px;padding:15px 18px;margin-bottom:10px}
summary{cursor:pointer;font-weight:700;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";float:right;color:#5ab0ff;font-weight:800}
details[open] summary::after{content:"–"}
details p{margin:12px 0 0;color:#c6d6f5}
.cta{margin:40px 0;padding:32px;border-radius:24px;text-align:center;background:linear-gradient(140deg,rgba(21,51,201,.5),rgba(53,224,255,.14));border:1px solid rgba(90,176,255,.3)}
.btn{display:inline-flex;gap:9px;align-items:center;padding:15px 26px;border-radius:99px;text-decoration:none;font-weight:800;background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b}
footer{margin-top:50px;padding:30px 0 60px;border-top:1px solid rgba(255,255,255,.08);color:#7f92bd;font-size:13.5px}
footer a{color:#9fc9ff;text-decoration:none;margin-right:14px}
*{scrollbar-width:thin;scrollbar-color:#5ab0ff #0a1430}
::-webkit-scrollbar{width:11px}::-webkit-scrollbar-track{background:#0a1430}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#1533c9,#5ab0ff,#7ee0ff);border-radius:99px;border:3px solid #0a1430}
@media(max-width:620px){header{padding:30px 0 12px}}
'''

FAQ = [
    ("Где физически находится сервис?",
     "JustTrade — онлайн-сервис в Telegram, офиса и пункта выдачи нет. Проект ведётся из Москвы, "
     "основной регион обслуживания — Москва и Московская область, доставка возможна по всей России."),
    ("Почему указан регион Москва?",
     "Большая часть продавцов и покупателей находится в Москве, сделки чаще всего проходят при личной встрече. "
     "Регион указан для корректного отображения в поиске и не ограничивает работу сервиса другими городами."),
    ("Как связаться с поддержкой?",
     "Напишите в Telegram @justtechnic1 — это единственный официальный канал поддержки. "
     "Мы не звоним, не просим коды из SMS и не принимаем оплату за товары вне бота."),
    ("Сервис участвует в оплате и доставке?",
     "Нет. JustTrade только публикует объявления и связывает продавца с покупателем в Telegram. "
     "Деньги и передача товара происходят напрямую между участниками сделки."),
]


async def contacts_page(request):
    base = _base(request)
    canon = base + "/contacts"
    title = "Контакты и регион — JustTrade, барахолка в Telegram (Москва)"
    desc = ("JustTrade — онлайн-барахолка в Telegram. Регион: Москва, Россия. Зона обслуживания: Москва и Московская область, "
            "доставка по России. Поддержка в Telegram @justtechnic1. Офиса и пункта выдачи нет.")
    ch = "".join(f'<a href="https://t.me/{n}" target="_blank" rel="noopener"><b>@{n}</b><span>{d}</span></a>' for n, d in CHANNELS)
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ)
    ld = [{"@context": "https://schema.org", "@type": "Organization", "name": "JustTrade", "url": base + "/",
           "logo": base + "/logo.png", "description": "Онлайн-барахолка в Telegram: техника, одежда, искусство.",
           "address": {"@type": "PostalAddress", "addressLocality": CITY, "addressRegion": "Москва", "addressCountry": "RU"},
           "areaServed": [{"@type": "City", "name": "Москва"}, {"@type": "Country", "name": "Россия"}],
           "contactPoint": [{"@type": "ContactPoint", "contactType": "customer support",
                             "url": "https://t.me/justtechnic1", "availableLanguage": "ru"}],
           "sameAs": ["https://t.me/" + n for n, _ in CHANNELS]},
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList",
           "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Витрина", "item": base + "/"},
                               {"@type": "ListItem", "position": 2, "name": "Контакты", "item": canon}]}]
    body = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)}</title><meta name="description" content="{_e(desc)}">
<link rel="canonical" href="{_e(canon)}">
<meta name="geo.region" content="{REGION}"><meta name="geo.placename" content="{CITY}">
<meta name="ICBM" content="55.7558, 37.6173">
<meta property="og:type" content="website"><meta property="og:site_name" content="JustTrade">
<meta property="og:title" content="{_e(title)}"><meta property="og:description" content="{_e(desc)}">
<meta property="og:url" content="{_e(canon)}"><meta property="og:image" content="{base}/brand-og.png">
<meta name="theme-color" content="#050b1c"><link rel="icon" href="/logo-mark">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body>
<nav><div class="w"><a class="b" href="/"><img src="/logo-mark" alt="">JUSTTRADE</a>
<a href="/">Витрина</a><a href="/moskva">Москва</a><a href="/goroda">Города</a>
<a class="cta" href="https://t.me/justtechnic1" target="_blank" rel="noopener">✈️ Поддержка</a></div></nav>
<header><div class="w"><div class="crumb"><a href="/">Витрина</a> › Контакты и регион</div>
<h1>Контакты и <em>регион</em> сервиса</h1>
<p class="lead">JustTrade — онлайн-барахолка в Telegram. Ниже указаны регион работы, зона обслуживания и официальный способ связи.</p>
</div></header>
<div class="w">
<div class="kv">
<div><span>Город</span><b>{CITY}, Россия</b></div>
<div><span>Регион</span><b>Москва (RU-MOW)</b></div>
<div><span>Зона обслуживания</span><b>{AREA}</b></div>
<div><span>Формат</span><b>Онлайн-сервис, офиса и пункта выдачи нет</b></div>
<div><span>Поддержка</span><b><a href="https://t.me/justtechnic1" target="_blank" rel="noopener">Telegram {CONTACT}</a></b></div>
<div><span>Время ответа</span><b>Обычно в течение суток, 10:00–22:00 МСК</b></div>
</div>
<div class="box">
<p><b>О проекте.</b> JustTrade публикует объявления о продаже и покупке б/у вещей в трёх разделах: электроника, одежда и искусство. Объявления выходят в Telegram-каналы проекта и собираются на витрине с поиском по названию, городу и цене.</p>
<p><b>Регион.</b> Проект ведётся из Москвы, основной регион обслуживания — Москва и Московская область. Сервис работает по всей России: продавцы указывают свой город и готовность отправить товар транспортной компанией.</p>
<p><b>Реквизиты и оплата.</b> JustTrade не является продавцом товаров и не принимает платежи за товары. Оплата размещения производится внутри Telegram (Stars) или через сервис донатов; чеки формирует платёжный провайдер.</p>
</div>
<h2>Официальные каналы</h2>
<div class="ch">{ch}</div>
<h2>Частые вопросы</h2>{faq}
<div class="cta"><h2 style="margin:0 0 10px">Остались вопросы?</h2>
<p class="lead" style="margin:0 auto 18px">Напишите в поддержку — отвечаем в Telegram.</p>
<a class="btn" href="https://t.me/justtechnic1" target="_blank" rel="noopener">✈️ Написать в поддержку</a></div>
</div>
<footer><div class="w"><a href="/">Витрина</a><a href="/moskva">Москва</a><a href="/goroda">Города</a>
<a href="/contacts">Контакты и регион</a><a href="/sitemap.xml">Карта сайта</a>
<p>JustTrade — барахолка в Telegram. Сервис не участвует в сделках и оплате.</p></div></footer>
</body></html>"""
    return web.Response(text=body, content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "public, max-age=300"})


@web.middleware
async def region_middleware(request, handler):
    resp = await handler(request)
    try:
        base = _base(request)
        if isinstance(resp, web.Response) and resp.content_type == "text/html":
            b = resp.text
            if b and "/contacts" not in b:
                b = b.replace('<a href="/sitemap.xml">', '<a href="/contacts">Контакты и регион</a><a href="/sitemap.xml">', 1)
                b = b.replace("<a href='/sitemap.xml'>", "<a href='/contacts'>Контакты и регион</a><a href='/sitemap.xml'>", 1)
                resp.text = b
        if isinstance(resp, web.Response) and request.path == "/sitemap.xml" and resp.content_type == "application/xml":
            b = resp.text
            if b and "</urlset>" in b and "/contacts" not in b:
                resp.text = b.replace("</urlset>",
                    f"<url><loc>{base}/contacts</loc><changefreq>monthly</changefreq><priority>0.6</priority></url></urlset>", 1)
    except Exception:
        pass
    return resp


def setup_region(app):
    if not any(getattr(getattr(r, "resource", None), "canonical", "") == "/contacts" for r in app.router.routes()):
        app.router.add_get("/contacts", contacts_page)
    app.middlewares.append(region_middleware)