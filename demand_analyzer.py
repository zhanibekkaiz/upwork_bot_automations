import asyncio
import json
from playwright.async_api import async_playwright

# Ключевые слова для поиска "жирных" B2B клиентов
KEYWORDS = ["lead generation", "appointment setter", "automation specialist", "outreach"]

async def parse_workana_global(context):
    print("\n--- 🌎 WORKANA: GLOBAL DIGITAL JOBS ---")
    page = await context.new_page()
    results = []
    
    for kw in KEYWORDS:
        # Мы используем поиск по всей базе (без привязки к региону)
        # language=en заставляет искать англоязычных заказчиков (обычно это США/Европа)
        url = f"https://www.workana.com/jobs?query={kw}&language=en"
        print(f"   🔎 Searching Workana for: {kw}")
        await page.goto(url)
        await page.wait_for_timeout(3000)
        
        try:
            content = await page.inner_text("body")
            data = json.loads(content)
            jobs = data.get('results', {}).get('results', [])
            
            for job in jobs[:10]:
                results.append({
                    "platform": "Workana",
                    "keyword": kw,
                    "title": job.get('title_plain', 'N/A'),
                    "budget": job.get('budget', 'N/A'),
                    "posted": job.get('postedDate', 'N/A'),
                    "country": job.get('country', 'Global'),
                    "description": job.get('description', '')[:300] + "..."
                })
        except:
            print(f"      ⚠️ Не удалось распарсить JSON для {kw}")
    
    await page.close()
    return results

async def parse_airtasker_remote(context):
    print("\n--- 🇦🇺/🇺🇸 AIRTASKER: REMOTE/ONLINE ONLY ---")
    page = await context.new_page()
    results = []
    
    for kw in KEYWORDS:
        # Важно: В Airtasker есть специальный тип 'online', который мы форсируем в URL
        url = f"https://www.airtasker.com/tasks/?search={kw.replace(' ', '%20')}&task_type=online"
        print(f"   🔎 Searching Airtasker (Remote) for: {kw}")
        await page.goto(url)
        await page.wait_for_timeout(5000)
        
        tasks = await page.locator('[data-ui-test="task-item"]').all()
        
        for task in tasks[:10]:
            try:
                title = await task.locator('[class*="TaskTitle"]').inner_text()
                price = await task.locator('[data-ui-test="task-price"]').inner_text()
                
                results.append({
                    "platform": "Airtasker",
                    "keyword": kw,
                    "title": title,
                    "budget": price,
                    "location": "REMOTE/ONLINE",
                    "is_remote": True
                })
            except:
                continue
                
    await page.close()
    return results

async def main():
    async with async_playwright() as p:
        # Запускаем браузер с отключенной геолокацией
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            geolocation={"latitude": 40.7128, "longitude": -74.0060}, # Притворяемся Нью-Йорком на всякий случай
            permissions=["geolocation"]
        )
        
        w_data = await parse_workana_global(context)
        a_data = await parse_airtasker_remote(context)
        
        all_data = {"workana": w_data, "airtasker": a_data}
        with open("global_remote_demand_report.json", "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
            
        print("\n✅ ГЛОБАЛЬНЫЙ ОТЧЕТ ГОТОВ: global_remote_demand_report.json")
        print(f"Всего найдено цифровых заказов: {len(w_data) + len(a_data)}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())