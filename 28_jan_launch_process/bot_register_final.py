import os
load_dotenv()
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import sqlite3
import asyncio

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- Машина состояний ---
class Form(StatesGroup):
    name = State()
    skills = State()
    budget = State()

# --- Хэндлеры ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """
    Начало регистрации.
    """
    conn = sqlite3.connect('workana_sniper.db')
    cursor = conn.cursor()
    cursor.execute("SELECT workana_username FROM users WHERE telegram_id = ?", (message.from_user.id,))
    user = cursor.fetchone()
    conn.close()

    if user:
        await message.answer(f"👋 Ты уже зарегистрирован как <b>{user[0]}</b>!")
        return

    await message.answer(
        "👋 Привет! Я Workana Sniper.\n"
        "Давай настроим уведомления о заказах.\n\n"
        "Шаг 1/3: Введи свое имя (никнейм на Workana):"
    )
    # В Aiogram 3.x устанавливаем состояние
    await state.set_state(Form.name)

@dp.message(StateFilter(Form.name))
async def process_name(message: types.Message, state: FSMContext):
    """
    Получили имя. Спрашиваем скиллы.
    """
    # В Aiogram 3.x сохраняем данные через update_data
    await state.update_data(name=message.text)
    
    await message.answer(
        "Отлично!\n"
        "Шаг 2/3: Введи свои навыки через запятую.\n"
        "Например: <code>Shopify, Python, React, SEO</code>"
    )
    await state.set_state(Form.skills)

@dp.message(StateFilter(Form.skills))
async def process_skills(message: types.Message, state: FSMContext):
    """
    Получили скиллы. Спрашиваем мин. бюджет.
    """
    # Добавляем новые данные к существующим
    await state.update_data(skills=message.text)

    await message.answer(
        "Принято!\n"
        "Шаг 3/3: Введи минимальный бюджет заказа (в $).\n"
        "Например: <code>300</code> (не брать заказы дешевле $300)"
    )
    await state.set_state(Form.budget)

@dp.message(StateFilter(Form.budget))
async def process_budget(message: types.Message, state: FSMContext):
    """
    Финал. Сохраняем в БД.
    """
    if not message.text.isdigit():
        await message.answer("❌ Введи число (например, 300)")
        return
    
    # Получаем ВСЕ данные
    user_data = await state.get_data()
    name = user_data['name']
    skills = user_data['skills']
    min_budget = int(message.text)
    tg_id = message.from_user.id

    # Сохранение в БД
    conn = sqlite3.connect('workana_sniper.db')
    cursor = conn.cursor()
    
    try:
        # stage = 'client_trial' (даем триал)
        # target_languages = 'all' (по умолчанию все языки)
        cursor.execute("""
            INSERT INTO users (workana_username, telegram_id, skills, min_budget, stage, target_languages)
            VALUES (?, ?, ?, ?, 'client_trial', 'all')
        """, (name, tg_id, skills, min_budget))
        conn.commit()
        await message.answer(f"✅ <b>Готово!</b>\n\nТы будешь получать заказы от ${min_budget}+ по скиллам: {skills}.")
    except Exception as e:
        await message.answer(f"❌ Ошибка БД: {e}")
    finally:
        conn.close()
    
    # Сброс состояния
    await state.finish()

# --- Запуск бота ---
if __name__ == "__main__":
    print("Бот регистрации запущен (ФИНАЛЬНАЯ ВЕРСИЯ)...")
    try:
        asyncio.run(dp.start_polling(bot))
    except KeyboardInterrupt:
        print("Бот остановлен")