import json
from datetime import datetime
import pytz
import os
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters
from telegram.ext import CommandHandler


# ===== CONFIG =====
BOT_TOKEN = os.getenv("BOT_TOKEN")
# GROUP_ID = -5183242361   # test group
GROUP_ID = -5029877561 #main group
REQUIRED_TEXT = "Read 2 pages today"

UTC = pytz.UTC
LOG_FILE = "messages.log"
TODAY_FILE = "today.json"
SCORE_FILE = "score.json"
USERS_FILE = "users.json"



def load_today():
    try:
        with open(TODAY_FILE, "r") as f:
            return json.load(f)
    except:
        return {}


def save_today(data):
    with open(TODAY_FILE, "w") as f:
        json.dump(data, f)


def today_key():
    return datetime.now(UTC).strftime("%Y-%m-%d")


def save_score(data):
    with open(SCORE_FILE, "w") as f:
        json.dump(data, f)

def load_users():
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_users(data):
    with open(USERS_FILE, "w") as f:
        json.dump(data, f)


today_sent = load_today()
USERS = load_users()



async def track_message(update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != GROUP_ID:
        return

    user = update.effective_user
    text = update.message.text or ""
    timestamp = datetime.now(UTC).isoformat()

    user_id = str(user.id)
    full_name = user.full_name
    username = user.username or "no_username"

# 🔹 AUTO-REGISTER USER
    if user_id not in USERS:
        USERS[user_id] = {
        "name": full_name,
        "username": username
    }
        save_users(USERS)



    # 2️⃣ VALIDATE EXACT TEMPLATE
    if text != REQUIRED_TEXT:
        return

    # 3️⃣ UPDATE today.json WITH DETAILS
    if user_id in USERS:
        key = today_key()
        today_sent[key] = today_sent.get(key, {})
        today_sent[key][str(user_id)] = {
            "name": full_name,
            "username": username
        }
        save_today(today_sent)

async def status(update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != GROUP_ID:
        return

    key = today_key()
    done_today = today_sent.get(key, {})

    done = []
    not_done = []

    for uid, data in USERS.items():
        name = data["name"]
        if str(uid) in done_today:
            done.append(f"✅ {done_today[str(uid)]['name']}")
        else:
            not_done.append(f"❌ {name}")

    message = (
        f"📅 Status for {key} (UTC)\n\n"
        f"Done:\n" + ("\n".join(done) if done else "None") +
        "\n\nNot Done:\n" + ("\n".join(not_done) if not_done else "None")
    )

    await update.message.reply_text(message)


async def score(update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != GROUP_ID:
        return

    # 1️⃣ Recalculate scores from scratch
    scores = {str(uid): 0 for uid in USERS}

    for day, done_users in today_sent.items():
        for uid in USERS:
            if str(uid) not in done_users:
                scores[str(uid)] += 1

    # 2️⃣ Save updated scores
    save_score(scores)

    # 3️⃣ Display scorecard
    lines = ["📊 Score Card (Missed Days)\n"]
    for uid, data in USERS.items():
        name = data["name"]
        lines.append(f"{name} - {scores[str(uid)]}")

    await update.message.reply_text("\n".join(lines))






app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, track_message))
app.add_handler(CommandHandler("status", status))
app.add_handler(CommandHandler("score", score))
app.run_polling()


