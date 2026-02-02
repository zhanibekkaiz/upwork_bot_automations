import asyncio
import json
import csv
import random
import re
from playwright.async_api import async_playwright

# --- НАСТРОЙКИ ---
OUTPUT_FILE = "freelancers_full_data.csv"
TARGET_COUNT = 20

async def scrape_deep_profiles():
    async with async_playwright() as p:
        # 1. ЗАПУСК
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1400, "height": 900})
        page = await context.new_page()

        print("[*] Открываю Workana...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        # ---------------------------------------------------------
        # 🛑 ЗОНА РУЧНОГО УПРАВЛЕНИЯ
        # ---------------------------------------------------------
        print("\n" + "="*60)
        print("🚦 СКРИПТ НА ПАУЗЕ! (Режим настройки)")
        print("1. Настройте фильтры (Skills, Country, Verified и т.д.)")
        print("2. Нажмите 'SEARCH'.")
        print("3. ВАЖНО: Убедитесь, что на экране появились люди!")
        print("="*60)
        
        input("👉 Когда настроите и увидите список людей, нажмите ENTER здесь >>> ")
        
        print("\n🚀 Начинаю сбор ссылок...")

        # 2. СБОР ССЫЛОК (Harvesting)
        profile_links = []
        
        # Даем секунду прогрузиться после вашего Enter
        await asyncio.sleep(2)

        while len(profile_links) < TARGET_COUNT:
            # Универсальный поиск карточек (ищем любые блоки с классом worker или item)
            # Ждем хоть что-то похожее на контент
            try:
                await page.wait_for_selector("div[class*='worker']", timeout=5000)
            except:
                print("⚠️ Скрипт не видит карточек фрилансеров на этой странице.")
            
            # Ищем ссылки: Берем все теги <a>, у которых в href есть '/freelancers/' 
            # и которые НЕ являются ссылками меню или футера.
            # Это самый надежный способ.
            found_links = await page.evaluate("""
                () => {
                    const links = Array.from(document.querySelectorAll('a[href^="/freelancers/"]'));
                    return links
                        .map(a => a.href)
                        .filter(href => !href.includes('?')) // Убираем ссылки с параметрами (обычно это сортировка)
                        .filter(href => href.split('/').length > 4); // Оставляем только глубокие ссылки (профили)
                }
            """)
            
            # Убираем дубликаты (set)
            unique_links_on_page = list(set(found_links))
            print(f"   👀 Вижу на странице {len(unique_links_on_page)} профилей.")

            if len(unique_links_on_page) == 0:
                print("   ❌ Никого не нашел. Возможно, фильтры слишком строгие или Workana заблокировала выдачу.")
                break

            for full_url in unique_links_on_page:
                if full_url not in profile_links:
                    profile_links.append(full_url)
                    print(f"   📌 Добавлен: {full_url}")
                    if len(profile_links) >= TARGET_COUNT:
                        break
            
            # Пагинация
            if len(profile_links) < TARGET_COUNT:
                print("   ➡️ Листаю страницу дальше...")
                try:
                    # Пробуем разные селекторы кнопки Next
                    next_btn = await page.query_selector(".pagination li.active + li a")
                    if not next_btn:
                        next_btn = await page.query_selector("a[rel='next']")
                    
                    if next_btn:
                        await next_btn.click()
                        await page.wait_for_load_state("networkidle") # Ждем пока сеть успокоится
                        await asyncio.sleep(3)
                    else:
                        print("   🏁 Кнопка 'Next' не найдена. Конец списка.")
                        break
                except Exception as e:
                    print(f"   [!] Ошибка пагинации: {e}")
                    break

        print(f"\n✅ Собрано {len(profile_links)} ссылок. Начинаю глубокий анализ...")

        # 3. ГЛУБОКИЙ ПАРСИНГ
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'About_Me', 'Work_History', 'Skills', 'Photo_URL', 'Profile_URL']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for i, link in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] Захожу к: {link}")
                
                try:
                    await page.goto(link, timeout=45000, wait_until="domcontentloaded")
                    await asyncio.sleep(random.uniform(2, 4))

                    # Данные
                    name = await page.inner_text("h1") if await page.query_selector("h1") else "N/A"
                    
                    # Ищем заголовок (обычно h2 или h3 под именем)
                    title = "N/A"
                    try:
                        title = await page.inner_text(".profile-title")
                    except:
                        # Запасной вариант
                        title_el = await page.query_selector("h2")
                        if title_el: title = await title_el.inner_text()

                    country = await page.inner_text(".country-name") if await page.query_selector(".country-name") else "N/A"
                    
                    rate = "N/A"
                    rate_el = await page.query_selector(".monetary-amount")
                    if rate_el: rate = await rate_el.inner_text()

                    photo_url = "N/A"
                    img_el = await page.query_selector("img.profile-photo") or await page.query_selector(".js-avatar")
                    if img_el: photo_url = await img_el.get_attribute("src")

                    # About Me
                    about_text = ""
                    try:
                        # Кликаем все кнопки "View more"
                        await page.evaluate("""
                            () => {
                                document.querySelectorAll('a, button').forEach(el => {
                                    if(el.innerText.toLowerCase().includes('view more') || el.innerText.toLowerCase().includes('ver má')) {
                                        el.click();
                                    }
                                });
                            }
                        """)
                        await asyncio.sleep(1)
                        
                        about_el = await page.query_selector(".profile-description")
                        if about_el: about_text = await about_el.inner_text()
                    except: pass

                    # Work History
                    history_text = ""
                    try:
                        hist_sec = await page.query_selector("#employment-history")
                        if hist_sec:
                            history_text = await hist_sec.inner_text()
                            history_text = re.sub(r'\n+', ' | ', history_text)
                    except: pass

                    # Skills
                    skills_list = []
                    skills_data = await page.evaluate("""
                        () => Array.from(document.querySelectorAll('.skills a')).map(el => el.innerText)
                    """)
                    skills_list = skills_data

                    print(f"   👤 {name} | {title[:30]}...")

                    writer.writerow({
                        'Name': name.strip(),
                        'Title': title.strip(),
                        'Country': country.strip(),
                        'Hourly_Rate': rate.strip(),
                        'About_Me': about_text.strip(),
                        'Work_History': history_text.strip(),
                        'Skills': ", ".join(skills_list),
                        'Photo_URL': photo_url,
                        'Profile_URL': link
                    })

                except Exception as e:
                    print(f"   [❌] Ошибка: {e}")
                    continue

        await browser.close()
        print(f"\n🎉 ГОТОВО! Файл сохранен: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_deep_profiles())