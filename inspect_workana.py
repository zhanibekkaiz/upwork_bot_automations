import asyncio
from playwright.async_api import async_playwright

# URL поиска: Дизайнеры, Португальский язык
TARGET_URL = "https://www.workana.com/pt/freelancers?category=design-multimedia&language=pt&sort=rating"

async def inspect():
    print("[*] Запуск разведки Workana...")
    
    async with async_playwright() as p:
        # headless=False, чтобы вы видели браузер и могли пройти капчу
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1366, "height": 768})
        page = await context.new_page()

        print(f"[*] Переход на: {TARGET_URL}")
        await page.goto(TARGET_URL, timeout=60000, wait_until="domcontentloaded")

        # Даем 5 секунд на прогрузку JS и визуальный осмотр
        print("[*] Ждем 5 секунд для рендеринга...")
        await asyncio.sleep(5)

        # 1. Делаем скриншот (проверка визуальная)
        await page.screenshot(path="scan_screenshot.png")
        print("[+] Скриншот сохранен: scan_screenshot.png")

        # 2. Сохраняем полный HTML
        full_html = await page.content()
        with open("scan_full.html", "w", encoding="utf-8") as f:
            f.write(full_html)
        print("[+] Полный HTML сохранен: scan_full.html")

        # 3. Пытаемся вырезать код одной карточки для анализа
        # Ищем по широкому селектору, который обычно не меняется
        card_selectors = [".worker-item", ".js-freelancer-item", ".card-freelancer", "div[id^='freelancer-']"]
        
        found_card = False
        for selector in card_selectors:
            element = await page.query_selector(selector)
            if element:
                html_part = await element.inner_html()
                # Оборачиваем в div для удобства чтения
                pretty_html = f"\n<div class='sample-card'>\n{html_part}\n</div>"
                
                with open("scan_card_sample.html", "w", encoding="utf-8") as f:
                    f.write(pretty_html)
                print(f"[+] Образец карточки сохранен (селектор {selector}): scan_card_sample.html")
                found_card = True
                break
        
        if not found_card:
            print("[-] ВНИМАНИЕ: Не удалось найти контейнер карточки. Придется анализировать полный scan_full.html")

        await browser.close()
        print("\n[DONE] Разведка завершена.")

if __name__ == "__main__":
    asyncio.run(inspect())