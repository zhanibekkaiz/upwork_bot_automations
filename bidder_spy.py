import asyncio
import json
from playwright.async_api import async_playwright

# Возьмем 2 "горячих" заказа из твоего списка
TARGET_PROJECTS = [
    "https://www.workana.com/job/website-conversion-rate-optimization-and-bug-fixing-for-enhanced-performance", # 39 ставок
    "https://www.workana.com/job/diseno-e-implementacion-de-landing-page-en-wordpress-1" # 21 ставка
]

async def scrape_bidders(context, url):
    print(f"🕵️ Изучаю список ставок по адресу: {url}")
    page = await context.new_page()
    bidders_data = []

    try:
        # Переходим на страницу проекта
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(5000)
        
        # Находим блок со ставками (обычно это вкладка или секция внизу)
        # На Workana ставки часто подгружаются динамически
        bid_items = await page.locator(".bid-item, .bid").all() # Гипотетический селектор
        
        # Если селектор выше не сработал, попробуем вытащить все имена из текста
        content = await page.inner_text("body")
        
        # Делаем скриншот именно зоны ставок, чтобы понять, что видит "гость"
        await page.screenshot(path=f"bidders_{url.split('/')[-1]}.png")
        
        # Попытка найти ссылки на профили биддеров
        links = await page.locator('a[href*="/freelancer/"]').all()
        
        for link in links[:10]: # Проверим первые 10
            name = await link.inner_text()
            href = await link.get_attribute("href")
            bidders_data.append({"name": name, "profile_url": href})

    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
    finally:
        await page.close()
    
    return bidders_data

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Важно: пробуем зайти без куков, как обычный гость
        context = await browser.new_context(user_agent="Mozilla/5.0")
        
        all_bidders = {}
        for url in TARGET_PROJECTS:
            data = await scrape_bidders(context, url)
            all_bidders[url] = data
            
        print("\n📊 РЕЗУЛЬТАТ РАЗВЕДКИ БИДДЕРОВ:")
        print(json.dumps(all_bidders, indent=2))
        
        if not any(all_bidders.values()):
            print("\n⚠️ ВАЖНО: Список биддеров скрыт для незалогиненных пользователей.")
            print("Это значит, для сбора лидов нам нужно будет использовать аккаунт-прокладку.")
        else:
            print("\n✅ УДАЧА: Мы видим имена биддеров! Это наши лиды для LinkedIn.")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())