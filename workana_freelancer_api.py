import requests
import json
import re
from urllib.parse import urljoin

API_BASE_URL = "https://www.workana.com"
# Основной эндпоинт для поиска фрилансеров (попробуем разные варианты)
SEARCH_ENDPOINTS = [
    "/en/freelancers",
    "/es/freelancers",
    "/pt/freelancers"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "X-Requested-With": "XMLHttpRequest" # Ключевой заголовок для AJAX
}

def find_freelancer_api_data():
    print("🔎 Ищу Workana API для фрилансеров...")
    
    for endpoint_path in SEARCH_ENDPOINTS:
        url = API_BASE_URL + endpoint_path
        print(f"   - Пытаюсь получить данные с: {url}")
        
        try:
            # Делаем GET-запрос
            response = requests.get(url, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                print(f"   ✅ УСПЕХ! Получен ответ {response.status_code} для {url.split('/')[2]}.")
                
                # Ищем JSON в ответе
                try:
                    data = response.json()
                    if data.get('results', {}).get('results'):
                        print(f"      - Найдено {len(data['results']['results'])} фрилансеров.")
                        
                        # Сохраняем первый результат
                        first_profile = data['results']['results'][0]
                        profile_data = {
                            "name": first_profile.get('name', 'N/A'),
                            "title": first_profile.get('title', 'N/A'),
                            "country": first_profile.get('country', 'N/A'),
                            "hourlyRate": first_profile.get('hourlyRate', 'N/A'),
                            "profileUrl": f"{API_BASE_URL}{first_profile.get('profileUrl')}" if first_profile.get('profileUrl') else 'N/A',
                            "skills": first_profile.get('skills', [])
                        }
                        print(f"      - Пример: {profile_data}")
                        
                        # Сохраняем ответ для дальнейшего анализа
                        filename = f"workana_freelancer_api_sample.json"
                        with open(filename, "w", encoding="utf-8") as f:
                            json.dump(profile_data, f, ensure_ascii=False, indent=2)
                        print(f"      ✅ Пример профиля сохранен в '{filename}'")
                        
                        return # Прерываем цикл, если нашли данные
                        
                    else:
                        print("      - JSON есть, но пустой. Возможно, нужен POST или другие заголовки.")
                        
                except json.JSONDecodeError:
                    print("      - Ответ не в формате JSON. Возможно, это HTML.")
                    
            else:
                print(f"   ❌ Ошибка: Статус {response.status_code}")

        except requests.exceptions.RequestException as e:
            print(f"   💥 Ошибка сети: {e}")
        
        # Пауза между запросами
        time.sleep(random.uniform(1, 3))
        
    print("\n✅ Поиск API завершен. Проверь результаты.")

if __name__ == "__main__":
    find_freelancer_api_data()