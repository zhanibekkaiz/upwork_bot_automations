import asyncio
import json
import random
import time
# Пробуем импорт для разных версий библиотеки
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

# 🎯 НОВЫЕ ЦЕЛИ (Alternative Markets)
PLATFORMS = [
    "Freelancer.com",
    "Fiverr",
    "Guru.com",
    "PeoplePerHour",
    "Workana",
    "Malt"
]

# 🕵️ ЧТО ИЩЕМ (Признаки конкурентов)
QUERIES_TEMPLATE = [
    '"{platform}" auto bidder',
    '"{platform}" automation bot',
    '"{platform}" chrome extension',
    'site:chrome.google.com "{platform}"', # Ищем в магазине расширений
    'site:github.com "{platform}" bot'      # Ищем опенсорс решения
]

def search_market_tools(platform_name):
    """Ищет инструменты для конкретной биржи"""
    links = []
    print(f"🌍 Разведка сектора: {platform_name}...")
    
    try:
        with DDGS() as ddgs:
            for template in QUERIES_TEMPLATE:
                query = template.format(platform=platform_name)
                try:
                    # Ищем топ-3 результата
                    results = list(ddgs.text(query, max_results=3))
                    
                    for r in results:
                        links.append({
                            "platform": platform_name,
                            "query": query,
                            "title": r.get('title', ''),
                            "url": r.get('href', ''),
                            "snippet": r.get('body', '')
                        })
                    time.sleep(random.uniform(1.0, 2.0))
                except Exception as e:
                    print(f"   ⚠️ Ошибка: {e}")
                    
    except Exception as e:
        print(f"   ❌ Init Error: {e}")
    
    return links

async def main():
    market_report = []
    
    # Запускаем поиск (синхронно, так как библиотека капризная)
    for platform in PLATFORMS:
        findings = await asyncio.to_thread(search_market_tools, platform)
        market_report.extend(findings)
        print("------------------------------------------------")

    # Сохраняем отчет
    filename = "alternative_markets_recon.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(market_report, f, ensure_ascii=False, indent=2)
    
    print(f"\n🚀 ОТЧЕТ ГОТОВ: {filename}")
    print("Отправь этот файл в AI, чтобы узнать, где 'Голубой Океан'.")

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())