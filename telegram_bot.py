#!/usr/bin/env python3
"""
Telegram bot для сбора анкет
"""
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import sqlite3
import os

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(level)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота из переменных окружения
BOT_TOKEN = os.getenv('BOT_TOKEN', '8321405198:AAFGO6J-XmggRjp2CKi7KiyK4bbbc967CpA')

# База данных
DB_FILE = os.getenv('DB_FILE', 'anketa_bot.db')

def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Таблица для состояний пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_states (
            chat_id TEXT PRIMARY KEY,
            step INTEGER,
            fio TEXT,
            age TEXT,
            city TEXT,
            about TEXT,
            hobby TEXT,
            goals TEXT,
            expectations TEXT,
            relationship TEXT,
            photo_file_id TEXT
        )
    ''')

    # Таблица для сохраненных анкет
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS forms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fio TEXT,
            age TEXT,
            city TEXT,
            about TEXT,
            hobby TEXT,
            goals TEXT,
            expectations TEXT,
            relationship TEXT,
            photo_file_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()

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

def get_user_state(chat_id):
    """Получить состояние пользователя из БД"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM user_states WHERE chat_id = ?', (str(chat_id),))
    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            'step': row[1],
            'data': {
                'fio': row[2] or '',
                'age': row[3] or '',
                'city': row[4] or '',
                'about': row[5] or '',
                'hobby': row[6] or '',
                'goals': row[7] or '',
                'expectations': row[8] or '',
                'relationship': row[9] or '',
                'photo_file_id': row[10] or ''
            }
        }
    return None

def save_user_state(chat_id, step, data):
    """Сохранить состояние пользователя в БД"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO user_states
        (chat_id, step, fio, age, city, about, hobby, goals, expectations, relationship, photo_file_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        str(chat_id), step,
        data.get('fio', ''), data.get('age', ''), data.get('city', ''),
        data.get('about', ''), data.get('hobby', ''), data.get('goals', ''),
        data.get('expectations', ''), data.get('relationship', ''),
        data.get('photo_file_id', '')
    ))
    conn.commit()
    conn.close()

def delete_user_state(chat_id):
    """Удалить состояние пользователя из БД"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM user_states WHERE chat_id = ?', (str(chat_id),))
    conn.commit()
    conn.close()

def save_form(form_data):
    """Сохранить заполненную анкету в БД"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO forms (fio, age, city, about, hobby, goals, expectations, relationship, photo_file_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        form_data.get('fio', ''), form_data.get('age', ''), form_data.get('city', ''),
        form_data.get('about', ''), form_data.get('hobby', ''), form_data.get('goals', ''),
        form_data.get('expectations', ''), form_data.get('relationship', ''),
        form_data.get('photo_file_id', '')
    ))
    conn.commit()
    conn.close()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    chat_id = update.effective_chat.id

    # Инициализируем состояние пользователя
    save_user_state(chat_id, 1, {field: '' for field in FIELDS})

    await update.message.reply_text(
        f"Привет! 😊 Давай заполним твою анкету.\n{QUESTIONS[1]}"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    chat_id = update.effective_chat.id

    # Проверяем, есть ли состояние пользователя
    user_state = get_user_state(chat_id)
    if not user_state:
        await update.message.reply_text(
            "Пожалуйста, начните с команды /start"
        )
        return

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
        step += 1

        if step <= 9:
            save_user_state(chat_id, step, user_state['data'])
            await update.message.reply_text(QUESTIONS[step])
        else:
            # Все вопросы заданы
            await update.message.reply_text("Спасибо! Ваша анкета сохранена! ❤️")
            save_form(user_state['data'])
            delete_user_state(chat_id)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик фотографий"""
    chat_id = update.effective_chat.id

    # Проверяем, есть ли состояние пользователя
    user_state = get_user_state(chat_id)
    if not user_state:
        await update.message.reply_text(
            "Пожалуйста, начните с команды /start"
        )
        return

    step = user_state['step']

    if step == 9:
        # Сохраняем file_id самого большого фото
        photo = update.message.photo[-1]
        user_state['data']['photo_file_id'] = photo.file_id

        # Сохраняем анкету
        save_form(user_state['data'])

        await update.message.reply_text("Спасибо! Ваша анкета сохранена! ❤️")

        # Удаляем состояние пользователя
        delete_user_state(chat_id)
    else:
        await update.message.reply_text(
            f"Сначала ответьте на текущий вопрос:\n{QUESTIONS[step]}"
        )

async def list_forms(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список всех анкет"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT id, fio, age, city FROM forms ORDER BY created_at DESC')
    forms = cursor.fetchall()
    conn.close()

    if not forms:
        await update.message.reply_text("Анкет пока нет.")
        return

    message = f"📋 Всего анкет: {len(forms)}\n\n"
    for form in forms:
        form_id, fio, age, city = form
        message += f"{form_id}. {fio or 'Без имени'}, {age or '?'} лет, {city or '?'}\n"

    message += f"\nДля просмотра анкеты используйте /view <номер>"
    await update.message.reply_text(message)

async def view_form(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Просмотр конкретной анкеты"""
    if not context.args:
        await update.message.reply_text("Использование: /view <номер анкеты>")
        return

    try:
        form_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Пожалуйста, укажите номер анкеты (число).")
        return

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM forms WHERE id = ?', (form_id,))
    form = cursor.fetchone()
    conn.close()

    if not form:
        await update.message.reply_text(f"Анкета #{form_id} не найдена.")
        return

    # form = (id, fio, age, city, about, hobby, goals, expectations, relationship, photo_file_id, created_at)
    message = f"📝 Анкета #{form[0]}\n\n"
    message += f"👤 ФИО: {form[1] or 'Не указано'}\n"
    message += f"🎂 Возраст: {form[2] or 'Не указано'}\n"
    message += f"🏙 Город: {form[3] or 'Не указано'}\n"
    message += f"📖 О себе: {form[4] or 'Не указано'}\n"
    message += f"🎨 Хобби: {form[5] or 'Не указано'}\n"
    message += f"🎯 Цели: {form[6] or 'Не указано'}\n"
    message += f"💭 Ожидания: {form[7] or 'Не указано'}\n"
    message += f"❤️ Важное: {form[8] or 'Не указано'}\n"

    await update.message.reply_text(message)

    # Отправляем фото, если есть
    photo_id = form[9]
    if photo_id:
        try:
            await update.message.reply_photo(photo=photo_id, caption=f"Фото анкеты #{form[0]}")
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
    # Инициализируем базу данных
    init_db()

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
