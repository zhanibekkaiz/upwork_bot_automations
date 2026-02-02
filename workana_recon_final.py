import asyncio
import re
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

# --- НАСТРОЙКИ ---
HEADLESS_MODE = True # Поставь False, если хочешь видеть, что делает браузер

async def run_recon():
    print("🚀 Запускаю Гибридную Разведку на Workana...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS_MODE, slow_mo=50)
        # Маскируемся под реального пользователя
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        try:
            # --- ЧАСТЬ 1: РАЗВЕДКА ФРИЛАНСЕРОВ (hippoandy's logic) ---
            print("\n--- 🕵️ ЭТАП 1: Сканирую каталог фрилансеров ---")
            url_freelancers = "https://www.workana.com/en/freelancers"
            print(f"   - Захожу на: {url_freelancers}")
            await page.goto(url_freelancers, timeout=30000, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000) # Ждем, пока JS подгрузит контент

            # Используем BeautifulSoup для парсинга HTML, который отдал Playwright
            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')

            # Ищем карточки фрилансеров
            freelancer_cards = soup.select('.worker-item')

            if not freelancer_cards:
                print("   ❌ Не найдено карточек фрилансеров. Вероятно, верстка изменилась.")
            else:
                print(f"   ✅ Найдено {len(freelancer_cards)} карточек на странице.")
                
                # Анализируем первую карточку на наличие контактов
                first_card = freelancer_cards[0]
                profile_link = first_card.select_one('a.worker-details-profile-link')
                profile_url = "https://www.workana.com" + profile_link['href'] if profile_link else "N/A"
                
                # Ищем внешние ссылки (самое важное!)
                external_links = first_card.select('a[href*="http"]')
                found_contacts = [link['href'] for link in external_links if 'workana.com' not in link['href']]

                print("\n   --- ВЕРДИКТ ПО АУТРИЧУ ---")
                if found_contacts:
                    print(f"   🟢 Cold Outreach: ВОЗМОЖНО! Найдены внешние ссылки: {found_contacts}")
                else:
                    print(f"   🔴 Cold Outreach: НЕВОЗМОЖНО. Workana скрывает контакты на карточках.")
                print(f"      Пример профиля: {profile_url}")

            # --- ЧАСТЬ 2: РАЗВЕДКА ЗАКАЗОВ (lpcoutinho's logic) ---
            print("\n--- 🎯 ЭТАП 2: Сканирую ленту заказов ---")
            
            # Мы уже знаем, что есть API, используем его для чистоты
            url_jobs_api = "https://www.workana.com/jobs?language=en"
            print(f"   - Запрашиваю API: {url_jobs_api}")
            
            # Используем Playwright для запроса, чтобы передать куки, если понадобятся
            # Это надежнее, чем requests
            api_response = await page.goto(url_jobs_api)
            jobs_data = await api_response.json()
            
            if jobs_data and 'results' in jobs_data and 'results' in jobs_data['results']:
                first_job = jobs_data['results']['results'][0]
                
                # Чистим HTML-теги из заголовка
                title_html = first_job.get('title', '')
                title_clean = BeautifulSoup(title_html, 'html.parser').get_text()

                print("\n   --- ВЕРДИКТ ПО МОНИТОРИНГУ ---")
                print("   ✅ API доступно и отдает данные!")
                print("\n   --- Пример первого заказа ---")
                print(f"      - Заголовок: {title_clean.strip()}")
                print(f"      - Бюджет: {first_job.get('budget', 'N/A')}")
                print(f"      - Опубликовано: {first_job.get('postedDate', 'N/A')}")
                print(f"      - Ссылка: https://www.workana.com/job/{first_job.get('slug')}")
            else:
                print("   ❌ Не удалось получить данные о заказах из API.")

        except Exception as e:
            print(f"💥 КРИТИЧЕСКАЯ ОШИБКА: {e}")
            await page.screenshot(path="error_screenshot.png")
            print("   - Сделан скриншот ошибки 'error_screenshot.png'")
            
        finally:
            await browser.close()
            print("\n🚀 Разведка завершена.")

if __name__ == "__main__":
    asyncio.run(run_recon())