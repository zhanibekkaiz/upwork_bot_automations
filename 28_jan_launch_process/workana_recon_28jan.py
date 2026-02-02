import asyncio
import os
from playwright.async_api import async_playwright

OUTPUT_HTML = "source_code_dump.html"

async def run_reconnaissance():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        print("[*] Перехожу на Workana...")
        await page.goto("https://www.workana.com/freelancers", timeout=60000)

        print("🕵️‍♂️ АГЕНТ РАЗВЕДКИ ЗАПУЩЕН (ИСПРАВЛЕННАЯ ВЕРСИЯ)")
        print("="*60)
        print("1. Сайт открыт.")
        print("2. Вручную перейдите на ЛЮБОЙ профиль фрилансера.")
        print("3. Убедитесь, что страница полностью загрузилась.")
        print("="*60)
        
        input("👉 Когда вы на странице профиля, нажмите ENTER здесь >>> ")

        print("\n⚙️ Анализирую структуру страницы...")

        # 1. Сохраняем полный HTML
        html_content = await page.content()
        with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"💾 Полный HTML сохранен в файл: {OUTPUT_HTML}")

        # 2. Исправленный JS-скрипт (с защитой от ошибок)
        analysis = await page.evaluate("""
            () => {
                const results = [];

                // --- АНАЛИЗ ИМЕНИ ---
                const h1 = document.querySelector('h1');
                if (h1) {
                    results.push({ type: 'NAME (H1)', tag: h1.tagName, class: h1.className, id: h1.id, text: (h1.innerText || "").substring(0, 50) });
                } else {
                    results.push({ type: 'NAME', status: 'H1 NOT FOUND' });
                }

                // --- АНАЛИЗ ФОТО ---
                const images = Array.from(document.querySelectorAll('img'));
                let avatarCandidate = null;
                for (let img of images) {
                    // Проверяем src, чтобы избежать пустых картинок
                    if (img.src && (img.src.includes('avatar') || img.src.includes('profile') || img.closest('.avatar') || img.closest('.profile'))) {
                        avatarCandidate = img;
                        break;
                    }
                }
                if (!avatarCandidate && images.length > 0) avatarCandidate = images[0];

                if (avatarCandidate) {
                    results.push({ type: 'PHOTO', tag: 'IMG', class: avatarCandidate.className, src: avatarCandidate.src.substring(0, 60) + '...' });
                } else {
                    results.push({ type: 'PHOTO', status: 'NOT FOUND' });
                }

                // --- АНАЛИЗ СТАВКИ ---
                const rateRegex = /[$R€£]\s*\d+/;
                let rateEl = null;
                const priceSelectors = ['.price', '.rate', '.amount', '.monetary', 'h2', 'h3'];
                for (let sel of priceSelectors) {
                    const el = document.querySelector(sel);
                    if (el && rateRegex.test(el.innerText || "")) {
                        rateEl = el;
                        break;
                    }
                }
                if (rateEl) {
                    results.push({ type: 'RATE', tag: rateEl.tagName, class: rateEl.className, text: (rateEl.innerText || "").trim() });
                } else {
                    // Ищем по всем элементам, но только в div, span, p (чтобы не упасть на svg)
                    const allElements = document.querySelectorAll('div, span, p, li, td, th, h1, h2, h3, h4, h5, h6, strong, b');
                    for (let el of allElements) {
                        if (el.children.length === 0) { // Только если нет дочерних элементов (лист дерева)
                            const txt = el.innerText || "";
                            if (rateRegex.test(txt)) {
                                results.push({ type: 'RATE (DEEP SCAN)', tag: el.tagName, class: el.className, text: txt.trim() });
                                break;
                            }
                        }
                    }
                }

                // --- АНАЛИЗ СТРАНЫ ---
                const countrySelectors = ['.country', '.location', '.nationality', '.geo'];
                let countryFound = false;
                for (let sel of countrySelectors) {
                    const el = document.querySelector(sel);
                    if (el) {
                        results.push({ type: 'COUNTRY (SELECTOR)', tag: el.tagName, class: el.className, text: (el.innerText || "").trim() });
                        countryFound = true;
                        break;
                    }
                }
                if (!countryFound) {
                    const countries = ["Brazil", "Brasil", "USA", "United States", "India", "Argentina", "Mexico", "Colombia", "España", "Portugal", "Russia", "Ukraine", "Poland"];
                    const allEls = document.querySelectorAll('div, span, p, li');
                    for (let el of allEls) {
                        if (el.children.length === 0) {
                            const txt = (el.innerText || "").trim();
                            for (let c of countries) {
                                if (txt === c || txt.includes(c)) {
                                    results.push({ type: 'COUNTRY (GUESS)', tag: el.tagName, class: el.className, text: txt });
                                    countryFound = true;
                                    break;
                                }
                            }
                            if (countryFound) break;
                        }
                    }
                }
                if (!countryFound) results.push({ type: 'COUNTRY', status: 'NOT FOUND' });

                // --- АНАЛИЗ СТАТУСА ---
                const onlineSelectors = ['.online', '.status', '.last-seen', '[data-online]'];
                let statusFound = false;
                for (let sel of onlineSelectors) {
                    const el = document.querySelector(sel);
                    if (el) {
                        results.push({ type: 'STATUS', tag: el.tagName, class: el.className, text: (el.innerText || "").trim() });
                        statusFound = true;
                        break;
                    }
                }
                if (!statusFound) {
                    const allEls = document.querySelectorAll('div, span, p, li');
                    for (let el of allEls) {
                        if (el.children.length === 0) {
                            const txt = (el.innerText || "").trim();
                            if (txt.includes('Online') || txt.includes('hour ago') || txt.includes('min ago') || txt.includes('minutes ago')) {
                                results.push({ type: 'STATUS (DEEP SCAN)', tag: el.tagName, class: el.className, text: txt });
                                statusFound = true;
                                break;
                            }
                        }
                    }
                }
                if (!statusFound) results.push({ type: 'STATUS', status: 'NOT FOUND' });

                return results;
            }
        """)

        # --- ВЫВОД РЕЗУЛЬТАТОВ ---
        print("\n📋 РЕЗУЛЬТАТЫ АНАЛИЗА (DOM):")
        print("=" * 60)
        for item in analysis:
            print(f"🔍 {item.get('type')}")
            print(f"   Тег:     <{item.get('tag')}>")
            print(f"   Класс:   {item.get('class') or 'N/A'}")
            print(f"   ID:      {item.get('id') or 'N/A'}")
            
            val = item.get('text') or item.get('src') or item.get('status')
            if val and len(val) > 80: val = val[:80] + "..."
            print(f"   Значение: {val}")
            print("-" * 40)

        print("\n✅ Анализ завершен успешно.")
        print("🔧 Проверьте файл source_code_dump.html.")
        
        input("\nНажмите ENTER, чтобы закрыть браузер и выйти...")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_reconnaissance())