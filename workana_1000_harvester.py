import asyncio
import json
import csv
import re
from collections import Counter
from playwright.async_api import async_playwright

# Языки для сканирования: Испанский, Португальский, Английский
LANGUAGES = ['es', 'pt', 'en']

async def harvest_native_market():
    print("🚀 ЗАПУСК ПОЛНОГО СКАНИРОВАНИЯ (ES + PT + EN)...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        # Прогрев сессии
        await page.goto("https://www.workana.com/jobs", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        
        all_jobs = []

        for lang in LANGUAGES:
            print(f"\n🌍 Сканирую рынок: {lang.upper()}...")
            
            # Берем первые 10 страниц каждого языка (этого хватит для оценки скорости)
            for i in range(1, 11):
                print(f"   📄 Страница {i}...", end="\r")
                
                # API запрос с параметром языка
                api_url = f"/jobs?language={lang}&page={i}"
                
                try:
                    js_code = f"""
                        fetch("{api_url}", {{
                            "headers": {{ "X-Requested-With": "XMLHttpRequest" }}
                        }}).then(res => res.json())
                    """
                    data = await page.evaluate(js_code)
                    
                    jobs = data.get('results', {}).get('results', [])
                    if not jobs:
                        print(f"\n      🛑 Заказы кончились на стр. {i}")
                        break
                    
                    # Добавляем метку языка для аналитики
                    for job in jobs:
                        job['source_lang'] = lang
                        
                    all_jobs.extend(jobs)
                    await asyncio.sleep(1.5) # Пауза
                    
                except Exception as e:
                    print(f"\n      ⚠️ Ошибка: {e}")
                    continue

        print(f"\n\n✅ Всего собрано: {len(all_jobs)} заказов.")

        # --- АНАЛИТИКА "ПУЛЬСА" ---
        # Нам важно понять, сколько заказов было "Сегодня" или "Недавно"
        # Workana пишет: "Hace X minutos" (ES), "X minutes ago" (EN), "Há X minutos" (PT)
        
        fresh_jobs = 0
        budgets = Counter()
        langs_count = Counter()

        for job in all_jobs:
            langs_count[job['source_lang']] += 1
            budgets[job.get('budget', 'N/A')] += 1
            
            posted = job.get('postedDate', '').lower()
            # Ищем маркеры свежести (минуты, часы)
            if any(x in posted for x in ['minuto', 'minute', 'hora', 'hour', 'ahora', 'now']):
                fresh_jobs += 1

        # --- СОХРАНЕНИЕ ---
        with open('workana_native_market.csv', 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['Language', 'Title', 'Budget', 'Posted', 'Bids', 'Verified', 'Link'])
            for job in all_jobs:
                writer.writerow([
                    job.get('source_lang'),
                    job.get('title_plain'),
                    job.get('budget'),
                    job.get('postedDate'),
                    job.get('totalBids'),
                    job.get('hasVerifiedPaymentMethod'),
                    f"https://www.workana.com/job/{job.get('slug')}"
                ])

        # --- ВЫВОД ---
        print("\n" + "="*40)
        print("📊 РЕАЛЬНЫЙ ОБЪЕМ РЫНКА (ЗА ПОСЛЕДНИЕ ЧАСЫ):")
        print("="*40)
        print(f"🔥 Свежих заказов ( < 24ч ): {fresh_jobs} из {len(all_jobs)}")
        print(f"   (Это заказы с пометкой 'минуты' или 'часы')")
        
        print("\n🌍 РАСПРЕДЕЛЕНИЕ ПО ЯЗЫКАМ:")
        for l, c in langs_count.most_common():
            print(f"   - {l.upper()}: {c} заказов")

        print("\n💰 БЮДЖЕТЫ (ТОП-5):")
        for b, c in budgets.most_common(5):
            print(f"   - {b}: {c}")

        print("\n📂 Данные сохранены в 'workana_native_market.csv'")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(harvest_native_market())