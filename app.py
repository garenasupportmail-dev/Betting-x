import re, json, os, threading, random, string, logging, time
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
BOT_TOKEN = "8928562992:AAFHl6l9l3Uoikk8CECspXqqKpFRFp9lvCQ"
OWNER_ID = 8471373583
CHANNEL_USERNAME = "@KALYUGESCROWSERVICE"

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
gif_states = {}  # user_id: "waiting_for_gif" or "waiting_for_keyword"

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
    "fire_red": {"id": "4956606007221421405", "fallback": "🔥"},
    "crown": {"id": "5794422335599546668", "fallback": "👑"},
    "crown_gold": {"id": "6089003761496232797", "fallback": "👑"},
    "star": {"id": "6244496562752331516", "fallback": "⭐"},
    "star_gold": {"id": "5904618938578243567", "fallback": "⭐"},
    "star_glow": {"id": "6010156854955480259", "fallback": "🌟"},
    "sparkle": {"id": "6010338729640596556", "fallback": "✨"},
    "sparkle_blue": {"id": "6010086134023985536", "fallback": "✨"},
    "money": {"id": "6089104607328342288", "fallback": "💰"},
    "diamond": {"id": "6086778246882399112", "fallback": "💎"},
    "diamond_blue": {"id": "6089043042534874917", "fallback": "💎"},
    "rocket": {"id": "6086722893985317854", "fallback": "🚀"},
    "trophy": {"id": "6089133937926864969", "fallback": "🏆"},
    "medal": {"id": "6086994396378074295", "fallback": "🥇"},
    "heart": {"id": "5783157259152397008", "fallback": "❤️"},
    "heart_red": {"id": "5801084710343938087", "fallback": "❤️"},
    "heart_blue": {"id": "5780496071645991525", "fallback": "💙"},
    "heart_green": {"id": "5888789252493283486", "fallback": "💚"},
    "heart_purple": {"id": "5840265018655703965", "fallback": "💜"},
    "heart_fire": {"id": "6147617184479711380", "fallback": "❤️‍🔥"},
    "bolt": {"id": "5791970059597386804", "fallback": "⚡"},
    "zap": {"id": "6087079590377820415", "fallback": "⚡"},
    "explosion": {"id": "6032673796530377389", "fallback": "💥"},
    "check": {"id": "5977034395173715994", "fallback": "✅"},
    "cross": {"id": "5977028203127113755", "fallback": "❌"},
    "warning": {"id": "5463369591689987411", "fallback": "⚠️"},
    "info": {"id": "5463371706332570811", "fallback": "ℹ️"},
    "question": {"id": "5463861113490563117", "fallback": "❓"},
    "like": {"id": "6089313931149448495", "fallback": "👍"},
    "unlike": {"id": "6088789257285988672", "fallback": "👎"},
    "clap": {"id": "6093744967304352336", "fallback": "👏"},
    "smile": {"id": "6093864814071780526", "fallback": "😀"},
    "laugh": {"id": "5782741660936966676", "fallback": "😂"},
    "wink": {"id": "6089024570612781324", "fallback": "😉"},
    "heart_eyes": {"id": "6010179687001625256", "fallback": "😍"},
    "cool": {"id": "6032853480782172520", "fallback": "😎"},
    "sad": {"id": "5780793884678296697", "fallback": "😢"},
    "cry": {"id": "5783024321324651865", "fallback": "😭"},
    "angry": {"id": "6035355642829475999", "fallback": "😡"},
    "target": {"id": "6089151072758267766", "fallback": "🎯"},
    "game": {"id": "6089222110495696270", "fallback": "🎮"},
    "rainbow": {"id": "6089153934211769580", "fallback": "🌈"},
    "sun": {"id": "6089059077635598377", "fallback": "☀️"},
    "moon": {"id": "6086755127323394648", "fallback": "🌙"},
    "rose": {"id": "6087092701828555434", "fallback": "🌹"},
    "flower": {"id": "6088846615699791335", "fallback": "🌸"},
}

def get_emoji_html(name):
    """Get HTML formatted premium emoji with ID"""
    if name in PREMIUM_EMOJIS:
        d = PREMIUM_EMOJIS[name]
        return f'<tg-emoji emoji-id="{d["id"]}">{d["fallback"]}</tg-emoji>'
    return ""

def get_random_emoji():
    """Get random premium emoji"""
    names = list(PREMIUM_EMOJIS.keys())
    if not names:
        return "✨"
    return get_emoji_html(random.choice(names))

def decorate(text):
    """Add premium emojis before and after each line"""
    lines = text.split('\n')
    out = []
    for line in lines:
        if line.strip():
            out.append(f"{get_random_emoji()} {line} {get_random_emoji()}")
        else:
            out.append(line)
    return '\n'.join(out)

# ============ CHANNEL CHECK ============
async def check_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check if user has joined the channel"""
    user_id = update.effective_user.id
    
    try:
        chat_member = await context.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id
        )
        return chat_member.status in ['member', 'administrator', 'creator']
    except:
        return False

async def force_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send force join message"""
    keyboard = [[
        InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.replace('@', '')}")
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    msg = f"""🔥 {stylish('JOIN REQUIRED')} 🔥

{get_random_emoji()} Please join our channel first!

📢 {CHANNEL_USERNAME}

👇 Click below to join and then use /start again

✨ @KALYUGESCROWSERVICE ✨"""
    
    await update.message.reply_text(
        decorate(msg),
        reply_markup=reply_markup,
        parse_mode="HTML"
    )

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
    """Get next 3 dice predictions"""
    total_rolls = len(dice_history.get("results", []))
    predictions = []
    seq = [4, 2, 6, 1, 3, 5, 4, 6, 2, 3, 1, 5, 6, 4, 2, 3, 5, 1]
    for i in range(3):
        idx = (total_rolls + i) % len(seq)
        predictions.append(seq[idx])
    return predictions

def get_next_coin():
    """Get next 3 coin predictions"""
    flips = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    seq = ["head","head","tail","head","tail","tail","head","tail","tail","head","head","tail","tail"]
    predictions = []
    for i in range(3):
        idx = (flips + i) % len(seq)
        predictions.append(seq[idx])
    return predictions

def get_next_colour():
    """Get next 3 colour predictions"""
    total = len(colour_history.get("results", []))
    seq = ["red", "blue", "green", "yellow", "red", "green", "blue", "yellow", "red", "yellow", "blue", "green"]
    predictions = []
    for i in range(3):
        idx = (total + i) % len(seq)
        predictions.append(seq[idx])
    return predictions

# ============ GIF FUNCTIONS ============
async def setgif_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Start GIF setting process"""
    uid = upd.effective_user.id
    
    if not is_admin(uid):
        await upd.message.reply_text(decorate("⛔ Only admins can set GIFs!"))
        return
    
    keyboard = [
        [InlineKeyboardButton("📤 Send GIF", callback_data="gif_send")],
        [InlineKeyboardButton("❌ Cancel", callback_data="gif_cancel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    msg = f"""🎬 {stylish('SET GIF')} 🎬

{get_random_emoji()} Click below to send a GIF!

📌 Steps:
1️⃣ Click "Send GIF"
2️⃣ Send me a GIF file
3️⃣ Send me the keyword

✨ @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")
    
    # Set state
    gif_states[uid] = "waiting_for_gif"

async def listgifs_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """List all GIFs"""
    uid = upd.effective_user.id
    
    if not is_admin(uid):
        await upd.message.reply_text(decorate("⛔ Only admins can view GIFs!"))
        return
    
    if not gifs:
        await upd.message.reply_text(decorate("❌ No GIFs set yet!"))
        return
    
    msg = f"""🎬 {stylish('ALL GIFS')} 🎬
    
{get_random_emoji()} Total GIFs: {stylish(str(len(gifs)))}

"""
    for keyword, file_id in gifs.items():
        msg += f"🔑 {keyword} - ✅ Set\n"
    
    msg += f"\n👑 @KALYUGESCROWSERVICE"
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def delgif_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Delete a GIF"""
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

# ============ COMMAND HANDLERS ============

async def start_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Start command"""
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
    
    msg = f"""✨ {stylish('WELCOME TO PREMIUM GAMING BOT')} ✨

{get_random_emoji()} Hey {u.first_name}!

🎲 /dice - Roll a dice (1-6)
🪙 /flipcoin - Flip a coin (Head/Tail)
🎨 /colour - Random colour
🎮 /games - All games menu
🎬 /gif KEYWORD - Get GIF
📊 /mystats - Your stats
❓ /help - Help

👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")

async def gif_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Get GIF by keyword"""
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
        msg = f"""❌ {stylish('GIF NOT FOUND')} ❌

{get_random_emoji()} No GIF found for: {keyword}

Use /listgifs to see all available GIFs!

👑 @KALYUGESCROWSERVICE"""
        await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def help_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Help command"""
    uid = upd.effective_user.id
    if is_banned(uid):
        await upd.message.reply_text(decorate("🚫 You are banned!"))
        return
    
    if not await check_channel(upd, ctx):
        await force_join(upd, ctx)
        return
    
    msg = f"""📚 {stylish('BOT HELP')} 📚

🎲 /dice - Roll dice (1-6)
🪙 /flipcoin - Flip coin (Head/Tail)
🎨 /colour - Random colour
🎮 /games - Games menu
🎬 /gif KEYWORD - Get GIF
📊 /mystats - Your stats

{stylish('OWNER/ADMIN COMMANDS')}
🎬 /setgif - Set a new GIF
🎬 /listgifs - List all GIFs
🎬 /delgif KEYWORD - Delete a GIF
🔮 /nextdice - Next 3 dice
🔮 /nextcoin - Next 3 coin
🔮 /nextcolour - Next 3 colour
👥 /users - List users
📊 /stats - Bot stats
🚫 /ban - Ban user
✅ /unban - Unban user

👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def games_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Games menu"""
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
    
    msg = f"""🎮 {stylish('SELECT A GAME')} 🎮

{get_random_emoji()} Choose a game to play!

✨ @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), reply_markup=reply_markup, parse_mode="HTML")

async def dice_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Dice command"""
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
    
    msg = f"""🎲 {stylish('DICE ROLLED')} 🎲

{art[result]} {stylish(f'RESULT: {result}')}

{stylish('UPCOMING PREDICTIONS')}
➊ {stylish(str(next_results[0]))}
➋ {stylish(str(next_results[1]))}
➌ {stylish(str(next_results[2]))}

👤 @{upd.effective_user.username or 'N/A'}
👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def flipcoin_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Coin flip command"""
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
    
    msg = f"""🪙 {stylish('COIN FLIPPED')} 🪙

{icon} {stylish(f'RESULT: {result.upper()}')}
Flip #{flips + 1}

{stylish('UPCOMING PREDICTIONS')}
➊ {stylish(next_results[0].upper())}
➋ {stylish(next_results[1].upper())}
➌ {stylish(next_results[2].upper())}

👤 @{upd.effective_user.username or 'N/A'}
👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def colour_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Colour game command"""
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
    
    colour_emojis = {
        "red": "🔴",
        "green": "🟢",
        "blue": "🔵",
        "yellow": "🟡"
    }
    
    msg = f"""🎨 {stylish('COLOUR SELECTED')} 🎨

{colour_emojis[result]} {stylish(f'RESULT: {result.upper()}')}

{stylish('UPCOMING PREDICTIONS')}
➊ {colour_emojis[next_results[0]]} {stylish(next_results[0].upper())}
➋ {colour_emojis[next_results[1]]} {stylish(next_results[1].upper())}
➌ {colour_emojis[next_results[2]]} {stylish(next_results[2].upper())}

👤 @{upd.effective_user.username or 'N/A'}
👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def mystats_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User stats command"""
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
    
    msg = f"""📊 {stylish('YOUR STATS')} 📊

🎲 Dice Rolls: {stylish(str(dice_count))}
🪙 Coin Flips: {stylish(str(coin_count))}
🎨 Colour Picks: {stylish(str(colour_count))}
👤 Total Games: {stylish(str(dice_count + coin_count + colour_count))}

👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

# ============ OWNER/ADMIN COMMANDS ============

async def nextdice_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show next 3 dice predictions"""
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    
    preds = get_next_dice()
    total = len(dice_history.get("results", []))
    
    msg = f"""🔮 {stylish('NEXT 3 DICE PREDICTIONS')} 🔮

➊ {stylish(str(preds[0]))}
➋ {stylish(str(preds[1]))}
➌ {stylish(str(preds[2]))}

📊 Total Rolls: {stylish(str(total))}
👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def nextcoin_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show next 3 coin predictions"""
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    
    preds = get_next_coin()
    flips = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    
    msg = f"""🔮 {stylish('NEXT 3 COIN PREDICTIONS')} 🔮

➊ {stylish(preds[0].upper())}
➋ {stylish(preds[1].upper())}
➌ {stylish(preds[2].upper())}

📊 Total Flips: {stylish(str(flips))}
👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def nextcolour_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show next 3 colour predictions"""
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    
    preds = get_next_colour()
    total = len(colour_history.get("results", []))
    
    colour_emojis = {
        "red": "🔴",
        "green": "🟢",
        "blue": "🔵",
        "yellow": "🟡"
    }
    
    msg = f"""🔮 {stylish('NEXT 3 COLOUR PREDICTIONS')} 🔮

➊ {colour_emojis[preds[0]]} {stylish(preds[0].upper())}
➋ {colour_emojis[preds[1]]} {stylish(preds[1].upper())}
➌ {colour_emojis[preds[2]]} {stylish(preds[2].upper())}

📊 Total Picks: {stylish(str(total))}
👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def users_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """List all users"""
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    
    if not users:
        await upd.message.reply_text(decorate("❌ No users found!"))
        return
    
    lines = ["👥 {stylish('USERS LIST')}"]
    for uid, u in list(users.items())[:20]:
        status = "🚫 BANNED" if uid in banned else "✅ ACTIVE"
        uname = u.get('username', 'N/A')
        lines.append(f"🆔 {uid} @{uname} - {status}")
    
    if len(users) > 20:
        lines.append(f"... and {len(users) - 20} more")
    
    lines.append(f"📊 Total: {stylish(str(len(users)))}")
    lines.append("👑 @KALYUGESCROWSERVICE")
    
    await upd.message.reply_text(decorate("\n".join(lines)), parse_mode="HTML")

async def stats_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Bot statistics"""
    if not is_owner(upd.effective_user.id):
        await upd.message.reply_text(decorate("⛔ Owner only!"))
        return
    
    dice_count = len(dice_history.get("results", []))
    coin_count = len([x for x in coin_history.get("results", []) if x.get("type") == "coin"])
    colour_count = len([x for x in colour_history.get("results", []) if x.get("type") == "colour"])
    
    msg = f"""📊 {stylish('BOT STATISTICS')} 📊

👥 Total Users: {stylish(str(len(users)))}
🚫 Banned: {stylish(str(len(banned)))}
🎲 Dice Rolls: {stylish(str(dice_count))}
🪙 Coin Flips: {stylish(str(coin_count))}
🎨 Colour Picks: {stylish(str(colour_count))}
🎬 Total GIFs: {stylish(str(len(gifs)))}
✨ Total Games: {stylish(str(dice_count + coin_count + colour_count))}
💎 Premium Emojis: {stylish(str(len(PREMIUM_EMOJIS)))}

👑 @KALYUGESCROWSERVICE"""
    
    await upd.message.reply_text(decorate(msg), parse_mode="HTML")

async def ban_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ban user"""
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

async def unban_cmd(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Unban user"""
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

# ============ MESSAGE HANDLER ============
async def message_handler(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle messages"""
    if not upd.message:
        return
    
    uid = upd.effective_user.id
    text = upd.message.text or ""
    
    # Check if user is in GIF state
    if uid in gif_states:
        state = gif_states[uid]
        
        # State 1: Waiting for GIF
        if state == "waiting_for_gif":
            if upd.message.animation:
                # Save GIF file_id
                file_id = upd.message.animation.file_id
                gif_states[uid] = {"state": "waiting_for_keyword", "file_id": file_id}
                
                msg = f"""✅ {stylish('GIF RECEIVED')} ✅

{get_random_emoji()} Now send me the keyword for this GIF!

📌 Example: hello, welcome, bye, etc.

👑 @KALYUGESCROWSERVICE"""
                await upd.message.reply_text(decorate(msg), parse_mode="HTML")
            else:
                await upd.message.reply_text(decorate("❌ Please send a GIF file!"))
            return
        
        # State 2: Waiting for keyword
        elif isinstance(state, dict) and state.get("state") == "waiting_for_keyword":
            if text:
                keyword = text.lower().strip()
                
                # Check if keyword already exists
                if keyword in gifs:
                    msg = f"""⚠️ {stylish('KEYWORD EXISTS')} ⚠️

{get_random_emoji()} Keyword '{keyword}' already exists!
Use /delgif {keyword} to delete it first.

👑 @KALYUGESCROWSERVICE"""
                    await upd.message.reply_text(decorate(msg), parse_mode="HTML")
                    return
                
                # Save GIF
                gifs[keyword] = state["file_id"]
                save_json(GIFS_FILE, gifs)
                
                # Clear state
                del gif_states[uid]
                
                msg = f"""✅ {stylish('GIF SET SUCCESSFULLY')} ✅

🔑 Keyword: {keyword}
🎬 GIF ID: {state["file_id"][:20]}...

📌 Use /gif {keyword} to get this GIF!

👑 @KALYUGESCROWSERVICE"""
                await upd.message.reply_text(decorate(msg), parse_mode="HTML")
                logger.info(f"GIF set for keyword: {keyword} by user {uid}")
            else:
                await upd.message.reply_text(decorate("❌ Please send a text keyword!"))
            return

# ============ CALLBACK HANDLER ============
async def button_callback(upd: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle button clicks"""
    query = upd.callback_query
    await query.answer()
    
    uid = query.from_user.id
    
    if query.data == "game_dice":
        await dice_cmd(upd, ctx)
    elif query.data == "game_coin":
        await flipcoin_cmd(upd, ctx)
    elif query.data == "game_colour":
        await colour_cmd(upd, ctx)
    elif query.data == "game_gifs":
        if gifs:
            keyboard = []
            for keyword in list(gifs.keys())[:10]:
                keyboard.append([InlineKeyboardButton(f"🎬 {keyword}", callback_data=f"gif_{keyword}")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            msg = f"""🎬 {stylish('SELECT GIF')} 🎬

{get_random_emoji()} Choose a GIF to view!

👑 @KALYUGESCROWSERVICE"""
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
            decorate(f"""📤 {stylish('SEND GIF')} 📤

{get_random_emoji()} Please send me a GIF file now!

👑 @KALYUGESCROWSERVICE"""),
            parse_mode="HTML"
        )
    elif query.data == "gif_cancel":
        if uid in gif_states:
            del gif_states[uid]
        await query.edit_message_text(
            decorate(f"""❌ {stylish('CANCELLED')} ❌

{get_random_emoji()} GIF setup cancelled!

👑 @KALYUGESCROWSERVICE"""),
            parse_mode="HTML"
        )

# ============ MAIN ============
def main():
    logger.info("🚀 Starting PREMIUM GAMING BOT with GIF support...")
    
    # Start Flask
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    logger.info("🌐 Flask server started")
    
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
    app.add_handler(MessageHandler(filters.ALL, message_handler))
    
    logger.info("=" * 50)
    logger.info("👑 PREMIUM GAMING BOT READY 👑")
    logger.info(f"👤 Owner: {OWNER_ID}")
    logger.info(f"💎 Premium Emojis: {len(PREMIUM_EMOJIS)}")
    logger.info(f"📢 Channel: {CHANNEL_USERNAME}")
    logger.info(f"🎬 GIF Support: Enabled")
    logger.info("=" * 50)
    
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == "__main__":
    main()