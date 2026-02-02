import asyncio
import json
import re
from playwright.async_api import async_playwright

# 🎯 СПИСОК ЦЕЛЕЙ (Из твоего ресерча)
TARGETS = [
    {
        "name": "GigRadar", 
        "url": "https://gigradar.io/", 
        "pricing": "https://gigradar.io/pricing"
    },
    {
        "name": "Lancer.app", 
        "url": "https://lancer.app/", 
        "pricing": "https://lancer.app/#pricing"
    },
    {
        "name": "GetMany", 
        "url": "https://getmany.com/", 
        "pricing": "https://getmany.com/pricing"
    },
    {
        "name": "Convertix", 
        "url": "https://convertix.io/", 
        "pricing": "https://convertix.io/#pricing"
    },
    {
        "name": "Vollna", 
        "url": "https://vollna.com/", 
        "pricing": "https://vollna.com/pricing"
    },
    {
        "name": "U Never Sleep", 
        "url": "https://www.uneversleep.com/", 
        "pricing": "https://www.uneversleep.com/#pricing"
    },
    {
        "name": "Upwex", 
        "url": "https://upwex.io/", 
        "pricing": "https://upwex.io/pricing"
    }
]

# Ключевые слова для поиска технической сути
TECH_KEYWORDS = [
    "chrome extension", "browser extension", "plugin", 
    "api", "webhook", "cookie", "login with upwork", 
    "cloud", "desktop app", "safe", "ban", "compliance"
]

async def extract_clean_text(page, selector="body"):
    try:
        text = await page.inner_text(selector)
        # Убираем лишние пробелы и переносы
        return " ".join(text.split())
    except:
        return ""

async def run_scan():
    async with async_playwright() as p:
        # Запускаем браузер с подменой User-Agent (чтобы не банили как бота)
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        results = []
        print(f"🚀 Начинаем глубокое сканирование {len(TARGETS)} конкурентов...\n")

        for target in TARGETS:
            print(f"🔎 Анализирую: {target['name']}...")
            data = {
                "Name": target['name'],
                "URL": target['url'],
                "Tech_Signals": [], # Сюда положим найденные ключевики
                "Value_Proposition": "",
                "Pricing_Raw": "",
                "Features": ""
            }

            page = await context.new_page()
            
            try:
                # 1. ГЛАВНАЯ СТРАНИЦА (Суть и Техника)
                await page.goto(target['url'], timeout=30000, wait_until="domcontentloaded")
                await page.wait_for_timeout(2000) # Даем прогрузиться JS
                
                # Забираем заголовок и дескрипшн
                title = await page.title()
                
                # Скрапим весь текст для анализа
                full_text = await extract_clean_text(page, "body")
                data["Value_Proposition"] = full_text[:3000] # Берем начало, там обычно суть
                data["Features"] = full_text # Сохраняем все для AI анализа
                
                # Поиск технических маркеров (API vs Extension)
                found_tech = []
                for kw in TECH_KEYWORDS:
                    if kw in full_text.lower():
                        found_tech.append(kw)
                data["Tech_Signals"] = list(set(found_tech))

                # 2. СТРАНИЦА ЦЕН (Выручка и Тарифы)
                if target['pricing'] and target['pricing'] != target['url']:
                    try:
                        print(f"   💲 Проверяю цены...")
                        await page.goto(target['pricing'], timeout=30000, wait_until="domcontentloaded")
                        pricing_text = await extract_clean_text(page, "body")
                        data["Pricing_Raw"] = pricing_text[:5000] # Лимит символов
                    except Exception as e:
                        print(f"   ⚠️ Ошибка парсинга цен: {e}")
                        data["Pricing_Raw"] = "Could not parse pricing page"
                else:
                    # Если цены на главной
                    data["Pricing_Raw"] = "See Main Page Content"

                results.append(data)
                print(f"   ✅ Готово.")

            except Exception as e:
                print(f"   ❌ CRITICAL ERROR с {target['name']}: {e}")
            
            finally:
                await page.close()

        # Сохраняем отчет
        filename = "competitors_deep_analysis.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"\n✅ Сбор данных завершен! Файл сохранен как: {filename}")
        print("👉 Следующий шаг: Отправь этот JSON в AI для построения Сравнительной Таблицы.")
        
        await browser.close()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(run_scan())