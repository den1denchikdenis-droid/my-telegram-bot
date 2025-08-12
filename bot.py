# bot.py — твой основной файл

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)
from dotenv import load_dotenv
import os
import logging
import sqlite3

# --- Настройка логирования ---
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
logging.getLogger('telegram').setLevel(logging.WARNING)

# --- Загрузка переменных окружения ---
load_dotenv()

# --- НАСТРОЙКИ ---
ADMIN_ID = 6253871930
CHANNEL_ID = "@humor_ru01"
GROUP_INVITE_LINK = "https://t.me/+Fa8xWzy5k29iOWUy"
DB_NAME = "bot.db"

# --- SQLite: инициализация базы ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("""CREATE TABLE IF NOT EXISTS stats (
        key TEXT PRIMARY KEY,
        value INTEGER
    )""")
    conn.execute("INSERT OR IGNORE INTO stats (key, value) VALUES ('messages', 0)")
    conn.execute("INSERT OR IGNORE INTO stats (key, value) VALUES ('members', 0)")
    conn.execute("""CREATE TABLE IF NOT EXISTS accepted_users (
        user_id INTEGER PRIMARY KEY
    )""")
    conn.commit()
    conn.close()

def load_stat(key):
    conn = sqlite3.connect(DB_NAME)
    row = conn.execute("SELECT value FROM stats WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row[0] if row else 0

def save_stat(key, value):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("UPDATE stats SET value = ? WHERE key = ?", (value, key))
    conn.commit()
    conn.close()

def user_accepted(user_id):
    conn = sqlite3.connect(DB_NAME)
    row = conn.execute("SELECT 1 FROM accepted_users WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return row is not None

def mark_as_accepted(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("INSERT OR IGNORE INTO accepted_users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()

# --- Глобальные переменные ---
total_messages = 0
total_members = 0

# --- Проверка прав ---
def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID

async def is_user_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        chat_member = await context.bot.get_chat_member(update.effective_chat.id, update.effective_user.id)
        return chat_member.status in ("administrator", "creator")
    except:
        return False

# --- КОМАНДЫ ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if args and args[0] == "join":
        return await join(update, context)

    text = (
        "🎉 <b>Привет!</b> Я — твой персональный бот.\n\n"
        "Я помогу тебе управлять чатом, получать статистику и следить за порядком.\n\n"
        "Нажми кнопку ниже, чтобы открыть меню:"
    )
    keyboard = [[InlineKeyboardButton("🎛️ Открыть меню", callback_data="menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='HTML')

async def join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.first_name

    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        if member.status in ["member", "administrator", "creator"]:
            await update.message.reply_text(
                f"🎉 Отлично, {username}! Ты подписан на канал.\n\n"
                "Вот твоя персональная ссылка в группу:\n"
                f"🔗 {GROUP_INVITE_LINK}\n\n"
                "Поторопись — ссылка <b>одноразовая</b>!",
                parse_mode='HTML',
                disable_web_page_preview=True
            )
        else:
            keyboard = [[InlineKeyboardButton("📢 Подписаться", url=f"https://t.me/{CHANNEL_ID[1:]}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "❌ Ты ещё не подписан на канал.\n\n"
                "Подпишись, чтобы получить доступ к группе:",
                reply_markup=reply_markup
            )
    except Exception as e:
        logging.error(f"Ошибка проверки подписки: {e}")
        await update.message.reply_text(
            "⚠️ Не удалось проверить подписку.\n"
            "Возможно, бот не является администратором канала."
        )

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "🎛️ <b>Главное меню</b>\nВыбери действие:"
    keyboard = [
        [InlineKeyboardButton("📌 О боте", callback_data="info")],
        [InlineKeyboardButton("📚 Помощь", callback_data="help")],
    ]

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if is_admin(user_id) or (chat_id < 0 and await is_user_admin(update, context)):
        keyboard.append([InlineKeyboardButton("📊 Статистика", callback_data="stats")])

    keyboard.append([InlineKeyboardButton("📜 Правила", callback_data="rules")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await update.callback_query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.message.reply_text(text=text, reply_markup=reply_markup, parse_mode='HTML')

async def info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "🤖 <b>О боте</b>\n\n"
        "• Создан: 2025 год\n"
        "• Автор: Den_rus163\n"
        "• Назначение: модерация, статистика, помощь\n"
        "• Версия: 1.0"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Назад", callback_data="menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "📘 <b>Помощь</b>\n\n"
        "Доступные функции:\n"
        "• /start — начать\n"
        "• /menu — главное меню\n"
        "• /join — получить доступ в группу\n"
        "• Статистика — только для админов\n"
        "• Правила — onboarding новых участников"
    )
    keyboard = [[InlineKeyboardButton("⬅️ Назад", callback_data="menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode='HTML')

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if not (is_admin(user_id) or (chat_id < 0 and await is_user_admin(update, context))):
        await update.message.reply_text(
            "🔒 Доступ к статистике есть только у администраторов.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="menu")]])
        )
        return

    try:
        members_count = await context.bot.get_chat_member_count(chat_id) if chat_id < 0 else "в ЛС"
    except:
        members_count = "не удалось получить"

    text = (
        "📊 <b>Статистика бота:</b>\n\n"
        f"✉️ Сообщений обработано: {total_messages}\n"
        f"👥 Участников: {members_count}\n"
        f"📈 Новых участников: {total_members}\n"
        f"🆕 Ещё не приняли правила: {load_stat('messages') - load_stat('members')} шт."
    )
    reply_markup = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="menu")]])

    if update.callback_query:
        await update.callback_query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.message.reply_text(text=text, reply_markup=reply_markup, parse_mode='HTML')

async def rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "📜 <b>Правила группы:</b>\n\n"
        "1. Уважайте других участников.\n"
        "2. Запрещены оскорбления.\n"
        "3. Никакого спама.\n"
        "4. Реклама — только с разрешения.\n"
        "5. Темы: Python, боты, помощь.\n\n"
        "❗ Нарушение ➡️ бан"
    )
    keyboard = [
        [InlineKeyboardButton("✅ Я согласен", callback_data="agree_rules")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode='HTML')

# --- ОБРАБОТКА КНОПОК ---
async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "menu":
        await menu(update, context)
    elif data == "info":
        await info(update, context)
    elif data == "help":
        await help_command(update, context)
    elif data == "stats":
        await stats(update, context)
    elif data == "rules":
        await rules(update, context)
    elif data == "agree_rules":
        await query.edit_message_text("✅ Спасибо! Ты согласен с правилами. Добро пожаловать!")
        user_id = update.effective_user.id
        mark_as_accepted(user_id)

# --- СОБЫТИЯ ---

async def new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global total_members
    for member in update.message.new_chat_members:
        if not member.is_bot:
            total_members += 1
            save_stat("members", total_members)
            if not user_accepted(member.id):
                await rules(update, context)
            else:
                await update.message.reply_text("👋 С возвращением!")

async def left_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.left_chat_member
    if not user.is_bot:
        await update.message.reply_text(f"👋 Удачи, {user.full_name}!")

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global total_messages
    user_id = update.effective_user.id
    total_messages += 1
    save_stat("messages", total_messages)

    if not user_accepted(user_id):
        try:
            await update.message.delete()
        except:
            pass
        await update.message.reply_text(
            "⚠️ Согласись с правилами:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📜 Правила", callback_data="rules")]
            ])
        )
        return

    await update.message.reply_text(f"💬 Ты сказал: <i>{update.message.text}</i>", parse_mode='HTML')

async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if user_accepted(update.effective_user.id):
        await update.message.reply_text("📸 Фото получено!")

# --- ОБРАБОТЧИК ОШИБОК ---
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logging.error("Exception while handling an update:", exc_info=context.error)

# --- ЗАПУСК ---
def main():
    TOKEN = os.getenv("BOT_TOKEN")
    if not TOKEN:
        print("❌ Ошибка: BOT_TOKEN не найден в .env")
        return

    init_db()

    global total_messages, total_members
    total_messages = load_stat("messages")
    total_members = load_stat("members")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CallbackQueryHandler(button_click))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("rules", rules))
    app.add_handler(CommandHandler("join", join))

    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, new_member))
    app.add_handler(MessageHandler(filters.StatusUpdate.LEFT_CHAT_MEMBER, left_member))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

    app.add_error_handler(error_handler)

    print("🚀 Бот запущен... Готов к работе!")
    app.run_polling(poll_interval=5.0, timeout=20)

if __name__ == "__main__":
    main()