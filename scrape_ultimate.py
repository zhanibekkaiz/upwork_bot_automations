import asyncio
import json
import os
import re
import aiohttp
from playwright.async_api import async_playwright

# Используем тот файл, который получился после прошлого шага
INPUT_FILE = "designers_pt_full_dossier.json" 
OUTPUT_FILE = "designers_pt_complete.json"
PHOTOS_DIR = "profile_photos"

# Создаем папку для фото
if not os.path.exists(PHOTOS_DIR):
    os.makedirs(PHOTOS_DIR)

async def download_image(session, url, filename):
    """Скачивает картинку и сохраняет на диск"""
    if not url or "http" not in url:
        return None
    try:
        async with session.get(url) as resp:
            if resp.status == 200:
                filepath = os.path.join(PHOTOS_DIR, filename)
                with open(filepath, 'wb') as f:
                    f.write(await resp.read())
                return filepath
    except Exception:
        return None
    return None

async def scrape_profile_data(page, url):
    # 1. ЛЕЧИМ ССЫЛКУ (Убираем мусор)
    # Исправляем склейку доменов
    clean_url = url.replace("https://www.workana.comhttps://www.workana.com", "https://www.workana.com")
    clean_url = clean_url.replace("https://www.workana.comhttps://", "https://")
    
    print(f"[*] Обработка: {clean_url}")
    
    try:
        await page.goto(clean_url, timeout=60000, wait_until="domcontentloaded")
        await asyncio.sleep(3) # Ждем подгрузку динамики

        # Получаем весь текст страницы для надежного поиска цифр
        body_text = await page.inner_text("body")
        
        # --- 2. ПАРСИНГ СТАТИСТИКИ (Regex по всему тексту) ---
        def extract_stat(pattern, text):
            match = re.search(pattern, text, re.IGNORECASE)
            return match.group(1) if match else "0"

        # Ищем цифры рядом с ключевыми словами (работает даже если классы сменятся)
        stats = {
            "completed_projects": extract_stat(r"(\d+)\s*Projetos realizados", body_text),
            "hours_worked": extract_stat(r"(\d+)\s*Horas trabalhadas", body_text),
            "ratings_count": extract_stat(r"(\d+)\s*Avaliações", body_text)
        }
        
        # Если формат "Projetos: 50" (на всякий случай)
        if stats["completed_projects"] == "0":
             stats["completed_projects"] = extract_stat(r"Projetos realizados\s*(\d+)", body_text)

        # --- 3. ОПИСАНИЕ (Sobre Mim) ---
        about_text = "N/A"
        try:
            # Ищем блок описания (часто это .expander-content)
            about_el = await page.query_selector("div.expander-content") or \
                       await page.query_selector("#profile-about")
            
            if about_el:
                about_text = await about_el.inner_text()
                about_text = about_text.replace("Ver menos", "").replace("Ver mais", "").strip()
        except:
            pass

        # --- 4. ФОТО (Ссылка) ---
        photo_url = "N/A"
        img_el = await page.query_selector(".profile-photo img")
        if img_el:
            photo_url = await img_el.get_attribute("src")

        return {
            "clean_url": clean_url,
            "stats": stats,
            "about_me": about_text,
            "photo_url": photo_url
        }

    except Exception as e:
        print(f"[-] Ошибка загрузки: {e}")
        return None

async def main():
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            candidates = json.load(f)
    except FileNotFoundError:
        print(f"Файл {INPUT_FILE} не найден!")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        results = []
        
        # Сессия для скачивания картинок
        async with aiohttp.ClientSession() as session:
            
            for i, cand in enumerate(candidates):
                raw_link = cand.get('profile_url') or cand.get('link')
                if not raw_link: continue

                print(f"\n--- [{i+1}/{len(candidates)}] {cand.get('name')} ---")
                
                # Парсим данные
                details = await scrape_profile_data(page, raw_link)
                
                if details:
                    # Скачиваем фото физически
                    local_photo_path = "N/A"
                    if "http" in details['photo_url']:
                        # Генерируем имя файла: "Diego_B_0.jpg"
                        safe_name = "".join([c for c in cand['name'] if c.isalpha() or c.isdigit()]).rstrip()
                        filename = f"{safe_name}_{i}.jpg"
                        
                        local_photo_path = await download_image(session, details['photo_url'], filename)
                        if local_photo_path:
                            print(f"    [CAM] Фото скачано: {local_photo_path}")
                        else:
                            print(f"    [!!!] Не удалось скачать фото по ссылке: {details['photo_url']}")

                    # Обновляем данные кандидата
                    cand['profile_url'] = details['clean_url'] # Сохраняем ИСПРАВЛЕННУЮ ссылку
                    cand['stats'] = details['stats']
                    cand['about_me'] = details['about_me']
                    cand['photo_url'] = details['photo_url']
                    cand['local_photo_path'] = local_photo_path
                    
                    print(f"    [TXT] О себе: {len(details['about_me'])} символов")
                    print(f"    [STA] Проектов: {details['stats']['completed_projects']}")
                
                results.append(cand)

        await browser.close()

    # Сохраняем финальный результат
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[ГОТОВО] Все данные собраны в {OUTPUT_FILE}")
    print(f"Картинки сохранены в папку {PHOTOS_DIR}")

if __name__ == "__main__":
    asyncio.run(main())
    