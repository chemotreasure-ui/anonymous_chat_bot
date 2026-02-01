
import os
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("7913906904:AAHUxJ9AMcSVy3dFroOe7cpmOMF21e3Ua-M")

# ================= STORAGE =================
waiting_users = []
active_chats = {}
user_profiles = {}
user_states = {}

# ================= KEYBOARDS =================
MAIN_MENU = ReplyKeyboardMarkup(
    [
        ["🔍 Find Partner", "⏭ Next"],
        ["❌ Stop", "⚙️ Settings"],
        ["ℹ️ Help"],
    ],
    resize_keyboard=True
)

SETTINGS_MENU = ReplyKeyboardMarkup(
    [
        ["👱 Gender", "🎂 Age"],
        ["🌍 Language"],
        ["🔙 Back"],
    ],
    resize_keyboard=True
)

GENDER_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["👨 Male", "👩 Female"],
        ["⚧ Other"]
    ],
    resize_keyboard=True,
    one_time_keyboard=True
)

LANGUAGE_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🌍 English", "🇮🇳 Hindi"]
    ],
    resize_keyboard=True,
    one_time_keyboard=True
)

# ================= COMMANDS =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id

    if uid not in user_profiles:
        user_states[uid] = "SET_GENDER"
        await update.message.reply_text(
            "👋 Welcome to Anonymous Chat!\n\nChoose your gender:",
            reply_markup=GENDER_KEYBOARD
        )
    else:
        await update.message.reply_text("👋 Welcome back!", reply_markup=MAIN_MENU)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ Help\n\n"
        "🔍 Find Partner – start random chat\n"
        "⏭ Next – skip chat\n"
        "❌ Stop – end chat\n"
        "⚙️ Settings – change profile",
        reply_markup=MAIN_MENU
    )

async def open_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Choose settings you would like to change:\n\n"
        "Note: you will only be matched with users of the same language.",
        reply_markup=SETTINGS_MENU
    )

# ================= MATCHING =================
def is_match(u1, u2):
    p1 = user_profiles[u1]
    p2 = user_profiles[u2]

    if p1["language"] != p2["language"]:
        return False

    if p1["gender"] == p2["gender"]:
        return False

    return True

async def find_partner(uid, context):
    if uid in active_chats:
        await context.bot.send_message(uid, "⚠️ You are already chatting.")
        return

    for partner in waiting_users:
        if is_match(uid, partner):
            waiting_users.remove(partner)
            active_chats[uid] = partner
            active_chats[partner] = uid

            await context.bot.send_message(uid, "✅ Connected! Say hi 👋")
            await context.bot.send_message(partner, "✅ Connected! Say hi 👋")
            return

    if uid not in waiting_users:
        waiting_users.append(uid)

    await context.bot.send_message(uid, "🔍 Searching for a suitable partner...")

async def stop_chat(uid, context):
    if uid in active_chats:
        partner = active_chats.pop(uid)
        active_chats.pop(partner, None)
        await context.bot.send_message(partner, "❌ Your partner left.")
        await context.bot.send_message(uid, "❌ Chat stopped.", reply_markup=MAIN_MENU)
    elif uid in waiting_users:
        waiting_users.remove(uid)
        await context.bot.send_message(uid, "❌ Search stopped.", reply_markup=MAIN_MENU)
    else:
        await context.bot.send_message(uid, "ℹ️ You are not in a chat.", reply_markup=MAIN_MENU)

# ================= MESSAGE HANDLER =================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text

    # -------- PROFILE SETUP --------
    if uid in user_states:
        state = user_states[uid]

        if state == "SET_GENDER":
            if text == "👨 Male":
                gender = "Male"
            elif text == "👩 Female":
                gender = "Female"
            elif text == "⚧ Other":
                gender = "Other"
            else:
                await update.message.reply_text(
                    "Please choose using buttons 👇",
                    reply_markup=GENDER_KEYBOARD
                )
                return

            user_profiles.setdefault(uid, {})["gender"] = gender
            user_states[uid] = "SET_AGE"
            await update.message.reply_text("🎂 Enter your age (10–80):")
            return

        if state == "SET_AGE":
            if not text.isdigit() or not (10 <= int(text) <= 80):
                await update.message.reply_text("Enter valid age (10–80)")
                return

            user_profiles[uid]["age"] = int(text)
            user_states[uid] = "SET_LANGUAGE"
            await update.message.reply_text(
                "🌍 Choose your language:",
                reply_markup=LANGUAGE_KEYBOARD
            )
            return

        if state == "SET_LANGUAGE":
            if text == "🌍 English":
                language = "English"
            elif text == "🇮🇳 Hindi":
                language = "Hindi"
            else:
                await update.message.reply_text(
                    "Choose language 👇",
                    reply_markup=LANGUAGE_KEYBOARD
                )
                return

            user_profiles[uid]["language"] = language
            user_states.pop(uid)

            await update.message.reply_text(
                "✅ Profile saved successfully!",
                reply_markup=MAIN_MENU
            )
            return

    # -------- MAIN MENU --------
    if text == "🔍 Find Partner":
        await find_partner(uid, context)
        return

    if text == "⏭ Next":
        await stop_chat(uid, context)
        await find_partner(uid, context)
        return

    if text == "❌ Stop":
        await stop_chat(uid, context)
        return

    if text == "⚙️ Settings":
        await open_settings(update, context)
        return

    if text == "ℹ️ Help":
        await help_cmd(update, context)
        return

    # -------- SETTINGS --------
    if text == "👱 Gender":
        user_states[uid] = "SET_GENDER"
        await update.message.reply_text("Choose your gender:", reply_markup=GENDER_KEYBOARD)
        return

    if text == "🎂 Age":
        user_states[uid] = "SET_AGE"
        await update.message.reply_text("Enter your age (10–80):")
        return

    if text == "🌍 Language":
        user_states[uid] = "SET_LANGUAGE"
        await update.message.reply_text(
            "Choose your language:",
            reply_markup=LANGUAGE_KEYBOARD
        )
        return

    if text == "🔙 Back":
        await update.message.reply_text("Back to main menu", reply_markup=MAIN_MENU)
        return

    # -------- CHAT --------
    if uid in active_chats:
        await context.bot.send_message(active_chats[uid], text)
    else:
        await update.message.reply_text("Use menu buttons 👇", reply_markup=MAIN_MENU)

# ================= MAIN =================
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("🤖 Bot running on Railway...")
    app.run_polling()

if __name__ == "__main__":
    main()
