import asyncio
import json
import re
from playwright.async_api import async_playwright
from collections import Counter
import os

# --- КОНФИГУРАЦИЯ ---
OUTPUT_DIR = "workana_leads"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# --- ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ---
API_URL_TEMPLATE = "https://www.workana.com/en/freelancers?page={}" # Шаблон URL для страниц профилей
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "X-Requested-With": "XMLHttpRequest" # Важно для AJAX запросов
}

async def get_workana_profiles(context, page_num):
    """Парсит страницу каталога фрилансеров"""
    url = API_URL_TEMPLATE.format(page_num)
    print(f"   🔎 Запрашиваю страницу {page_num} Workana...")
    
    try:
        response = await context.request.get(url, headers=HEADERS, timeout=20000)
        
        if response.ok:
            data = await response.json()
            return data.get('results', {}).get('results', [])
        else:
            print(f"      ❌ Ошибка: Статус {response.status_code}")
            return []
    except Exception as e:
        print(f"      ❌ Ошибка сети или парсинга: {e}")
        return []

async def analyze_profiles():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        
        all_freelancers = []
        
        print("🚀 НАЧИНАЮ ПОИСК БАЗЫ ФРИЛАНСЕРОВ WORKANA...")
        
        for page_num in range(1, 6): # Берем первые 5 страниц (это 100 профилей)
            jobs = await get_workana_profiles(context, page_num)
            if not jobs:
                print(f"   🛑 На странице {page_num} нет данных. Прерываю.")
                break
            
            all_freelancers.extend(jobs)
            print(f"   ✅ Добавлено {len(jobs)} профилей. Всего: {len(all_jobs)}.")
            await asyncio.sleep(random.uniform(1, 3)) # Пауза между запросами

        # --- СОХРАНЕНИЕ РЕЗУЛЬТАТА ---
        if all_freelancers:
            with open("workana_freelancer_database.json", "w", encoding="utf-8") as f:
                json.dump(all_freelancers, f, ensure_ascii=False, indent=2)
            print("\n✅ БАЗА СОБРАНА! Файл: workana_freelancer_database.json")
        else:
            print("\n❌ НИЧЕГО НЕ НАШЛОСЬ. Возможно, API изменился или нужна авторизация.")
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(harvest_1000_jobs())