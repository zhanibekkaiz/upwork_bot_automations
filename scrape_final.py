import asyncio
import json
import random
from playwright.async_api import async_playwright

# --- КОНФИГУРАЦИЯ ---
# Ссылка: Дизайнеры, Португальский язык, Сортировка по рейтингу
START_URL = "https://www.workana.com/pt/freelancers?category=design-multimedia&language=pt&sort=rating"
OUTPUT_FILE = "designers_pt_result.json"
TARGET_COUNT = 20  # Сколько профилей нужно собрать

async def scrape():
    print(f"[*] Запуск парсера. Цель: {TARGET_COUNT} профилей.")
    
    async with async_playwright() as p:
        # headless=False открывает браузер визуально. 
        # Это важно, чтобы Workana не блокировала скрипт как робота.
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        results = []
        page_num = 1
        
        while len(results) < TARGET_COUNT:
            url = f"{START_URL}&page={page_num}"
            print(f"\n--- Страница {page_num} ({url}) ---")
            
            try:
                # Переход на страницу
                await page.goto(url, timeout=60000, wait_until="domcontentloaded")
                
                # Ждем загрузки карточек (класс .worker-item взят из вашего файла scan_card_sample.html)
                await page.wait_for_selector(".worker-item", timeout=15000)
                
                # Имитация чтения (случайная пауза)
                await asyncio.sleep(random.uniform(1.5, 3.5))

            except Exception as e:
                print(f"[-] Ошибка или таймаут загрузки страницы: {e}")
                break

            # Получаем список карточек
            cards = await page.query_selector_all(".worker-item")
            print(f"    Найдено карточек: {len(cards)}")

            if not cards:
                print("[-] Карточки не найдены. Парсинг остановлен.")
                break

            for card in cards:
                if len(results) >= TARGET_COUNT:
                    break
                
                try:
                    # 1. ИМЯ (Ищем внутри .user-name)
                    # В вашем HTML: <span class="h3 user-name"> ... <a ...><span itemprop="name">Diego B.</span></a>
                    name_el = await card.query_selector(".user-name a span[itemprop='name']")
                    if not name_el:
                         # Если itemprop нет, берем текст самой ссылки
                         name_el = await card.query_selector(".user-name a")
                    
                    name = await name_el.inner_text() if name_el else "Unknown Name"

                    # 2. ССЫЛКА НА ПРОФИЛЬ
                    link_el = await card.query_selector(".user-name a")
                    href = await link_el.get_attribute("href") if link_el else ""
                    full_link = f"https://www.workana.com{href}" if href else ""

                    # 3. ЗАГОЛОВОК / ПРОФЕССИЯ
                    # В вашем HTML: <h2 class="h5"><span>Full Stack Developer</span></h2>
                    title_el = await card.query_selector("h2.h5 span") or await card.query_selector("h2.h5")
                    title = await title_el.inner_text() if title_el else "No Title"

                    # 4. ЦЕНА
                    # В вашем HTML: <span class="price">R$ 300,00</span>
                    price_el = await card.query_selector(".price")
                    price = await price_el.inner_text() if price_el else "Negotiable"

                    # 5. СТРАНА
                    # Обычно находится в .country-name, добавим проверку
                    country_el = await card.query_selector(".country-name a") or await card.query_selector(".country-name")
                    country = await country_el.inner_text() if country_el else "Unknown Country"

                    # Собираем данные в словарь
                    item = {
                        "name": name.strip(),
                        "title": title.strip(),
                        "country": country.strip(),
                        "price": price.strip().replace("\n", " "),
                        "link": full_link
                    }

                    # Простая защита от дубликатов
                    if not any(r['link'] == full_link for r in results):
                        results.append(item)
                        print(f"    [+] {len(results)}. {item['name']} | {item['price']}")
                
                except Exception as e:
                    # Если одна карточка сломана, пропускаем её, но не останавливаем скрипт
                    continue

            page_num += 1
            
        await browser.close()
        
        # Сохранение в JSON
        if results:
            with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"\n[УСПЕХ] Готово! Сохранено {len(results)} профилей в файл: {OUTPUT_FILE}")
        else:
            print("\n[ОШИБКА] Данные не собраны.")

if __name__ == "__main__":
    asyncio.run(scrape())