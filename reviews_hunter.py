import asyncio
import json
import random
import time
# ИЗМЕНЕНИЕ: Пытаемся импортировать по-новому, если нет - по-старому
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

from playwright.async_api import async_playwright

# 🎯 СПИСОК ЖЕРТВ
COMPETITORS = [
    "GigRadar",
    "Lancer.app",
    "GetMany",
    "Convertix.io",
    "Vollna",
    "U Never Sleep",
    "Upwex"
]

# 🕵️ ЗАПРОСЫ
SEARCH_QUERIES = [
    'site:reddit.com "{name}" review',
    'site:reddit.com "{name}" scam',
    'site:trustpilot.com "{name}"',
    'site:producthunt.com "{name}" reviews',
    '"{name}" upwork automation review'
]

def search_links_sync(competitor_name):
    """Ищет ссылки через DuckDuckGo (Версия для библиотеки ddgs)"""
    links = []
    print(f"🔎 Ищу обсуждения про: {competitor_name}...")
    
    try:
        with DDGS() as ddgs:
            for query_template in SEARCH_QUERIES:
                query = query_template.format(name=competitor_name)
                try:
                    # В библиотеке ddgs метод .text() возвращает генератор или список
                    results = list(ddgs.text(query, max_results=3))
                    
                    if results:
                        for r in results:
                            links.append({
                                "source": "Search",
                                "title": r.get('title', ''),
                                "url": r.get('href', ''),
                                "snippet": r.get('body', '')
                            })
                    
                    # Пауза чтобы не ловить 429 ошибку
                    time.sleep(random.uniform(1.5, 3.0))
                    
                except Exception as e:
                    print(f"   ⚠️ Ошибка запроса '{query}': {e}")
                    
    except Exception as e:
        print(f"   ❌ Ошибка инициализации поиска: {e}")
    
    # Чистим дубликаты
    unique_links = {v['url']: v for v in links if v.get('url')}.values()
    print(f"   ✅ Найдено {len(unique_links)} уникальных ссылок.")
    return list(unique_links)

async def scrape_content(links):
    """Скачивает текст отзывов"""
    results_data = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Маскируемся под обычного пользователя
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        
        for item in links:
            url = item['url']
            print(f"   ⬇️ Скачиваю: {url[:60]}...")
            
            page = await context.new_page()
            try:
                await page.goto(url, timeout=20000, wait_until="domcontentloaded")
                await page.wait_for_timeout(2000) 
                
                content = ""
                if "reddit.com" in url:
                    # Для реддита специфичный селектор
                    try:
                        elements = await page.all_inner_texts("shreddit-comment")
                        if not elements: # Фолбэк для старого дизайна
                            elements = await page.all_inner_texts("div[data-test-id='comment']")
                        content = "\n---\n".join(elements)
                    except:
                        content = await page.inner_text("body")
                elif "trustpilot.com" in url:
                    elements = await page.all_inner_texts(".review-content__text")
                    content = "\n---\n".join(elements)
                else:
                    text = await page.inner_text("body")
                    content = " ".join(text.split())[:5000]
                
                # Если контент пустой, берем сниппет из поиска
                if len(content) < 50:
                    content = f"[SNIPPET ONLY] {item['snippet']}"

                results_data.append({
                    "url": url,
                    "title": item['title'],
                    "content": content[:8000]
                })
                
            except Exception as e:
                print(f"      ❌ Skip: {e}")
                results_data.append({
                    "url": url,
                    "title": item['title'],
                    "content": f"[ERROR] Snippet: {item['snippet']}"
                })
            
            finally:
                await page.close()
                
        await browser.close()
        return results_data

async def main():
    final_report = {}
    
    for competitor in COMPETITORS:
        # 1. Поиск (в отдельном потоке, так как DDGS синхронный)
        links = await asyncio.to_thread(search_links_sync, competitor)
        
        # 2. Парсинг
        if links:
            reviews = await scrape_content(links)
            final_report[competitor] = reviews
        else:
            final_report[competitor] = "No reviews found."
        
        print("------------------------------------------------")

    filename = "competitors_reviews_dump.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(final_report, f, ensure_ascii=False, indent=2)
    
    print(f"\n🎉 ГОТОВО! Файл сохранен: {filename}")

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())