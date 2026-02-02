import requests
import json

# URL, который ты нашел
API_ENDPOINT = "https://www.workana.com/jobs?language=en"

# Заголовки, чтобы притвориться браузером
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://www.workana.com/jobs",
    "X-Requested-With": "XMLHttpRequest" # Важный заголовок, говорит серверу, что это AJAX-запрос
}

def test_api():
    print(f"📡 Пытаюсь получить данные с API Workana: {API_ENDPOINT}")
    
    try:
        # Делаем GET-запрос
        response = requests.get(API_ENDPOINT, headers=HEADERS)
        
        # Проверяем, что сервер ответил "OK"
        if response.status_code == 200:
            print("✅ УСПЕХ! Статус 200. Сервер отдал данные.")
            
            # Пытаемся расшифровать JSON
            data = response.json()
            
            # Ищем ключ 'jobs' в ответе (обычно он так называется)
            if 'jobs' in data and data['jobs']:
                first_job = data['jobs'][0]
                print("\n🎉 ДАННЫЕ РАСШИФРОВАНЫ!")
                print("   Пример первого заказа:")
                print(f"      - Title: {first_job.get('title')}")
                print(f"      - Budget: {first_job.get('budget')}")
                print(f"      - URL Slug: {first_job.get('slug')}")
            else:
                print("   ⚠️ JSON получен, но структура неизвестна. Нужно изучить ответ.")
                # Выводим ключи верхнего уровня, чтобы понять структуру
                print(f"   Ключи в ответе: {list(data.keys())}")
            
            # Сохраняем ответ для анализа
            with open("workana_api_response.json", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print("\n📂 Полный ответ сохранен в 'workana_api_response.json'")
            
        else:
            print(f"❌ ПРОВАЛ. Статус: {response.status_code}")
            print("   Вероятно, нужна авторизация (cookie) или другие заголовки.")
            print("   Тело ответа:", response.text[:200])

    except Exception as e:
        print(f"💥 КРИТИЧЕСКАЯ ОШИБКА: {e}")

if __name__ == "__main__":
    test_api()