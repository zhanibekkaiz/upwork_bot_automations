import os
load_dotenv()
from dotenv import load_dotenv
import asyncio
import sqlite3
from aiogram import Bot, types
from aiogram.client.default import DefaultBotProperties
from emailer import send_job_alert
import time

from aiogram.enums import ParseMode

# Импорт наших модулей
from machine_engine_ord_fl import get_matching_users
from llm_racer_openrouter import LLMRacer

# ================== НАСТРОЙКИ ==================
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")  # <-- ВСТАВЬ СЮДА ТОКЕН
API_KEY = os.getenv("OPENROUTER_API_KEY")
# ==================================================

# Инициализация Telegram Бота
bot = Bot(token=os.getenv("TELEGRAM_BOT_TOKEN"), default=DefaultBotProperties(parse_mode=ParseMode.HTML))

async def send_real_telegram_alert(user_id, job_title, pitch_text, job_url):
    """
    Реальная функция отправки в Telegram.
    """
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="🚀 Открыть заказ на Workana", url=job_url)],
        [types.InlineKeyboardButton(text="✏️ Редактировать ответ", callback_data=f"edit_{user_id}")]
    ])
    
    message_text = f"🔔 <b>НОВЫЙ ЗАКАЗ!</b>\n\n"
    message_text += f"📝 <b>{job_title}</b>\n\n"
    message_text += f"🤖 <b>Черновик ответа:</b>\n"
    message_text += f"{pitch_text}\n\n"
    message_text += "<i>(Нажми кнопку ниже, чтобы отправить)</i>"
    
    try:
        await bot.send_message(chat_id=user_id, text=message_text, reply_markup=keyboard)
        print(f"   📱 ✅ Уведомление УСПЕШНО отправлено в Telegram (ID: {user_id})")
    except Exception as e:
        print(f"   📱 ❌ Ошибка отправки: {e}")

async def process_new_job(job_data):
    """
    Главная функция: Обработка заказа -> Matching -> AI -> Отправка
    """
    print(f"\n🚀 НОВЫЙ ЗАКАЗ ПОЛУЧЕН: {job_data['title']}")
    print(f"💰 Бюджет: {job_data['budget']} | 🌍 Язык: {job_data['language']}")
    
    # 1. ЭТАП: Находим кому это подходит (Matching)
    print("🔍 [1/3] Поиск подходящих юзеров в БД...")
    matched_users = get_matching_users(job_data)
    
    if not matched_users:
        print("❌ Подходящих юзеров не найдено. Заказ пропущен.")
        return

    print(f"✅ Найдено получателей: {len(matched_users)}")

    # Инициализация ИИ
    racer = LLMRacer(os.getenv("OPENROUTER_API_KEY"))

    # 2. ЭТАП: Обрабатываем каждого получателя
    for user in matched_users:
        username = user['username']
        stage = user['stage']
        tg_id = user['telegram_id']
        email = user['email']
        job_url = user['url']
        
        print(f"\n--- Обработка для @{username} (Stage: {stage}) ---")
        
        # 3. ЭТАП: Генерация Pitch (AI)
        print(f"🤖 [2/3] Генерация текста через DeepSeek/Qwen...")
        
        pitch_text, model_used = await racer.generate_pitch(
            job_title=job_data['title'],
            job_description="Cliente precisa de otimização urgente.", # Можно брать из job_data
            user_profile_text=user['profile'] or "Experienced freelancer.",
            workana_url=job_url,
            language=job_data['language']
        )
        
        if not pitch_text:
            print("❌ ИИ не смог написать текст.")
            continue

        # 4. ЭТАП: Отправка (Диспетчеризация)
        
        if stage == 'enriched':
            # --- ЛОГИКА ДЛЯ БАЗЫ 2 (Email) ---
            print(f"📩 [3/3] ПОДГОТОВКА EMAIL АУТРИЧА")
            print(f"   Кому: {email}")
            print(f"   Тема: Заказ на {job_data['budget']} найден!")
            print(f"   Текст: {pitch_text[:100]}...")
            # --- ЛОГИКА ДЛЯ БАЗЫ 2 (Email) ---
            print(f"📩 [3/3] ОТПРАВКА EMAIL АУТРИЧА")
            print(f"   Кому: {email}")
            print(f"   Тема: Заказ на {job_data['budget']} найден!")
            
            # 1. Отправляем письмо
            success = send_job_alert(
                recipient_email=email,
                username=username,
                job_title=job_data['title'],
                job_url=job_url,
                pitch_text=pitch_text,
                budget=job_data['budget']
            )

            if success:
                print(f"   ✅ Письмо успешно отправлено на {email}")
            else:
                print(f"   ❌ Не удалось отправить письмо.")
            
            # 2. ЗАЩИТА ОТ СПАМА
            print(f"   ⏱ Ждем 5 сек, чтобы не спамить...")
            time.sleep(5)
            
        elif 'client' in stage:
            # --- ЛОГИКА ДЛЯ БАЗЫ 3 (Telegram) ---
            print(f"📱 [3/3] ОТПРАВКА В TELEGRAM...")
            
            # ВЫЗЫВАЕМ РЕАЛЬНУЮ ФУНКЦИЮ ОТПРАВКИ
            await send_real_telegram_alert(
                user_id=tg_id, 
                job_title=job_data['title'], 
                pitch_text=pitch_text, 
                job_url=job_url
            )
        
        print("-" * 50)

# --- ЗАПУСК СИМУЛЯЦИИ ---
async def main():
    # Это заказ, который только что спарсил Scout
    new_job_from_scout = {
        "language": "pt",
        "budget": "USD 500 - 1.000",
        "title": "Desenvolvedor Python e Shopify para Loja Virtual",
        "skills": ["Python", "Shopify", "API"],
        "slug": "test-python-shopify"
    }
    
    print("=" * 60)
    print("🤖 ЗАПУСК ОРКЕСТРАТОРА СИСТЕМЫ (v2 - С УВЕДОМЛЕНИЯМИ)")
    print("=" * 60)
    await process_new_job(new_job_from_scout)

if __name__ == "__main__":
    # Проверка: если запускаем отдельно, тестируем на одном заказе
    # worker_loop.py тоже будет вызывать process_new_job
    asyncio.run(main())