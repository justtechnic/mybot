# ============ JustTrade bot.py — ЧАСТЬ 1/7 ============
import os, re, io, json, time, hmac, shutil, hashlib, asyncio, sqlite3, difflib, secrets
import ipaddress, traceback
import html as _htmlmod
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Dict
from urllib.parse import urljoin, urlparse, quote
from email.utils import parsedate_to_datetime
import aiohttp, aiosqlite
from aiohttp import web
from aiogram import BaseMiddleware, Bot, Dispatcher, F, types
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramNetworkError
from aiogram.filters import BaseFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (BotCommand, BotCommandScopeChat, BotCommandScopeDefault,
    BotCommandScopeAllPrivateChats, BotCommandScopeAllGroupChats,
    BotCommandScopeAllChatAdministrators, BufferedInputFile, FSInputFile,
    InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, KeyboardButton,
    LabeledPrice, Message, PreCheckoutQuery, ReplyKeyboardMarkup, ReplyKeyboardRemove)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from catalog_web import setup_catalog, indexnow_ping
from seo_verify import setup_seo
from brand import setup_brand
from seo_boost import setup_seo_boost
from region_page import setup_region
from web_app import setup_web, init_web_db, get_site_photos, send_moderation_card, save_asset, get_asset
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    CRYPTO_OK = True
except ImportError:
    AESGCM = None; CRYPTO_OK = False

APP_REF = None
def utc_now(): return datetime.now(timezone.utc).replace(tzinfo=None)
def _day_start(): return utc_now().replace(hour=0, minute=0, second=0, microsecond=0)
def _week_start():
    d = _day_start(); return d - timedelta(days=d.weekday())
def _env(name, default=""): return (os.getenv(name) or default).strip()
def _site_base(): return (_env("SITE_URL") or _env("RENDER_EXTERNAL_URL")).rstrip("/")

TOKEN = _env("BOT_TOKEN")
ADMIN_ID = int(_env("ADMIN_ID", "7614009397"))
MODERATOR_IDS = {int(x) for x in re.findall(r"\d{5,20}", _env("MODERATOR_IDS"))}
STAFF_IDS = MODERATOR_IDS | {ADMIN_ID}
STAFF_WEEKLY_BALANCE = 10
BOT_USERNAME = ""
DB_PATH = _env("DB_PATH", "market.db")
SUPPORT_CONTACT = "@justtechnic1"
DONATEPAY_PAGE_URL = _env("DONATEPAY_PAGE_URL", "https://new.donatepay.ru/@1409884")
FLEA_CHAT = _env("FLEA_CHAT", "@baraholkamskkupiproday")
BACKUP_DIR = _env("BACKUP_DIR", "backups")
WEBHOOK_SECRET = _env("WEBHOOK_SECRET")
ADMIN_PIN = _env("ADMIN_PIN")
BACKUP_PASSWORD = _env("BACKUP_PASSWORD")
_a = _env("AUDIT_CHAT_ID"); AUDIT_CHAT_ID = int(_a) if re.fullmatch(r"-?\d{5,20}", _a or "") else None
_b = _env("BACKUP_CHAT_ID"); BACKUP_CHAT_ID = int(_b) if re.fullmatch(r"-?\d{5,20}", _b or "") else None
BACKUP_KEEP_LOCAL = 12
BACKUP_INTERVAL = int(_env("BACKUP_INTERVAL", "1800") or "1800")
MAIN_MENU_PHOTO = _env("MAIN_MENU_PHOTO", "logo.jpg")
if not TOKEN: raise RuntimeError("Не задан BOT_TOKEN")
if not re.fullmatch(r"[A-Za-z0-9_-]{16,256}", WEBHOOK_SECRET or ""): raise RuntimeError("WEBHOOK_SECRET обязателен")
if ADMIN_PIN and not re.fullmatch(r"\d{6,12}", ADMIN_PIN): raise RuntimeError("ADMIN_PIN 6–12 цифр")

SECTION_CHANNELS = {"Электроника": ["@JustTechnic", "@baraholkamskkupiproday"],
                    "Одежда": ["@JstBranded"], "Искусство": ["@JustArtsell"]}
DEFAULT_SECTION = "Электроника"
SECTION_CODES = {"electronics": "Электроника", "clothes": "Одежда", "art": "Искусство"}
SECTION_BUTTONS = [("electronics", "📱 Электроника"), ("clothes", "👕 Одежда"), ("art", "🎨 Искусство")]
CATEGORY_CODES = {
    "Электроника": [("phone","Телефон","📱 Телефон"),("tablet","Планшет","📲 Планшет"),
        ("laptop","Ноутбук","💻 Ноутбук"),("audio","Аудио","🎧 Аудио"),
        ("parts","Запчасти/лот","🧩 Запчасти/лот"),("services","Услуги","🔨 Услуги"),("other","Прочее","🧺 Прочее")],
    "Одежда": [("outer","Верхняя одежда","Верхняя одежда"),
        ("shoulder","Плечевые и поясные изделия","Плечевые и поясные изделия"),
        ("head","Головные уборы и аксессуары","Головные уборы и аксессуары"),
        ("other_c","Прочее","🧺 Прочее")],
    "Искусство": [("paint","Живопись и постеры","Живопись и постеры"),
        ("figure","Фигурки и статуэтки","Фигурки и статуэтки"),("book","Книги и документы","Книги и документы"),
        ("hand","Ручная работа","Ручная работа"),("artother","Прочее","🧺 Прочее")]}
CODE_TO_CATEGORY = {c: (s, n) for s, items in CATEGORY_CODES.items() for c, n, _ in items}
SUBCATEGORIES = {
    "Электроника": {"Аудио": ["Наушники","Колонка","Микрофон"], "Запчасти/лот": ["Запчасти","Лот"],
        "Прочее": ["Аксессуары","Приставка","Дисплей","Клавиатура","Мышка"]},
    "Одежда": {"Верхняя одежда": ["Пальто","Куртки","Плащи","Пуховики","Ветровки"],
        "Плечевые и поясные изделия": ["Футболки","Рубашки","Свитеры","Платья","Костюмы","Брюки","Юбки","Шорты"],
        "Головные уборы и аксессуары": ["Шапки","Кепки","Перчатки","Шарфы","Ремни"],
        "Прочее": ["Обувь","Сумки и рюкзаки","Аксессуары","Текстиль"]},
    "Искусство": {"Живопись и постеры": ["Картина","Постер","Гобелен"],
        "Фигурки и статуэтки": ["Статуэтка","Фигура"], "Книги и документы": ["Книга","Документ","Автограф"],
        "Прочее": ["Декор и интерьер","Коллекционное","Материалы для творчества"]}}
NO_SIZE_CATEGORIES = {"Прочее","Услуги","Запчасти/лот","Аудио"}
CLOTHES_SIZES = ["XS","S","M","L","XL","2XL","3XL","4XL","5XL"]
HASHTAG_ALIASES = {"Запчасти/лот": "ЗапчастиЛот"}
STARS_PRICE = 25; MAX_PHOTOS = 10; MAX_CAPTION = 1024; MAX_PENDING = 3; MAX_PER_DAY = 5
LIMIT_MODEL, LIMIT_SIZE, LIMIT_DESCRIPTION = 200, 30, 700
LIMIT_CITY, LIMIT_KEYWORD, MAX_SUBSCRIPTIONS = 100, 50, 20
RESTORE_MAX_FILES, RESTORE_MAX_MB = 10, 20
SUDO_TTL = 300; RESERVE_HOURS = 48
PACKAGES = {3: {"price": 60, "discount": 15}, 5: {"price": 90, "discount": 28}, 10: {"price": 150, "discount": 40}}
PACKAGES_RUB = {3: 60, 5: 90, 10: 150}
MENU_MAIN, MENU_PROFILE, MENU_LOTS = "🏡 Главное меню", "🥷🏻 Профиль", "📚 Мои лоты"
MENU_BUTTONS = {MENU_MAIN, MENU_PROFILE, MENU_LOTS}
AD_TYPE_LABELS = {"sell": "💵 Продам", "buy": "🕵🏻 Куплю", "exchange": "🔁 Обменяю"}
def ad_type_label(v): return AD_TYPE_LABELS.get(str(v or "").strip().lower(), "💵 Продам")
NO_DUP_WARN = ("⚠️ Дублировать одно и то же объявление или пересоздавать его заново НЕЛЬЗЯ.\n"
               "Можно только: продлить, снять, поднять в топ (закреп) или отредактировать.")

NEWS_CHANNEL = _env("NEWS_CHANNEL", "@JustNovelty")
NEWS_INTERVAL = int(_env("NEWS_INTERVAL", "3600") or "3600")
NEWS_PER_TOPIC = 1; NEWS_MAX_PENDING = 12; NEWS_SUMMARY_MAX = 500; NEWS_TITLE_MAX = 200
NEWS_IMG_MAX = 4*1024*1024; NEWS_HTTP_TIMEOUT = 20; NEWS_COMMON_TAG = "#Новости"
NEWS_BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
NEWS_IMG_SKIP = ("logo","icon","favicon","sprite","avatar","pixel","spacer","placeholder","gravatar","emoji","smile","1x1","blank")
NEWS_TOPICS = {
    "tech": {"name":"Техника","tag":"#Техника","icon":"📱",
        "feeds":["https://3dnews.ru/news/rss/","https://www.ixbt.com/export/news.rss","https://www.ferra.ru/export/news-rss.xml"],
        "queries":["смартфон ноутбук гаджет новинка","процессор видеокарта анонс"]},
    "fashion": {"name":"Одежда","tag":"#Одежда","icon":"👕",
        "feeds":["https://www.theblueprint.ru/feed","https://spletnik.ru/rss","https://www.fashionnetwork.com/rss/ru"],
        "queries":["мода одежда коллекция бренд","неделя моды показ дизайнеры"]},
    "art": {"name":"Искусство","tag":"#Искусство","icon":"🎨",
        "feeds":["https://artguide.com/rss","https://www.theartnewspaper.ru/rss"],
        "queries":["искусство выставка музей картина","аукцион живопись галерея"]},
    "world": {"name":"Мир","tag":"#Мир","icon":"🌍",
        "feeds":["https://naked-science.ru/feed","https://nplus1.ru/rss","https://techinsider.ru/rss/"],
        "queries":["научное открытие исследование","космос миссия телескоп","археология находка раскопки",
                   "медицина прорыв лечение","природа животные климат","спорт рекорд чемпионат"]}}
TOPIC_IMAGE_KEYWORDS = {
    "tech":["смартфон","ноутбук","компьютер клавиатура","процессор микросхема","наушники","электроника"],
    "fashion":["платье","пальто","костюм","модный показ","одежда бутик","туфли","сумка кожа"],
    "art":["картина маслом","скульптура мрамор","галерея искусств","выставка картина","музей живопись","фреска"],
    "world":["космос галактика","телескоп звезды","археология раскопки","лаборатория ученый","динозавр скелет","океан глубина"]}
NEWS_BLOCK_WORDS = ("политик","выборы","кандидат","президент","парламент","депутат","госдум","кремл","санкц",
    "война","войны","военн","боевы","обстрел","фронт","нато","теракт","переворот","митинг","протест",
    "министр","правительств","премьер","election","president","parliament","sanctions","military","missile","troops","nato","coup")
PIN_FAILS: Dict[int, list] = {}; PIN_MAX_FAILS = 3; PIN_LOCK_SECONDS = 900
TELEGRAM_NETS = (ipaddress.ip_network("149.154.160.0/20"), ipaddress.ip_network("91.108.4.0/22"))
WEBHOOK_CHECK_IP = _env("WEBHOOK_CHECK_IP", "0") == "1"
WEBHOOK_BAD_LIMIT = 30; WEBHOOK_BAN_SECONDS = 600
_webhook_bad: Dict[str, list] = {}
SUSPICIOUS: Dict[str, list] = {}; SUSPICIOUS_LIMIT = 5; SUSPICIOUS_WINDOW = 600
NEWS_NS = {"media": "http://search.yahoo.com/mrss/", "content": "http://purl.org/rss/1.0/modules/content/"}
ATOM = "{http://www.w3.org/2005/Atom}"

class RetrySession(AiohttpSession):
    async def make_request(self, bot, method, timeout=None):
        last = None
        for attempt in range(4):
            try: return await super().make_request(bot, method, timeout=timeout)
            except TelegramNetworkError as e:
                s = str(e)
                if not any(w in s for w in ("Cannot connect", "ClientConnectorError", "Server disconnected", "Connection reset")): raise
                last = e; await asyncio.sleep(1.5 * (attempt + 1))
        raise last
bot = Bot(token=TOKEN, session=RetrySession(), default=DefaultBotProperties(parse_mode="HTML", link_preview_is_disabled=True))
dp = Dispatcher(storage=MemoryStorage())

class AdForm(StatesGroup):
    choosing_section = State(); choosing_category = State(); choosing_subcategory = State()
    entering_custom_subcategory = State()
    entering_model = State(); entering_memory = State(); entering_size = State()
    entering_description = State(); entering_price = State(); entering_city = State()
    choosing_delivery = State(); uploading_photos = State(); preview = State()
    waiting_for_restore_db = State(); waiting_for_subscription_keyword = State(); searching = State()
class NewsEdit(StatesGroup):
    waiting_text = State(); waiting_photo = State()
class LogoEdit(StatesGroup):
    waiting_photo = State()
class LotEdit(StatesGroup):
    waiting_value = State()
class ReviewEdit(StatesGroup):
    waiting_text = State()

def scrub(text):
    s = str(text)
    for sec in (TOKEN, WEBHOOK_SECRET, ADMIN_PIN, BACKUP_PASSWORD):
        if sec: s = s.replace(sec, "***SECRET***")
    return re.sub(r"bot\d{6,}:[A-Za-z0-9_-]{20,}", "bot***SECRET***", s)
def log(*a): print(scrub(" ".join(str(x) for x in a)))
async def audit(text):
    if AUDIT_CHAT_ID is None: return
    try: await bot.send_message(AUDIT_CHAT_ID, scrub(text), parse_mode="HTML", disable_notification=True)
    except Exception as e: log("audit failed:", e)
PANIC = {"on": False, "since": ""}
_sudo_until: Dict[int, float] = {}
def is_sudo(uid): return time.time() < _sudo_until.get(uid, 0)
async def require_sudo(message):
    if message.from_user.id != ADMIN_ID: return False
    if not ADMIN_PIN:
        await message.answer("🔒 Задайте <code>ADMIN_PIN</code> в Render.", parse_mode="HTML"); return False
    if is_sudo(ADMIN_ID): return True
    await message.answer("🔒 Нужен <code>/sudo PIN</code>.", parse_mode="HTML"); return False
async def flag_suspicious(kind):
    now = time.time(); cnt, ts = SUSPICIOUS.get(kind, [0, now])
    if now - ts > SUSPICIOUS_WINDOW: cnt, ts = 0, now
    cnt += 1; SUSPICIOUS[kind] = [cnt, ts]
    if cnt == SUSPICIOUS_LIMIT:
        PANIC["on"] = True; PANIC["since"] = utc_now().isoformat()
        await audit(f"🚨 Авто-PANIC: {cnt} событий «{kind}»")
        try: await bot.send_message(ADMIN_ID, "🚨 Бот закрыт автоматически.\nОткрыть: /sudo PIN → /panic off")
        except Exception: pass
def _derive_key(p, s): return hashlib.pbkdf2_hmac("sha256", p.encode(), s, 200_000, 32)
def encrypt_file(src, dst, pw):
    salt, nonce = os.urandom(16), os.urandom(12)
    ct = AESGCM(_derive_key(pw, salt)).encrypt(nonce, open(src,"rb").read(), None)
    open(dst,"wb").write(b"JTB1" + salt + nonce + ct)
def decrypt_file(src, dst, pw):
    raw = open(src,"rb").read()
    if not raw.startswith(b"JTB1"): raise ValueError("не зашифрован")
    open(dst,"wb").write(AESGCM(_derive_key(pw, raw[4:20])).decrypt(raw[20:32], raw[32:], None))
async def make_snapshot():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    path = os.path.join(BACKUP_DIR, f"snapshot_{utc_now():%Y%m%d_%H%M%S}.db")
    if os.path.exists(path): os.remove(path)
    async with aiosqlite.connect(DB_PATH) as db: await db.execute(f"VACUUM INTO '{path}'")
    return path
async def send_backup_to_telegram(path, caption):
    if BACKUP_CHAT_ID is None: return False
    try:
        msg = await bot.send_document(BACKUP_CHAT_ID, FSInputFile(path), caption=caption, disable_notification=True)
        try: await bot.pin_chat_message(BACKUP_CHAT_ID, msg.message_id, disable_notification=True)
        except Exception as e: log("pin backup:", e)
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("CREATE TABLE IF NOT EXISTS backup_index(message_id INTEGER PRIMARY KEY, file_id TEXT, file_name TEXT, size_kb INTEGER, created_at TEXT)")
                await db.execute("INSERT OR REPLACE INTO backup_index (message_id, file_id, file_name, size_kb, created_at) VALUES (?,?,?,?,?)",
                                 (msg.message_id, msg.document.file_id, msg.document.file_name or os.path.basename(path),
                                  (msg.document.file_size or 0)//1024, utc_now().isoformat()))
                await db.commit()
        except Exception as e: log("backup_index:", e)
        return True
    except Exception as e: log("❌ Бэкап в канал:", e); return False
async def restore_from_telegram(local_path):
    if BACKUP_CHAT_ID is None: return False
    tmp = None
    try:
        chat = await bot.get_chat(BACKUP_CHAT_ID)
        pinned = getattr(chat, "pinned_message", None)
        doc = getattr(pinned, "document", None) if pinned else None
        if not doc: return False
        name = (doc.file_name or "").lower(); is_enc = name.endswith(".dbenc")
        if not (is_enc or name.endswith((".db",".db3",".sqlite",".sqlite3"))): return False
        os.makedirs(BACKUP_DIR, exist_ok=True)
        tmp = os.path.join(BACKUP_DIR, f"tg_{int(time.time())}" + (".dbenc" if is_enc else ".db"))
        tf = await bot.get_file(doc.file_id); await bot.download_file(tf.file_path, tmp)
        if is_enc:
            if not (CRYPTO_OK and BACKUP_PASSWORD): return False
            decrypt_file(tmp, local_path, BACKUP_PASSWORD); os.remove(tmp); tmp = None
        else: shutil.move(tmp, local_path); tmp = None
        if open(local_path,"rb").read(16) != b"SQLite format 3\x00": raise ValueError("не SQLite")
        return True
    except Exception as e:
        log("❌ Восстановление:", e)
        for p in (tmp, local_path):
            if p and os.path.exists(p):
                try: os.remove(p)
                except Exception: pass
        return False
def row_get(row, key, default=None):
    if row is None: return default
    try: v = row[key]
    except (KeyError, IndexError, TypeError): return default
    return default if v is None else v
def escape_html(t): return str(t).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;") if t else ""
def hashtag(text):
    if not text: return ""
    raw = str(text).strip()
    if raw in HASHTAG_ALIASES: return "#" + HASHTAG_ALIASES[raw]
    parts = [p for p in re.split(r"[^\w]+", raw, flags=re.UNICODE) if p]
    if not parts: return ""
    j = re.sub(r"[^0-9A-Za-zА-Яа-яЁё_]", "", "".join(p[0].upper()+p[1:] for p in parts))
    return "#" + j if j else ""
def _strip_tags(t): return re.sub(r"<[^>]*>", "", t or "")
def tg_len(t): return len((t or "").encode("utf-16-le")) // 2
def get_section(o):
    s = o.get("section") if isinstance(o, dict) else row_get(o, "section")
    return s if s in SECTION_CHANNELS else DEFAULT_SECTION
def form_label(d):
    if isinstance(d, dict): return d.get("subcategory") or d.get("category") or "—"
    return row_get(d, "subcategory") or row_get(d, "category") or "—"
def size_label(s): return {"Одежда":"📏Размер","Искусство":"📐Размер"}.get(s, "💾Память")
def section_icon(s): return {"Одежда":"👕","Искусство":"🎨"}.get(s, "📱")
def name_prompt(s): return ("Напишите модель устройства или ключевую особенность." if s=="Электроника" else "Напишите название товара или ключевую особенность.")
def desc_prompt(s, asked=True):
    if s == "Электроника": return "Теперь описание: внешний вид, состояние, комплектация, ремонты, торг." + ("\nПамять уже указана." if asked else "")
    return "Теперь описание: внешний вид, состояние, комплектация, материалы, торг.\nРазмеры уже указаны."
def delivery_prompt(s): return f"Отправите ли вы {'устройство' if s=='Электроника' else 'товар'} через транспортную компанию?"
def make_author_tag(u, f, uid):
    return f'<a href="https://t.me/{u}">@{escape_html(u)}</a>' if u else f'<a href="tg://user?id={uid}">{escape_html(f or "Продавец")}</a>'
async def get_author_tag(uid):
    try:
        c = await bot.get_chat(uid); return make_author_tag(c.username, c.first_name, uid)
    except Exception: return f'<a href="tg://user?id={uid}">Продавец</a>'
async def is_verified(uid):
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT verified FROM users WHERE user_id=?", (uid,)) as c: r = await c.fetchone()
        return bool(r[0]) if r else False
    except Exception: return False
async def is_banned(uid):
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT banned FROM users WHERE user_id=?", (uid,)) as c: r = await c.fetchone()
        return bool(r[0]) if r else False
    except Exception: return False
def fsm_for_user(uid): return FSMContext(storage=dp.storage, key=StorageKey(bot_id=bot.id, chat_id=uid, user_id=uid))
async def get_clean_text(m, limit):
    t = (m.text or "").strip()
    if not t: await m.answer("⚠️ Пустое сообщение."); return None
    if len(t) > limit: await m.answer(f"⚠️ Слишком длинно: {len(t)}/{limit}."); return None
    return t
class TextAnswer(BaseFilter):
    async def __call__(self, m):
        t = (m.text or "").strip(); return bool(t) and not t.startswith("/") and t not in MENU_BUTTONS
class NotInFormState(BaseFilter):
    async def __call__(self, m, state):
        return await state.get_state() not in (AdForm.uploading_photos.state, AdForm.waiting_for_restore_db.state,
            NewsEdit.waiting_photo.state, LogoEdit.waiting_photo.state, LotEdit.waiting_value.state,
            ReviewEdit.waiting_text.state, AdForm.entering_custom_subcategory.state)
def build_post_text(ad, status="АКТУАЛЬНО", author_tag=None, author_id=None, verified=False, max_len=MAX_CAPTION, rating_txt=""):
    model, price, city = str(row_get(ad,"model","—")), str(row_get(ad,"price","—")), str(row_get(ad,"city","—"))
    description, delivery = str(row_get(ad,"description","")), str(row_get(ad,"delivery","—"))
    size_val, subcat = row_get(ad,"memory"), row_get(ad,"subcategory")
    uid = row_get(ad, "user_id", author_id); kind = ad_type_label(row_get(ad, "ad_type"))
    tag = author_tag or (f'<a href="tg://user?id={author_id}">Продавец</a>' if author_id else escape_html(str(uid)))
    suffix = (" ✅" if status=="ПРОДАНО" else " ✅ Проверенный продавец") if verified else ""
    suffix += rating_txt
    if status == "ПРОДАНО":
        return f"❌ПРОДАНО❌\n{kind}\n📦 {escape_html(model)}\n💸 {escape_html(price)}\n🇷🇺 {escape_html(city)}\n\n🥷🏻 {tag}{suffix}"
    if status == "ЗАРЕЗЕРВИРОВАНО":
        return f"🔒ЗАРЕЗЕРВИРОВАНО🔒\n{kind}\n📦 {escape_html(model)}\n💸 {escape_html(price)}\n🇷🇺 {escape_html(city)}\n\n🥷🏻 {tag}{suffix}"
    header = "✅АКТУАЛЬНО✅"
    if bool(row_get(ad, "is_promoted", 0)): header = "🔥 ТОП\n" + header
    tags = " ".join(t for t in (hashtag(get_section(ad)), hashtag(row_get(ad,"category")), hashtag(subcat)) if t)
    head = f"{header}\n{tags}\n{hashtag(city)}\n\n{kind}\n\n📦 {model}\n\n"
    if size_val and size_val != "—": head += f"{size_label(get_section(ad))}: {size_val}\n\n"
    tail = f"\n\n🇷🇺 {city}\n💸 {price}\n🚛 {delivery}\n\n🥷🏻 "
    site = _site_base()
    link_txt = "\n🌐 Витрина объявления"
    link = f'\n🌐 <a href="{site}/lot/{row_get(ad,"id","")}">Витрина объявления</a>' if site else ""
    budget = max(0, max_len - tg_len(head) - tg_len(tail) - tg_len(_strip_tags(tag)) - tg_len(suffix) - (tg_len(link_txt) if link else 0))
    if tg_len(description) > budget: description = description[:max(0, budget-1)].rstrip() + "…"
    return escape_html(head) + escape_html(description) + escape_html(tail) + tag + suffix + link
def iter_first_posts(ad):
    raw = row_get(ad, "message_ids", "") or ""
    pairs = [p.strip() for p in raw.split(",") if p.strip()]
    if not pairs:
        ch, mid = row_get(ad, "channel"), row_get(ad, "message_id")
        if ch and mid: pairs = [f"{ch}:{mid}"]
    seen = set()
    for pair in pairs:
        if ":" not in pair: continue
        ch, mid = pair.rsplit(":", 1)
        if ch in seen: continue
        seen.add(ch)
        try: yield ch, int(mid)
        except ValueError: continue
def iter_all_posts(ad):
    for key in ("message_ids", "kb_message_ids"):
        for pair in [p.strip() for p in (row_get(ad, key, "") or "").split(",") if p.strip()]:
            if ":" not in pair: continue
            ch, mid = pair.rsplit(":", 1)
            try: yield ch, int(mid)
            except ValueError: continue
def iter_kb_posts(ad):
    for pair in [p.strip() for p in (row_get(ad, "kb_message_ids", "") or "").split(",") if p.strip()]:
        if ":" not in pair: continue
        ch, mid = pair.rsplit(":", 1)
        try: yield ch, int(mid)
        except ValueError: continue
def post_kb(lid, seller_id=None):
    rows = [[InlineKeyboardButton(text="⭐️ Сохранить", callback_data=f"save_{lid}")]]
    if BOT_USERNAME and seller_id:
        rows.append([InlineKeyboardButton(text="⭐️ Отзывы продавца", url=f"https://t.me/{BOT_USERNAME}?start=reviews_{seller_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
async def ensure_save_kb(ad):
    ph = [p for p in (row_get(ad, "photos", "") or "").split(",") if p]
    skb = post_kb(ad["id"], row_get(ad, "user_id"))
    ok = fail = 0
    if len(ph) > 1:
        kb_posts = list(iter_kb_posts(ad))
        chans = list(dict.fromkeys(ch for ch, _ in iter_first_posts(ad)))
        if not kb_posts:
            saved = []
            for ch in chans:
                try:
                    m = await bot.send_message(ch, "⭐️ Сохранить объявление в избранное:", reply_markup=skb)
                    saved.append(f"{ch}:{m.message_id}"); ok += 1
                except Exception as e: fail += 1; log(f"kb send {ch}:", e)
            if saved:
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE listings SET kb_message_ids=? WHERE id=?", (",".join(saved), ad["id"])); await db.commit()
            return ok, fail
        new_ids = []
        for ch, mid in kb_posts:
            try:
                await bot.edit_message_reply_markup(chat_id=ch, message_id=mid, reply_markup=skb); ok += 1; new_ids.append(f"{ch}:{mid}")
            except Exception as e:
                if "message is not modified" in str(e).lower(): ok += 1; new_ids.append(f"{ch}:{mid}")
                else:
                    try:
                        m = await bot.send_message(ch, "⭐️ Сохранить объявление в избранное:", reply_markup=skb)
                        new_ids.append(f"{ch}:{m.message_id}"); ok += 1
                    except Exception as e2: fail += 1; log(f"kb resend {ch}:", e2)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE listings SET kb_message_ids=? WHERE id=?", (",".join(new_ids), ad["id"])); await db.commit()
        return ok, fail
    for ch, mid in iter_first_posts(ad):
        try: await bot.edit_message_reply_markup(chat_id=ch, message_id=mid, reply_markup=skb); ok += 1
        except Exception as e:
            if "message is not modified" in str(e).lower(): ok += 1
            else: fail += 1; log(f"kb edit {ch}/{mid}:", e)
    return ok, fail
async def edit_post_caption_only_first(ad, caption, parse_mode="HTML"):
    for ch, mid in iter_first_posts(ad):
        try:
            await bot.edit_message_caption(chat_id=ch, message_id=mid, caption=caption, parse_mode=parse_mode); continue
        except Exception as e:
            if "message is not modified" in str(e).lower(): continue
        try: await bot.edit_message_text(chat_id=ch, message_id=mid, text=caption, parse_mode=parse_mode)
        except Exception as e: log(f"edit {ch}/{mid}:", e)
async def pin_first_posts(ad):
    for ch, mid in iter_first_posts(ad):
        try: await bot.pin_chat_message(chat_id=ch, message_id=mid, disable_notification=True)
        except Exception as e: log(f"pin {ch}/{mid}:", e)
async def unpin_first_posts(ad):
    for ch, mid in iter_first_posts(ad):
        try: await bot.unpin_chat_message(chat_id=ch, message_id=mid)
        except Exception: pass
async def rebuild_caption(ad, status="АКТУАЛЬНО", promoted=None, verified=None):
    d = dict(ad)
    if promoted is not None: d["is_promoted"] = 1 if promoted else 0
    uid = d["user_id"]; ver = await is_verified(uid) if verified is None else verified
    avg, cnt = await get_rating(uid)
    rt = f" ⭐️ {avg} ({cnt})" if cnt else ""
    cap = build_post_text(d, status=status, author_tag=await get_author_tag(uid), author_id=uid, verified=ver, rating_txt=rt)
    await edit_post_caption_only_first(d, cap); return cap
async def safe_edit_or_caption(m, text, kb=None):
    try:
        if getattr(m, "caption", None) is not None: await m.edit_caption(caption=text, reply_markup=kb, parse_mode="HTML")
        else: await m.edit_text(text, reply_markup=kb, parse_mode="HTML")
    except Exception:
        try: await m.answer(text, reply_markup=kb, parse_mode="HTML")
        except Exception:
            try: await m.answer(_strip_tags(text), reply_markup=kb)
            except Exception: pass
async def safe_append_and_edit(m, suffix):
    try:
        if getattr(m, "caption", None) is not None: await m.edit_caption(caption=(m.caption or "")+suffix, parse_mode="HTML")
        elif getattr(m, "text", None): await m.edit_text(m.text + suffix, parse_mode="HTML")
    except Exception: pass
async def safe_answer(cb, text=None, show_alert=False):
    try: await cb.answer(text, show_alert=show_alert)
    except Exception as e:
        m = str(e).lower()
        if not any(w in m for w in ("query is too old","timeout","query id is invalid","query_expired")): log("callback.answer:", e)
async def ensure_favorites_table():
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("""CREATE TABLE IF NOT EXISTS favorites (id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL, listing_id INTEGER NOT NULL, created_at TIMESTAMP, UNIQUE(user_id, listing_id))""")
            await db.commit()
    except Exception as e: log("ensure_favorites_table:", e)
async def init_db():
    await ensure_favorites_table()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS listings (id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, ad_type TEXT, section TEXT, category TEXT, subcategory TEXT, model TEXT,
            memory TEXT, description TEXT, price TEXT, city TEXT, delivery TEXT, photos TEXT,
            status TEXT DEFAULT 'DRAFT', created_at TIMESTAMP, expires_at TIMESTAMP, is_trial BOOLEAN DEFAULT 0,
            channel TEXT, message_id INTEGER, message_ids TEXT, kb_message_ids TEXT, charge_id TEXT,
            is_promoted INTEGER DEFAULT 0, promoted_until TIMESTAMP, seller_verified INTEGER DEFAULT 0,
            full_caption TEXT, reserved_until TIMESTAMP, used_balance INTEGER DEFAULT 0, auto_renew_count INTEGER DEFAULT 0, text_hash TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, first_seen TIMESTAMP,
            verified INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0, banned INTEGER DEFAULT 0, ban_reason TEXT,
            post_balance INTEGER DEFAULT 0, referrer_id INTEGER, auto_renew INTEGER DEFAULT 0, notify_fav INTEGER DEFAULT 1,
            show_in_top INTEGER DEFAULT 1, web_enabled INTEGER DEFAULT 0, web_consent_at TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS subscriptions (id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, keyword TEXT NOT NULL, created_at TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS payments (charge_id TEXT PRIMARY KEY, user_id INTEGER,
            payload TEXT, amount INTEGER, created_at TIMESTAMP)""")
        await db.execute("CREATE TABLE IF NOT EXISTS news_seen(guid TEXT PRIMARY KEY, topic TEXT, created_at TIMESTAMP)")
        await db.execute("""CREATE TABLE IF NOT EXISTS news_drafts (id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT,
            title TEXT, summary TEXT, url TEXT, source TEXT, image_file_id TEXT, status TEXT DEFAULT 'PENDING',
            admin_message_id INTEGER, channel_message_id INTEGER, created_at TIMESTAMP)""")
        await db.execute("CREATE TABLE IF NOT EXISTS news_photos(id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT, file_id TEXT, created_at TIMESTAMP)")
        await db.execute("CREATE TABLE IF NOT EXISTS news_settings(key TEXT PRIMARY KEY, value TEXT)")
        await db.execute("""CREATE TABLE IF NOT EXISTS deals (id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER,
            buyer_id INTEGER, seller_id INTEGER, status TEXT DEFAULT 'REQUESTED', created_at TIMESTAMP, completed_at TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER,
            author_id INTEGER, target_id INTEGER, rating INTEGER, text TEXT, status TEXT DEFAULT 'PENDING', created_at TIMESTAMP,
            UNIQUE(deal_id, author_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS price_history (id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER, old_price TEXT, new_price TEXT, created_at TIMESTAMP)""")
        await db.execute("CREATE TABLE IF NOT EXISTS listing_stats (listing_id INTEGER PRIMARY KEY, views INTEGER DEFAULT 0, impressions INTEGER DEFAULT 0)")
        await db.execute("""CREATE TABLE IF NOT EXISTS notify_log (id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, listing_id INTEGER, kind TEXT, created_at TIMESTAMP)""")
        await db.commit()
        async with db.execute("PRAGMA table_info(listings)") as cur: ex = {r[1] for r in await cur.fetchall()}
        for col, ct in {"kb_message_ids":"TEXT","used_balance":"INTEGER DEFAULT 0","auto_renew_count":"INTEGER DEFAULT 0","text_hash":"TEXT",
            "reserved_until":"TIMESTAMP","subcategory":"TEXT","message_ids":"TEXT","charge_id":"TEXT","is_promoted":"INTEGER DEFAULT 0",
            "promoted_until":"TIMESTAMP","seller_verified":"INTEGER DEFAULT 0","full_caption":"TEXT"}.items():
            if col not in ex:
                try: await db.execute(f"ALTER TABLE listings ADD COLUMN {col} {ct}"); await db.commit()
                except sqlite3.OperationalError as e: log(f"ALTER {col}:", e)
        async with db.execute("PRAGMA table_info(users)") as cur: uc = {r[1] for r in await cur.fetchall()}
        for col, ct in (("auto_renew","INTEGER DEFAULT 0"),("notify_fav","INTEGER DEFAULT 1"),("show_in_top","INTEGER DEFAULT 1"),
                        ("verified","INTEGER DEFAULT 0"),("blocked","INTEGER DEFAULT 0"),("banned","INTEGER DEFAULT 0"),
                        ("ban_reason","TEXT"),("post_balance","INTEGER DEFAULT 0"),("referrer_id","INTEGER"),
                        ("web_enabled","INTEGER DEFAULT 0"),("web_consent_at","TEXT")):
            if col not in uc:
                try: await db.execute(f"ALTER TABLE users ADD COLUMN {col} {ct}"); await db.commit()
                except sqlite3.OperationalError: pass
        await db.execute("CREATE INDEX IF NOT EXISTS idx_li ON listings(user_id,status)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_su ON subscriptions(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_fa ON favorites(user_id)")
        await db.commit()
    await init_web_db(DB_PATH)
    log("init_db finished")
async def save_listing(user_id, data, status="PENDING_MODERATION", is_trial=False):
    async with aiosqlite.connect(DB_PATH) as db:
        dur = timedelta(hours=24) if is_trial else timedelta(days=7); now = utc_now()
        cur = await db.execute("""INSERT INTO listings (user_id, ad_type, section, category, subcategory, model,
            memory, description, price, city, delivery, photos, status, created_at, expires_at, is_trial, charge_id)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user_id, data.get("ad_type"), get_section(data), data.get("category"), data.get("subcategory"),
             data.get("model"), data.get("memory"), data.get("description"), data.get("price"), data.get("city"),
             data.get("delivery"), ",".join(data.get("photos") or []), status, now.isoformat(),
             (now+dur).isoformat(), 1 if is_trial else 0, data.get("charge_id")))
        await db.commit(); return cur.lastrowid
def _norm_txt(s):
    s = (s or "").lower(); s = re.sub(r"[^0-9a-zа-яё]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()
def _norm_cmp(s):
    return re.sub(r"[^0-9a-zа-яё]+", "", (s or "").lower())
async def dup_check(data, uid, exclude_id=None):
    title = _norm_txt(data.get("model")); desc = _norm_txt(data.get("description"))
    blob = (title + " " + desc).strip(); best = (0.0, None, False, "")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT id, user_id, model, description, price, status FROM listings WHERE status IN ('PENDING_MODERATION','ACTIVE','RESERVED','SOLD')") as c:
            rows = await c.fetchall()
    for r in rows:
        if exclude_id and r["id"] == exclude_id: continue
        rt = _norm_txt(r["model"]); rd = _norm_txt(r["description"]); rb = (rt + " " + rd).strip()
        same = (r["user_id"] == uid)
        tr = difflib.SequenceMatcher(None, title, rt).ratio() if title and rt else 0.0
        br = difflib.SequenceMatcher(None, blob, rb).ratio() if blob and rb else 0.0
        dr = difflib.SequenceMatcher(None, desc, rd).ratio() if desc and rd else 0.0
        score = max(br, dr)
        if same: score = max(score, tr)
        elif tr >= 0.8 and str(r["price"]) == str(data.get("price")): score = max(score, tr)
        if score > best[0]: best = (score, r["id"], same, f"назв {int(tr*100)}% / текст {int(br*100)}%")
    score, mid, same, detail = best
    log(f"dup_check uid={uid} score={score:.2f} match={mid} same={same} {detail}")
    if score >= 0.9: return "auto", mid, score
    if score >= 0.5: return "warn", mid, score
    return "ok", mid, score
async def bump_stat(lid, field):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO listing_stats (listing_id) VALUES (?)", (lid,))
        await db.execute(f"UPDATE listing_stats SET {field}={field}+1 WHERE listing_id=?", (lid,)); await db.commit()
async def get_rating(uid):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT AVG(rating), COUNT(*) FROM reviews WHERE target_id=? AND status='APPROVED'", (uid,)) as c: r = await c.fetchone()
    return (round(r[0], 1) if r and r[0] else 0.0), (r[1] if r else 0)
# ============ ЧАСТЬ 2/7 ============
def bottom_menu():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=MENU_MAIN), KeyboardButton(text=MENU_PROFILE)],
        [KeyboardButton(text=MENU_LOTS)]], resize_keyboard=True, is_persistent=True)
def main_menu_kb():
    base = _site_base()
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Опубликовать", callback_data="publish"), InlineKeyboardButton(text="🔍 Поиск", callback_data="search_menu")],
        [InlineKeyboardButton(text="⭐️ Избранное", callback_data="favorites_menu"), InlineKeyboardButton(text="📚 Мои товары", callback_data="my_ads")],
        [InlineKeyboardButton(text="🔔 Подписки", callback_data="subs_menu"), InlineKeyboardButton(text="🥷🏻 Профиль", callback_data="profile")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help"), InlineKeyboardButton(text="🎁 Пригласить друга", callback_data="ref_menu")],
        [InlineKeyboardButton(text="🌐 Личный кабинет", url=(base + "/me") if base else "https://t.me/JustTechnic")],
        [InlineKeyboardButton(text="📱 Электроника", url="https://t.me/JustTechnic")],
        [InlineKeyboardButton(text="👕 Одежда", url="https://t.me/JstBranded")],
        [InlineKeyboardButton(text="🎨 Искусство", url="https://t.me/JustArtsell")],
        [InlineKeyboardButton(text="📰 Новости", url="https://t.me/JustNovelty")]])
def publish_type_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌱 Бесплатно", callback_data="pub_free")],
        [InlineKeyboardButton(text="💳 Платно", callback_data="pub_paid")],
        [InlineKeyboardButton(text="📦 Пакет объявлений", callback_data="pub_package")],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def package_kb():
    kb = []
    for c, i in PACKAGES.items():
        kb.append([InlineKeyboardButton(text=f"{c} постов — {i['price']}⭐️", callback_data=f"pkg_{c}"),
                   InlineKeyboardButton(text=f"{PACKAGES_RUB.get(c, i['price'])}₽", callback_data=f"pkgrub_{c}")])
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="publish")])
    kb.append([InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
def ad_type_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💵 Продажа", callback_data="adtype_sell")],
        [InlineKeyboardButton(text="🕵🏻 Покупка", callback_data="adtype_buy")],
        [InlineKeyboardButton(text="🔁 Обмен", callback_data="adtype_exchange")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="pub_free")],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def section_kb():
    kb = [[InlineKeyboardButton(text=l, callback_data=f"sec_{c}")] for c, l in SECTION_BUTTONS]
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="back_to_adtype")])
    kb.append([InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
def category_kb(s):
    kb = [[InlineKeyboardButton(text=l, callback_data=f"cat_{c}")] for c, n, l in CATEGORY_CODES.get(s, [])]
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="back_to_section")])
    kb.append([InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
def subcategory_kb(sc):
    kb = [[InlineKeyboardButton(text=n, callback_data=f"subcat_{n}")] for n in sc]
    kb.append([InlineKeyboardButton(text="🧺 Прочее — написать своё", callback_data="subcat_custom")])
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="back_to_category")])
    kb.append([InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
def size_kb():
    rows = [[InlineKeyboardButton(text=s, callback_data=f"size_{s}") for s in CLOTHES_SIZES[i:i+3]] for i in range(0, len(CLOTHES_SIZES), 3)]
    rows.append([InlineKeyboardButton(text="✍️ Другой размер", callback_data="size_other")])
    rows.append([InlineKeyboardButton(text="↩️ Назад", callback_data="back_to_model")])
    rows.append([InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
def delivery_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Отправлю", callback_data="del_yes")],
        [InlineKeyboardButton(text="❌ Не отправлю", callback_data="del_no")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="back_to_city")],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def step_kb(b):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ Назад", callback_data=b)],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def photos_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Готово!", callback_data="photos_done")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="back_to_delivery")],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def preview_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💫 Отправка на модерацию", callback_data="send_moderation")],
        [InlineKeyboardButton(text="↩️ Назад к фото", callback_data="back_to_photos")],
        [InlineKeyboardButton(text="✒️ Сбросить объявление", callback_data="reset_ad")],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def subscriptions_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить подписку", callback_data="sub_add")],
        [InlineKeyboardButton(text="📋 Мои подписки", callback_data="sub_list")],
        [InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")]])
def help_menu_kb(wb=True):
    kb = [[InlineKeyboardButton(text="📄 Правила публикации", callback_data="help_rules")],
        [InlineKeyboardButton(text="❔ Как опубликовать?", callback_data="help_howto")],
        [InlineKeyboardButton(text="⚠️ Отказ в публикации", callback_data="help_reject")],
        [InlineKeyboardButton(text="🔐 Мои данные", callback_data="help_privacy")],
        [InlineKeyboardButton(text="📚 Мои лоты", callback_data="my_ads")]]
    if wb: kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
def search_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 По названию", callback_data="search_name")],
        [InlineKeyboardButton(text="📱 По разделу", callback_data="search_section")],
        [InlineKeyboardButton(text="🌇 По городу", callback_data="search_city")],
        [InlineKeyboardButton(text="💸 По цене", callback_data="search_price")],
        [InlineKeyboardButton(text="🔥 Все актуальные", callback_data="search_all")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")]])
def favorites_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Мои избранные", callback_data="fav_list")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")]])
PROMOTE_TEXT = "🚀 Поднятие объявления в топ\nЗакрепление в канале на 7 дней + пометка 🔥 ТОП.\nВыберите способ оплаты:"
def promote_pay_kb(bal=0):
    kb = []
    if bal > 0: kb.append([InlineKeyboardButton(text=f"📦 Из баланса (1 пост, у вас {bal})", callback_data="promote_pay_balance")])
    kb.append([InlineKeyboardButton(text="25⭐️", callback_data="promote_pay_stars")])
    kb.append([InlineKeyboardButton(text="25💸", callback_data="promote_pay_donatepay")])
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="my_ads")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
SECTION_PROMPT = ("Выберите раздел:\n📱 Электроника — телефоны, планшеты, ноутбуки, аудио, запчасти, услуги\n"
    "👕 Одежда — верхняя одежда, плечевые и поясные изделия, головные уборы и аксессуары\n"
    "🎨 Искусство — живопись, фигурки, книги, ручная работа")
ELECTRONICS_PROMPT = "Выберите тип устройства:\n📱 Телефон\n📲 Планшет\n💻 Ноутбук\n🎧 Аудио\n🧩 Запчасти/лот\n🔨 Услуги\n🧺 Прочее"
PHOTOS_PROMPT = ("📸Фотографии\nПокажите фото товара. Фото обязательно! До 10 штук.\n"
    "Фото должны быть настоящими, а не из интернета.\nКак отправили всё — нажмите «✅ Готово!»")
FORM_INTRO = ("Нужно выбрать, что ты хочешь сделать с товаром.\nДалее: раздел, тип, описание, цена, город, доставка, фото.\n\n"
              + NO_DUP_WARN + "\nОтмена: /cancel")
def category_prompt(s): return ELECTRONICS_PROMPT if s == "Электроника" else f"{s}.\nВыберите категорию:"
def name_step_content(d):
    sc = d.get("subcategory")
    pre = f"{d.get('category')} → {sc}" if sc else (d.get("category") or "—")
    return f"{pre}.\n{name_prompt(get_section(d))}", step_kb("back_to_subcategory" if sc else "back_to_category")
def memory_step_content(d):
    return f"{form_label(d)}, 💾Память\nНапишите память устройства, формат ОЗУ/ПЗУ.\nБез текста Гб.", step_kb("back_to_model")
def size_step_content(d):
    lb = form_label(d)
    if get_section(d) == "Одежда": return f"{lb}, 📏Размер\nУкажите размер: XS, S, M, L, XL, 2XL и т.д.", size_kb()
    return f"{lb}, 📐Размер изделия\nУкажите размер как в примере: 12/10/11 или 12/10 см.", step_kb("back_to_model")
class PrivateOnlyMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        chat = None
        if isinstance(event, types.Message): chat = event.chat
        elif isinstance(event, types.CallbackQuery):
            chat = getattr(event.message, "chat", None)
            if chat and chat.type == "channel" and (event.data or "").startswith(("save_", "unsave_")):
                return await handler(event, data)
        if chat is not None and chat.type != ChatType.PRIVATE: return None
        return await handler(event, data)
class BanCheckMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u and u.id != ADMIN_ID and await is_banned(u.id):
            if isinstance(event, types.CallbackQuery): await safe_answer(event, "⛔ Доступ заблокирован.", show_alert=True)
            elif isinstance(event, types.Message):
                try: await event.answer("⛔ Аккаунт заблокирован.")
                except Exception: pass
            return None
        return await handler(event, data)
CALLBACK_ALLOWED_PREFIXES = ("publish","pub_free","pub_paid","pub_package","pkg_","pkgrub_","free_continue","main_menu",
    "my_ads","profile","help","favorites_menu","ref_menu","subs_menu","sub_add","sub_list","sub_del_","adtype_",
    "sec_","cat_","subcat_","size_","del_","back_to_","photos_done","reset_ad","send_moderation","approve_",
    "reject_","lot_","remove_","renew_","reserve_","unreserve_","confirm_sold_","promote_","pay_","donatepay_done",
    "verify_","dp_","forget_","restore_","news_","nph_","nphdel_","search_","srchsec_","fav_","save_","unsave_",
    "editlot_","editf_","lotstats_","tg_autorenew","tg_notifyfav","ref_top",
    "dealreq_","dealacc_","dealdec_","dealdone_","dealconf_","dealfail_","review_","reviewrate_","rev_ok_","rev_no_",
    "relist_","reliststars_","relistdp_","relistbal_","modedit_","reviews_","web_","seo_")
class CallbackGuardMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        if isinstance(event, types.CallbackQuery):
            p = event.data or ""
            if not p or len(p) > 64 or not p.startswith(CALLBACK_ALLOWED_PREFIXES):
                log("callback отброшен:", p[:40]); await safe_answer(event); return None
        return await handler(event, data)
class PanicMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        if PANIC["on"]:
            u = getattr(event, "from_user", None)
            if u and u.id == ADMIN_ID: return await handler(event, data)
            if isinstance(event, types.CallbackQuery): await safe_answer(event, "🛠 Технические работы.", show_alert=True)
            elif isinstance(event, types.Message):
                try: await event.answer("🛠 Бот на обслуживании.")
                except Exception: pass
            return None
        return await handler(event, data)
class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, rate=0.7, burst=6): self.rate, self.burst = rate, burst; self.buckets = {}
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u and u.id != ADMIN_ID:
            now = time.time(); tok, ts = self.buckets.get(u.id, [self.burst, now])
            tok = min(self.burst, tok + (now-ts)*self.rate)
            if tok < 1:
                self.buckets[u.id] = [tok, now]
                if isinstance(event, types.CallbackQuery): await safe_answer(event)
                return None
            self.buckets[u.id] = [tok-1, now]
            if len(self.buckets) > 5000: self.buckets = {k: v for k, v in self.buckets.items() if now-v[1] < 300}
        return await handler(event, data)
class AntiSpamMiddleware(BaseMiddleware):
    def __init__(self, cooldown=2.0): self.cooldown = cooldown; self.last = {}
    async def __call__(self, handler, event, data):
        if isinstance(event, types.CallbackQuery) and event.from_user:
            if event.from_user.id == ADMIN_ID: return await handler(event, data)
            k = (event.from_user.id, event.data); now = time.time()
            if now - self.last.get(k, 0) < self.cooldown: await safe_answer(event); return None
            self.last[k] = now
            if len(self.last) > 1000: self.last = {k: v for k, v in self.last.items() if now-v > 60}
        return await handler(event, data)
class AdminErrorMiddleware(BaseMiddleware):
    def __init__(self): self._ls = {}
    async def __call__(self, handler, event, data):
        try: return await handler(event, data)
        except Exception as e:
            m = str(e).lower()
            if any(w in m for w in ("query is too old","query id is invalid","query_expired")):
                log("stale callback:", e); return
            tb = scrub(traceback.format_exc())[-1500:]; key = f"{type(e).__name__}:{str(e)[:120]}"; now = time.time()
            if now - self._ls.get(key, 0) > 60:
                self._ls[key] = now
                uid = getattr(getattr(event, "from_user", None), "id", "—")
                try: await bot.send_message(ADMIN_ID, f"⚠️ Ошибка\nUser: <code>{uid}</code>\n<code>{escape_html(scrub(e))}</code>\n<pre>{escape_html(tb)}</pre>", parse_mode="HTML")
                except Exception: pass
            log("handler error:", e); raise
@dp.message(Command("sudo"))
async def cmd_sudo(m):
    if m.from_user.id != ADMIN_ID: return
    parts = (m.text or "").split(maxsplit=1)
    try: await m.delete()
    except Exception: pass
    if not ADMIN_PIN: await m.answer("🔒 ADMIN_PIN не задан."); return
    now = time.time(); fails, last = PIN_FAILS.get(ADMIN_ID, [0, 0.0])
    if fails >= PIN_MAX_FAILS and now-last < PIN_LOCK_SECONDS:
        await m.answer(f"⛔ Много попыток. Через {(PIN_LOCK_SECONDS-(now-last))//60+1} мин."); return
    if len(parts) < 2 or not hmac.compare_digest(parts[1].strip(), ADMIN_PIN):
        fails = fails+1 if now-last < PIN_LOCK_SECONDS else 1; PIN_FAILS[ADMIN_ID] = [fails, now]
        await audit(f"🚫 Неверный PIN ({fails}/{PIN_MAX_FAILS})")
        if fails >= PIN_MAX_FAILS: await m.answer(f"⛔ PIN заблокирован на {PIN_LOCK_SECONDS//60} мин.")
        else: await m.answer(f"❌ Неверный PIN. Осталось: {PIN_MAX_FAILS-fails}")
        return
    PIN_FAILS.pop(ADMIN_ID, None); _sudo_until[ADMIN_ID] = time.time()+SUDO_TTL
    await audit("🔓 Режим подтверждения на 5 минут")
    await m.answer(f"🔓 Подтверждение активно {SUDO_TTL//60} минут.")
@dp.message(Command("panic"))
async def cmd_panic(m):
    if not await require_sudo(m): return
    a = (m.text or "").split(maxsplit=1); mode = a[1].strip().lower() if len(a) > 1 else ""
    if mode not in ("on","off"):
        await m.answer(f"/panic on или /panic off.\nСейчас: {'🔴 ВКЛ' if PANIC['on'] else '🟢 выкл'}"); return
    PANIC["on"] = mode == "on"; PANIC["since"] = utc_now().isoformat() if PANIC["on"] else ""
    await audit(f"🚨 Panic: {mode.upper()}")
    await m.answer("🔴 Бот закрыт." if PANIC["on"] else "🟢 Бот работает.")
@dp.message(Command("security"))
async def cmd_security(m):
    if m.from_user.id != ADMIN_ID: return
    fails, _ = PIN_FAILS.get(ADMIN_ID, [0, 0])
    await m.answer(f"🔐 Защита\nСекрет ✅\nPIN: {'✅' if ADMIN_PIN else '❌'} ({fails}/{PIN_MAX_FAILS})\n"
        f"/sudo: {'🔓' if is_sudo(ADMIN_ID) else '🔒'}\nPanic: {'🔴' if PANIC['on'] else '🟢'}\n"
        f"Аудит: {'✅' if AUDIT_CHAT_ID else '❌'}\nШифр: {'✅' if (BACKUP_PASSWORD and CRYPTO_OK) else '❌'}\nХранилище: {'✅' if BACKUP_CHAT_ID else '❌'}")
@dp.message(Command("site"))
async def cmd_site(m):
    uid = m.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT web_enabled FROM users WHERE user_id=?", (uid,)) as c: r = await c.fetchone()
    on = bool(r and r[0])
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="🚫 Запретить вход" if on else "✅ Разрешить вход", callback_data="web_off" if on else "web_on")]])
    base = _site_base()
    await m.answer(("🌐 Вход на сайт: разрешён\n\n" if on else "🌐 Вход на сайт: запрещён\n\n")
                   + (f"Кабинет: {base}/me\nВход: {base}/login" if base else "SITE_URL не задан"), reply_markup=kb)
@dp.message(Command("chatid"))
async def cmd_chatid(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split(maxsplit=1)
    if len(p) > 1:
        try:
            c = await bot.get_chat(p[1].strip())
            await m.answer(f"{escape_html(c.title or '')}\nid: <code>{c.id}</code>\nтип: {c.type}")
        except Exception as e: await m.answer(f"❌ {escape_html(scrub(e))}")
        return
    src = m.reply_to_message or m
    o = getattr(src, "forward_origin", None)
    f = getattr(o, "chat", None) or getattr(src, "forward_from_chat", None)
    if f: await m.answer(f"{escape_html(f.title or '')}\nid: <code>{f.id}</code>"); return
    await m.answer("/chatid @username — или перешлите пост и ответьте /chatid")
@dp.message(Command("backup_status"))
async def cmd_backup_status(m):
    if m.from_user.id != ADMIN_ID: return
    if BACKUP_CHAT_ID is None: await m.answer("❌ Хранилище не настроено."); return
    try:
        c = await bot.get_chat(BACKUP_CHAT_ID); pin = getattr(c, "pinned_message", None)
        doc = getattr(pin, "document", None) if pin else None
        info = f"Канал: {escape_html(c.title or '—')}\nID: <code>{c.id}</code>\n"
        info += (f"\n📌 Бэкап: {escape_html(doc.file_name or '—')}, {(doc.file_size or 0)//1024} КБ\n✅ готово" if doc else "\n⚠️ Закрепа нет. /sudo → /backup")
        await m.answer(info)
    except Exception as e: await m.answer(f"❌ {escape_html(scrub(e))}")
@dp.message(Command("ref"))
async def cmd_ref(m):
    uid = m.from_user.id; me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref{uid}"
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users WHERE referrer_id=?", (uid,)) as c: inv = (await c.fetchone())[0]
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (uid,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    await m.answer(f"🎁 Реферальная программа\nСсылка: <code>{link}</code>\n👥 {inv}\n📦 {bal}\nЗа друга +1 пост.")
@dp.callback_query(F.data == "ref_menu")
async def cb_ref_menu(cb):
    uid = cb.from_user.id; me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref{uid}"
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users WHERE referrer_id=?", (uid,)) as c: inv = (await c.fetchone())[0]
    await safe_answer(cb)
    try: await bot.send_message(uid, f"🎁 Пригласите друга!\n<code>{link}</code>\n👥 {inv}\nЗа друга +1 пост.")
    except Exception as e: log("ref_menu:", e)
@dp.message(F.photo, F.chat.type == ChatType.PRIVATE, NotInFormState())
async def show_file_id(m):
    if m.from_user.id != ADMIN_ID: return
    await m.answer(f"📷 File ID:\n<code>{m.photo[-1].file_id}</code>\nВ Render: MAIN_MENU_PHOTO")
@dp.message(Command("start"))
async def cmd_start(m, state):
    await state.clear()
    a0 = (m.text or "").split(maxsplit=1)
    if len(a0) > 1 and a0[1].startswith("reviews_"):
        try:
            tid = int(a0[1].split("_")[1]); await show_reviews(m, tid); return
        except (IndexError, ValueError): pass
    if len(a0) > 1 and a0[1] == "web_login":
        uid = m.from_user.id
        token = secrets.token_urlsafe(32)
        expires = (utc_now() + timedelta(minutes=10)).isoformat()
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,1)", (uid, utc_now().isoformat()))
            await db.execute("UPDATE users SET web_enabled=1, web_consent_at=? WHERE user_id=?", (utc_now().isoformat(), uid))
            await db.execute("INSERT OR REPLACE INTO web_pending (token, user_id, status, created_at, expires_at) VALUES (?,?,'ALLOWED',?,?)",
                             (token, uid, utc_now().isoformat(), expires))
            await db.commit()
        link = f"{_site_base()}/webenter/{token}"
        await m.answer("🌐 Вход на сайт JustTrade\n\nПодтвердите, что это вы — нажмите кнопку ниже.\n"
                       "Ссылка одноразовая, действует 10 минут.\nПосле входа сайт запомнит вас на 30 дней.",
                       reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                           [InlineKeyboardButton(text="✅ Это я — войти на сайт", url=link)]]))
        return
    if len(a0) > 1 and a0[1].startswith("web_"):
        tok = a0[1][4:]
        await m.answer("🌐 Регистрация на сайте JustTrade\n\nКто-то (возможно, вы) пытается войти на витрину через этот аккаунт.\nРазрешить привязку и вход?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Разрешить вход на сайт", callback_data=f"web_allow_{tok}")],
                [InlineKeyboardButton(text="❌ Запретить", callback_data=f"web_deny_{tok}")]]))
        return
    if len(a0) > 1 and a0[1] == "pkg":
        await m.answer("📦 Пакеты объявлений\nОплата — только в Telegram.", reply_markup=package_kb()); return
    if len(a0) > 1 and a0[1] == "verify":
        await state.update_data(paid_context="verify", donatepay_pending=False)
        await m.answer("🛡 Верификация\nОплата — только в Telegram.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="25⭐️", callback_data="verify_stars")], [InlineKeyboardButton(text="25💸", callback_data="verify_donatepay")]])); return
    if len(a0) > 1 and a0[1].startswith("pay_"):
        try:
            did = int(a0[1][4:])
            await state.update_data(paid_context="new", site_draft=did, moderation_sent=False, donatepay_pending=False)
            await m.answer("💳 Черновик с сайта загружен.\n" + NO_DUP_WARN + "\nОплата — только в Telegram:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="25⭐️", callback_data="pay_stars")], [InlineKeyboardButton(text="25💸", callback_data="pay_donatepay")]]))
            return
        except (IndexError, ValueError): pass
    if len(a0) > 1 and a0[1].startswith("promote_") and a0[1][8:].isdigit():
        plid = int(a0[1][8:])
        await state.update_data(promote_lot_id=plid, paid_context="promote", donatepay_pending=False)
        await m.answer(PROMOTE_TEXT, reply_markup=promote_pay_kb()); return
    if len(a0) > 1 and a0[1].startswith("renew_") and a0[1][6:].isdigit():
        rl = int(a0[1][6:])
        await state.update_data(paid_context="renew", renew_lot_id=rl, donatepay_pending=False)
        await m.answer("💸 Продление на 7 дней\nОплата — только в Telegram:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="25⭐️", callback_data="pay_stars")], [InlineKeyboardButton(text="25💸", callback_data="pay_donatepay")],
            [InlineKeyboardButton(text="📦 Пакет", callback_data="pub_package")]])); return
    if len(a0) > 1 and a0[1].startswith("relist_") and a0[1][7:].isdigit():
        rl = int(a0[1][7:])
        await state.update_data(paid_context="relist", relist_lot_id=rl, donatepay_pending=False)
        await m.answer("🔄 Перевыставка на 7 дней\n" + NO_DUP_WARN + "\nОплата — только в Telegram:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="25⭐️", callback_data=f"reliststars_{rl}")], [InlineKeyboardButton(text="25₽", callback_data=f"relistdp_{rl}")]])); return
    ref = None
    if len(a0) > 1 and a0[1].startswith("ref"):
        try: ref = int(a0[1][3:])
        except (IndexError, ValueError): pass
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (m.from_user.id, utc_now().isoformat()))
        await db.execute("UPDATE users SET blocked=0 WHERE user_id=?", (m.from_user.id,))
        if ref and ref != m.from_user.id:
            async with db.execute("SELECT referrer_id FROM users WHERE user_id=?", (m.from_user.id,)) as c: ex = await c.fetchone()
            if not ex or ex[0] is None:
                await db.execute("UPDATE users SET referrer_id=? WHERE user_id=?", (ref, m.from_user.id))
                await db.execute("UPDATE users SET post_balance=post_balance+1 WHERE user_id=?", (ref,))
                await db.commit()
                try: await bot.send_message(ref, "🎉 Вы пригласили друга! +1 пост.\n/ref")
                except Exception: pass
        await db.commit()
    await m.answer("Добро пожаловать в JustTrade!", reply_markup=bottom_menu())
    await show_main_menu(m)
async def show_main_menu(m, user_id=None, first_name=None):
    uid = user_id or m.from_user.id; name = first_name or m.from_user.first_name or "друг"
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND status='ACTIVE'", (uid,)) as c: cnt = (await c.fetchone())[0]
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (uid,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    bt = f"\n📦 Баланс постов: {bal}" if bal > 0 else ""
    text = f"Добрый день, {name}!\nJustTrade — электроника, одежда и искусство;)\nВаши объявления: {cnt}{bt}"
    sent = False
    if os.path.exists(MAIN_MENU_PHOTO):
        try: await m.answer_photo(photo=FSInputFile(MAIN_MENU_PHOTO), caption=text, reply_markup=main_menu_kb()); sent = True
        except Exception as e: log("menu file photo:", e)
    elif MAIN_MENU_PHOTO and MAIN_MENU_PHOTO != "logo.jpg" and len(MAIN_MENU_PHOTO) > 20:
        try: await m.answer_photo(photo=MAIN_MENU_PHOTO, caption=text, reply_markup=main_menu_kb()); sent = True
        except Exception as e: log("menu file_id photo:", e)
    if not sent:
        try: await m.answer(text, reply_markup=main_menu_kb())
        except Exception: await bot.send_message(uid, text, reply_markup=main_menu_kb())
@dp.message(Command("cancel"))
async def cancel(m, state):
    await state.clear(); await m.answer("Действие отменено.", reply_markup=bottom_menu()); await show_main_menu(m)
@dp.message(Command("menu"))
async def cmd_menu(m, state):
    await state.clear(); await show_main_menu(m)
@dp.message(Command("profile"))
async def cmd_profile(m): await _send_profile(m, m.from_user)
@dp.message(Command("my_lots"))
async def cmd_my_lots(m): await _send_my_ads(m, m.from_user.id)
@dp.message(Command("subs"))
async def cmd_subs(m): await m.answer("🔔 Подписки", reply_markup=subscriptions_menu_kb())
@dp.message(Command("help"))
async def cmd_help(m): await m.answer("❓ Помощь", reply_markup=help_menu_kb(False))
@dp.message(F.text == MENU_MAIN)
async def go_main(m, state): await state.clear(); await show_main_menu(m)
@dp.message(F.text == MENU_PROFILE)
async def prof_msg(m, state): await state.clear(); await _send_profile(m, m.from_user)
@dp.message(F.text == MENU_LOTS)
async def lots_msg(m, state): await state.clear(); await _send_my_ads(m, m.from_user.id)
@dp.callback_query(F.data == "main_menu")
async def cb_main(cb, state):
    await state.clear()
    try: await cb.message.delete()
    except Exception: pass
    await show_main_menu(cb.message, cb.from_user.id, cb.from_user.first_name); await safe_answer(cb)
async def build_profile_text(uid, first_name, username):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT first_seen, verified, post_balance, web_enabled FROM users WHERE user_id=?", (uid,)) as c: u = await c.fetchone()
        fs = (row_get(u, "first_seen", "") or "")[:10] or "—"; ver = row_get(u, "verified", 0); bal = row_get(u, "post_balance", 0)
        async with db.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND status='ACTIVE'", (uid,)) as c: act = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND status='SOLD'", (uid,)) as c: sold = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM listings WHERE user_id=?", (uid,)) as c: tot = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM users WHERE referrer_id=?", (uid,)) as c: inv = (await c.fetchone())[0]
        async with db.execute("SELECT model, section, channel, message_id FROM listings WHERE user_id=? AND status IN ('ACTIVE','RESERVED') ORDER BY id DESC LIMIT 30", (uid,)) as c: ads = await c.fetchall()
        await ensure_favorites_table()
        async with db.execute("SELECT COUNT(*) FROM favorites WHERE user_id=?", (uid,)) as c: fav = (await c.fetchone())[0]
    lines = ""
    for ad in ads:
        nm = escape_html(row_get(ad, "model", "—")); ch, mid = row_get(ad, "channel"), row_get(ad, "message_id")
        lines += (f'{section_icon(get_section(ad))} <a href="https://t.me/{str(ch).lstrip("@")}/{mid}">{nm}</a>\n' if ch and mid else f"{section_icon(get_section(ad))} {nm}\n")
    bt = f"\n📦 Баланс: {bal}" if bal > 0 else ""; ft = f"\n⭐️ В избранном: {fav}" if fav > 0 else ""
    rt = f"\n🎁 Приглашено: {inv}" if inv > 0 else ""
    wt = f"\n🌐 Вход на сайт: {'разрешён' if row_get(u,'web_enabled',0) else 'запрещён'} (/site)"
    return (f"👤 {escape_html(first_name)}{' ✅' if ver else ''}\nПрофиль создан {fs}\n"
            f"Объявления: {act} актуально | Продано: {sold} | Всего: {tot}\n"
            f"Телеграмм: {f'@{username}' if username else 'нет'}{bt}{ft}{rt}{wt}\nСейчас в каналах:\n{lines or 'нет активных'}")
async def _send_profile(tm, user):
    text = await build_profile_text(user.id, user.first_name, user.username)
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT auto_renew, notify_fav FROM users WHERE user_id=?", (user.id,)) as c: fl = await c.fetchone()
    ar = fl[0] if fl else 0; nf = fl[1] if fl else 1
    avg, n = await get_rating(user.id)
    if n: text = f"⭐️ Рейтинг: {avg} ({n} отзывов)\n" + text
    base = _site_base()
    rows = [
        [InlineKeyboardButton(text="✅ Опубликовать", callback_data="publish"), InlineKeyboardButton(text="📚 Мои лоты", callback_data="my_ads")],
        [InlineKeyboardButton(text="⭐️ Избранное", callback_data="favorites_menu"), InlineKeyboardButton(text="🎁 Пригласить друга", callback_data="ref_menu")],
        [InlineKeyboardButton(text="🛡 Верификация (25⭐️)", callback_data="verify_start"), InlineKeyboardButton(text="🗑 Удалить данные", callback_data="forget_ask")],
        [InlineKeyboardButton(text=f"🔁 Автопродление: {'вкл' if ar else 'выкл'}", callback_data="tg_autorenew"),
         InlineKeyboardButton(text=f"🔔 Уведомления: {'вкл' if nf else 'выкл'}", callback_data="tg_notifyfav")],
        [InlineKeyboardButton(text="⭐️ Мои отзывы", callback_data=f"reviews_{user.id}"),
         InlineKeyboardButton(text="🏆 Топ пригласивших", callback_data="ref_top")]]
    if base: rows.append([InlineKeyboardButton(text="🌐 Личный кабинет", url=base + "/me")])
    rows.append([InlineKeyboardButton(text="🏡 В главное меню", callback_data="main_menu")])
    await tm.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows), parse_mode="HTML")
@dp.callback_query(F.data == "profile")
async def cb_profile(cb): await _send_profile(cb.message, cb.from_user); await safe_answer(cb)
async def _send_my_ads(tm, uid):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE user_id=? AND status IN ('ACTIVE','RESERVED','SOLD') ORDER BY id DESC LIMIT 20", (uid,)) as c: ads = await c.fetchall()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (uid,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    bt = f"\n📦 Баланс: {bal}" if bal > 0 else ""
    if not ads:
        await tm.answer(f"Нет объявлений.{bt}", reply_markup=main_menu_kb()); return
    lines = [f"{'🔒' if row_get(a,'status')=='RESERVED' else ('❌' if row_get(a,'status')=='SOLD' else '')}{section_icon(get_section(a))} {row_get(a,'model','—')} — {row_get(a,'price','—')} руб." for a in ads]
    kb = []
    for ad in ads:
        mk = "🔒" if row_get(ad, "status") == "RESERVED" else ""
        kb.append([InlineKeyboardButton(text=f"{mk}{row_get(ad,'model','—')} ({row_get(ad,'price','—')} руб.)", callback_data=f"lot_{ad['id']}")])
        if row_get(ad, "status") == "SOLD":
            kb.append([InlineKeyboardButton(text=f"🔄 Перевыставить #{ad['id']}", callback_data=f"relist_{ad['id']}")])
        elif not bool(row_get(ad, "is_promoted", 0)):
            kb.append([InlineKeyboardButton(text=f"🚀 Топ #{ad['id']}", callback_data=f"promote_lot_{ad['id']}")])
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")])
    await tm.answer(f"📃 Мои объявления ({len(ads)})\n" + "\n".join(lines) + bt + "\n\n" + NO_DUP_WARN + "\nНажмите на объявление:",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
@dp.callback_query(F.data == "my_ads")
async def cb_my_ads(cb): await _send_my_ads(cb.message, cb.from_user.id); await safe_answer(cb)
@dp.callback_query(F.data == "search_menu")
async def cb_search_menu(cb, state):
    await state.clear(); await safe_answer(cb)
    try: await cb.message.answer("🔍 Поиск объявлений", reply_markup=search_menu_kb())
    except Exception: await bot.send_message(cb.from_user.id, "🔍 Поиск", reply_markup=search_menu_kb())
@dp.callback_query(F.data == "search_name")
async def cb_search_name(cb, state):
    await state.set_state(AdForm.searching); await state.update_data(search_type="name")
    await safe_edit_or_caption(cb.message, "🔍 Введите название товара:", step_kb("search_menu")); await safe_answer(cb)
@dp.callback_query(F.data == "search_section")
async def cb_search_section(cb, state):
    await state.set_state(AdForm.searching); await state.update_data(search_type="section")
    kb = [[InlineKeyboardButton(text=l, callback_data=f"srchsec_{c}")] for c, l in SECTION_BUTTONS]
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="search_menu")])
    await safe_edit_or_caption(cb.message, "📱 Выберите раздел:", InlineKeyboardMarkup(inline_keyboard=kb)); await safe_answer(cb)
@dp.callback_query(F.data.startswith("srchsec_"), AdForm.searching)
async def cb_srchsec(cb, state):
    s = SECTION_CODES.get(cb.data.split("_", 1)[1])
    if not s: await safe_answer(cb, "Некорректно.", show_alert=True); return
    await _run_search(cb.message, "section", s); await state.clear(); await safe_answer(cb)
@dp.callback_query(F.data == "search_city")
async def cb_search_city(cb, state):
    await state.set_state(AdForm.searching); await state.update_data(search_type="city")
    await safe_edit_or_caption(cb.message, "🌇 Введите город:", step_kb("search_menu")); await safe_answer(cb)
@dp.callback_query(F.data == "search_price")
async def cb_search_price(cb, state):
    await state.set_state(AdForm.searching); await state.update_data(search_type="price")
    await safe_edit_or_caption(cb.message, "💸 Максимальная цена:", step_kb("search_menu")); await safe_answer(cb)
@dp.callback_query(F.data == "search_all")
async def cb_search_all(cb, state):
    await state.clear(); await _run_search(cb.message, "all", None); await safe_answer(cb)
@dp.message(AdForm.searching, TextAnswer())
async def process_search(m, state):
    st = (await state.get_data()).get("search_type"); v = (m.text or "").strip()
    if not v: await m.answer("⚠️ Пусто."); return
    await state.clear(); await _run_search(m, st, v)
async def _run_search(tm, st, v):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if st == "name":
            sql, params, title = "SELECT * FROM listings WHERE status='ACTIVE' AND LOWER(model) LIKE ? ORDER BY created_at DESC LIMIT 10", (f"%{v.lower()}%",), f"🔍 «{escape_html(v)}»"
        elif st == "section":
            sql, params, title = "SELECT * FROM listings WHERE status='ACTIVE' AND section=? ORDER BY created_at DESC LIMIT 10", (v,), f"📱 {escape_html(v)}"
        elif st == "city":
            sql, params, title = "SELECT * FROM listings WHERE status='ACTIVE' AND LOWER(city) LIKE ? ORDER BY created_at DESC LIMIT 10", (f"%{v.lower()}%",), f"🌇 {escape_html(v)}"
        elif st == "price":
            try: mp = int(str(v).replace(" ", "").replace(",", ""))
            except ValueError: await tm.answer("❌ Цену цифрами."); return
            sql, params, title = "SELECT * FROM listings WHERE status='ACTIVE' AND CAST(REPLACE(price,' ','') AS INTEGER)<=? ORDER BY created_at DESC LIMIT 10", (mp,), f"💸 До {mp} руб."
        else:
            sql, params, title = "SELECT * FROM listings WHERE status='ACTIVE' ORDER BY created_at DESC LIMIT 10", (), "🔥 Все актуальные"
        async with db.execute(sql, params) as c: ads = await c.fetchall()
    for a in ads: await bump_stat(a["id"], "impressions")
    if not ads: await tm.answer(f"{title}\nНичего не найдено.", reply_markup=main_menu_kb()); return
    lines = [f"{section_icon(get_section(a))} {escape_html(row_get(a,'model','—'))} — {escape_html(row_get(a,'price','—'))} руб. — 🇷🇺 {escape_html(row_get(a,'city','—'))}" for a in ads]
    kb = [[InlineKeyboardButton(text=f"{row_get(a,'model','—')[:30]} ({row_get(a,'price','—')} руб.)", callback_data=f"lot_{a['id']}")] for a in ads]
    kb.append([InlineKeyboardButton(text="🔍 Новый поиск", callback_data="search_menu")])
    kb.append([InlineKeyboardButton(text="🏡 В меню", callback_data="main_menu")])
    await tm.answer(f"{title}\nНайдено: {len(ads)}\n" + "\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")
@dp.callback_query(F.data == "favorites_menu")
async def cb_fav_menu(cb, state):
    await state.clear(); await ensure_favorites_table(); await safe_answer(cb)
    try: await bot.send_message(cb.from_user.id, "⭐️ Избранное", reply_markup=favorites_menu_kb())
    except Exception as e: log("favorites_menu:", e)
@dp.callback_query(F.data == "fav_list")
async def cb_fav_list(cb):
    await ensure_favorites_table(); uid = cb.from_user.id; await safe_answer(cb)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT f.listing_id, l.model, l.price, l.section, l.status, l.channel, l.message_id FROM favorites f JOIN listings l ON f.listing_id=l.id WHERE f.user_id=? ORDER BY f.created_at DESC LIMIT 30", (uid,)) as c: favs = await c.fetchall()
    if not favs:
        try: await bot.send_message(uid, "⭐️ Пока пусто.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔍 Поиск", callback_data="search_menu")], [InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")]]))
        except Exception as e: log("fav_list empty:", e)
        return
    lines, kb = [], []
    for f in favs:
        st = row_get(f, "status"); mk = "✅" if st == "ACTIVE" else ("🔒" if st == "RESERVED" else "❌")
        nm = escape_html(row_get(f, "model", "—")); ch, mid = row_get(f, "channel"), row_get(f, "message_id")
        if ch and mid: lines.append(f"{mk} {section_icon(get_section(f))} <a href=\"https://t.me/{str(ch).lstrip('@')}/{mid}\">{nm}</a> — {escape_html(row_get(f,'price','—'))} руб.")
        else: lines.append(f"{mk} {section_icon(get_section(f))} {nm} — {escape_html(row_get(f,'price','—'))} руб.")
        kb.append([InlineKeyboardButton(text=f"🗑 {nm[:25]}", callback_data=f"unsave_{f['listing_id']}")])
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")])
    try: await bot.send_message(uid, f"⭐️ Избранное ({len(favs)})\n✅ актуально | 🔒 резерв | ❌ снято\n" + "\n".join(lines) + "\nУдалить:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")
    except Exception as e: log("fav_list:", e)
@dp.callback_query(F.data.startswith("save_"))
async def cb_save(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    uid = cb.from_user.id; await ensure_favorites_table()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT id FROM listings WHERE id=?", (lid,)) as c:
            if not await c.fetchone(): await safe_answer(cb, "Не найдено.", show_alert=True); return
        async with db.execute("SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?", (uid, lid)) as c:
            if await c.fetchone(): await safe_answer(cb, "Уже в избранном ⭐️"); return
        await db.execute("INSERT INTO favorites (user_id, listing_id, created_at) VALUES (?,?,?)", (uid, lid, utc_now().isoformat()))
        await db.commit()
    await safe_answer(cb, "⭐️ Добавлено в избранное", show_alert=True)
@dp.callback_query(F.data.startswith("unsave_"))
async def cb_unsave(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM favorites WHERE user_id=? AND listing_id=?", (cb.from_user.id, lid)); await db.commit()
    await safe_answer(cb, "Удалено"); await cb_fav_list(cb)
# ============ ЧАСТЬ 3/7 ============
def _photo_media(ph, site_bytes, i):
    if site_bytes and i < len(site_bytes):
        return BufferedInputFile(site_bytes[i][0], filename=f"p{i}.jpg")
    if i < len(ph):
        return ph[i]
    return None
@dp.callback_query(F.data == "publish")
async def cb_publish(cb):
    await safe_edit_or_caption(cb.message, "Способ публикации\n\n" + NO_DUP_WARN, publish_type_kb()); await safe_answer(cb)
@dp.callback_query(F.data == "pub_package")
async def cb_pub_package(cb):
    await safe_edit_or_caption(cb.message, "📦 Пакеты\n• 3 за 60⭐️/60₽\n• 5 за 90⭐️/90₽\n• 10 за 150⭐️/150₽", package_kb()); await safe_answer(cb)
@dp.callback_query(F.data.startswith("pkg_"))
async def cb_pkg(cb):
    try: c = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    if c not in PACKAGES: await safe_answer(cb, "Некорректный пакет.", show_alert=True); return
    await bot.send_invoice(chat_id=cb.from_user.id, title=f"Пакет {c} объявлений", description=f"{c} публикаций на 7 дней",
        payload=f"pkg_{c}_{cb.from_user.id}", currency="XTR", prices=[LabeledPrice(label="XTR", amount=PACKAGES[c]["price"])], provider_token="")
    await safe_answer(cb)
@dp.callback_query(F.data.startswith("pkgrub_"))
async def cb_pkgrub(cb, state):
    try: c = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    if c not in PACKAGES_RUB: await safe_answer(cb, "Некорректный пакет.", show_alert=True); return
    await state.update_data(paid_context="pkg", pkg_count=c, donatepay_pending=False)
    await safe_edit_or_caption(cb.message, f"📦 Пакет {c} постов — {PACKAGES_RUB[c]}₽\nОплатите и нажмите «✅ Готово».",
        InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💸 Оплата", url=DONATEPAY_PAGE_URL)],
        [InlineKeyboardButton(text="✅ Готово", callback_data="donatepay_done")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="pub_package")]]))
    await safe_answer(cb)
@dp.callback_query(F.data == "pub_free")
async def cb_pub_free(cb, state):
    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    ex = f"\n\n📦 Баланс: {bal} постов. Объявление будет на 7 дней из пакета." if bal > 0 else ""
    await safe_edit_or_caption(cb.message, "Бесплатно на 24 часа. Продление — 25⭐️." + ex + "\n\n" + NO_DUP_WARN,
        InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Продолжить", callback_data="free_continue")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="publish")], [InlineKeyboardButton(text="🏡 В меню", callback_data="main_menu")]]))
    await safe_answer(cb)
@dp.callback_query(F.data == "free_continue")
async def cb_free_continue(cb, state):
    await state.update_data(is_trial=True, paid=False, moderation_sent=False)
    await safe_edit_or_caption(cb.message, FORM_INTRO, ad_type_kb()); await safe_answer(cb)
@dp.callback_query(F.data == "pub_paid")
async def cb_pub_paid(cb, state):
    await state.clear(); await state.update_data(paid_context="new", moderation_sent=False)
    await safe_edit_or_caption(cb.message, "На 7 дней.\n⚠️ Это оплата размещения, а не создание дубля: существующее объявление можно продлить, снять, поднять в топ или отредактировать.\nСпособ оплаты:",
        InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="25⭐️", callback_data="pay_stars")], [InlineKeyboardButton(text="25💸", callback_data="pay_donatepay")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="publish")]])); await safe_answer(cb)
@dp.callback_query(F.data == "pay_stars")
async def cb_pay_stars(cb, state):
    d = await state.get_data()
    if d.get("paid_context") == "renew":
        lid = d.get("renew_lot_id")
        if not lid: await safe_answer(cb, "Не найдено.", show_alert=True); return
        pl, ti = f"renew_{lid}_{cb.from_user.id}", "Продление на 7 дней"
    else: pl, ti = f"pub_{cb.from_user.id}", "Публикация на 7 дней"
    await bot.send_invoice(chat_id=cb.from_user.id, title=ti, description="JustTrade — размещение", payload=pl,
        currency="XTR", prices=[LabeledPrice(label="XTR", amount=STARS_PRICE)], provider_token=""); await safe_answer(cb)
@dp.callback_query(F.data == "pay_donatepay")
async def cb_pay_donatepay(cb, state):
    await state.update_data(donatepay_initiated=True, donatepay_pending=False)
    await safe_edit_or_caption(cb.message, "⚠️ Донат проверяет @JustTechnic1.\n1) Донат по ссылке\n2) В «Имя» — юзернейм\n3) «✅ Готово»",
        InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💸 Оплата", url=DONATEPAY_PAGE_URL)],
        [InlineKeyboardButton(text="✅ Готово", callback_data="donatepay_done")], [InlineKeyboardButton(text="↩️ Назад", callback_data="publish")],
        [InlineKeyboardButton(text="🏡 В меню", callback_data="main_menu")]])); await safe_answer(cb)
@dp.callback_query(F.data == "donatepay_done")
async def cb_dp_done(cb, state):
    d = await state.get_data()
    if d.get("donatepay_pending"): await safe_answer(cb, "Уже отправлено.", show_alert=True); return
    ctx = d.get("paid_context", "new"); lid = d.get("renew_lot_id") or d.get("relist_lot_id") or d.get("pkg_count") or 0
    if ctx in ("renew", "relist") and not lid: await safe_answer(cb, "Не найдено.", show_alert=True); return
    uid = cb.from_user.id; un = f"@{cb.from_user.username}" if cb.from_user.username else "нет"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"dp_confirm_{uid}_{ctx}_{lid}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"dp_reject_{uid}")]])
    try: await bot.send_message(ADMIN_ID, f"💰 DonatePay ({ctx})\n{escape_html(cb.from_user.first_name)} ({un})\nID: <code>{uid}</code>\nЛот/пакет: <code>{lid or 'новый'}</code>", reply_markup=kb, parse_mode="HTML")
    except Exception: await safe_answer(cb, "Ошибка.", show_alert=True); return
    await state.update_data(donatepay_pending=True); await safe_edit_or_caption(cb.message, "✅ Заявка админу."); await safe_answer(cb)
@dp.callback_query(F.data.startswith("promote_lot_"))
async def cb_promote(cb, state):
    p = cb.data.split("_")
    if len(p) < 3 or not p[2].isdigit(): await safe_answer(cb, "Некорректно.", show_alert=True); return
    lid = int(p[2])
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='ACTIVE'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
    await state.update_data(promote_lot_id=lid, paid_context="promote", donatepay_pending=False)
    await safe_edit_or_caption(cb.message, PROMOTE_TEXT, promote_pay_kb(bal)); await safe_answer(cb)
@dp.callback_query(F.data == "promote_pay_balance")
async def cb_promote_balance(cb, state):
    lid = (await state.get_data()).get("promote_lot_id")
    if not lid: await safe_answer(cb, "Не найдено.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='ACTIVE'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
    if bal <= 0: await safe_answer(cb, "Нет постов в балансе.", show_alert=True); return
    until = (utc_now()+timedelta(days=7)).isoformat(); cap = await rebuild_caption(ad, promoted=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET post_balance=post_balance-1 WHERE user_id=?", (cb.from_user.id,))
        await db.execute("UPDATE listings SET is_promoted=1, promoted_until=?, full_caption=? WHERE id=?", (until, cap, lid)); await db.commit()
    await pin_first_posts(ad)
    await safe_edit_or_caption(cb.message, f"🚀 Закреп включён из баланса (1 пост). Остаток: {bal-1}.", main_menu_kb())
    await safe_answer(cb, "Закреп включён")
@dp.callback_query(F.data == "promote_pay_stars")
async def cb_promote_stars(cb, state):
    lid = (await state.get_data()).get("promote_lot_id")
    if not lid: await safe_answer(cb, "Не найдено.", show_alert=True); return
    await bot.send_invoice(chat_id=cb.from_user.id, title="Поднятие в топ", description="Закреп 7 дней + ТОП",
        payload=f"promote_{lid}_{cb.from_user.id}", currency="XTR", prices=[LabeledPrice(label="XTR", amount=STARS_PRICE)], provider_token=""); await safe_answer(cb)
@dp.callback_query(F.data == "promote_pay_donatepay")
async def cb_promote_dp(cb, state):
    await state.update_data(donatepay_pending=False)
    await safe_edit_or_caption(cb.message, "⚠️ Донат 25₽ и «✅ Готово».", InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💸 Оплата", url=DONATEPAY_PAGE_URL)], [InlineKeyboardButton(text="✅ Готово", callback_data="promote_donatepay_done")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="promote_back")]])); await safe_answer(cb)
@dp.callback_query(F.data == "promote_back")
async def cb_promote_back(cb, state):
    if (await state.get_data()).get("promote_lot_id"): await safe_edit_or_caption(cb.message, PROMOTE_TEXT, promote_pay_kb())
    else: await safe_edit_or_caption(cb.message, "Не найдено.", main_menu_kb())
    await safe_answer(cb)
@dp.callback_query(F.data == "promote_donatepay_done")
async def cb_promote_dp_done(cb, state):
    d = await state.get_data()
    if d.get("donatepay_pending"): await safe_answer(cb, "Уже отправлено.", show_alert=True); return
    lid = d.get("promote_lot_id")
    if not lid: await safe_answer(cb, "Не найдено.", show_alert=True); return
    uid = cb.from_user.id; un = f"@{cb.from_user.username}" if cb.from_user.username else "нет"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"dp_promote_confirm_{uid}_{lid}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"dp_reject_{uid}")]])
    try: await bot.send_message(ADMIN_ID, f"💰 DonatePay (ТОП)\n{escape_html(cb.from_user.first_name)} ({un})\nID: <code>{uid}</code>\n#{lid}", reply_markup=kb, parse_mode="HTML")
    except Exception: await safe_answer(cb, "Ошибка.", show_alert=True); return
    await state.update_data(donatepay_pending=True); await safe_edit_or_caption(cb.message, "✅ Заявка админу."); await safe_answer(cb)
@dp.callback_query(F.data == "verify_start")
async def cb_verify_start(cb, state):
    await state.update_data(paid_context="verify", donatepay_pending=False)
    await safe_edit_or_caption(cb.message, "🛡 Верификация\nГалочка ✅ в профиле и объявлениях.", InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="25⭐️", callback_data="verify_stars")], [InlineKeyboardButton(text="25💸", callback_data="verify_donatepay")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="profile")]])); await safe_answer(cb)
@dp.callback_query(F.data == "verify_stars")
async def cb_verify_stars(cb):
    await bot.send_invoice(chat_id=cb.from_user.id, title="Верификация", description="Галочка продавца",
        payload=f"verify_{cb.from_user.id}", currency="XTR", prices=[LabeledPrice(label="XTR", amount=STARS_PRICE)], provider_token=""); await safe_answer(cb)
@dp.callback_query(F.data == "verify_donatepay")
async def cb_verify_dp(cb, state):
    await state.update_data(donatepay_pending=False)
    await safe_edit_or_caption(cb.message, "⚠️ Донат и «✅ Готово».", InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💸 Оплата", url=DONATEPAY_PAGE_URL)], [InlineKeyboardButton(text="✅ Готово", callback_data="verify_donatepay_done")],
        [InlineKeyboardButton(text="↩️ Назад", callback_data="verify_start")]])); await safe_answer(cb)
@dp.callback_query(F.data == "verify_donatepay_done")
async def cb_verify_dp_done(cb, state):
    if (await state.get_data()).get("donatepay_pending"): await safe_answer(cb, "Уже отправлено.", show_alert=True); return
    uid = cb.from_user.id
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"dp_verify_confirm_{uid}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"dp_reject_{uid}")]])
    try: await bot.send_message(ADMIN_ID, f"🛡 Верификация (DonatePay)\n{escape_html(cb.from_user.first_name)}\nID: <code>{uid}</code>", reply_markup=kb, parse_mode="HTML")
    except Exception: await safe_answer(cb, "Ошибка.", show_alert=True); return
    await state.update_data(donatepay_pending=True); await safe_edit_or_caption(cb.message, "✅ Заявка админу."); await safe_answer(cb)
async def mark_verified(uid):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (uid, utc_now().isoformat()))
        await db.execute("UPDATE users SET verified=1 WHERE user_id=?", (uid,)); await db.commit()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE user_id=? AND status IN ('ACTIVE','RESERVED')", (uid,)) as c: ads = await c.fetchall()
        for ad in ads:
            st = "ЗАРЕЗЕРВИРОВАНО" if row_get(ad, "status") == "RESERVED" else "АКТУАЛЬНО"
            cap = await rebuild_caption(ad, status=st, verified=True)
            await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, ad["id"]))
        await db.commit()
@dp.callback_query(F.data.startswith("dp_verify_confirm_"))
async def cb_dp_verify(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    p = cb.data.split("_")
    if len(p) < 4 or not p[3].isdigit(): await safe_answer(cb, "Некорректно.", show_alert=True); return
    await mark_verified(int(p[3])); await audit(f"🛡 Верификация: <code>{p[3]}</code>")
    try: await bot.send_message(int(p[3]), "✅ Верификация подтверждена!")
    except Exception: pass
    await safe_append_and_edit(cb.message, "\n\n✅ Подтверждено"); await safe_answer(cb, "ОК")
@dp.callback_query(F.data.startswith("dp_confirm_"))
async def cb_dp_confirm(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    p = cb.data.split("_")
    if len(p) < 5: await safe_answer(cb, "Некорректно.", show_alert=True); return
    try: uid, ctx, lid = int(p[2]), p[3], int(p[4])
    except ValueError: await safe_answer(cb, "Некорректно.", show_alert=True); return
    if ctx == "pkg" and lid:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (uid, utc_now().isoformat()))
            await db.execute("UPDATE users SET post_balance=post_balance+? WHERE user_id=?", (lid, uid)); await db.commit()
        await audit(f"💰 DonatePay пакет {lid} → <code>{uid}</code>")
        try: await bot.send_message(uid, f"✅ Пакет {lid} постов зачислен.")
        except Exception: pass
        await safe_append_and_edit(cb.message, "\n\n✅ Подтверждено"); await safe_answer(cb, "ОК"); return
    if ctx == "relist" and lid:
        ok = await relist_activate(lid, uid)
        await audit(f"💰 DonatePay перевыставка #{lid} → <code>{uid}</code>")
        try: await bot.send_message(uid, "✅ Объявление перевыставлено на 7 дней." if ok else "❌ Лот не найден.")
        except Exception: pass
        await safe_append_and_edit(cb.message, "\n\n✅ Подтверждено"); await safe_answer(cb, "ОК"); return
    if ctx == "renew" and lid:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
        if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
        cap = await rebuild_caption(ad, status="АКТУАЛЬНО"); ne = (utc_now()+timedelta(days=7)).isoformat()
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE listings SET status='ACTIVE', is_trial=0, expires_at=?, reserved_until=NULL, full_caption=? WHERE id=?", (ne, cap, lid)); await db.commit()
        await audit(f"💰 DonatePay продление #{lid}")
        try: await bot.send_message(uid, "✅ Продлено на 7 дней.")
        except Exception: pass
    else:
        await fsm_for_user(uid).update_data(is_trial=False, paid=True, moderation_sent=False, donatepay_pending=False)
        await audit(f"💰 DonatePay новое для <code>{uid}</code>")
        try: await bot.send_message(uid, "✅ Оплата подтверждена!\n" + FORM_INTRO, reply_markup=ad_type_kb())
        except Exception: pass
    await safe_append_and_edit(cb.message, "\n\n✅ Подтверждено"); await safe_answer(cb, "ОК")
@dp.callback_query(F.data.startswith("dp_promote_confirm_"))
async def cb_dp_promote(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    p = cb.data.split("_")
    if len(p) < 5: await safe_answer(cb, "Некорректно.", show_alert=True); return
    try: uid, lid = int(p[3]), int(p[4])
    except ValueError: await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
    until = (utc_now()+timedelta(days=7)).isoformat(); cap = await rebuild_caption(ad, promoted=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET is_promoted=1, promoted_until=?, full_caption=? WHERE id=?", (until, cap, lid)); await db.commit()
    await pin_first_posts(ad); await audit(f"🚀 ТОП #{lid}")
    try: await bot.send_message(uid, "✅ В топе на 7 дней.")
    except Exception: pass
    await safe_append_and_edit(cb.message, "\n\n✅ Подтверждено"); await safe_answer(cb, "ОК")
@dp.callback_query(F.data.startswith("dp_reject_"))
async def cb_dp_reject(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    p = cb.data.split("_")
    if len(p) < 3 or not p[2].isdigit(): await safe_answer(cb, "Некорректно.", show_alert=True); return
    try: await bot.send_message(int(p[2]), f"❌ Оплата не подтверждена.\nВопросы: {SUPPORT_CONTACT}")
    except Exception: pass
    await safe_append_and_edit(cb.message, "\n\n❌ Отклонено"); await safe_answer(cb, "ОК")
@dp.pre_checkout_query()
async def pre_checkout(q):
    pl = q.invoice_payload or ""; uid = q.from_user.id
    ok = q.currency == "XTR" and (pl in (f"pub_{uid}", f"verify_{uid}") or re.fullmatch(rf"renew_\d+_{uid}", pl)
        or re.fullmatch(rf"promote_\d+_{uid}", pl) or re.fullmatch(rf"pkg_\d+_{uid}", pl) or re.fullmatch(rf"relist_\d+_{uid}", pl))
    if not ok:
        await flag_suspicious("pre_checkout"); await audit(f"🚫 pre_checkout: <code>{uid}</code>")
    await q.answer(ok=bool(ok), error_message="Платёж отклонён. /menu")
@dp.callback_query(F.data.startswith("adtype_"))
async def cb_adtype(cb, state):
    await state.update_data(ad_type=cb.data.split("_")[1], section=None, category=None, subcategory=None, model=None, memory=None)
    await state.set_state(AdForm.choosing_section); await safe_edit_or_caption(cb.message, SECTION_PROMPT, section_kb()); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_adtype")
async def back_adtype(cb, state):
    await state.update_data(section=None, category=None, subcategory=None)
    await state.set_state(AdForm.choosing_section); await safe_edit_or_caption(cb.message, FORM_INTRO, ad_type_kb()); await safe_answer(cb)
@dp.callback_query(F.data.startswith("sec_"), AdForm.choosing_section)
async def cb_section(cb, state):
    s = SECTION_CODES.get(cb.data.split("_", 1)[1])
    if not s: await safe_answer(cb, "Некорректно.", show_alert=True); return
    await state.update_data(section=s, category=None, subcategory=None, model=None, memory=None)
    await state.set_state(AdForm.choosing_category); await safe_edit_or_caption(cb.message, category_prompt(s), category_kb(s)); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_section")
async def back_section(cb, state):
    await state.update_data(section=None, category=None, subcategory=None, model=None, memory=None)
    await state.set_state(AdForm.choosing_section); await safe_edit_or_caption(cb.message, SECTION_PROMPT, section_kb()); await safe_answer(cb)
@dp.callback_query(F.data.startswith("cat_"), AdForm.choosing_category)
async def cb_category(cb, state):
    info = CODE_TO_CATEGORY.get(cb.data.split("_", 1)[1])
    if not info: await safe_answer(cb, "Некорректно.", show_alert=True); return
    s, cn = info
    await state.update_data(section=s, category=cn, subcategory=None, model=None, memory=None)
    sc = SUBCATEGORIES.get(s, {}).get(cn)
    if sc:
        await state.set_state(AdForm.choosing_subcategory); await safe_edit_or_caption(cb.message, f"{cn}.\nПодкатегория:", subcategory_kb(sc))
    else:
        await state.set_state(AdForm.entering_model); t, k = name_step_content(await state.get_data()); await safe_edit_or_caption(cb.message, t, k)
    await safe_answer(cb)
@dp.callback_query(F.data == "subcat_custom", AdForm.choosing_subcategory)
async def cb_subcat_custom(cb, state):
    await state.set_state(AdForm.entering_custom_subcategory)
    d = await state.get_data()
    await safe_edit_or_caption(cb.message, f"{form_label(d)}, 🧺Прочее\nНапишите, что это за вещь (до 60 символов).", step_kb("back_to_subcategory"))
    await safe_answer(cb)
@dp.message(AdForm.entering_custom_subcategory, TextAnswer())
async def process_custom_subcategory(m, state):
    txt = await get_clean_text(m, 60)
    if txt is None: return
    await state.update_data(subcategory=txt, model=None, memory=None)
    await state.set_state(AdForm.entering_model)
    t, k = name_step_content(await state.get_data())
    await m.answer(t, reply_markup=k)
@dp.callback_query(F.data.startswith("subcat_"), AdForm.choosing_subcategory)
async def cb_subcategory(cb, state):
    await state.update_data(subcategory=cb.data.replace("subcat_", "", 1), model=None, memory=None)
    await state.set_state(AdForm.entering_model); t, k = name_step_content(await state.get_data()); await safe_edit_or_caption(cb.message, t, k); await safe_answer(cb)
async def _need_form(cb, d):
    if not d.get("category"): await safe_answer(cb, "Сессия устарела: /menu", show_alert=True); return False
    return True
@dp.callback_query(F.data == "back_to_category")
async def back_category(cb, state):
    s = get_section(await state.get_data())
    await state.update_data(category=None, subcategory=None, model=None, memory=None)
    await state.set_state(AdForm.choosing_category); await safe_edit_or_caption(cb.message, category_prompt(s), category_kb(s)); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_subcategory")
async def back_subcategory(cb, state):
    d = await state.get_data(); sc = SUBCATEGORIES.get(get_section(d), {}).get(d.get("category"))
    if sc:
        await state.update_data(subcategory=None, model=None, memory=None); await state.set_state(AdForm.choosing_subcategory)
        await safe_edit_or_caption(cb.message, f"{d.get('category')}.\nПодкатегория:", subcategory_kb(sc)); await safe_answer(cb)
    else: await back_category(cb, state)
@dp.callback_query(F.data == "back_to_model")
async def back_model(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    await state.update_data(model=None, memory=None); await state.set_state(AdForm.entering_model)
    t, k = name_step_content(d); await safe_edit_or_caption(cb.message, t, k); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_size")
async def back_size(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    s = get_section(d); ns = d.get("memory") == "—"
    await state.update_data(description=None, memory=None)
    if s == "Электроника":
        if ns: await back_model(cb, state); return
        await state.set_state(AdForm.entering_memory); t, k = memory_step_content(d)
    else:
        await state.set_state(AdForm.entering_size); t, k = size_step_content(d)
    await safe_edit_or_caption(cb.message, t, k); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_description")
async def back_desc(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    await state.update_data(price=None); await state.set_state(AdForm.entering_description)
    await safe_edit_or_caption(cb.message, f"{form_label(d)}, 📃Описание\n{desc_prompt(get_section(d), d.get('memory') != '—')}", step_kb("back_to_size")); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_price")
async def back_price(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    await state.update_data(city=None); await state.set_state(AdForm.entering_price)
    await safe_edit_or_caption(cb.message, f"{form_label(d)}, 🪎Цена\nБез валюты и пробелов", step_kb("back_to_description")); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_city")
async def back_city(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    await state.update_data(delivery=None); await state.set_state(AdForm.entering_city)
    await safe_edit_or_caption(cb.message, f"{form_label(d)}, 🌇Город\nГород самовывоз", step_kb("back_to_price")); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_delivery")
async def back_delivery(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    await state.update_data(photos=[]); await state.set_state(AdForm.choosing_delivery)
    await safe_edit_or_caption(cb.message, f"{form_label(d)}, 🗃️Доставка\n{delivery_prompt(get_section(d))}", delivery_kb()); await safe_answer(cb)
@dp.callback_query(F.data == "back_to_photos")
async def back_photos(cb, state):
    d = await state.get_data()
    if not await _need_form(cb, d): return
    await state.set_state(AdForm.uploading_photos); await safe_edit_or_caption(cb.message, f"{form_label(d)}, {PHOTOS_PROMPT}", photos_kb()); await safe_answer(cb)
@dp.message(AdForm.entering_model, TextAnswer())
async def process_model(m, state):
    model = await get_clean_text(m, LIMIT_MODEL)
    if model is None: return
    await state.update_data(model=model); d = await state.get_data(); s = get_section(d)
    if s == "Электроника":
        if d.get("category") in NO_SIZE_CATEGORIES:
            await state.update_data(memory="—"); await state.set_state(AdForm.entering_description)
            await m.answer(f"{form_label(d)}, 📃Описание\n{desc_prompt(s, False)}", reply_markup=step_kb("back_to_model"))
        else:
            await state.set_state(AdForm.entering_memory); t, k = memory_step_content(d); await m.answer(t, reply_markup=k)
    else:
        await state.set_state(AdForm.entering_size); t, k = size_step_content(d); await m.answer(t, reply_markup=k)
@dp.message(AdForm.entering_memory, TextAnswer())
async def process_memory(m, state):
    mem = await get_clean_text(m, LIMIT_SIZE)
    if mem is None: return
    await state.update_data(memory=mem); await state.set_state(AdForm.entering_description)
    await m.answer(f"{form_label(await state.get_data())}, 📃Описание\n{desc_prompt('Электроника', True)}", reply_markup=step_kb("back_to_size"))
@dp.callback_query(F.data.startswith("size_"), AdForm.entering_size)
async def cb_size(cb, state):
    v = cb.data.split("_", 1)[1]; d = await state.get_data()
    if v == "other":
        await safe_edit_or_caption(cb.message, f"{form_label(d)}, 📏Размер\nВручную: 46, 48, XXL…", step_kb("back_to_size")); await safe_answer(cb); return
    await state.update_data(memory=v); d = await state.get_data(); await state.set_state(AdForm.entering_description)
    await safe_edit_or_caption(cb.message, f"{form_label(d)}, 📃Описание\n{desc_prompt(get_section(d), True)}", step_kb("back_to_size")); await safe_answer(cb, f"Размер: {v}")
@dp.message(AdForm.entering_size, TextAnswer())
async def process_size(m, state):
    sz = await get_clean_text(m, LIMIT_SIZE)
    if sz is None: return
    await state.update_data(memory=sz); await state.set_state(AdForm.entering_description)
    await m.answer(f"{form_label(await state.get_data())}, 📃Описание\n{desc_prompt(get_section(await state.get_data()), True)}", reply_markup=step_kb("back_to_size"))
@dp.message(AdForm.entering_description, TextAnswer())
async def process_desc(m, state):
    dsc = await get_clean_text(m, LIMIT_DESCRIPTION)
    if dsc is None: return
    await state.update_data(description=dsc); await state.set_state(AdForm.entering_price)
    await m.answer(f"{form_label(await state.get_data())}, 🪎Цена\nБез валюты и пробелов", reply_markup=step_kb("back_to_description"))
@dp.message(AdForm.entering_price, TextAnswer())
async def process_price(m, state):
    raw = await get_clean_text(m, 20)
    if raw is None: return
    pr = raw.replace(" ", "").replace("\u00a0", "").replace(",", "")
    if not pr.isdigit() or not (1 <= int(pr) <= 100_000_000): await m.answer("Цену цифрами (1–100 000 000)."); return
    await state.update_data(price=pr); await state.set_state(AdForm.entering_city)
    await m.answer(f"{form_label(await state.get_data())}, 🌇Город\nГород самовывоз", reply_markup=step_kb("back_to_price"))
@dp.message(AdForm.entering_city, TextAnswer())
async def process_city(m, state):
    city = await get_clean_text(m, LIMIT_CITY)
    if city is None: return
    await state.update_data(city=city); await state.set_state(AdForm.choosing_delivery)
    await m.answer(f"{form_label(await state.get_data())}, 🗃️Доставка\n{delivery_prompt(get_section(await state.get_data()))}", reply_markup=delivery_kb())
@dp.callback_query(F.data.startswith("del_"), AdForm.choosing_delivery)
async def process_delivery(cb, state):
    await state.update_data(delivery="Отправлю" if cb.data == "del_yes" else "Не отправлю", photos=[])
    await state.set_state(AdForm.uploading_photos)
    await safe_edit_or_caption(cb.message, f"{form_label(await state.get_data())}, {PHOTOS_PROMPT}", photos_kb()); await safe_answer(cb)
_photo_locks: Dict[int, asyncio.Lock] = {}
def _photo_lock(uid):
    if uid not in _photo_locks:
        if len(_photo_locks) > 2000: _photo_locks.clear()
        _photo_locks[uid] = asyncio.Lock()
    return _photo_locks[uid]
@dp.message(AdForm.uploading_photos, F.photo)
async def process_photo(m, state):
    async with _photo_lock(m.from_user.id):
        ph = list((await state.get_data()).get("photos") or [])
        if len(ph) >= MAX_PHOTOS: await m.answer(f"Максимум {MAX_PHOTOS}."); return
        ph.append(m.photo[-1].file_id); await state.update_data(photos=ph)
    try: await m.answer(f"Загружено {len(ph)} из {MAX_PHOTOS}")
    except Exception as e: log("photo ack:", e)
@dp.message(AdForm.uploading_photos, F.video | F.video_note | F.animation)
async def reject_video(m): await m.answer("Видео не поддерживается. Фото.")
@dp.message(AdForm.uploading_photos, F.document)
async def reject_doc(m): await m.answer("Фото сжатым (как фото), не файлом 📎")
@dp.callback_query(F.data == "photos_done", AdForm.uploading_photos)
async def photos_done(cb, state):
    d = await state.get_data(); ph = d.get("photos") or []
    if not ph: await safe_answer(cb, "Нужно хотя бы одно фото!", show_alert=True); return
    s = get_section(d)
    tags = " ".join(t for t in (hashtag(s), hashtag(d.get("category")), hashtag(d.get("subcategory"))) if t)
    text = f"🔍Предпросмотр\n✅АКТУАЛЬНО✅\n{tags}\n{hashtag(d.get('city'))}\n\n{ad_type_label(d.get('ad_type'))}\n📦 {d['model']}\n"
    if d.get("memory") and d["memory"] != "—": text += f"{size_label(s)}: {d['memory']}\n"
    text += f"{d['description']}\n🇷🇺 {d['city']}\n💸 {d['price']}\n🚛 {d['delivery']}\n🥷🏻 {cb.from_user.first_name}"
    if tg_len(text) > MAX_CAPTION: await safe_answer(cb, "Описание длинное.", show_alert=True); return
    await state.set_state(AdForm.preview); kb = preview_kb()
    if len(ph) == 1: await cb.message.answer_photo(photo=ph[0], caption=text, reply_markup=kb)
    else:
        await cb.message.answer_media_group(media=[InputMediaPhoto(media=x, caption=text if i == 0 else None) for i, x in enumerate(ph)])
        await cb.message.answer("Действие:", reply_markup=kb)
    await safe_answer(cb)
@dp.callback_query(F.data == "reset_ad")
async def reset_ad(cb, state):
    await state.clear()
    try: await cb.message.delete()
    except Exception: pass
    await show_main_menu(cb.message, cb.from_user.id, cb.from_user.first_name); await safe_answer(cb)
@dp.callback_query(F.data == "send_moderation", AdForm.preview)
async def send_moderation(cb, state):
    d = await state.get_data()
    if d.get("moderation_sent"): await safe_answer(cb, "Уже на модерации.", show_alert=True); return
    if not d.get("model") or not d.get("photos"): await safe_answer(cb, "Анкета не заполнена.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND status='PENDING_MODERATION'", (cb.from_user.id,)) as c:
            if (await c.fetchone())[0] >= MAX_PENDING: await safe_answer(cb, f"Уже {MAX_PENDING} на модерации.", show_alert=True); return
        since = (utc_now()-timedelta(days=1)).isoformat()
        async with db.execute("SELECT COUNT(*) FROM listings WHERE user_id=? AND created_at>=?", (cb.from_user.id, since)) as c:
            if (await c.fetchone())[0] >= MAX_PER_DAY: await safe_answer(cb, f"Лимит {MAX_PER_DAY}/сутки.", show_alert=True); return
    s = get_section(d)
    lvl, mid_, ratio = await dup_check(d, cb.from_user.id)
    if lvl == "auto":
        try:
            await bot.send_message(ADMIN_ID,
                f"⛔ АВТООТКЛОНЕНО: копия на {int(ratio*100)}%\n"
                f"От: {escape_html(cb.from_user.first_name)} (@{cb.from_user.username or 'нет'})\nID: <code>{cb.from_user.id}</code>\n"
                f"Название: {escape_html(str(d.get('model')))}\nОригинал: #{mid_}",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"🔍 Оригинал #{mid_}", callback_data=f"lot_{mid_}")]]),
                parse_mode="HTML")
        except Exception as e: log("dup notify:", e)
        await safe_answer(cb, f"⛔ Отклонено: копия объявления #{mid_} на {int(ratio*100)}%.\nДубли запрещены — продлите, поднимите в топ или отредактируйте существующее.", show_alert=True)
        await state.clear(); return
    is_trial = bool(d.get("is_trial", True)); paid = bool(d.get("paid", False)); pkg = False
    if not paid:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
            bal = r[0] if r else 0
            if bal > 0:
                await db.execute("UPDATE users SET post_balance=post_balance-1 WHERE user_id=?", (cb.from_user.id,)); await db.commit()
                pkg, is_trial = True, False
    try: lid = await save_listing(cb.from_user.id, d, status="PENDING_MODERATION", is_trial=is_trial)
    except Exception as e:
        log("save_listing:", e); await safe_answer(cb, "Ошибка сохранения.", show_alert=True); return
    await state.update_data(moderation_sent=True)
    if pkg:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE listings SET used_balance=1 WHERE id=?", (lid,)); await db.commit()
    pt = " (из пакета, 7 дней)" if pkg else ""
    await safe_edit_or_caption(cb.message, f"На модерацию!{pt}\nРаздел: {s}\nКаналы: {', '.join(SECTION_CHANNELS.get(s, []))}")
    at = (f"🔔 Объявление #{lid}\n{cb.from_user.first_name} (@{cb.from_user.username or 'нет'})\nID: {cb.from_user.id}\n"
          f"Тариф: {'24ч' if is_trial else '7 дней'}{pt}\n{s} → {d.get('category')}" + (f" → {d['subcategory']}" if d.get("subcategory") else "") +
          f"\nТип: {ad_type_label(d.get('ad_type'))}\nНазвание: {d.get('model')}\n")
    if d.get("memory") and d["memory"] != "—": at += f"{size_label(s)}: {d['memory']}\n"
    at += f"Цена: {d.get('price')} | 🇷🇺 {d.get('city')}\nДоставка: {d.get('delivery')}\nОписание: {d.get('description')}"
    if mid_ and ratio > 0: at = f"🔍 Сходство: {int(ratio*100)}% с #{mid_}\n" + at
    akb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Одобрено", callback_data=f"approve_{lid}")],
        [InlineKeyboardButton(text="❌ Не одобрено", callback_data=f"reject_{lid}")],
        [InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"modedit_{lid}")]])
    if mid_ and ratio >= 0.5: akb.inline_keyboard.append([InlineKeyboardButton(text=f"🔍 Оригинал #{mid_}", callback_data=f"lot_{mid_}")])
    ph = d.get("photos") or []; ok = False
    try:
        if len(ph) == 1: await bot.send_photo(ADMIN_ID, photo=ph[0], caption=at[:1024], reply_markup=akb); ok = True
        elif ph:
            await bot.send_media_group(ADMIN_ID, media=[InputMediaPhoto(media=x, caption=at[:1024] if i == 0 else None) for i, x in enumerate(ph)])
            await bot.send_message(ADMIN_ID, at, reply_markup=akb); ok = True
    except Exception as e: log("admin send:", e)
    if not ok:
        try: await bot.send_message(ADMIN_ID, at, reply_markup=akb)
        except Exception as e: log("admin text:", e)
    await state.clear(); await safe_answer(cb)
async def notify_subscribers(row, fch, fmid):
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT DISTINCT s.user_id, s.keyword FROM subscriptions s LEFT JOIN users u ON u.user_id=s.user_id WHERE IFNULL(u.blocked,0)=0 AND IFNULL(u.banned,0)=0") as c: subs = await c.fetchall()
        hay = " ".join(str(row_get(row, k, "")) for k in ("model","description","section","category","subcategory")).lower()
        seen = {row_get(row, "user_id")}
        for s in subs:
            kw = (row_get(s, "keyword", "") or "").lower()
            if kw and kw in hay and s["user_id"] not in seen:
                seen.add(s["user_id"])
                try:
                    msg = (f"🔔 Подписка «{escape_html(s['keyword'])}»:\n🗂 {escape_html(get_section(row))}\n📦 {escape_html(row_get(row,'model','—'))}\n"
                           f"💸 {escape_html(row_get(row,'price','—'))} руб.\n🇷 {escape_html(row_get(row,'city','—'))}\n")
                    if fch and fmid: msg += f"\n🔗 <a href='https://t.me/{str(fch).lstrip('@')}/{fmid}'>В канале</a>"
                    await bot.send_message(s["user_id"], msg, parse_mode="HTML")
                except Exception as e: log(f"notify {s['user_id']}:", e)
    except Exception as e: log("notify_subscribers:", e)
@dp.callback_query(F.data.startswith("approve_"))
async def approve_ad(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: row = await c.fetchone()
    if not row: await safe_answer(cb, "Не найдено.", show_alert=True); return
    if row_get(row, "status") == "ACTIVE": await safe_answer(cb, "Уже опубликовано.", show_alert=True); return
    s = get_section(row); chans = SECTION_CHANNELS.get(s) or SECTION_CHANNELS[DEFAULT_SECTION]
    avg, cnt = await get_rating(row["user_id"])
    rt = f" ⭐️ {avg} ({cnt})" if cnt else ""
    pt = build_post_text(row, author_tag=await get_author_tag(row["user_id"]), author_id=row["user_id"], verified=await is_verified(row["user_id"]), rating_txt=rt)
    ph = [p for p in (row_get(row, "photos", "") or "").split(",") if p]
    site_bytes = await get_site_photos(DB_PATH, "listing", lid)
    n_ph = max(len(ph), len(site_bytes))
    skb = post_kb(lid, row["user_id"])
    saved, kb_saved, fch, fmid, errs = [], [], "", 0, []
    for ch in chans:
        try:
            if n_ph == 1:
                media = _photo_media(ph, site_bytes, 0)
                if media is None: errs.append(f"{ch}: no media"); continue
                sent = await bot.send_photo(ch, photo=media, caption=pt, parse_mode="HTML", reply_markup=skb)
                saved.append(f"{ch}:{sent.message_id}")
                if not fch: fch, fmid = ch, sent.message_id
            elif n_ph > 1:
                media_list = []
                for i in range(n_ph):
                    mm = _photo_media(ph, site_bytes, i)
                    if mm is not None:
                        media_list.append(InputMediaPhoto(media=mm, caption=pt if i == 0 else None, parse_mode="HTML" if i == 0 else None))
                if not media_list: errs.append(f"{ch}: no media"); continue
                msgs = await bot.send_media_group(ch, media=media_list)
                for mm in msgs: saved.append(f"{ch}:{mm.message_id}")
                if not fch: fch, fmid = ch, msgs[0].message_id
                try:
                    kbm = await bot.send_message(ch, "⭐️ Сохранить объявление в избранное:", reply_markup=skb)
                    kb_saved.append(f"{ch}:{kbm.message_id}")
                except Exception as e: log(f"kb send {ch}:", e)
            else:
                sent = await bot.send_message(ch, pt, parse_mode="HTML", reply_markup=skb)
                saved.append(f"{ch}:{sent.message_id}")
                if not fch: fch, fmid = ch, sent.message_id
        except Exception as e: errs.append(f"{ch}: {e}"); log(f"publish {ch}:", e)
    if not saved:
        await safe_answer(cb, "Не опубликовано.", show_alert=True)
        try: await bot.send_message(ADMIN_ID, f"❌ #{lid} ({s}):\n" + scrub("\n".join(errs))[:1500])
        except Exception: pass
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET status='ACTIVE', channel=?, message_id=?, message_ids=?, kb_message_ids=?, full_caption=? WHERE id=?", (fch, fmid, ",".join(saved), ",".join(kb_saved), pt, lid)); await db.commit()
    await audit(f"✅ Опубликовано #{lid} ({s})")
    try:
        base = _site_base()
        if base: await indexnow_ping([f"{base}/lot/{lid}", base + "/"])
    except Exception as e: log("indexnow:", e)
    try:
        note = ("\n⚠️ Не все каналы: " + scrub("; ".join(errs))) if errs else ""
        extra = f"\n🌐 {_site_base()}/lot/{lid}" if _site_base() else ""
        await bot.send_message(row["user_id"], f"Одобрено!👍\nРаздел: {s}{extra}{note}\n\n{NO_DUP_WARN}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🥷 Профиль", callback_data="profile")], [InlineKeyboardButton(text="🏡 В меню", callback_data="main_menu")]]))
    except Exception as e: log("notify author:", e)
    await notify_subscribers(row, fch, fmid)
    await safe_edit_or_caption(cb.message, f"Одобрено.\n{s}\n" + ", ".join(dict.fromkeys(p.rsplit(":", 1)[0] for p in saved))); await safe_answer(cb)
@dp.callback_query(F.data.startswith("reject_"))
async def reject_ad(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT user_id, charge_id, used_balance FROM listings WHERE id=?", (lid,)) as c: row = await c.fetchone()
        if not row: await safe_answer(cb, "Не найдено", show_alert=True); return
        await db.execute("UPDATE listings SET status='REJECTED' WHERE id=?", (lid,)); await db.commit()
        if row_get(row, "used_balance", 0):
            await db.execute("UPDATE users SET post_balance=post_balance+1 WHERE user_id=?", (row["user_id"],))
            await db.execute("UPDATE listings SET used_balance=0 WHERE id=?", (lid,)); await db.commit()
            try: await bot.send_message(row["user_id"], "↩️ Публикация отклонена: 1 пост возвращён на баланс.")
            except Exception: pass
    cid = row_get(row, "charge_id")
    if cid:
        try: await bot.refund_star_payment(user_id=row["user_id"], telegram_payment_charge_id=cid); await audit(f"↩️ Возврат #{lid}")
        except Exception as e: log("refund:", e)
    try: await bot.send_message(row["user_id"], "Не одобрено👎 попробуйте заново", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🥷🏻 Профиль", callback_data="profile")], [InlineKeyboardButton(text="🏡 В меню", callback_data="main_menu")]]))
    except Exception: pass
    await safe_edit_or_caption(cb.message, "Отклонено."); await safe_answer(cb)
@dp.callback_query(F.data.startswith("lot_"))
async def cb_lot(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    if not ad: await safe_answer(cb, "Не найдено", show_alert=True); return
    await bump_stat(lid, "views")
    own = ad["user_id"] == cb.from_user.id; ch, mid = row_get(ad, "channel"), row_get(ad, "message_id"); st = row_get(ad, "status", "—")
    stx = {"ACTIVE": "✅ актуально", "RESERVED": "🔒 резерв", "SOLD": "❌ продано", "PENDING_MODERATION": "🕓 модерация"}.get(st, st)
    avg, n = await get_rating(ad["user_id"])
    text = f"{row_get(ad,'model','—')}\n{row_get(ad,'price','—')} руб.\n🇷🇺 {row_get(ad,'city','—')}\nРаздел: {get_section(ad)}\nТип: {ad_type_label(row_get(ad,'ad_type'))}\nСтатус: {stx}"
    if n: text += f"\n⭐️ Продавец: {avg} ({n})"
    if own: text += "\n\n" + NO_DUP_WARN
    kb = []
    if ch and mid: kb.append([InlineKeyboardButton(text="🔗 В канале", url=f"https://t.me/{str(ch).lstrip('@')}/{mid}")])
    base = _site_base()
    if base and st in ("ACTIVE", "RESERVED"): kb.append([InlineKeyboardButton(text="🌐 На витрине", url=f"{base}/lot/{lid}")])
    if not own: kb.append([InlineKeyboardButton(text="⭐️ В избранное", callback_data=f"save_{lid}")])
    if own and st in ("ACTIVE", "RESERVED"):
        kb.append([InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"editlot_{lid}")])
        kb.append([InlineKeyboardButton(text="🗑️ Снять с продажи", callback_data=f"remove_{lid}")])
        if st == "ACTIVE": kb.append([InlineKeyboardButton(text=f"🔒 Резерв ({RESERVE_HOURS}ч)", callback_data=f"reserve_{lid}")])
        else: kb.append([InlineKeyboardButton(text="✅ Снять резерв", callback_data=f"unreserve_{lid}")])
    if own: kb.append([InlineKeyboardButton(text="📊 Статистика", callback_data=f"lotstats_{lid}")])
    if own and st == "SOLD":
        kb.append([InlineKeyboardButton(text="🔄 Перевыставить (25⭐/25₽/баланс)", callback_data=f"relist_{lid}")])
    if not own and st in ("ACTIVE", "RESERVED"):
        kb.append([InlineKeyboardButton(text="🤝 Хочу купить", callback_data=f"dealreq_{lid}")])
        if base: kb.append([InlineKeyboardButton(text="💬 Чат на сайте", url=f"{base}/lot/{lid}/chat")])
    kb.append([InlineKeyboardButton(text="⭐️ Отзывы продавца", callback_data=f"reviews_{ad['user_id']}")])
    kb.append([InlineKeyboardButton(text="🔍 Поиск", callback_data="search_menu")])
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="my_ads")])
    await cb.message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb)); await safe_answer(cb)
@dp.callback_query(F.data.startswith("remove_"))
async def cb_remove(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status IN ('ACTIVE','RESERVED')", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        if not ad: await safe_answer(cb, "Не найдено или снято.", show_alert=True); return
        await db.execute("UPDATE listings SET status='SOLD', is_promoted=0, promoted_until=NULL, reserved_until=NULL WHERE id=?", (lid,)); await db.commit()
    if bool(row_get(ad, "is_promoted", 0)): await unpin_first_posts(ad)
    cap = await rebuild_caption(ad, status="ПРОДАНО", promoted=False)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, lid)); await db.commit()
    await notify_favorites(lid, "sold", f"❌ Лот «{row_get(ad,'model','')}» снят с продажи.")
    await safe_edit_or_caption(cb.message, "Снято с продажи.", main_menu_kb()); await safe_answer(cb)
@dp.callback_query(F.data.startswith("reserve_"))
async def cb_reserve(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='ACTIVE'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        if not ad: await safe_answer(cb, "Не найдено или не ваше.", show_alert=True); return
        until = (utc_now()+timedelta(hours=RESERVE_HOURS)).isoformat()
        await db.execute("UPDATE listings SET status='RESERVED', reserved_until=? WHERE id=?", (until, lid)); await db.commit()
    await rebuild_caption(ad, status="ЗАРЕЗЕРВИРОВАНО")
    await safe_edit_or_caption(cb.message, f"🔒 Резерв на {RESERVE_HOURS}ч.\n⚠️ Срок размещения идёт дальше.", main_menu_kb())
    await safe_answer(cb, "Зарезервировано")
@dp.callback_query(F.data.startswith("unreserve_"))
async def cb_unreserve(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='RESERVED'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        if not ad: await safe_answer(cb, "Не найдено или не в резерве.", show_alert=True); return
        exp = row_get(ad, "expires_at")
        if exp and exp <= utc_now().isoformat():
            await db.execute("UPDATE listings SET status='SOLD', is_promoted=0, promoted_until=NULL, reserved_until=NULL WHERE id=?", (lid,)); await db.commit()
            await rebuild_caption(ad, status="ПРОДАНО", promoted=False)
            await safe_edit_or_caption(cb.message, "⏰ Срок истёк. Объявление снято.", main_menu_kb()); await safe_answer(cb); return
        await db.execute("UPDATE listings SET status='ACTIVE', reserved_until=NULL WHERE id=?", (lid,)); await db.commit()
    await rebuild_caption(ad, status="АКТУАЛЬНО")
    await notify_favorites(lid, "unreserve", f"🔒→✅ Резерв снят: «{row_get(ad,'model','')}» снова доступен.")
    await safe_edit_or_caption(cb.message, "✅ Резерв снят.", main_menu_kb()); await safe_answer(cb, "Снят")
@dp.callback_query(F.data.startswith("confirm_sold_"))
async def cb_confirm_sold(cb):
    try: lid = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='SOLD'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
    if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
    await safe_edit_or_caption(cb.message, f"✅ «{row_get(ad,'model','')}» отмечено проданным.\nСпасибо! 🎉", main_menu_kb()); await safe_answer(cb, "ОК")
@dp.callback_query(F.data == "forget_ask")
async def forget_ask(cb):
    await safe_edit_or_caption(cb.message, "🗑 Удалить данные безвозвратно:\n• объявления и посты\n• подписки и избранное\n• профиль",
        InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⚠️ Да, удалить", callback_data="forget_yes")], [InlineKeyboardButton(text="↩️ Отмена", callback_data="profile")]]))
    await safe_answer(cb)
@dp.callback_query(F.data == "forget_yes")
async def forget_yes(cb, state):
    uid = cb.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE user_id=?", (uid,)) as c: ads = await c.fetchall()
    rem = 0
    for ad in ads:
        for ch, mid in iter_all_posts(ad):
            try: await bot.unpin_chat_message(chat_id=ch, message_id=mid)
            except Exception: pass
            try: await bot.delete_message(chat_id=ch, message_id=mid); rem += 1
            except Exception: pass
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM listings WHERE user_id=?", (uid,))
        await db.execute("DELETE FROM subscriptions WHERE user_id=?", (uid,))
        await ensure_favorites_table()
        await db.execute("DELETE FROM favorites WHERE user_id=?", (uid,))
        await db.execute("DELETE FROM web_sessions WHERE user_id=?", (uid,))
        await db.execute("DELETE FROM users WHERE user_id=?", (uid,)); await db.commit()
    await state.clear(); await audit(f"🗑 <code>{uid}</code> удалил данные. Постов: {rem}")
    await safe_edit_or_caption(cb.message, f"✅ Удалено.\nПостов: {rem}\n/start — заново.", main_menu_kb()); await safe_answer(cb, "Удалено")
@dp.callback_query(F.data == "subs_menu")
async def cb_subs_menu(cb): await safe_edit_or_caption(cb.message, "🔔 Подписки", subscriptions_menu_kb()); await safe_answer(cb)
@dp.callback_query(F.data == "sub_add")
async def cb_sub_add(cb, state):
    await state.set_state(AdForm.waiting_for_subscription_keyword)
    await safe_edit_or_caption(cb.message, "Ключевое слово (например «iPhone 13»):", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ Назад", callback_data="subs_menu")]]))
    await safe_answer(cb)
@dp.message(AdForm.waiting_for_subscription_keyword, TextAnswer())
async def process_sub_kw(m, state):
    kw = await get_clean_text(m, LIMIT_KEYWORD)
    if kw is None: return
    if len(kw) < 2: await m.answer("Минимум 2 символа."); return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM subscriptions WHERE user_id=?", (m.from_user.id,)) as c:
            if (await c.fetchone())[0] >= MAX_SUBSCRIPTIONS: await m.answer(f"Максимум {MAX_SUBSCRIPTIONS}."); await state.clear(); return
        async with db.execute("SELECT 1 FROM subscriptions WHERE user_id=? AND LOWER(keyword)=LOWER(?)", (m.from_user.id, kw)) as c:
            if await c.fetchone(): await m.answer("Уже есть."); await state.clear(); return
        await db.execute("INSERT INTO subscriptions (user_id, keyword, created_at) VALUES (?,?,?)", (m.from_user.id, kw, utc_now().isoformat())); await db.commit()
    await state.clear(); await m.answer(f"✅ Подписка «{kw}»."); await show_main_menu(m)
@dp.callback_query(F.data == "sub_list")
async def cb_sub_list(cb):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM subscriptions WHERE user_id=? ORDER BY id DESC", (cb.from_user.id,)) as c: subs = await c.fetchall()
    if not subs:
        await safe_edit_or_caption(cb.message, "Нет подписок.", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="➕ Добавить", callback_data="sub_add")], [InlineKeyboardButton(text="↩️ Назад", callback_data="subs_menu")]]))
        await safe_answer(cb); return
    kb = [[InlineKeyboardButton(text=f"❌ {s['keyword']}", callback_data=f"sub_del_{s['id']}")] for s in subs]
    kb.append([InlineKeyboardButton(text="↩️ Назад", callback_data="subs_menu")])
    await safe_edit_or_caption(cb.message, "📋 Подписки:", InlineKeyboardMarkup(inline_keyboard=kb)); await safe_answer(cb)
@dp.callback_query(F.data.startswith("sub_del_"))
async def cb_sub_del(cb):
    try: sid = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM subscriptions WHERE id=? AND user_id=?", (sid, cb.from_user.id)); await db.commit()
    await safe_answer(cb, "Удалено"); await cb_sub_list(cb)
@dp.callback_query(F.data == "help")
async def cb_help(cb):
    await safe_edit_or_caption(cb.message, "❓ Помощь\n📱 @JustTechnic\n👕 @JstBranded\n🎨 @JustArtsell\n📰 @JustNovelty", help_menu_kb()); await safe_answer(cb)
def _hbk(): return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ Назад", callback_data="help")]])
@dp.callback_query(F.data == "help_rules")
async def cb_help_rules(cb):
    await safe_edit_or_caption(cb.message, "📄 Правила\n🚫: запрещённые товары, пиратство, животные, интим, пирамиды, фото из интернета, дубли, спам.\n"
        "⚠️ Дублировать или пересоздавать объявление нельзя — только продлить, снять, поднять в топ или отредактировать.\n"
        "✅: реальные фото 1–10, название, описание, размер/память, цена, город, доставка, раздел.", _hbk()); await safe_answer(cb)
@dp.callback_query(F.data == "help_howto")
async def cb_help_howto(cb):
    await safe_edit_or_caption(cb.message, "❔ Как опубликовать\n1. Опубликовать → тариф\n2. Тип\n3. Раздел→категория (есть «Прочее» — можно написать своё)\n4. Название, размер, описание, цена, город, доставка\n5. Фото 1–10\n6. На модерацию\n/cancel — отмена", _hbk()); await safe_answer(cb)
@dp.callback_query(F.data == "help_reject")
async def cb_help_reject(cb):
    await safe_edit_or_caption(cb.message, f"⚠️ Отказ\nПричины: фото не те, описание неполное, запрещёнка, дубль ≥90%.\nСпоры: {SUPPORT_CONTACT}", _hbk()); await safe_answer(cb)
@dp.callback_query(F.data == "help_privacy")
async def cb_help_privacy(cb):
    await safe_edit_or_caption(cb.message, "🔐 Данные\nХраним: ID, имя, тексты, размеры, цену, город, id платежей.\nКарты не храним.\nУдалить: Профиль → «🗑»", _hbk()); await safe_answer(cb)
@dp.message(F.successful_payment)
async def on_successful_payments(m, state):
    pay = m.successful_payment; pl = pay.invoice_payload or ""; cid = pay.telegram_payment_charge_id; uid = m.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT 1 FROM payments WHERE charge_id=?", (cid,)) as c:
            if await c.fetchone(): log("dup charge"); return
    owns = pl in (f"pub_{uid}", f"verify_{uid}") or re.fullmatch(rf"renew_\d+_{uid}", pl) or re.fullmatch(rf"promote_\d+_{uid}", pl) or re.fullmatch(rf"pkg_\d+_{uid}", pl) or re.fullmatch(rf"relist_\d+_{uid}", pl)
    if not owns:
        await flag_suspicious("payload"); await audit(f"🚨 Чужой payload <code>{uid}</code>"); return
    ver, fail = False, False
    try:
        txs = await bot.get_star_transactions(limit=100); ver = any(t.id == cid for t in txs.transactions)
    except Exception as e: fail = True; log("star tx:", e)
    if not ver and not fail:
        await flag_suspicious("платёж"); await bot.send_message(ADMIN_ID, f"🚨 Поддельный платёж <code>{uid}</code>"); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO payments (charge_id, user_id, payload, amount, created_at) VALUES (?,?,?,?,?)", (cid, uid, pl, pay.total_amount, utc_now().isoformat())); await db.commit()
    await audit(f"💳 <code>{uid}</code> {pay.total_amount}⭐️ <code>{escape_html(pl)}</code>")
    if pl.startswith("pkg_"):
        try:
            p = pl.split("_"); cnt, up = int(p[1]), int(p[2])
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (up, utc_now().isoformat()))
                await db.execute("UPDATE users SET post_balance=post_balance+? WHERE user_id=?", (cnt, up)); await db.commit()
                async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (up,)) as c: tot = (await c.fetchone())[0]
            await m.answer(f"✅ Пакет {cnt} активирован.\nБаланс: {tot}.")
        except Exception as e: log("pkg:", e); await m.answer(f"❌ {SUPPORT_CONTACT}")
        return
    if pl.startswith("relist_"):
        lid = int(pl.split("_")[1]) if pl.count("_") >= 2 else 0
        ok = await relist_activate(lid, uid, cid)
        await m.answer("✅ Объявление перевыставлено на 7 дней." if ok else f"❌ Лот не найден. {SUPPORT_CONTACT}"); return
    if pl.startswith("promote_"):
        lid = int(pl.split("_")[1]) if pl.count("_") >= 2 else 0
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, uid)) as c: ad = await c.fetchone()
        if not ad: await m.answer(f"Не найдено. {SUPPORT_CONTACT}"); return
        until = (utc_now()+timedelta(days=7)).isoformat(); cap = await rebuild_caption(ad, promoted=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE listings SET is_promoted=1, promoted_until=?, full_caption=? WHERE id=?", (until, cap, lid)); await db.commit()
        await pin_first_posts(ad); await m.answer("✅ В топе на 7 дней."); return
    if pl.startswith("verify_"):
        await mark_verified(uid); await m.answer("✅ Верификация подтверждена!"); return
    if pl.startswith("renew_"):
        lid = int(pl.split("_")[1]) if pl.count("_") >= 2 else 0
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, uid)) as c: ad = await c.fetchone()
        if not ad: await m.answer(f"Не найдено. {SUPPORT_CONTACT}"); return
        cap = await rebuild_caption(ad, status="АКТУАЛЬНО"); ne = (utc_now()+timedelta(days=7)).isoformat()
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE listings SET status='ACTIVE', is_trial=0, expires_at=?, reserved_until=NULL, charge_id=?, full_caption=? WHERE id=?", (ne, cid, cap, lid)); await db.commit()
        await m.answer("✅ Продлено на 7 дней."); await state.update_data(paid_context=None, renew_lot_id=None); return
    d = await state.get_data(); sd = d.get("site_draft")
    if sd:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM site_drafts WHERE id=? AND user_id=?", (sd, uid)) as c: dr = await c.fetchone()
        if dr and dr["status"] == "AWAITING_PAY":
            data = json.loads(dr["data"])
            photos = await get_site_photos(DB_PATH, "draft", sd)
            async with aiosqlite.connect(DB_PATH) as db:
                cur = await db.execute("INSERT INTO listings (user_id, ad_type, section, category, subcategory, model, memory, description, price, city, delivery, photos, status, created_at, expires_at, is_trial) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (uid, "sell", data.get("section"), data.get("category"), "", data.get("model"), data.get("memory") or "—",
                     data.get("description"), data.get("price"), data.get("city"), data.get("delivery"), "",
                     "PENDING_MODERATION", utc_now().isoformat(), (utc_now() + timedelta(days=7)).isoformat(), 0))
                lid = cur.lastrowid
                for i, (b, mime) in enumerate(photos):
                    await db.execute("INSERT INTO site_photos (owner, owner_id, idx, data, mime) VALUES (?,?,?,?,?)", ("listing", lid, i, b, mime))
                await db.execute("UPDATE site_drafts SET status='PAID' WHERE id=?", (sd,))
                await db.commit()
            if APP_REF: await send_moderation_card(APP_REF, lid, uid, note=" · оплачено")
            await m.answer("✅ Оплата получена, объявление ушло на модерацию.\n\n" + NO_DUP_WARN)
            await state.update_data(paid_context=None, site_draft=None, moderation_sent=True)
            return
    await state.update_data(is_trial=False, paid=True, charge_id=cid, moderation_sent=False)
    await m.answer("✅ Оплата получена!\n" + FORM_INTRO, reply_markup=ad_type_kb())
# ============ ЧАСТЬ 4/7 ============
async def news_enabled():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT value FROM news_settings WHERE key='enabled'") as c: r = await c.fetchone()
    return (r[0] if r else "1") == "1"
async def news_set_enabled(f):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO news_settings (key, value) VALUES ('enabled',?)", ("1" if f else "0",)); await db.commit()
async def _news_http(url, max_bytes=3_000_000, referer=None):
    h = {"User-Agent": NEWS_BROWSER_UA, "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
         "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/*;q=0.8,*/*;q=0.7"}
    if referer: h["Referer"] = referer
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=NEWS_HTTP_TIMEOUT), headers=h) as s:
        async with s.get(url, allow_redirects=True) as r:
            if r.status != 200: raise RuntimeError(f"HTTP {r.status}")
            ct = (r.headers.get("Content-Type") or "").lower(); fu = str(r.url); buf = bytearray()
            async for ch in r.content.iter_chunked(65536):
                buf.extend(ch)
                if len(buf) >= max_bytes: break
            return bytes(buf), ct, fu
def _news_decode_gnews(url):
    if "news.google.com" not in url or "/articles/" not in url: return ""
    try:
        import base64
        tok = url.split("/articles/")[1].split("?")[0]
        raw = base64.urlsafe_b64decode(tok + "=" * (-len(tok) % 4))
        m = re.search(rb"https?://[^\x00-\x20\x7f\"'<>\\]+", raw)
        if m:
            c = m.group(0).decode("utf-8", "ignore")
            if "news.google.com" not in c: return c
    except Exception: pass
    return ""
async def _news_resolve_url(url):
    if "news.google.com" not in url: return url
    d = _news_decode_gnews(url)
    if d: return d
    try:
        raw, _, fu = await _news_http(url, max_bytes=400_000)
        if "news.google.com" not in fu: return fu
        t = raw.decode("utf-8", "ignore")
        for pat in (r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', r'property=["\']og:url["\'][^>]*content=["\']([^"\']+)',
                    r'content=["\']([^"\']+)["\'][^>]*property=["\']og:url', r'data-n-au=["\']([^"\']+)',
                    r'<a[^>]+href=["\'](https?://(?!news\.google\.com)[^"\']+)["\']'):
            m = re.search(pat, t, re.I)
            if m:
                c = _htmlmod.unescape(m.group(1))
                if c.startswith("http") and "news.google.com" not in c: return c
    except Exception: pass
    return url
def _news_img_candidates(html, base):
    out = []
    def add(u):
        if not u: return
        u = _htmlmod.unescape(u.strip())
        if u.startswith("//"): u = "https:" + u
        elif not u.startswith("http"): u = urljoin(base, u)
        if u.startswith("http") and u not in out: out.append(u)
    for pat in (r'property=["\']og:image:secure_url["\'][^>]*content=["\']([^"\']+)', r'property=["\']og:image["\'][^>]*content=["\']([^"\']+)',
                r'content=["\']([^"\']+)["\'][^>]*property=["\']og:image', r'name=["\']twitter:image(?::src)?["\'][^>]*content=["\']([^"\']+)',
                r'content=["\']([^"\']+)["\'][^>]*name=["\']twitter:image', r'itemprop=["\']image["\'][^>]*content=["\']([^"\']+)',
                r'<link[^>]+rel=["\']image_src["\'][^>]+href=["\']([^"\']+)'):
        for m in re.finditer(pat, html, re.I): add(m.group(1))
    for m in re.finditer(r'"image"\s*:\s*(\[[^\]]*\]|"[^"]+"|\{[^}]*\})', html, re.I):
        for u in re.findall(r'https?://[^"\\\s]+', m.group(1)): add(u)
    for m in re.finditer(r'<img[^>]+>', html, re.I):
        tag = m.group(0)
        for at in ("data-src","data-lazy-src","data-original","data-echo","src"):
            mm = re.search(rf'{at}=["\']([^"\']+)["\']', tag, re.I)
            if mm: add(mm.group(1)); break
        mm = re.search(r'srcset=["\']([^"\']+)["\']', tag, re.I)
        if mm:
            ps = [p.strip().split(" ")[0] for p in mm.group(1).split(",") if p.strip()]
            if ps: add(ps[-1])
    return out
async def _news_article_images(url):
    try: raw, ct, fu = await _news_http(url, max_bytes=2_500_000)
    except Exception: return []
    return _news_img_candidates(raw.decode("utf-8", "ignore"), fu) if "html" in ct else []
async def _news_download_image(url, referer=None):
    if not url: return None
    if url.startswith("//"): url = "https:" + url
    if not url.lower().startswith(("http://", "https://")): return None
    low = url.lower().split("?")[0]
    if low.endswith((".svg",".ico",".heic",".heif",".tif",".tiff",".bmp")): return None
    if any(w in low for w in NEWS_IMG_SKIP): return None
    if any(d in low for d in ("google", "gstatic", "ggpht", "googleusercontent")): return None
    try: data, _, _ = await _news_http(url, max_bytes=NEWS_IMG_MAX, referer=referer)
    except Exception: return None
    if not data or len(data) < 5000: return None
    if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or (data[:4] == b"RIFF" and data[8:12] == b"WEBP") or data[:6] in (b"GIF87a", b"GIF89a"): return data
    return None
def _topic_placeholder(topic):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    cfg = NEWS_TOPICS.get(topic, {})
    W, H = 1200, 800
    colors = {"tech": ((21, 51, 201), (53, 224, 255)),
              "fashion": ((190, 24, 93), (255, 180, 61)),
              "art": ((124, 92, 255), (53, 224, 255)),
              "world": ((11, 61, 46), (61, 220, 151))}
    c1, c2 = colors.get(topic, ((21, 51, 201), (53, 224, 255)))
    im = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=(int(c1[0] + (c2[0] - c1[0]) * t),
                                      int(c1[1] + (c2[1] - c1[1]) * t),
                                      int(c1[2] + (c2[2] - c1[2]) * t)))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.ellipse((W - 500, -200, W + 200, 500), fill=(255, 255, 255, 26))
    od.ellipse((-200, H - 400, 400, H + 200), fill=(255, 255, 255, 20))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)
    def font(sz):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            try: return ImageFont.truetype(p, sz)
            except Exception: continue
        try: return ImageFont.load_default(size=sz)
        except Exception: return ImageFont.load_default()
    d.text((80, 120), cfg.get("tag", ""), font=font(44), fill=(255, 255, 255))
    d.text((80, 300), cfg.get("name", "Новости").upper(), font=font(110), fill=(255, 255, 255))
    d.text((80, 450), "JustTrade · Новости", font=font(44), fill=(235, 240, 255))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
    return buf.getvalue()
async def _stock_image(topic):
    en = {"tech": ["smartphone", "laptop computer", "headphones", "circuit board"],
          "fashion": ["dress fashion", "fashion show runway", "coat clothing", "handbag leather", "sneakers"],
          "art": ["oil painting", "sculpture marble", "art gallery exhibition", "museum painting", "fresco"],
          "world": ["galaxy stars", "telescope observatory", "archaeology excavation", "laboratory scientist", "dinosaur skeleton", "ocean wave"]}
    kws = en.get(topic, []) + TOPIC_IMAGE_KEYWORDS.get(topic, [])
    hdr = {"User-Agent": "JustTradeNewsBot/1.0 (https://t.me/justtradegroup_bot; contact @justtechnic1)",
           "Accept": "application/json"}
    for kw in kws:
        try:
            api = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch="
                   f"{quote(kw + ' filetype:bitmap')}&gsrlimit=8&gsrnamespace=6&prop=imageinfo&iiprop=url|size|mime&format=json")
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20), headers=hdr) as s:
                async with s.get(api) as r:
                    if r.status != 200: continue
                    js = await r.json(content_type=None)
            pages = ((js.get("query") or {}).get("pages") or {})
            for pg in pages.values():
                ii = (pg.get("imageinfo") or [{}])[0]
                u = ii.get("url") or ""; mime = ii.get("mime") or ""
                w, h = ii.get("width") or 0, ii.get("height") or 0
                lw = u.lower()
                if not u.startswith("http"): continue
                if mime and mime not in ("image/jpeg", "image/png", "image/webp"): continue
                if any(b in lw for b in ("logo", "icon", "flag", "emblem", "signature", "map", "diagram", "chart")): continue
                if w and h and (w < 400 or h < 300): continue
                img = await _news_download_image(u, referer="https://commons.wikimedia.org/")
                if img: return img
        except Exception:
            pass
    return None
async def _news_fallback_photo(topic):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT file_id FROM news_photos WHERE topic=? ORDER BY RANDOM() LIMIT 1", (topic,)) as c: r = await c.fetchone()
    return r[0] if r else None
def _gnews(q):
    return "https://news.google.com/rss/search?q=" + quote(q) + "&hl=ru&gl=RU&ceid=RU:ru"
def _news_dt(v):
    if not v: return utc_now()
    try: return parsedate_to_datetime(v).replace(tzinfo=None)
    except Exception: pass
    try: return datetime.fromisoformat(v.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception: return utc_now()
def news_caption(row, preview=False):
    cfg = NEWS_TOPICS.get(row_get(row, "topic", ""), {})
    tags = f"{cfg.get('tag', '')} {NEWS_COMMON_TAG}".strip()
    title = escape_html(row_get(row, "title", ""))
    summary = escape_html(row_get(row, "summary", ""))
    url = str(row_get(row, "url", "")).replace('"', "%22")
    src = escape_html(row_get(row, "source", "источник"))
    def build(sm):
        nts, nsm = _norm_cmp(_strip_tags(title)), _norm_cmp(_strip_tags(sm))
        if nts and nsm and (nsm.startswith(nts) or (len(nts) > 24 and nsm.startswith(nts[:len(nts) - 10]))):
            sm = ""
        body = f"{tags}\n{cfg.get('icon','📰')} {title}"
        if sm: body += f"\n{sm}"
        body += f"\n🔗 <a href=\"{escape_html(url)}\">Читать — {src}</a>"
        return (f"📰 Черновик · {cfg.get('name','')}\n{body}") if preview else body
    body = build(summary)
    if tg_len(_strip_tags(body)) > MAX_CAPTION:
        over = tg_len(_strip_tags(body)) - MAX_CAPTION + 1
        summary = summary[:max(0, len(summary) - over)].rstrip() + "…"
        body = build(summary)
    return body
def news_kb(did, topic):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Опубликовать", callback_data=f"news_ok_{did}")],
        [InlineKeyboardButton(text="✏️ Правки", callback_data=f"news_edit_{did}"),
         InlineKeyboardButton(text="❌ Отклонить", callback_data=f"news_no_{did}")],
        [InlineKeyboardButton(text="🔄 Другая", callback_data=f"news_more_{topic}")]])
async def news_collect(topic, want=NEWS_PER_TOPIC):
    cfg = NEWS_TOPICS[topic]
    urls = list(cfg["feeds"]) + [_gnews(q) for q in cfg["queries"]]
    pool = []
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT guid FROM news_seen") as c:
            seen = {r[0] for r in await c.fetchall()}
    st = set()
    for u in urls:
        try:
            raw, _, _ = await _news_http(u)
        except Exception as e:
            log(f"feed {u}:", e); continue
        try:
            root = ET.fromstring(raw)
        except Exception:
            continue
        for it in root.iter("item"):
            ti = re.sub(r"(?s)<[^>]+>", " ", _htmlmod.unescape(it.findtext("title") or "")).strip()
            lk = (it.findtext("link") or "").strip()
            if not ti or not lk: continue
            desc_raw = it.findtext("description") or it.findtext("content:encoded", namespaces=NEWS_NS) or ""
            desc = re.sub(r"(?s)<[^>]+>", " ", _htmlmod.unescape(desc_raw)).strip()
            desc = re.sub(r"\s+", " ", desc).strip()
            nd, nt = _norm_cmp(desc), _norm_cmp(ti)
            if nt and nd.startswith(nt):
                desc = ""
            elif nt and len(nt) > 24 and nd.startswith(nt[:len(nt) - 10]):
                desc = ""
            if desc and len(desc) < 40:
                desc = ""
            blob = (ti + " " + desc).lower()
            if any(w in blob for w in NEWS_BLOCK_WORDS): continue
            gd = (it.findtext("guid") or lk or ti).strip()
            if gd in seen: continue
            nm = re.sub(r"[^\w]+", "", ti.lower())[:80]
            if nm in st: continue
            img = ""
            en = it.find("enclosure")
            if en is not None and (en.get("type") or "").startswith("image"):
                img = en.get("url") or ""
            if not img:
                for tg in ("media:content", "media:thumbnail"):
                    el = it.find(tg, NEWS_NS)
                    if el is not None and el.get("url"):
                        img = el.get("url"); break
            if not img:
                mm = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc_raw or "", re.I)
                if mm: img = _htmlmod.unescape(mm.group(1))
            st.add(nm)
            pool.append({"title": ti[:NEWS_TITLE_MAX], "summary": desc[:NEWS_SUMMARY_MAX], "url": lk,
                         "source": urlparse(lk).netloc.replace("www.", ""), "guid": gd, "img": img,
                         "dt": _news_dt(it.findtext("pubDate") or "")})
    pool.sort(key=lambda x: (bool(x.get("img")), "news.google.com" not in x["url"], x["dt"]), reverse=True)
    picked = []
    for it in pool[:want * 8]:
        if len(picked) >= want: break
        pu = await _news_resolve_url(it["url"])
        ib = None
        if it.get("img"):
            ib = await _news_download_image(it["img"], referer=pu)
        if not ib and "news.google.com" not in pu:
            for c in (await _news_article_images(pu))[:6]:
                ib = await _news_download_image(c, referer=pu)
                if ib: break
        if not ib: ib = await _stock_image(topic)
        if not ib: ib = _topic_placeholder(topic)
        fb = None if ib else await _news_fallback_photo(topic)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR IGNORE INTO news_seen (guid, topic, created_at) VALUES (?,?,?)",
                             (it["guid"], topic, utc_now().isoformat())); await db.commit()
        picked.append({**it, "url": pu, "bytes": ib, "fallback": fb})
    return picked
async def news_send_draft(topic, item):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("INSERT INTO news_drafts (topic, title, summary, url, source, status, created_at) VALUES (?,?,?,?,?,'PENDING',?)",
            (topic, item["title"], item["summary"], item["url"], item["source"], utc_now().isoformat()))
        await db.commit()
        did = cur.lastrowid
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM news_drafts WHERE id=?", (did,)) as c: row = await c.fetchone()
    cap, kb = news_caption(row, True), news_kb(did, topic)
    if item.get("bytes"):
        msg = await bot.send_photo(ADMIN_ID, photo=BufferedInputFile(item["bytes"], filename="news.jpg"),
                                   caption=cap, parse_mode="HTML", reply_markup=kb)
        fid = msg.photo[-1].file_id
    elif item.get("fallback"):
        msg = await bot.send_photo(ADMIN_ID, photo=item["fallback"], caption=cap, parse_mode="HTML", reply_markup=kb)
        fid = item["fallback"]
    else:
        msg = await bot.send_message(ADMIN_ID, cap + "\n\n⚠️ Фото не найдено. Можно опубликовать текстом или добавить своё через /newsphoto.", parse_mode="HTML", reply_markup=kb)
        fid = None
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE news_drafts SET image_file_id=?, admin_message_id=? WHERE id=?",
                         (fid, msg.message_id, did)); await db.commit()
    return did
async def news_run():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM news_drafts WHERE status='PENDING'") as c:
            pend = (await c.fetchone())[0]
    if pend >= NEWS_MAX_PENDING: return f"⏸ Черновиков: {pend}. Разберите их: /news_pending"
    rep = []
    for topic, cfg in NEWS_TOPICS.items():
        try:
            items = await news_collect(topic)
        except Exception as e:
            log(f"collect {topic}:", e); rep.append(f"{cfg['icon']} ошибка"); continue
        if not items: rep.append(f"{cfg['icon']} свежих нет"); continue
        for it in items:
            try:
                d = await news_send_draft(topic, it); rep.append(f"{cfg['icon']} #{d}")
            except Exception as e: log("send_draft:", e); rep.append(f"{cfg['icon']} ошибка")
    return "\n".join(rep)
async def news_loop():
    await asyncio.sleep(30)
    while True:
        try:
            if await news_enabled(): await news_run()
        except Exception as e: log("news_loop:", e)
        await asyncio.sleep(NEWS_INTERVAL)
async def _news_get(did):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM news_drafts WHERE id=?", (did,)) as c: return await c.fetchone()
@dp.callback_query(F.data.startswith("news_ok_"))
async def cb_news_ok(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: did = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    row = await _news_get(did)
    if not row or row_get(row, "status") != "PENDING": await safe_answer(cb, "Недоступен.", show_alert=True); return
    try:
        if row_get(row, "image_file_id"):
            sent = await bot.send_photo(NEWS_CHANNEL, photo=row["image_file_id"], caption=news_caption(row, False), parse_mode="HTML")
        else:
            sent = await bot.send_message(NEWS_CHANNEL, news_caption(row, False), parse_mode="HTML")
    except Exception:
        await safe_answer(cb, "Не опубликовано.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE news_drafts SET status='PUBLISHED', channel_message_id=? WHERE id=?", (sent.message_id, did)); await db.commit()
    link = f"https://t.me/{NEWS_CHANNEL.lstrip('@')}/{sent.message_id}"; await audit(f"📰 #{did} → {link}")
    try:
        await cb.message.edit_caption(caption=news_caption(row, True) + f"\n✅ <a href=\"{link}\">Опубликовано</a>", parse_mode="HTML", reply_markup=None)
    except Exception:
        try: await cb.message.edit_reply_markup(reply_markup=None)
        except Exception: pass
    await safe_answer(cb, "Опубликовано")
@dp.callback_query(F.data.startswith("news_no_"))
async def cb_news_no(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: did = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE news_drafts SET status='REJECTED' WHERE id=?", (did,)); await db.commit()
    try: await cb.message.edit_reply_markup(reply_markup=None)
    except Exception: pass
    await safe_answer(cb, "Отклонено")
@dp.callback_query(F.data.startswith("news_more_"))
async def cb_news_more(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    t = cb.data.replace("news_more_", "", 1)
    if t not in NEWS_TOPICS: await safe_answer(cb, "Неизвестно.", show_alert=True); return
    await safe_answer(cb, "Ищу…")
    items = await news_collect(t)
    if not items: await bot.send_message(ADMIN_ID, f"{NEWS_TOPICS[t]['icon']} Свежих нет."); return
    await news_send_draft(t, items[0])
@dp.callback_query(F.data.startswith("news_edit_"))
async def cb_news_edit(cb, state):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: did = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    row = await _news_get(did)
    if not row or row_get(row, "status") != "PENDING": await safe_answer(cb, "Недоступен.", show_alert=True); return
    await state.set_state(NewsEdit.waiting_text); await state.update_data(news_draft_id=did)
    await cb.message.answer("✏️ 1 строка — заголовок, остальное — описание.\n/cancel — отмена"); await safe_answer(cb)
@dp.message(NewsEdit.waiting_text, F.text, F.from_user.id == ADMIN_ID)
async def news_edit_text(m, state):
    did = (await state.get_data()).get("news_draft_id"); raw = (m.text or "").strip()
    if not raw: await m.answer("Пусто."); return
    p = raw.split("\n", 1); ti = p[0].strip()[:NEWS_TITLE_MAX]; su = (p[1].strip() if len(p) > 1 else ti)[:NEWS_SUMMARY_MAX]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE news_drafts SET title=?, summary=? WHERE id=?", (ti, su, did)); await db.commit()
    row = await _news_get(did); await state.clear()
    if not row: await m.answer("❌ Исчез."); return
    try:
        await bot.edit_message_caption(chat_id=ADMIN_ID, message_id=row_get(row, "admin_message_id"),
                                       caption=news_caption(row, True), parse_mode="HTML", reply_markup=news_kb(did, row["topic"]))
        await m.answer("✅ Обновлён.")
    except Exception:
        if row_get(row, "image_file_id"):
            await bot.send_photo(ADMIN_ID, photo=row["image_file_id"], caption=news_caption(row, True), parse_mode="HTML", reply_markup=news_kb(did, row["topic"]))
        else:
            await bot.send_message(ADMIN_ID, news_caption(row, True), parse_mode="HTML", reply_markup=news_kb(did, row["topic"]))
        await m.answer("✅ Выше.")
def news_photo_kb():
    kb = [[InlineKeyboardButton(text=f"{c['icon']} {c['name']}", callback_data=f"nph_{t}")] for t, c in NEWS_TOPICS.items()]
    kb.append([InlineKeyboardButton(text="📋 Мои фото", callback_data="nph_list")])
    return InlineKeyboardMarkup(inline_keyboard=kb)
@dp.message(Command("newsphoto"))
async def cmd_newsphoto(m):
    if m.from_user.id != ADMIN_ID: return
    await m.answer("🖼 Резервные фото", reply_markup=news_photo_kb())
@dp.callback_query(F.data.startswith("nph_"))
async def cb_newsphoto(cb, state):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    k = cb.data.replace("nph_", "", 1)
    if k == "list":
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM news_photos ORDER BY topic, id") as c: rows = await c.fetchall()
        if not rows: await cb.message.answer("Нет фото.", reply_markup=news_photo_kb()); await safe_answer(cb); return
        kb = [[InlineKeyboardButton(text=f"❌ {NEWS_TOPICS.get(r['topic'], {}).get('name', r['topic'])} #{r['id']}", callback_data=f"nphdel_{r['id']}")] for r in rows]
        await cb.message.answer(f"🖼 {len(rows)}", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb)); await safe_answer(cb); return
    if k not in NEWS_TOPICS: await safe_answer(cb, "Неизвестно.", show_alert=True); return
    await state.set_state(NewsEdit.waiting_photo); await state.update_data(news_photo_topic=k)
    await cb.message.answer(f"{NEWS_TOPICS[k]['icon']} Пришлите фото. /cancel"); await safe_answer(cb)
@dp.message(NewsEdit.waiting_photo, F.photo, F.from_user.id == ADMIN_ID)
async def news_photo_receive(m, state):
    t = (await state.get_data()).get("news_photo_topic")
    if t not in NEWS_TOPICS: await state.clear(); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO news_photos (topic, file_id, created_at) VALUES (?,?,?)",
                         (t, m.photo[-1].file_id, utc_now().isoformat())); await db.commit()
    await m.answer("✅ Сохранено.")
@dp.callback_query(F.data.startswith("nphdel_"))
async def cb_nphdel(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: pid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM news_photos WHERE id=?", (pid,)); await db.commit()
    await safe_answer(cb, "Удалено")
@dp.message(Command("news_pending"))
async def cmd_news_pending(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM news_drafts WHERE status='PENDING' ORDER BY id") as c:
            rows = await c.fetchall()
    if not rows:
        await m.answer("📰 Ожидающих черновиков нет."); return
    await m.answer(f"📰 Ожидают решения: {len(rows)}. Пересылаю карточки…")
    n = 0
    for row in rows:
        did = row["id"]; topic = row["topic"]
        cap = news_caption(row, True); kb = news_kb(did, topic)
        try:
            if row_get(row, "image_file_id"):
                msg = await bot.send_photo(ADMIN_ID, photo=row["image_file_id"], caption=cap, parse_mode="HTML", reply_markup=kb)
            else:
                msg = await bot.send_message(ADMIN_ID, cap, parse_mode="HTML", reply_markup=kb)
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("UPDATE news_drafts SET admin_message_id=? WHERE id=?", (msg.message_id, did)); await db.commit()
            n += 1; await asyncio.sleep(0.4)
        except Exception as e:
            log("news_pending resend:", e)
    await m.answer(f"✅ Переслано карточек: {n}/{len(rows)}. Решайте кнопками ✅ / ❌.")
@dp.message(Command("news_reset"))
async def cmd_news_reset(m):
    if m.from_user.id != ADMIN_ID: return
    parts = (m.text or "").split(maxsplit=1)
    mode = parts[1].strip().lower() if len(parts) > 1 else ""
    if mode not in ("seen", "rejected", "all"):
        async with aiosqlite.connect(DB_PATH) as db:
            async def cnt(q):
                async with db.execute(q) as c: return (await c.fetchone())[0]
            seen = await cnt("SELECT COUNT(*) FROM news_seen")
            rej = await cnt("SELECT COUNT(*) FROM news_drafts WHERE status='REJECTED'")
            pend = await cnt("SELECT COUNT(*) FROM news_drafts WHERE status='PENDING'")
        await m.answer(f"📰 Сброс новостей\nВидено: {seen}\nОтклонено: {rej}\nОжидают: {pend}\n\n"
                       "/news_reset seen — очистить память виденных\n"
                       "/news_reset rejected — вернуть отклонённые черновики\n"
                       "/news_reset all — оба действия")
        return
    rep = []
    if mode in ("seen", "all"):
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("DELETE FROM news_seen"); await db.commit()
            rep.append(f"🧹 Память виденных очищена: {cur.rowcount}")
    if mode in ("rejected", "all"):
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM news_drafts WHERE status='REJECTED' ORDER BY id") as c:
                rows = await c.fetchall()
            await db.execute("UPDATE news_drafts SET status='PENDING' WHERE status='REJECTED'"); await db.commit()
        n = 0
        for row in rows:
            did = row["id"]; topic = row["topic"]
            cap = news_caption(row, True); kb = news_kb(did, topic)
            try:
                if row_get(row, "image_file_id"):
                    msg = await bot.send_photo(ADMIN_ID, photo=row["image_file_id"], caption=cap, parse_mode="HTML", reply_markup=kb)
                else:
                    msg = await bot.send_message(ADMIN_ID, cap, parse_mode="HTML", reply_markup=kb)
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE news_drafts SET admin_message_id=? WHERE id=?", (msg.message_id, did)); await db.commit()
                n += 1; await asyncio.sleep(0.4)
            except Exception as e:
                log("news_reset resend:", e)
        rep.append(f"↩️ Возвращено черновиков: {n}")
    await m.answer("\n".join(rep) + "\n\nТеперь /news соберёт свежие.")
@dp.message(Command("news"))
async def cmd_news(m):
    if m.from_user.id != ADMIN_ID: return
    st = await m.answer("📰 Собираю…"); rep = await news_run()
    try: await st.edit_text("📰 Готово\n" + escape_html(rep))
    except Exception: await m.answer(rep)
@dp.message(Command("news_on"))
async def cmd_news_on(m):
    if m.from_user.id != ADMIN_ID: return
    await news_set_enabled(True); await m.answer("🟢 Автосбор вкл.")
@dp.message(Command("news_off"))
async def cmd_news_off(m):
    if m.from_user.id != ADMIN_ID: return
    await news_set_enabled(False); await m.answer("🔴 Выкл.")
@dp.message(Command("news_stats"))
async def cmd_news_stats(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        async def cnt(s):
            async with db.execute(s) as c: return (await c.fetchone())[0]
        pd = await cnt("SELECT COUNT(*) FROM news_drafts WHERE status='PENDING'")
        pb = await cnt("SELECT COUNT(*) FROM news_drafts WHERE status='PUBLISHED'")
        rj = await cnt("SELECT COUNT(*) FROM news_drafts WHERE status='REJECTED'")
    await m.answer(f"📰 {NEWS_CHANNEL}\n{'🟢' if await news_enabled() else '🔴'}\n🕓{pd} ✅{pb} ❌{rj}")
# ============ ЧАСТЬ 5/7 ============
@dp.message(Command("stats"))
async def cmd_stats(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        async def cnt(s):
            async with db.execute(s) as c: return (await c.fetchone())[0]
        tot = await cnt("SELECT COUNT(*) FROM listings"); act = await cnt("SELECT COUNT(*) FROM listings WHERE status='ACTIVE'")
        res = await cnt("SELECT COUNT(*) FROM listings WHERE status='RESERVED'"); sold = await cnt("SELECT COUNT(*) FROM listings WHERE status='SOLD'")
        pend = await cnt("SELECT COUNT(*) FROM listings WHERE status='PENDING_MODERATION'"); promo = await cnt("SELECT COUNT(*) FROM listings WHERE is_promoted=1")
        usr = await cnt("SELECT COUNT(*) FROM users"); blk = await cnt("SELECT COUNT(*) FROM users WHERE blocked=1")
        ban = await cnt("SELECT COUNT(*) FROM users WHERE banned=1"); sub = await cnt("SELECT COUNT(*) FROM subscriptions")
        pay = await cnt("SELECT COUNT(*) FROM payments"); await ensure_favorites_table()
        fav = await cnt("SELECT COUNT(*) FROM favorites"); nw = await cnt("SELECT COUNT(*) FROM news_drafts WHERE status='PUBLISHED'")
        rv = await cnt("SELECT COUNT(*) FROM reviews WHERE status='APPROVED'"); dl = await cnt("SELECT COUNT(*) FROM deals WHERE status='COMPLETED'")
    await m.answer(f"📊 Статистика\n👥 {usr} (🚫{blk}, ⛔{ban})\n📦 {tot}\n🟢 {act}\n🔒 {res}\n🕓 {pend}\n🔴 {sold}\n🔥 {promo}\n🔔 {sub}\n⭐️ избранное {fav}\n💳 {pay}\n🤝 сделок {dl}\n⭐️ отзывов {rv}\n📰 {nw}")
@dp.message(Command("dbcheck"))
async def cmd_dbcheck(m):
    if m.from_user.id != ADMIN_ID: return
    await ensure_favorites_table()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name") as c:
            tabs = [r[0] for r in await c.fetchall()]
        out = []
        for t in ("favorites","listings","users","subscriptions","payments","deals","reviews","listing_stats","web_sessions","web_pending","site_photos","site_assets","chats","chat_messages","site_drafts","web_ledger"):
            n = 0
            if t in tabs:
                async with db.execute(f"SELECT COUNT(*) FROM {t}") as c: n = (await c.fetchone())[0]
            out.append(f"{'✅' if t in tabs else '❌'} {t}: {n}")
    await m.answer("🗂 Таблицы\n" + "\n".join(out))
@dp.message(Command("fix_buttons"))
async def cmd_fix_buttons(m):
    if not await require_sudo(m): return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE status IN ('ACTIVE','RESERVED') ORDER BY id") as c: ads = await c.fetchall()
    st = await m.answer(f"🔘 Кнопки: 0/{len(ads)}"); ok = fail = 0
    for i, ad in enumerate(ads, 1):
        o, f = await ensure_save_kb(ad); ok += o; fail += f
        await asyncio.sleep(1.0)
        if i % 10 == 0:
            try: await st.edit_text(f"🔘 Кнопки: {i}/{len(ads)}")
            except Exception: pass
    await audit(f"🔘 fix_buttons: {ok}/{fail}"); await m.answer(f"✅ Кнопок: {ok}\nОшибок: {fail}")
@dp.message(Command("check_ads"))
async def cmd_check_ads(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT id, model, section, status, channel FROM listings ORDER BY id DESC LIMIT 30") as c: rows = await c.fetchall()
    if not rows: await m.answer("Нет объявлений."); return
    await m.answer("<pre>" + escape_html("\n".join(f"#{r['id']} | {(row_get(r,'model','') or '')[:25]} | {get_section(r)} | {row_get(r,'status','')} | {row_get(r,'channel','')}" for r in rows)) + "</pre>", parse_mode="HTML")
@dp.message(Command("dbinfo"))
async def cmd_dbinfo(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM listings") as c: tot = (await c.fetchone())[0]
        async with db.execute("PRAGMA integrity_check") as c: integ = (await c.fetchone())[0]
    sz = os.path.getsize(DB_PATH)//1024 if os.path.exists(DB_PATH) else 0
    await m.answer(f"📦 {tot}\n💾 {sz} КБ\n🔎 {escape_html(integ)}")
@dp.message(Command("users"))
async def cmd_users(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split(maxsplit=1); sr = p[1].strip() if len(p) > 1 else ""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        sql = "SELECT user_id, first_seen, verified, blocked, banned, post_balance FROM users" + (" WHERE CAST(user_id AS TEXT) LIKE ?" if sr else "") + " ORDER BY first_seen DESC LIMIT 30"
        async with db.execute(sql, (f"%{sr}%",) if sr else ()) as c: rows = await c.fetchall()
    if not rows: await m.answer("Не найдено."); return
    await m.answer("👥\n<pre>" + escape_html("\n".join(f"{r['user_id']} {'✅' if row_get(r,'verified',0) else '  '}{'🚫' if row_get(r,'blocked',0) else '  '}{'⛔' if row_get(r,'banned',0) else '  '} | 📦{row_get(r,'post_balance',0)} | {(row_get(r,'first_seen','') or '—')[:10]}" for r in rows)) + "</pre>", parse_mode="HTML")
@dp.message(Command("ban"))
async def cmd_ban(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split(maxsplit=2)
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/ban user_id [причина]"); return
    uid, rs = int(p[1]), (p[2].strip() if len(p) > 2 else "нарушение правил")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (uid, utc_now().isoformat()))
        await db.execute("UPDATE users SET banned=1, ban_reason=? WHERE user_id=?", (rs, uid))
        await db.execute("DELETE FROM web_sessions WHERE user_id=?", (uid,)); await db.commit()
    await audit(f"⛔ <code>{uid}</code>: {escape_html(rs)}"); await m.answer(f"⛔ <code>{uid}</code> забанен.")
    try: await bot.send_message(uid, f"⛔ Блокировка.\n{rs}\n{SUPPORT_CONTACT}")
    except Exception: pass
@dp.message(Command("unban"))
async def cmd_unban(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split(maxsplit=1)
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/unban user_id"); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET banned=0, ban_reason=NULL WHERE user_id=?", (int(p[1]),)); await db.commit()
    await audit(f"✅ Разбанен <code>{p[1]}</code>"); await m.answer(f"✅ <code>{p[1]}</code> разбанен.")
@dp.message(Command("balance"))
async def cmd_balance(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split(maxsplit=2)
    if len(p) < 3 or not p[1].isdigit() or not p[2].lstrip("+-").isdigit(): await m.answer("/balance user_id +5"); return
    uid, dl = int(p[1]), int(p[2])
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, first_seen, web_enabled) VALUES (?,?,0)", (uid, utc_now().isoformat()))
        await db.execute("UPDATE users SET post_balance=MAX(0, post_balance+?) WHERE user_id=?", (dl, uid)); await db.commit()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (uid,)) as c: nb = (await c.fetchone())[0]
    await audit(f"📦 <code>{uid}</code>: {dl:+d} → {nb}"); await m.answer(f"📦 <code>{uid}</code>: {nb}")
@dp.message(Command("send"))
async def cmd_send(m):
    if not await require_sudo(m): return
    p = (m.text or "").split(maxsplit=2)
    if len(p) < 3: await m.answer("/send user_id текст"); return
    try: tid = int(p[1])
    except ValueError: await m.answer("ID числом."); return
    try:
        try: await bot.send_message(tid, p[2].strip(), parse_mode="HTML")
        except Exception as e:
            if "can't parse entities" in str(e).lower(): await bot.send_message(tid, p[2].strip())
            else: raise
        await audit(f"✉️ <code>{tid}</code>"); await m.answer(f"✅ <code>{tid}</code>")
    except Exception as e: await m.answer(f"❌ <code>{escape_html(scrub(e))}</code>")
@dp.message(Command("broadcast"))
async def cmd_broadcast(m):
    if not await require_sudo(m): return
    from aiogram.exceptions import TelegramRetryAfter, TelegramForbiddenError
    p = (m.text or "").split(maxsplit=1)
    if len(p) < 2 or not p[1].strip(): await m.answer("/broadcast Текст"); return
    text = p[1].strip()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT user_id FROM users WHERE IFNULL(blocked,0)=0 AND IFNULL(banned,0)=0") as c:
            users = [r[0] for r in await c.fetchall()]
    if not users: await m.answer("Нет получателей."); return
    await audit(f"📢 на {len(users)}"); st = await m.answer(f"📢 на {len(users)}…")
    sent = fail = blk = fl = 0
    for i, uid in enumerate(users, 1):
        try:
            try: await bot.send_message(uid, text, parse_mode="HTML")
            except Exception as e:
                if "can't parse entities" in str(e).lower(): await bot.send_message(uid, text)
                else: raise
            sent += 1; await asyncio.sleep(0.05)
        except TelegramRetryAfter as e:
            fl += 1; await asyncio.sleep(e.retry_after+1)
            try: await bot.send_message(uid, text, parse_mode="HTML"); sent += 1
            except Exception: fail += 1
        except TelegramForbiddenError:
            blk += 1; fail += 1
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("UPDATE users SET blocked=1 WHERE user_id=?", (uid,)); await db.commit()
        except Exception as e: fail += 1; log(f"broadcast {uid}:", e)
        if i % 50 == 0:
            try: await st.edit_text(f"📢 {i}/{len(users)}\n✅{sent} ❌{fail} 🚫{blk}")
            except Exception: pass
    await audit(f"📢 ✅{sent} ❌{fail} 🚫{blk}")
    try: await st.edit_text(f"📢 Готово\n✅{sent}\n❌{fail}\n🚫{blk}\n⏳{fl}")
    except Exception: await m.answer(f"✅{sent} ❌{fail}")
async def daily_report():
    nu, na, ap, pc, ss, dl, rv = await stats_range(_day_start())
    try: await bot.send_message(ADMIN_ID, f"📊 За сегодня\n👥 {nu}\n📦 {na} (✅{ap})\n💳 {pc} → {ss}⭐️\n🤝 {dl}\n⭐️ {rv}")
    except Exception as e: log("daily_report:", e)
@dp.message(Command("report"))
async def cmd_report(m):
    if m.from_user.id != ADMIN_ID: return
    await daily_report(); await m.answer("✅ Выше.")
def _cleanup_backups(keep=BACKUP_KEEP_LOCAL):
    try:
        fs = sorted((os.path.join(BACKUP_DIR, f) for f in os.listdir(BACKUP_DIR)), key=os.path.getmtime, reverse=True)
        for p in fs[keep:]:
            try: os.remove(p)
            except Exception: pass
    except Exception: pass
async def send_backup(chat, caption):
    snap = await make_snapshot(); sp, enc = snap, None
    try:
        if BACKUP_PASSWORD:
            if not CRYPTO_OK: await bot.send_message(chat, "❌ Нет cryptography."); return
            enc = snap + "enc"; encrypt_file(snap, enc, BACKUP_PASSWORD); sp = enc; caption += "\n🔐 AES-GCM"
        else: caption += "\n⚠️ Без шифрования."
        await bot.send_document(chat, FSInputFile(sp), caption=caption)
        if await send_backup_to_telegram(sp, caption + "\n📌 Хранилище"): await audit("💾 Бэкап в хранилище")
    finally:
        for p in (snap, enc):
            if p:
                try: os.remove(p)
                except Exception: pass
        _cleanup_backups()
@dp.message(Command("backup"))
async def cmd_backup(m):
    if not await require_sudo(m): return
    if not os.path.exists(DB_PATH): await m.answer("БД нет."); return
    try:
        await send_backup(ADMIN_ID, f"Бэкап {utc_now():%Y-%m-%d %H:%M}")
        await m.answer(f"✅ Бэкап {'+ закреп ✅' if BACKUP_CHAT_ID else '⚠️ канал не настроен'}\n/backup_status")
    except Exception as e: await m.answer(f"❌ <code>{escape_html(scrub(e))}</code>")
@dp.message(Command("restore_now"))
async def cmd_restore_now(m):
    if not await require_sudo(m): return
    if BACKUP_CHAT_ID is None: await m.answer("❌ BACKUP_CHAT_ID нет."); return
    st = await m.answer("📥 Скачиваю…")
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM listings") as c: before = (await c.fetchone())[0]
    os.makedirs(BACKUP_DIR, exist_ok=True); tmp = os.path.join(BACKUP_DIR, f"manual_{int(time.time())}.db")
    if not await restore_from_telegram(tmp): await st.edit_text("❌ Не удалось. /backup_status"); return
    try:
        async with aiosqlite.connect(tmp) as db:
            async with db.execute("SELECT COUNT(*) FROM listings") as c: inc = (await c.fetchone())[0]
        if inc < before:
            os.remove(tmp); await st.edit_text(f"🛑 В базе {before}, в бэкапе {inc}. Отменено."); return
        await make_snapshot()
        for sfx in ("-wal","-shm"):
            try: os.remove(DB_PATH+sfx)
            except Exception: pass
        shutil.copy2(tmp, DB_PATH); os.remove(tmp); await init_db()
    except Exception as e: await st.edit_text(f"❌ {escape_html(scrub(e))}"); return
    await audit(f"📥 {before} → {inc}"); await st.edit_text(f"✅ Восстановлено.\n{before} → {inc}")
@dp.message(Command("fix_tags"))
async def cmd_fix_tags(m):
    if not await require_sudo(m): return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE status IN ('ACTIVE','RESERVED')") as c: ads = await c.fetchall()
    if not ads: await m.answer("Нет активных."); return
    st = await m.answer(f"♻️ 0/{len(ads)}"); ok = fail = 0
    for i, ad in enumerate(ads, 1):
        try:
            s = "ЗАРЕЗЕРВИРОВАНО" if row_get(ad, "status") == "RESERVED" else "АКТУАЛЬНО"
            cap = await rebuild_caption(ad, status=s)
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, ad["id"])); await db.commit()
            await ensure_save_kb(ad); ok += 1
        except Exception as e: fail += 1; log(f"fix_tags {ad['id']}:", e)
        await asyncio.sleep(0.5)
        if i % 10 == 0:
            try: await st.edit_text(f"♻️ {i}/{len(ads)}")
            except Exception: pass
    await audit(f"♻️ fix_tags {ok}/{fail}"); await m.answer(f"✅ {ok}\n❌ {fail}")
_restore_locks: Dict[int, asyncio.Lock] = {}
def _restore_lock(uid):
    if uid not in _restore_locks:
        if len(_restore_locks) > 500: _restore_locks.clear()
        _restore_locks[uid] = asyncio.Lock()
    return _restore_locks[uid]
def restore_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📥 Из канала", callback_data="restore_tg")],
        [InlineKeyboardButton(text="✅ Готово (файлы)", callback_data="restore_done")], [InlineKeyboardButton(text="🗑 Отмена", callback_data="restore_cancel")]])
def restore_action_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🧩 Объединить", callback_data="restore_merge")],
        [InlineKeyboardButton(text="♻️ Заменить", callback_data="restore_replace")], [InlineKeyboardButton(text="🗑 Отмена", callback_data="restore_cancel")]])
async def _cols(db, t, sch="main"):
    async with db.execute(f"PRAGMA {sch}.table_info({t})") as c: return [r[1] for r in await c.fetchall()]
async def _has_table(db, t, sch="main"):
    async with db.execute(f"SELECT 1 FROM {sch}.sqlite_master WHERE type='table' AND name=?", (t,)) as c: return await c.fetchone() is not None
SAFE_COL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
async def inspect_backup(path):
    if open(path,"rb").read(16) != b"SQLite format 3\x00": raise ValueError("не SQLite")
    async with aiosqlite.connect(path) as db:
        async with db.execute("PRAGMA integrity_check") as c:
            if (await c.fetchone())[0] != "ok": raise ValueError("повреждена")
        if not await _has_table(db, "listings"): raise ValueError("нет listings")
        async with db.execute("SELECT COUNT(*) FROM listings") as c: return (await c.fetchone())[0]
async def merge_backup(path):
    added = {"listings": 0, "users": 0, "subscriptions": 0, "favorites": 0, "chats": 0, "chat_messages": 0}
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("ATTACH DATABASE ? AS src", (path,))
        try:
            if await _has_table(db, "listings", "src"):
                mc, sc = await _cols(db, "listings"), await _cols(db, "listings", "src")
                use = [c for c in mc if c in sc and c != "id" and SAFE_COL.match(c)]
                if use:
                    sig = [c for c in ("user_id","created_at","model") if c in use] or use
                    cond = " AND ".join(f"IFNULL(m.{c},'')=IFNULL(s.{c},'')" for c in sig); grp = ", ".join(f"s.{c}" for c in sig)
                    async with db.execute("SELECT COUNT(*) FROM main.listings") as c: b = (await c.fetchone())[0]
                    await db.execute(f"INSERT INTO main.listings ({', '.join(use)}) SELECT {', '.join('s.'+c for c in use)} FROM src.listings s WHERE NOT EXISTS (SELECT 1 FROM main.listings m WHERE {cond}) GROUP BY {grp}")
                    async with db.execute("SELECT COUNT(*) FROM main.listings") as c: added["listings"] = (await c.fetchone())[0]-b
            if await _has_table(db, "users", "src"):
                uc = [c for c in await _cols(db, "users") if c in await _cols(db, "users", "src") and SAFE_COL.match(c)]
                if uc:
                    async with db.execute("SELECT COUNT(*) FROM main.users") as c: b = (await c.fetchone())[0]
                    await db.execute(f"INSERT OR IGNORE INTO main.users ({', '.join(uc)}) SELECT {', '.join(uc)} FROM src.users")
                    if "verified" in uc: await db.execute("UPDATE main.users SET verified=1 WHERE user_id IN (SELECT user_id FROM src.users WHERE verified=1)")
                    if "post_balance" in uc: await db.execute("UPDATE main.users SET post_balance=MAX(post_balance, IFNULL((SELECT s.post_balance FROM src.users s WHERE s.user_id=main.users.user_id),0))")
                    async with db.execute("SELECT COUNT(*) FROM main.users") as c: added["users"] = (await c.fetchone())[0]-b
            if await _has_table(db, "subscriptions", "src"):
                mc, scs = await _cols(db, "subscriptions"), await _cols(db, "subscriptions", "src")
                sc = [c for c in ("user_id","keyword","created_at") if c in mc and c in scs]
                if len(sc) >= 2:
                    async with db.execute("SELECT COUNT(*) FROM main.subscriptions") as c: b = (await c.fetchone())[0]
                    await db.execute(f"INSERT INTO main.subscriptions ({', '.join(sc)}) SELECT {', '.join('s.'+c for c in sc)} FROM src.subscriptions s WHERE NOT EXISTS (SELECT 1 FROM main.subscriptions m WHERE m.user_id=s.user_id AND LOWER(m.keyword)=LOWER(s.keyword))")
                    async with db.execute("SELECT COUNT(*) FROM main.subscriptions") as c: added["subscriptions"] = (await c.fetchone())[0]-b
            if await _has_table(db, "chats", "src"):
                mc, scs = await _cols(db, "chats"), await _cols(db, "chats", "src")
                sc = [c for c in ("listing_id","buyer_id","seller_id","created_at") if c in mc and c in scs]
                if len(sc) >= 3:
                    async with db.execute("SELECT COUNT(*) FROM main.chats") as c: b = (await c.fetchone())[0]
                    await db.execute(f"INSERT OR IGNORE INTO main.chats ({', '.join(sc)}) SELECT {', '.join('s.'+c for c in sc)} FROM src.chats s")
                    async with db.execute("SELECT COUNT(*) FROM main.chats") as c: added["chats"] = (await c.fetchone())[0]-b
            if await _has_table(db, "chat_messages", "src"):
                mc, scs = await _cols(db, "chat_messages"), await _cols(db, "chat_messages", "src")
                sc = [c for c in ("chat_id","sender","text","created_at","tg_message_id") if c in mc and c in scs]
                if len(sc) >= 4:
                    async with db.execute("SELECT COUNT(*) FROM main.chat_messages") as c: b = (await c.fetchone())[0]
                    await db.execute(f"INSERT INTO main.chat_messages ({', '.join(sc)}) SELECT {', '.join('s.'+c for c in sc)} FROM src.chat_messages s WHERE NOT EXISTS (SELECT 1 FROM main.chat_messages m WHERE m.chat_id=s.chat_id AND m.sender=s.sender AND IFNULL(m.text,'')=IFNULL(s.text,'') AND IFNULL(m.created_at,'')=IFNULL(s.created_at,''))")
                    async with db.execute("SELECT COUNT(*) FROM main.chat_messages") as c: added["chat_messages"] = (await c.fetchone())[0]-b
            if await _has_table(db, "favorites", "src"):
                mc, scs = await _cols(db, "favorites"), await _cols(db, "favorites", "src")
                sc = [c for c in ("user_id","listing_id","created_at") if c in mc and c in scs]
                if len(sc) >= 2:
                    async with db.execute("SELECT COUNT(*) FROM main.favorites") as c: b = (await c.fetchone())[0]
                    await db.execute(f"INSERT OR IGNORE INTO main.favorites ({', '.join(sc)}) SELECT {', '.join('s.'+c for c in sc)} FROM src.favorites s")
                    async with db.execute("SELECT COUNT(*) FROM main.favorites") as c: added["favorites"] = (await c.fetchone())[0]-b
            await db.commit()
        finally:
            try: await db.execute("DETACH DATABASE src")
            except Exception: pass
    return added
async def merge_backup_keep_ids(path):
    added = 0; renumbered = []
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("ATTACH DATABASE ? AS src", (path,))
        try:
            async with db.execute("SELECT MAX(id) FROM src.listings") as c: bmax = (await c.fetchone())[0] or 0
            async with db.execute("SELECT m.id FROM main.listings m WHERE NOT EXISTS (SELECT 1 FROM src.listings s WHERE s.id=m.id) ORDER BY m.id") as c:
                local_only = [r[0] for r in await c.fetchall()]
            nxt = bmax + 1
            for old in local_only:
                await db.execute("UPDATE main.listings SET id=? WHERE id=?", (nxt, old))
                try: await db.execute("UPDATE main.favorites SET listing_id=? WHERE listing_id=?", (nxt, old))
                except Exception: pass
                try: await db.execute("UPDATE main.listing_stats SET listing_id=? WHERE listing_id=?", (nxt, old))
                except Exception: pass
                renumbered.append((old, nxt)); nxt += 1
            mc = await _cols(db, "listings"); sc = await _cols(db, "listings", "src")
            use = [c for c in mc if c in sc and SAFE_COL.match(c)]
            async with db.execute("SELECT COUNT(*) FROM main.listings") as c: before = (await c.fetchone())[0]
            await db.execute(f"INSERT OR IGNORE INTO main.listings ({', '.join(use)}) SELECT {', '.join('s.'+c for c in use)} FROM src.listings s")
            async with db.execute("SELECT COUNT(*) FROM main.listings") as c: added = (await c.fetchone())[0] - before
            await db.commit()
        finally:
            try: await db.execute("DETACH DATABASE src")
            except Exception: pass
    return added, renumbered
@dp.message(Command("backups"))
async def cmd_backups(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        try:
            async with db.execute("SELECT * FROM backup_index ORDER BY message_id DESC LIMIT 12") as c: rows = await c.fetchall()
        except Exception:
            rows = []
    if not rows:
        await m.answer("📚 Индекс бэкапов пуст.\nСделайте /sudo PIN → /backup — и список появится здесь.")
        return
    txt = "\n".join(f"#{r['message_id']} · {(r['created_at'] or '')[:16]} · {r['file_name']} · {r['size_kb']} КБ" for r in rows)
    await m.answer("📚 Бэкапы в канале (свежие сверху):\n<pre>" + escape_html(txt) +
                   "</pre>\n\nВернуть объявления с сохранением нумерации:\n/restore_msg НОМЕР_СООБЩЕНИЯ", parse_mode="HTML")
@dp.message(Command("restore_msg"))
async def cmd_restore_msg(m):
    if not await require_sudo(m): return
    p = (m.text or "").split()
    if len(p) < 2 or not p[1].lstrip("#").isdigit(): await m.answer("/restore_msg НОМЕР_СООБЩЕНИЯ (из /backups)"); return
    mid = int(p[1].lstrip("#"))
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM backup_index WHERE message_id=?", (mid,)) as c: row = await c.fetchone()
    if not row: await m.answer("❌ Нет такого бэкапа в индексе. Список: /backups"); return
    name = row["file_name"] or "backup.db"
    os.makedirs(BACKUP_DIR, exist_ok=True)
    tmp = os.path.join(BACKUP_DIR, f"msg_{mid}.db")
    try:
        tf = await bot.get_file(row["file_id"]); await bot.download_file(tf.file_path, tmp)
        if name.lower().endswith(".dbenc"):
            if not (CRYPTO_OK and BACKUP_PASSWORD): await m.answer("❌ Нужен BACKUP_PASSWORD."); return
            dec = tmp + ".dec"; decrypt_file(tmp, dec, BACKUP_PASSWORD); os.remove(tmp); tmp = dec
        cnt = await inspect_backup(tmp)
        added, ren = await merge_backup_keep_ids(tmp)
    except Exception as e:
        await m.answer(f"❌ {escape_html(scrub(e))}"); return
    finally:
        try: os.remove(tmp)
        except Exception: pass
    rt = ", ".join(f"{a}→{b}" for a, b in ren[:10]) or "нет"
    await m.answer(f"✅ Из бэкапа #{mid} ({cnt} объявл.) долито: {added}\nЛокальные без совпадений перенумерованы: {rt}\nПроверьте: /lastlot и /diag")
@dp.message(Command("restore"))
async def restore_db(m, state):
    if not await require_sudo(m): return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    await state.set_state(AdForm.waiting_for_restore_db); await state.update_data(restore_files=[])
    await m.answer("📥 Восстановление\n1️⃣ «📥 Из канала»\n2️⃣ Файлы .db/.dbenc → «✅ Готово»", reply_markup=restore_kb())
@dp.callback_query(F.data == "restore_tg", AdForm.waiting_for_restore_db)
async def restore_tg_cb(cb, state):
    if not is_sudo(cb.from_user.id): await safe_answer(cb, "/sudo истёк.", show_alert=True); return
    if BACKUP_CHAT_ID is None: await safe_answer(cb, "BACKUP_CHAT_ID нет.", show_alert=True); return
    await safe_edit_or_caption(cb.message, "📥 Скачиваю…")
    tmp = os.path.join(BACKUP_DIR, f"tg_{int(time.time())}.db")
    if not await restore_from_telegram(tmp):
        await safe_edit_or_caption(cb.message, "❌ Не удалось.", main_menu_kb()); await state.clear(); await safe_answer(cb); return
    try: cnt = await inspect_backup(tmp)
    except Exception as e:
        try: os.remove(tmp)
        except Exception: pass
        await safe_edit_or_caption(cb.message, f"❌ {escape_html(scrub(e))}", main_menu_kb()); await state.clear(); await safe_answer(cb); return
    await state.update_data(restore_files=[{"path": tmp, "name": "telegram.db", "count": cnt}])
    await safe_edit_or_caption(cb.message, f"📥 {cnt} объявлений.\nЧто сделать?", restore_action_kb()); await safe_answer(cb)
@dp.message(AdForm.waiting_for_restore_db, F.document)
async def process_restore_file(m, state):
    if m.from_user.id != ADMIN_ID: await state.clear(); return
    doc = m.document; name = doc.file_name or ""; low = name.lower(); is_enc = low.endswith(".dbenc")
    if not (is_enc or low.endswith((".db",".db3",".sqlite",".sqlite3"))): await m.answer("❌ .db/.dbenc"); return
    if (doc.file_size or 0) > RESTORE_MAX_MB*1024*1024: await m.answer(f"❌ >{RESTORE_MAX_MB} МБ"); return
    async with _restore_lock(m.from_user.id):
        files = list((await state.get_data()).get("restore_files") or [])
        if len(files) >= RESTORE_MAX_FILES: await m.answer(f"Лимит {RESTORE_MAX_FILES}."); return
        os.makedirs(BACKUP_DIR, exist_ok=True)
        stamp = f"{utc_now():%Y%m%d_%H%M%S}_{doc.file_unique_id}"
        raw = os.path.join(BACKUP_DIR, stamp + (".dbenc" if is_enc else ".db")); path = os.path.join(BACKUP_DIR, stamp + ".db")
        try:
            tf = await bot.get_file(doc.file_id); await bot.download_file(tf.file_path, raw)
            if is_enc:
                if not (CRYPTO_OK and BACKUP_PASSWORD): raise ValueError("нужен BACKUP_PASSWORD")
                decrypt_file(raw, path, BACKUP_PASSWORD); os.remove(raw)
            cnt = await inspect_backup(path)
        except Exception as e:
            for p in (raw, path):
                try: os.remove(p)
                except Exception: pass
            await m.answer(f"❌ {escape_html(name)}: {escape_html(scrub(e))}"); return
        files.append({"path": path, "name": name, "count": cnt}); await state.update_data(restore_files=files)
    await m.answer(f"📥 {name}: {cnt}\nВсего {len(files)}/{RESTORE_MAX_FILES}", reply_markup=restore_kb())
@dp.message(AdForm.waiting_for_restore_db, TextAnswer())
async def restore_wait(m): await m.answer("Файлы — ДОКУМЕНТОМ.", reply_markup=restore_kb())
@dp.callback_query(F.data == "restore_done", AdForm.waiting_for_restore_db)
async def restore_done(cb, state):
    files = (await state.get_data()).get("restore_files") or []
    if not files: await safe_answer(cb, "Сначала файл", show_alert=True); return
    await safe_edit_or_caption(cb.message, f"📦 {len(files)} файл(ов), {sum(f['count'] for f in files)} объявл.\nЧто сделать?", restore_action_kb()); await safe_answer(cb)
@dp.callback_query(F.data == "restore_merge", AdForm.waiting_for_restore_db)
async def restore_merge(cb, state):
    if not is_sudo(cb.from_user.id): await safe_answer(cb, "/sudo истёк.", show_alert=True); return
    files = (await state.get_data()).get("restore_files") or []
    if not files: await safe_answer(cb, "Нет файлов.", show_alert=True); return
    await safe_edit_or_caption(cb.message, "🧩 Объединяю…")
    tot = {"listings": 0, "users": 0, "subscriptions": 0, "favorites": 0}; lines = []
    for f in files:
        try:
            r = await merge_backup(f["path"])
            for k in tot: tot[k] += r.get(k, 0)
            lines.append(f"✅ {f['name']}: +{r['listings']}")
        except Exception as e: lines.append(f"❌ {f['name']}: {scrub(e)}")
        try: os.remove(f["path"])
        except Exception: pass
    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM listings") as c: cnt = (await c.fetchone())[0]
    await audit(f"📥 +{tot['listings']} → {cnt}")
    await safe_edit_or_caption(cb.message, "🧩 Готово\n" + "\n".join(lines) + f"\nВ базе: {cnt}", main_menu_kb()); await safe_answer(cb, "ОК")
@dp.callback_query(F.data == "restore_replace", AdForm.waiting_for_restore_db)
async def restore_replace(cb, state):
    if not is_sudo(cb.from_user.id): await safe_answer(cb, "/sudo истёк.", show_alert=True); return
    files = (await state.get_data()).get("restore_files") or []
    if not files: await safe_answer(cb, "Нет файлов.", show_alert=True); return
    best = max(files, key=lambda f: f["count"])
    await safe_edit_or_caption(cb.message, f"♻️ Меняю на {best['name']}…")
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT COUNT(*) FROM listings") as c: cur_n = (await c.fetchone())[0]
        if cur_n > best["count"]:
            await safe_edit_or_caption(cb.message, f"🛑 В базе {cur_n}, в файле {best['count']}. Отменено.", main_menu_kb()); await safe_answer(cb); return
        await make_snapshot()
        for sfx in ("-wal","-shm"):
            try: os.remove(DB_PATH+sfx)
            except Exception: pass
        shutil.copy2(best["path"], DB_PATH); await init_db()
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT COUNT(*) FROM listings") as c: cnt = (await c.fetchone())[0]
    except Exception as e:
        await safe_edit_or_caption(cb.message, f"❌ {escape_html(scrub(e))}", main_menu_kb()); await safe_answer(cb); return
    for f in files:
        try: os.remove(f["path"])
        except Exception: pass
    await state.clear(); await audit(f"♻️ Замена → {cnt}")
    await safe_edit_or_caption(cb.message, f"✅ Заменено. {cnt}", main_menu_kb()); await safe_answer(cb, "ОК")
@dp.callback_query(F.data == "restore_cancel")
async def restore_cancel(cb, state):
    for f in (await state.get_data()).get("restore_files") or []:
        try: os.remove(f["path"])
        except Exception: pass
    await state.clear(); await safe_edit_or_caption(cb.message, "🗑 Отменено.", main_menu_kb()); await safe_answer(cb)
@dp.message(Command("chat_clean"))
async def cmd_chat_clean(m):
    if m.from_user.id != ADMIN_ID: return
    try:
        mm = await bot.send_message(FLEA_CHAT, "⌨️", reply_markup=ReplyKeyboardRemove(selective=False), disable_notification=True)
        await m.answer(f"✅ Клавиатура снята. id={mm.message_id}")
    except Exception as e: await m.answer(f"❌ <code>{escape_html(scrub(e))}</code>")
@dp.message(Command("chat_reset"))
async def cmd_chat_reset(m):
    if m.from_user.id != ADMIN_ID: return
    try: chat = await bot.get_chat(FLEA_CHAT)
    except Exception as e: await m.answer(f"❌ {escape_html(scrub(e))}"); return
    rep = [f"{chat.title}\n{chat.id}"]; keep = "keep" in (m.text or "").lower()
    try:
        mm = await bot.send_message(chat.id, "⌨️", reply_markup=ReplyKeyboardRemove(selective=False), disable_notification=True)
        if not keep:
            await asyncio.sleep(5)
            try: await bot.delete_message(chat.id, mm.message_id); rep.append("✅ клавиатура снята")
            except Exception: rep.append(f"✅ id={mm.message_id}")
        else: rep.append(f"✅ id={mm.message_id}")
    except Exception as e: rep.append(f"❌ {scrub(e)}")
    for sc in (BotCommandScopeChat(chat_id=chat.id), BotCommandScopeAllGroupChats(), BotCommandScopeAllChatAdministrators(), BotCommandScopeDefault()):
        try: await bot.set_my_commands([], scope=sc); rep.append(f"✅ {type(sc).__name__}")
        except Exception as e: rep.append(f"❌ {type(sc).__name__}")
    await m.answer("\n".join(rep))
@dp.message(Command("chat_unpin"))
async def cmd_chat_unpin(m):
    if not await require_sudo(m): return
    p = (m.text or "").split()
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/chat_unpin message_id"); return
    try: await bot.unpin_chat_message(chat_id=FLEA_CHAT, message_id=int(p[1])); await m.answer("✅")
    except Exception as e: await m.answer(f"❌ <code>{escape_html(scrub(e))}</code>")
@dp.message(Command("chat_del"))
async def cmd_chat_del(m):
    if not await require_sudo(m): return
    p = (m.text or "").split()
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/chat_del message_id"); return
    try: await bot.delete_message(chat_id=FLEA_CHAT, message_id=int(p[1])); await audit(f"🗑 {p[1]}"); await m.answer("✅")
    except Exception as e: await m.answer(f"❌ <code>{escape_html(scrub(e))}</code>")
@dp.message(Command("reload_menu"))
async def cmd_reload_menu(m):
    if m.from_user.id != ADMIN_ID: return
    await setup_bot_commands(); await m.answer("✅ Меню обновлено.")
@dp.callback_query(F.data.startswith("renew_"))
async def renew_cb(cb, state):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
    if bal > 0:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE users SET post_balance=post_balance-1 WHERE user_id=?", (cb.from_user.id,))
            cap = await rebuild_caption(ad, status="АКТУАЛЬНО"); ne = (utc_now()+timedelta(days=7)).isoformat()
            await db.execute("UPDATE listings SET status='ACTIVE', is_trial=0, expires_at=?, reserved_until=NULL, full_caption=? WHERE id=?", (ne, cap, lid)); await db.commit()
        await safe_edit_or_caption(cb.message, f"✅ Продлено на 7 дней из пакета.\nОстаток: {bal-1}.", main_menu_kb()); await safe_answer(cb); return
    await state.update_data(paid_context="renew", renew_lot_id=lid, donatepay_pending=False)
    await safe_edit_or_caption(cb.message, "Продление на 7 дней.", InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="25⭐️", callback_data="pay_stars")], [InlineKeyboardButton(text="25💸", callback_data="pay_donatepay")],
        [InlineKeyboardButton(text="📦 Пакет", callback_data="pub_package")], [InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")]]))
    await safe_answer(cb)
@dp.message(Command("dup"))
async def cmd_dup(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split()
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/dup ID"); return
    lid = int(p[1])
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    if not ad: await m.answer("Не найдено."); return
    lvl, mid, ratio = await dup_check({"model": row_get(ad,"model"), "description": row_get(ad,"description"), "price": row_get(ad,"price")}, ad["user_id"], exclude_id=lid)
    await m.answer(f"🔎 Проверка #{lid}\nВердикт: {lvl}\nПохож на: #{mid}\nСхожесть: {int(ratio*100)}%")
async def show_reviews(tm, target_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT rating, text, created_at FROM reviews WHERE target_id=? AND status='APPROVED' ORDER BY id DESC LIMIT 5", (target_id,)) as c: rows = await c.fetchall()
    avg, cnt = await get_rating(target_id)
    try: ch = await bot.get_chat(target_id); nm = ch.first_name or "Продавец"
    except Exception: nm = "Продавец"
    head = f"⭐️ Отзывы о {escape_html(nm)}\nРейтинг: {avg} ({cnt} отзывов)\n"
    if not rows: await tm.answer(head + "\nПока нет отзывов."); return
    body = ""
    for r in rows:
        d = (row_get(r, "created_at", "") or "")[:10]; rt = int(r["rating"])
        body += f"\n{'★' * rt}{'☆' * (5 - rt)} {d}\n{escape_html(r['text'])}\n"
    await tm.answer(head + body, parse_mode="HTML")
@dp.callback_query(F.data.startswith("reviews_"))
async def cb_reviews(cb):
    try: uid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    await show_reviews(cb.message, uid); await safe_answer(cb)
async def notify_favorites(lid, kind, text):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT f.user_id FROM favorites f JOIN users u ON u.user_id=f.user_id WHERE f.listing_id=? AND IFNULL(u.notify_fav,1)=1", (lid,)) as c:
            uids = [r[0] for r in await c.fetchall()]
        since = (utc_now()-timedelta(hours=24)).isoformat()
        for uid in uids:
            async with db.execute("SELECT 1 FROM notify_log WHERE user_id=? AND listing_id=? AND kind=? AND created_at>=?", (uid, lid, kind, since)) as c:
                if await c.fetchone(): continue
            await db.execute("INSERT INTO notify_log (user_id, listing_id, kind, created_at) VALUES (?,?,?,?)", (uid, lid, kind, utc_now().isoformat())); await db.commit()
            try: await bot.send_message(uid, text)
            except Exception: pass
async def get_stats(lid):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT views, impressions FROM listing_stats WHERE listing_id=?", (lid,)) as c: s = await c.fetchone()
        async with db.execute("SELECT COUNT(*) FROM favorites WHERE listing_id=?", (lid,)) as c: sv = (await c.fetchone())[0]
        async with db.execute("SELECT created_at FROM listings WHERE id=?", (lid,)) as c: r = await c.fetchone()
    days = 0
    if r and r[0]:
        try: days = (utc_now()-datetime.fromisoformat(r[0])).days
        except Exception: days = 0
    return (s[0] if s else 0), (s[1] if s else 0), sv, days
@dp.callback_query(F.data.startswith("lotstats_"))
async def cb_lotstats(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    v, imp, sv, days = await get_stats(lid)
    await cb.message.answer(f"📊 Статистика #{lid}\n⭐️ Сохранений: {sv}\n👁 Открытий: {v}\n🔍 Показов: {imp}\n📅 Дней: {days}")
    await safe_answer(cb)
def _edit_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💸 Цена", callback_data="editf_price"), InlineKeyboardButton(text="📃 Описание", callback_data="editf_description")],
        [InlineKeyboardButton(text="📦 Название", callback_data="editf_model"), InlineKeyboardButton(text="🌇 Город", callback_data="editf_city")],
        [InlineKeyboardButton(text="🚛 Доставка", callback_data="editf_delivery")],
        [InlineKeyboardButton(text="↩️ Отмена", callback_data="main_menu")]])
@dp.callback_query(F.data.startswith("editlot_"))
async def cb_editlot(cb, state):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
    if not ad or row_get(ad, "status") not in ("ACTIVE", "RESERVED"): await safe_answer(cb, "Только активные.", show_alert=True); return
    await state.update_data(edit_lot=lid, mod_edit=0)
    await cb.message.answer(f"✏️ #{lid}: что меняем?\nРедактирование — правильный способ вместо создания дубля.", reply_markup=_edit_kb()); await safe_answer(cb)
@dp.callback_query(F.data.startswith("modedit_"))
async def cb_modedit(cb, state):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND status='PENDING_MODERATION'", (lid,)) as c: ad = await c.fetchone()
    if not ad: await safe_answer(cb, "Лот не на модерации.", show_alert=True); return
    await state.update_data(edit_lot=lid, mod_edit=1)
    await cb.message.answer(f"✏️ Правка модерации #{lid}", reply_markup=_edit_kb()); await safe_answer(cb)
@dp.callback_query(F.data.startswith("editf_"))
async def cb_editf(cb, state):
    f = cb.data.split("_", 1)[1]
    await state.update_data(edit_field=f); await state.set_state(LotEdit.waiting_value)
    names = {"price": "цену (цифрами)", "description": "описание", "model": "название", "city": "город", "delivery": "доставку"}
    await cb.message.answer(f"Введите новое значение: {names.get(f, f)}"); await safe_answer(cb)
async def send_mod_card(lid, note=""):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    if not ad: return
    s = get_section(ad)
    at = (f"🔔 #{lid}" + (f" ({note})" if note else "") + f"\n{s} → {row_get(ad,'category','')}\nНазвание: {row_get(ad,'model','')}\n"
          f"Цена: {row_get(ad,'price','')} | 🇷🇺 {row_get(ad,'city','')}\nОписание: {row_get(ad,'description','')}")
    lvl, mid_, ratio = await dup_check({"model": row_get(ad,'model'), "description": row_get(ad,'description'), "price": row_get(ad,'price')}, ad["user_id"], exclude_id=lid)
    if mid_ and ratio > 0: at = f"🔍 Сходство: {int(ratio*100)}% с #{mid_}\n" + at
    akb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Одобрено", callback_data=f"approve_{lid}")],
        [InlineKeyboardButton(text="❌ Не одобрено", callback_data=f"reject_{lid}")],
        [InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"modedit_{lid}")]])
    if mid_ and ratio >= 0.5: akb.inline_keyboard.append([InlineKeyboardButton(text=f"🔍 Оригинал #{mid_}", callback_data=f"lot_{mid_}")])
    await bot.send_message(ADMIN_ID, at, reply_markup=akb)
@dp.message(LotEdit.waiting_value, F.text)
async def lot_edit_value(m, state):
    d = await state.get_data(); lid = d.get("edit_lot"); f = d.get("edit_field")
    mod = d.get("mod_edit") and m.from_user.id == ADMIN_ID
    val = (m.text or "").strip()
    if not val: await m.answer("Пусто."); return
    if f == "price":
        val = val.replace(" ", "").replace(",", "")
        if not val.isdigit(): await m.answer("Цену цифрами."); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if mod:
            async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
        else:
            async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, m.from_user.id)) as c: ad = await c.fetchone()
        if not ad: await state.clear(); await m.answer("Не найдено."); return
        old = row_get(ad, f, "")
        if f == "price" and val != str(old):
            await db.execute("INSERT INTO price_history (listing_id, old_price, new_price, created_at) VALUES (?,?,?,?)", (lid, str(old), val, utc_now().isoformat()))
        await db.execute(f"UPDATE listings SET {f}=? WHERE id=?", (val, lid)); await db.commit()
    await state.clear()
    if mod:
        await send_mod_card(lid, note="обновлено"); await m.answer("✅ Обновлено, карточка ниже."); return
    cap = await rebuild_caption(ad, status=("ЗАРЕЗЕРВИРОВАНО" if row_get(ad, "status") == "RESERVED" else "АКТУАЛЬНО"))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, lid)); await db.commit()
    await m.answer(f"✅ Обновлено: {f}.")
    if f == "price":
        try:
            if int(val) < int(old): await notify_favorites(lid, "price", f"💸 Цена снижена: «{row_get(ad,'model','')}» — {old} → {val} ₽")
        except Exception: pass
@dp.callback_query(F.data == "tg_autorenew")
async def cb_tg_autorenew(cb):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT auto_renew FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        cur = r[0] if r else 0
        await db.execute("UPDATE users SET auto_renew=? WHERE user_id=?", (0 if cur else 1, cb.from_user.id)); await db.commit()
    await safe_answer(cb, "🔁 Автопродление " + ("выкл" if cur else "вкл"), show_alert=True)
@dp.callback_query(F.data == "tg_notifyfav")
async def cb_tg_notifyfav(cb):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT notify_fav FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        cur = r[0] if r else 1
        await db.execute("UPDATE users SET notify_fav=? WHERE user_id=?", (0 if cur else 1, cb.from_user.id)); await db.commit()
    await safe_answer(cb, "🔔 Уведомления " + ("выкл" if cur else "вкл"), show_alert=True)
@dp.callback_query(F.data == "ref_top")
async def cb_ref_top(cb):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT referrer_id, COUNT(*) c FROM users WHERE referrer_id IS NOT NULL AND IFNULL(show_in_top,1)=1 GROUP BY referrer_id ORDER BY c DESC LIMIT 10") as c:
            rows = await c.fetchall()
    lines = []
    for i, r in enumerate(rows, 1):
        try: ch = await bot.get_chat(r["referrer_id"]); nm = ch.first_name or "user"
        except Exception: nm = "user"
        lines.append(f"{i}. {nm} — {r['c']}" + (" ← вы" if r["referrer_id"] == cb.from_user.id else ""))
    await cb.message.answer("🏆 Топ пригласивших:\n" + ("\n".join(lines) or "пока пусто")); await safe_answer(cb)
async def relist_activate(lid, uid, charge_id=None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=?", (lid, uid)) as c: ad = await c.fetchone()
    if not ad: return False
    cap = await rebuild_caption(ad, status="АКТУАЛЬНО"); ne = (utc_now()+timedelta(days=7)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET status='ACTIVE', is_trial=0, expires_at=?, reserved_until=NULL, auto_renew_count=0, charge_id=?, full_caption=? WHERE id=?",
                         (ne, charge_id, cap, lid)); await db.commit()
    await ensure_save_kb(ad)
    try:
        base = _site_base()
        if base: await indexnow_ping([f"{base}/lot/{lid}"])
    except Exception: pass
    return True
@dp.callback_query(F.data.startswith("relistbal_"))
async def cb_relistbal(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='SOLD'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    if not ad: await safe_answer(cb, "Не найдено.", show_alert=True); return
    if bal <= 0: await safe_answer(cb, "Нет постов в балансе.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET post_balance=post_balance-1 WHERE user_id=?", (cb.from_user.id,)); await db.commit()
    ok = await relist_activate(lid, cb.from_user.id)
    await cb.message.answer(f"✅ Перевыставлено из баланса. Остаток: {bal-1}." if ok else "❌ Лот не найден."); await safe_answer(cb)
@dp.callback_query(F.data.startswith("reliststars_"))
async def cb_reliststars(cb, state):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    await state.update_data(paid_context="relist", relist_lot_id=lid)
    await bot.send_invoice(chat_id=cb.from_user.id, title="Перевыставка", description="7 дней в канале",
        payload=f"relist_{lid}_{cb.from_user.id}", currency="XTR", prices=[LabeledPrice(label="XTR", amount=STARS_PRICE)], provider_token=""); await safe_answer(cb)
@dp.callback_query(F.data.startswith("relistdp_"))
async def cb_relistdp(cb, state):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    await state.update_data(paid_context="relist", relist_lot_id=lid, donatepay_pending=False)
    await cb.message.answer("💸 Оплатите 25₽ и нажмите «✅ Готово».", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💸 Оплата", url=DONATEPAY_PAGE_URL)], [InlineKeyboardButton(text="✅ Готово", callback_data="donatepay_done")],
        [InlineKeyboardButton(text="↩️ Отмена", callback_data="main_menu")]])); await safe_answer(cb)
@dp.callback_query(F.data.startswith("relist_"))
async def cb_relist(cb, state):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=? AND user_id=? AND status='SOLD'", (lid, cb.from_user.id)) as c: ad = await c.fetchone()
        async with db.execute("SELECT post_balance FROM users WHERE user_id=?", (cb.from_user.id,)) as c: r = await c.fetchone()
        bal = r[0] if r else 0
    if not ad: await safe_answer(cb, "Только проданное/снятое.", show_alert=True); return
    await state.update_data(paid_context="relist", relist_lot_id=lid, donatepay_pending=False)
    kb = []
    if bal > 0: kb.append([InlineKeyboardButton(text=f"📦 Из баланса (1 пост, у вас {bal})", callback_data=f"relistbal_{lid}")])
    kb.append([InlineKeyboardButton(text="25⭐️", callback_data=f"reliststars_{lid}")])
    kb.append([InlineKeyboardButton(text="25₽", callback_data=f"relistdp_{lid}")])
    kb.append([InlineKeyboardButton(text="↩️ Отмена", callback_data="main_menu")])
    await cb.message.answer(f"🔄 Перевыставка «{row_get(ad,'model','')}» на 7 дней.\nЭто тот же лот, не новый дубль.\nОплата:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb)); await safe_answer(cb)
@dp.callback_query(F.data.startswith("dealreq_"))
async def cb_dealreq(cb):
    try: lid = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
        if not ad or row_get(ad, "status") not in ("ACTIVE", "RESERVED"): await safe_answer(cb, "Лот недоступен.", show_alert=True); return
        if ad["user_id"] == cb.from_user.id: await safe_answer(cb, "Это ваш лот.", show_alert=True); return
        cur = await db.execute("INSERT INTO deals (listing_id, buyer_id, seller_id, status, created_at) VALUES (?,?,?,'REQUESTED',?)",
                               (lid, cb.from_user.id, ad["user_id"], utc_now().isoformat())); await db.commit(); did = cur.lastrowid
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Принять", callback_data=f"dealacc_{did}"), InlineKeyboardButton(text="❌ Отклонить", callback_data=f"dealdec_{did}")]])
    try: await bot.send_message(ad["user_id"], f"🤝 Хотят купить «{row_get(ad,'model','')}». Принять?", reply_markup=kb)
    except Exception: pass
    await safe_answer(cb, "Запрос отправлен.", show_alert=True)
@dp.callback_query(F.data.startswith("dealacc_"))
async def cb_dealacc(cb):
    try: did = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        if not dl or dl["seller_id"] != cb.from_user.id or dl["status"] != "REQUESTED": await safe_answer(cb, "Недоступно.", show_alert=True); return
        await db.execute("UPDATE deals SET status='AGREED' WHERE id=?", (did,)); await db.commit()
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Сделка состоялась", callback_data=f"dealdone_{did}")],
        [InlineKeyboardButton(text="❌ Сделка сорвалась", callback_data=f"dealfail_{did}")]])
    try: await bot.send_message(dl["buyer_id"], "🤝 Продавец принял. После встречи нажмите «Состоялась».", reply_markup=kb)
    except Exception: pass
    try: await bot.send_message(dl["seller_id"], "✅ Принято. После встречи нажмите «Состоялась».", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Сделка состоялась", callback_data=f"dealdone_{did}")]]))
    except Exception: pass
    await safe_answer(cb, "Принято.")
@dp.callback_query(F.data.startswith("dealdec_"))
async def cb_dealdec(cb):
    try: did = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        if not dl or dl["seller_id"] != cb.from_user.id: await safe_answer(cb, "Недоступно.", show_alert=True); return
        await db.execute("UPDATE deals SET status='DECLINED' WHERE id=?", (did,)); await db.commit()
    try: await bot.send_message(dl["buyer_id"], "❌ Продавец отклонил сделку.")
    except Exception: pass
    await safe_answer(cb, "Отклонено.")
@dp.callback_query(F.data.startswith("dealfail_"))
async def cb_dealfail(cb):
    try: did = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        if not dl or cb.from_user.id != dl["buyer_id"] or dl["status"] not in ("REQUESTED", "AGREED"): await safe_answer(cb, "Недоступно.", show_alert=True); return
        await db.execute("UPDATE deals SET status='FAILED' WHERE id=?", (did,)); await db.commit()
    try: await bot.send_message(dl["seller_id"], "❌ Покупатель отметил сделку сорванной. Возможен негативный отзыв (через модерацию).")
    except Exception: pass
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=str(i), callback_data=f"reviewrate_{did}_{i}") for i in (1, 2)]])
    await cb.message.answer("Сделка сорвана. Оценка (1–2):", reply_markup=kb); await safe_answer(cb)
@dp.callback_query(F.data.startswith("dealdone_"))
async def cb_dealdone(cb):
    try: did = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        if not dl or cb.from_user.id not in (dl["buyer_id"], dl["seller_id"]) or dl["status"] != "AGREED": await safe_answer(cb, "Недоступно.", show_alert=True); return
        other = dl["seller_id"] if cb.from_user.id == dl["buyer_id"] else dl["buyer_id"]
        await db.execute("UPDATE deals SET status='PENDING_CONFIRM' WHERE id=?", (did,)); await db.commit()
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Подтверждаю", callback_data=f"dealconf_{did}")]])
    try: await bot.send_message(other, "🤝 Вторая сторона отметила завершение. Подтвердите.", reply_markup=kb)
    except Exception: pass
    await safe_answer(cb, "Ждём подтверждения.", show_alert=True)
@dp.callback_query(F.data.startswith("dealconf_"))
async def cb_dealconf(cb):
    try: did = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        if not dl or cb.from_user.id not in (dl["buyer_id"], dl["seller_id"]) or dl["status"] != "PENDING_CONFIRM": await safe_answer(cb, "Недоступно.", show_alert=True); return
        await db.execute("UPDATE deals SET status='COMPLETED', completed_at=? WHERE id=?", (utc_now().isoformat(), did)); await db.commit()
    for uid in (dl["buyer_id"], dl["seller_id"]):
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⭐️ Оставить отзыв", callback_data=f"review_{did}")]])
        try: await bot.send_message(uid, "✅ Сделка завершена. Оставьте отзыв.", reply_markup=kb)
        except Exception: pass
    await safe_answer(cb, "Завершена.")
@dp.callback_query(F.data.startswith("reviewrate_"))
async def cb_reviewrate(cb, state):
    p = cb.data.split("_")
    if len(p) < 3: await safe_answer(cb, "Некорректно.", show_alert=True); return
    await state.update_data(review_deal=int(p[1]), review_rating=int(p[2])); await state.set_state(ReviewEdit.waiting_text)
    await cb.message.answer(f"Оценка {p[2]}. Текст отзыва (20–500 символов):"); await safe_answer(cb)
@dp.callback_query(F.data.startswith("review_"))
async def cb_review(cb, state):
    try: did = int(cb.data.split("_")[1])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        async with db.execute("SELECT 1 FROM reviews WHERE deal_id=? AND author_id=?", (did, cb.from_user.id)) as c: ex = await c.fetchone()
    if not dl or dl["status"] != "COMPLETED" or cb.from_user.id not in (dl["buyer_id"], dl["seller_id"]) or ex:
        await safe_answer(cb, "Отзыв недоступен.", show_alert=True); return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=str(i), callback_data=f"reviewrate_{did}_{i}") for i in range(1, 6)]])
    await cb.message.answer("Оценка (1–5):", reply_markup=kb); await safe_answer(cb)
@dp.message(ReviewEdit.waiting_text, F.text)
async def review_text(m, state):
    d = await state.get_data(); did = d.get("review_deal"); rating = d.get("review_rating")
    txt = (m.text or "").strip()
    if not (20 <= len(txt) <= 500): await m.answer("Текст 20–500 символов."); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM deals WHERE id=?", (did,)) as c: dl = await c.fetchone()
        ok = dl and ((dl["status"] == "COMPLETED" and m.from_user.id in (dl["buyer_id"], dl["seller_id"])) or
                     (dl["status"] == "FAILED" and m.from_user.id == dl["buyer_id"]))
        if not ok: await state.clear(); await m.answer("Недоступно."); return
        if dl["status"] == "FAILED" and int(rating) > 2: await m.answer("Для сорванной сделки оценка 1–2."); return
        target = dl["seller_id"] if m.from_user.id == dl["buyer_id"] else dl["buyer_id"]
        await db.execute("INSERT OR IGNORE INTO reviews (deal_id, author_id, target_id, rating, text, status, created_at) VALUES (?,?,?,?,?,'PENDING',?)",
                         (did, m.from_user.id, target, rating, txt, utc_now().isoformat())); await db.commit()
        async with db.execute("SELECT id FROM reviews WHERE deal_id=? AND author_id=?", (did, m.from_user.id)) as c: rr = await c.fetchone()
    await state.clear(); rid = rr[0] if rr else 0
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Одобрить", callback_data=f"rev_ok_{rid}"), InlineKeyboardButton(text="❌ Отклонить", callback_data=f"rev_no_{rid}")]])
    try: await bot.send_message(ADMIN_ID, f"⭐️ Отзыв #{rid}\nОценка: {rating}\n{txt}", reply_markup=kb)
    except Exception: pass
    await m.answer("✅ Отзыв на модерации.")
@dp.callback_query(F.data.startswith("rev_ok_"))
async def cb_rev_ok(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: rid = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("UPDATE reviews SET status='APPROVED' WHERE id=?", (rid,)); await db.commit()
        async with db.execute("SELECT target_id, author_id FROM reviews WHERE id=?", (rid,)) as c: r = await c.fetchone()
    if r:
        try: await bot.send_message(r["author_id"], "✅ Ваш отзыв одобрен и опубликован.")
        except Exception: pass
        try: await bot.send_message(r["target_id"], "⭐️ О вас оставили новый отзыв.")
        except Exception: pass
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM listings WHERE user_id=? AND status IN ('ACTIVE','RESERVED')", (r["target_id"],)) as c: ads = await c.fetchall()
        for ad in ads:
            try:
                st = "ЗАРЕЗЕРВИРОВАНО" if row_get(ad, "status") == "RESERVED" else "АКТУАЛЬНО"
                cap = await rebuild_caption(ad, status=st)
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, ad["id"])); await db.commit()
                await asyncio.sleep(0.4)
            except Exception as e: log("rating refresh:", e)
    try:
        await cb.message.edit_text((cb.message.text or cb.message.caption or "") + "\n\n✅ Одобрен", reply_markup=None)
    except Exception:
        try: await cb.message.edit_reply_markup(reply_markup=None)
        except Exception: pass
    await safe_answer(cb, "Одобрен.")

@dp.callback_query(F.data.startswith("rev_no_"))
async def cb_rev_no(cb):
    if cb.from_user.id != ADMIN_ID: await safe_answer(cb, "Нет доступа", show_alert=True); return
    try: rid = int(cb.data.split("_")[2])
    except (IndexError, ValueError): await safe_answer(cb, "Некорректно.", show_alert=True); return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE reviews SET status='REJECTED' WHERE id=?", (rid,)); await db.commit()
    try:
        await cb.message.edit_text((cb.message.text or cb.message.caption or "") + "\n\n❌ Отклонён", reply_markup=None)
    except Exception:
        try: await cb.message.edit_reply_markup(reply_markup=None)
        except Exception: pass
    await safe_answer(cb, "Отклонён.")
async def stats_range(start, end=None):
    s = start.isoformat(); e = (end or utc_now()).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        async def cnt(q, pr=()):
            async with db.execute(q, pr) as c: return (await c.fetchone())[0]
        nu = await cnt("SELECT COUNT(*) FROM users WHERE first_seen>=? AND first_seen<?", (s, e))
        na = await cnt("SELECT COUNT(*) FROM listings WHERE created_at>=? AND created_at<?", (s, e))
        ap = await cnt("SELECT COUNT(*) FROM listings WHERE created_at>=? AND created_at<? AND status='ACTIVE'", (s, e))
        pc = await cnt("SELECT COUNT(*) FROM payments WHERE created_at>=? AND created_at<?", (s, e))
        ss = await cnt("SELECT COALESCE(SUM(amount),0) FROM payments WHERE created_at>=? AND created_at<?", (s, e))
        dl = await cnt("SELECT COUNT(*) FROM deals WHERE completed_at>=? AND completed_at<? AND status='COMPLETED'", (s, e))
        rv = await cnt("SELECT COUNT(*) FROM reviews WHERE created_at>=? AND created_at<? AND status='APPROVED'", (s, e))
    return nu, na, ap, pc, ss, dl, rv
@dp.message(Command("day"))
async def cmd_day(m):
    if m.from_user.id != ADMIN_ID: return
    nu, na, ap, pc, ss, dl, rv = await stats_range(_day_start())
    await m.answer(f"📊 За сегодня\n👥 {nu}\n📦 {na} (✅{ap})\n💳 {pc} → {ss}⭐️\n🤝 {dl}\n⭐️ {rv}")
@dp.message(Command("week"))
async def cmd_week(m):
    if m.from_user.id != ADMIN_ID: return
    nu, na, ap, pc, ss, dl, rv = await stats_range(_week_start())
    await m.answer(f"📊 За эту неделю\n👥 {nu}\n📦 {na} (✅{ap})\n💳 {pc} → {ss}⭐️\n🤝 {dl}\n⭐️ {rv}")
async def weekly_report():
    ws = _week_start(); prev = ws - timedelta(days=7)
    nu, na, ap, pc, ss, dl, rv = await stats_range(prev, ws)
    try: await bot.send_message(ADMIN_ID, f"📊 Итоги прошлой недели\n👥 {nu}\n📦 {na} (✅{ap})\n💳 {pc} → {ss}⭐️\n🤝 {dl}\n⭐️ {rv}")
    except Exception as e: log("weekly:", e)
@dp.message(Command("weekly"))
async def cmd_weekly(m):
    if m.from_user.id != ADMIN_ID: return
    await weekly_report(); await m.answer("✅ Выше.")
async def maybe_refill_staff():
    ws = _week_start().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT value FROM news_settings WHERE key='staff_week'") as c: r = await c.fetchone()
        if r and r[0] == ws: return
        for uid in STAFF_IDS:
            await db.execute("INSERT INTO users (user_id, first_seen, post_balance, web_enabled) VALUES (?,?,?,1) ON CONFLICT(user_id) DO UPDATE SET post_balance=?",
                             (uid, utc_now().isoformat(), STAFF_WEEKLY_BALANCE, STAFF_WEEKLY_BALANCE))
        await db.execute("INSERT OR REPLACE INTO news_settings (key, value) VALUES ('staff_week',?)", (ws,)); await db.commit()
    log(f"👑 staf-баланс = {STAFF_WEEKLY_BALANCE}")
@dp.message(Command("refill"))
async def cmd_refill(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        for uid in STAFF_IDS:
            await db.execute("INSERT INTO users (user_id, first_seen, post_balance, web_enabled) VALUES (?,?,?,1) ON CONFLICT(user_id) DO UPDATE SET post_balance=?",
                             (uid, utc_now().isoformat(), STAFF_WEEKLY_BALANCE, STAFF_WEEKLY_BALANCE))
        await db.commit()
    await m.answer(f"👑 Баланс staf = {STAFF_WEEKLY_BALANCE}.")
async def weekly_loop():
    last = None
    while True:
        try:
            now = datetime.now(timezone.utc)
            await maybe_refill_staff()
            if now.weekday() == 0 and now.hour == 9 and now.minute < 5:
                td = now.strftime("%Y-%m-%d")
                if last != td: await weekly_report(); last = td
        except Exception as e: log("weekly_loop:", e)
        await asyncio.sleep(60)
# ============ ЧАСТЬ 6/7 ============
@dp.callback_query(F.data.startswith("web_allow_"))
async def cb_web_allow(cb):
    tok = cb.data.split("_", 2)[2]; uid = cb.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM web_pending WHERE token=? AND user_id=? AND status='NEW'", (tok, uid)) as c:
            row = await c.fetchone()
        if not row:
            await safe_answer(cb, "Запрос устарел. Начните вход на сайте заново.", show_alert=True); return
        exp = (utc_now() + timedelta(minutes=10)).isoformat()
        await db.execute("UPDATE web_pending SET status='ALLOWED', expires_at=? WHERE token=?", (exp, tok))
        await db.execute("UPDATE users SET web_enabled=1, web_consent_at=? WHERE user_id=?", (utc_now().isoformat(), uid))
        await db.commit()
    await cb.message.answer(f"✅ Вход на сайт разрешён.\n\nОдноразовая ссылка (10 минут):\n{_site_base()}/webenter/{tok}\n\nУправление: /site")
    await safe_answer(cb, "Разрешено")
@dp.callback_query(F.data.startswith("web_deny_"))
async def cb_web_deny(cb):
    tok = cb.data.split("_", 2)[2]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE web_pending SET status='DENIED' WHERE token=? AND user_id=?", (tok, cb.from_user.id))
        await db.commit()
    await cb.message.answer("❌ Вход на сайт запрещён. Ничего не изменилось.")
    await safe_answer(cb, "Запрещено")
@dp.callback_query(F.data == "web_on")
async def cb_web_on(cb):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET web_enabled=1, web_consent_at=? WHERE user_id=?", (utc_now().isoformat(), cb.from_user.id))
        await db.commit()
    await cb.message.answer("✅ Вход на сайт разрешён.")
    await safe_answer(cb, "Разрешено")
@dp.callback_query(F.data == "web_off")
async def cb_web_off(cb):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET web_enabled=0 WHERE user_id=?", (cb.from_user.id))
        await db.execute("DELETE FROM web_sessions WHERE user_id=?", (cb.from_user.id))
        await db.commit()
    await cb.message.answer("🚫 Вход на сайт запрещён, сессии удалены.")
    await safe_answer(cb, "Запрещено")
class ChatReplyFilter(BaseFilter):
    async def __call__(self, m):
        if not m.reply_to_message: return False
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_messages'") as c:
                if not await c.fetchone(): return False
            async with db.execute("SELECT 1 FROM chat_messages WHERE tg_message_id=? LIMIT 1", (m.reply_to_message.message_id,)) as c:
                return await c.fetchone() is not None
@dp.message(ChatReplyFilter(), F.chat.type == ChatType.PRIVATE)
async def chat_seller_reply(m):
    rid = m.reply_to_message.message_id
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT chat_id FROM chat_messages WHERE tg_message_id=?", (rid,)) as c:
            r = await c.fetchone()
        if not r: return
        await db.execute("INSERT INTO chat_messages (chat_id, sender, text, created_at) VALUES (?,?,?,?)",
                         (r["chat_id"], "seller", (m.text or "")[:500], utc_now().isoformat()))
        await db.commit()
    await m.answer("✅ Передано покупателю на сайте.")
async def _brand_save_logo(data, mime):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS brand_assets(key TEXT PRIMARY KEY, data BLOB, mime TEXT, updated_at TEXT)")
        async with db.execute("PRAGMA table_info(brand_assets)") as c:
            cols = [r[1] for r in await c.fetchall()]
        now = utc_now().isoformat()
        vals = {"key": "logo", "data": data, "mime": mime, "updated_at": now,
                "updated": now, "created_at": now, "ts": now}
        use = [c for c in cols if c in vals]
        await db.execute(
            f"INSERT OR REPLACE INTO brand_assets ({','.join(use)}) VALUES ({','.join('?' for _ in use)})",
            tuple(vals[c] for c in use))
        await db.commit()
    try:
        from brand import reset_cache
        reset_cache()
    except Exception as e:
        log("brand reset_cache:", e)
async def _save_logo_bytes(raw):
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        im.thumbnail((1024, 1024))
        buf = io.BytesIO(); im.save(buf, "PNG")
        data = buf.getvalue(); mime = "image/png"
        try: open("logo.png", "wb").write(data)
        except Exception: pass
        try:
            os.makedirs("assets", exist_ok=True)
            open("assets/logo.png", "wb").write(data)
        except Exception: pass
    except Exception:
        data, mime = raw, "image/jpeg"
        try: open("logo.jpg", "wb").write(data)
        except Exception: pass
    await save_asset(DB_PATH, "logo", data, mime)
    await _brand_save_logo(data, mime)
    return len(data), mime
async def _logo_from_menu():
    src = MAIN_MENU_PHOTO
    if not src:
        return None
    if os.path.exists(src):
        raw = open(src, "rb").read()
    elif len(src) > 20:
        f = await bot.get_file(src)
        buf = io.BytesIO(); await bot.download_file(f.file_path, destination=buf)
        raw = buf.getvalue()
    else:
        return None
    return await _save_logo_bytes(raw)
@dp.message(Command("logosync"))
async def cmd_logosync(m):
    if m.from_user.id != ADMIN_ID: return
    try:
        r = await _logo_from_menu()
    except Exception as e:
        await m.answer(f"❌ Не удалось взять фото: {escape_html(scrub(e))}"); return
    if not r:
        await m.answer("❌ MAIN_MENU_PHOTO не задан или недоступен.\nЗагрузите вручную: /setlogo"); return
    size, mime = r
    await m.answer(f"✅ Логотип сайта обновлён из MAIN_MENU_PHOTO ({size//1024} КБ, {mime}).\n"
                   f"Проверьте: {_site_base()}/logo-mark")
@dp.message(Command("logosync"))
async def cmd_logosync(m):
    if m.from_user.id != ADMIN_ID: return
    try:
        r = await _logo_from_menu()
    except Exception as e:
        await m.answer(f"❌ Не удалось взять фото: {escape_html(scrub(e))}"); return
    if not r:
        await m.answer("❌ MAIN_MENU_PHOTO не задан или недоступен.\nЗагрузите вручную: /setlogo"); return
    size, mime = r
    await m.answer(f"✅ Логотип сайта взят из MAIN_MENU_PHOTO ({size//1024} КБ, {mime}).\nОбновите страницу сайта.")
@dp.message(Command("setlogo"))
async def cmd_setlogo(m, state):
    if m.from_user.id != ADMIN_ID: return
    src = m if m.photo else (m.reply_to_message if m.reply_to_message and m.reply_to_message.photo else None)
    if not src:
        await state.set_state(LogoEdit.waiting_photo)
        await m.answer("🖼 Пришлите логотип картинкой (лучше квадратный PNG).\nОн появится в шапке сайта и как иконка.\n/cancel — отмена")
        return
    f = await bot.get_file(src.photo[-1].file_id)
    buf = io.BytesIO(); await bot.download_file(f.file_path, destination=buf)
    size, mime = await _save_logo_bytes(buf.getvalue())
    await state.clear()
    await m.answer(f"✅ Логотип сохранён ({size//1024} КБ, {mime}).\nОбновите страницу сайта.")
@dp.message(LogoEdit.waiting_photo, F.photo, F.from_user.id == ADMIN_ID)
async def setlogo_photo(m, state):
    f = await bot.get_file(m.photo[-1].file_id)
    buf = io.BytesIO(); await bot.download_file(f.file_path, destination=buf)
    size, mime = await _save_logo_bytes(buf.getvalue())
    await state.clear()
    await m.answer(f"✅ Логотип сохранён ({size//1024} КБ, {mime}). Обновите страницу сайта.")
@dp.message(Command("logo"))
async def cmd_logo(m):
    if m.from_user.id != ADMIN_ID: return
    a = await get_asset(DB_PATH, "logo")
    b = None
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT length(data), mime FROM brand_assets WHERE key='logo'") as c:
                b = await c.fetchone()
    except Exception:
        pass
    files = [p for p in ("assets/logo.png", "logo.png", "logo.jpg", MAIN_MENU_PHOTO) if p and os.path.exists(p)]
    await m.answer(
        f"🖼 site_assets: {str(len(a[0])//1024) + ' КБ, ' + a[1] if a else 'пусто'}\n"
        f"🖼 brand_assets (его читает сайт): {str(b[0]//1024) + ' КБ, ' + b[1] if b else 'пусто'}\n"
        f"📁 Файлы: {', '.join(files) or 'нет'}\n\n"
        f"Взять из Render: /logosync\nЗагрузить своё: /setlogo\nПроверить: {_site_base()}/logo-mark")
@dp.message(Command("diag"))
async def cmd_diag(m):
    if m.from_user.id != ADMIN_ID: return
    now = utc_now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async def cnt(q):
            try:
                async with db.execute(q) as c: return (await c.fetchone())[0]
            except Exception: return "нет таблицы"
        statuses = []
        try:
            async with db.execute("SELECT status, COUNT(*) c FROM listings GROUP BY status ORDER BY c DESC") as c:
                statuses = [f"{r['status'] or 'NULL'}: {r['c']}" for r in await c.fetchall()]
        except Exception as e:
            statuses = [str(e)]
        async with db.execute("SELECT id,user_id,model,status,expires_at,photos FROM listings ORDER BY id DESC LIMIT 8") as c:
            rows = await c.fetchall()
        sp = await cnt("SELECT COUNT(*) FROM site_photos")
        sa = await cnt("SELECT COUNT(*) FROM site_assets")
        lg = await cnt("SELECT COUNT(*) FROM site_assets WHERE key='logo'")
        pay = await cnt("SELECT COUNT(*) FROM payments")
    lines = []
    for r in rows:
        exp = row_get(r, "expires_at", "") or ""
        tg = len([x for x in (row_get(r, "photos", "") or "").split(",") if x])
        flag = "ИСТЁК" if exp and exp < now else "ок"
        lines.append(f"#{r['id']} u{r['user_id']} {row_get(r,'status','')} {flag} фото{tg} {(row_get(r,'model','') or '')[:20]}")
    files = [p for p in ("logo.png", "logo.jpg", MAIN_MENU_PHOTO) if p and os.path.exists(p)]
    sz = os.path.getsize(DB_PATH)//1024 if os.path.exists(DB_PATH) else 0
    await m.answer("<pre>" + escape_html(
        f"БД: {DB_PATH} ({sz} КБ)\nСтатусы: {', '.join(statuses)}\n"
        f"site_photos: {sp} | site_assets: {sa} | logo в БД: {lg}\nПлатежей: {pay}\n"
        f"Файлы логотипа: {', '.join(files) or 'нет'}\nMAIN_MENU_PHOTO: {MAIN_MENU_PHOTO[:40]}\n\n"
        + "\n".join(lines)) + "</pre>", parse_mode="HTML")
@dp.message(Command("lots_all"))
async def cmd_lots_all(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT id,user_id,model,status FROM listings ORDER BY id DESC LIMIT 30") as c:
            rows = await c.fetchall()
    if not rows: await m.answer("Объявлений нет."); return
    await m.answer("Все объявления (любые статусы):\n<pre>" + escape_html("\n".join(
        f"#{r['id']} u{r['user_id']} {row_get(r,'status','')} {(row_get(r,'model','') or '')[:24]}" for r in rows)) + "</pre>", parse_mode="HTML")
@dp.message(Command("lastlot"))
async def cmd_lastlot(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT id, model, status, section, created_at FROM listings ORDER BY id DESC LIMIT 5") as c:
            rows = await c.fetchall()
    if not rows: await m.answer("Объявлений пока нет."); return
    lines = [f"#{r['id']} · {row_get(r,'model','—')} · {row_get(r,'status','')} · {get_section(r)} · {(row_get(r,'created_at','') or '')[:10]}" for r in rows]
    last = rows[0]["id"]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🔎 Карточка #{last}", callback_data=f"lot_{last}")],
        [InlineKeyboardButton(text=f"🌐 Открыть #{last} на сайте", url=f"{_site_base()}/lot/{last}")]])
    await m.answer("Последние объявления (сверху — самое новое):\n" + "\n".join(lines) +
                   f"\n\nКоманды:\n/lotinfo {last}\n/lotfix {last}", reply_markup=kb)
@dp.message(Command("lotinfo"))
async def cmd_lotinfo(m):
    if m.from_user.id != ADMIN_ID: return
    p = (m.text or "").split()
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/lotinfo ID"); return
    lid = int(p[1])
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    if not ad: await m.answer("Не найдено."); return
    sp = await get_site_photos(DB_PATH, "listing", lid)
    tg = [x for x in (row_get(ad, "photos", "") or "").split(",") if x]
    now = utc_now().isoformat(); exp = row_get(ad, "expires_at", "") or ""
    await m.answer(f"#{lid} {row_get(ad,'model','')}\nСтатус: {row_get(ad,'status')}\n"
                   f"Срок до: {exp[:16] or '—'}{' (истёк)' if exp and exp < now else ''}\n"
                   f"Фото: telegram {len(tg)}, сайт {len(sp)}\n"
                   f"Канал: {row_get(ad,'channel','—')} / {row_get(ad,'message_id','—')}\n"
                   f"Сайт: {_site_base()}/lot/{lid}\n\nВернуть в публикацию: /lotfix {lid}")
@dp.message(Command("lotfix"))
async def cmd_lotfix(m):
    if not await require_sudo(m): return
    p = (m.text or "").split()
    if len(p) < 2 or not p[1].isdigit(): await m.answer("/lotfix ID"); return
    lid = int(p[1])
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    if not ad: await m.answer("Нет такого ID."); return
    ne = (utc_now() + timedelta(days=7)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET status='ACTIVE', is_trial=0, expires_at=?, reserved_until=NULL WHERE id=?", (ne, lid)); await db.commit()
        async with db.execute("SELECT * FROM listings WHERE id=?", (lid,)) as c: ad = await c.fetchone()
    cap = await rebuild_caption(ad, status="АКТУАЛЬНО", promoted=bool(row_get(ad, "is_promoted", 0)))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, lid)); await db.commit()
    await ensure_save_kb(ad)
    try:
        base = _site_base()
        if base: await indexnow_ping([f"{base}/lot/{lid}", base + "/"])
    except Exception: pass
    await m.answer(f"✅ #{lid} снова активно до {ne[:10]}, подпись с 🇷🇺 обновлена.\n{_site_base()}/lot/{lid}")
@dp.message(Command("fix_ids"))
async def cmd_fix_ids(m):
    if not await require_sudo(m): return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT MAX(id) FROM listings") as c: max_id = (await c.fetchone())[0] or 0
        async with db.execute("SELECT COUNT(*) FROM listings") as c: cnt = (await c.fetchone())[0]
        await db.execute("INSERT OR REPLACE INTO sqlite_sequence (name, seq) VALUES ('listings', ?)", (max_id,))
        await db.commit()
    await m.answer(f"✅ Счётчик AUTOINCREMENT установлен на {max_id}\nВсего объявлений: {cnt}\nСледующее получит ID {max_id + 1}")
@dp.message(Command("fix_flags"))
async def cmd_fix_flags(m):
    if not await require_sudo(m): return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM listings ORDER BY id") as c: ads = await c.fetchall()
    st = await m.answer(f"🇷🇺 Обновляю подписи: 0/{len(ads)}")
    ok = fail = 0
    for i, ad in enumerate(ads, 1):
        s = row_get(ad, "status")
        stat = "ПРОДАНО" if s == "SOLD" else ("ЗАРЕЗЕРВИРОВАНО" if s == "RESERVED" else "АКТУАЛЬНО")
        try:
            cap = await rebuild_caption(ad, status=stat, promoted=bool(row_get(ad, "is_promoted", 0)))
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, ad["id"])); await db.commit()
            ok += 1
        except Exception as e:
            fail += 1; log(f"fix_flags {ad['id']}:", e)
        await asyncio.sleep(0.4)
        if i % 10 == 0:
            try: await st.edit_text(f"🇷🇺 Обновляю подписи: {i}/{len(ads)}")
            except Exception: pass
    await audit(f"🇷🇺 fix_flags {ok}/{fail}")
    await m.answer(f"✅ Обновлено подписей: {ok}\nОшибок: {fail}\nФлаг 🇷🇺 теперь во всех постах.")
@dp.message(Command("dbsize"))
async def cmd_dbsize(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("PRAGMA page_count") as c: pc = (await c.fetchone())[0]
        async with db.execute("PRAGMA page_size") as c: ps = (await c.fetchone())[0]
        async def q(sql):
            try:
                async with db.execute(sql) as c: return await c.fetchone()
            except Exception: return None
        sp = await q("SELECT COUNT(*), IFNULL(SUM(length(data)),0) FROM site_photos")
        spd = await q("SELECT COUNT(*), IFNULL(SUM(length(data)),0) FROM site_photos WHERE owner='draft'")
        sa = await q("SELECT COUNT(*), IFNULL(SUM(length(data)),0) FROM site_assets")
        li = await q("SELECT COUNT(*), IFNULL(SUM(length(IFNULL(full_caption,''))+length(IFNULL(description,''))+length(IFNULL(photos,''))),0) FROM listings")
        nd = await q("SELECT COUNT(*), IFNULL(SUM(length(IFNULL(summary,''))+length(IFNULL(title,''))),0) FROM news_drafts")
        cm = await q("SELECT COUNT(*), IFNULL(SUM(length(IFNULL(text,''))),0) FROM chat_messages")
    def mb(x): return f"{x/1048576:.2f} МБ"
    def row(name, r):
        if not r: return f"{name}: нет таблицы"
        return f"{name}: {r[0]} шт · {mb(r[1] or 0)}"
    await m.answer("<pre>" + escape_html(
        f"База всего: {mb(pc*ps)}\n\n"
        + row("site_photos (все)", sp) + "\n"
        + row("  из них черновики", spd) + "\n"
        + row("site_assets (логотип)", sa) + "\n"
        + row("listings (тексты)", li) + "\n"
        + row("news_drafts", nd) + "\n"
        + row("chat_messages", cm)) + "</pre>", parse_mode="HTML")
@dp.message(Command("dbclean"))
async def cmd_dbclean(m):
    if not await require_sudo(m): return
    st = await m.answer("🧹 Чищу…")
    cutoff_draft = (utc_now() - timedelta(days=2)).isoformat()
    cutoff_seen = (utc_now() - timedelta(days=90)).isoformat()
    cutoff_log = (utc_now() - timedelta(days=30)).isoformat()
    removed = {}
    async with aiosqlite.connect(DB_PATH) as db:
        async def ex(sql, pr=()):
            try:
                cur = await db.execute(sql, pr); return cur.rowcount or 0
            except Exception: return 0
        removed["фото черновиков"] = await ex(
            "DELETE FROM site_photos WHERE owner='draft' AND owner_id IN (SELECT id FROM site_drafts WHERE created_at<? AND status!='PAID')", (cutoff_draft,))
        removed["фото осиротевшие"] = await ex(
            "DELETE FROM site_photos WHERE owner='listing' AND owner_id NOT IN (SELECT id FROM listings)")
        removed["черновики старые"] = await ex("DELETE FROM site_drafts WHERE created_at<? AND status!='PAID'", (cutoff_draft,))
        removed["news_seen старые"] = await ex("DELETE FROM news_seen WHERE created_at<?", (cutoff_seen,))
        removed["news отклонённые"] = await ex("DELETE FROM news_drafts WHERE status='REJECTED' AND created_at<?", (cutoff_log,))
        removed["notify_log"] = await ex("DELETE FROM notify_log WHERE created_at<?", (cutoff_log,))
        await db.commit()
        await db.execute("VACUUM")
        async with db.execute("PRAGMA page_count") as c: pc = (await c.fetchone())[0]
        async with db.execute("PRAGMA page_size") as c: ps = (await c.fetchone())[0]
    lines = "\n".join(f"{k}: {v}" for k, v in removed.items())
    await st.edit_text(f"✅ Готово\n{lines}\n\nБаза теперь: {pc*ps/1048576:.2f} МБ")
@dp.message(Command("chatdiag"))
async def cmd_chatdiag(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT COUNT(*) c FROM chats") as c: nc = (await c.fetchone())["c"]
        async with db.execute("SELECT COUNT(*) c FROM chat_messages") as c: nm = (await c.fetchone())["c"]
        async with db.execute("SELECT id, chat_id, sender, substr(text,1,30) t, created_at, tg_message_id FROM chat_messages ORDER BY id DESC LIMIT 10") as c: rows = await c.fetchall()
        async with db.execute("SELECT id, listing_id, buyer_id, seller_id FROM chats ORDER BY id DESC LIMIT 10") as c: chs = await c.fetchall()
    lines = [f"#{r['id']} chat{r['chat_id']} {r['sender']} tg={r['tg_message_id']} «{r['t']}» {(r['created_at'] or '')[:16]}" for r in rows]
    cl = [f"chat#{r['id']} lot{r['listing_id']} buyer{r['buyer_id']} seller{r['seller_id']}" for r in chs]
    await m.answer(f"💬 Чатов: {nc}\nСообщений: {nm}\n\nПоследние сообщения:\n" + ("\n".join(lines) or "нет") +
                   "\n\nЧаты:\n" + ("\n".join(cl) or "нет"))
@dp.message(Command("addcols"))
async def cmd_addcols(m):
    if m.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("PRAGMA table_info(users)") as c:
            cols = {r[1] for r in await c.fetchall()}
        added = []
        if "web_enabled" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN web_enabled INTEGER DEFAULT 0"); added.append("web_enabled")
        if "web_consent_at" not in cols:
            await db.execute("ALTER TABLE users ADD COLUMN web_consent_at TEXT"); added.append("web_consent_at")
        await db.commit()
    await m.answer(f"✅ Добавлено: {', '.join(added) if added else 'ничего (уже есть)'}")
@dp.message(Command("addtables"))
async def cmd_addtables(m):
    if m.from_user.id != ADMIN_ID: return
    await init_web_db(DB_PATH)
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("CREATE TABLE IF NOT EXISTS brand_assets(key TEXT PRIMARY KEY, data BLOB, mime TEXT, updated_at TEXT)")
            async with db.execute("SELECT 1 FROM brand_assets WHERE key='logo'") as c:
                has = await c.fetchone()
        if not has:
            await _logo_from_menu()
            log("🖼 Логотип взят из MAIN_MENU_PHOTO")
    except Exception as e:
        log("logo autostart:", e)
    if not await get_asset(DB_PATH, "logo"):
        try:
            await _logo_from_menu()
            log("🖼 Логотип сайта взят из MAIN_MENU_PHOTO")
        except Exception as e:
            log("logo autostart:", e)
    await m.answer("✅ Веб-таблицы созданы/проверены:\n• web_sessions\n• web_pending\n• site_drafts\n• site_photos\n• site_assets\n• chats\n• chat_messages\n• web_ledger")
@dp.message(~F.text, F.chat.type == ChatType.PRIVATE)
async def handle_non_text(m, state):
    if m.successful_payment or m.pinned_message or m.new_chat_members or m.left_chat_member: return
    cur = await state.get_state()
    if cur == AdForm.uploading_photos.state: await m.answer("📸 Фото, не файл/видео.", reply_markup=photos_kb()); return
    if cur == AdForm.waiting_for_restore_db.state: await m.answer("📁 Файл базы — ДОКУМЕНТОМ.", reply_markup=restore_kb()); return
    if cur == NewsEdit.waiting_photo.state: await m.answer("🖼 Фото для резерва.", reply_markup=news_photo_kb()); return
    if cur == LogoEdit.waiting_photo.state: await m.answer("🖼 Пришлите логотип картинкой. /cancel — отмена"); return
    await m.answer("📎 Только текст.\nМеню 👇", reply_markup=bottom_menu())
@dp.message(F.text.startswith("/"), F.chat.type == ChatType.PRIVATE)
async def unknown_command(m): await m.answer("🤷 Нет команды. /menu", reply_markup=bottom_menu())
@dp.message(F.text, F.chat.type == ChatType.PRIVATE)
async def fallback_text(m): await m.answer("Не понял 🙂\n/menu", reply_markup=bottom_menu())
@web.middleware
async def webhook_guard(request, handler):
    if request.path != "/webhook": return await handler(request)
    ip = (request.headers.get("X-Forwarded-For") or request.remote or "").split(",")[0].strip()
    now = time.time(); rec = _webhook_bad.get(ip)
    if rec and rec[0] >= WEBHOOK_BAD_LIMIT and now - rec[1] < WEBHOOK_BAN_SECONDS: raise web.HTTPForbidden(text="banned")
    got = request.headers.get("X-Telegram-Bot-Api-Secret-Token") or ""
    if not hmac.compare_digest(got, WEBHOOK_SECRET):
        cnt = (rec[0]+1) if rec and now-rec[1] < WEBHOOK_BAN_SECONDS else 1
        _webhook_bad[ip] = [cnt, now]
        if cnt == WEBHOOK_BAD_LIMIT:
            try: await bot.send_message(ADMIN_ID, f"🚨 Атака вебхук\nIP <code>{escape_html(ip)}</code>")
            except Exception: pass
        raise web.HTTPUnauthorized(text="bad secret")
    if WEBHOOK_CHECK_IP:
        try: ad = ipaddress.ip_address(ip)
        except ValueError: raise web.HTTPForbidden(text="bad ip")
        if not any(ad in n for n in TELEGRAM_NETS): raise web.HTTPForbidden(text="not telegram")
    if len(_webhook_bad) > 5000: _webhook_bad.clear()
    return await handler(request)
async def setup_bot_commands():
    uc = [BotCommand(command="start", description="🏡 Главное меню"), BotCommand(command="menu", description="🏠 Меню"),
        BotCommand(command="profile", description="🥷🏻 Профиль"), BotCommand(command="my_lots", description="📚 Мои объявления"),
        BotCommand(command="subs", description="🔔 Подписки"), BotCommand(command="help", description="❓ Помощь"),
        BotCommand(command="ref", description="🎁 Пригласить друга"), BotCommand(command="site", description="🌐 Вход на сайт"),
        BotCommand(command="cancel", description="❌ Отменить")]
    ac = uc + [BotCommand(command="sudo", description="🔓 PIN"), BotCommand(command="security", description="🔐 Защита"),
        BotCommand(command="panic", description="🚨 Закрыть/открыть"), BotCommand(command="backup_status", description="📌 Хранилище"),
        BotCommand(command="backup", description="💾 Бэкап"), BotCommand(command="restore", description="📥 Восстановить"),
        BotCommand(command="restore_now", description="⚡ Из канала"), BotCommand(command="chatid", description="🆔 ID канала"),
        BotCommand(command="report", description="📊 Сегодня"), BotCommand(command="day", description="📊 За день"),
        BotCommand(command="week", description="📊 За неделю"), BotCommand(command="weekly", description="📊 Итоги недели"),
        BotCommand(command="dup", description="🔎 Проверить дубль"), BotCommand(command="refill", description="👑 Staf баланс"),
        BotCommand(command="dbcheck", description="🗂 Таблицы"), BotCommand(command="fix_buttons", description="🔘 Кнопки"),
        BotCommand(command="addcols", description="🩹 Миграция БД"), BotCommand(command="addtables", description="🌐 Веб-таблицы"),
        BotCommand(command="setlogo", description="🖼 Логотип сайта"), BotCommand(command="logo", description="🖼 Статус логотипа"),
        BotCommand(command="logosync", description="🖼 Логотип из MAIN_MENU_PHOTO"),
        BotCommand(command="chatdiag", description="💬 Диагностика чатов"),
        BotCommand(command="backups", description="📚 Бэкапы в канале"), BotCommand(command="restore_msg", description="♻️ Вернуть из бэкапа"),      
        BotCommand(command="diag", description="🩺 Диагностика"), BotCommand(command="lots_all", description="📋 Все статусы"),
        BotCommand(command="lastlot", description="🆕 Последние объявления"), BotCommand(command="lotinfo", description="🔎 Диагностика лота"),
        BotCommand(command="lotfix", description="♻️ Вернуть лот"), BotCommand(command="fix_flags", description="🇷🇺 Флаг во всех постах"),
        BotCommand(command="fix_ids", description="🔢 Починить нумерацию"),
        BotCommand(command="dbsize", description="💾 Размер базы"), BotCommand(command="dbclean", description="🧹 Чистка базы"),
        BotCommand(command="ban", description="⛔ Бан"), BotCommand(command="unban", description="✅ Разбан"),
        BotCommand(command="balance", description="📦 Баланс"), BotCommand(command="news", description="📰 Новости"),
        BotCommand(command="news_reset", description="♻️ Сброс новостей"), BotCommand(command="news_pending", description="🕓 Ожидающие новости"),
        BotCommand(command="news_on", description="🟢 Автосбор"), BotCommand(command="news_off", description="🔴 Стоп"),
        BotCommand(command="newsphoto", description="🖼 Фото"), BotCommand(command="news_stats", description="📈 Новости"),
        BotCommand(command="stats", description="📊 Статистика"), BotCommand(command="check_ads", description="📋 Объявления"),
        BotCommand(command="dbinfo", description="🗂 База"), BotCommand(command="broadcast", description="📢 Рассылка"),
        BotCommand(command="send", description="✉️ Написать"), BotCommand(command="users", description="👥 Пользователи"),
        BotCommand(command="fix_tags", description="♻️ Посты"), BotCommand(command="chat_clean", description="🧹 Клавиатура"),
        BotCommand(command="chat_reset", description="♻️ Чат"), BotCommand(command="chat_unpin", description="📌 Открепить"),
        BotCommand(command="chat_del", description="🗑 Удалить"), BotCommand(command="reload_menu", description="🔄 Меню")]
    for sc, cm in ((BotCommandScopeDefault(), []), (BotCommandScopeAllGroupChats(), []), (BotCommandScopeAllChatAdministrators(), []),
                   (BotCommandScopeAllPrivateChats(), []), (BotCommandScopeChat(chat_id=ADMIN_ID), ac)):
        try: await bot.set_my_commands(cm, scope=sc)
        except Exception as e: log(f"commands {type(sc).__name__}:", e)
async def startup_db_sync():
    if BACKUP_CHAT_ID is None:
        log("⚠️ Автосинк базы: BACKUP_CHAT_ID не задан")
        return "no_channel"
    os.makedirs(BACKUP_DIR, exist_ok=True)
    tmp = os.path.join(BACKUP_DIR, f"startup_{int(time.time())}.db")
    try:
        got = await restore_from_telegram(tmp)
    except Exception as e:
        log("❌ startup_db_sync download:", e)
        return "error"
    if not got:
        log("⚠️ Автосинк базы: закреплённый бэкап недоступен")
        try: os.remove(tmp)
        except Exception: pass
        return "no_backup"
    try:
        local_ok = os.path.exists(DB_PATH) and os.path.getsize(DB_PATH) > 1000
        if not local_ok:
            for sfx in ("-wal", "-shm"):
                try: os.remove(DB_PATH + sfx)
                except Exception: pass
            shutil.copy2(tmp, DB_PATH)
            n = await inspect_backup(DB_PATH)
            log(f"✅ База восстановлена из закрепа: {n} объявлений")
            return "restored"
        b_cnt = await inspect_backup(tmp)
        added = await merge_backup(tmp)
        log(f"✅ База сверена с закрепом: в бэкапе {b_cnt}, долито строк: {added}")
        return "merged"
    except Exception as e:
        log("❌ startup_db_sync:", e)
        return "error"
    finally:
        try: os.remove(tmp)
        except Exception: pass
async def on_startup(bot: Bot):
    global BOT_USERNAME
    mode = await startup_db_sync()
    restored = (mode == "restored")
    await init_db(); await ensure_favorites_table(); await maybe_refill_staff(); await setup_bot_commands()
    await init_web_db(DB_PATH)
    BOT_USERNAME = (await bot.get_me()).username or ""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    bu = _env("RENDER_EXTERNAL_URL")
    if bu:
        await bot.set_webhook(f"{bu}/webhook", secret_token=WEBHOOK_SECRET, drop_pending_updates=False); log(f"Webhook: {bu}/webhook")
    log(f"Защита ✅ | PIN {'✅' if ADMIN_PIN else '❌'} | хранилище {'✅' if BACKUP_CHAT_ID else '❌'} | staf {len(STAFF_IDS)} | bot @{BOT_USERNAME} | витрина {_site_base() or '—'}")
    if restored:
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                async with db.execute("SELECT COUNT(*) FROM listings") as c: n = (await c.fetchone())[0]
            await bot.send_message(ADMIN_ID, f"♻️ База восстановлена.\nОбъявлений: {n}")
        except Exception: pass
    note = {"restored": " (база восстановлена из закрепа)", "merged": " (база сверена с закрепом)",
            "no_backup": " (закреп недоступен!)", "no_channel": " (канал бэкапов не задан)", "error": ""}.get(mode, "")
    await audit("🟢 Бот запущен" + note)
    if mode in ("restored", "merged", "no_backup"):
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                async with db.execute("SELECT COUNT(*) FROM listings") as c: n = (await c.fetchone())[0]
            await bot.send_message(ADMIN_ID, f"♻️ Старт базы: {mode}\nОбъявлений в базе: {n}")
        except Exception: pass
async def health_check(request):
    n = 0
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT COUNT(*) FROM listings WHERE status IN ('ACTIVE','RESERVED')") as c: n = (await c.fetchone())[0]
    except Exception: pass
    return web.json_response({"status": "ok", "lots": n, "bot": BOT_USERNAME})
async def expire_loop():
    while True:
        try:
            now = utc_now().isoformat()
            async with aiosqlite.connect(DB_PATH) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("SELECT * FROM listings WHERE status IN ('ACTIVE','RESERVED') AND expires_at IS NOT NULL AND expires_at<=?", (now,)) as c: exp = await c.fetchall()
            for ad in exp:
                if row_get(ad, "status") == "ACTIVE":
                    async with aiosqlite.connect(DB_PATH) as db:
                        async with db.execute("SELECT auto_renew, post_balance FROM users WHERE user_id=?", (ad["user_id"],)) as c: u = await c.fetchone()
                    if u and u[0] and u[1] > 0 and (row_get(ad, "auto_renew_count", 0) or 0) < 3:
                        async with aiosqlite.connect(DB_PATH) as db:
                            await db.execute("UPDATE users SET post_balance=post_balance-1 WHERE user_id=?", (ad["user_id"],))
                            await db.execute("UPDATE listings SET expires_at=?, auto_renew_count=auto_renew_count+1 WHERE id=?", ((utc_now()+timedelta(days=7)).isoformat(), ad["id"]))
                            await db.commit()
                        await rebuild_caption(ad, status="АКТУАЛЬНО")
                        try: await bot.send_message(ad["user_id"], f"🔁 Автопродление «{row_get(ad,'model','')}» на 7 дней.")
                        except Exception: pass
                        continue
                async with aiosqlite.connect(DB_PATH) as db:
                    cur = await db.execute("UPDATE listings SET status='SOLD', is_promoted=0, promoted_until=NULL, reserved_until=NULL WHERE id=? AND status IN ('ACTIVE','RESERVED')", (ad["id"],)); await db.commit()
                    if cur.rowcount == 0: continue
                await unpin_first_posts(ad); cap = await rebuild_caption(ad, status="ПРОДАНО", promoted=False)
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, ad["id"])); await db.commit()
                await notify_favorites(ad["id"], "sold", f"❌ Лот «{row_get(ad,'model','')}» продан/снят.")
                try:
                    wr = " (было в резерве)" if row_get(ad, "status") == "RESERVED" else ""
                    await bot.send_message(ad["user_id"], f"⏰ Срок «{row_get(ad,'model','')}» закончился{wr}.\nОбъявление снято.\n\n{NO_DUP_WARN}\nПродлить или оставить проданным?",
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💸 Продлить размещение", callback_data=f"renew_{ad['id']}")],
                        [InlineKeyboardButton(text="✅ Продано, не продлевать", callback_data=f"confirm_sold_{ad['id']}")]]))
                except Exception as e: log("expire notify:", e)
        except Exception as e: log("expire_loop:", e)
        await asyncio.sleep(60)
async def reserve_loop():
    while True:
        try:
            now = utc_now().isoformat()
            async with aiosqlite.connect(DB_PATH) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("SELECT * FROM listings WHERE status='RESERVED' AND reserved_until IS NOT NULL AND reserved_until<=?", (now,)) as c: exp = await c.fetchall()
            for ad in exp:
                e2 = row_get(ad, "expires_at")
                if e2 and e2 <= now:
                    async with aiosqlite.connect(DB_PATH) as db:
                        await db.execute("UPDATE listings SET status='SOLD', is_promoted=0, promoted_until=NULL, reserved_until=NULL WHERE id=?", (ad["id"],)); await db.commit()
                    await unpin_first_posts(ad); cap = await rebuild_caption(ad, status="ПРОДАНО", promoted=False)
                    async with aiosqlite.connect(DB_PATH) as db:
                        await db.execute("UPDATE listings SET full_caption=? WHERE id=?", (cap, ad["id"])); await db.commit()
                    try: await bot.send_message(ad["user_id"], f"⏰ Резерв «{row_get(ad,'model','')}» истёк, срок тоже.\nСнято.",
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💸 Продлить", callback_data=f"renew_{ad['id']}")],
                        [InlineKeyboardButton(text="✅ Продано", callback_data=f"confirm_sold_{ad['id']}")]]))
                    except Exception: pass
                else:
                    async with aiosqlite.connect(DB_PATH) as db:
                        await db.execute("UPDATE listings SET status='ACTIVE', reserved_until=NULL WHERE id=?", (ad["id"],)); await db.commit()
                    await rebuild_caption(ad, status="АКТУАЛЬНО")
                    await notify_favorites(ad["id"], "unreserve", f"🔒→✅ «{row_get(ad,'model','')}» снова доступен.")
        except Exception as e: log("reserve_loop:", e)
        await asyncio.sleep(60)
async def buttons_loop():
    await asyncio.sleep(300)
    while True:
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("SELECT * FROM listings WHERE status IN ('ACTIVE','RESERVED') ORDER BY id") as c: ads = await c.fetchall()
            for ad in ads:
                await ensure_save_kb(ad); await asyncio.sleep(1.0)
        except Exception as e: log("buttons_loop:", e)
        await asyncio.sleep(6 * 3600)
async def unpin_loop():
    while True:
        try:
            now = utc_now().isoformat()
            async with aiosqlite.connect(DB_PATH) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("SELECT * FROM listings WHERE is_promoted=1 AND promoted_until IS NOT NULL AND promoted_until<=?", (now,)) as c: exp = await c.fetchall()
            for ad in exp:
                cap = await rebuild_caption(ad, status="АКТУАЛЬНО", promoted=False)
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute("UPDATE listings SET is_promoted=0, promoted_until=NULL, full_caption=? WHERE id=?", (cap, ad["id"])); await db.commit()
                await unpin_first_posts(ad)
        except Exception as e: log("unpin_loop:", e)
        await asyncio.sleep(60)
async def backup_loop():
    await asyncio.sleep(60)
    last_mtime = os.path.getmtime(DB_PATH) if os.path.exists(DB_PATH) else 0.0
    changed_at = 0.0
    last_backup = time.time()
    while True:
        await asyncio.sleep(20)
        try:
            if not (os.path.exists(DB_PATH) and BACKUP_CHAT_ID):
                continue
            mt = os.path.getmtime(DB_PATH); now = time.time()
            if mt != last_mtime:
                last_mtime = mt; changed_at = now
            due_change = changed_at and (now - changed_at >= 40) and (now - last_backup >= 90)
            due_plan = (now - last_backup) >= BACKUP_INTERVAL
            if not (due_change or due_plan):
                continue
            snap = await make_snapshot(); sp, enc = snap, None
            try:
                cap = f"Автобэкап {utc_now():%Y-%m-%d %H:%M}" + (" (после изменений)" if due_change else "")
                if BACKUP_PASSWORD and CRYPTO_OK:
                    enc = snap + "enc"; encrypt_file(snap, enc, BACKUP_PASSWORD); sp = enc; cap += "\n🔐 AES-GCM"
                if await send_backup_to_telegram(sp, cap):
                    last_backup = now; changed_at = 0.0
                    log(cap)
            finally:
                for p in (snap, enc):
                    if p:
                        try: os.remove(p)
                        except Exception: pass
                _cleanup_backups()
        except Exception as e:
            log("backup_loop:", e)
async def watchdog_loop():
    while True:
        await asyncio.sleep(300)
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                async with db.execute("PRAGMA quick_check") as c: res = (await c.fetchone())[0]
            if res != "ok": await bot.send_message(ADMIN_ID, f"🚨 База повреждена\n<code>{escape_html(res)}</code>")
            bu = _env("RENDER_EXTERNAL_URL")
            if not bu: continue
            want = f"{bu}/webhook"; info = await bot.get_webhook_info()
            if info.url != want:
                await bot.set_webhook(want, secret_token=WEBHOOK_SECRET)
                await bot.send_message(ADMIN_ID, "🚨 Вебхук восстановлен.")
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as s:
                    async with s.get(f"{bu}/health") as r: await r.text()
            except Exception as e: log("keepalive:", e)
        except Exception as e: log("watchdog:", e)
async def daily_report_loop():
    last = None
    while True:
        try:
            now = datetime.now(timezone.utc)
            if now.hour == 6 and now.minute < 5:
                td = now.strftime("%Y-%m-%d")
                if last != td: await daily_report(); last = td
        except Exception as e: log("daily_report_loop:", e)
        await asyncio.sleep(60)
async def main():
    global APP_REF
    await init_db()
    app = web.Application(client_max_size=25 * 1024 * 1024, middlewares=[webhook_guard])
    APP_REF = app
    app.router.add_get("/health", health_check)
    setup_catalog(app, DB_PATH, bot)
    setup_seo(app)
    setup_brand(app, DB_PATH)
    setup_seo_boost(app)
    setup_region(app)
    await init_web_db(DB_PATH)
    setup_web(app, DB_PATH, bot, ADMIN_ID, rebuild_caption, pin_first_posts, unpin_first_posts)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=WEBHOOK_SECRET).register(app, path="/webhook")
    dp.message.outer_middleware(AdminErrorMiddleware()); dp.callback_query.outer_middleware(AdminErrorMiddleware())
    dp.message.outer_middleware(BanCheckMiddleware()); dp.callback_query.outer_middleware(BanCheckMiddleware())
    dp.message.outer_middleware(PrivateOnlyMiddleware()); dp.callback_query.outer_middleware(PrivateOnlyMiddleware())
    dp.callback_query.outer_middleware(CallbackGuardMiddleware())
    dp.message.outer_middleware(PanicMiddleware()); dp.callback_query.outer_middleware(PanicMiddleware())
    dp.message.outer_middleware(RateLimitMiddleware(rate=0.7, burst=6))
    dp.callback_query.middleware(AntiSpamMiddleware(cooldown=2.0))
    dp.startup.register(on_startup); setup_application(app, dp, bot=bot)
    tasks = [asyncio.create_task(c) for c in (expire_loop(), reserve_loop(), buttons_loop(), unpin_loop(),
             backup_loop(), watchdog_loop(), news_loop(), daily_report_loop(), weekly_loop())]
    runner = web.AppRunner(app); await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(_env("PORT", "8080"))); await site.start()
    log(f"Порт {_env('PORT', '8080')}")
    try: await asyncio.Event().wait()
    finally:
        for t in tasks: t.cancel()
        for t in tasks:
            try: await t
            except asyncio.CancelledError: pass
        await runner.cleanup(); await bot.session.close()
if __name__ == "__main__":
    asyncio.run(main())
