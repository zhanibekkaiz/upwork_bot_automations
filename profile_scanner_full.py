import asyncio
import re
from playwright.async_api import async_playwright

TARGET = {
    "name": "Workana",
    "url": "https://www.workana.com/freelancers",
    "card_selector": ".worker-item" 
}

async def scan_workana():
    print(f"🕵️ Глубокое сканирование профилей на: {TARGET['name']}...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        try:
            await page.goto(TARGET['url'], timeout=20000, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # ИСПРАВЛЕНИЕ: Используем page.query_selector_all вместо locator().all()
            cards = await page.query_selector_all(TARGET['card_selector'])
            
            if not cards:
                print(f"   ❌ Карточки исполнителей не найдены.")
                await browser.close()
                return

            print(f"   ✅ Найдено {len(cards)} карточек на первой странице.")
            
            found_data = []
            for i, card_handle in enumerate(cards[:5]):
                card_html = await card_handle.inner_html()
                
                # Ищем URL профиля
                profile_link_element = await card_handle.query_selector('a[href*="/freelancers/"]')
                profile_url = "N/A"
                if profile_link_element:
                    href = await profile_link_element.get_attribute('href')
                    if href.startswith('/'):
                        profile_url = "https://www.workana.com" + href
                    else:
                        profile_url = href

                # Ищем внешние ссылки
                external_links = re.findall(r'href=["\'](https?://(?!www\.workana\.com)[^"\']+)', card_html)
                
                found_data.append({
                    "id": i+1,
                    "profile_url": profile_url,
                    "has_id_in_url": bool(re.search(r'/\d{4,}', profile_url)),
                    "external_links": list(set(external_links))
                })
            
            # --- ВЕРДИКТ ---
            print("\n   --- VERDICT ---")
            can_scrape_users = any(d['has_id_in_url'] for d in found_data)
            has_contacts = any(d['external_links'] for d in found_data)
            
            if can_scrape_users:
                print("   🟢 User Enumeration: ВОЗМОЖНО. URL профилей могут содержать ID.")
            else:
                print("   🟡 User Enumeration: СЛОЖНО. URL не содержат цифровой ID (например, /username).")
                
            if has_contacts:
                print("   🟢 Cold Outreach: ВОЗМОЖНО. Найдены внешние ссылки (сайты, соцсети).")
            else:
                print("   🔴 Cold Outreach: НЕВОЗМОЖНО. Платформа скрывает все контакты.")

        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
        finally:
            await browser.close()
        
        print("-" * 50)

if __name__ == "__main__":
    asyncio.run(scan_workana())