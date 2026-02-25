import asyncio
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler, ConversationHandler, \
    MessageHandler, filters

# Глобальная структура для хранения участников
PARTICIPANTS = {}
ROULETTE_SETTINGS = {
    'date_time': None,
    'group_id': '-1001234567890'  # Замени на нужный ID чата
}

ADMIN_ID = YOUR_ADMIN_TELEGRAM_ID_HERE  # Ваш личный Telegram-ID


# Вспомогательные функции
def validate_username(username):
    return bool(username)


def generate_random_number(existing_numbers):
    possible_numbers = list(range(1, 101))
    unused_numbers = [num for num in possible_numbers if num not in existing_numbers]
    return random.choice(unused_numbers)


# Обработчик команды "/start"
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    username = user.username
    if not validate_username(username):
        await update.message.reply_text("У вас отсутствует имя пользователя. "
                                        "Создайте себе имя (например, @vasya_pupkin) и попробуйте заново.")
        return

    global PARTICIPANTS
    if user.id not in PARTICIPANTS:
        # Присваиваем новый случайный номер
        used_numbers = [info['number'] for info in PARTICIPANTS.values()]
        participant_number = generate_random_number(used_numbers)
        PARTICIPANTS[user.id] = {
            'id': user.id,
            'username': username,
            'number': participant_number
        }
        await update.message.reply_text(f"Поздравляю! Вы зарегистрированы.\nВаш номер: {participant_number}")
    else:
        await update.message.reply_text("Вы уже зарегистрировались ранее.")


# Панель администратора для настройки даты и времени
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.message.chat_id) != ADMIN_ID:
        await update.message.reply_text("Доступ запрещен.")
        return

    keyboard = [[InlineKeyboardButton("Задать дату и время розыгрыша", callback_data="set_date")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Панель администратора:", reply_markup=reply_markup)


# Установка даты и времени розыгрыша
async def set_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Введите дату и время розыгрыша в формате ГГГГ-ММ-ДД ЧЧ:ММ:")


# Сохранение введенной даты и времени
async def save_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    input_date = update.message.text.strip()
    try:
        ROULETTE_SETTINGS['date_time'] = datetime.datetime.strptime(input_date, '%Y-%m-%d %H:%M')
        await update.message.reply_text(f"Дата и время розыгрыша установлены: {input_date}")
    except ValueError:
        await update.message.reply_text("Ошибка формата даты и времени. Повторите ввод.")


# Функция отправки сообщений в указанный канал
async def send_draw_result(context: ContextTypes.DEFAULT_TYPE):
    group_id = ROULETTE_SETTINGS['group_id']
    results = []
    for participant in PARTICIPANTS.values():
        results.append(f"{participant['username']} - {participant['number']}")
    final_message = "\n".join(results)
    await context.bot.send_message(group_id, f"🏆 Розыгрыш завершён! Вот результаты:\n\n{final_message}")


# Планировщик заданий
def schedule_roulette(bot):
    app = bot._application
    date_time = ROULETTE_SETTINGS['date_time']
    if date_time:
        now = datetime.datetime.now()
        delta = date_time - now
        seconds_to_wait = max(delta.total_seconds(), 0)
        asyncio.ensure_future(asyncio.sleep(seconds_to_wait))
        loop = asyncio.get_event_loop()
        loop.call_later(int(seconds_to_wait), lambda: asyncio.ensure_future(send_draw_result(app)))


# Главная точка входа
if __name__ == "__main__":
    TOKEN = "ВАШ-ТОКЕН-БОТА-ЗДЕСЬ"
    application = ApplicationBuilder().token(TOKEN).build()

    # Обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CallbackQueryHandler(set_date, pattern="^set_date$"))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), save_date))

    # Начало планирования розыгрыша
    schedule_roulette(application)

    print("Бот запущен...")
    application.run_polling()