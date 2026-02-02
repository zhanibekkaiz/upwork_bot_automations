import asyncio
import csv
import random
import re
import os
from playwright.async_api import async_playwright

# --- ПУТИ К МАСТЕР-ФАЙЛУ (ЭТАП 1) ---
BASE_DIR = "E-commerce & Shopify Experts"
MASTER_CSV = os.path.join(BASE_DIR, "master_leads.csv")
PHOTO_DIR = os.path.join(BASE_DIR, "photos")

# --- НАСТРОЙКИ ---
TARGET_COUNT = 100  # Сколько НОВЫХ фрилансеров добыть сейчас
HEADLESS = False

def load_master_urls(filename):
    """Читает мастер-файл и возвращает список URL для проверки дублей"""
    urls = set()
    if not os.path.exists(filename):
        print(f"[!] Мастер-файл {filename} не найден. Начинаю с чистого листа.")
        return urls
    
    print(f"[*] Загружаю список существующих профилей из {MASTER_CSV}...")
    try:
        with open(filename, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                if 'URL' in row and row['URL']:
                    urls.add(row['URL'])
                    count += 1
            print(f"    ✅ В базе {count} профилей. Буду искать НОВЫХ.")
    except Exception as e:
        print(f"    [!] Ошибка чтения: {e}")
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

async def scrape_workana_v19():
    # Проверка наличия папок
    if not os.path.exists(PHOTO_DIR):
        print(f"[!] Папка {PHOTO_DIR} не найдена. Сначала запустите Этап 1.")
        return

    # Загрузка черного списка
    known_urls = load_master_urls(MASTER_CSV)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        print(f"[*] Запуск V19 MASTER MODE (Добавляем {TARGET_COUNT} новых)...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        print("\n" + "="*70)
        print("🛑 ЭТАП НАСТРОЙКИ ФИЛЬТРОВ")
        print("Текущие фильтры сохранены из прошлого раза.")
        print("СМЕНИТЕ СТРАНУ или НАВЫКИ, чтобы найти НОВЫХ людей.")
        print("="*70)
        input("   👉 НАЖМИТЕ ENTER когда фильтры установлены >>> ")

        try:
            await page.wait_for_selector("a[href*='/freelancer/']", state="attached", timeout=15000)
            print("✅ Список готов.")
        except: pass
        await asyncio.sleep(2)

        profile_links = []
        next_page_num = 2 
        
        # --- СБОР ---
        while len(profile_links) < TARGET_COUNT:
            print(f"\n📄 Страница {next_page_num - 1}. Сканирую...")
            current_batch = await get_profile_links_universal(page)
            
            new_links_count = 0
            skipped_count = 0
            
            for link in current_batch:
                if link in known_urls:
                    skipped_count += 1
                    continue
                
                if link not in profile_links:
                    profile_links.append(link)
                    new_links_count += 1
                    print(f"   🆕 [{len(profile_links)}/{TARGET_COUNT}] {link}")
                    if len(profile_links) >= TARGET_COUNT: break
            
            if len(profile_links) >= TARGET_COUNT: break
            
            if new_links_count == 0:
                print(f"   ⏭️ На странице только старые ({skipped_count} шт). Ищу дальше...")
                if skipped_count == 0:
                    print("   ⚠️ Список пуст или конец каталога.")
                    break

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
                print(f"   [!] Ошибка: {e}")
                break

        print(f"\n✅ Собрано НОВЫХ: {len(profile_links)}")
        print(f"\n🚀 Парсинг и добавление в Мастер-файл...")

        # Открываем файл на ДОЗАПИСЬ ('a'), заголовок не пишем
        with open(MASTER_CSV, 'a', newline='', encoding='utf-8-sig') as f:
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'Skills', 'Status', 'Photo_Path', 'URL', 'Languages']
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')

            for i, url in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] {url}")
                try:
                    await page.goto(url, timeout=40000)
                    await asyncio.sleep(random.uniform(1.5, 2.5)) 

                    # 1. ДАННЫЕ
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

                    # 2. НОВЫЙ БЛОК: ЯЗЫКИ (Languages)
                    languages = ""
                    try:
                        # Ищем li внутри блока языков
                        lang_els = await page.query_selector_all("#section-languages ul li, #collapse-languages ul li")
                        if lang_els:
                            lang_list = []
                            for el in lang_els:
                                txt = await el.inner_text()
                                # txt обычно "Portuguese Native or bilingual"
                                lang_list.append(txt.replace('\n', ' ').strip())
                            languages = " | ".join(lang_list)
                    except: pass

                    # 3. ФОТО
                    photo_path = "Not downloaded"
                    try:
                        photo_el = await page.query_selector('img[itemprop="photo"]')
                        if photo_el:
                            img_src = await photo_el.get_attribute('src')
                            if img_src:
                                # Защита от перезаписи
                                safe_name = clean_filename(name if name != "N/A" else f"user_{i}")
                                filename = f"{safe_name}.jpg"
                                full_path = os.path.join(PHOTO_DIR, filename)
                                
                                # Если файл существует, добавляем суффикс
                                counter = 1
                                while os.path.exists(full_path):
                                    filename = f"{safe_name}_{counter}.jpg"
                                    full_path = os.path.join(PHOTO_DIR, filename)
                                    counter += 1

                                response = await context.request.get(img_src)
                                if response.ok:
                                    with open(full_path, 'wb') as f_img:
                                        f_img.write(await response.body())
                                    photo_path = f"photos/{filename}"
                    except: pass

                    writer.writerow({
                        'Name': name, 'Title': title, 'Country': country,
                        'Hourly_Rate': rate, 'Skills': ", ".join(skills),
                        'Status': status, 'Photo_Path': photo_path, 
                        'URL': url, 'Languages': languages
                    })
                    print(f"   ✅ {name} | Lang: {languages[:20]}...")

                except Exception as e:
                    print(f"   ❌ Error: {e}")

        await browser.close()
        print(f"\n🎉 ГОТОВО! Новые профили добавлены в {MASTER_CSV}")

if __name__ == "__main__":
    asyncio.run(scrape_workana_v19())