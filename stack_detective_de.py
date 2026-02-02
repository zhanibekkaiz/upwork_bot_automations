import asyncio
from playwright.async_api import async_playwright
from Wappalyzer import Wappalyzer, WebPage

# Цель: Лента проектов
TARGET = "https://www.freelance.de/Projektmarkt"

async def analyze_de():
    wappalyzer = Wappalyzer.latest()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        print(f"🕵️ Scanning: {TARGET}...")
        
        try:
            page = await browser.new_page()
            
            # Немцы могут проверять User-Agent, ставим стандартный
            await page.set_extra_http_headers({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            })

            await page.goto(TARGET, timeout=20000)
            
            content = await page.content()
            webpage = WebPage.new_from_url(TARGET)
            webpage.html = content
            
            technologies = wappalyzer.analyze(webpage)
            
            print(f"\n🏗️ Технологии Freelance.de:")
            for tech in technologies:
                print(f"   - {tech}")
                
            # Проверка на защиту
            security = [t for t in technologies if t in ["Cloudflare", "PerimeterX", "Datadome", "Imperva", "Akamai"]]
            
            print("\n🛡️ ВЕРДИКТ ПО ЗАЩИТЕ:")
            if security:
                print(f"   🔴 НАЙДЕНА ЗАЩИТА: {security}")
            else:
                print(f"   🟢 ЧИСТО. Похоже, жесткого WAF нет.")
                
        except Exception as e:
            print(f"   ❌ Ошибка доступа: {e}")

        await browser.close()

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(analyze_de())