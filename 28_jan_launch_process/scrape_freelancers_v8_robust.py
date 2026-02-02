import asyncio
import csv
import random
import re
from playwright.async_api import async_playwright

# --- НАСТРОЙКИ ---
OUTPUT_FILE = "workana_leads_qualified_v9.csv"
TARGET_COUNT = 50
HEADLESS = False

async def get_profile_links_universal(page):
    """
    Универсальная стратегия:
    1. Находим все ссылки на /freelancer/
    2. Фильтруем те, рядом с которыми есть картинка.
    """
    return await page.evaluate("""
        () => {
            const links = new Set();
            
            // 1. Находим ВСЕ ссылки, которые выглядят как профили
            // Используем CSS селектор 'a[href*="/freelancer/"]' — он работает всегда, пока URL не меняется
            const all_links = document.querySelectorAll('a[href*="/freelancer/"]');
            
            all_links.forEach(link => {
                const href = link.href;
                
                // Базовая чистота URL
                if (href.includes('undefined') || href.includes('#') || href.includes('?')) return;

                // 2. ПРОВЕРКА НА "ЧЕЛОВЕКА": 
                // Поднимаемся вверх и ищем картинку в родительских блоках (до 3 уровней вверх)
                // Или проверяем соседние элементы
                let has_image = false;
                let container = link;
                
                // Смотрим вверх (родительские блоки)
                for(let i=0; i<4; i++) {
                    if (!container.parentElement) break;
                    container = container.parentElement;
                    if (container.querySelector('img')) {
                        has_image = true;
                        break;
                    }
                }
                
                // Дополнительная проверка: Profile ID обычно содержит дефис (имя-ID), 
                // а категории обычно без дефиса или короткие. Это эвристика.
                // Но проверка на картинку (has_image) надежнее.

                if (has_image) {
                    links.add(href);
                }
            });
            
            return Array.from(links);
        }
    """)

async def scrape_workana_v9():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        print("[*] Запуск браузера и переход на Workana...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        # --- ЭТАП 1: РУЧНАЯ НАСТРОЙКА ---
        print("\n" + "="*70)
        print("🛑 РЕЖИМ НАСТРОЙКИ (HUMAN-IN-THE-LOOP)")
        print("1. Установите фильтры (Skills, Country).")
        print("2. Подождите полной загрузки списка.")
        print("3. ВАЖНО: Убедитесь, что вы видите людей.")
        print("="*70)
        
        input("   👉 НАЖМИТЕ ENTER, когда список готов >>> ")

        # --- ЭТАП 2: УМНОЕ ОЖИДАНИЕ (ОБНОВЛЕНО) ---
        print("\n⏳ Анализирую структуру страницы...")
        
        # Мы не ждем конкретный класс картинки. Ждем ЛЮБУЮ ссылку на фрилансера.
        try:
            await page.wait_for_selector("a[href*='/freelancer/']", state="attached", timeout=15000)
            print("✅ Ссылки на профили обнаружены.")
        except:
            print("⚠️ Ссылки не найдены. Проверьте, не заблокирован ли сайт.")
        
        # Пауза для визуальной уверенности
        await asyncio.sleep(2)

        profile_links = []
        page_num = 1

        # --- ЭТАП 3: СБОР ССЫЛОК ---
        while len(profile_links) < TARGET_COUNT:
            print(f"\n📄 Страница {page_num}. Сканирую...")
            
            # Используем новую универсальную функцию
            current_batch = await get_profile_links_universal(page)
            
            print(f"   🔍 Найдено ссылок на этой странице: {len(current_batch)}")
            
            if len(current_batch) == 0:
                # ДИАГНОСТИКА: Если ничего не нашли, выведем HTML первой карточки для отладки
                debug_html = await page.evaluate("""() => {
                    const card = document.querySelector('.worker-item, div[class*="worker"], div[class*="card"]');
                    return card ? card.outerHTML.substring(0, 500) : "Контейнер карточки не найден";
                }""")
                print(f"   [DEBUG] Фрагмент HTML карточки: {debug_html}")
                print("   ❌ Не удается извлечь ссылки. Возможно, верстка изменилась или требуется скролл.")
                # Попробуем проскроллить на случай ленивой загрузки
                await page.mouse.wheel(0, 500)
                await asyncio.sleep(2)
                # Повторная попытка
                current_batch = await get_profile_links_universal(page)

            new_links_count = 0
            for link in current_batch:
                if link not in profile_links:
                    profile_links.append(link)
                    new_links_count += 1
                    print(f"   🎯 [{len(profile_links)}/{TARGET_COUNT}] {link}")
                    if len(profile_links) >= TARGET_COUNT:
                        break
            
            if len(profile_links) >= TARGET_COUNT:
                break

            if new_links_count == 0:
                print("   ⚠️ Новых ссылок нет. Возможно, это конец списка.")
                # break # Раскомментируйте, если хотите остановиться здесь

            # --- ПАГИНАЦИЯ ---
            print("   ➡️ Пагинация...")
            try:
                # Универсальный поиск кнопки Next
                next_btn = await page.query_selector("a.pagination-next:not(.disabled), a[rel='next']:not(.disabled)")
                
                if not next_btn:
                     # Попробовать найти по иконке или тексту (менее надежно, но как запас)
                    next_btn = await page.query_selector("xpath=//li[contains(@class, 'pagination')]/following-sibling::li//a")

                if next_btn:
                    await next_btn.click()
                    await page.wait_for_load_state("domcontentloaded", timeout=10000)
                    await asyncio.sleep(random.uniform(2, 3))
                    page_num += 1
                else:
                    print("   🏁 Кнопка Next не найдена.")
                    break
            except Exception as e:
                print(f"   [!] Ошибка пагинации: {e}")
                break

        print(f"\n✅ Сбор ссылок завершен: {len(profile_links)} шт.")

        # --- ЭТАП 4: ПАРСИНГ ДАННЫХ ---
        print(f"\n🚀 Начинаю глубокий анализ...")

        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'Skills', 'About_Me', 'Last_Online', 'Verified', 'URL']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for i, url in enumerate(profile_links):
                print(f"\n[{i+1}/{len(profile_links)}] {url}")
                try:
                    await page.goto(url, timeout=40000)
                    await asyncio.sleep(random.uniform(1.5, 2.5))

                    # Данные
                    name = await page.inner_text("h1") if await page.query_selector("h1") else "N/A"
                    
                    # Title может быть в разных местах
                    title = "N/A"
                    try: title = await page.inner_text("h2.h3, .profile-title, .title")
                    except: pass

                    country = "N/A"
                    try: country = await page.inner_text(".country-name")
                    except: pass
                    
                    rate = "N/A"
                    try: rate = await page.inner_text(".monetary-amount")
                    except: pass

                    # Статус
                    online = "Unknown"
                    try:
                        ol = await page.query_selector(".last-activity, .online-status")
                        if ol: online = await ol.inner_text()
                    except: pass
                    
                    verified = "No"
                    try:
                        if await page.query_selector(".verified-icon, .icon-verified"): verified = "Yes"
                    except: pass

                    # Скиллы
                    skills = []
                    try:
                        skills = await page.evaluate("Array.from(document.querySelectorAll('.skills a')).map(a => a.innerText)")
                    except: pass

                    # Описание
                    about = ""
                    try:
                        await page.evaluate("document.querySelectorAll('.js-view-more').forEach(b => b.click())")
                        about_el = await page.query_selector(".profile-description")
                        if about_el:
                            txt = await about_el.inner_text()
                            about = txt[:150] + "..."
                    except: pass

                    writer.writerow({
                        'Name': name.strip(),
                        'Title': title.strip(),
                        'Country': country.strip(),
                        'Hourly_Rate': rate.strip(),
                        'Skills': ", ".join(skills),
                        'About_Me': about.strip(),
                        'Last_Online': online.strip(),
                        'Verified': verified,
                        'URL': url
                    })
                    print(f"   ✅ OK: {name}")

                except Exception as e:
                    print(f"   ❌ Error: {e}")

        await browser.close()
        print(f"\n🎉 Готово! Файл: {OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(scrape_workana_v9())