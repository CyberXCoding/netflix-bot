import os
import sys
import subprocess
try:
    import aiogram
    import aiohttp
    import aiosqlite
except ImportError:
    print("Packages missing! Installing now...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "aiogram", "aiohttp", "aiosqlite", "--quiet"])
    print("Installation complete! Restarting bot...")
    os.execv(sys.executable, ['python'] + sys.argv)
import re
import asyncio
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

# ==========================================
# CONFIGURATION
# ==========================================
BOT_TOKEN = "8718558403:AAFL_J44AHQtZNW-3fFKiIA3IQOsBAH_nxk"
OWNER_ID = int("8157285805")
PORT = int(os.environ.get("PORT", 8080))

FSUB_PHOTO_LINK = "https://pasteboard.co/ucZFj6TIgw5D.png"
DASH_VIDEO_LINK = "https://t.me/Crunchyroll_Anime_in_Hindi_Dub_c/10544"

logging.basicConfig(level=logging.INFO)

# ==========================================
# EMOJIS & SMALL CAPS FONT ENGINE
# ==========================================
EMOJI_IDS = {
    "🔍": "5039649904264217620", "📊": "5190806721286657692", "👥": "5372926953978341366",
    "👨‍💻": "6113971389935391397", "👍": "5336864999811854206", "📣": "5298609030321691620",
    "📡": "5256134032852278918", "👤": "5373012449597335010", "💎": "5944994203846054620",
    "🏠": "5416041192905265756", "➕": "5393194986252542669", "➖": "5382261056078881010",
    "🚫": "5240241223632954241", "✅": "6172517356162520126", "❌": "5240241223632954241",
    "✏️": "5370951118698339120", "⌛": "5386367538735104399", "🎟️": "5377599075237502153",
    "💰": "5224257782013769471", "❤️": "6174898146729005438", "📞": "5947494995798789024",
    "✨": "5451636889717062286", "🗒️": "5767297774584339394", "🗣️": "5429405838345265756",
    "🗑️": "5382261056078881010", "📋": "5190806721286657692", "⚡": "5451636889717062286",
    "🛡️": "5242209018734198858", "⚠️": "5386367538735104399", "🎉": "6174898146729005438",
    "🆔": "6300666218063857694", "🔙": "5280766107504899554", "🔄": "5298609030321691620",
    "📍": "5372926953978341366", "🈳": "5334887270451260951", "netflix": "5318911503938634641",
    "🎮": "5451636889717062286", "📱": "5767297774584339394", "📸": "5298609030321691620",
    "📈": "5364125638275910182", "🌐": "5447410659077661506", "🎯": "5211157547645421280",
    "🎁": "5242625192475244017", "🔑": "5224257782013769471", "🎥": "5451636889717062286",
    "⚙️": "5370951118698339120"
}

CHAR_MAP = {
    'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ','j':'ᴊ','k':'ᴋ','l':'ʟ','m':'ᴍ',
    'n':'ɴ','o':'ᴏ','p':'ᴘ','q':'ǫ','r':'ʀ','s':'s','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'x','y':'ʏ','z':'ᴢ',
    'A':'ᴀ','B':'ʙ','C':'ᴄ','D':'ᴅ','E':'ᴇ','F':'ꜰ','G':'ɢ','H':'ʜ','I':'ɪ','J':'ᴊ','K':'ᴋ','L':'ʟ','M':'ᴍ',
    'N':'ɴ','O':'ᴏ','P':'ᴘ','Q':'ǫ','R':'ʀ','S':'s','T':'ᴛ','U':'ᴜ','V':'ᴠ','W':'ᴡ','X':'x','Y':'ʏ','Z':'ᴢ'
}

def ce(emoji: str) -> str:
    e_id = EMOJI_IDS.get(emoji)
    if e_id:
        safe_char = "🎥" if emoji == "netflix" else emoji
        return f'<tg-emoji emoji-id="{e_id}">{safe_char}</tg-emoji>'
    return emoji

def to_font(text: str) -> str:
    if not text: return ""
    parts = re.split(r'(<[^>]+>)', text)
    result = []
    for part in parts:
        if part.startswith('<') and part.endswith('>'):
            result.append(part)
        else:
            tokens = re.split(r'(\s+)', part)
            new_tokens = [t if t.strip() == '' or t.startswith('http') or 't.me' in t else ''.join(CHAR_MAP.get(c, c) for c in t) for t in tokens]
            result.append(''.join(new_tokens))
    return ''.join(result)

def format_text(text: str) -> str:
    if not text: return ""
    tokens = re.split(r'(<code>.*?</code>|<[^>]+>)', text, flags=re.DOTALL | re.IGNORECASE)
    result = []
    for token in tokens:
        if not token: continue
        if token.lower().startswith('<code>') or token.startswith('<'):
            result.append(token)
        else:
            for emoji in list(EMOJI_IDS.keys()):
                if emoji in token:
                    token = token.replace(emoji, ce(emoji))
            token = to_font(token)
            result.append(token)
    return ''.join(result)

# ==========================================
# DATABASE ENGINE - 10K+ Scale Ready
# ==========================================
DB_NAME = "database.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 0, referrals INTEGER DEFAULT 0, banned BOOLEAN DEFAULT 0, pending_ref INTEGER, ref_rewarded BOOLEAN DEFAULT 0)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS channels (id TEXT PRIMARY KEY, name TEXT, link TEXT, is_force BOOLEAN, seq INTEGER)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS tokens (id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, status TEXT DEFAULT 'available', claimed_by INTEGER)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value INTEGER)''')
        await db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('req_refs', 5)")
        await db.commit()

async def execute_query(query, args=(), fetchone=False, fetchall=False):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(query, args) as cursor:
            if fetchone:
                return await cursor.fetchone()
            elif fetchall:
                return await cursor.fetchall()
            else:
                await db.commit()
                return True

async def is_admin(user_id):
    if user_id == OWNER_ID: return True
    res = await execute_query("SELECT 1 FROM admins WHERE user_id = ?", (user_id,), fetchone=True)
    return bool(res)

async def get_bal(uid):
    res = await execute_query("SELECT balance FROM users WHERE user_id = ?", (uid,), fetchone=True)
    return res[0] if res else 0

async def set_bal(uid, amt):
    await execute_query("UPDATE users SET balance = ? WHERE user_id = ?", (amt, uid))

async def get_refs(uid):
    res = await execute_query("SELECT referrals FROM users WHERE user_id = ?", (uid,), fetchone=True)
    return res[0] if res else 0

async def set_refs(uid, amt):
    await execute_query("UPDATE users SET referrals = ? WHERE user_id = ?", (amt, uid))

async def is_banned(uid):
    res = await execute_query("SELECT banned FROM users WHERE user_id = ?", (uid,), fetchone=True)
    return bool(res[0]) if res else False

async def get_req_refs():
    res = await execute_query("SELECT value FROM settings WHERE key = 'req_refs'", fetchone=True)
    return res[0] if res else 5

async def get_channels():
    return await execute_query("SELECT id, name, link, is_force, seq FROM channels ORDER BY seq ASC", fetchall=True)

# ==========================================
# BOT SETUP - FAST MODE
# ==========================================
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

BOT_INFO = None
async def get_bot_username():
    global BOT_INFO
    if not BOT_INFO:
        BOT_INFO = await bot.get_me()
    return BOT_INFO.username

class AppState(StatesGroup):
    adm_bc_any = State()
    adm_wait_uid = State()
    adm_addpts = State()
    adm_setpts = State()
    adm_addrefs = State()
    adm_setrefs = State()
    wait_ch_pub = State()
    wait_ch_priv = State()
    wait_ch_name = State()
    wait_ch_link = State()
    wait_admin_add = State()
    wait_admin_del = State()
    wait_tokens = State()
    wait_req_refs = State()

# ==========================================
# KEYBOARDS
# ==========================================
def chunk_arr(lst, n):
    return [lst[i:i + n] for i in range(0, len(lst), n)]

def btn(text, data, emoji=None, style="primary"):
    b_text = to_font(text)
    kw = {"text": b_text}
    if data.startswith(("http", "tg://")):
        kw["url"] = data
    else:
        kw["callback_data"] = data
    if emoji and EMOJI_IDS.get(emoji):
        kw["icon_custom_emoji_id"] = EMOJI_IDS[emoji]
    if style:
        kw["style"] = style
    return InlineKeyboardButton(**kw)

async def main_kb(user_id):
    rows = [
        [btn("Get Netflix Now", "menu_netflix", "🎥", "primary")],
        [btn("Refer & Earn", "menu_refer", "🎁", "success"), btn("Support", f"tg://user?id=5823511592", "👨‍💻", "danger")]
    ]
    if await is_admin(user_id):
        rows.append([btn("Admin Panel", "adm_main", "🛡️", "primary")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[btn("Go Back", "go_home", "🔙", "primary")]])

def admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Statistics", "adm_stats", "📊", "success"), btn("Broadcast", "adm_bc", "📣", "primary")],
        [btn("Manage Users", "adm_user", "👤", "primary"), btn("Manage Tokens", "adm_tokens", "🔑", "primary")],
        [btn("Settings", "adm_settings", "⚙️", "danger"), btn("Force Join", "adm_ch", "📡", "primary")],
        [btn("Admins", "adm_admins", "👨‍💻", "danger"), btn("Home", "go_home", "🏠", "success")]
    ])

def tokens_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Add Tokens", "tok_add", "➕", "success"), btn("View Stock", "tok_view", "📋", "primary")],
        [btn("Go Back", "adm_main", "🔙", "primary")]
    ])

def settings_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Edit Required Refers", "set_req_refs", "✏️", "primary")],
        [btn("Go Back", "adm_main", "🔙", "primary")]
    ])

def admins_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Add Admin", "admin_add", "➕", "success"), btn("Remove Admin", "admin_del", "🗑️", "danger")],
        [btn("Admin List", "admin_list", "📋", "primary")],
        [btn("Go Back", "adm_main", "🔙", "primary")]
    ])

def channels_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Add Channel", "ch_add", "➕", "success"), btn("Remove Channel", "ch_remove", "🗑️", "danger")],
        [btn("Clear All", "ch_reset", "🗑️", "danger")],
        [btn("Go Back", "adm_main", "🔙", "primary")]
    ])

def user_panel_kb(uid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [btn("Ban User", f"adm_act:ban:{uid}", "🚫", "danger"), btn("Unban User", f"adm_act:unban:{uid}", "✅", "success")],
        [btn("Add Points", f"adm_act:addpts:{uid}", "➕", "success"), btn("Set Points", f"adm_act:setpts:{uid}", "✏️", "primary")],
        [btn("Add Refers", f"adm_act:addrefs:{uid}", "➕", "success"), btn("Set Refers", f"adm_act:setrefs:{uid}", "✏️", "primary")],
        [btn("Go Back", "adm_main", "🔙", "primary")]
    ])

# ==========================================
# HELPERS
# ==========================================
async def check_force_join(user_id):
    channels = await get_channels()
    if not channels: return True, []
    missing = []
    for ch in channels:
        ch_id, name, link, is_force, _ = ch
        if is_force:
            try:
                member = await bot.get_chat_member(chat_id=ch_id, user_id=user_id)
                if member.status not in ['member', 'administrator', 'creator']:
                    missing.append(ch)
            except Exception:
                missing.append(ch)
    return len(missing) == 0, channels

async def process_referral(user_id):
    user = await execute_query("SELECT pending_ref, ref_rewarded FROM users WHERE user_id = ?", (user_id,), fetchone=True)
    if user and user[0] and not user[1]:
        pending_ref = user[0]
        cur_refs = await get_refs(pending_ref)
        cur_bal = await get_bal(pending_ref)
        await set_refs(pending_ref, cur_refs + 1)
        await set_bal(pending_ref, cur_bal + 1)
        await execute_query("UPDATE users SET ref_rewarded = 1 WHERE user_id = ?", (user_id,))
        try:
            await bot.send_message(pending_ref, format_text("🎉 Rᴇꜰᴇʀʀᴀʟ Cᴏɴꜰɪʀᴍᴇᴅ! Bᴏɴᴜs: +1 Point Hᴀs Bᴇᴇɴ Aᴅᴅᴇᴅ Tᴏ ʏᴏᴜʀ ʙᴀʟᴀɴᴄᴇ. ʏᴏᴜ ᴀʀᴇ ᴏɴᴇ sᴛᴇᴘ ᴄʟᴏsᴇʀ ᴛᴏ ɢᴇᴛᴛɪɴɢ ᴀ ᴘʀᴇᴍɪᴜᴍ ɴᴇᴛꜰʟɪx ᴀᴄᴄᴏᴜɴᴛ."))
        except: pass

async def send_home(message_or_call, user_id, full_name):
    bot_user = await get_bot_username()
    link = f"https://t.me/{bot_user}?start=ref{user_id}"
    req_refs = await get_req_refs()
    pts = await get_bal(user_id)
    refs = await get_refs(user_id)
    progress = f"({pts}/{req_refs} points)"
    txt = format_text(
        "netflix <b>NETFLIX PREMIUM DASHBOARD</b>\n\n"
        f"👤 <b>User:</b> <code>{full_name}</code>\n"
        f"🆔 <b>Account ID:</b> <code>{user_id}</code>\n\n"
        f"💰 <b>Current Points:</b> <code>{pts}</code>\n"
        f"👥 <b>Total Referrals:</b> <code>{refs}</code>\n"
        f"🎟️ <b>Goal to Unlock:</b> <b>{req_refs} Points</b> {progress}\n\n"
        "🗒️ <b>Your Unique Invite Link:</b>\n"
    ) + f"<code>{link}</code>"
    kb = await main_kb(user_id)
    if isinstance(message_or_call, types.CallbackQuery):
        call = message_or_call
        try: await call.message.delete()
        except: pass
        try: await call.message.answer_video(video=DASH_VIDEO_LINK, caption=txt, reply_markup=kb)
        except: await call.message.answer(text=txt + "\n\n<i>(Media load failed)</i>", reply_markup=kb)
    else:
        msg = message_or_call
        try: await msg.answer_video(video=DASH_VIDEO_LINK, caption=txt, reply_markup=kb)
        except: await msg.answer(text=txt + "\n\n<i>(Media load failed)</i>", reply_markup=kb)

def build_bar(percent):
    filled = percent // 10
    return "[" + "█" * filled + "░" * (10 - filled) + f"] {percent}%"

async def generate_netflix_link(chat_id, user_id):
    init_txt = format_text("⌛ <b>Connecting to Secure Server...</b>")
    msg = await bot.send_message(chat_id, init_txt)
    steps = [(20, "Verifying user session..."), (50, "Fetching premium token..."), (80, "Generating unique access URL..."), (100, "Finalizing authentication...")]
    for p, c in steps:
        await asyncio.sleep(1)
        await msg.edit_text(format_text(f"⌛ <b>Processing Request...</b>\n<code>{build_bar(p)}</code>\n\n<b>Status:</b> {c}"))
    token_row = await execute_query("SELECT id, token FROM tokens WHERE status = 'available' LIMIT 1", fetchone=True)
    if not token_row:
        await msg.edit_text(format_text("⚠️ <b>Out of Stock!</b>\n\nTokens ran out during processing. Please inform the administrator to restock."), reply_markup=back_kb())
        return
    t_id, token_str = token_row
    await execute_query("UPDATE tokens SET status = 'claimed', claimed_by = ? WHERE id = ?", (user_id, t_id))
    req_refs = await get_req_refs()
    cur_bal = await get_bal(user_id)
    await set_bal(user_id, cur_bal - req_refs)
    url = f"https://www.netflix.com/unsupported?nftoken={token_str}"
    final_txt = format_text("✅ <b>Access Granted Successfully!</b>\n\nnetflix <b>Your Premium Netflix Link:</b>\n") + f"<code>{url}</code>\n\n" + format_text("🛡️ <b>Strict Instructions:</b>\n1. Copy the full link provided above.\n2. Paste it in your web browser for direct login.\n3. Do not share this link with anyone else to prevent account lock!")
    btn_kb = InlineKeyboardMarkup(inline_keyboard=[[btn("Open Netflix Account", url, "🗒️", "success")], [btn("Back to Dashboard", "go_home", "🔙", "primary")]])
    await msg.edit_text(final_txt, reply_markup=btn_kb)

# ==========================================
# USER HANDLERS
# ==========================================
@dp.message(CommandStart())
async def cmd_start(msg: types.Message, state: FSMContext):
    await state.clear()
    uid = msg.from_user.id
    args = msg.text.split()[1:] if len(msg.text.split()) > 1 else None
    if await is_banned(uid):
        return await msg.answer("🚫 <b>ACCESS LOCKED</b>\n\nYou are not authorized to use this system due to policy violations.")
    user = await execute_query("SELECT * FROM users WHERE user_id = ?", (uid,), fetchone=True)
    if not user:
        ref_id = None
        if args and args[0].startswith("ref"):
            try:
                r = int(args[0].replace("ref", ""))
                if r != uid: ref_id = r
            except: pass
        await execute_query("INSERT INTO users (user_id, pending_ref) VALUES (?, ?)", (uid, ref_id))
        if ref_id:
            try: await bot.send_message(ref_id, format_text("✅ <b>New Referral Detected!</b>\n\nA user joined via your link. Waiting for them to complete channel verification..."))
            except: pass
    _, all_ch = await check_force_join(uid)
    if all_ch:
        kb_rows = []
        row = []
        for ch in all_ch:
            row.append(btn(ch[1], ch[2], "📣", "primary"))
            if len(row) == 2:
                kb_rows.append(row)
                row = []
        if row: kb_rows.append(row)
        kb_rows.append([btn("I Have Joined", "check_fsub", "✅", "success")])
        txt = format_text("🛡️ ᴀᴄᴄᴇss ʀᴇsᴛʀɪᴄᴛᴇᴅ\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\nᴘʟᴇᴀsᴇ ᴊᴏɪɴ ᴏᴜʀ ᴄʜᴀɴɴᴇʟs ᴛᴏ ᴄᴏɴᴛɪɴᴜᴇ ᴜsɪɴɢ ᴛʜᴇ ʙᴏᴛ.")
        await msg.answer_photo(photo=FSUB_PHOTO_LINK, caption=txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))
        return
    await process_referral(uid)
    await send_home(msg, uid, msg.from_user.full_name)

@dp.callback_query(F.data == "check_fsub")
async def cb_check_fsub(call: types.CallbackQuery):
    passed, _ = await check_force_join(call.from_user.id)
    if passed:
        await call.answer(to_font("Verified successfully!"), show_alert=False)
        await process_referral(call.from_user.id)
        await send_home(call, call.from_user.id, call.from_user.full_name)
    else:
        await call.answer(to_font("Please join all mandatory channels first!"), show_alert=True)

@dp.callback_query(F.data.in_({"go_home", "menu_main"}))
async def cb_home(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await send_home(call, call.from_user.id, call.from_user.full_name)

@dp.callback_query(F.data == "menu_refer")
async def cb_refer(call: types.CallbackQuery):
    bot_user = await get_bot_username()
    link = f"https://t.me/{bot_user}?start=ref{call.from_user.id}"
    req_refs = await get_req_refs()
    txt = format_text(
        "🎁 <b>Referral Program Overview</b>\n\n"
        f"💎 <b>Reward System:</b> <code>1 Refer = 1 Point</code>\n"
        f"🎟️ <b>Required to Unlock Netflix:</b> <code>{req_refs} Points</code>\n\n"
        "Share this link with your friends. Once they start the bot and join our channels, you will automatically receive points!\n\n"
        "🗒️ <b>Your Personal Invite Link:</b>\n"
    ) + f"<code>{link}</code>"
    await call.message.edit_caption(caption=txt, reply_markup=back_kb())

@dp.callback_query(F.data == "menu_netflix")
async def cb_get_netflix(call: types.CallbackQuery):
    uid = call.from_user.id
    pts = await get_bal(uid)
    req_refs = await get_req_refs()
    if pts < req_refs:
        txt = format_text(f"🚫 <b>Insufficient Points</b>\n\nYou need exactly <b>{req_refs} Points</b> to claim a premium Netflix account.\nYou currently have <b>{pts} Points</b>.\n\nKeep inviting friends via your referral link to earn more points quickly!")
        return await call.message.edit_caption(caption=txt, reply_markup=back_kb())
    token_avail = await execute_query("SELECT COUNT(*) FROM tokens WHERE status = 'available'", fetchone=True)
    if not token_avail or token_avail[0] == 0:
        txt = format_text("⚠️ <b>Stock Empty!</b>\n\nWe are currently out of Netflix accounts. Please message the admin to restock the database immediately!")
        return await call.message.edit_caption(caption=txt, reply_markup=back_kb())
    await call.message.delete()
    await generate_netflix_link(call.message.chat.id, uid)

# ==========================================
# ADMIN PANEL
# ==========================================
@dp.callback_query(F.data == "adm_main")
async def cb_adm_main(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.clear()
    await call.message.delete()
    await call.message.answer(format_text("🛡️ <b>Advanced Admin Panel</b>\n\nManage users, tokens, settings, and broadcasts seamlessly."), reply_markup=admin_kb())

@dp.callback_query(F.data == "adm_stats")
async def cb_adm_stats(call: types.CallbackQuery):
    if not await is_admin(call.from_user.id): return
    tot = await execute_query("SELECT COUNT(*) FROM users", fetchone=True)
    avail = await execute_query("SELECT COUNT(*) FROM tokens WHERE status = 'available'", fetchone=True)
    claimed = await execute_query("SELECT COUNT(*) FROM tokens WHERE status = 'claimed'", fetchone=True)
    txt = format_text(f"📊 <b>Live System Statistics</b>\n\n👥 Total Active Users: <code>{tot[0]}</code>\n🟢 Available Netflix Tokens: <code>{avail[0]}</code>\n🔴 Claimed Netflix Tokens: <code>{claimed[0]}</code>")
    await call.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn("Go Back", "adm_main", "🔙", "primary")]]))

@dp.callback_query(F.data == "adm_bc")
async def cb_adm_bc(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(AppState.adm_bc_any)
    await call.message.edit_text(format_text("📣 <b>Broadcast Engine</b>\n\nSend the message (Text/Image/Video) you want to broadcast to all users:"), reply_markup=back_kb())

async def background_broadcast(msg: types.Message, admin_id: int, status_msg: types.Message):
    users = await execute_query("SELECT user_id FROM users", fetchall=True)
    sent, failed = 0, 0
    for u in users:
        try:
            await msg.copy_to(chat_id=u[0])
            sent += 1
            await asyncio.sleep(0.04)
        except: failed += 1
    try:
        await status_msg.edit_text(format_text(f"📣 <b>Broadcast Completed Successfully</b>\n\n✅ Delivered to: <code>{sent}</code> users\n❌ Failed to reach: <code>{failed}</code> users"), reply_markup=back_kb())
    except: pass

@dp.message(AppState.adm_bc_any)
async def process_adm_bc(msg: types.Message, state: FSMContext):
    if not await is_admin(msg.from_user.id): return
    await state.clear()
    m = await msg.answer(format_text("⌛ <b>Broadcast has been initiated in the background... You can continue using the bot.</b>"))
    asyncio.create_task(background_broadcast(msg, msg.from_user.id, m))

@dp.callback_query(F.data == "adm_user")
async def cb_adm_user(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(AppState.adm_wait_uid)
    await call.message.edit_text(format_text("👤 <b>Manage Users</b>\n\nPlease send the User ID:"), reply_markup=back_kb())

@dp.message(AppState.adm_wait_uid)
async def process_adm_user(msg: types.Message, state: FSMContext):
    if not await is_admin(msg.from_user.id): return
    await state.clear()
    if not msg.text.isdigit(): return await msg.answer("Invalid UID formatted string.", reply_markup=back_kb())
    uid = int(msg.text)
    is_ban = await is_banned(uid)
    banned = "YES" if is_ban else "NO"
    pts = await get_bal(uid)
    refs = await get_refs(uid)
    txt = format_text(f"👤 <b>User Control Panel</b>\n\n🆔 User ID: <code>{uid}</code>\n💰 Current Points: <code>{pts}</code>\n👥 Total Referrals: <code>{refs}</code>\n🚫 Banned Status: <code>{banned}</code>")
    await msg.answer(txt, reply_markup=user_panel_kb(uid))

@dp.callback_query(F.data.startswith("adm_act:"))
async def cb_adm_act(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    _, act, uid_str = call.data.split(":")
    uid = int(uid_str)
    if act == "ban":
        await execute_query("UPDATE users SET banned = 1 WHERE user_id = ?", (uid,))
        await call.message.edit_text(format_text(f"🚫 <b>User Banned Successfully</b>\n\nUID: <code>{uid}</code>"), reply_markup=user_panel_kb(uid))
    elif act == "unban":
        await execute_query("UPDATE users SET banned = 0 WHERE user_id = ?", (uid,))
        await call.message.edit_text(format_text(f"✅ <b>User Unbanned Successfully</b>\n\nUID: <code>{uid}</code>"), reply_markup=user_panel_kb(uid))
    elif act in ["addpts", "setpts", "addrefs", "setrefs"]:
        await state.update_data(target_uid=uid)
        st_map = {"addpts": AppState.adm_addpts, "setpts": AppState.adm_setpts, "addrefs": AppState.adm_addrefs, "setrefs": AppState.adm_setrefs}
        await state.set_state(st_map[act])
        t_map = {"addpts": "➕ <b>Add Points to User</b>", "setpts": "✏️ <b>Override Points Balance</b>", "addrefs": "➕ <b>Add Referrals to User</b>", "setrefs": "✏️ <b>Override Total Referrals</b>"}
        await call.message.edit_text(format_text(f"{t_map[act]}\n\nPlease send the integer value:"), reply_markup=back_kb())

@dp.message(AppState.adm_addpts)
@dp.message(AppState.adm_setpts)
@dp.message(AppState.adm_addrefs)
@dp.message(AppState.adm_setrefs)
async def process_adm_mod(msg: types.Message, state: FSMContext):
    if not await is_admin(msg.from_user.id): return
    st = await state.get_state()
    data = await state.get_data()
    uid = data['target_uid']
    await state.clear()
    if not msg.text.lstrip('-').isdigit(): return await msg.answer("Error: Input must be a valid number.", reply_markup=back_kb())
    val = int(msg.text)
    if st == AppState.adm_addpts.state:
        cur = await get_bal(uid)
        await set_bal(uid, cur + val)
    elif st == AppState.adm_setpts.state: await set_bal(uid, val)
    elif st == AppState.adm_addrefs.state:
        cur = await get_refs(uid)
        await set_refs(uid, cur + val)
    elif st == AppState.adm_setrefs.state: await set_refs(uid, val)
    await msg.answer(format_text("✅ <b>Database values updated successfully.</b>"), reply_markup=user_panel_kb(uid))

@dp.callback_query(F.data == "adm_tokens")
async def cb_adm_tokens(call: types.CallbackQuery):
    if not await is_admin(call.from_user.id): return
    await call.message.edit_text(format_text("🔑 <b>Token Management Hub</b>\n\nAdd new Netflix tokens or review the current database stock."), reply_markup=tokens_kb())

@dp.callback_query(F.data == "tok_view")
async def cb_tok_view(call: types.CallbackQuery):
    if not await is_admin(call.from_user.id): return
    avail = await execute_query("SELECT COUNT(*) FROM tokens WHERE status = 'available'", fetchone=True)
    claimed = await execute_query("SELECT COUNT(*) FROM tokens WHERE status = 'claimed'", fetchone=True)
    txt = format_text(f"📋 <b>Detailed Stock Statistics</b>\n\n🟢 Available Ready Tokens: <b>{avail[0]}</b>\n🔴 Claimed & Used Tokens: <b>{claimed[0]}</b>")
    await call.message.edit_text(txt, reply_markup=tokens_kb())

@dp.callback_query(F.data == "tok_add")
async def cb_tok_add(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(AppState.wait_tokens)
    txt = format_text("➕ <b>Add Netflix Tokens</b>\n\nSend your tokens in the chat. You can send multiple tokens at once by separating them with a new line (Enter key).\n\n<i>Note: The system auto-extracts tokens if you paste the full unsupported Netflix URL.</i>")
    await call.message.edit_text(txt, reply_markup=back_kb())

@dp.message(AppState.wait_tokens)
async def process_tok_add(msg: types.Message, state: FSMContext):
    if not await is_admin(msg.from_user.id): return
    lines = msg.text.split('\n')
    added, dupes = 0, 0
    for line in lines:
        line = line.strip()
        if not line: continue
        token = line.split("nftoken=")[-1].strip() if "nftoken=" in line else line
        try:
            await execute_query("INSERT INTO tokens (token) VALUES (?)", (token,))
            added += 1
        except Exception:
            dupes += 1
    await state.clear()
    txt = format_text(f"✅ <b>Token Processing Complete</b>\n\n➕ Successfully Added: <code>{added}</code>\n⚠️ Duplicates Ignored: <code>{dupes}</code>")
    await msg.answer(txt, reply_markup=tokens_kb())

@dp.callback_query(F.data == "adm_settings")
async def cb_adm_settings(call: types.CallbackQuery):
    if not await is_admin(call.from_user.id): return
    req = await get_req_refs()
    txt = format_text(f"⚙️ <b>Core Bot Settings</b>\n\n🎟️ Target Points Required for 1 Netflix Account: <b>{req}</b>")
    await call.message.edit_text(txt, reply_markup=settings_kb())

@dp.callback_query(F.data == "set_req_refs")
async def cb_set_req_refs(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    await state.set_state(AppState.wait_req_refs)
    await call.message.edit_text(format_text("✏️ <b>Modify Target Settings</b>\n\nSend the new required amount integer:"), reply_markup=back_kb())

@dp.message(AppState.wait_req_refs)
async def process_set_req_refs(msg: types.Message, state: FSMContext):
    if not await is_admin(msg.from_user.id): return
    if not msg.text.isdigit(): return await msg.answer("Error: Please provide a valid number.", reply_markup=back_kb())
    val = int(msg.text)
    await execute_query("REPLACE INTO settings (key, value) VALUES ('req_refs', ?)", (val,))
    await state.clear()
    await msg.answer(format_text(f"✅ <b>Settings Updated Successfully!</b>\n\nUsers will now be required to collect {val} points to unlock Netflix."), reply_markup=settings_kb())

@dp.callback_query(F.data == "adm_ch")
async def cb_adm_ch(call: types.CallbackQuery):
    if not await is_admin(call.from_user.id): return
    channels = await get_channels()
    txt = format_text("📡 <b>Force Join Channel Configuration</b>\n\n")
    if not channels: txt += "No mandatory channels are currently configured."
    else:
        for i, ch in enumerate(channels, 1):
            force = "YES" if ch[3] else "NO"
            txt += f"<b>{i}.</b> {ch[1]} (<code>{ch[0]}</code>) [Enforced: {force}]\n"
    await call.message.edit_text(txt, reply_markup=channels_kb())

@dp.callback_query(F.data == "ch_add")
async def cb_ch_add(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Public Channel", "ch_type_pub", "📡", "primary")],
        [btn("Private Channel", "ch_type_priv", "🛡️", "danger")],
        [btn("Go Back", "adm_ch", "🔙", "primary")]
    ])
    await call.message.edit_text(format_text("➕ <b>Add Verification Channel</b>\n\nPlease select the channel visibility type:"), reply_markup=kb)

@dp.callback_query(F.data.in_({"ch_type_pub", "ch_type_priv"}))
async def cb_ch_type(call: types.CallbackQuery, state: FSMContext):
    if not await is_admin(call.from_user.id): return
    if call.data == "ch_type_pub":
        await state.set_state(AppState.wait_ch_pub)
        await call.message.edit_text(format_text("📡 <b>Public Channel Setup</b>\n\nSend the @username or t.me link:"), reply_markup=back_kb())
    else:
        await state.set_state(AppState.wait_ch_priv)
        await call.message.edit_text(format_text("🛡️ <b>Private Channel Setup</b>\n\nSend the exact Channel ID (It must strictly start with -100):"), reply_markup=back_kb())

@dp.message(AppState.wait_ch_pub)
async def process_ch_pub(msg: types.Message, state: FSMContext):
    inp = msg.text.strip()
    if "t.me/" in inp:
        ch_id = "@" + inp.split("t.me/")[-1].replace("/", "")
        ch_link = inp
    elif inp.startswith("@"):
        ch_id = inp
        ch_link = "https://t.me/" + inp[1:]
    else:
        ch_id = "@" + inp
        ch_link = "https://t.me/" + inp
    await state.update_data(c_id=ch_id, c_link=ch_link, c_type="pub")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Yes (Mandatory)", "ch_force_yes", "⚠️", "danger"), btn("No (Optional)", "ch_force_no", "✅", "success")],
        [btn("Go Back", "adm_ch", "🔙", "primary")]
    ])
    await msg.answer(format_text("📡 <b>Enforce Join</b>\n\nDo you want to strictly force users to join this channel?"), reply_markup=kb)

@dp.message(AppState.wait_ch_priv)
async def process_ch_priv(msg: types.Message, state: FSMContext):
    inp = msg.text.strip()
    if not inp.startswith("-100") or not inp.lstrip("-").isdigit():
        return await msg.answer("Error: Invalid formatting. ID must start with -100.", reply_markup=back_kb())
    await state.update_data(c_id=inp, c_type="priv")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("Yes (Mandatory)", "ch_force_yes", "⚠️", "danger"), btn("No (Optional)", "ch_force_no", "✅", "success")],
        [btn("Go Back", "adm_ch", "🔙", "primary")]
    ])
    await msg.answer(format_text("📡 <b>Enforce Join</b>\n\nDo you want to strictly force users to join this channel?"), reply_markup=kb)

@dp.callback_query(F.data.in_({"ch_force_yes", "ch_force_no"}))
async def cb_ch_force(call: types.CallbackQuery, state: FSMContext):
    await state.update_data(c_force=(call.data == "ch_force_yes"))
    await state.set_state(AppState.wait_ch_name)
    await call.message.edit_text(format_text("<b>Display Name Configuration</b>\n\nSend the display name you want the users to see:"), reply_markup=back_kb())

@dp.message(AppState.wait_ch_name)
async def process_ch_name(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    c_name = msg.text.strip()
    if data['c_type'] == "pub":
        res = await execute_query("SELECT COUNT(*) FROM channels", fetchone=True)
        seq = res[0] if res else 0
        await execute_query("INSERT INTO channels (id, name, link, is_force, seq) VALUES (?, ?, ?, ?, ?)", (data['c_id'], c_name, data['c_link'], data['c_force'], seq))
        await state.clear()
        await msg.answer(format_text("✅ <b>Public channel successfully integrated.</b>"), reply_markup=channels_kb())
    else:
        await state.update_data(c_name=c_name)
        await state.set_state(AppState.wait_ch_link)
        await msg.answer(format_text("🗒️ <b>Private Invite Link</b>\n\nSend the private invite link starting with https://t.me/+:"), reply_markup=back_kb())

@dp.message(AppState.wait_ch_link)
async def process_ch_link(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    res = await execute_query("SELECT COUNT(*) FROM channels", fetchone=True)
    seq = res[0] if res else 0
    await execute_query("INSERT INTO channels (id, name, link, is_force, seq) VALUES (?, ?, ?, ?, ?)", (data['c_id'], data['c_name'], msg.text.strip(), data['c_force'], seq))
    await state.clear()
    await msg.answer(format_text("✅ <b>Private channel successfully integrated.</b>"), reply_markup=channels_kb())

@dp.callback_query(F.data == "ch_remove")
async def cb_ch_remove(call: types.CallbackQuery):
    channels = await get_channels()
    if not channels: return await call.message.edit_text("⚠️ There are no channels to remove.", reply_markup=channels_kb())
    txt = format_text("🗑️ <b>Remove Channel</b>\n\nSelect the specific channel number to remove it from the database:\n\n")
    btns = []
    for i, ch in enumerate(channels, 1):
        txt += f"<b>{i}.</b> {ch[1]} (<code>{ch[0]}</code>)\n"
        btns.append(btn(f"» {i} «", f"ch_rm:{ch[0]}", "🗑️", "danger"))
    rows = chunk_arr(btns, 3)
    rows.append([btn("Go Back", "adm_ch", "🔙", "primary")])
    await call.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data.startswith("ch_rm:"))
async def cb_ch_rm(call: types.CallbackQuery):
    ch_id = call.data.split(":")[1]
    await execute_query("DELETE FROM channels WHERE id = ?", (ch_id,))
    await call.message.edit_text(format_text("✅ <b>Channel has been removed successfully.</b>"), reply_markup=channels_kb())

@dp.callback_query(F.data == "ch_reset")
async def cb_ch_reset(call: types.CallbackQuery):
    await execute_query("DELETE FROM channels")
    await call.message.edit_text(format_text("✅ <b>The channel database has been cleared completely.</b>"), reply_markup=channels_kb())

@dp.callback_query(F.data == "adm_admins")
async def cb_adm_admins(call: types.CallbackQuery):
    if call.from_user.id != OWNER_ID: return await call.answer("Access Denied: Only the Core Owner can manage administrators.", show_alert=True)
    await call.message.edit_text(format_text("👨‍💻 <b>Administrator Management</b>"), reply_markup=admins_kb())

@dp.callback_query(F.data == "admin_list")
async def cb_admin_list(call: types.CallbackQuery):
    admins = await execute_query("SELECT user_id FROM admins", fetchall=True)
    txt = format_text(f"📋 <b>Current Administrator Roster</b>\n\n👑 Core Owner: <code>{OWNER_ID}</code>\n")
    for i, ad in enumerate(admins, 1):
        txt += f"• Admin {i}: <code>{ad[0]}</code>\n"
    await call.message.edit_text(txt, reply_markup=admins_kb())

@dp.callback_query(F.data == "admin_add")
async def cb_admin_add(call: types.CallbackQuery, state: FSMContext):
    if call.from_user.id != OWNER_ID: return
    await state.set_state(AppState.wait_admin_add)
    await call.message.edit_text(format_text("➕ <b>Promote to Admin</b>\n\nPlease send the User ID:"), reply_markup=back_kb())

@dp.message(AppState.wait_admin_add)
async def p_admin_add(msg: types.Message, state: FSMContext):
    if not msg.text.isdigit(): return await msg.answer("Error: Invalid ID provided.", reply_markup=admins_kb())
    await execute_query("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (int(msg.text),))
    await state.clear()
    await msg.answer(format_text("✅ <b>User has been successfully promoted to Admin.</b>"), reply_markup=admins_kb())

@dp.callback_query(F.data == "admin_del")
async def cb_admin_del(call: types.CallbackQuery, state: FSMContext):
    if call.from_user.id != OWNER_ID: return
    await state.set_state(AppState.wait_admin_del)
    await call.message.edit_text(format_text("🗑️ <b>Demote Admin</b>\n\nPlease send the User ID:"), reply_markup=back_kb())

@dp.message(AppState.wait_admin_del)
async def p_admin_del(msg: types.Message, state: FSMContext):
    if not msg.text.isdigit(): return await msg.answer("Error: Invalid ID provided.", reply_markup=admins_kb())
    await execute_query("DELETE FROM admins WHERE user_id = ?", (int(msg.text),))
    await state.clear()
    await msg.answer(format_text("✅ <b>Administrator demoted successfully.</b>"), reply_markup=admins_kb())

# ==========================================
# RENDER WEBSERVER
# ==========================================
async def handle_ping(request):
    return web.Response(text="Netflix Premium Link Generator Bot is Online and Operating Smoothly!")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', PORT)
    await site.start()
    logging.info(f"Web server running on port {PORT}")

# ==========================================
# MAIN - FAST START
# ==========================================
async def main():
    await init_db()
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Core Systems Online! Fast polling started...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot systems gracefully halted!")
