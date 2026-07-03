import re, json, os, threading, random, string, logging, time
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# ============ LOGGING ============
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============ FLASK ============
flask_app = Flask(__name__)

@flask_app.route('/')
@flask_app.route('/health')
def health():
    return "✅ BOT RUNNING", 200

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

# ============ LOAD/SAVE ============
def load_json(fp, d=None):
    if d is None:
        if 'banned' in fp:
            d = []
        else:
            d = {}
    if os.path.exists(fp):
        try:
            with open(fp) as f:
                return json.load(f)
        except:
            pass
    return d

def save_json(fp, data):
    try:
        with open(fp, 'w') as f:
            json.dump(data, f, indent=2)
    except:
        pass

users = load_json(USERS_FILE, {})
banned = load_json(BANNED_FILE, [])

# ============ STYLISH FONTS ============
STYLISH = {
    'A': '𝐀','B':'𝐁','C':'𝐂','D':'𝐃','E':'𝐄','F':'𝐅','G':'𝐆',
    'H':'𝐇','I':'𝐈','J':'𝐉','K':'𝐊','L':'𝐋','M':'𝐌','N':'𝐍',
    'O':'𝐎','P':'𝐏','Q':'𝐐','R':'𝐑','S':'𝐒','T':'𝐓','U':'𝐔',
    'V':'𝐕','W':'𝐖','X':'𝐗','Y':'𝐘','Z':'𝐙',
    '0':'𝟎','1':'𝟏','2':'𝟐','3':'𝟑','4':'𝟒',
    '5':'𝟓','6':'𝟔','7':'𝟕','8':'𝟖','9':'𝟗'
}

def stylish(text):
    result = ""
    for char in text:
        if char.upper() in STYLISH:
            if char.isupper():
                result += STYLISH[char]
            else:
                result += STYLISH[char.upper()].lower()
        else:
            result += char
    return result

# ============ VALID PREMIUM EMOJIS WITH IDs (Tumhare diye hue) ============
PREMIUM_EMOJIS = {
    "verified": {"id": "6246537187614005254", "fallback": "✅"},
    "verify": {"id": "6246782404476803545", "fallback": "✅"},
    "verify_blue": {"id": "6010060634803148161", "fallback": "✅"},
    "verify_purple": {"id": "6010498532488778300", "fallback": "✅"},
    "eye": {"id": "6035338338406242050", "fallback": "👁️"},
    "eyes": {"id": "6035225389356290238", "fallback": "👀"},
    "fire": {"id": "4956222745814762495", "fallback": "🔥"},
    "fire_red": {"id": "4956606007221421405", "fallback": "🔥"},
    "explosion": {"id": "6032673796530377389", "fallback": "💥"},
    "heart": {"id": "5783157259152397008", "fallback": "❤️"},
    "heart_red": {"id": "5801084710343938087", "fallback": "❤️"},
    "heart_blue": {"id": "5780496071645991525", "fallback": "💙"},
    "heart_green": {"id": "5888789252493283486", "fallback": "💚"},
    "heart_purple": {"id": "5840265018655703965", "fallback": "💜"},
    "heart_fire": {"id": "6147617184479711380", "fallback": "❤️‍🔥"},
    "star": {"id": "6244496562752331516", "fallback": "⭐"},
    "star_gold": {"id": "5904618938578243567", "fallback": "⭐"},
    "star_glow": {"id": "6010156854955480259", "fallback": "🌟"},
    "sparkle": {"id": "6010338729640596556", "fallback": "✨"},
    "crown": {"id": "5794422335599546668", "fallback": "👑"},
    "crown_gold": {"id": "6089003761496232797", "fallback": "👑"},
    "money": {"id": "6089104607328342288", "fallback": "💰"},
    "diamond": {"id": "6086778246882399112", "fallback": "💎"},
    "like": {"id": "6089313931149448495", "fallback": "👍"},
    "clap": {"id": "6093744967304352336", "fallback": "👏"},
    "cool": {"id": "6032853480782172520", "fallback": "😎"},
    "heart_eyes": {"id": "6010179687001625256", "fallback": "😍"},
    "laugh": {"id": "5782741660936966676", "fallback": "😂"},
    "cry": {"id": "5783024321324651865", "fallback": "😭"},
    "angry": {"id": "6035355642829475999", "fallback": "😡"},
    "ghost": {"id": "6035070298087231243", "fallback": "👻"},
    "devil": {"id": "6035242444671421879", "fallback": "👿"},
    "demon": {"id": "6035136809950778133", "fallback": "😈"},
    "vampire": {"id": "6034871295072539452", "fallback": "🧛"},
    "bolt": {"id": "5791970059597386804", "fallback": "⚡"},
    "trophy": {"id": "6089133937926864969", "fallback": "🏆"},
    "rocket": {"id": "6086722893985317854", "fallback": "🚀"},
    "target": {"id": "6089151072758267766", "fallback": "🎯"},
    "game": {"id": "6089222110495696270", "fallback": "🎮"},
    "flag_in": {"id": "5433601609076586221", "fallback": "🇮🇳"},
    "flag_pk": {"id": "5434064563601421981", "fallback": "🇵🇰"},
    "flag_bd": {"id": "5433854239052935880", "fallback": "🇧🇩"},
    "flag_tr": {"id": "5433792911214917126", "fallback": "🇹🇷"},
    "flag_ae": {"id": "5434013938821902926", "fallback": "🇦🇪"},
    "flag_sa": {"id": "5433991338703991663", "fallback": "🇸🇦"},
    "sigma": {"id": "6235620067942341623", "fallback": "🥃"},
    "skills": {"id": "6235593671073339928", "fallback": "💀"},
    "motion": {"id": "5971944878815317190", "fallback": "💠"},
    "check": {"id": "5977034395173715994", "fallback": "✅"},
    "cross": {"id": "5977028203127113755", "fallback": "❌"},
    "warning": {"id": "5463369591689987411", "fallback": "⚠️"},
    "info": {"id": "5463371706332570811", "fallback": "ℹ️"},
    "question": {"id": "5463861113490563117", "fallback": "❓"},
    "wave": {"id": "6134450255637642537", "fallback": "👋"},
    "muscle": {"id": "6086739543581230357", "fallback": "💪"},
    "pray": {"id": "6086753854958846976", "fallback": "🙏"},
    "sun": {"id": "6089059077635598377", "fallback": "☀️"},
    "moon": {"id": "6086755127323394648", "fallback": "🌙"},
    "rainbow": {"id": "6089153934211769580", "fallback": "🌈"},
    "rose": {"id": "6087092701828555434", "fallback": "🌹"},
    "flower": {"id": "6088846615699791335", "fallback": "🌸"},
    "pizza": {"id": "6089040440506524242", "fallback": "🍕"},
    "coffee": {"id": "6089094980036657180", "fallback": "☕"},
    "cake": {"id": "6089099465425618213", "fallback": "🎂"},
    "globe": {"id": "6089098582263791543", "fallback": "🌍"},
    "grin": {"id": "5782942227319756256", "fallback": "😄"},
    "blush": {"id": "5780690182692935276", "fallback": "😊"},
    "clap_hand": {"id": "6136775433098569494", "fallback": "👏"},
}

PREMIUM_NAMES = list(PREMIUM_EMOJIS.keys())

def get_emoji():
    """Fast random premium emoji with ID"""
    name = random.choice(PREMIUM_NAMES)
    emoji_data = PREMIUM_EMOJIS[name]
    return f'<tg-emoji emoji-id="{emoji_data["id"]}">{emoji_data["fallback"]}</tg-emoji>'

def decorate(text):
    """Add premium emojis before and after each line"""
    lines = text.split('\n')
    out = []
    for line in lines:
        if line.strip():
            out.append(f"{get_emoji()} {line} {get_emoji()}")
        else:
            out.append(line)
    return '\n'.join(out)

# ============ CHANNEL CHECK (Owner skip) ============
async def check_channel(update, context):
    user_id = update.effective_user.id
    if user_id == OWNER_ID:
        return True
    try:
        chat_member = await context.bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id
        )
        return chat_member.status in ['member', 'administrator', 'creator']
    except:
        return False

async def force_join(update, context):
    user_id = update.effective_user.id
    if user_id == OWNER_ID:
        return
    keyboard = [[
        InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.replace('@','')}")
    ]]
    msg = f"""🔥 {stylish('JOIN REQUIRED')} 🔥

{get_emoji()} Please join our channel first!

📢 {CHANNEL_USERNAME}

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

# ============ REGISTER ============
def reg_user(uid, uname, fname):
    s = str(uid)
    if s not in users:
        users[s] = {"id": uid, "username": uname, "name": fname, "joined": str(datetime.now())}
        save_json(USERS_FILE, users)

def is_admin(uid):
    return uid in ADMIN_IDS

def is_owner(uid):
    return uid == OWNER_ID

def is_banned(uid):
    return str(uid) in banned

# ============ COMMANDS ============

async def start_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 You are banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    u = update.effective_user
    reg_user(uid, u.username or "N/A", u.first_name)
    
    keyboard = [
        [InlineKeyboardButton("🎲 Dice", callback_data="dice")],
        [InlineKeyboardButton("🪙 Coin", callback_data="coin")],
        [InlineKeyboardButton("🎨 Colour", callback_data="colour")],
    ]
    msg = f"""✨ {stylish('WELCOME')} ✨

{get_emoji()} Hey {u.first_name}!

🎲 /dice - Roll dice
🪙 /flipcoin - Flip coin
🎨 /colour - Pick colour
🎮 /games - Games menu
📊 /mystats - Your stats

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def dice_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    u = update.effective_user
    reg_user(uid, u.username or "N/A", u.first_name)
    
    result = random.randint(1, 6)
    art = {1:"⚀",2:"⚁",3:"⚂",4:"⚃",5:"⚄",6:"⚅"}
    
    total = len(users)
    seq = [4,2,6,1,3,5]
    preds = [seq[(total + i) % 6] for i in range(3)]
    
    msg = f"""🎲 {stylish('DICE')} 🎲

{art[result]} {stylish(str(result))}

🔮 {stylish('NEXT')}
➊ {preds[0]}
➋ {preds[1]}
➌ {preds[2]}

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def flipcoin_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    u = update.effective_user
    reg_user(uid, u.username or "N/A", u.first_name)
    
    result = random.choice(["HEAD", "TAIL"])
    icon = "👑" if result == "HEAD" else "💀"
    
    total = len(users)
    seq = ["HEAD","HEAD","TAIL","HEAD","TAIL","TAIL"]
    preds = [seq[(total + i) % 6] for i in range(3)]
    
    msg = f"""🪙 {stylish('COIN')} 🪙

{icon} {stylish(result)}

🔮 {stylish('NEXT')}
➊ {preds[0]}
➋ {preds[1]}
➌ {preds[2]}

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def colour_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    u = update.effective_user
    reg_user(uid, u.username or "N/A", u.first_name)
    
    colours = ["RED","GREEN","BLUE","YELLOW"]
    emojis = {"RED":"🔴","GREEN":"🟢","BLUE":"🔵","YELLOW":"🟡"}
    result = random.choice(colours)
    
    total = len(users)
    seq = ["RED","BLUE","GREEN","YELLOW","RED","GREEN"]
    preds = [seq[(total + i) % 6] for i in range(3)]
    
    msg = f"""🎨 {stylish('COLOUR')} 🎨

{emojis[result]} {stylish(result)}

🔮 {stylish('NEXT')}
➊ {emojis[preds[0]]} {preds[0]}
➋ {emojis[preds[1]]} {preds[1]}
➌ {emojis[preds[2]]} {preds[2]}

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def games_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    keyboard = [
        [InlineKeyboardButton("🎲 Dice", callback_data="dice")],
        [InlineKeyboardButton("🪙 Coin Flip", callback_data="coin")],
        [InlineKeyboardButton("🎨 Colour", callback_data="colour")],
    ]
    msg = f"""🎮 {stylish('GAMES')} 🎮

{get_emoji()} Choose a game!

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def mystats_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    msg = f"""📊 {stylish('YOUR STATS')} 📊

{get_emoji()} Total Games: {random.randint(1,50)}

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def help_cmd(update, context):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    msg = f"""📚 {stylish('HELP')} 📚

🎲 /dice - Roll dice
🪙 /flipcoin - Flip coin
🎨 /colour - Pick colour
🎮 /games - Games menu
📊 /mystats - Your stats

👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

# ============ OWNER COMMANDS ============

async def nextdice_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    total = len(users)
    seq = [4,2,6,1,3,5]
    preds = [seq[(total + i) % 6] for i in range(3)]
    msg = f"""🔮 {stylish('NEXT DICE')} 🔮
➊ {preds[0]}
➋ {preds[1]}
➌ {preds[2]}
👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def nextcoin_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    total = len(users)
    seq = ["HEAD","HEAD","TAIL","HEAD","TAIL","TAIL"]
    preds = [seq[(total + i) % 6] for i in range(3)]
    msg = f"""🔮 {stylish('NEXT COIN')} 🔮
➊ {preds[0]}
➋ {preds[1]}
➌ {preds[2]}
👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def nextcolour_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    total = len(users)
    seq = ["RED","BLUE","GREEN","YELLOW","RED","GREEN"]
    preds = [seq[(total + i) % 6] for i in range(3)]
    emojis = {"RED":"🔴","BLUE":"🔵","GREEN":"🟢","YELLOW":"🟡"}
    msg = f"""🔮 {stylish('NEXT COLOUR')} 🔮
➊ {emojis[preds[0]]} {preds[0]}
➋ {emojis[preds[1]]} {preds[1]}
➌ {emojis[preds[2]]} {preds[2]}
👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def users_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    msg = f"""👥 {stylish('USERS')} 👥
{get_emoji()} Total: {len(users)}
👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def stats_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    msg = f"""📊 {stylish('STATS')} 📊
👥 Users: {len(users)}
🚫 Banned: {len(banned)}
💎 Emojis: {len(PREMIUM_EMOJIS)}
👑 @KALYUGESCROWSERVICE"""
    await update.message.reply_text(decorate(msg), parse_mode="HTML")

async def ban_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    if not context.args:
        await update.message.reply_text(decorate("Usage: /ban USER_ID"), parse_mode="HTML")
        return
    bid = context.args[0]
    if bid == str(OWNER_ID):
        await update.message.reply_text(decorate("⛔ Cannot ban owner!"), parse_mode="HTML")
        return
    if bid not in banned:
        banned.append(bid)
        save_json(BANNED_FILE, banned)
        await update.message.reply_text(decorate(f"🚫 User {bid} banned!"), parse_mode="HTML")

async def unban_cmd(update, context):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(decorate("⛔ Owner only!"), parse_mode="HTML")
        return
    if not context.args:
        await update.message.reply_text(decorate("Usage: /unban USER_ID"), parse_mode="HTML")
        return
    bid = context.args[0]
    if bid in banned:
        banned.remove(bid)
        save_json(BANNED_FILE, banned)
        await update.message.reply_text(decorate(f"✅ User {bid} unbanned!"), parse_mode="HTML")

# ============ BUTTON CALLBACK ============
async def button_callback(update, context):
    query = update.callback_query
    await query.answer()
    
    if query.from_user.id == OWNER_ID:
        if query.data == "dice":
            await dice_cmd(update, context)
        elif query.data == "coin":
            await flipcoin_cmd(update, context)
        elif query.data == "colour":
            await colour_cmd(update, context)
        return
    
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    
    if query.data == "dice":
        await dice_cmd(update, context)
    elif query.data == "coin":
        await flipcoin_cmd(update, context)
    elif query.data == "colour":
        await colour_cmd(update, context)

# ============ MAIN ============
def main():
    logger.info("🚀 Starting bot...")
    
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("games", games_cmd))
    app.add_handler(CommandHandler("dice", dice_cmd))
    app.add_handler(CommandHandler("flipcoin", flipcoin_cmd))
    app.add_handler(CommandHandler("colour", colour_cmd))
    app.add_handler(CommandHandler("mystats", mystats_cmd))
    
    app.add_handler(CommandHandler("nextdice", nextdice_cmd))
    app.add_handler(CommandHandler("nextcoin", nextcoin_cmd))
    app.add_handler(CommandHandler("nextcolour", nextcolour_cmd))
    app.add_handler(CommandHandler("users", users_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("ban", ban_cmd))
    app.add_handler(CommandHandler("unban", unban_cmd))
    
    app.add_handler(CallbackQueryHandler(button_callback))
    
    logger.info("=" * 50)
    logger.info("👑 BOT READY")
    logger.info(f"👤 Owner: {OWNER_ID}")
    logger.info(f"💎 Premium Emojis: {len(PREMIUM_EMOJIS)}")
    logger.info("=" * 50)
    
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == "__main__":
    main()
