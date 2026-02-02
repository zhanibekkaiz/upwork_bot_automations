import asyncio
import csv
import random
import re
from playwright.async_api import async_playwright

# --- НАСТРОЙКИ ---
OUTPUT_FILE = "freelancers_surgical_data.csv"
TARGET_COUNT = 20

async def scrape_profiles_surgical():
    async with async_playwright() as p:
        # 1. ЗАПУСК БРАУЗЕРА
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1600, "height": 900})
        page = await context.new_page()

        print("[*] Открываю Workana...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        # ---------------------------------------------------------
        # 🛑 ЗОНА РУЧНОЙ НАСТРОЙКИ
        # ---------------------------------------------------------
        print("\n" + "="*60)
        print("🚦 СКРИПТ НА ПАУЗЕ! (Режим настройки)")
        print("1. Настройте фильтры в браузере (Skills, Country и т.д.).")
        print("2. Подождите, пока список фрилансеров обновится.")
        print("3. ПРОВЕРКА: Вы должны видеть карточки людей.")
        print("="*60)
        
        input("👉 Когда список будет готов, нажмите ENTER здесь >>> ")
        
        print("\n🚀 Начинаю хирургический сбор...")

        # 2. СБОР ССЫЛОК (Хирургическая часть)
        profile_links = []
        
        # Даем момент прогрузиться
        await asyncio.sleep(2)

        while len(profile_links) < TARGET_COUNT:
            # Берем все карточки фрилансеров
            cards = await page.query_selector_all(".worker-item")
            print(f"   👀 Вижу {len(cards)} карточек на этой странице.")
            
            if not cards:
                print("   ❌ Карточки не найдены. Останавливаюсь.")
                break

            for card in cards:
                # СТРАТЕГИЯ: Внутри карточки ссылка на профиль обычно лежит внутри тега <h3>.
                # Ссылки на навыки (Skills) лежат в других блоках.
                # Мы целимся именно в h3 > a
                
                name_link = await card.query_selector("h3 a")
                
                if name_link:
                    name = await name_link.inner_text()
                    href = await name_link.get_attribute("href")
                    
                    # Workana иногда использует относительные пути
                    if not href.startswith("http"):
                        full_url = f"https://www.workana.com{href}"
                    else:
                        full_url = href
                    
                    # ДВОЙНАЯ ПРОВЕРКА: Реальный URL профиля обычно содержит имя и ID, а не просто навык
                    # Плохо: workana.com/freelancers/css
                    # Хорошо: workana.com/freelancer/diego-b-1
                    
                    # Отсекаем очевидно короткие ключевые слова, которые являются категориями
                    # Но обычно h3 > a - это БЕЗОПАСНЫЙ метод. Доверимся селектору.
                    
                    if full_url not in profile_links:
                        profile_links.append(full_url)
                        print(f"   📌 Валидный кандидат: {name.strip()} -> {full_url}")
                        
                    if len(profile_links) >= TARGET_COUNT:
                        break
            
            if len(profile_links) >= TARGET_COUNT:
                break

            # ПАГИНАЦИЯ
            print("   ➡️ Иду на следующую страницу...")
            try:
                # Пробуем найти кнопку "Next"
                # Обычно у нее специфический класс или атрибут rel
                next_btn = await page.query_selector("ul.pagination li.active + li a")
                if not next_btn:
                    next_btn = await page.query_selector("a[rel='next']")
                
                if next_btn:
                    await next_btn.click()
                    await asyncio.sleep(5) # Ждем загрузки
                else:
                    print("   🏁 Кнопка 'Next' не найдена.")
                    break
            except Exception as e:
                print(f"   [!] Ошибка пагинации: {e}")
                break

        print(f"\n✅ Собрано {len(profile_links)} ссылок. Начинаю глубокий анализ...")

        # 3. ГЛУБОКИЙ ПАРСИНГ (Заходим в каждый профиль)
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'About_Me', 'Work_History', 'Skills', 'Profile_URL']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for i, link in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] Парсинг: {link}")
                
                try:
                    await page.goto(link, timeout=60000, wait_until="domcontentloaded")
                    await asyncio.sleep(random.uniform(2, 4))

                    # -- СБОР ДЕТАЛЕЙ --
                    
                    # Имя (h1)
                    name = "N/A"
                    try:
                        name = await page.inner_text("h1")
                    except: pass

                    # Роль/Заголовок
                    title = "N/A"
                    try:
                        title = await page.inner_text("h2.h3") # Стандартный класс заголовка Workana
                    except:
                        try: title = await page.inner_text(".profile-title")
                        except: pass

                    # Страна
                    country = "N/A"
                    try:
                        country = await page.inner_text(".country-name")
                    except: pass

                    # Почасовая ставка
                    rate = "N/A"
                    try:
                        rate = await page.inner_text(".monetary-amount")
                    except: pass

                    # РАСКРЫВАЕМ "Обо мне"
                    about_text = ""
                    try:
                        # Принудительно кликаем все кнопки "View more" через JS
                        await page.evaluate("""
                            document.querySelectorAll('.js-view-more, .js-view-more-description, [data-toggle="collapse"]').forEach(b => b.click());
                        """)
                        await asyncio.sleep(1)
                        
                        # Забираем текст
                        about_el = await page.query_selector(".profile-description")
                        if about_el:
                            about_text = await about_el.inner_text()
                    except: pass

                    # РАСКРЫВАЕМ "История работы"
                    history_text = ""
                    try:
                        hist_el = await page.query_selector("#employment-history")
                        if hist_el:
                            history_text = await hist_el.inner_text()
                            history_text = re.sub(r'\n+', ' | ', history_text)
                    except: pass

                    # Навыки
                    skills = []
                    try:
                        skills = await page.evaluate("""
                            Array.from(document.querySelectorAll('.skills a')).map(a => a.innerText)
                        """)
                    except: pass

                    print(f"   👤 Сохранен: {name} ({country})")

                    writer.writerow({
                        'Name': name.strip(),
                        'Title': title.strip(),
                        'Country': country.strip(),
                        'Hourly_Rate': rate.strip(),
                        'About_Me': about_text.strip(),
                        'Work_History': history_text.strip(),
                        'Skills': ", ".join(skills),
                        'Profile_URL': link
                    })

                except Exception as e:
                    print(f"   [!] Ошибка в профиле: {e}")
                    continue

        await browser.close()
        print(f"\n🎉 ГОТОВО! Данные сохранены в: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_profiles_surgical())