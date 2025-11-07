#!/usr/bin/env python3
"""
Telegram bot для сбора анкет
"""
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import json
import os

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(level)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота
BOT_TOKEN = "8321405198:AAFGO6J-XmggRjp2CKi7KiyK4bbbc967CpA"

# Файлы для хранения данных
STATE_FILE = "/tmp/bot_states.json"
FORMS_FILE = "/tmp/bot_forms.json"

# Вопросы анкеты
QUESTIONS = {
    1: "Вопрос 1: Как тебя зовут? (ФИО)",
    2: "Вопрос 2: Сколько вам лет?",
    3: "Вопрос 3: Какой ваш город?",
    4: "Вопрос 4: Расскажите немного о себе (возраст, работа, увлечения).",
    5: "Вопрос 5: Какие у вас хобби и интересы?",
    6: "Вопрос 6: Какие цели на сайте?",
    7: "Вопрос 7: Какие ожидания от партнёра?",
    8: "Вопрос 8: Что важно для вас в отношениях?",
    9: "Вопрос 9: Пришлите, пожалуйста, своё фото 📸"
}

FIELDS = ['fio', 'age', 'city', 'about', 'hobby', 'goals', 'expectations', 'relationship', 'photo_file_id']

def load_states():
    """Загрузить состояния пользователей"""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_states(states):
    """Сохранить состояния пользователей"""
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(states, f, ensure_ascii=False, indent=2)

def save_form(form_data):
    """Сохранить заполненную анкету"""
    forms = []
    if os.path.exists(FORMS_FILE):
        with open(FORMS_FILE, 'r', encoding='utf-8') as f:
            forms = json.load(f)

    forms.append(form_data)

    with open(FORMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(forms, f, ensure_ascii=False, indent=2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    chat_id = update.effective_chat.id
    states = load_states()

    # Инициализируем состояние пользователя
    states[str(chat_id)] = {
        'step': 1,
        'data': {field: '' for field in FIELDS}
    }
    save_states(states)

    await update.message.reply_text(
        f"Привет! 😊 Давай заполним твою анкету.\n{QUESTIONS[1]}"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    chat_id = str(update.effective_chat.id)
    states = load_states()

    # Проверяем, есть ли состояние пользователя
    if chat_id not in states:
        await update.message.reply_text(
            "Пожалуйста, начните с команды /start"
        )
        return

    user_state = states[chat_id]
    step = user_state['step']

    # Обрабатываем ответ в зависимости от текущего шага
    if step == 9:
        # На шаге 9 ждем фото, а не текст
        await update.message.reply_text("Пожалуйста, отправьте фото (не текст).")
        return

    if 1 <= step <= 8:
        # Сохраняем ответ
        field = FIELDS[step - 1]
        user_state['data'][field] = update.message.text

        # Переходим к следующему вопросу
        user_state['step'] += 1
        step = user_state['step']

        save_states(states)

        if step <= 9:
            await update.message.reply_text(QUESTIONS[step])
        else:
            # Все вопросы заданы
            await update.message.reply_text("Спасибо! Ваша анкета сохранена! ❤️")
            save_form(user_state['data'])
            del states[chat_id]
            save_states(states)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик фотографий"""
    chat_id = str(update.effective_chat.id)
    states = load_states()

    # Проверяем, есть ли состояние пользователя
    if chat_id not in states:
        await update.message.reply_text(
            "Пожалуйста, начните с команды /start"
        )
        return

    user_state = states[chat_id]
    step = user_state['step']

    if step == 9:
        # Сохраняем file_id самого большого фото
        photo = update.message.photo[-1]
        user_state['data']['photo_file_id'] = photo.file_id

        # Сохраняем анкету
        save_form(user_state['data'])

        await update.message.reply_text("Спасибо! Ваша анкета сохранена! ❤️")

        # Удаляем состояние пользователя
        del states[chat_id]
        save_states(states)
    else:
        await update.message.reply_text(
            f"Сначала ответьте на текущий вопрос:\n{QUESTIONS[step]}"
        )

async def list_forms(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список всех анкет"""
    if not os.path.exists(FORMS_FILE):
        await update.message.reply_text("Анкет пока нет.")
        return

    with open(FORMS_FILE, 'r', encoding='utf-8') as f:
        forms = json.load(f)

    if not forms:
        await update.message.reply_text("Анкет пока нет.")
        return

    message = f"📋 Всего анкет: {len(forms)}\n\n"
    for i, form in enumerate(forms, 1):
        message += f"{i}. {form.get('fio', 'Без имени')}, {form.get('age', '?')} лет, {form.get('city', '?')}\n"

    message += f"\nДля просмотра анкеты используйте /view <номер>"
    await update.message.reply_text(message)

async def view_form(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Просмотр конкретной анкеты"""
    if not context.args:
        await update.message.reply_text("Использование: /view <номер анкеты>")
        return

    try:
        form_number = int(context.args[0]) - 1
    except ValueError:
        await update.message.reply_text("Пожалуйста, укажите номер анкеты (число).")
        return

    if not os.path.exists(FORMS_FILE):
        await update.message.reply_text("Анкет пока нет.")
        return

    with open(FORMS_FILE, 'r', encoding='utf-8') as f:
        forms = json.load(f)

    if form_number < 0 or form_number >= len(forms):
        await update.message.reply_text(f"Анкета #{form_number + 1} не найдена. Всего анкет: {len(forms)}")
        return

    form = forms[form_number]

    message = f"📝 Анкета #{form_number + 1}\n\n"
    message += f"👤 ФИО: {form.get('fio', 'Не указано')}\n"
    message += f"🎂 Возраст: {form.get('age', 'Не указано')}\n"
    message += f"🏙 Город: {form.get('city', 'Не указано')}\n"
    message += f"📖 О себе: {form.get('about', 'Не указано')}\n"
    message += f"🎨 Хобби: {form.get('hobby', 'Не указано')}\n"
    message += f"🎯 Цели: {form.get('goals', 'Не указано')}\n"
    message += f"💭 Ожидания: {form.get('expectations', 'Не указано')}\n"
    message += f"❤️ Важное: {form.get('relationship', 'Не указано')}\n"

    await update.message.reply_text(message)

    # Отправляем фото, если есть
    photo_id = form.get('photo_file_id')
    if photo_id:
        try:
            await update.message.reply_photo(photo=photo_id, caption=f"Фото анкеты #{form_number + 1}")
        except Exception as e:
            await update.message.reply_text(f"Не удалось загрузить фото: {e}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать справку"""
    help_text = """
📌 Доступные команды:

/start - Начать заполнение анкеты
/list - Показать список всех анкет
/view <номер> - Просмотреть конкретную анкету
/help - Показать эту справку
"""
    await update.message.reply_text(help_text)

def main():
    """Запуск бота"""
    # Создаем приложение
    application = Application.builder().token(BOT_TOKEN).build()

    # Регистрируем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("list", list_forms))
    application.add_handler(CommandHandler("view", view_form))
    application.add_handler(CommandHandler("help", help_command))

    # Регистрируем обработчики сообщений
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Запускаем бота
    logger.info("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
