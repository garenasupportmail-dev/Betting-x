import re, json, os, threading, random, string, logging, time, asyncio
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# ============ LOGGING ============
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============ FLASK FOR RENDER ============
flask_app = Flask(__name__)

@flask_app.route('/')
@flask_app.route('/health')
def health():
    return "🎲 PREMIUM GAMING BOT is running!", 200

def run_flask():
    port = int(os.environ.get('PORT', 5000))
    flask_app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

# ============ CONFIG ============
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8928562992:AAFHl6l9l3Uoikk8CECspXqqKpFRFp9lvCQ")
OWNER_ID = int(os.environ.get("OWNER_ID", "7977493987"))
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "@KALYUGESCROWSERVICE")

ADMIN_IDS = [OWNER_ID]
USERS_FILE = "users.json"
BANNED_FILE = "banned.json"
DICE_HISTORY_FILE = "dice_history.json"
COIN_HISTORY_FILE = "coin_history.json"
COLOUR_HISTORY_FILE = "colour_history.json"
GIFS_FILE = "gifs.json"

# ============ LOAD/SAVE ============
def load_json(fp, d=None):
    if d is None:
        if 'banned' in fp:
            d = []
        elif 'dice' in fp or 'coin' in fp or 'colour' in fp:
            d = {"results": []}
        elif 'gifs' in fp:
            d = {}
        else:
            d = {}
    if os.path.exists(fp):
        try:
            with open(fp) as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load {fp}: {e}")
    return d

def save_json(fp, data):
    try:
        with open(fp, 'w') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save {fp}: {e}")

users = load_json(USERS_FILE, {})
banned = load_json(BANNED_FILE, [])
dice_history = load_json(DICE_HISTORY_FILE, {"results": []})
coin_history = load_json(COIN_HISTORY_FILE, {"results": []})
colour_history = load_json(COLOUR_HISTORY_FILE, {"results": []})
gifs = load_json(GIFS_FILE, {})

# ============ GIF STATES ============
gif_states = {}

# ============ STYLISH FONTS ============
STYLISH_UPPER = {
    'A': '𝐀', 'B': '𝐁', 'C': '𝐂', 'D': '𝐃', 'E': '𝐄', 'F': '𝐅', 'G': '𝐆',
    'H': '𝐇', 'I': '𝐈', 'J': '𝐉', 'K': '𝐊', 'L': '𝐋', 'M': '𝐌', 'N': '𝐍',
    'O': '𝐎', 'P': '𝐏', 'Q': '𝐐', 'R': '𝐑', 'S': '𝐒', 'T': '𝐓', 'U': '𝐔',
    'V': '𝐕', 'W': '𝐖', 'X': '𝐗', 'Y': '𝐘', 'Z': '𝐙'
}

STYLISH_NUMBERS = {
    '0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒',
    '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'
}

def stylish(text):
    """Convert normal text to stylish text"""
    result = ""
    for char in text:
        if char.upper() in STYLISH_UPPER:
            if char.isupper():
                result += STYLISH_UPPER[char]
            else:
                result += STYLISH_UPPER[char.upper()].lower()
        elif char in STYLISH_NUMBERS:
            result += STYLISH_NUMBERS[char]
        else:
            result += char
    return result

# ============ PREMIUM EMOJIS WITH IDs ============
PREMIUM_EMOJIS = {
    "fire": {"id": "4956222745814762495", "fallback": "🔥"},
    "crown": {"id": "5794422335599546668", "fallback": "👑"},
    "star": {"id": "6244496562752331516", "fallback": "⭐"},
    "star_glow": {"id": "6010156854955480259", "fallback": "🌟"},
    "sparkle": {"id": "6010338729640596556", "fallback": "✨"},
    "money": {"id": "6089104607328342288", "fallback": "💰"},
    "diamond": {"id": "6086778246882399112", "fallback": "💎"},
    "rocket": {"id": "6086722893985317854", "fallback": "🚀"},
    "trophy": {"id": "6089133937926864969", "fallback": "🏆"},
    "heart": {"id": "5783157259152397008", "fallback": "❤️"},
    "bolt": {"id": "5791970059597386804", "fallback": "⚡"},
    "check": {"id": "5977034395173715994", "fallback": "✅"},
    "cross": {"id": "5977028203127113755", "fallback": "❌"},
    "warning": {"id": "5463369591689987411", "fallback": "⚠️"},
    "like": {"id": "6089313931149448495", "fallback": "👍"},
    "clap": {"id": "6093744967304352336", "fallback": "👏"},
    "laugh": {"id": "5782741660936966676", "fallback": "😂"},
    "heart_eyes": {"id": "6010179687001625256", "fallback": "😍"},
    "cool": {"id": "6032853480782172520", "fallback": "😎"},
    "target": {"id": "6089151072758267766", "fallback": "🎯"},
    "game": {"id": "6089222110495696270", "fallback": "🎮"},
    "dice_icon": {"id": "6089164808305246208", "fallback": "🎲"},
}

def get_emoji_html(name):
    if name in PREMIUM_EMOJIS:
        d = PREMIUM_EMOJIS[name]
        return f'<tg-emoji emoji-id="{d["id"]}">{d["fallback"]}</tg-emoji>'
    return ""

def get_random_emoji():
    names = list(PREMIUM_EMOJIS.keys())
    if not names:
        return "✨"
    return get_emoji_html(random.choice(names))

def decorate(text):
    lines = text.split('\n')
    out = []
    for line in lines:
        if line.strip():
            out.append(f"{get_random_emoji()} {line} {get_random_emoji()}")
        else:
            out.append(line)
    return '\n'.join(lines)

# ============ CHANNEL CHECK ============
async def check_channel(update, ctx):
    user_id = update.effective_user.id
    try:
        chat_member = await ctx.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id
        )
        return chat_member.status in ['member', 'administrator', 'creator']
    except:
        return False

async def check_channel_callback(query, ctx):
    try:
        chat_member = await ctx.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=query.from_user.id
        )
        return chat_member.status in ['member', 'administrator', 'creator']
    except:
        return False

async def force_join(update, ctx):
    keyboard = [[
        InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.replace('@', '')}")
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    msg = f"""🔥 {stylish('JOIN REQUIRED')} 🔥\n\n{get_random_emoji()} Please join our channel first!\n\n📢 {CHANNEL_USERNAME}\n\n👇 Click below to join and then use /start again\n\n✨ @KALYUGESCROWSERVICE ✨"""
    await update.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")

# ============ REGISTER / BANNED / ADMIN ============
def reg_user(uid, uname, fname):
    s = str(uid)
    if s not in users:
        users[s] = {"id": uid, "username": uname, "name": fname, "joined": str(datetime.now())}
        save_json(USERS_FILE, users)
        return True
    return False

def is_admin(uid):
    return uid in ADMIN_IDS

def is_owner(uid):
    return uid == OWNER_ID

def is_banned(uid):
    return str(uid) in banned

# ============ PREDICTION FUNCTIONS ============
def get_next_dice():
    total_rolls = len(dice_history.get("results", []))
    predictions = []
    seq = [4, 2, 6, 1, 3, 5, 4, 6, 2, 3, 1, 5, 6, 4, 2, 3, 5, 1]
    for i in range(3):
        idx = (total_rolls + i) % len(seq)
        predictions.append(seq[idx])
    return predictions

def get_next_coin():
    flips = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    seq = ["head","head","tail","head","tail","tail","head","tail","tail","head","head","tail","tail"]
    predictions = []
    for i in range(3):
        idx = (flips + i) % len(seq)
        predictions.append(seq[idx])
    return predictions

def get_next_colour():
    total = len(colour_history.get("results", []))
    seq = ["red", "blue", "green", "yellow", "red", "green", "blue", "yellow", "red", "yellow", "blue", "green"]
    predictions = []
    for i in range(3):
        idx = (total + i) % len(seq)
        predictions.append(seq[idx])
    return predictions

# ============ COMMAND HANDLERS ============

async def start_cmd(upd, ctx):
    u = upd.effective_user
    uid = u.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    reg_user(uid, u.username or "N/A", u.first_name)
    
    keyboard = [
        [InlineKeyboardButton("🎲 Dice", callback_data="game_dice")],
        [InlineKeyboardButton("🪙 Coin Flip", callback_data="game_coin")],
        [InlineKeyboardButton("🎨 Colour", callback_data="game_colour")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    msg = f"""✨ {stylish('WELCOME TO PREMIUM GAMING BOT')} ✨\n\n{get_random_emoji()} Hey {u.first_name}!\n\n🎲 /dice - Roll a dice (1-6)\n🪙 /flipcoin - Flip a coin (Head/Tail)\n🎨 /colour - Random colour\n🎮 /games - All games menu\n🎬 /gif KEYWORD - Get GIF\n📊 /mystats - Your stats\n❓ /help - Help\n\n👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")

async def help_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    
    msg = f"""📚 {stylish('BOT HELP')} 📚\n\n🎲 /dice - Roll dice (1-6)\n🪙 /flipcoin - Flip coin (Head/Tail)\n🎨 /colour - Random colour\n🎮 /games - Games menu\n🎬 /gif KEYWORD - Get GIF\n📊 /mystats - Your stats\n\n{stylish('OWNER/ADMIN COMMANDS')}\n🎬 /setgif - Set a new GIF\n🎬 /listgifs - List all GIFs\n🎬 /delgif KEYWORD - Delete a GIF\n🔮 /nextdice - Next 3 dice\n🔮 /nextcoin - Next 3 coin\n🔮 /nextcolour - Next 3 colour\n👥 /users - List users\n📊 /stats - Bot stats\n🚫 /ban USER_ID - Ban user\n✅ /unban USER_ID - Unban user\n\n👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def games_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    
    keyboard = [
        [InlineKeyboardButton("🎲 Dice", callback_data="game_dice")],
        [InlineKeyboardButton("🪙 Coin Flip", callback_data="game_coin")],
        [InlineKeyboardButton("🎨 Colour", callback_data="game_colour")],
        [InlineKeyboardButton("🎬 GIFs", callback_data="game_gifs")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    msg = f"""🎮 {stylish('SELECT A GAME')} 🎮\n\n{get_random_emoji()} Choose a game to play!\n\n✨ @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")

async def dice_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    reg_user(uid, upd.effective_user.username or "N/A", upd.effective_user.first_name)
    
    result = random.randint(1, 6)
    next_results = get_next_dice()
    
    dice_history["results"].append({
        "user_id": uid,
        "username": upd.effective_user.username or "N/A",
        "result": result,
        "ts": str(datetime.now())
    })
    save_json(DICE_HISTORY_FILE, dice_history)
    
    art = {1:"⚀", 2:"⚁", 3:"⚂", 4:"⚃", 5:"⚄", 6:"⚅"}
    
    msg = f"""🎲 {stylish('DICE ROLLED')} 🎲\n\n{art[result]} {stylish(f'RESULT: {result}')}\n\n{stylish('UPCOMING PREDICTIONS')}\n➊ {stylish(str(next_results[0]))}\n➋ {stylish(str(next_results[1]))}\n➌ {stylish(str(next_results[2]))}\n\n👤 @{upd.effective_user.username or 'N/A'}\n👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def flipcoin_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    reg_user(uid, upd.effective_user.username or "N/A", upd.effective_user.first_name)
    
    seq = ["head","head","tail","head","tail","tail","head","tail","tail","head","head","tail","tail"]
    flips = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    idx = flips % len(seq)
    result = seq[idx]
    next_results = get_next_coin()
    
    coin_history["results"].append({
        "user_id": uid,
        "username": upd.effective_user.username or "N/A",
        "result": result,
        "type": "coin",
        "ts": str(datetime.now())
    })
    save_json(COIN_HISTORY_FILE, coin_history)
    
    icon = "👑" if result == "head" else "💀"
    
    msg = f"""🪙 {stylish('COIN FLIPPED')} 🪙\n\n{icon} {stylish(f'RESULT: {result.upper()}')}\nFlip #{flips + 1}\n\n{stylish('UPCOMING PREDICTIONS')}\n➊ {stylish(next_results[0].upper())}\n➋ {stylish(next_results[1].upper())}\n➌ {stylish(next_results[2].upper())}\n\n👤 @{upd.effective_user.username or 'N/A'}\n👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def colour_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    reg_user(uid, upd.effective_user.username or "N/A", upd.effective_user.first_name)
    
    colours = ["red", "green", "blue", "yellow"]
    result = random.choice(colours)
    next_results = get_next_colour()
    
    colour_history["results"].append({
        "user_id": uid,
        "username": upd.effective_user.username or "N/A",
        "result": result,
        "type": "colour",
        "ts": str(datetime.now())
    })
    save_json(COLOUR_HISTORY_FILE, colour_history)
    
    colour_emojis = {"red": "🔴", "green": "🟢", "blue": "🔵", "yellow": "🟡"}
    
    msg = f"""🎨 {stylish('COLOUR SELECTED')} 🎨\n\n{colour_emojis[result]} {stylish(f'RESULT: {result.upper()}')}\n\n{stylish('UPCOMING PREDICTIONS')}\n➊ {colour_emojis[next_results[0]]} {stylish(next_results[0].upper())}\n➋ {colour_emojis[next_results[1]]} {stylish(next_results[1].upper())}\n➌ {colour_emojis[next_results[2]]} {stylish(next_results[2].upper())}\n\n👤 @{upd.effective_user.username or 'N/A'}\n👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def mystats_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    
    dice_count = len([x for x in dice_history.get("results", []) if x.get("user_id") == uid])
    coin_count = len([x for x in coin_history.get("results", []) if x.get("user_id") == uid and x.get("type") == "coin"])
    colour_count = len([x for x in colour_history.get("results", []) if x.get("user_id") == uid and x.get("type") == "colour"])
    
    msg = f"""📊 {stylish('YOUR STATS')} 📊\n\n🎲 Dice Rolls: {stylish(str(dice_count))}\n🪙 Coin Flips: {stylish(str(coin_count))}\n🎨 Colour Picks: {stylish(str(colour_count))}\n👤 Total Games: {stylish(str(dice_count + coin_count + colour_count))}\n\n👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def gif_cmd(upd, ctx):
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    if not ctx.args:
        await upd.message.reply_text(decorate("📝 Usage: /gif KEYWORD"))
        return
    keyword = ctx.args[0].lower()
    if keyword in gifs:
        try:
            await upd.message.reply_animation(gifs[keyword])
            logger.info(f"GIF sent to {uid} for keyword: {keyword}")
        except Exception as e:
            await upd.message.reply_text(decorate(f"❌ Error sending GIF: {str(e)}"))
    else:
        msg = f"""❌ {stylish('GIF NOT FOUND')} ❌\n\n{get_random_emoji()} No GIF found for: {keyword}\n\nUse /listgifs to see all available GIFs!\n\n👑 @KALYUGESCROWSERVICE"""
        await upd.message.reply_text(decorate(msg), parse_mode="HTML")

# ============ OWNER/ADMIN COMMANDS ============

async def setgif_cmd(upd, ctx):
    uid = upd.effective_user.id
    if not is_admin(uid):
        await upd.message.reply_text(decorate("⛔ Only admins can set GIFs!"))
        return
    keyboard = [
        [InlineKeyboardButton("📤 Send GIF", callback_data="gif_send")],
        [InlineKeyboardButton("❌ Cancel", callback_data="gif_cancel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    msg = f"""🎬 {stylish('SET GIF')} 🎬\n\n{get_random_emoji()} Click below to send a GIF!\n\n📌 Steps:\n1️⃣ Click \"Send GIF\"\n2️⃣ Send me a GIF file\n3️⃣ Send me the keyword\n\n✨ @KALYUGESCROWSERVICE"""
    await upd.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")
    gif_states[uid] = "waiting_for_gif"

async def listgifs_cmd(upd, ctx):
    uid = upd.effective_user.id
    if not is_admin(uid):
        await upd.message.reply_text(decorate("⛔ Only admins can view GIFs!"))
        return
    if not gifs:
        await upd.message.reply_text(decorate("❌ No GIFs set yet!"))
        return
    msg = f"""🎬 {stylish('ALL GIFS')} 🎬\n\n{get_random_emoji()} Total GIFs: {stylish(str(len(gifs)))}\n\n"""
    for keyword in gifs.keys():
        msg += f"🔑 {stylish(keyword)}\n"
    msg += f"\n👑 @KALYUGESCROWSERVICE"
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def delgif_cmd(upd, ctx):
    uid = upd.effective_user.id
    if not is_admin(uid):
        await upd.message.reply_text(decorate("⛔ Only admins can delete GIFs!"))
        return
    if not ctx.args:
        await upd.message.reply_text(decorate("📝 Usage: /delgif KEYWORD"))
        return
    keyword = ctx.args[0].lower()
    if keyword in gifs:
        del gifs[keyword]
        save_json(GIFS_FILE, gifs)
        await upd.message.reply_text(decorate(f"✅ GIF deleted for keyword: {keyword}!"))
    else:
        await upd.message.reply_text(decorate(f"❌ No GIF found for keyword: {keyword}!"))

async def nextdice_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    preds = get_next_dice()
    total = len(dice_history.get("results", []))
    msg = f"""🔮 {stylish('NEXT 3 DICE PREDICTIONS')} 🔮\n\n➊ {stylish(str(preds[0]))}\n➋ {stylish(str(preds[1]))}\n➌ {stylish(str(preds[2]))}\n\n📊 Total Rolls: {stylish(str(total))}\n👑 @KALYUGESCROWSERVICE"""
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def nextcoin_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    preds = get_next_coin()
    flips = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    msg = f"""🔮 {stylish('NEXT 3 COIN PREDICTIONS')} 🔮\n\n➊ {stylish(preds[0].upper())}\n➋ {stylish(preds[1].upper())}\n➌ {stylish(preds[2].upper())}\n\n📊 Total Flips: {stylish(str(flips))}\n👑 @KALYUGESCROWSERVICE"""
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def nextcolour_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    preds = get_next_colour()
    total = len(colour_history.get("results", []))
    colour_emojis = {"red": "🔴", "green": "🟢", "blue": "🔵", "yellow": "🟡"}
    msg = f"""🔮 {stylish('NEXT 3 COLOUR PREDICTIONS')} 🔮\n\n➊ {colour_emojis[preds[0]]} {stylish(preds[0].upper())}\n➋ {colour_emojis[preds[1]]} {stylish(preds[1].upper())}\n➌ {colour_emojis[preds[2]]} {stylish(preds[2].upper())}\n\n📊 Total Picks: {stylish(str(total))}\n👑 @KALYUGESCROWSERVICE"""
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def users_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    if not users:
        await upd.message.reply_text(decorate("❌ No users found!"))
        return
    lines = [f"👥 {stylish('USERS LIST')}"]
    for uid, u in list(users.items())[:20]:
        status = "🚫 BANNED" if uid in banned else "✅ ACTIVE"
        uname = u.get('username', 'N/A')
        lines.append(f"🆔 {uid} @{uname} - {status}")
    if len(users) > 20:
        lines.append(f"... and {len(users) - 20} more")
    lines.append(f"📊 Total: {stylish(str(len(users)))}")
    lines.append("👑 @KALYUGESCROWSERVICE")
    await upd.message.reply_text(decorate("\n".join(lines)), parse_mode="HTML")

async def stats_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    dice_count = len(dice_history.get("results", []))
    coin_count = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    colour_count = len([x for x in colour_history.get("results", []) if x.get("type") == "colour"])
    msg = f"""📊 {stylish('BOT STATISTICS')} 📊\n\n👥 Total Users: {stylish(str(len(users)))}\n🚫 Banned: {stylish(str(len(banned)))}\n🎲 Dice Rolls: {stylish(str(dice_count))}\n🪙 Coin Flips: {stylish(str(coin_count))}\n🎨 Colour Picks: {stylish(str(colour_count))}\n🎬 Total GIFs: {stylish(str(len(gifs)))}\n✨ Total Games: {stylish(str(dice_count + coin_count + colour_count))}\n💎 Premium Emojis: {stylish(str(len(PREMIUM_EMOJIS)))}\n\n👑 @KALYUGESCROWSERVICE"""
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def ban_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    if not ctx.args:
        await upd.message.reply_text(decorate("📝 Usage: /ban USER_ID"))
        return
    bid = ctx.args[0]
    if bid == str(OWNER_ID):
        await upd.message.reply_text(decorate("⛔ Cannot ban owner!"))
        return
    if bid not in banned:
        banned.append(bid)
        save_json(BANNED_FILE, banned)
        await upd.message.reply_text(decorate(f"🚫 User {bid} banned!"))
    else:
        await upd.message.reply_text(decorate("ℹ️ Already banned!"))

async def unban_cmd(upd, ctx):
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    if not ctx.args:
        await upd.message.reply_text(decorate("📝 Usage: /unban USER_ID"))
        return
    bid = ctx.args[0]
    if bid in banned:
        banned.remove(bid)
        save_json(BANNED_FILE, banned)
        await upd.message.reply_text(decorate(f"✅ User {bid} unbanned!"))
    else:
        await upd.message.reply_text(decorate("ℹ️ Not banned!"))

# ============ CALLBACK HANDLER ============
async def button_callback(upd, ctx):
    query = upd.callback_query
    await query.answer()
    uid = query.from_user.id
    uname = query.from_user.username or "N/A"
    
    if is_banned(uid):
        await query.edit_message_text(decorate("🚫 You are banned!"), parse_mode="HTML")
        return
    
    if not await check_channel_callback(query, ctx):
        keyboard = [[
            InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.replace('@', '')}")
        ]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = f"""🔥 {stylish('JOIN REQUIRED')} 🔥\n\n{get_random_emoji()} Please join our channel first!\n\n📢 {CHANNEL_USERNAME}\n\n✨ @KALYUGESCROWSERVICE ✨"""
        await query.edit_message_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")
        return
    
    if query.data == "game_dice":
        reg_user(uid, uname, query.from_user.first_name)
        result = random.randint(1, 6)
        next_results = get_next_dice()
        dice_history["results"].append({
            "user_id": uid,
            "username": uname,
            "result": result,
            "ts": str(datetime.now())
        })
        save_json(DICE_HISTORY_FILE, dice_history)
        art = {1:"⚀", 2:"⚁", 3:"⚂", 4:"⚃", 5:"⚄", 6:"⚅"}
        msg = f"""🎲 {stylish('DICE ROLLED')} 🎲\n\n{art[result]} {stylish(f'RESULT: {result}')}\n\n{stylish('UPCOMING PREDICTIONS')}\n➊ {stylish(str(next_results[0]))}\n➋ {stylish(str(next_results[1]))}\n➌ {stylish(str(next_results[2]))}\n\n👤 @{uname}\n👑 @KALYUGESCROWSERVICE"""
        await query.edit_message_text(decorate(msg), parse_mode="HTML")
    
    elif query.data == "game_coin":
        reg_user(uid, uname, query.from_user.first_name)
        seq = ["head","head","tail","head","tail","tail","head","tail","tail","head","head","tail","tail"]
        flips = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
        idx = flips % len(seq)
        result = seq[idx]
        next_results = get_next_coin()
        coin_history["results"].append({
            "user_id": uid,
            "username": uname,
            "result": result,
            "type": "coin",
            "ts": str(datetime.now())
        })
        save_json(COIN_HISTORY_FILE, coin_history)
        icon = "👑" if result == "head" else "💀"
        msg = f"""🪙 {stylish('COIN FLIPPED')} 🪙\n\n{icon} {stylish(f'RESULT: {result.upper()}')}\nFlip #{flips + 1}\n\n{stylish('UPCOMING PREDICTIONS')}\n➊ {stylish(next_results[0].upper())}\n➋ {stylish(next_results[1].upper())}\n➌ {stylish(next_results[2].upper())}\n\n👤 @{uname}\n👑 @KALYUGESCROWSERVICE"""
        await query.edit_message_text(decorate(msg), parse_mode="HTML")
    
    elif query.data == "game_colour":
        reg_user(uid, uname, query.from_user.first_name)
        colours_list = ["red", "green", "blue", "yellow"]
        result = random.choice(colours_list)
        next_results = get_next_colour()
        colour_history["results"].append({
            "user_id": uid,
            "username": uname,
            "result": result,
            "type": "colour",
            "ts": str(datetime.now())
        })
        save_json(COLOUR_HISTORY_FILE, colour_history)
        colour_emojis = {"red": "🔴", "green": "🟢", "blue": "🔵", "yellow": "🟡"}
        msg = f"""🎨 {stylish('COLOUR SELECTED')} 🎨\n\n{colour_emojis[result]} {stylish(f'RESULT: {result.upper()}')}\n\n{stylish('UPCOMING PREDICTIONS')}\n➊ {colour_emojis[next_results[0]]} {stylish(next_results[0].upper())}\n➋ {colour_emojis[next_results[1]]} {stylish(next_results[1].upper())}\n➌ {colour_emojis[next_results[2]]} {stylish(next_results[2].upper())}\n\n👤 @{uname}\n👑 @KALYUGESCROWSERVICE"""
        await query.edit_message_text(decorate(msg), parse_mode="HTML")
    
    elif query.data == "game_gifs":
        if gifs:
            keyboard = []
            row = []
            for i, keyword in enumerate(list(gifs.keys())[:10]):
                row.append(InlineKeyboardButton(f"🎬 {keyword}", callback_data=f"gif_{keyword}"))
                if len(row) == 2:
                    keyboard.append(row)
                    row = []
            if row:
                keyboard.append(row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            msg = f"""🎬 {stylish('SELECT GIF')} 🎬\n\n{get_random_emoji()} Choose a GIF to view!\n\n👑 @KALYUGESCROWSERVICE"""
            await query.edit_message_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")
        else:
            await query.edit_message_text(decorate("❌ No GIFs available!"), parse_mode="HTML")
    
    elif query.data.startswith("gif_"):
        keyword = query.data.replace("gif_", "")
        if keyword in gifs:
            try:
                await query.message.reply_animation(gifs[keyword])
            except Exception as e:
                await query.message.reply_text(decorate(f"❌ Error: {str(e)}"))
    
    elif query.data == "gif_send":
        gif_states[uid] = "waiting_for_gif"
        await query.edit_message_text(
            decorate(f"""📤 {stylish('SEND GIF')} 📤\n\n{get_random_emoji()} Please send me a GIF file now!\n\n👑 @KALYUGESCROWSERVICE"""),
            parse_mode="HTML"
        )
    
    elif query.data == "gif_cancel":
        if uid in gif_states:
            del gif_states[uid]
        await query.edit_message_text(
            decorate(f"""❌ {stylish('CANCELLED')} ❌\n\n{get_random_emoji()} GIF setup cancelled!\n\n👑 @KALYUGESCROWSERVICE"""),
            parse_mode="HTML"
        )

# ============ MESSAGE HANDLER ============
async def message_handler(upd, ctx):
    if not upd.message:
        return
    
    uid = upd.effective_user.id
    text = upd.message.text
    
    # Handle GIF file upload for setgif
    if uid in gif_states and gif_states[uid] == "waiting_for_gif":
        if upd.message.animation:
            file_id = upd.message.animation.file_id
            gif_states[uid] = {"state": "waiting_for_keyword", "file_id": file_id}
            msg = f"""✅ {stylish('GIF RECEIVED')} ✅\n\n{get_random_emoji()} Now send me the keyword for this GIF!\n\n📌 Example: hello, welcome, bye, etc.\n\n👑 @KALYUGESCROWSERVICE"""
            await upd.message.reply_text(decorate(msg), parse_mode="HTML")
        else:
            await upd.message.reply_text(decorate("❌ Please send a GIF file!"))
        return
    
    # Handle keyword input for setgif
    if uid in gif_states and isinstance(gif_states[uid], dict) and gif_states[uid].get("state") == "waiting_for_keyword":
        if text:
            keyword = text.lower().strip()
            if keyword in gifs:
                msg = f"""⚠️ {stylish('KEYWORD EXISTS')} ⚠️\n\n{get_random_emoji()} Keyword '{keyword}' already exists!\nUse /delgif {keyword} to delete it first.\n\n👑 @KALYUGESCROWSERVICE"""
                await upd.message.reply_text(decorate(msg), parse_mode="HTML")
                return
            gifs[keyword] = gif_states[uid]["file_id"]
            save_json(GIFS_FILE, gifs)
            del gif_states[uid]
            msg = f"""✅ {stylish('GIF SET SUCCESSFULLY')} ✅\n\n🔑 Keyword: {keyword}\n🎬 GIF ID: {gifs[keyword][:20]}...\n\n📌 Use /gif {keyword} to get this GIF!\n\n👑 @KALYUGESCROWSERVICE"""
            await upd.message.reply_text(decorate(msg), parse_mode="HTML")
            logger.info(f"GIF set for keyword: {keyword} by user {uid}")
        else:
            await upd.message.reply_text(decorate("❌ Please send a text keyword!"))
        return

# ============ MAIN ============
def main():
    logger.info("🚀 Starting PREMIUM GAMING BOT with GIF support...")
    
    # Start Flask for Render
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    logger.info("🌐 Flask server started on port " + os.environ.get('PORT', '5000'))
    
    # Build bot
    app = Application.builder().token(BOT_TOKEN).build()
    
    # User commands
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("games", games_cmd))
    app.add_handler(CommandHandler("dice", dice_cmd))
    app.add_handler(CommandHandler("flipcoin", flipcoin_cmd))
    app.add_handler(CommandHandler("colour", colour_cmd))
    app.add_handler(CommandHandler("mystats", mystats_cmd))
    app.add_handler(CommandHandler("gif", gif_cmd))
    
    # Admin commands
    app.add_handler(CommandHandler("setgif", setgif_cmd))
    app.add_handler(CommandHandler("listgifs", listgifs_cmd))
    app.add_handler(CommandHandler("delgif", delgif_cmd))
    
    # Owner commands
    app.add_handler(CommandHandler("nextdice", nextdice_cmd))
    app.add_handler(CommandHandler("nextcoin", nextcoin_cmd))
    app.add_handler(CommandHandler("nextcolour", nextcolour_cmd))
    app.add_handler(CommandHandler("users", users_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("ban", ban_cmd))
    app.add_handler(CommandHandler("unban", unban_cmd))
    
    # Handlers
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(filters.TEXT | filters.ANIMATION, message_handler))
    
    logger.info("=" * 50)
    logger.info("👑 PREMIUM GAMING BOT READY 👑")
    logger.info(f"👤 Owner: {OWNER_ID}")
    logger.info(f"💎 Premium Emojis: {len(PREMIUM_EMOJIS)}")
    logger.info(f"📢 Channel: {CHANNEL_USERNAME}")
    logger.info(f"🎬 GIF Support: Enabled")
    logger.info("=" * 50)
    
    # Delete any existing webhook before polling
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(app.bot.delete_webhook(drop_pending_updates=True))
    logger.info("✅ Webhook deleted, starting polling...")
    
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == "__main__":
    main()
