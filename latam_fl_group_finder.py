import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import quote

# ----------------------------------------------------------------------
# КОНФИГУРАЦИЯ
# ----------------------------------------------------------------------

# Ключевые слова на трех языках: Испанский, Португальский, Английский
KEYWORDS = [
    # Испанский
    "Workana grupo WhatsApp",
    "Workana Telegram",
    "Freelance Latam foro",
    "Estrategias Workana",
    # Португальский
    "Workana grupo WhatsApp Brasil",
    "Workana Telegram dicas",
    "Freelancer Brasil Workana comunidade",
    # Английский
    "Workana success stories",
    "Workana bidding strategy forum",
]

# Операторы поиска (Dorking) для сегментации платформ
SEARCH_OPERATORS = {
    "Telegram": 'site:t.me OR site:telemetr.io',
    "WhatsApp": 'site:chat.whatsapp.com OR "link do WhatsApp"',
    "Facebook Groups": 'site:facebook.com/groups/ AND "Workana"',
    "Forums/Blogs": 'inurl:foro OR inurl:blog AND "Workana"'
}

# ----------------------------------------------------------------------
# ФУНКЦИИ
# ----------------------------------------------------------------------

def google_search(query):
    """Выполняет Google Search и возвращает список URL."""
    search_url = f"https://www.google.com/search?q={quote(query)}"
    
    # User-Agent для имитации браузера (важно, чтобы не получить бан)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        response = requests.get(search_url, headers=headers, timeout=10)
        # Проверка на reCAPTCHA или пустой ответ
        if "recaptcha" in response.text.lower() or response.status_code != 200:
            print("❌ Ошибка: Google заблокировал запрос или сработала reCAPTCHA. Попробуйте использовать прокси или Playwright.")
            return []
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Google часто использует тег 'a' с определенным атрибутом для ссылок
        links = []
        for g in soup.find_all('div', class_='g'): # Основной блок с результатом
            r = g.find('a')
            if r and 'href' in r.attrs:
                href = r['href']
                # Фильтрация служебных ссылок Google
                if re.match(r'^https?://', href) and 'google' not in href:
                    links.append(href)
        
        return links
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Произошла ошибка при запросе: {e}")
        return []

def run_scout():
    """Запускает разведку по всем ключевым словам и операторам."""
    all_results = {}
    total_found = 0

    print("--- 📡 НАЧАЛО РАЗВЕДКИ ПЛАТФОРМ (Workana LatAm) ---")
    
    for platform, operator in SEARCH_OPERATORS.items():
        print(f"\n[+] Поиск на платформе: {platform}")
        platform_results = set() # Используем set для автоматического удаления дубликатов
        
        for keyword in KEYWORDS:
            # Создаем финальный Google Dork запрос
            query = f'"{keyword}" {operator}'
            print(f"  > Запрос: {query}")
            
            links = google_search(query)
            
            for link in links:
                platform_results.add(link)
                total_found += 1
                
        all_results[platform] = sorted(list(platform_results))
        print(f"  ✅ Найдено уникальных ссылок для {platform}: {len(platform_results)}")

    print("\n--- 🏁 РАЗВЕДКА ЗАВЕРШЕНА ---")
    print(f"💰 Всего уникальных потенциальных источников лидов: {total_found}")
    
    # Вывод результатов в файл для дальнейшей работы
    with open('workana_latam_leads.txt', 'w', encoding='utf-8') as f:
        for platform, links in all_results.items():
            f.write(f"================== {platform} ({len(links)}) ==================\n")
            for link in links:
                f.write(f"{link}\n")
            f.write("\n")
            
    print("\nРезультаты сохранены в файл: workana_latam_leads.txt")
    print("Теперь можно вручную или с помощью скрипта-парсера анализировать эти ссылки.")

if __name__ == "__main__":
    run_scout()