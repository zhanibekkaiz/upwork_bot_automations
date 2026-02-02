import asyncio
import csv
import random
import re
import os
from playwright.async_api import async_playwright

# --- НАСТРОЙКИ ---
OLD_FILE = "workana_leads_V17_STABLE.csv"  # Откуда берем старые ссылки
OUTPUT_FILE = "workana_leads_V18_FINAL.csv" # Куда сохраняем новые
PHOTO_DIR = "freelancer_photos_v18"
TARGET_COUNT = 500 # ЦЕЛЬ: 500 НОВЫХ профилей
HEADLESS = False

if not os.path.exists(PHOTO_DIR):
    os.makedirs(PHOTO_DIR)

def load_existing_urls(filename):
    """Загружает URL из старого файла, чтобы не парсить их снова"""
    urls = set()
    if not os.path.exists(filename):
        print(f"[!] Файл {filename} не найден. Буду парсить с нуля.")
        return urls
    
    print(f"[*] Читаю старый файл {filename} для исключения дублей...")
    try:
        with open(filename, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                if 'URL' in row and row['URL']:
                    urls.add(row['URL'])
                    count += 1
            print(f"    ✅ Загружено {count} старых профилей в черный список.")
    except Exception as e:
        print(f"    [!] Ошибка чтения старого файла: {e}")
    return urls

async def get_profile_links_universal(page):
    return await page.evaluate("""
        () => {
            const links = new Set();
            const all_links = document.querySelectorAll('a[href*="/freelancer/"]');
            all_links.forEach(link => {
                const href = link.href;
                if (href.includes('undefined') || href.includes('#') || href.includes('?')) return;
                let has_image = false;
                let container = link;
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
    if re.search(r'[?&]page=\d+', current_url):
        new_url = re.sub(r'([?&]page=)\d+', r'\g<1>' + str(page_num), current_url)
    else:
        separator = '&' if '?' in current_url else '?'
        new_url = f"{current_url}{separator}page={page_num}"
    return new_url

def clean_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

async def scrape_workana_v18():
    # 1. Загружаем базу старых ссылок
    known_urls = load_existing_urls(OLD_FILE)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        print(f"[*] Запуск V18 (Цель: {TARGET_COUNT} новых профилей)...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        print("\n" + "="*70)
        print("🛑 НАСТРОЙКА ФИЛЬТРОВ")
        print("Если хотите продолжать со старыми фильтрами - просто нажмите ENTER.")
        input("   👉 НАЖМИТЕ ENTER для старта >>> ")

        try:
            await page.wait_for_selector("a[href*='/freelancer/']", state="attached", timeout=15000)
            print("✅ Список загружен.")
        except: pass
        await asyncio.sleep(2)

        profile_links = []
        next_page_num = 2 
        
        # --- ЦИКЛ СБОРА ---
        while len(profile_links) < TARGET_COUNT:
            print(f"\n📄 Страница {next_page_num - 1}. Сканирую...")
            
            current_batch = await get_profile_links_universal(page)
            
            new_links_count = 0
            skipped_count = 0
            
            for link in current_batch:
                # ПРОВЕРКА НА ДУБЛИ (Ключевая логика V18)
                if link in known_urls:
                    skipped_count += 1
                    continue # Пропускаем, если уже есть
                
                # Проверяем, нет ли его в текущем списке (на случай дублей на странице)
                if link not in profile_links:
                    profile_links.append(link)
                    new_links_count += 1
                    print(f"   🆕 [{len(profile_links)}/{TARGET_COUNT}] {link}")
                    if len(profile_links) >= TARGET_COUNT: break
            
            if len(profile_links) >= TARGET_COUNT: break
            
            if new_links_count == 0:
                if skipped_count > 0:
                    print(f"   ⏭️ На странице только старые профили ({skipped_count} шт). Иду дальше...")
                else:
                    print("   ⚠️ Новых ссылок нет вообще. Конец каталога или ошибка.")
                    # Делаем скриншот для проверки
                    await page.screenshot(path="debug_no_links.png")
                    if next_page_num > 3: break # Если 3 страницы подряд пустые - выходим

            # ПАГИНАЦИЯ
            print(f"   ➡️ Страница {next_page_num}...")
            current_url = page.url
            next_url = build_next_url(current_url, next_page_num)
            
            try:
                await page.goto(next_url, timeout=30000)
                await page.wait_for_load_state("domcontentloaded", timeout=15000)
                await asyncio.sleep(3) 
                if page.url == current_url: break
                next_page_num += 1
            except Exception as e:
                print(f"   [!] Ошибка перехода: {e}")
                break

        print(f"\n✅ Собрано НОВЫХ профилей: {len(profile_links)}")
        print(f"🚀 Начинаю глубокий парсинг...")

        # Определяем режим записи: дописывать или создавать новый
        file_exists = os.path.isfile(OUTPUT_FILE)
        
        with open(OUTPUT_FILE, 'a' if file_exists else 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'Skills', 'Status', 'Photo_Path', 'URL']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            # Пишем заголовки только если файл новый
            if not file_exists:
                writer.writeheader()

            for i, url in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] {url}")
                try:
                    await page.goto(url, timeout=40000)
                    await asyncio.sleep(random.uniform(1.5, 2.5)) 

                    name = "N/A"
                    try:
                        await page.wait_for_selector('div[itemprop="name"]', timeout=3000)
                        name_el = await page.query_selector('div[itemprop="name"]')
                        if name_el:
                            raw_name = await name_el.inner_text()
                            name = raw_name.replace("HERO", "").replace("Level", "").strip()
                    except:
                        try: name = await page.inner_text("h1")
                        except: pass

                    title = "N/A"
                    try: title = await page.inner_text("h1")
                    except: pass

                    country = "Unknown"
                    try: country = await page.inner_text("span.country-name")
                    except: pass

                    rate = "N/A"
                    try: rate = await page.inner_text(".monetary-amount")
                    except: pass

                    status = "Unknown"
                    try:
                        body = await page.inner_text("body")
                        if "Online now" in body: status = "Online"
                        elif "hora atrás" in body or "hour ago" in body: status = "Recent"
                        elif "día atrás" in body or "day ago" in body: status = "Offline"
                    except: pass

                    skills = []
                    try:
                        skill_els = await page.query_selector_all(".skills .skill")
                        if not skill_els: skill_els = await page.query_selector_all(".skills a")
                        for el in skill_els:
                            txt = await el.inner_text()
                            if txt and "habilidades" not in txt and "skills" not in txt:
                                skills.append(txt)
                    except: pass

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
                        'Name': name, 'Title': title, 'Country': country,
                        'Hourly_Rate': rate, 'Skills': ", ".join(skills),
                        'Status': status, 'Photo_Path': photo_path, 'URL': url
                    })
                    print(f"   ✅ {name}")

                except Exception as e:
                    print(f"   ❌ Error: {e}")

        await browser.close()
        print(f"\n🎉 ГОТОВО! Новые данные добавлены в: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_workana_v18())