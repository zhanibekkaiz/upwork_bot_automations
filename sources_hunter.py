import asyncio
import json
import re
from urllib.parse import urlparse
from playwright.async_api import async_playwright

# 🗑️ ФИЛЬТР МУСОРА
IGNORE_DOMAINS = ["bing.com", "google.com", "microsoft.com", "ezcardinfo.com"]
IGNORE_KEYWORDS = ["game", "card", "crypto", "casino", "poker", "whist"]

async def extract_platforms(page):
    """Пытается найти названия продуктов на странице-списке"""
    # 1. Ищем заголовки (обычно названия в H2/H3 на G2/Capterra)
    titles = await page.evaluate('''() => {
        const candidates = [];
        // Capterra/G2 specific selectors
        document.querySelectorAll('h2, h3, .product-card__title, .name').forEach(el => {
            const text = el.innerText.trim();
            if (text.length > 2 && text.length < 50) {
                candidates.push(text);
            }
        });
        return candidates;
    }''')
    return list(set(titles)) # Убираем дубли

async def harvest_platforms():
    # Загружаем источники
    with open("market_data_sources.json", "r", encoding="utf-8") as f:
        sources = json.load(f)
    
    extracted_data = {}
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Маскировка под реального юзера (важно для Capterra/G2)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        print("🚜 ЗАПУСК ГЛУБОКОГО ПАРСИНГА ПЛАТФОРМ...\n")
        
        for category, items in sources.items():
            print(f"📂 Обработка категории: {category}")
            extracted_data[category] = []
            
            for item in items:
                url = item['url']
                title = item['source_name']
                
                # 1. Фильтры
                if any(bad in url for bad in IGNORE_DOMAINS): continue
                if any(bad in title.lower() for bad in IGNORE_KEYWORDS): continue
                
                print(f"   ⬇️ Читаю: {title[:40]}...")
                
                page = await context.new_page()
                try:
                    await page.goto(url, timeout=15000, wait_until="domcontentloaded")
                    await page.wait_for_timeout(2000)
                    
                    # 2. Вытаскиваем названия
                    platforms = await extract_platforms(page)
                    
                    # Чистим мусор (слишком длинные строки, общие слова)
                    clean_platforms = [
                        p for p in platforms 
                        if not re.search(r'(review|alternative|best|top|guide)', p.lower())
                    ][:20] # Берем только первые 20 (обычно это топ списка)
                    
                    if clean_platforms:
                        extracted_data[category].append({
                            "source_url": url,
                            "found_platforms": clean_platforms
                        })
                        print(f"      ✅ Найдено {len(clean_platforms)} потенциальных платформ.")
                    
                except Exception as e:
                    print(f"      ❌ Ошибка: {e}")
                finally:
                    await page.close()
                    
        await browser.close()

    # Сохраняем "Золотой список"
    with open("master_platform_list.json", "w", encoding="utf-8") as f:
        json.dump(extracted_data, f, ensure_ascii=False, indent=2)
        
    print(f"\n💎 МАСТЕР-СПИСОК ГОТОВ: master_platform_list.json")

if __name__ == "__main__":
    asyncio.run(harvest_platforms())