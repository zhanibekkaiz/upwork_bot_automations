import asyncio
import csv
import random
import re
from playwright.async_api import async_playwright

# --- НАСТРОЙКИ ---
OUTPUT_FILE = "freelancers_avatar_data.csv"
TARGET_COUNT = 20

async def scrape_profiles_avatar():
    async with async_playwright() as p:
        # 1. ЗАПУСК
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1600, "height": 900})
        page = await context.new_page()

        print("[*] Открываю Workana...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        # 🛑 РУЧНАЯ НАСТРОЙКА
        print("\n" + "="*60)
        print("🚦 ЖДУ ВАШИХ ДЕЙСТВИЙ!")
        print("1. Настройте фильтры.")
        print("2. Дождитесь появления списка людей.")
        print("3. ВАЖНО: Прокрутите страницу чуть вниз, чтобы подгрузились картинки.")
        print("="*60)
        
        input("👉 Когда настроите, нажмите ENTER здесь >>> ")
        
        print("\n🚀 Ищу людей по АВАТАРКАМ (Фото)...")

        # 2. СБОР ССЫЛОК (Стратегия Аватар)
        profile_links = []
        await asyncio.sleep(2)

        while len(profile_links) < TARGET_COUNT:
            # Ищем элементы с классом 'js-avatar' (стандарт Workana) или просто картинки внутри карточек
            # Это фильтрует "текстовые" ссылки меню
            
            # Скрипт исполняется в браузере:
            found_urls = await page.evaluate("""
                () => {
                    // Находим все картинки, похожие на аватары
                    const images = Array.from(document.querySelectorAll('img.profile-photo, .js-avatar, .worker-avatar img'));
                    
                    const valid_links = [];
                    
                    images.forEach(img => {
                        // Поднимаемся к родительской ссылке (или ищем ссылку рядом)
                        // Обычно структура: <a href="..."><img ...></a> ИЛИ <div class="avatar"><a href="...">...</a></div>
                        
                        // Ищем ближайший тег <a> вверх по дереву (до 5 уровней)
                        let parent = img.parentElement;
                        let link = null;
                        for(let i=0; i<5; i++) {
                            if (parent && parent.tagName === 'A') {
                                link = parent;
                                break;
                            }
                            if (parent) parent = parent.parentElement;
                        }
                        
                        // Если не нашли родителя-ссылку, ищем ссылку СОСЕДА (имя обычно рядом с фото)
                        if (!link && img.closest('.worker-item')) {
                            const card = img.closest('.worker-item');
                            link = card.querySelector('h3 a');
                        }

                        if (link && link.href) {
                            valid_links.push(link.href);
                        }
                    });
                    
                    return valid_links;
                }
            """)

            # Фильтрация Python (самая надежная)
            current_page_count = 0
            for url in found_urls:
                # 1. Убираем 'undefined' (ГЛАВНОЕ ИСПРАВЛЕНИЕ)
                if "undefined" in url: continue
                
                # 2. Ссылка должна вести на профиль
                # Workana использует /freelancer/ (ед.ч) или /freelancers/ (мн.ч) + ID
                if "/freelancer" not in url: continue
                
                # 3. Игнорируем ссылки с '?' (сортировка)
                if "?" in url: continue
                
                # 4. Проверка на дубли
                if url not in profile_links:
                    profile_links.append(url)
                    current_page_count += 1
                    print(f"   📸 Найден человек: {url}")
                    
                    if len(profile_links) >= TARGET_COUNT:
                        break
            
            print(f"   👀 На этой странице нашлось {current_page_count} валидных профилей.")
            
            if len(profile_links) >= TARGET_COUNT:
                break

            # ПАГИНАЦИЯ
            print("   ➡️ Иду дальше...")
            try:
                # Клик по Next
                next_btn = await page.query_selector("ul.pagination li.active + li a")
                if not next_btn: next_btn = await page.query_selector("a[rel='next']")
                
                if next_btn:
                    await next_btn.click()
                    await asyncio.sleep(5) # Ждем прогрузки фото
                else:
                    print("   🏁 Страницы закончились.")
                    break
            except:
                break

        print(f"\n✅ Итог: {len(profile_links)} чистых ссылок. Захожу внутрь...")

        # 3. ГЛУБОКИЙ ПАРСИНГ
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'About_Me', 'Work_History', 'Skills', 'Profile_URL']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for i, link in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] {link}")
                try:
                    await page.goto(link, timeout=60000, wait_until="domcontentloaded")
                    await asyncio.sleep(random.uniform(2, 3))

                    # Данные
                    name = await page.inner_text("h1") if await page.query_selector("h1") else "N/A"
                    title = await page.inner_text("h2.h3") if await page.query_selector("h2.h3") else "N/A"
                    country = await page.inner_text(".country-name") if await page.query_selector(".country-name") else "N/A"
                    
                    # About Me (JS Click)
                    about_text = ""
                    try:
                        await page.evaluate("document.querySelectorAll('.js-view-more').forEach(b => b.click())")
                        await asyncio.sleep(0.5)
                        about_text = await page.inner_text(".profile-description") if await page.query_selector(".profile-description") else ""
                    except: pass
                    
                    # Work History
                    history = ""
                    try:
                        history = await page.inner_text("#employment-history") if await page.query_selector("#employment-history") else ""
                        history = re.sub(r'\n+', ' | ', history)
                    except: pass
                    
                    # Skills
                    skills = await page.evaluate("Array.from(document.querySelectorAll('.skills a')).map(a => a.innerText)")

                    print(f"   👤 {name} | {title[:20]}...")
                    writer.writerow({
                        'Name': name.strip(),
                        'Title': title.strip(),
                        'Country': country.strip(),
                        'Hourly_Rate': "N/A",
                        'About_Me': about_text.strip(),
                        'Work_History': history.strip(),
                        'Skills': ", ".join(skills),
                        'Profile_URL': link
                    })
                except Exception as e:
                    print(f"   [x] Err: {e}")

        await browser.close()
        print(f"Готово! Файл: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_profiles_avatar())