import asyncio
import json
import random
import time
import os
from urllib.parse import urlparse

# Пробуем импортировать библиотеку поиска
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

from playwright.async_api import async_playwright

# 🚫 СПИСОК ИГНОРА (Домены самих продуктов - там только реклама, нет честных отзывов)
BLACKLIST_DOMAINS = [
    "gigradar.io", "lancer.app", "getmany.com", "convertix.io", 
    "vollna.com", "uneversleep.com", "upwex.io", "uphunt.io"
]

# 🎯 ХИРУРГИЧЕСКИЕ ЗАПРОСЫ (Strict Mode)
# Мы ищем только связку "Название" + "Upwork" и исключаем мусор
STRICT_QUERIES = {
    "GigRadar": [
        '"GigRadar" Upwork review', 
        '"GigRadar" scam', 
        '"GigRadar" vs'
    ],
    "Lancer.app": [
        '"Lancer.app" Upwork review -game -RPG -mechanic', # Исключаем игру Lancer RPG
        '"Lancer.app" automation scam'
    ],
    "GetMany": [
        '"GetMany" Upwork automation -"Germany" -"many"', # Исключаем страну и слово many
        '"GetMany" extension review'
    ],
    "Convertix": [
        '"Convertix.io" Upwork review -pdf -mp3 -video', # Исключаем конвертеры файлов
        '"Convertix" bidding bot'
    ],
    "Vollna": [
        '"Vollna" Upwork review',
        '"Vollna" appsumo review'
    ],
    "U Never Sleep": [
        '"U Never Sleep" Upwork -mattress -pillows -band', # Исключаем матрасы
        '"U Never Sleep" automation tool'
    ],
    "Upwex": [
        '"Upwex" chrome extension review',
        '"Upwex" legit'
    ]
}

def load_processed_urls(filename):
    """Читает старый файл, чтобы не скачивать одно и то же"""
    urls = set()
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
                for comp, items in data.items():
                    if isinstance(items, list):
                        for item in items:
                            if 'url' in item:
                                urls.add(item['url'])
            print(f"♻️ Загружено {len(urls)} уже обработанных ссылок (они будут пропущены).")
        except:
            print("⚠️ Старый файл не читается, начинаем с чистого листа.")
    return urls

def is_valid_url(url, processed_urls):
    """Фильтр ссылок: не дубликат и не сайт конкурента"""
    if url in processed_urls:
        return False
    
    domain = urlparse(url).netloc.lower()
    
    # Убираем www.
    if domain.startswith("www."):
        domain = domain[4:]
        
    # Проверка на blacklist
    for bad_domain in BLACKLIST_DOMAINS:
        if bad_domain in domain:
            return False
            
    return True

def search_links_strict(queries):
    """Поиск с жесткими фильтрами"""
    links = []
    print(f"🔎 Начинаю ГЛУБОКИЙ поиск...")
    
    try:
        with DDGS() as ddgs:
            for competitor, query_list in queries.items():
                print(f"   👉 Ищу данные для: {competitor}")
                for q in query_list:
                    try:
                        # Ищем до 5 результатов на каждый узкий запрос
                        results = list(ddgs.text(q, max_results=5))
                        for r in results:
                            links.append({
                                "competitor": competitor,
                                "url": r.get('href', ''),
                                "title": r.get('title', ''),
                                "snippet": r.get('body', '')
                            })
                        time.sleep(random.uniform(1.0, 2.0))
                    except Exception as e:
                        print(f"      ⚠️ Ошибка поиска '{q}': {e}")
    except Exception as e:
        print(f"   ❌ Ошибка инициализации DDGS: {e}")
        
    return links

async def scrape_reviews(links, processed_urls):
    results = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        
        for item in links:
            url = item['url']
            
            # Пропускаем если уже скачивали или это сайт конкурента
            if not is_valid_url(url, processed_urls):
                continue
                
            processed_urls.add(url) # Запоминаем, чтобы не качать дважды
            print(f"   ⬇️ Скачиваю ({item['competitor']}): {url[:50]}...")
            
            page = await context.new_page()
            try:
                await page.goto(url, timeout=15000, wait_until="domcontentloaded")
                await page.wait_for_timeout(2000)
                
                content = ""
                # ЛОГИКА УМНОГО ПАРСИНГА
                if "reddit.com" in url:
                    # Тянем только посты и комменты
                    elements = await page.all_inner_texts("shreddit-comment, div[data-test-id='post-content']")
                    content = "\n".join(elements)
                elif "producthunt.com" in url:
                    # Тянем отзывы
                    elements = await page.all_inner_texts("[class*='reviews']")
                    content = "\n".join(elements)
                elif "trustpilot.com" in url:
                    elements = await page.all_inner_texts(".review-content__text")
                    content = "\n".join(elements)
                else:
                    # Фолбэк
                    content = await page.inner_text("body")
                    content = " ".join(content.split())[:6000]

                if len(content) > 100:
                    results.append({
                        "competitor": item['competitor'],
                        "url": url,
                        "content": content[:10000] # Лимит на длину
                    })
                else:
                    print(f"      🗑️ Пустой контент, пропускаю.")
                    
            except Exception as e:
                print(f"      ❌ Ошибка: {e}")
            finally:
                await page.close()
                
        await browser.close()
    return results

async def main():
    # 1. Загружаем историю (чтобы не дублировать)
    old_file = "competitors_reviews_dump.json"
    processed_urls = load_processed_urls(old_file)
    
    # 2. Ищем новые ссылки
    links_found = await asyncio.to_thread(search_links_strict, STRICT_QUERIES)
    print(f"\n✅ Найдено {len(links_found)} потенциальных ссылок.")
    
    # 3. Парсим (только новые и валидные)
    new_reviews = await scrape_reviews(links_found, processed_urls)
    
    # 4. Сохраняем в НОВЫЙ ЧИСТЫЙ файл
    output_file = "refined_reviews_clean.json"
    
    # Группируем по конкурентам для удобства
    grouped_data = {}
    for review in new_reviews:
        comp = review['competitor']
        if comp not in grouped_data:
            grouped_data[comp] = []
        grouped_data[comp].append({
            "url": review['url'],
            "content": review['content']
        })
        
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(grouped_data, f, ensure_ascii=False, indent=2)
        
    print(f"\n💎 УСПЕХ! Чистые отзывы сохранены в: {output_file}")
    print(f"Собрано новых отзывов: {len(new_reviews)}")

if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())