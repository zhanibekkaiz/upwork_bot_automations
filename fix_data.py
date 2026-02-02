import json

INPUT_FILE = "designers_pt_result.json"
OUTPUT_FILE = "designers_pt_clean.json"

try:
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    count = 0
    for item in data:
        # Получаем ссылку из profile_url или link
        link = item.get('profile_url') or item.get('link', '')
        
        # Лечим двойной домен
        if "workana.comhttps://" in link:
            link = link.replace("https://www.workana.comhttps://", "https://")
        elif "workana.com/https://" in link: # еще один вариант бага
            link = link.replace("https://www.workana.com/https://", "https://")
            
        # Стандартизируем ключ
        item['profile_url'] = link
        count += 1

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"[OK] Исправлено и сохранено {count} записей в '{OUTPUT_FILE}'")

except Exception as e:
    print(f"[Ошибка] {e}")