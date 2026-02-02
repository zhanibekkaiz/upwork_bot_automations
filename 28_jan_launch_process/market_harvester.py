import asyncio
import json
import csv
import random
import re
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

# --- КОНФИГУРАЦИЯ ---
OUTPUT_FILE = "workana_global_market_data.csv"
LANGUAGES = ['pt', 'es', 'en'] 
PAGES_PER_LANG = 100 # Ставим 100, чтобы собрать МАКСИМУМ (3000+ заказов)

# Глобальный буфер для перехваченных данных
captured_jobs = []

async def handle_response(response):
    """Перехватчик: ловит скрытые JSON ответы от API Workana"""
    try:
        # Фильтруем ответы: нас интересуют только запросы к jobs?
        if "jobs?" in response.url and "application/json" in response.headers.get("content-type", ""):
            try:
                data = await response.json()
                
                # Workana может отдавать структуру немного по-разному
                # Вариант А: { results: { results: [...] } }
                if 'results' in data and isinstance(data['results'], dict):
                    inner = data['results'].get('results', [])
                    if inner:
                        captured_jobs.extend(inner)
                        # print(f"    [DEBUG] Поймано пакетом: {len(inner)} шт.")
                
                # Вариант Б: { results: [...] }
                elif 'results' in data and isinstance(data['results'], list):
                    captured_jobs.extend(data['results'])
                    
            except Exception as e:
                pass # Игнорируем ошибки парсинга json, чтобы не спамить в консоль
    except:
        pass

async def harvest_market():
    print(f"🚀 ЗАПУСК ХАРВЕСТЕРА. ЦЕЛЬ: ~3000 ЗАКАЗОВ...")
    print(f"📁 Файл для сохранения: {OUTPUT_FILE}")
    
    # Открываем файл на запись
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        # Заголовки CSV
        writer.writerow(['Language', 'Category', 'Title', 'Budget_Raw', 'Bids_Count', 'Skills', 'Published', 'URL'])
        
        async with async_playwright() as p:
            # headless=False безопаснее (меньше банов), но можно свернуть окно
            browser = await p.chromium.launch(headless=False) 
            context = await browser.new_context(viewport={"width": 1280, "height": 800})
            page = await context.new_page()
            
            # ВКЛЮЧАЕМ ПРОСЛУШКУ СЕТИ
            page.on("response", handle_response)

            for lang in LANGUAGES:
                print(f"\n{'='*40}")
                print(f"🌍 ЯЗЫК: {lang.upper()}")
                print(f"{'='*40}")
                
                for i in range(1, PAGES_PER_LANG + 1):
                    # Чистим буфер перед каждой новой страницей, чтобы данные не дублировались
                    captured_jobs.clear()
                    
                    url = f"https://www.workana.com/jobs?language={lang}&page={i}"
                    print(f"📄 Страница {i}/{PAGES_PER_LANG}...", end=" ")
                    
                    try:
                        # Переходим на страницу
                        await page.goto(url, timeout=45000, wait_until="domcontentloaded")
                        
                        # Ждем паузу (рандомно), чтобы:
                        # 1. API успело отдать данные
                        # 2. Workana не забанила нас за скорость
                        await asyncio.sleep(random.uniform(3.0, 5.0))
                        
                        if captured_jobs:
                            count_on_page = len(captured_jobs)
                            print(f"✅ Взято: {count_on_page} заказов.")
                            
                            for job in captured_jobs:
                                try:
                                    # 1. ЗАГОЛОВОК (Чистим от HTML тегов)
                                    title_html = job.get('title', 'N/A')
                                    title_clean = BeautifulSoup(title_html, "html.parser").get_text().strip()
                                    
                                    # 2. БЮДЖЕТ
                                    budget = job.get('budget', 'N/A')
                                    
                                    # 3. КОНКУРЕНЦИЯ (Кол-во заявок)
                                    bids_raw = str(job.get('totalBids', '0'))
                                    # Оставляем только цифры
                                    bids_count = re.sub(r'\D', '', bids_raw) or "0"
                                    
                                    # 4. НАВЫКИ (ИСПРАВЛЕННАЯ ЛОГИКА)
                                    skills_raw = job.get('skills', [])
                                    skills_final = []
                                    
                                    if isinstance(skills_raw, list):
                                        for s in skills_raw:
                                            # Если навык - это словарь {'name': 'PHP', 'id': 1}
                                            if isinstance(s, dict):
                                                skills_final.append(s.get('name', 'Unknown'))
                                            # Если навык - это просто строка "PHP"
                                            else:
                                                skills_final.append(str(s))
                                    elif isinstance(skills_raw, str):
                                        skills_final.append(skills_raw)
                                    
                                    # Собираем в строку через запятую
                                    skills_str = ", ".join(skills_final)

                                    # 5. ДАТА и ССЫЛКА
                                    date_posted = job.get('publishedDate', 'N/A')
                                    slug = job.get('slug', '')
                                    full_link = f"https://www.workana.com/job/{slug}"
                                    
                                    # 6. КАТЕГОРИЯ
                                    cat_raw = job.get('category', 'General')
                                    category = cat_raw.get('name', 'General') if isinstance(cat_raw, dict) else str(cat_raw)

                                    # ПИШЕМ В CSV
                                    writer.writerow([
                                        lang, 
                                        category, 
                                        title_clean, 
                                        budget, 
                                        bids_count, 
                                        skills_str, 
                                        date_posted, 
                                        full_link
                                    ])
                                except Exception as parse_error:
                                    # Если один заказ сломался, не рушим весь скрипт
                                    continue
                        else:
                            print("⚠️ API пусто (возможно, конец списка).")
                            
                    except Exception as nav_error:
                        print(f"\n    [x] Ошибка навигации: {nav_error}")
                        continue

            await browser.close()
            
    print(f"\n🎉 ГОТОВО! Скрипт завершен.")
    print(f"Данные сохранены в файл: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(harvest_market())