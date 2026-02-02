import asyncio
import json
import os
from playwright.async_api import async_playwright

# 🌍 ГЛОБАЛЬНЫЙ СПИСОК ЦЕЛЕЙ (Твой файл + Мои находки)
TARGETS = [
    # --- 🚛 LOGISTICS (Load Boards & Shipping) ---
    {"name": "uShip", "url": "https://www.uship.com/find/", "category": "Logistics"},
    {"name": "GetTransport", "url": "https://gettransport.com/", "category": "Logistics"},
    {"name": "Freightos", "url": "https://www.freightos.com/", "category": "Logistics"},
    {"name": "Shipwell", "url": "https://shipwell.com/", "category": "Logistics"},
    {"name": "Echo Global", "url": "https://www.echo.com/", "category": "Logistics"},
    {"name": "SeaRates", "url": "https://www.searates.com/freight/", "category": "Logistics"},
    {"name": "FreightMango", "url": "https://www.freightmango.com/", "category": "Logistics"},
    {"name": "Truckstop", "url": "https://truckstop.com/product/load-board/", "category": "Logistics"},
    {"name": "123Loadboard", "url": "https://www.123loadboard.com/load-board-packages/", "category": "Logistics"},
    {"name": "Freightquote", "url": "https://www.freightquote.com/", "category": "Logistics"},
    {"name": "Freightera", "url": "https://www.freightera.com/en/freight-search", "category": "Logistics"},
    {"name": "FreightCenter", "url": "https://www.freightcenter.com/freight-quote/", "category": "Logistics"},
    {"name": "Dat One", "url": "https://www.dat.com/load-board", "category": "Logistics"},

    # --- 💻 FREELANCE & AGENCIES ---
    {"name": "Workana", "url": "https://www.workana.com/jobs", "category": "Freelance"},
    {"name": "PeoplePerHour", "url": "https://www.peopleperhour.com/freelance-jobs", "category": "Freelance"},
    {"name": "Freelance.de", "url": "https://www.freelance.de/Projektmarkt", "category": "Freelance"},
    {"name": "LatHire", "url": "https://lathire.com/", "category": "Freelance"},
    {"name": "CloudDevs", "url": "https://clouddevs.com/", "category": "Freelance"},
    {"name": "Virtual Latinos", "url": "https://www.virtuallatinos.com/", "category": "Freelance"},
    {"name": "Torre", "url": "https://torre.ai/search", "category": "Freelance"},

    # --- 🔨 HANDYMAN & LOCAL SERVICES ---
    {"name": "Airtasker", "url": "https://www.airtasker.com/tasks/", "category": "Handyman"},
    {"name": "TaskRabbit", "url": "https://www.taskrabbit.com/", "category": "Handyman"},
    {"name": "Thumbtack", "url": "https://www.thumbtack.com/", "category": "Handyman"},
    {"name": "Bark", "url": "https://www.bark.com/en/us/s/", "category": "Handyman"},
    {"name": "Angi", "url": "https://www.angi.com/", "category": "Handyman"},
    {"name": "HireAHelper", "url": "https://www.hireahelper.com/", "category": "Handyman"}
]

# 🛡️ СИГНАТУРЫ ЗАЩИТЫ (Что ищем в коде страницы)
BARRIERS_KEYWORDS = {
    "Cloudflare": ["cloudflare", "ray id"],
    "PerimeterX": ["perimeterx", "human challenge"],
    "DataDome": ["datadome"],
    "Akamai": ["akamai"],
    "Imperva": ["incapsula", "imperva"],
    "Captcha": ["recaptcha", "hcaptcha", "turnstile"],
    "Login Wall": ["login to view", "sign in to see", "create account to", "member access only"]
}

async def analyze_target(context, target):
    print(f"🔎 Checking: {target['name']}...")
    result = {
        "name": target['name'],
        "category": target['category'],
        "url": target['url'],
        "status_code": 0,
        "public_feed": False,
        "detected_barriers": [],
        "notes": ""
    }

    page = await context.new_page()
    try:
        # Заходим на сайт
        response = await page.goto(target['url'], timeout=25000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000) # Даем время на рендер JS
        
        result["status_code"] = response.status
        content = (await page.content()).lower()
        text_content = await page.inner_text("body")
        text_content_lower = text_content.lower()

        # 1. Проверка барьеров
        for barrier, keywords in BARRIERS_KEYWORDS.items():
            for kw in keywords:
                if kw in content:
                    # Исключаем ложные срабатывания (например, упоминание в футере)
                    if barrier == "Cloudflare" and "ray id" not in content and "challenge" not in content:
                        continue
                    if barrier not in result["detected_barriers"]:
                        result["detected_barriers"].append(barrier)

        # 2. Проверка доступности ленты (Feed Visibility)
        # Если мы видим слова типа "Posted", "Budget", "Bids" и нет "Login Wall"
        feed_signals = ["budget", "price", "posted", "bids", "proposals", "load id", "miles", "offer"]
        signal_count = sum(1 for s in feed_signals if s in text_content_lower)
        
        # Если много сигналов и нет стены логина -> скорее всего фид открыт
        if signal_count >= 2 and "Login Wall" not in result["detected_barriers"]:
            result["public_feed"] = True
            result["notes"] = "Feed likely visible without login."
        else:
            result["notes"] = "Feed hidden or requires login/search interaction."

        # Делаем скриншот для ручного контроля
        safe_name = target['name'].replace(" ", "_").lower()
        await page.screenshot(path=f"screen_{safe_name}.png")

    except Exception as e:
        result["notes"] = f"Error: {str(e)[:100]}"
        print(f"   ❌ Error checking {target['name']}: {e}")
    finally:
        await page.close()
        
    print(f"   ✅ Done. Feed: {result['public_feed']} | Barriers: {result['detected_barriers']}")
    return result

async def main():
    async with async_playwright() as p:
        # Запускаем браузер в режиме Headless=True (быстрее), но с маскировкой
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080}
        )

        final_report = []
        
        # Обрабатываем по 3 задачи параллельно, чтобы не грузить сеть
        semaphore = asyncio.Semaphore(3)

        async def sem_task(target):
            async with semaphore:
                return await analyze_target(context, target)

        tasks = [sem_task(t) for t in TARGETS]
        final_report = await asyncio.gather(*tasks)

        await browser.close()

        # Сохраняем JSON
        with open("market_recon_full_report.json", "w", encoding="utf-8") as f:
            json.dump(final_report, f, ensure_ascii=False, indent=2)
            
        print("\n🚀 FULL RECON COMPLETED. Отчет: market_recon_full_report.json")
        print("Проверь папку на наличие скриншотов (screen_*.png)!")

if __name__ == "__main__":
    asyncio.run(main())