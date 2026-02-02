import asyncio
import json
from playwright.async_api import async_playwright

# 📋 ПОЛНЫЙ СПИСОК ИЗ ТВОЕГО ФАЙЛА
FULL_TARGETS = [
    # --- LOGISTICS ---
    {"name": "uShip", "url": "https://www.uship.com/find/", "cat": "Logistics"},
    {"name": "GetTransport", "url": "https://gettransport.com/", "cat": "Logistics"},
    {"name": "Freightos", "url": "https://www.freightos.com/", "cat": "Logistics"},
    {"name": "Flexport", "url": "https://www.flexport.com/", "cat": "Logistics"}, # Скорее всего Forwarder
    {"name": "Shipwell", "url": "https://shipwell.com/", "cat": "Logistics"},     # Скорее всего TMS
    {"name": "Echo Global", "url": "https://www.echo.com/", "cat": "Logistics"},
    {"name": "Yun Qu Na", "url": "https://www.yunjiglobal.com/", "cat": "Logistics"}, # China
    {"name": "Worldwide Logistics", "url": "https://www.worldwidelogisticsgroup.com/", "cat": "Logistics"},
    {"name": "OlymTech", "url": "http://www.olymtech.com/", "cat": "Logistics"},
    {"name": "Shippabo", "url": "https://shippabo.com/", "cat": "Logistics"},
    {"name": "MatchLog", "url": "https://www.matchlogsolutions.com/", "cat": "Logistics"},
    {"name": "Explorate", "url": "https://explorate.co/", "cat": "Logistics"},
    {"name": "Loadsmith", "url": "https://www.loadsmith.com/", "cat": "Logistics"},
    {"name": "SeaRates", "url": "https://www.searates.com/", "cat": "Logistics"},
    {"name": "FreightMango", "url": "https://www.freightmango.com/", "cat": "Logistics"},
    {"name": "Descartes MacroPoint", "url": "https://www.macropoint.com/", "cat": "Logistics"},
    {"name": "Truckstop", "url": "https://truckstop.com/", "cat": "Logistics"},
    {"name": "MyCarrierTMS", "url": "https://mycarrier.io/", "cat": "Logistics"},
    {"name": "Transvirtual", "url": "https://transvirtual.com/", "cat": "Logistics"},
    {"name": "FreightPOP", "url": "https://freightpop.com/", "cat": "Logistics"},
    {"name": "Pirate Ship", "url": "https://www.pirateship.com/", "cat": "Logistics"},
    {"name": "Freightnet", "url": "https://www.freightnet.com/", "cat": "Logistics"},
    {"name": "Freightquote", "url": "https://www.freightquote.com/", "cat": "Logistics"},
    {"name": "Freightera", "url": "https://www.freightera.com/", "cat": "Logistics"},
    {"name": "FreightCenter", "url": "https://www.freightcenter.com/", "cat": "Logistics"},

    # --- FREELANCE (LatAm/Niche) ---
    {"name": "Workana", "url": "https://www.workana.com/jobs", "cat": "Freelance"},
    {"name": "LatHire", "url": "https://lathire.com/", "cat": "Freelance"},
    {"name": "CloudDevs", "url": "https://clouddevs.com/", "cat": "Freelance"},
    {"name": "Virtual Latinos", "url": "https://www.virtuallatinos.com/", "cat": "Freelance"},
    {"name": "Torre", "url": "https://torre.ai/", "cat": "Freelance"},

    # --- HANDYMAN ---
    {"name": "Airtasker", "url": "https://www.airtasker.com/tasks/", "cat": "Handyman"},
    {"name": "Thumbtack", "url": "https://www.thumbtack.com/", "cat": "Handyman"},
    {"name": "TaskRabbit", "url": "https://www.taskrabbit.com/", "cat": "Handyman"},
    {"name": "Bark", "url": "https://www.bark.com/", "cat": "Handyman"},
    {"name": "Angi", "url": "https://www.angi.com/", "cat": "Handyman"},
    {"name": "HireAHelper", "url": "https://www.hireahelper.com/", "cat": "Handyman"}
]

async def validate_platform(context, target):
    print(f"🔍 Analyzing: {target['name']}...")
    result = target.copy()
    
    try:
        page = await context.new_page()
        # Быстрый таймаут, если сайт не грузится - скипаем
        await page.goto(target['url'], timeout=15000, wait_until="domcontentloaded")
        
        # Анализ контента
        text = (await page.inner_text("body")).lower()
        title = (await page.title()).lower()
        
        # 1. Признаки Маркетплейса (Зеленые флаги)
        marketplace_keywords = ["browse jobs", "find loads", "become a carrier", "find work", "open tasks", "bidding", "quote", "marketplace"]
        score_market = sum(1 for w in marketplace_keywords if w in text)
        
        # 2. Признаки SaaS/Корпорации (Красные флаги)
        saas_keywords = ["request a demo", "book a demo", "pricing plans", "software", "solutions for enterprise", "freight forwarding services"]
        score_saas = sum(1 for w in saas_keywords if w in text)
        
        # Вердикт
        if "login" in text and score_market > 0:
            result['type'] = "Potentially Open Marketplace"
            result['verdict'] = "✅ CHECK"
        elif score_saas > score_market:
            result['type'] = "SaaS / Corporate Service"
            result['verdict'] = "⛔ SKIP"
        else:
            result['type'] = "Unclear / Mixed"
            result['verdict'] = "⚠️ MANUAL"
            
        result['meta_title'] = title[:100]
        
    except Exception as e:
        result['type'] = "Error Accessing"
        result['verdict'] = "❌ ERROR"
        
    finally:
        await page.close()
        
    print(f"   -> {result['verdict']} ({result['type']})")
    return result

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        tasks = [validate_platform(context, t) for t in FULL_TARGETS]
        report = await asyncio.gather(*tasks)
        
        await browser.close()
        
        # Сохраняем
        with open("full_market_validation.json", "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            
        print("\n📂 Валидация завершена. Файл: full_market_validation.json")

if __name__ == "__main__":
    asyncio.run(main())