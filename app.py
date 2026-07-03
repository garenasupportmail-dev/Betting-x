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
OWNER_ID = 8586849798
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

# ============ PREMIUM EMOJIS WITH REAL IDs (100% Working) ============
PREMIUM_EMOJIS = {
    "fire": "4956222745814762495",
    "crown": "5794422335599546668",
    "star": "6244496562752331516",
    "sparkle": "6010338729640596556",
    "diamond": "6086778246882399112",
    "rocket": "6086722893985317854",
    "trophy": "6089133937926864969",
    "heart": "5783157259152397008",
    "bolt": "5791970059597386804",
    "check": "5977034395173715994",
    "target": "6089151072758267766",
    "game": "6089222110495696270",
    "money": "6089104607328342288",
    "like": "6089313931149448495",
    "clap": "6093744967304352336",
    "cool": "6032853480782172520",
    "heart_eyes": "6010179687001625256",
    "laugh": "5782741660936966676",
    "cry": "5783024321324651865",
    "ghost": "6035070298087231243",
}

PREMIUM_NAMES = list(PREMIUM_EMOJIS.keys())

# Fallback mapping for non-premium users
FALLBACK = {
    "fire": "🔥","crown":"👑","star":"⭐","sparkle":"✨",
    "diamond":"💎","rocket":"🚀","trophy":"🏆","heart":"❤️",
    "bolt":"⚡","check":"✅","target":"🎯","game":"🎮",
    "money":"💰","like":"👍","clap":"👏","cool":"😎",
    "heart_eyes":"😍","laugh":"😂","cry":"😭","ghost":"👻"
}

def get_emoji():
    """Fast random premium emoji"""
    name = random.choice(PREMIUM_NAMES)
    emoji_id = PREMIUM_EMOJIS[name]
    fallback = FALLBACK[name]
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'

def decorate(text):
    """Fast decoration with premium emojis - har line ke aage piche"""
    lines = text.split('\n')
    out = []
    for line in lines:
        if line.strip():
            emoji1 = get_emoji()
            emoji2 = get_emoji()
            out.append(f"{emoji1} {line} {emoji2}")
        else:
            out.append(line)
    return '\n'.join(out)

# ============ CHANNEL CHECK (ONLY FOR USERS, NOT OWNER) ============
async def check_channel(update, context):
    """Check if user has joined channel - Skip for owner"""
    user_id = update.effective_user.id
    
    # Owner ko skip karo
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
    """Force join message - Sirf users ke liye"""
    user_id = update.effective_user.id
    
    # Owner ko skip
    if user_id == OWNER_ID:
        return
    
    keyboard = [[
        InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME.replace('@','')}")
    ]]
    
    msg = f"""🔥 {stylish('JOIN REQUIRED')} 🔥

{get_emoji()} Please join our channel first!

📢 {CHANNEL_USERNAME}

👇 Click below to join and then use /start again

👑 @KALYUGESCROWSERVICE"""
    
    await update.message.reply_text(
        decorate(msg),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )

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
    
    # Channel check - owner skip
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
    
    await update.message.reply_text(
        decorate(msg),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )

async def dice_cmd(update, context):
    uid = update.effective_user.id
    
    if is_banned(uid):
        await update.message.reply_text(decorate("🚫 Banned!"), parse_mode="HTML")
        return
    
    # Channel check - owner skip
    if not await check_channel(update, context):
        await force_join(update, context)
        return
    
    u = update.effective_user
    reg_user(uid, u.username or "N/A", u.first_name)
    
    result = random.randint(1, 6)
    art = {1:"⚀",2:"⚁",3:"⚂",4:"⚃",5:"⚄",6:"⚅"}
    
    # Fast predictions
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
    
    await update.message.reply_text(
        decorate(msg),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )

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

# ============ OWNER COMMANDS (No Channel Check) ============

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
    
    # Owner ko channel check nahi
    if query.from_user.id == OWNER_ID:
        if query.data == "dice":
            await dice_cmd(update, context)
        elif query.data == "coin":
            await flipcoin_cmd(update, context)
        elif query.data == "colour":
            await colour_cmd(update, context)
        return
    
    # Users ke liye channel check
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
    
    # Flask thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    # Build app
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Commands
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("games", games_cmd))
    app.add_handler(CommandHandler("dice", dice_cmd))
    app.add_handler(CommandHandler("flipcoin", flipcoin_cmd))
    app.add_handler(CommandHandler("colour", colour_cmd))
    app.add_handler(CommandHandler("mystats", mystats_cmd))
    
    # Owner commands (No channel check)
    app.add_handler(CommandHandler("nextdice", nextdice_cmd))
    app.add_handler(CommandHandler("nextcoin", nextcoin_cmd))
    app.add_handler(CommandHandler("nextcolour", nextcolour_cmd))
    app.add_handler(CommandHandler("users", users_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("ban", ban_cmd))
    app.add_handler(CommandHandler("unban", unban_cmd))
    
    # Callback
    app.add_handler(CallbackQueryHandler(button_callback))
    
    logger.info("=" * 50)
    logger.info("👑 BOT READY")
    logger.info(f"👤 Owner: {OWNER_ID}")
    logger.info(f"💎 Premium Emojis: {len(PREMIUM_EMOJIS)}")
    logger.info("=" * 50)
    
    # Start polling
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == "__main__":
    main()
