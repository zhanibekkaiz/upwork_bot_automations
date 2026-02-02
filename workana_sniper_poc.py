import asyncio
import json
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

URL = "https://www.workana.com/en/jobs"

async def run_poc():
    print("🚀 Запускаю Proof of Concept для Workana...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        try:
            print(f"   - Захожу на {URL}")
            await page.goto(URL, timeout=30000, wait_until="domcontentloaded")
            
            # --- Логика обхода ---
            # 1. Ждем, пока появится кнопка поиска или сам инпут
            search_input_selector = 'input[name="query"]' # Гипотеза
            await page.wait_for_selector(search_input_selector, timeout=10000)
            
            # 2. Имитируем поиск (можно искать пустую строку)
            print("   - Имитирую поиск, чтобы активировать API...")
            await page.fill(search_input_selector, "python") # Ищем что-то популярное
            await page.press(search_input_selector, "Enter")
            
            # 3. Теперь ждем, когда появится нужный нам JSON в Network
            print("   - Жду ответ от API...")
            async with page.expect_response(lambda response: "jobs?language=en" in response.url and response.request.method == "GET") as response_info:
                # Ждем не более 15 секунд
                response = await asyncio.wait_for(response_info.value, timeout=15)
                
                if response.status == 200:
                    print("   ✅ УСПЕХ! Мы перехватили JSON после поиска!")
                    jobs_data = await response.json()
                    
                    # Сохраняем для анализа
                    with open("workana_api_response_SUCCESS.json", "w", encoding="utf-8") as f:
                        json.dump(jobs_data, f, ensure_ascii=False, indent=2)
                    print("      - Ответ API сохранен в 'workana_api_response_SUCCESS.json'")
                    
                    # Выводим первый заказ
                    first_job = jobs_data.get('results', {}).get('results', [{}])[0]
                    title_html = first_job.get('title', '')
                    title_clean = BeautifulSoup(title_html, 'html.parser').get_text()
                    
                    print("\n      --- ПРИМЕР ЗАКАЗА ---")
                    print(f"      - Заголовок: {title_clean.strip()}")
                    print(f"      - Бюджет: {first_job.get('budget', 'N/A')}")
                    
                else:
                    print(f"   ❌ API ответило с ошибкой: {response.status}")
                    
        except Exception as e:
            print(f"   💥 КРИТИЧЕСКАЯ ОШИБКА: {e}")
            await page.screenshot(path="poc_error.png")
            print("      - Сделан скриншот 'poc_error.png'")
        
        finally:
            await browser.close()
            print("\n🚀 PoC завершен.")

if __name__ == "__main__":
    asyncio.run(run_poc())