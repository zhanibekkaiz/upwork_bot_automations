import json
import re
import time
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS

# Паттерны для поиска контактов
EMAIL_REGEX = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
# Паттерн для WhatsApp (международный формат)
WA_REGEX = r'(\+?\d{1,3}[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{3,5}[-.\s]?\d{4,9})'

def find_contacts_on_site(url):
    """Заходит на сайт и ищет Email и WhatsApp"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=10)
        text = response.text
        
        emails = list(set(re.findall(EMAIL_REGEX, text)))
        # Ищем ссылки типа wa.me или api.whatsapp.com
        wa_links = list(set(re.findall(r'(wa\.me/\d+|api\.whatsapp\.com/send\?phone=\d+)', text)))
        
        return emails, wa_links
    except:
        return [], []

def enrich_leads(json_file):
    with open(json_file, 'r', encoding='utf-8') as f:
        leads = json.load(f)

    enriched_data = []

    with DDGS() as ddgs:
        for person in leads[:10]: # Для теста возьмем первых 10
            name = person.get('name')
            agency_name = ""
            
            # Извлекаем название агентства из описания или заголовка, если оно есть
            # Например: "Cuernosoft", "Kaizen", "Calamar"
            desc = person.get('description', '')
            match = re.search(r'(?:agencia|agency|studio|estúdio)\s+([\w\s]+)', desc, re.I)
            if match:
                agency_name = match.group(1).strip()

            search_query = f"{name} {agency_name} {person.get('title')} official website"
            print(f"🔎 Ищу контакты для: {name} ({agency_name})...")
            
            try:
                results = list(ddgs.text(search_query, max_results=3))
                potential_urls = [r['href'] for r in results if 'workana.com' not in r['href']]
                
                found_emails = []
                found_wa = []

                for url in potential_urls:
                    print(f"   🌐 Проверяю сайт: {url}")
                    e, w = find_contacts_on_site(url)
                    found_emails.extend(e)
                    found_wa.extend(w)
                    if found_emails or found_wa: break # Нашли - выходим

                person['emails'] = list(set(found_emails))
                person['whatsapp_links'] = list(set(found_wa))
                enriched_data.append(person)
                
            except Exception as e:
                print(f"   ⚠️ Ошибка поиска: {e}")
            
            time.sleep(2) # Пауза между поисками

    # Сохраняем результат
    with open('enriched_leads.json', 'w', encoding='utf-8') as f:
        json.dump(enriched_data, f, ensure_ascii=False, indent=2)
    
    print("\n✅ Обогащение завершено! Файл: enriched_leads.json")

if __name__ == "__main__":
    enrich_leads('apify_scraper_workana.json')