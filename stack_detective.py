import asyncio
from playwright.async_api import async_playwright
from Wappalyzer import Wappalyzer, WebPage

TARGETS = [
    "https://www.airtasker.com/tasks/",
    "https://www.workana.com/jobs",
    "https://www.uship.com/find/"
]

async def analyze_stack():
    wappalyzer = Wappalyzer.latest()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        
        for url in TARGETS:
            print(f"🕵️ Scanning: {url}...")
            try:
                page = await browser.new_page()
                await page.goto(url, timeout=20000)
                
                # Wappalyzer требует HTML и заголовки для анализа
                content = await page.content()
                
                # Создаем объект WebPage для анализа
                webpage = WebPage.new_from_url(url)
                # В ручную скармливаем контент (хак, чтобы не делать двойной запрос)
                webpage.html = content
                
                warnings = wappalyzer.analyze(webpage)
                
                print(f"   🏗️ Технологии:")
                for tech in warnings:
                    print(f"      - {tech}")
                    
                # Отдельно ищем маркеры защиты
                security_techs = [t for t in warnings if t in ["Cloudflare", "PerimeterX", "Datadome", "Imperva", "Akamai"]]
                
                if security_techs:
                    print(f"   🛡️ ЗАЩИТА ОБНАРУЖЕНА: {security_techs}")
                else:
                    print(f"   🟢 Явной защиты WAF не видно (но проверь Cloudflare вручную).")
                
                print("-" * 40)
                await page.close()
                
            except Exception as e:
                print(f"   ❌ Ошибка: {e}")

        await browser.close()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(analyze_stack())