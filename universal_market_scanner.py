import asyncio
import json
import random
import time
import os
# Импорт с фоллбэком для версий
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

# 🎯 КАТЕГОРИИ ПОИСКА (Где работает модель "Feed + Bid")
SEARCH_MATRICES = {
    "1. Freelance & Agency (Classic)": [
        "best Upwork alternatives for agencies 2025",
        "marketplaces like Toptal but for bidding",
        "sites like PeoplePerHour with API",
        "freelance platforms with buyer requests",
        "European freelance marketplaces list"
    ],
    "2. Local Services (High Ticket)": [
        "sites like Thumbtack for professionals",
        "Bark.com competitors lead generation",
        "platforms like TaskRabbit for business services",
        "lead generation marketplaces for web designers",
        "Angi vs Thumbtack for contractors"
    ],
    "3. B2B & RFQ (Wholesale/Sourcing)": [
        "Alibaba RFQ automation tools",
        "B2B marketplaces with request for quote",
        "Thomasnet alternatives for sourcing",
        "freight bidding marketplaces",
        "GlobalSources RFQ bot"
    ],
    "4. Creator & UGC Economy": [
        "platforms like JoinBrands for creators",
        "UGC marketplaces for video creators",
        "influencer marketing platforms with open jobs",
        "Fiverr alternatives for content creators"
    ]
}

# Доп. проверка: Ищем, есть ли уже боты для найденных тем
BOT_CHECK_TEMPLATE = '"{platform}" auto bidder bot'

async def scan_markets():
    market_intel = {}
    
    print("🚀 ЗАПУСК УНИВЕРСАЛЬНОГО СКАНЕРА НИШ...\n")
    
    with DDGS() as ddgs:
        for category, queries in SEARCH_MATRICES.items():
            print(f"📂 Категория: {category}")
            market_intel[category] = []
            
            for q in queries:
                print(f"   🔎 Запрос: {q}...")
                try:
                    # 1. Ищем платформы
                    results = list(ddgs.text(q, max_results=4))
                    
                    for r in results:
                        # Сохраняем найденное
                        market_intel[category].append({
                            "type": "Platform Discovery",
                            "query": q,
                            "title": r.get('title'),
                            "url": r.get('href'),
                            "snippet": r.get('body')
                        })
                    
                    time.sleep(random.uniform(1.5, 3.0)) # Анти-бан пауза
                    
                except Exception as e:
                    print(f"      ⚠️ Ошибка поиска: {e}")

    # Сохраняем сырой отчет
    with open("universal_market_intel.json", "w", encoding="utf-8") as f:
        json.dump(market_intel, f, ensure_ascii=False, indent=2)
        
    print(f"\n✅ ГЛОБАЛЬНЫЙ ОТЧЕТ ГОТОВ: universal_market_intel.json")
    print("Теперь скорми этот JSON в AI, чтобы выделить ТОП-5 площадок.")

if __name__ == "__main__":
    asyncio.run(scan_markets())