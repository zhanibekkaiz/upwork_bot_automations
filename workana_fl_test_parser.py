import asyncio
import json
import re
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

# --- КОНФИГУРАЦИЯ ---
TARGET_URL_TEMPLATE = "https://www.workana.com/{lang}/freelancers" # Шаблон URL с языком
LANGUAGES = ['en', 'es', 'pt'] # Проверяем основные языки
PROFILE_CARD_SELECTOR = ".worker-card" # Попробуем новый селектор для карточки
OUTPUT_DIR = "workana_profiles"
os.makedirs(OUTPUT_DIR, exist_ok=True)

async def get_text_content(page, selector):
    """Безопасно извлекает текст из элемента, возвращает None если не найден"""
    try:
        element = page.locator(selector).first
        if await element.count() > 0:
            text = await element.text_content()
            return text.strip() if text else None
    except Exception as e:
        # print(f"  - Debug: Error finding selector '{selector}': {e}")
        pass
    return None

async def scan_workana_profiles():
    print("🕵️ Сканирую профили Workana (Гибридный режим)...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        all_freelancer_data = []
        
        for lang in LANGUAGES:
            url = TARGET_URL_TEMPLATE.format(lang=lang)
            print(f"\n🔗 Язык: {lang.upper()}")
            
            try:
                print(f"   - Перехожу на: {url}")
                await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                await page.wait_for_timeout(5000) # Ждем загрузки JS
                
                cards = await page.locator(PROFILE_CARD_SELECTOR).all()
                
                if not cards:
                    print("   ❌ Карточки исполнителей не найдены. Возможно, селектор неверный или нужен логин.")
                    continue

                print(f"   ✅ Найдено {len(cards)} карточек.")
                
                for i, card in enumerate(cards[:5]): # Берем первые 5 для примера
                    try:
                        card_html = await card.inner_html()
                        soup = BeautifulSoup(card_html, 'html.parser')

                        card_info = {"platform": "Workana", "language": lang}

                        # Парсим основные данные
                        profile_link_element = soup.select_one('a[href*="/freelancer/"]')
                        profile_url = "N/A"
                        if profile_link_element:
                            href = await profile_link_element.get_attribute('href')
                            if href:
                                profile_url = "https://www.workana.com" + href if href.startswith('/') else href

                        name_element = soup.select_one('.worker-name, .name, .title')
                        name = await get_text_content(page, '.worker-name') or \
                               await get_text_content(page, '.name') or \
                               await get_text_content(page, '.title')
                        
                        title_element = soup.select_one('.job-title, .title')
                        title = await get_text_content(page, '.job-title') or await get_text_content(page, '.title')

                        rating_element = soup.select_one('.rating-value, .rating')
                        rating = await get_text_content(page, '.rating-value') or await get_text_content(page, '.rating')

                        # Собираем скиллы, если они есть
                        skills_elements = soup.select('.skills a')
                        skills = [await s.text_content() for s in skills_elements] if skills_elements else []
                        
                        # Проверяем наличие ID в URL профиля
                        has_id_in_url = bool(re.search(r'/\w{32}', profile_url))

                        if name and profile_url != "N/A":
                            card_info.update({
                                "name": name,
                                "title": title,
                                "country": soup.select_one('.country-name a') and soup.select_one('.country-name a').get_text(strip=True) or "N/A",
                                "rating": rating,
                                "profile_url": profile_url,
                                "skills": skills,
                                "has_id_in_url": has_id_in_url
                            })
                            
                            # Добавляем, только если есть полезная информация
                            if card_info["profile_url"] != "N/A" or card_info["name"] != "N/A":
                                all_freelancer_data.append(card_info)
                                print(f"   ✅ Обработано: {card_info.get('name', 'N/A')} ({card_info.get('title', 'No Title')})")
                            else:
                                print(f"   ⚪ Пропущена карточка #{i+1} (мало данных)")
                    
                    except Exception as e:
                        print(f"   ❌ Ошибка обработки карточки #{i+1} на {target['name']}: {e}")
            
            # Пауза между запросами к разным языкам
            await asyncio.sleep(random.uniform(2, 4))

        if all_freelancer_data:
            with open(os.path.join(OUTPUT_DIR, "workana_profiles_scraped.json"), "w", encoding="utf-8") as f:
                json.dump(all_freelancer_data, f, ensure_ascii=False, indent=2)
            print(f"\n✅ Парсинг профилей Workana завершен. Найдено: {len(all_freelancer_data)}.")
            print("   Проверь файл 'workana_profiles/workana_profiles.json'.")
        else:
            print("\n❌ Данные профилей не найдены. Проверь селекторы или необходимость логина.")
            
        await browser.close()

if __name__ == "__main__":
    # Убедись, что у тебя установлены библиотеки:
    # pip install playwright beautifulsoup4 python-dotenv
    # И скачан браузер для Playwright:
    # playwright install chromium
    asyncio.run(scan_profiles())