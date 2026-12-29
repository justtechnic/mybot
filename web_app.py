# ============ web_app.py v5 — кабинет + шапка с авторизацией ============
import os, re, json, time, hmac, hashlib, secrets, html
from datetime import datetime, timedelta
import aiosqlite
from aiohttp import web

SESS_DAYS = 30
PAGE_CSS = '''
*{box-sizing:border-box}
.app{max-width:900px;margin:0 auto;padding:22px 14px 80px;color:#eef4ff;font:15.5px/1.6 "Manrope",system-ui,sans-serif}
.app a{color:#9fc9ff}
.card{border:1px solid rgba(90,176,255,.22);background:rgba(255,255,255,.045);border-radius:18px;padding:18px;margin-bottom:13px}
.card h2{margin:0 0 8px;font-size:19px}.card h3{margin:14px 0 8px;font-size:15px}
.mut{color:#93a6cf;font-size:13.5px}
.big{font-size:30px;font-weight:800;background:linear-gradient(92deg,#5ab0ff,#9fe8ff);-webkit-background-clip:text;background-clip:text;color:transparent}
label{display:block;font-size:12px;font-weight:700;color:#93a6cf;margin:11px 0 4px;text-transform:uppercase;letter-spacing:.06em}
input,select,textarea{width:100%;padding:11px 13px;border-radius:12px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.06);color:#eef4ff;font:inherit;outline:none}
input:focus,select:focus,textarea:focus{border-color:#5ab0ff;box-shadow:0 0 0 3px rgba(90,176,255,.15)}
textarea{min-height:96px;resize:vertical}
.btn{display:inline-flex;gap:7px;align-items:center;padding:10px 17px;border-radius:99px;border:0;cursor:pointer;font-weight:800;font-size:14px;background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b;text-decoration:none}
.btn.ghost{background:rgba(255,255,255,.07);color:#eef4ff;border:1px solid rgba(255,255,255,.16)}
.btn.warn{background:linear-gradient(92deg,#ff2f87,#ffb43d);color:#fff}
.btn.sm{padding:7px 12px;font-size:12.5px}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}
.tabs a{padding:8px 14px;border-radius:99px;border:1px solid rgba(255,255,255,.13);color:#93a6cf;text-decoration:none;font-weight:700;font-size:13.5px}
.tabs a.on{background:linear-gradient(92deg,#1533c9,#2f8bff);color:#fff;border-color:transparent}
.lot{display:flex;gap:12px;align-items:center;border:1px solid rgba(255,255,255,.1);border-radius:15px;padding:11px;margin-bottom:9px;background:rgba(255,255,255,.04);flex-wrap:wrap}
.lot img{width:60px;height:48px;object-fit:cover;border-radius:9px}
.lot .t{flex:1;min-width:140px}
.lot .t b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.acts{display:flex;gap:6px;flex-wrap:wrap}
form.inline{display:inline}
.pill{padding:3px 9px;border-radius:99px;font-size:11.5px;font-weight:800}
.pill.ok{background:rgba(61,220,151,.18);color:#7ff0c0}.pill.wait{background:rgba(255,180,61,.18);color:#ffd79a}
.pill.sold{background:rgba(255,77,94,.18);color:#ffb3bb}.pill.top{background:rgba(255,180,61,.9);color:#241503}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:10px 0}
.kv div{padding:12px 14px;border-radius:13px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08)}
.kv span{display:block;font-size:11px;color:#93a6cf;text-transform:uppercase;letter-spacing:.08em;font-weight:800;margin-bottom:3px}
.chat{border:1px solid rgba(90,176,255,.22);border-radius:16px;background:rgba(10,20,48,.6);display:flex;flex-direction:column;height:56vh}
.msgs{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:9px}
.m{max-width:80%;padding:9px 13px;border-radius:15px;font-size:14px;white-space:pre-wrap}
.m.me{align-self:flex-end;background:linear-gradient(92deg,#1533c9,#2f8bff);color:#fff}
.m.them{align-self:flex-start;background:rgba(255,255,255,.09)}
.cin{display:flex;gap:8px;padding:11px;border-top:1px solid rgba(255,255,255,.1)}
.cin input{flex:1}
.err{background:rgba(255,77,94,.15);border:1px solid rgba(255,77,94,.4);color:#ffc9ce;border-radius:12px;padding:10px 13px;margin-bottom:11px;font-size:14px}
.okb{background:rgba(61,220,151,.15);border:1px solid rgba(61,220,151,.4);color:#b9f5da;border-radius:12px;padding:10px 13px;margin-bottom:11px;font-size:14px}
.rev{border-left:3px solid #5ab0ff;padding:8px 12px;margin-bottom:9px;background:rgba(255,255,255,.04);border-radius:0 12px 12px 0}
*{scrollbar-width:thin;scrollbar-color:#5ab0ff #0a1430}
::-webkit-scrollbar{width:10px}::-webkit-scrollbar-track{background:#0a1430}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#1533c9,#5ab0ff,#7ee0ff);border-radius:99px;border:3px solid #0a1430}
'''

AUTH_CSS = '''
.jt-auth{margin-left:auto;display:inline-flex;align-items:center;position:relative;z-index:60}
.jt-auth-btn,.jt-user summary{display:inline-flex;align-items:center;gap:7px;padding:9px 16px;border-radius:99px;
background:linear-gradient(92deg,#5ab0ff,#9fe8ff);color:#04122b !important;font-weight:800;font-size:14px;
text-decoration:none;cursor:pointer;list-style:none;border:0;white-space:nowrap}
.jt-user summary::-webkit-details-marker{display:none}
.jt-user summary::after{content:"▾";font-size:12px}
.jt-user[open] summary::after{content:"▴"}
.jt-menu{position:absolute;right:0;top:calc(100% + 8px);min-width:236px;background:#0a1430;
border:1px solid rgba(90,176,255,.4);border-radius:14px;padding:8px;z-index:999;box-shadow:0 12px 40px rgba(0,0,0,.55)}
.jt-menu a{display:flex;gap:8px;align-items:center;padding:9px 12px;border-radius:10px;color:#eef4ff !important;
text-decoration:none;font-weight:700;font-size:14px}
.jt-menu a:hover{background:rgba(90,176,255,.16)}
.jt-rating{padding:9px 12px;color:#ffd79a;font-weight:800;font-size:13px;border-bottom:1px solid rgba(255,255,255,.08);margin-bottom:6px}
.btn:not(.ghost):not(.warn),a.btn:not(.ghost):not(.warn),button.btn:not(.ghost):not(.warn),
.chip.on,.tabs a.on,.seg .on,.pill.top{color:#04122b !important;font-weight:800 !important}
.btn.ghost,a.btn.ghost,button.ghost{color:#eef4ff !important;font-weight:700 !important}
.btn.warn,a.btn.warn,button.warn{color:#ffffff !important;font-weight:800 !important}
.btn .mut,a.btn .mut{color:inherit !important;opacity:.85}
[class*="lightbox"],[id*="lightbox"],[class*="modal"],[id*="modal"],[class*="viewer"],[id*="viewer"]{background:rgba(3,6,16,.94)!important}
[class*="lightbox"],[id*="lightbox"],[class*="modal"],[id*="modal"],[class*="viewer"],[id*="viewer"]{
display:flex!important;align-items:center!important;justify-content:center!important;padding:16px!important}
[class*="lightbox"] img,[id*="lightbox"] img,[class*="modal"] img,[id*="modal"] img,
[class*="viewer"] img,[id*="viewer"] img,[class*="zoom"] img,[id*="zoom"] img{
object-fit:contain!important;max-height:86vh!important;max-width:92vw!important;width:auto!important;height:auto!important;
position:static!important;transform:none!important;margin:auto!important;border-radius:12px!important;top:auto!important;left:auto!important}
@media(max-width:640px){.jt-auth{margin-left:0}.jt-menu{right:auto;left:0}}
'''

NO_DUP_HTML = ("<div class='err'>⚠️ Дублировать одно и то же объявление или пересоздавать его заново нельзя. "
               "Можно только продлить, снять, поднять в топ (закреп) или отредактировать.</div>")


def _e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _now():
    return datetime.utcnow().isoformat()


def _base(request):
    env = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    return env or str(request.url.origin())


def page(title, body, user=None, tab=""):
    if user:
        items = [("overview", "Обзор"), ("lots", "Объявления"), ("chats", "Чаты"), ("fav", "Избранное"),
                 ("subs", "Подписки"), ("balance", "Баланс"), ("reviews", "Отзывы"), ("ref", "Друзья"), ("settings", "Настройки")]
        tabs = "<div class='tabs'>" + "".join(
            f"<a href='/me?tab={k}' class='{'on' if tab == k else ''}'>{n}</a>" for k, n in items) + \
            "<a href='/new'>＋ Опубликовать</a><a href='/'>Витрина</a><a href='/logout'>Выйти</a></div>"
    else:
        tabs = "<div class='tabs'><a href='/'>← Витрина</a><a href='/login'>Войти</a></div>"
    return ("<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'><meta name='robots' content='noindex,nofollow'>"
            f"<title>{_e(title)} — JustTrade</title><link rel='icon' href='/logo-mark'><style>{PAGE_CSS}{AUTH_CSS}</style>"
            f"</head><body><div class='app'>{tabs}{body}</div></body></html>")


def safe_handler(fn):
    async def wrapper(request):
        try:
            return await fn(request)
        except web.HTTPException:
            raise
        except Exception as e:
            return web.Response(
                text=page("Ошибка", f"<div class='err'>Внутренняя ошибка: {_e(str(e))}</div>"
                          "<div class='row'><a class='btn ghost' href='/'>На витрину</a>"
                          "<a class='btn ghost' href='/login'>Войти</a></div>"),
                content_type="text/html", charset="utf-8", status=200)
    return wrapper


async def init_web_db(db_path):
    async with aiosqlite.connect(db_path) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS web_sessions(token TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT, expires_at TEXT)")
        await db.execute("CREATE TABLE IF NOT EXISTS web_pending(token TEXT PRIMARY KEY, user_id INTEGER, status TEXT DEFAULT 'NEW', created_at TEXT, expires_at TEXT)")
        await db.execute("CREATE TABLE IF NOT EXISTS site_drafts(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, data TEXT, status TEXT DEFAULT 'NEW', created_at TEXT)")
        await db.execute("CREATE TABLE IF NOT EXISTS site_photos(id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, owner_id INTEGER, idx INTEGER, data BLOB, mime TEXT)")
        await db.execute("CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER, buyer_id INTEGER, seller_id INTEGER, created_at TEXT, UNIQUE(listing_id, buyer_id))")
        await db.execute("CREATE TABLE IF NOT EXISTS chat_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, sender TEXT, text TEXT, created_at TEXT, tg_message_id INTEGER)")
        await db.execute("CREATE TABLE IF NOT EXISTS web_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, delta INTEGER, reason TEXT, created_at TEXT)")
        await db.commit()
        async with db.execute("PRAGMA table_info(users)") as c:
            cols = {r[1] for r in await c.fetchall()}
        for col, ct in (("web_enabled", "INTEGER DEFAULT 0"), ("web_consent_at", "TEXT")):
            if col not in cols:
                await db.execute(f"ALTER TABLE users ADD COLUMN {col} {ct}")
        await db.commit()


async def get_site_photos(db_path, owner, owner_id):
    try:
        async with aiosqlite.connect(db_path) as db:
            async with db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='site_photos'") as c:
                if not await c.fetchone():
                    return []
            async with db.execute("SELECT data, mime FROM site_photos WHERE owner=? AND owner_id=? ORDER BY idx", (owner, owner_id)) as c:
                return [(bytes(r[0]), r[1]) for r in await c.fetchall()]
    except Exception:
        return []


def _secret(bot):
    return hashlib.sha256(bot.token.encode()).digest()


def verify_tg(bot, data):
    data = {k: v for k, v in data.items() if v != ""}
    h = data.pop("hash", None)
    if not h:
        return None
    try:
        if time.time() - int(data.get("auth_date", 0)) > 86400:
            return None
    except ValueError:
        return None
    dcs = "\n".join(f"{k}={data[k]}" for k in sorted(data))
    if not hmac.compare_digest(hmac.new(_secret(bot), dcs.encode(), hashlib.sha256).hexdigest(), h):
        return None
    return data


def _set_cookie(resp, token):
    resp.set_cookie("jt_sid", token, max_age=SESS_DAYS * 86400, httponly=True, samesite="lax", path="/")


async def current_user(app, request):
    token = request.cookies.get("jt_sid")
    if not token:
        return None
    try:
        async with aiosqlite.connect(app["web_db"]) as db:
            async with db.execute("SELECT user_id, expires_at FROM web_sessions WHERE token=?", (token,)) as c:
                r = await c.fetchone()
        return r[0] if r and r[1] >= _now() else None
    except Exception:
        return None


async def bot_link(app, param=""):
    me = await app["web_bot"].get_me()
    return f"https://t.me/{me.username}" + (f"?start={param}" if param else "")


async def _nick(app, uid):
    cache = app.setdefault("web_nick_cache", {})
    if uid in cache:
        return cache[uid]
    name = str(uid)
    try:
        ch = await app["web_bot"].get_chat(uid)
        name = ("@" + ch.username) if ch.username else (ch.first_name or str(uid))
    except Exception:
        pass
    cache[uid] = name
    return name


async def _rating(app, uid):
    try:
        async with aiosqlite.connect(app["web_db"]) as db:
            async with db.execute("SELECT AVG(rating), COUNT(*) FROM reviews WHERE target_id=? AND status='APPROVED'", (uid,)) as c:
                r = await c.fetchone()
        return (round(r[0], 1) if r and r[0] else 0.0), (r[1] if r else 0)
    except Exception:
        return 0.0, 0


async def _auth_snippet(app, uid):
    if not uid:
        return '<div class="jt-auth"><a class="jt-auth-btn" href="/login">🔐 Авторизация</a></div>'
    nick = await _nick(app, uid)
    avg, cnt = await _rating(app, uid)
    rating = f"⭐ {avg} ({cnt} отзывов)" if cnt else "⭐ Пока нет отзывов"
    return ('<div class="jt-auth"><details class="jt-user"><summary>👤 ' + _e(nick) + '</summary>'
            '<div class="jt-menu">'
            f'<div class="jt-rating">{rating}</div>'
            '<a href="/me">🥷 Профиль</a>'
            '<a href="/me?tab=fav">⭐️ Избранное</a>'
            '<a href="/new">＋ Опубликовать объявление</a>'
            '<a href="/me?tab=reviews">💬 Отзывы и рейтинг</a>'
            '<a href="/me?tab=subs">🔔 Подписки</a>'
            '<a href="/logout">🚪 Выйти</a>'
            '</div></details></div>')


def _logo_fallback(request, resp):
    if request.path.startswith("/logo") or request.path == "/brand-og.png":
        if resp.status >= 400:
            for p, mime in ((os.getenv("MAIN_MENU_PHOTO", "logo.jpg"), "image/jpeg"),
                            ("logo.png", "image/png"), ("logo.jpg", "image/jpeg")):
                if p and os.path.exists(p):
                    mt = "image/png" if p.lower().endswith(".png") else mime
                    return web.Response(body=open(p, "rb").read(), content_type=mt,
                                        headers={"Cache-Control": "public, max-age=3600"})
    return resp


@web.middleware
async def auth_middleware(request, handler):
    resp = await handler(request)
    try:
        resp = _logo_fallback(request, resp)
        if not isinstance(resp, web.Response) or resp.content_type != "text/html":
            return resp
        body = resp.text
        if not body or "jt-auth" in body:
            return resp
        uid = await current_user(request.app, request)
        snippet = await _auth_snippet(request.app, uid)
        if "</nav>" in body:
            body = body.replace("</nav>", snippet + "</nav>", 1)
        else:
            body = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + snippet, body, count=1)
        style = "<style>" + AUTH_CSS + "</style>"
        body = body.replace("</head>", style + "</head>", 1) if "</head>" in body else style + body
        resp.text = body
    except Exception:
        pass
    return resp


async def bal(app, uid):
    async with aiosqlite.connect(app["web_db"]) as db:
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (uid,)) as c:
            r = await c.fetchone()
    return r[0] if r and r[0] else 0


async def spend(app, uid, reason, n=1):
    async with aiosqlite.connect(app["web_db"]) as db:
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (uid,)) as c:
            r = await c.fetchone()
        if not r or (r[0] or 0) < n:
            return False
        await db.execute("UPDATE users SET post_balance=post_balance-? WHERE user_id=?", (n, uid))
        await db.execute("INSERT INTO web_ledger (user_id, delta, reason, created_at) VALUES (?,?,?,?)", (uid, -n, reason, _now()))
        await db.commit()
    return True


async def ledger(app, uid):
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM web_ledger WHERE user_id=? ORDER BY id DESC LIMIT 30", (uid,)) as c:
            return await c.fetchall()


@safe_handler
async def r_login(request):
    app = request.app
    if await current_user(app, request):
        raise web.HTTPFound("/me")
    me = await app["web_bot"].get_me()
    reason = request.query.get("reason", "")
    notice = "<div class='okb'>Для публикации объявлений нужно авторизоваться через Telegram.</div>" if reason == "required" else ""
    body = (notice + "<div class='card'><h2>Вход через Telegram</h2>"
            "<p class='mut'>Авторизация идёт через бота — без паролей и отдельных аккаунтов.</p>"
            "<ol style='color:#c6d6f5;padding-left:20px;margin:16px 0'>"
            "<li>Нажмите «Продолжить в Telegram».</li>"
            "<li>В боте нажмите «✅ Это я — войти на сайт» — это подтверждение.</li>"
            "<li>Сайт запомнит вас на 30 дней, повторный вход не потребуется.</li></ol>"
            f"<div class='row'><a class='btn' href='https://t.me/{_e(me.username)}?start=web_login'>✈️ Продолжить в Telegram</a>"
            "<a class='btn ghost' href='/'>На главную</a></div></div>")
    return web.Response(text=page("Вход", body), content_type="text/html", charset="utf-8")


@safe_handler
async def r_tg_auth(request):
    app = request.app
    data = verify_tg(app["web_bot"], dict(request.query))
    if not data:
        return web.Response(text=page("Ошибка", "<div class='err'>Не удалось подтвердить вход.</div>"), status=400, content_type="text/html", charset="utf-8")
    uid = int(data["id"])
    async with aiosqlite.connect(app["web_db"]) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (uid, _now()))
        await db.commit()
        async with db.execute("SELECT web_enabled FROM users WHERE user_id=?", (uid,)) as c:
            r = await c.fetchone()
    if not (r and r[0]):
        token = secrets.token_urlsafe(24)
        exp = (datetime.utcnow() + timedelta(minutes=15)).isoformat()
        async with aiosqlite.connect(app["web_db"]) as db:
            await db.execute("INSERT OR REPLACE INTO web_pending (token, user_id, status, created_at, expires_at) VALUES (?,?,'NEW',?,?)", (token, uid, _now(), exp))
            await db.commit()
        link = await bot_link(app, "web_" + token)
        body = ("<div class='card'><h2>Нужно подтверждение в Telegram</h2>"
                "<p class='mut'>1. Нажмите кнопку — откроется бот с запросом.<br>2. Нажмите «✅ Разрешить вход на сайт».<br>3. Бот пришлёт одноразовую ссылку.</p>"
                f"<div class='row'><a class='btn' href='{link}'>✈️ Подтвердить в боте</a>"
                "<a class='btn ghost' href='/login'>Мне уже прислали ссылку</a></div></div>")
        return web.Response(text=page("Подтверждение", body), status=403, content_type="text/html", charset="utf-8")
    token = secrets.token_urlsafe(32)
    async with aiosqlite.connect(app["web_db"]) as db:
        await db.execute("INSERT INTO web_sessions (token, user_id, created_at, expires_at) VALUES (?,?,?,?)",
                         (token, uid, _now(), (datetime.utcnow() + timedelta(days=SESS_DAYS)).isoformat()))
        await db.commit()
    resp = web.HTTPFound("/me"); _set_cookie(resp, token); raise resp


@safe_handler
async def r_webenter(request):
    app = request.app
    token = request.match_info["token"]
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM web_pending WHERE token=?", (token,)) as c:
            row = await c.fetchone()
        if not row or row["status"] != "ALLOWED" or row["expires_at"] < _now():
            return web.Response(text=page("Ошибка", "<div class='err'>Ссылка недействительна или устарела. Запросите новую в боте.</div>"
                                          "<div class='row'><a class='btn' href='/login'>Войти</a></div>"),
                                status=403, content_type="text/html", charset="utf-8")
        await db.execute("UPDATE web_pending SET status='USED' WHERE token=?", (token,))
        await db.execute("UPDATE users SET web_enabled=1 WHERE user_id=?", (row["user_id"],))
        st = secrets.token_urlsafe(32)
        await db.execute("INSERT INTO web_sessions (token, user_id, created_at, expires_at) VALUES (?,?,?,?)",
                         (st, row["user_id"], _now(), (datetime.utcnow() + timedelta(days=SESS_DAYS)).isoformat()))
        await db.commit()
    resp = web.HTTPFound("/me"); _set_cookie(resp, st); raise resp


@safe_handler
async def r_logout(request):
    t = request.cookies.get("jt_sid")
    if t:
        async with aiosqlite.connect(request.app["web_db"]) as db:
            await db.execute("DELETE FROM web_sessions WHERE token=?", (t,)); await db.commit()
    resp = web.HTTPFound("/"); resp.del_cookie("jt_sid", path="/"); raise resp


@safe_handler
async def r_webrevoke(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login")
    async with aiosqlite.connect(app["web_db"]) as db:
        await db.execute("UPDATE users SET web_enabled=0 WHERE user_id=?", (uid,))
        await db.execute("DELETE FROM web_sessions WHERE user_id=?", (uid,)); await db.commit()
    resp = web.Response(text=page("Готово", "<div class='okb'>Вход запрещён, сессии удалены.</div><div class='row'><a class='btn ghost' href='/'>На витрину</a></div>"), content_type="text/html", charset="utf-8")
    resp.del_cookie("jt_sid", path="/"); return resp


async def _my_lots(app, uid):
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE user_id=? ORDER BY id DESC LIMIT 40", (uid,)) as c:
            return await c.fetchall()


def _lot_row(l):
    st = l["status"]
    pill = {"ACTIVE": ("ok", "активно"), "RESERVED": ("wait", "резерв"), "SOLD": ("sold", "продано"),
            "PENDING_MODERATION": ("wait", "модерация"), "REJECTED": ("sold", "отклонено")}.get(st, ("wait", st))
    img = f"/sitephoto/listing/{l['id']}/0"
    top = " <span class='pill top'>🔥 ТОП</span>" if l["is_promoted"] else ""
    a = [f"<span class='pill {pill[0]}'>{pill[1]}</span>{top}",
         f"<a class='btn sm ghost' href='/lot/{l['id']}'>Открыть</a>"]
    if st in ("ACTIVE", "RESERVED"):
        a.append(f"<a class='btn sm ghost' href='/edit/{l['id']}'>✏️</a>")
        a.append(f"<a class='btn sm ghost' href='/stats/{l['id']}'>📊</a>")
        a.append(f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='{'unreserve' if st == 'RESERVED' else 'reserve'}'>"
                 f"<input type='hidden' name='lid' value='{l['id']}'><button class='btn sm ghost'>{'✅ Снять резерв' if st == 'RESERVED' else '🔒 Резерв'}</button></form>")
        a.append(f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='remove'><input type='hidden' name='lid' value='{l['id']}'><button class='btn sm warn'>🗑 Снять</button></form>")
    if st == "ACTIVE" and not l["is_promoted"]:
        a.append(f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='promote'><input type='hidden' name='lid' value='{l['id']}'><button class='btn sm'>🚀 В топ (1 пост)</button></form>")
    if st in ("ACTIVE", "RESERVED", "SOLD"):
        a.append(f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='renew'><input type='hidden' name='lid' value='{l['id']}'><button class='btn sm ghost'>⏱ Продлить (1 пост)</button></form>")
    if st == "SOLD":
        a.append(f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='relist'><input type='hidden' name='lid' value='{l['id']}'><button class='btn sm'>🔄 Перевыставить (1 пост)</button></form>")
    return (f"<div class='lot'><img src='{img}' alt='' onerror=\"this.style.display='none'\"><div class='t'><b>{_e(l['model'])}</b>"
            f"<span class='mut'>{_e(l['price'])} ₽ · 🇷🇺 {_e(l['city'] or '—')} · #{l['id']}</span></div>"
            f"<div class='acts'>{''.join(a)}</div></div>")


@safe_handler
async def r_me(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login")
    tab = request.query.get("tab", "overview")
    b = await bal(app, uid)
    body = ""
    if tab == "overview":
        lots = await _my_lots(app, uid)
        act = sum(1 for l in lots if l["status"] == "ACTIVE")
        sold = sum(1 for l in lots if l["status"] == "SOLD")
        async with aiosqlite.connect(app["web_db"]) as db:
            async with db.execute("SELECT COUNT(*) FROM favorites WHERE user_id=?", (uid,)) as c: fv = (await c.fetchone())[0]
            async with db.execute("SELECT COUNT(*) FROM chats WHERE seller_id=?", (uid,)) as c: ch = (await c.fetchone())[0]
        avg, cnt = await _rating(app, uid)
        body = (f"<div class='card'><h2>Обзор</h2><div class='kv'>"
                f"<div><span>Баланс постов</span><b class='big'>{b}</b></div>"
                f"<div><span>Активных</span><b>{act}</b></div><div><span>Продано</span><b>{sold}</b></div>"
                f"<div><span>В избранном</span><b>{fv}</b></div><div><span>Чатов</span><b>{ch}</b></div>"
                f"<div><span>Рейтинг</span><b>⭐ {avg} ({cnt})</b></div></div>"
                f"<div class='row'><a class='btn' href='/new'>＋ Опубликовать</a>"
                f"<a class='btn ghost' href='/me?tab=balance'>Пополнить баланс</a>"
                f"<a class='btn ghost' href='/me?tab=chats'>Открыть чаты</a></div></div>"
                f"<div class='card'><h2>Последние объявления</h2>{NO_DUP_HTML}{''.join(_lot_row(l) for l in lots[:5]) or '<p class=mut>Пока пусто.</p>'}</div>")
    elif tab == "lots":
        lots = await _my_lots(app, uid)
        body = (NO_DUP_HTML + f"<div class='card'><h2>Мои объявления</h2>{''.join(_lot_row(l) for l in lots) or '<p class=mut>Пока пусто.</p>'}</div>")
    elif tab == "chats":
        async with aiosqlite.connect(app["web_db"]) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT c.*, l.model FROM chats c JOIN listings l ON l.id=c.listing_id WHERE c.seller_id=? ORDER BY c.id DESC", (uid,)) as c:
                rows = await c.fetchall()
        items = "".join(f"<div class='lot'><div class='t'><b>{_e(r['model'])}</b><span class='mut'>покупатель {r['buyer_id']}</span></div>"
                        f"<a class='btn sm' href='/schats/{r['id']}'>Открыть чат</a></div>" for r in rows)
        body = f"<div class='card'><h2>Чаты покупателей</h2><p class='mut'>Покупатели пишут с сайта, вы отвечаете здесь или в Telegram.</p>{items or '<p class=mut>Пока нет сообщений.</p>'}</div>"
    elif tab == "fav":
        async with aiosqlite.connect(app["web_db"]) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT f.listing_id, l.model, l.price, l.status FROM favorites f JOIN listings l ON l.id=f.listing_id WHERE f.user_id=? ORDER BY f.id DESC", (uid,)) as c:
                rows = await c.fetchall()
        items = "".join(f"<div class='lot'><div class='t'><b>{_e(r['model'])}</b><span class='mut'>{_e(r['price'])} ₽</span></div>"
                        f"<a class='btn sm ghost' href='/lot/{r['listing_id']}'>Открыть</a>"
                        f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='favdel'><input type='hidden' name='lid' value='{r['listing_id']}'><button class='btn sm warn'>🗑</button></form></div>" for r in rows)
        body = f"<div class='card'><h2>Избранное</h2>{items or '<p class=mut>Пока пусто.</p>'}</div>"
    elif tab == "subs":
        async with aiosqlite.connect(app["web_db"]) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM subscriptions WHERE user_id=? ORDER BY id DESC", (uid,)) as c:
                rows = await c.fetchall()
        items = "".join(f"<div class='lot'><div class='t'><b>{_e(r['keyword'])}</b></div>"
                        f"<form class='inline' method='post' action='/act'><input type='hidden' name='action' value='subdel'><input type='hidden' name='sid' value='{r['id']}'><button class='btn sm warn'>🗑</button></form></div>" for r in rows)
        body = (f"<div class='card'><h2>Подписки</h2><form method='post' action='/act' class='row'>"
                "<input type='hidden' name='action' value='subadd'><input name='kw' placeholder='Например: iPhone 13' maxlength='50' style='flex:1;min-width:180px'>"
                "<button class='btn'>➕ Добавить</button></form>"
                f"<h3>Мои подписки</h3>{items or '<p class=mut>Пока пусто.</p>'}</div>")
    elif tab == "balance":
        lg = await ledger(app, uid)
        rows = "".join(f"<div class='lot'><div class='t'><b>{_e(r['reason'])}</b><span class='mut'>{_e(r['created_at'][:16])}</span></div>"
                       f"<b style='color:{'#7ff0c0' if r['delta'] > 0 else '#ffb3bb'}'>{r['delta']:+d}</b></div>" for r in lg)
        link = await bot_link(app, "pkg")
        body = (f"<div class='card'><h2>Баланс постов</h2><p class='big'>{b}</p>"
                "<p class='mut'>Баланс тратится на сайте: публикация на 7 дней, продление, перевыставка, закреп в топе. Пополнение — только в боте.</p>"
                f"<div class='row'><a class='btn' href='{link}'>💳 Пополнить в Telegram</a></div></div>"
                f"<div class='card'><h2>История списаний на сайте</h2>{rows or '<p class=mut>Пока пусто.</p>'}</div>")
    elif tab == "reviews":
        async with aiosqlite.connect(app["web_db"]) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT AVG(rating), COUNT(*) FROM reviews WHERE target_id=? AND status='APPROVED'", (uid,)) as c:
                r = await c.fetchone()
            async with db.execute("SELECT * FROM reviews WHERE target_id=? AND status='APPROVED' ORDER BY id DESC LIMIT 20", (uid,)) as c:
                rows = await c.fetchall()
        avg = round(r[0], 1) if r and r[0] else 0
        items = "".join(f"<div class='rev'>{'★' * int(x['rating'])}{'☆' * (5 - int(x['rating']))}<br>{_e(x['text'])}</div>" for x in rows)
        body = f"<div class='card'><h2>Мой рейтинг</h2><p class='big'>{avg}</p><p class='mut'>Отзывов: {r[1] if r else 0}</p>{items or '<p class=mut>Пока нет отзывов.</p>'}</div>"
    elif tab == "ref":
        async with aiosqlite.connect(app["web_db"]) as db:
            async with db.execute("SELECT COUNT(*) FROM users WHERE referrer_id=?", (uid,)) as c:
                inv = (await c.fetchone())[0]
        link = await bot_link(app, f"ref{uid}")
        body = (f"<div class='card'><h2>Приглашайте друзей</h2><p class='mut'>За каждого друга — +1 пост на баланс.</p>"
                f"<p class='big'>{inv}</p><div class='row'><a class='btn' href='{link}'>🔗 Ссылка-приглашение</a></div></div>")
    else:
        async with aiosqlite.connect(app["web_db"]) as db:
            async with db.execute("SELECT auto_renew, notify_fav, web_enabled FROM users WHERE user_id=?", (uid,)) as c:
                u = await c.fetchone()
        ar, nf, we = (u or (0, 1, 0))
        body = (f"<div class='card'><h2>Настройки</h2>"
                f"<form method='post' action='/act'><input type='hidden' name='action' value='tg_autorenew'>"
                f"<button class='btn ghost'>🔁 Автопродление: {'вкл' if ar else 'выкл'}</button></form><br><br>"
                f"<form method='post' action='/act'><input type='hidden' name='action' value='tg_notifyfav'>"
                f"<button class='btn ghost'>🔔 Уведомления избранного: {'вкл' if nf else 'выкл'}</button></form>"
                f"<h3>Доступ к сайту</h3><p class='mut'>Вход через Telegram: {'разрешён' if we else 'запрещён'}</p>"
                f"<form method='post' action='/webrevoke'><button class='btn warn'>🚫 Запретить вход и выйти</button></form></div>")
    return web.Response(text=page("Кабинет", body, user=uid, tab=tab), content_type="text/html", charset="utf-8")


@safe_handler
async def r_act(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login")
    form = await request.post()
    act = form.get("action", "")
    lid = int(form.get("lid", 0) or 0)
    msg, err = "", ""

    async def lot():
        async with aiosqlite.connect(app["web_db"]) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, uid)) as c:
                return await c.fetchone()

    if act in ("reserve", "unreserve", "remove", "renew", "relist", "promote"):
        l = await lot()
        if not l:
            err = "Объявление не найдено."
        elif act == "reserve" and l["status"] == "ACTIVE":
            until = (datetime.utcnow() + timedelta(hours=48)).isoformat()
            async with aiosqlite.connect(app["web_db"]) as db:
                await db.execute("UPDATE listings SET status='RESERVED', reserved_until=? WHERE id=?", (until, lid)); await db.commit()
            await app["web_rebuild"](dict(l), status="ЗАРЕЗЕРВИРОВАНО"); msg = "🔒 Резерв на 48 часов."
        elif act == "unreserve" and l["status"] == "RESERVED":
            async with aiosqlite.connect(app["web_db"]) as db:
                await db.execute("UPDATE listings SET status='ACTIVE', reserved_until=NULL WHERE id=?", (lid,)); await db.commit()
            await app["web_rebuild"](dict(l), status="АКТУАЛЬНО"); msg = "✅ Резерв снят."
        elif act == "remove" and l["status"] in ("ACTIVE", "RESERVED"):
            async with aiosqlite.connect(app["web_db"]) as db:
                await db.execute("UPDATE listings SET status='SOLD', is_promoted=0, promoted_until=NULL, reserved_until=NULL WHERE id=?", (lid,)); await db.commit()
            if l["is_promoted"]: await app["web_unpin"](dict(l))
            await app["web_rebuild"](dict(l), status="ПРОДАНО", promoted=False); msg = "🗑 Снято с продажи."
        elif act in ("renew", "relist") and (l["status"] in ("ACTIVE", "RESERVED") or (act == "relist" and l["status"] == "SOLD")):
            if await spend(app, uid, f"{'Продление' if act == 'renew' else 'Перевыставка'} #{lid}"):
                ne = (datetime.utcnow() + timedelta(days=7)).isoformat()
                cap = await app["web_rebuild"](dict(l), status="АКТУАЛЬНО")
                async with aiosqlite.connect(app["web_db"]) as db:
                    await db.execute("UPDATE listings SET status='ACTIVE', is_trial=0, expires_at=?, reserved_until=NULL, full_caption=? WHERE id=?", (ne, cap, lid)); await db.commit()
                msg = "✅ Готово, списан 1 пост."
            else:
                err = "Не хватает постов на балансе. Пополните в Telegram."
        elif act == "promote" and l["status"] == "ACTIVE" and not l["is_promoted"]:
            if await spend(app, uid, f"Закреп #{lid}"):
                until = (datetime.utcnow() + timedelta(days=7)).isoformat()
                cap = await app["web_rebuild"](dict(l), status="АКТУАЛЬНО", promoted=True)
                async with aiosqlite.connect(app["web_db"]) as db:
                    await db.execute("UPDATE listings SET is_promoted=1, promoted_until=?, full_caption=? WHERE id=?", (until, cap, lid)); await db.commit()
                await app["web_pin"](dict(l)); msg = "🚀 В топе на 7 дней, списан 1 пост."
            else:
                err = "Не хватает постов на балансе. Пополните в Telegram."
    elif act == "favdel" and lid:
        async with aiosqlite.connect(app["web_db"]) as db:
            await db.execute("DELETE FROM favorites WHERE user_id=? AND listing_id=?", (uid, lid)); await db.commit()
        msg = "Удалено из избранного."
    elif act == "subadd":
        kw = (form.get("kw") or "").strip()[:50]
        if len(kw) >= 2:
            async with aiosqlite.connect(app["web_db"]) as db:
                await db.execute("INSERT INTO subscriptions (user_id, keyword, created_at) VALUES (?,?,?)", (uid, kw, _now())); await db.commit()
            msg = f"Подписка «{kw}» добавлена."
        else:
            err = "Минимум 2 символа."
    elif act == "subdel":
        sid = int(form.get("sid", 0) or 0)
        async with aiosqlite.connect(app["web_db"]) as db:
            await db.execute("DELETE FROM subscriptions WHERE id=? AND user_id=?", (sid, uid)); await db.commit()
        msg = "Подписка удалена."
    elif act in ("tg_autorenew", "tg_notifyfav"):
        col = "auto_renew" if act == "tg_autorenew" else "notify_fav"
        async with aiosqlite.connect(app["web_db"]) as db:
            async with db.execute(f"SELECT {col} FROM users WHERE user_id=?", (uid,)) as c:
                cur = (await c.fetchone())[0]
            await db.execute(f"UPDATE users SET {col}=? WHERE user_id=?", (0 if cur else 1, uid)); await db.commit()
        msg = "Настройка переключена."
    elif act == "edit_save":
        l = await lot()
        if l and l["status"] in ("ACTIVE", "RESERVED"):
            vals = {k: (form.get(k) or "").strip() for k in ("model", "description", "price", "city", "delivery")}
            async with aiosqlite.connect(app["web_db"]) as db:
                for k, v in vals.items():
                    if v: await db.execute(f"UPDATE listings SET {k}=? WHERE id=?", (v, lid))
                await db.commit()
                async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c:
                    l2 = await c.fetchone()
            cap = await app["web_rebuild"](dict(l2), status="ЗАРЕЗЕРВИРОВАНО" if l2["status"] == "RESERVED" else "АКТУАЛЬНО")
            async with aiosqlite.connect(app["web_db"]) as db:
                await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, lid)); await db.commit()
            msg = "✅ Изменения сохранены и обновлены в канале."
        else:
            err = "Редактировать можно только активные объявления."
    elif act == "chat_reply":
        cid = int(form.get("cid", 0) or 0)
        text = (form.get("text") or "").strip()[:500]
        if cid and text:
            async with aiosqlite.connect(app["web_db"]) as db:
                async with db.execute("SELECT 1 FROM chats WHERE id=? AND seller_id=?", (cid, uid)) as c:
                    ok = await c.fetchone()
                if ok:
                    await db.execute("INSERT INTO chat_messages (chat_id, sender, text, created_at) VALUES (?,?,?,?)", (cid, "seller", text, _now())); await db.commit()
                    msg = "Ответ отправлен."
                else:
                    err = "Чат не найден."
    if err:
        body = f"<div class='err'>{_e(err)}</div><div class='row'><a class='btn ghost' href='/me'>В кабинет</a></div>"
    else:
        body = f"<div class='okb'>{_e(msg)}</div><div class='row'><a class='btn' href='/me'>В кабинет</a><a class='btn ghost' href='/me?tab=lots'>Мои объявления</a></div>"
    return web.Response(text=page("Готово", body, user=uid), content_type="text/html", charset="utf-8")


@safe_handler
async def r_edit(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login")
    lid = int(request.match_info["lid"])
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status IN ('ACTIVE','RESERVED')", (lid, uid)) as c:
            l = await c.fetchone()
    if not l: raise web.HTTPFound("/me?tab=lots")
    body = (f"<div class='card'><h2>Редактирование #{lid}</h2>"
            "<p class='mut'>Редактирование — правильный способ обновить объявление вместо создания дубля.</p>"
            "<form method='post' action='/act'>"
            "<input type='hidden' name='action' value='edit_save'><input type='hidden' name='lid' value='" + str(lid) + "'>"
            f"<label>Название</label><input name='model' value='{_e(l['model'])}' maxlength='200'>"
            f"<label>Описание</label><textarea name='description' maxlength='700'>{_e(l['description'])}</textarea>"
            f"<label>Цена</label><input name='price' value='{_e(l['price'])}' maxlength='12'>"
            f"<label>Город</label><input name='city' value='{_e(l['city'])}' maxlength='100'>"
            f"<label>Доставка</label><select name='delivery'><option{' selected' if l['delivery'] == 'Отправлю' else ''}>Отправлю</option><option{' selected' if l['delivery'] == 'Не отправлю' else ''}>Не отправлю</option></select>"
            "<div class='row'><button class='btn'>💾 Сохранить</button><a class='btn ghost' href='/me?tab=lots'>Отмена</a></div></form></div>")
    return web.Response(text=page("Редактирование", body, user=uid), content_type="text/html", charset="utf-8")


@safe_handler
async def r_stats(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login")
    lid = int(request.match_info["lid"])
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, uid)) as c:
            l = await c.fetchone()
        if not l: raise web.HTTPFound("/me?tab=lots")
        async with db.execute("SELECT views, impressions FROM listing_stats WHERE listing_id=?", (lid,)) as c:
            s = await c.fetchone()
        async with db.execute("SELECT COUNT(*) FROM favorites WHERE listing_id=?", (lid,)) as c:
            fv = (await c.fetchone())[0]
    v = s["views"] if s else 0; im = s["impressions"] if s else 0
    body = (f"<div class='card'><h2>Статистика #{lid}</h2><div class='kv'>"
            f"<div><span>Сохранений</span><b>{fv}</b></div><div><span>Открытий в боте</span><b>{v}</b></div>"
            f"<div><span>Показов в поиске</span><b>{im}</b></div></div>"
            f"<p class='mut'>{_e(l['model'])}</p></div>")
    return web.Response(text=page("Статистика", body, user=uid), content_type="text/html", charset="utf-8")


@safe_handler
async def r_schats(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login")
    cid = int(request.match_info["cid"])
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT c.*, l.model FROM chats c JOIN listings l ON l.id=c.listing_id WHERE c.id=? AND c.seller_id=?", (cid, uid)) as c:
            ch = await c.fetchone()
        if not ch: raise web.HTTPFound("/me?tab=chats")
        async with db.execute("SELECT sender, text FROM chat_messages WHERE chat_id=? ORDER BY id", (cid,)) as c:
            msgs = await c.fetchall()
    items = "".join(f"<div class='m {'me' if m['sender'] == 'seller' else 'them'}'>{_e(m['text'])}</div>" for m in msgs)
    body = (f"<div class='card'><h2>Чат: {_e(ch['model'])}</h2><p class='mut'>Покупатель {ch['buyer_id']} видит ваши ответы на сайте.</p></div>"
            f"<div class='chat'><div class='msgs' id='msgs'>{items}</div>"
            f"<form class='cin' method='post' action='/act'><input type='hidden' name='action' value='chat_reply'>"
            f"<input type='hidden' name='cid' value='{cid}'><input name='text' placeholder='Ваш ответ…' maxlength='500' autocomplete='off'>"
            "<button class='btn' type='submit'>➤</button></form></div>")
    return web.Response(text=page("Чат", body, user=uid), content_type="text/html", charset="utf-8")


FORM = """
<div class='card'><h2>Новое объявление</h2>
<form method='post' action='/new' enctype='multipart/form-data'>
<label>Раздел</label><select name='section'><option>Электроника</option><option>Одежда</option><option>Искусство</option></select>
<label>Категория</label><input name='category' required maxlength='60' placeholder='Телефон'>
<label>Название</label><input name='model' required maxlength='200' placeholder='iPhone 13 128GB'>
<label>Размер / память</label><input name='memory' maxlength='30' placeholder='128GB'>
<label>Описание</label><textarea name='description' required maxlength='700'></textarea>
<label>Цена, ₽</label><input name='price' required inputmode='numeric' maxlength='12'>
<label>Город</label><input name='city' required maxlength='100' placeholder='Москва'>
<label>Доставка</label><select name='delivery'><option>Отправлю</option><option>Не отправлю</option></select>
<label>Фото (до 10)</label><input type='file' name='photos' accept='image/*' multiple>
<label>Тариф</label><select name='tariff'><option value='free'>Бесплатно, 24 часа</option><option value='balance'>7 дней — списать 1 пост с баланса</option><option value='paid'>7 дней — оплата в Telegram</option></select>
<div class='err'>⚠️ Дублировать одно и то же объявление или пересоздавать его заново нельзя. Можно только продлить, снять, поднять в топ (закреп) или отредактировать.</div>
<div class='row'><button class='btn' type='submit'>Отправить на модерацию</button></div>
</form></div>"""


async def send_moderation_card(app, listing_id, uid, note=""):
    bot = app["web_bot"]
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (listing_id,)) as c:
            l = await c.fetchone()
    if not l: return
    ph = await get_site_photos(app["web_db"], "listing", listing_id)
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, BufferedInputFile, InputMediaPhoto
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Одобрено", callback_data=f"approve_{listing_id}")],
        [InlineKeyboardButton(text="❌ Не одобрено", callback_data=f"reject_{listing_id}")]])
    txt = (f"🔔 Объявление #{listing_id} (с сайта){note}\nID: {uid}\n{l['section']} → {l['category']}\n{l['model']}\n"
           f"Цена: {l['price']} | 🇷🇺 {l['city']}\nДоставка: {l['delivery']}\n{l['description']}")
    try:
        if ph:
            if len(ph) == 1:
                await bot.send_photo(app["web_admin"], photo=BufferedInputFile(ph[0][0], filename="p.jpg"), caption=txt[:1024], reply_markup=kb)
            else:
                await bot.send_media_group(app["web_admin"], [InputMediaPhoto(media=BufferedInputFile(b, filename=f"p{i}.jpg"),
                                           caption=txt[:1024] if i == 0 else None) for i, (b, _) in enumerate(ph)])
                await bot.send_message(app["web_admin"], txt, reply_markup=kb)
        else:
            await bot.send_message(app["web_admin"], txt, reply_markup=kb)
    except Exception:
        pass


@safe_handler
async def r_new_get(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid:
        raise web.HTTPFound("/login?reason=required")
    b = await bal(app, uid)
    return web.Response(text=page("Новое объявление", f"<p class='mut'>Баланс постов: <b>{b}</b></p>" + FORM, user=uid),
                        content_type="text/html", charset="utf-8")


@safe_handler
async def r_new_post(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login?reason=required")
    form = await request.post()
    photos = []
    for f in form.getall("photos", []):
        if len(photos) >= 10: break
        b = f.file.read()
        if 5000 < len(b) <= 5 * 1024 * 1024:
            photos.append((b, f.content_type or "image/jpeg"))
    if not photos:
        return web.Response(text=page("Ошибка", "<div class='err'>Нужно хотя бы одно фото.</div>" + FORM, user=uid), content_type="text/html", charset="utf-8")
    for k in ("model", "description", "price", "city", "category"):
        if not (form.get(k) or "").strip():
            return web.Response(text=page("Ошибка", f"<div class='err'>Заполните «{k}».</div>" + FORM, user=uid), content_type="text/html", charset="utf-8")
    tariff = form.get("tariff", "free")
    data = {k: (form.get(k) or "").strip() for k in ("section", "category", "model", "memory", "description", "price", "city", "delivery")}
    if tariff == "balance":
        if not await spend(app, uid, f"Публикация 7 дней «{data['model'][:30]}»"):
            return web.Response(text=page("Ошибка", "<div class='err'>Не хватает постов на балансе. Выберите другой тариф.</div>" + FORM, user=uid), content_type="text/html", charset="utf-8")
        hours = 24 * 7; trial = 0
    elif tariff == "paid":
        async with aiosqlite.connect(app["web_db"]) as db:
            cur = await db.execute("INSERT INTO site_drafts (user_id, data, status, created_at) VALUES (?,?,?,?)",
                                   (uid, json.dumps(data, ensure_ascii=False), "AWAITING_PAY", _now()))
            did = cur.lastrowid
            for i, (b, mime) in enumerate(photos):
                await db.execute("INSERT INTO site_photos (owner, owner_id, idx, data, mime) VALUES (?,?,?,?,?)", ("draft", did, i, b, mime))
            await db.commit()
        link = await bot_link(app, f"pay_{did}")
        return web.Response(text=page("Оплата", f"<div class='okb'>Черновик сохранён.</div><div class='row'><a class='btn' href='{link}'>✈️ Оплатить в Telegram</a><a class='btn ghost' href='/me'>В кабинет</a></div>", user=uid),
                            content_type="text/html", charset="utf-8")
    else:
        hours, trial = 24, 1
    async with aiosqlite.connect(app["web_db"]) as db:
        cur = await db.execute(
            "INSERT INTO listings (user_id, ad_type, section, category, subcategory, model, memory, description, price, city, delivery, photos, status, created_at, expires_at, is_trial) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (uid, "sell", data["section"], data["category"], "", data["model"], data["memory"] or "—", data["description"],
             data["price"], data["city"], data["delivery"], "", "PENDING_MODERATION", _now(),
             (datetime.utcnow() + timedelta(hours=hours)).isoformat(), trial))
        lid = cur.lastrowid
        for i, (b, mime) in enumerate(photos):
            await db.execute("INSERT INTO site_photos (owner, owner_id, idx, data, mime) VALUES (?,?,?,?,?)", ("listing", lid, i, b, mime))
        await db.commit()
    await send_moderation_card(app, lid, uid)
    return web.Response(text=page("Готово", "<div class='okb'>Отправлено на модерацию.</div><div class='row'><a class='btn' href='/me?tab=lots'>Мои объявления</a><a class='btn ghost' href='/new'>Ещё одно</a></div>", user=uid),
                        content_type="text/html", charset="utf-8")


@safe_handler
async def r_sitephoto(request):
    ph = await get_site_photos(request.app["web_db"], request.match_info["owner"], int(request.match_info["oid"]))
    i = int(request.match_info["idx"])
    if i >= len(ph): raise web.HTTPNotFound()
    return web.Response(body=ph[i][0], content_type=ph[i][1], headers={"Cache-Control": "public, max-age=86400"})


async def _chat_for(app, lid, buyer_id):
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c:
            l = await c.fetchone()
        if not l: return None, None
        async with db.execute("SELECT * FROM chats WHERE listing_id=? AND buyer_id=?", (lid, buyer_id)) as c:
            ch = await c.fetchone()
        if not ch:
            cur = await db.execute("INSERT INTO chats (listing_id, buyer_id, seller_id, created_at) VALUES (?,?,?,?)", (lid, buyer_id, l["user_id"], _now()))
            await db.commit(); cid = cur.lastrowid
        else:
            cid = ch["id"]
        return cid, l


@safe_handler
async def r_chat(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPFound("/login?reason=required")
    lid = int(request.match_info["lid"])
    cid, l = await _chat_for(app, lid, uid)
    if not cid or l["user_id"] == uid: raise web.HTTPFound(f"/lot/{lid}")
    body = (f"<div class='card'><h2>Чат: {_e(l['model'])}</h2><p class='mut'>Продавец отвечает в Telegram или на сайте — ответы появляются здесь.</p></div>"
            f"<div class='chat'><div class='msgs' id='msgs'></div><form class='cin' id='cf'>"
            "<input id='ct' placeholder='Сообщение продавцу…' maxlength='500' autocomplete='off'><button class='btn' type='submit'>➤</button></form></div>"
            f"<script>var CID={cid},SINCE=0;async function load(){{try{{var r=await fetch('/api/chat/'+CID+'?since='+SINCE);var j=await r.json();"
            "var box=document.getElementById('msgs');var sc=box.scrollTop+box.clientHeight>=box.scrollHeight-40;"
            "j.items.forEach(function(m){var d=document.createElement('div');d.className='m '+(m.sender==='buyer'?'me':'them');"
            "d.textContent=m.text;box.appendChild(d)});if(j.items.length){SINCE=j.last;if(sc)box.scrollTop=box.scrollHeight}}catch(e){}}"
            "load();setInterval(load,3000);document.getElementById('cf').onsubmit=async function(e){e.preventDefault();var i=document.getElementById('ct');var t=i.value.trim();if(!t)return;i.value='';"
            "await fetch('/api/chat/'+CID,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:t})});load()};</script>")
    return web.Response(text=page("Чат", body, user=uid), content_type="text/html", charset="utf-8")


@safe_handler
async def r_chat_poll(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPForbidden()
    cid = int(request.match_info["cid"]); since = int(request.query.get("since", 0) or 0)
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT 1 FROM chats WHERE id=? AND buyer_id=?", (cid, uid)) as c:
            if not await c.fetchone(): raise web.HTTPForbidden()
        async with db.execute("SELECT id, sender, text FROM chat_messages WHERE chat_id=? AND id>? ORDER BY id LIMIT 100", (cid, since)) as c:
            rows = await c.fetchall()
    return web.json_response({"items": [dict(r) for r in rows], "last": rows[-1]["id"] if rows else since})


@safe_handler
async def r_chat_send(request):
    app = request.app
    uid = await current_user(app, request)
    if not uid: raise web.HTTPForbidden()
    cid = int(request.match_info["cid"])
    js = await request.json(); text = (js.get("text") or "").strip()[:500]
    if not text: return web.json_response({"ok": False})
    async with aiosqlite.connect(app["web_db"]) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM chats WHERE id=? AND buyer_id=?", (cid, uid)) as c:
            ch = await c.fetchone()
        if not ch: raise web.HTTPForbidden()
        cur = await db.execute("INSERT INTO chat_messages (chat_id, sender, text, created_at) VALUES (?,?,?,?)", (cid, "buyer", text, _now()))
        mid = cur.lastrowid; await db.commit()
    try:
        sent = await app["web_bot"].send_message(ch["seller_id"],
            f"💬 Покупатель с сайта по объявлению #{ch['listing_id']}:\n\n{text}\n\nОтветьте ответом на это сообщение — или откройте чат на сайте: {_base(request)}/schats/{cid}")
        async with aiosqlite.connect(app["web_db"]) as db:
            await db.execute("UPDATE chat_messages SET tg_message_id=? WHERE id=?", (sent.message_id, mid)); await db.commit()
    except Exception:
        pass
    return web.json_response({"ok": True, "id": mid})


def setup_web(app, db_path, bot, admin_id, rebuild_caption, pin_first_posts, unpin_first_posts):
    app["web_db"] = db_path; app["web_bot"] = bot; app["web_admin"] = admin_id
    app["web_rebuild"] = rebuild_caption; app["web_pin"] = pin_first_posts; app["web_unpin"] = unpin_first_posts
    app.router.add_get("/login", r_login); app.router.add_get("/tg_auth", r_tg_auth)
    app.router.add_get("/logout", r_logout); app.router.add_get("/webenter/{token}", r_webenter)
    app.router.add_post("/webrevoke", r_webrevoke); app.router.add_get("/me", r_me)
    app.router.add_post("/act", r_act); app.router.add_get("/edit/{lid}", r_edit)
    app.router.add_get("/stats/{lid}", r_stats); app.router.add_get("/schats/{cid}", r_schats)
    app.router.add_get("/new", r_new_get); app.router.add_post("/new", r_new_post)
    app.router.add_get("/sitephoto/{owner}/{oid}/{idx}", r_sitephoto)
    app.router.add_get("/lot/{lid}/chat", r_chat); app.router.add_get("/api/chat/{cid}", r_chat_poll)
    app.router.add_post("/api/chat/{cid}", r_chat_send)
    app.middlewares.append(auth_middleware)