import requests
import os

# Твой ключ (лучше хранить в переменных окружения, но для теста вставим сюда)
API_KEY = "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"

def get_best_model():
    print("🔍 Запрашиваем список моделей у OpenRouter...")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "HTTP-Referer": "http://localhost", # Требование OpenRouter
        "X-Title": "Workana Sniper",
    }
    
    try:
        response = requests.get("https://openrouter.ai/api/v1/models", headers=headers)
        models = response.json().get("data", [])
        
        # Фильтруем модели:
        # 1. Нам нужны Chat модели (для текста)
        # 2. Сортируем по цене (input tokens)
        
        chat_models = []
        for m in models:
            # Пропускаем модели для картинок или если цены нет
            if not m.get("pricing"): continue
            if "image" in m.get("id", "").lower(): continue
            
            # Получаем цену за 1М токенов
            pricing = m["pricing"]
            try:
                prompt_price = float(pricing.get("prompt", "999"))
                completion_price = float(pricing.get("completion", "999"))
                
                chat_models.append({
                    "id": m["id"],
                    "name": m["name"],
                    "prompt_price": prompt_price,
                    "completion_price": completion_price
                })
            except:
                continue

        # Сортируем по цене Prompt (входящие данные для нас важнее, так как мы шлем большой контекст заказа)
        chat_models.sort(key=lambda x: x["prompt_price"])

        print("\n🏆 ТОП-5 САМЫХ ДЕШЕВЫХ МОДЕЛЕЙ ДЛЯ ЧАТА:")
        print(f"{'Модель':<50} | {'Цена Input ($)':<15} | {'Цена Output ($)'}")
        print("-" * 90)
        
        for i, m in enumerate(chat_models[:5]):
            print(f"{m['id']:<50} | {m['prompt_price']:<15} | {m['completion_price']}")
            
            if i == 0:
                print(f"    👑 РЕКОМЕНДУЮ: {m['id']} (Самая дешевая)")
        
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    get_best_model()