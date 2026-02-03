import os
load_dotenv()
from dotenv import load_dotenv
import asyncio
from aiogram import Bot, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Вставь сюда токен, который выдал BotFather
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Тестовый ID клиента (в реальности он будет браться из БД)
TEST_USER_ID = 252776402 

async def send_telegram_alert(user_id, job_title, pitch_text, job_url):
    """
    Отправляет уведомление в Telegram с кнопкой.
    """
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    
    # Формируем кнопки
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="🚀 Открыть заказ на Workana", url=job_url)],
        [types.InlineKeyboardButton(text="✏️ Редактировать ответ", callback_data=f"edit_{user_id}")]
    ])
    
    message_text = f"🔔 <b>НОВЫЙ ЗАКАЗ!</b>\n\n"
    message_text += f"📝 <b>{job_title}</b>\n\n"
    message_text += f"🤖 <b>Черновик ответа:</b>\n"
    message_text += f"{pitch_text}\n\n"
    message_text += "<i>(Готово к отправке)</i>"
    
    try:
        await bot.send_message(chat_id=user_id, text=message_text, reply_markup=keyboard)
        print(f"✅ Сообщение успешно отправлено юзеру {user_id}")
        return True
    except Exception as e:
        print(f"❌ Ошибка отправки: {e}")
        # Скорее всего, юзер не запускал бота. Нужно написать /start
        return False

# --- ТЕСТ ---
async def main():
    # Это данные из твоего лога
    title = "Especialista Shopify para Otimização de Loja"
    pitch = "[Por compreensão] Entendi que você precisa de uma otimização urgente..." # (сократил для теста)
    url = "https://workana.com/job/test-url"
    
    print("🧪 Проверка отправки в Telegram...")
    success = await send_telegram_alert(TEST_USER_ID, title, pitch, url)
    
    if success:
        print("🎉 БОТ РАБОТАЕТ! Сообщение прилетит тебе в Telegram.")
    else:
        print("⚠️ Сообщение не отправлено. Убедись, что ты нажал /start боту!")

if __name__ == "__main__":
    # Установи aiogram если нет: pip install aiogram
    asyncio.run(main())