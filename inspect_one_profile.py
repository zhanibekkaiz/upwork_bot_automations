import asyncio
import json
from playwright.async_api import async_playwright

INPUT_FILE = "designers_pt_clean.json"

async def inspect_profile():
    # 1. Читаем одну ссылку
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not data:
                print("Файл пуст.")
                return
            # Берем первого фрилансера для теста
            target_url = data[0]['profile_url']
            print(f"[*] Цель разведки: {target_url}")
    except Exception as e:
        print(f"[-] Ошибка чтения файла: {e}")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1400, "height": 1000})
        page = await context.new_page()

        print("[*] Переход на страницу профиля...")
        await page.goto(target_url, timeout=60000, wait_until="domcontentloaded")
        
        # Ждем загрузки блока статистики (Completed projects и т.д.)
        # Обычно это занимает пару секунд
        await asyncio.sleep(5)
        
        # Сохраняем полный HTML
        html = await page.content()
        with open("profile_full_source.html", "w", encoding="utf-8") as f:
            f.write(html)
            
        # Делаем скриншот, чтобы видеть, где находится фото
        await page.screenshot(path="profile_full_view.png", full_page=True)
        
        print("[OK] Сохранены файлы:")
        print("   - profile_full_source.html (код страницы)")
        print("   - profile_full_view.png (скриншот)")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_profile())