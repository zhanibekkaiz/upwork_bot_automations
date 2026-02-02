import asyncio
import json
import random
import re
from playwright.async_api import async_playwright

# Входной файл (результат первого сбора)
INPUT_FILE = "designers_pt_result.json" 
# Выходной файл (полное досье)
OUTPUT_FILE = "designers_pt_full_dossier.json"

async def get_text_or_na(element):
    if element:
        txt = await element.inner_text()
        return txt.strip()
    return "N/A"

async def scrape_profile(page, url):
    print(f"[*] Переход: {url}")
    try:
        # Исправляем двойные ссылки если есть
        clean_url = url.replace("https://www.workana.comhttps://", "https://")
        clean_url = clean_url.replace("https://www.workana.com/https://", "https://")
        
        await page.goto(clean_url, timeout=60000, wait_until="domcontentloaded")
        await asyncio.sleep(random.uniform(2, 4)) # Имитация чтения

        # 1. ФОТО (Ищем картинку профиля)
        # Обычно это img с классом profile-photo или внутри div.profile-photo
        photo_url = "N/A"
        photo_el = await page.query_selector(".profile-photo img, img.profile-photo")
        if photo_el:
            photo_url = await photo_el.get_attribute("src")

        # 2. ОПИСАНИЕ (Обо мне)
        # Часто скрыто кнопкой "View more"
        try:
            more_btn = await page.query_selector("a.js-view-more-about, .expander-read-more")
            if more_btn and await more_btn.is_visible():
                await more_btn.click()
                await asyncio.sleep(0.5)
        except:
            pass

        about_text = "N/A"
        # Пробуем разные варианты селекторов для описания
        about_el = await page.query_selector("#profile-about .expander-content") or \
                   await page.query_selector("#profile-about") or \
                   await page.query_selector(".profile-description")
        
        if about_el:
            about_text = await about_el.inner_text()

        # 3. СТАТИСТИКА (Умный поиск по тексту)
        # Мы забираем ВЕСЬ текст блока статистики и ищем цифры регулярками
        stats_text = ""
        stats_container = await page.query_selector(".worker-details") or await page.query_selector(".w-worker-stats")
        if stats_container:
            stats_text = await stats_container.inner_text()
        
        # Парсинг цифр из текста с помощью Regex (ищем число перед ключевым словом)
        def find_stat(text_block, keywords):
            # Ищем паттерн: Число (возможны точки/запятые) + пробелы + Ключевое слово
            # Или Ключевое слово + : + Число
            for line in text_block.split('\n'):
                line = line.lower()
                if any(k in line for k in keywords):
                    # Пытаемся найти числа
                    nums = re.findall(r'\d+', line)
                    if nums:
                        return nums[0]
            return "0"

        completed = find_stat(stats_text, ["projetos realizados", "completed projects", "proyectos realizados"])
        hours = find_stat(stats_text, ["horas trabalhadas", "hours worked", "horas trabajadas"])
        
        # 4. ОТЗЫВЫ (Рейтинг)
        stars = "0"
        stars_el = await page.query_selector(".stars-rating span")
        if stars_el:
            stars = await stars_el.get_attribute("title") # "4.97 de 5.00"

        return {
            "full_name": "N/A", # Фамилию будем искать позже через Google
            "photo_url": photo_url,
            "about_me": about_text.strip(),
            "stats": {
                "completed_projects": completed,
                "hours_worked": hours,
                "rating_details": stars
            },
            "profile_url": clean_url
        }

    except Exception as e:
        print(f"[-] Ошибка: {e}")
        return None

async def main():
    # Загружаем список
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            candidates = json.load(f)
    except FileNotFoundError:
        print(f"Файл {INPUT_FILE} не найден. Положите его рядом со скриптом.")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1366, "height": 768})
        page = await context.new_page()

        results = []
        
        print(f"[*] Начинаем сбор досье на {len(candidates)} кандидатов...")

        for i, cand in enumerate(candidates):
            # Берем ссылку (поддержка старого и нового формата JSON)
            link = cand.get('profile_url') or cand.get('link')
            if not link:
                continue

            print(f"\n--- [{i+1}/{len(candidates)}] {cand.get('name', 'Unknown')} ---")
            
            data = await scrape_profile(page, link)
            
            if data:
                # Объединяем базовые данные с новыми деталями
                full_profile = {**cand, **data}
                results.append(full_profile)
                print(f"    [+] Проектов: {data['stats']['completed_projects']} | Рейтинг: {data['stats']['rating_details']}")
                print(f"    [+] Описание: {data['about_me'][:50]}...")
            
            # Промежуточное сохранение
            if i % 3 == 0:
                with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
                    json.dump(results, f, ensure_ascii=False, indent=2)

        await browser.close()

    # Финал
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[ГОТОВО] Полные данные сохранены в {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(main())