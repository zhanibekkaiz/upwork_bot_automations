import asyncio
import csv
import random
import re
import os
from playwright.async_api import async_playwright

# --- НАСТРОЙКИ ---
OUTPUT_FILE = "workana_leads_V17_STABLE.csv"
PHOTO_DIR = "freelancer_photos_v17"
TARGET_COUNT = 50
HEADLESS = False

if not os.path.exists(PHOTO_DIR):
    os.makedirs(PHOTO_DIR)

async def get_profile_links_universal(page):
    """Находит ссылки, проверяя наличие картинки рядом"""
    return await page.evaluate("""
        () => {
            const links = new Set();
            const all_links = document.querySelectorAll('a[href*="/freelancer/"]');
            all_links.forEach(link => {
                const href = link.href;
                if (href.includes('undefined') || href.includes('#') || href.includes('?')) return;
                
                let has_image = false;
                let container = link;
                // Проверяем 4 уровня вверх
                for(let i=0; i<4; i++) {
                    if (!container.parentElement) break;
                    container = container.parentElement;
                    if (container.querySelector('img')) { has_image = true; break; }
                }
                
                if (has_image) links.add(href);
            });
            return Array.from(links);
        }
    """)

def build_next_url(current_url, page_num):
    """Формирует URL следующей страницы"""
    if re.search(r'[?&]page=\d+', current_url):
        new_url = re.sub(r'([?&]page=)\d+', r'\g<1>' + str(page_num), current_url)
    else:
        separator = '&' if '?' in current_url else '?'
        new_url = f"{current_url}{separator}page={page_num}"
    return new_url

def clean_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

async def scrape_workana_v17():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        print("[*] Запуск V17 (STABLE NO-TEXT)...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        print("\n" + "="*70)
        print("🛑 НАСТРОЙКА")
        input("   👉 НАЖМИТЕ ENTER для старта >>> ")

        try:
            await page.wait_for_selector("a[href*='/freelancer/']", state="attached", timeout=15000)
            print("✅ Список загружен.")
        except: pass
        await asyncio.sleep(2)

        profile_links = []
        next_page_num = 2 
        
        # --- ЦИКЛ СБОРА ССЫЛОК ---
        while len(profile_links) < TARGET_COUNT:
            print(f"\n📄 Страница {next_page_num - 1}. Сканирую...")
            
            current_batch = await get_profile_links_universal(page)
            
            new_links_count = 0
            for link in current_batch:
                if link not in profile_links:
                    profile_links.append(link)
                    new_links_count += 1
                    print(f"   🎯 [{len(profile_links)}/{TARGET_COUNT}] {link}")
                    if len(profile_links) >= TARGET_COUNT: break
            
            if len(profile_links) >= TARGET_COUNT: break
            
            # Если ссылок нет, проверяем не конец ли это
            if new_links_count == 0: 
                print("   ⚠️ Новых ссылок нет. Возможно конец или ошибка пагинации.")
                # Если это не первая страница (на первой ссылки точно должны быть)
                if next_page_num > 2:
                    print("   📸 Делаю скриншот для диагностики: debug_page.png")
                    await page.screenshot(path="debug_page.png")
                    break
                else:
                    print("   ⚠️ На первой странице нет ссылок. Проверьте фильтры.")
                    break

            # ПАГИНАЦИЯ
            print(f"   ➡️ Переход на страницу {next_page_num}...")
            current_url = page.url
            next_url = build_next_url(current_url, next_page_num)
            
            try:
                await page.goto(next_url, timeout=30000)
                await page.wait_for_load_state("domcontentloaded", timeout=15000)
                # ВАЖНО: Даем время подгрузиться картинкам (Lazy Loading)
                print("   ⏳ Ожидаю прогрузку картинок...")
                await asyncio.sleep(3) 
                
                # Проверка на редирект (вдруг страницы 2 не существует)
                if page.url == current_url:
                    print("   🏁 URL не изменился. Конец каталога.")
                    break
                    
                next_page_num += 1
            except Exception as e:
                print(f"   [!] Ошибка перехода: {e}")
                break

        print(f"\n✅ Собрано профилей: {len(profile_links)}")
        print(f"\n🚀 Парсинг (Фото + Базовые данные)...")

        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            # Убрал About_Me и Work_History из заголовков
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'Skills', 'Status', 'Photo_Path', 'URL']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for i, url in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] {url}")
                try:
                    await page.goto(url, timeout=40000)
                    await asyncio.sleep(random.uniform(1.5, 2.5)) 

                    # 1. ИМЯ (С защитой и Fallback)
                    name = "N/A"
                    try:
                        # Ждем появления элемента
                        await page.wait_for_selector('div[itemprop="name"]', timeout=5000)
                        name_el = await page.query_selector('div[itemprop="name"]')
                        if name_el:
                            raw_name = await name_el.inner_text()
                            name = raw_name.replace("HERO", "").replace("Level", "").strip()
                    except:
                        # Fallback: Берем из H1, если itemprop не найден
                        try:
                            name = await page.inner_text("h1")
                        except: pass

                    # 2. ДОЛЖНОСТЬ
                    title = "N/A"
                    try:
                        title = await page.inner_text("h1")
                    except: pass

                    # 3. СТРАНА
                    country = "Unknown"
                    try:
                        country = await page.inner_text("span.country-name")
                    except: pass

                    # 4. СТАВКА
                    rate = "N/A"
                    try:
                        rate = await page.inner_text(".monetary-amount")
                    except: pass

                    # 5. СТАТУС
                    status = "Unknown"
                    try:
                        body = await page.inner_text("body")
                        if "Online now" in body: status = "Online"
                        elif "hora atrás" in body or "hour ago" in body: status = "Recent"
                        elif "día atrás" in body or "day ago" in body: status = "Offline"
                    except: pass

                    # 6. СКИЛЛЫ
                    skills = []
                    try:
                        skill_els = await page.query_selector_all(".skills .skill")
                        if not skill_els:
                            skill_els = await page.query_selector_all(".skills a")
                        for el in skill_els:
                            txt = await el.inner_text()
                            if txt and "habilidades" not in txt and "skills" not in txt:
                                skills.append(txt)
                    except: pass

                    # 7. ФОТО
                    photo_path = "Not downloaded"
                    try:
                        photo_el = await page.query_selector('img[itemprop="photo"]')
                        if photo_el:
                            img_src = await photo_el.get_attribute('src')
                            if img_src:
                                response = await context.request.get(img_src)
                                if response.ok:
                                    safe_name = clean_filename(name if name != "N/A" else f"user_{i}")
                                    filename = os.path.join(PHOTO_DIR, f"{safe_name}.jpg")
                                    with open(filename, 'wb') as f_img:
                                        f_img.write(await response.body())
                                    photo_path = filename
                    except: pass

                    writer.writerow({
                        'Name': name,
                        'Title': title,
                        'Country': country,
                        'Hourly_Rate': rate,
                        'Skills': ", ".join(skills),
                        'Status': status,
                        'Photo_Path': photo_path,
                        'URL': url
                    })
                    print(f"   ✅ {name}")

                except Exception as e:
                    print(f"   ❌ Error: {e}")

        await browser.close()
        print(f"\n🎉 ГОТОВО! Файл: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_workana_v17())