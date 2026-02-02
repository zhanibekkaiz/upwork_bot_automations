import asyncio
import json
import csv
import random
import re
from playwright.async_api import async_playwright

# Файлы
INPUT_FILE = "designers_pt_complete.json"
OUTPUT_CSV = "final_identities.csv"

def clean_name_for_search(name):
    """
    Diego B. -> Diego
    Lucas G. C. -> Lucas G
    JBKR W. -> JBKR
    """
    # Убираем точки
    name = name.replace(".", "")
    parts = name.split()
    
    # Если имя длинное (Lucas G C), берем всё кроме последней буквы
    if len(parts) > 1 and len(parts[-1]) == 1:
        return " ".join(parts[:-1])
    return name

async def search_google_manual(page, query):
    print(f"    🔎 Гуглим: {query}")
    
    try:
        # 1. Переходим на Google
        await page.goto("https://www.google.com")
        
        # 2. Ждем поле ввода (input или textarea)
        await page.wait_for_selector("textarea[name='q'], input[name='q']")
        
        # 3. Вводим текст
        await page.fill("textarea[name='q'], input[name='q']", query)
        await asyncio.sleep(0.5)
        await page.keyboard.press("Enter")
        
        # 4. Ждем результаты (если вылезет капча - решите её, скрипт подождет)
        await page.wait_for_selector("#search", timeout=30000)
        
        # 5. Парсим результаты (блок .g)
        results = []
        elements = await page.query_selector_all("#search .g")
        
        for el in elements[:3]: # Берем топ-3
            try:
                title_el = await el.query_selector("h3")
                link_el = await el.query_selector("a")
                
                if title_el and link_el:
                    title = await title_el.inner_text()
                    link = await link_el.get_attribute("href")
                    
                    # Ищем сниппет (текст под ссылкой)
                    snippet = ""
                    snippet_el = await el.query_selector("div[style*='-webkit-line-clamp']") or await el.query_selector("div[data-sncf]")
                    if snippet_el:
                        snippet = await snippet_el.inner_text()
                        
                    results.append({"title": title, "link": link, "snippet": snippet})
            except:
                continue
                
        return results

    except Exception as e:
        print(f"    [Ошибка поиска] {e}")
        return []

def extract_contacts(text_blob):
    """Ищет email и соцсети в тексте"""
    contacts = {"emails": [], "instagram": "No", "behance": "No"}
    
    # Email Regex
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text_blob)
    ignore = ['google.com', 'wix.com', 'workana.com']
    clean = [e for e in emails if not any(d in e for d in ignore)]
    contacts["emails"] = list(set(clean))
    
    if "instagram.com" in text_blob: contacts["instagram"] = "Yes"
    if "behance.net" in text_blob: contacts["behance"] = "Yes"
    
    return contacts

async def main():
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            candidates = json.load(f)
    except FileNotFoundError:
        print("Файл не найден. Проверьте имя файла.")
        return

    # Настройка CSV
    csv_file = open(OUTPUT_CSV, mode='w', newline='', encoding='utf-8-sig')
    fieldnames = ['Original Name', 'Found Full Name', 'Role', 'Source', 'Link', 'Emails', 'Instagram', 'Confidence', 'Workana URL']
    writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
    writer.writeheader()

    async with async_playwright() as p:
        # ВАЖНО: headless=False открывает окно. ВЫ ВИДИТЕ БРАУЗЕР.
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        print(f"[*] Запуск Google Search (Playwright) для {len(candidates)} чел...")

        for i, person in enumerate(candidates):
            orig_name = person.get('name', 'Unknown')
            role = person.get('title', '')
            country = person.get('country', 'Brasil')
            
            # Подготовка имени и роли
            search_name = clean_name_for_search(orig_name)
            # Чистим роль от эмодзи и берем первые 3 слова
            clean_role = re.sub(r"[^\w\s]", "", role)
            short_role = " ".join(clean_role.split()[:3])
            
            print(f"\n--- [{i+1}] {orig_name} ({country}) ---")

            # === СТРАТЕГИЯ 1: Ищем LinkedIn (самое точное) ===
            # Запрос: site:linkedin.com/in/ "Diego" "Full Stack" Brasil
            query_linkedin = f'site:linkedin.com/in/ "{search_name}" {short_role} {country}'
            results = await search_google_manual(page, query_linkedin)
            
            found_name = "Not Found"
            found_link = "N/A"
            found_source = "None"
            confidence = "Low"
            snippet_text = ""

            # Анализ результатов LinkedIn
            for res in results:
                # Обычно заголовок: "Diego Borges - Full Stack Developer | LinkedIn"
                if "linkedin.com/in/" in res['link']:
                    # Вытаскиваем имя до тире
                    possible_name = res['title'].split("-")[0].split("|")[0].strip()
                    
                    # Проверка: если найденное имя содержит наше исходное имя
                    # (Diego Borges содержит Diego)
                    if search_name.lower() in possible_name.lower():
                        found_name = possible_name
                        found_link = res['link']
                        found_source = "LinkedIn"
                        confidence = "High"
                        snippet_text = res['snippet']
                        break # Нашли!

            # === СТРАТЕГИЯ 2: Если LinkedIn пуст, ищем широко (Behance, Instagram) ===
            if found_name == "Not Found":
                # Запрос: Diego Full Stack Brasil linkedin instagram behance
                query_broad = f'{search_name} {short_role} {country} linkedin instagram behance'
                results_broad = await search_google_manual(page, query_broad)
                
                for res in results_broad:
                    # Ищем социальные сети в ссылках
                    if "linkedin.com" in res['link']:
                        found_source = "LinkedIn (Broad)"
                        found_link = res['link']
                        found_name = res['title'].split("-")[0].strip()
                        confidence = "Medium"
                        break
                    elif "behance.net" in res['link']:
                        found_source = "Behance"
                        found_link = res['link']
                        found_name = res['title'].split(" on Behance")[0].strip()
                        confidence = "Medium"
                        break
                    elif "instagram.com" in res['link']:
                        found_source = "Instagram"
                        found_link = res['link']
                        found_name = res['title'].split("(@")[0].strip()
                        confidence = "Medium"
                        break
            
            # Поиск контактов в тексте сниппета
            contacts = extract_contacts(snippet_text)

            print(f"    ✅ Результат: {found_name} ({confidence}) -> {found_link}")

            # Запись в CSV
            row = {
                'Original Name': orig_name,
                'Found Full Name': found_name,
                'Role': role,
                'Source': found_source,
                'Link': found_link,
                'Emails': ", ".join(contacts['emails']),
                'Instagram': contacts['instagram'],
                'Confidence': confidence,
                'Workana URL': person.get('profile_url', '')
            }
            writer.writerow(row)
            
            # Пауза, чтобы не бесить Google (4-7 секунд)
            await asyncio.sleep(random.uniform(4, 7))

        await browser.close()
        csv_file.close()
        print(f"\n[ГОТОВО] Таблица сохранена: {OUTPUT_CSV}")

if __name__ == "__main__":
    asyncio.run(main())