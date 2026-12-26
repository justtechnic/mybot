# ============ seo_boost.py — посадочные страницы и on-page SEO ============
import os, re, json, html
import aiosqlite
from aiohttp import web

CITIES_SKIP = {"", "—", "-", "нет"}
TRANSLIT = {"а":"a","б":"b","в":"v","г":"g","д":"d","е":"e","ё":"e","ж":"zh","з":"z","и":"i","й":"y",
            "к":"k","л":"l","м":"m","н":"n","о":"o","п":"p","р":"r","с":"s","т":"t","у":"u","ф":"f",
            "х":"h","ц":"c","ч":"ch","ш":"sh","щ":"sch","ъ":"","ы":"y","ь":"","э":"e","ю":"yu","я":"ya"}
MSK = ("москв", "мск", "moscow")


def _e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def slug(name):
    s = (name or "").strip().lower()
    out = "".join(TRANSLIT.get(ch, ch) for ch in s)
    out = re.sub(r"[^a-z0-9]+", "-", out).strip("-")
    return out[:48] or "gorod"


def is_msk(name):
    n = (name or "").lower()
    return any(k in n for k in MSK)


def _base(request):
    env = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    return env or str(request.url.origin())


async def _db(request):
    return request.app.get("jt_db") or os.getenv("DB_PATH", "market.db")


async def _lots(request, limit=600):
    async with aiosqlite.connect(await _db(request)) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id,model,price,city,section,category,description,photos,created_at,channel,message_id "
            "FROM listings WHERE status IN ('ACTIVE','RESERVED') ORDER BY is_promoted DESC, id DESC LIMIT ?",
            (limit,)) as c:
            rows = await c.fetchall()
    out = []
    for r in rows:
        try:
            price = int(str(r["price"] or "0").replace(" ", "").replace(",", ""))
        except Exception:
            price = 0
        ph = [p for p in (r["photos"] or "").split(",") if p]
        out.append({"id": r["id"], "model": (r["model"] or "Без названия").strip(), "price": price,
                    "city": (r["city"] or "").strip(), "section": r["section"] or "Электроника",
                    "cat": r["category"] or "", "desc": (r["description"] or "").strip(),
                    "photo": ph[0] if ph else "", "created": r["created_at"] or "",
                    "channel": r["channel"] or "", "mid": r["message_id"] or 0})
    return out


def money(n):
    try:
        return f"{int(n):,}".replace(",", " ") + " ₽"
    except Exception:
        return "Цена по запросу"


CSS = '''
*{box-sizing:border-box}
body{margin:0;background:#050b1c;color:#eef4ff;font:16px/1.6 "Manrope",system-ui,-apple-system,"Segoe UI",sans-serif}
body::before{content:"";position:fixed;inset:-15vh -10vw;z-index:0;pointer-events:none;filter:blur(80px);opacity:.5;
background:radial-gradient(40vw 40vw at 10% 0%,#1533c9,transparent 60%),radial-gradient(38vw 38vw at 90% 20%,#2f8bff,transparent 60%),radial-gradient(34vw 34vw at 45% 90%,#35e0ff,transparent 60%)}
.w{width:min(1180px,92vw);margin:0 auto;position:relative;z-index:1}
nav{position:sticky;top:0;z-index:20;background:rgba(5,11,28,.85);backdrop-filter:blur(14px);border-bottom:1px solid rgba(90,176,255,.18)}
nav .w{display:flex;gap:14px;align-items:center;height:62px;flex-wrap:wrap}
nav a{color:#93a6cf;text-decoration:none;font-weight:700;font-size:14px;padding:7px 12px;border-radius:99px}
nav a:hover{color:#eef4ff;background:rgba(90,176,255,.15)}
nav .b{display:flex;align-items:center;gap:9px;font-weight:800;color:#eef4ff;font-size:17px}
nav .b img{width:28px;height:28px}
nav .cta{margin-left:auto;background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;font-weight:800}
header{padding:52px 0 22px}
.crumb{font-size:13px;color:#93a6cf;margin-bottom:14px}
.crumb a{color:#9fc9ff;text-decoration:none}
h1{font-size:clamp(30px,5.4vw,56px);line-height:1.06;letter-spacing:-.03em;margin:0 0 14px;font-weight:800}
h1 em{font-style:normal;background:linear-gradient(96deg,#2f6bff,#4aa8ff 45%,#9fe8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
p.lead{color:#c6d6f5;max-width:70ch;font-size:clamp(15px,1.6vw,18px);margin:0 0 18px}
.tags{display:flex;gap:9px;flex-wrap:wrap;margin:18px 0 6px}
.tags a{padding:8px 15px;border-radius:99px;border:1px solid rgba(90,176,255,.3);color:#cfe4ff;text-decoration:none;font-size:13.5px;font-weight:700}
.tags a:hover{background:rgba(90,176,255,.18);border-color:#5ab0ff}
h2{font-size:clamp(21px,2.6vw,30px);margin:44px 0 16px;letter-spacing:-.02em}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.card{border-radius:18px;overflow:hidden;border:1px solid rgba(255,255,255,.09);background:rgba(255,255,255,.05);
text-decoration:none;color:inherit;display:flex;flex-direction:column;transition:.25s;opacity:0;transform:translateY(18px)}
.card.in{opacity:1;transform:none}
.card:hover{transform:translateY(-5px);border-color:rgba(90,176,255,.45);box-shadow:0 20px 46px rgba(0,8,30,.6)}
.card .ph{aspect-ratio:4/3;background:linear-gradient(140deg,#10214d,#0a1430);position:relative;display:grid;place-items:center;font-size:40px}
.card .ph img{width:100%;height:100%;object-fit:cover}
.card .pr{position:absolute;left:9px;bottom:9px;padding:6px 12px;border-radius:99px;background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;font-weight:800;font-size:14px}
.card .cb{padding:13px 14px 15px;display:flex;flex-direction:column;gap:7px;flex:1}
.card h3{margin:0;font-size:15px;line-height:1.3;font-weight:700}
.card .m{font-size:12.5px;color:#93a6cf}
.txt{padding:26px;border-radius:22px;border:1px solid rgba(90,176,255,.2);background:rgba(21,51,201,.13);color:#c6d6f5}
.txt p{margin:0 0 12px}.txt p:last-child{margin:0}
.txt b{color:#eef4ff}
.faq details{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.04);border-radius:16px;padding:16px 18px;margin-bottom:10px}
.faq summary{cursor:pointer;font-weight:700;font-size:16px;list-style:none}
.faq summary::-webkit-details-marker{display:none}
.faq summary::after{content:"+";float:right;color:#5ab0ff;font-weight:800}
.faq details[open] summary::after{content:"–"}
.faq p{margin:12px 0 0;color:#c6d6f5}
.cta{margin:44px 0;padding:34px;border-radius:24px;text-align:center;
background:linear-gradient(140deg,rgba(21,51,201,.5),rgba(53,224,255,.14));border:1px solid rgba(90,176,255,.3)}
.cta h2{margin:0 0 10px}
.btn{display:inline-flex;gap:9px;align-items:center;padding:15px 26px;border-radius:99px;text-decoration:none;font-weight:800;
background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;box-shadow:0 12px 30px rgba(47,139,255,.35)}
.btn:hover{transform:translateY(-2px)}
footer{margin-top:56px;padding:34px 0 60px;border-top:1px solid rgba(255,255,255,.08);color:#7f92bd;font-size:13.5px}
footer a{color:#9fc9ff;text-decoration:none;margin-right:14px}
.empty{padding:44px;text-align:center;border:1px dashed rgba(255,255,255,.16);border-radius:20px;color:#93a6cf}
*{scrollbar-width:thin;scrollbar-color:#5ab0ff #0a1430}
::-webkit-scrollbar{width:11px}::-webkit-scrollbar-track{background:#0a1430}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#1533c9,#5ab0ff,#7ee0ff);border-radius:99px;border:3px solid #0a1430}
@media(max-width:620px){header{padding:32px 0 14px}.grid{grid-template-columns:repeat(auto-fill,minmax(155px,1fr));gap:12px}}
@media(prefers-reduced-motion:reduce){.card{opacity:1;transform:none;transition:none}}
'''

FAQ_MSK = [
    ("Где найти барахолку в Telegram по Москве?",
     "JustTrade — барахолка, которая работает прямо в Telegram. Объявления публикуются в каналах @JustTechnic, @JstBranded и @JustArtsell, а витрина на этом сайте собирает их в одном месте с поиском по названию, городу и цене."),
    ("Как купить вещь б/у в Москве через бота?",
     "Найдите лот на витрине или в канале, нажмите «Открыть в Telegram» и напишите продавцу напрямую. Договоритесь о встрече в Москве или о доставке транспортной компанией. JustTrade не участвует в оплате и передаче денег."),
    ("Сколько стоит разместить объявление?",
     "Первое размещение бесплатное на 24 часа. Дальше — 25 звёзд Telegram или 25 рублей за 7 дней, есть пакеты на 3, 5 и 10 объявлений со скидкой до 40%."),
    ("Как проверить продавца?",
     "У продавцов есть рейтинг и отзывы, которые можно оставить только после подтверждённой сделки. Дополнительно есть платная верификация — такие объявления помечаются галочкой."),
    ("Почему здесь нет дублей и спама?",
     "Каждое объявление проходит модерацию и автоматическую проверку на дубли: если текст совпадает с уже опубликованным на 90% и больше, оно отклоняется. Похожие объявления помечаются для модератора."),
]


def page(title, desc, canon, body, ld, og):
    return ("<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{_e(title)}</title><meta name='description' content='{_e(desc)}'>"
            f"<link rel='canonical' href='{_e(canon)}'>"
            "<meta name='geo.region' content='RU-MOW'><meta name='geo.placename' content='Москва'>"
            "<meta property='og:type' content='website'><meta property='og:site_name' content='JustTrade'>"
            f"<meta property='og:title' content='{_e(title)}'><meta property='og:description' content='{_e(desc)}'>"
            f"<meta property='og:url' content='{_e(canon)}'><meta property='og:image' content='{_e(og)}'>"
            "<meta name='twitter:card' content='summary_large_image'><meta name='theme-color' content='#050b1c'>"
            "<link rel='icon' href='/logo-mark'>"
            "<link href='https://fonts.googleapis.com/css2?family=Manrope:wght@400;700;800&display=swap' rel='stylesheet'>"
            f"<style>{CSS}</style>"
            f"<script type='application/ld+json'>{json.dumps(ld, ensure_ascii=False)}</script>"
            "</head><body>"
            "<nav><div class='w'><a class='b' href='/'><img src='/logo-mark' alt=''>JUSTTRADE</a>"
            "<a href='/'>Витрина</a><a href='/c/electronics'>Электроника</a>"
            "<a href='/c/clothes'>Одежда</a><a href='/c/art'>Искусство</a><a href='/goroda'>Города</a>"
            "<a class='cta' href='https://t.me/' target='_blank' rel='noopener' id='tg'>✈️ Открыть бота</a>"
            "</div></nav>"
            f"{body}"
            "<footer><div class='w'>"
            "<a href='/'>Витрина</a><a href='/moskva'>Москва</a><a href='/goroda'>Все города</a>"
            "<a href='/sitemap.xml'>Карта сайта</a><a href='/brand'>Логотип</a>"
            "<p>JustTrade — барахолка в Telegram. Объявления размещают пользователи; сервис не участвует в сделках и оплате.</p>"
            "</div></footer>"
            "<script>"
            "fetch('/api/lots').then(function(){return}).catch(function(){});"
            "var io=new IntersectionObserver(function(e){e.forEach(function(x){if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target)}})},{rootMargin:'0px 0px -30px 0px'});"
            "document.querySelectorAll('.card').forEach(function(c){io.observe(c)});"
            "</script></body></html>")


def cards(items):
    if not items:
        return "<div class='empty'>Пока нет активных объявлений в этом городе. Загляните на <a href='/'>общую витрину</a>.</div>"
    out = []
    for l in items[:36]:
        ph = (f"<img loading='lazy' src='/photo/{_e(l['photo'])}' alt='{_e(l['model'])}' "
              f"onerror=\"this.remove()\">") if l["photo"] else "📦"
        out.append(f"<a class='card' href='/lot/{l['id']}'><div class='ph'>{ph}"
                   f"<span class='pr'>{money(l['price'])}</span></div>"
                   f"<div class='cb'><h3>{_e(l['model'])}</h3>"
                   f"<div class='m'>🌇 {_e(l['city'] or '—')} · {_e(l['cat'] or l['section'])}</div></div></a>")
    return "<div class='grid'>" + "".join(out) + "</div>"


async def city_page(request, msk=False):
    base = _base(request)
    lots = await _lots(request)
    if msk:
        items = [l for l in lots if is_msk(l["city"])]
        name, canon = "Москва", base + "/moskva"
        h1 = "Барахолка в <em>Москве</em> — купи и продай в Telegram"
        title = "Барахолка Москва в Telegram — купить и продать б/у | JustTrade"
        desc = (f"Барахолка в Москве прямо в Telegram: {len(items)} объявлений с фото — техника, одежда, искусство. "
                "Купить и продать б/у вещи, встреча в Москве или доставка. Модерация, отзывы продавцов, размещение бесплатно.")
        intro = ("<div class='txt'>"
                 "<p><b>JustTrade</b> — барахолка, которая живёт в Telegram и работает по Москве и всей России. "
                 "Здесь собраны объявления о продаже б/у техники, одежды и предметов искусства: у каждого лота реальные фото, "
                 "цена, город и способ доставки.</p>"
                 "<p>Купить вещь просто: открываете объявление, переходите в Telegram и пишете продавцу напрямую. "
                 "В Москве удобно договориться о личной встрече и осмотреть товар до оплаты. Если продавец в другом городе — "
                 "он укажет, отправит ли посылку транспортной компанией.</p>"
                 "<p>Продать тоже быстро: бот принимает объявление за пару минут, модерация проверяет фото и текст, "
                 "после чего лот выходит в канал своего раздела и появляется на этой витрине. "
                 "Первое размещение бесплатное, дальше — 25 звёзд или 25 рублей за неделю.</p>"
                 "<p>Чтобы лента оставалась чистой, каждое объявление проверяется на дубли: копии совпадением от 90% отклоняются "
                 "автоматически. У продавцов есть рейтинг и отзывы, которые можно оставить только после состоявшейся сделки.</p>"
                 "</div>")
        faq = FAQ_MSK
    else:
        sl = request.match_info.get("slug", "")
        pool = {}
        for l in lots:
            if l["city"] and slug(l["city"]) == sl:
                pool[l["city"]] = pool.get(l["city"], 0) + 1
        if not pool:
            raise web.HTTPFound("/goroda")
        name = max(pool, key=pool.get)
        items = [l for l in lots if l["city"] == name]
        canon = base + "/city/" + sl
        h1 = f"Барахолка: <em>{_e(name)}</em> — объявления в Telegram"
        title = f"Барахолка {name} — купить и продать б/у в Telegram | JustTrade"
        desc = (f"{len(items)} объявлений в городе {name}: техника, одежда, искусство. "
                "Купить и продать б/у через Telegram-барахолку JustTrade. Фото, цены, доставка, отзывы продавцов.")
        intro = (f"<div class='txt'><p>Актуальные объявления барахолки JustTrade в городе <b>{_e(name)}</b>. "
                 "Техника, одежда и предметы искусства с реальными фотографиями и ценами. "
                 "Связь с продавцом — напрямую в Telegram, без посредников и комиссий.</p>"
                 "<p>Чтобы разместить своё объявление, откройте бота, выберите раздел и заполните короткую анкету. "
                 "Первое размещение бесплатное.</p></div>")
        faq = FAQ_MSK[:3]
    ld = [{"@context": "https://schema.org", "@type": "ItemList",
           "name": title, "numberOfItems": len(items),
           "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                "url": base + "/lot/" + str(l["id"]), "name": l["model"]} for i, l in enumerate(items[:30])]},
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q,
                           "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList",
           "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Витрина", "item": base + "/"},
                               {"@type": "ListItem", "position": 2, "name": "Города", "item": base + "/goroda"},
                               {"@type": "ListItem", "position": 3, "name": name, "item": canon}]}]
    faq_html = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in faq)
    body = (f"<header><div class='w'><div class='crumb'><a href='/'>Витрина</a> › "
            f"<a href='/goroda'>Города</a> › {_e(name)}</div>"
            f"<h1>{h1}</h1><p class='lead'>{_e(desc)}</p>"
            "<div class='tags'><a href='/c/electronics'>📱 Электроника</a><a href='/c/clothes'>👕 Одежда</a>"
            "<a href='/c/art'>🎨 Искусство</a><a href='/'>🔥 Все объявления</a></div></div></header>"
            f"<div class='w'>{intro}<h2>Объявления: {_e(name)} ({len(items)})</h2>{cards(items)}"
            f"<h2>Частые вопросы</h2><div class='faq'>{faq_html}</div>"
            "<div class='cta'><h2>Продайте свою вещь за минуту</h2>"
            "<p class='lead' style='margin:0 auto 18px'>Первое размещение бесплатно. Объявление увидят в канале и на витрине.</p>"
            "<a class='btn' href='https://t.me/' target='_blank' rel='noopener' id='tg2'>✈️ Разместить объявление</a></div></div>")
    doc = page(title, desc, canon, body, ld, base + "/brand-og.png")
    try:
        import catalog_web as cw
        bu = await cw._boturl(request.app)
        doc = doc.replace("https://t.me/'", bu + "'")
    except Exception:
        pass
    return web.Response(text=doc, content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "public, max-age=180"})


async def msk_page(request):
    return await city_page(request, msk=True)


async def cities_page(request):
    base = _base(request)
    lots = await _lots(request)
    pool = {}
    for l in lots:
        c = l["city"]
        if c and c.lower() not in CITIES_SKIP:
            pool[c] = pool.get(c, 0) + 1
    rows = sorted(pool.items(), key=lambda x: (-x[1], x[0]))
    links = "".join(
        f"<a class='card' href='/moskva' style='opacity:1;transform:none'><div class='cb'>"
        f"<h3>🌇 {_e(c)}</h3><div class='m'>{n} объявлений</div></div></a>"
        if is_msk(c) else
        f"<a class='card' href='/city/{slug(c)}' style='opacity:1;transform:none'><div class='cb'>"
        f"<h3>🌇 {_e(c)}</h3><div class='m'>{n} объявлений</div></div></a>"
        for c, n in rows)
    body = ("<header><div class='w'><div class='crumb'><a href='/'>Витрина</a> › Города</div>"
            "<h1>Барахолка по <em>городам</em></h1>"
            "<p class='lead'>Выберите город, чтобы увидеть объявления рядом с вами. Больше всего лотов в Москве — "
            "там удобно встретиться лично и осмотреть товар перед покупкой.</p></div></header>"
            f"<div class='w'><div class='grid'>{links or '<div class=empty>Пока нет городов</div>'}</div>"
            "<div class='cta'><h2>Вашего города нет?</h2>"
            "<p class='lead' style='margin:0 auto 18px'>Разместите первое объявление — город появится на витрине автоматически.</p>"
            "<a class='btn' href='https://t.me/' target='_blank' rel='noopener'>✈️ Разместить</a></div></div>")
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Барахолка по городам",
          "url": base + "/goroda"}
    doc = page("Города барахолки JustTrade — объявления в Telegram",
               "Список городов, где продают и покупают б/у вещи через Telegram-барахолку JustTrade.",
               base + "/goroda", body, ld, base + "/brand-og.png")
    try:
        import catalog_web as cw
        doc = doc.replace("https://t.me/'", (await cw._boturl(request.app)) + "'")
    except Exception:
        pass
    return web.Response(text=doc, content_type="text/html", charset="utf-8")


HOME_BLOCK = """
<div class="w jts-seo" style="width:min(1280px,92vw);margin:56px auto 0;position:relative;z-index:3">
<style>
.jts-seo h2{font-family:var(--f-d,inherit);font-size:clamp(21px,2.6vw,30px);margin:0 0 14px;letter-spacing:-.02em}
.jts-seo .box{padding:26px;border-radius:22px;border:1px solid rgba(90,176,255,.22);background:rgba(21,51,201,.14);color:#c6d6f5}
.jts-seo .box p{margin:0 0 12px}.jts-seo .box p:last-child{margin:0}
.jts-seo .lnk{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 0}
.jts-seo .lnk a{padding:9px 16px;border-radius:99px;border:1px solid rgba(90,176,255,.32);color:#cfe4ff;font-weight:700;font-size:13.5px;text-decoration:none}
.jts-seo .lnk a:hover{background:rgba(90,176,255,.18)}
.jts-seo details{border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.04);border-radius:16px;padding:15px 18px;margin-bottom:10px}
.jts-seo summary{cursor:pointer;font-weight:700;list-style:none}
.jts-seo summary::-webkit-details-marker{display:none}
.jts-seo summary::after{content:"+";float:right;color:#5ab0ff;font-weight:800}
.jts-seo details[open] summary::after{content:"–"}
.jts-seo details p{margin:12px 0 0;color:#c6d6f5}
</style>
<h2>Барахолка в Telegram: купи и продай в Москве</h2>
<div class="box">
<p><b>JustTrade</b> — барахолка, которая работает прямо в Telegram и собирает объявления на одной витрине.
Продают и покупают б/у технику, одежду и предметы искусства: у каждого лота реальные фото, цена, город и условия доставки.</p>
<p>Купить просто: открываете объявление и пишете продавцу в Telegram напрямую, без комиссий и посредников.
В Москве удобно встретиться лично и осмотреть вещь до оплаты, из других городов — договориться о доставке транспортной компанией.</p>
<p>Продать не дольше: бот принимает анкету за пару минут, модерация проверяет фото и текст, и объявление выходит
в канал своего раздела и на этой витрине. Первое размещение бесплатное, дальше — 25 звёзд или 25 рублей за неделю.</p>
<p>Лента остаётся чистой: копии с совпадением от 90% отклоняются автоматически, а отзывы о продавце можно оставить
только после подтверждённой сделки.</p>
</div>
<div class="lnk">
<a href="/moskva">🌇 Барахолка Москва</a><a href="/goroda">🗺 Все города</a>
<a href="/c/electronics">📱 Купить б/у технику</a><a href="/c/clothes">👕 Купить б/у одежду</a>
<a href="/c/art">🎨 Искусство и коллекционное</a>
</div>
<h2 style="margin-top:34px">Частые вопросы</h2>
__FAQ__
</div>
"""

TITLES = {
    "/": ("Барахолка в Telegram — купи и продай б/у в Москве | JustTrade",
          "JustTrade — барахолка в Telegram: купить и продать б/у технику, одежду и искусство в Москве и по России. "
          "Живые объявления с фото, поиск по городу и цене, модерация и отзывы продавцов. Размещение бесплатно."),
    "/catalog": None,
    "/c/electronics": ("Купить б/у технику в Москве — барахолка Telegram | JustTrade",
                       "Б/у телефоны, ноутбуки, планшеты и аудио в Telegram-барахолке JustTrade. Объявления с фото, "
                       "цены, города, доставка. Купить и продать технику в Москве и по России."),
    "/c/clothes": ("Купить б/у одежду в Москве — барахолка Telegram | JustTrade",
                   "Б/у одежда, обувь и аксессуары в Telegram-барахолке JustTrade: куртки, платья, кроссовки. "
                   "Реальные фото, размеры, цены, города. Купить и продать одежду в Москве."),
    "/c/art": ("Искусство и коллекционное — барахолка Telegram | JustTrade",
               "Картины, фигурки, книги и ручная работа в Telegram-барахолке JustTrade. Купить и продать "
               "предметы искусства и коллекционные вещи в Москве и по России."),
}


@web.middleware
async def seo_middleware(request, handler):
    resp = await handler(request)
    try:
        path = request.path
        if isinstance(resp, web.Response) and resp.content_type == "text/html" and path in TITLES:
            t = TITLES[path] or TITLES["/"]
            body = resp.text
            if body and "jt-seo" not in body:
                body = re.sub(r"<title>.*?</title>", "<title>" + _e(t[0]) + "</title>", body, count=1, flags=re.S)
                body = re.sub(r'(<meta name="description" content=")[^"]*(")',
                              lambda m: m.group(1) + _e(t[1]) + m.group(2), body, count=1)
                body = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
                              lambda m: m.group(1) + _e(t[0]) + m.group(2), body, count=1)
                if path in ("/", "/catalog"):
                    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in FAQ_MSK)
                    body = body.replace("</main>", HOME_BLOCK.replace("__FAQ__", faq) + "</main>", 1)
                    base = _base(request)
                    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "JustTrade",
                           "url": base + "/",
                           "potentialAction": {"@type": "SearchAction",
                                               "target": base + "/?q={search_term_string}",
                                               "query-input": "required name=search_term_string"}},
                          {"@context": "https://schema.org", "@type": "Organization", "name": "JustTrade",
                           "url": base + "/", "logo": base + "/logo.png",
                           "areaServed": "RU", "sameAs": ["https://t.me/JustTechnic", "https://t.me/JstBranded",
                                                          "https://t.me/JustArtsell", "https://t.me/JustNovelty"]},
                          {"@context": "https://schema.org", "@type": "FAQPage",
                           "mainEntity": [{"@type": "Question", "name": q,
                                           "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ_MSK]}]
                    body = body.replace("</head>",
                                        "<meta name='geo.region' content='RU-MOW'>"
                                        "<meta name='geo.placename' content='Москва'>"
                                        "<script type='application/ld+json'>"
                                        + json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")
                                        + "</script><span id='jt-seo'></span></head>", 1)
                resp.text = body
        if isinstance(resp, web.Response) and path == "/sitemap.xml" and resp.content_type == "application/xml":
            body = resp.text
            base = _base(request)
            if body and "</urlset>" in body and "/moskva" not in body:
                extra = [(base + "/moskva", "daily", "0.9"), (base + "/goroda", "daily", "0.7")]
                lots = await _lots(request, 2000)
                seen = set()
                for l in lots:
                    c = l["city"]
                    if c and c.lower() not in CITIES_SKIP and not is_msk(c):
                        s = slug(c)
                        if s not in seen:
                            seen.add(s)
                            extra.append((base + "/city/" + s, "weekly", "0.6"))
                ins = "".join(f"<url><loc>{_e(u)}</loc><changefreq>{f}</changefreq><priority>{p}</priority></url>"
                              for u, f, p in extra)
                resp.text = body.replace("</urlset>", ins + "</urlset>", 1)
    except Exception:
        pass
    return resp


def setup_seo_boost(app):
    for path, h in (("/moskva", msk_page), ("/goroda", cities_page), ("/city/{slug}", city_page)):
        if not any(getattr(getattr(r, "resource", None), "canonical", "") == path for r in app.router.routes()):
            app.router.add_get(path, h)
    app.middlewares.append(seo_middleware)