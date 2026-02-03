import asyncio
import aiohttp
import os

async def test_key():
    # Просим ввести ключ прямо здесь
    print("Вставь свой ключ с сайта OpenRouter сюда и нажми Enter:")
    api_key = input().strip()
    
    if not api_key:
        print("Ключ не введен.")
        return

    print(f"\nТестирую ключ {api_key[:10]}...{api_key[-4:]}")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost",
        "X-Title": "Test"
    }
    
    payload = {
        "model": "openai/gpt-4o-mini",
        "messages": [{"role": "user", "content": "Say Hello"}]
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post("https://openrouter.ai/api/v1/chat/completions", 
                                    headers=headers, json=payload, timeout=5) as resp:
                if resp.status == 200:
                    print("✅ УСПЕХ! Ключ рабочий. Теперь скопируй его в llm_racer_openrouter.py")
                    data = await resp.json()
                    print(f"   Ответ ИИ: {data['choices'][0]['message']['content']}")
                else:
                    error_text = await resp.text()
                    print(f"❌ Ошибка. Код: {resp.status}")
                    print(f"   Ответ: {error_text}")
    except Exception as e:
        print(f"❌ Ошибка соединения: {e}")

if __name__ == "__main__":
    asyncio.run(test_key())