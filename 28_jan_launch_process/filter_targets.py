import pandas as pd
import os

# --- ПУТИ ---
BASE_DIR = "Workana Freelancers"
INPUT_CSV = os.path.join(BASE_DIR, "master_leads.csv")
OUTPUT_CSV = os.path.join(BASE_DIR, "target_leads.csv")

# --- КЛЮЧЕВЫЕ СЛОВА (ПОРТУГАЛЬСКИЙ + АНГЛИЙСКИЙ) ---
# Используем нижний регистр для поиска
KEYWORDS = {
    "E-commerce": [
        "shopify", "woocommerce", "nuvemshop", "e-commerce", "loja virtual",
        "tiendas online", "e-comercio"
    ],
    "Video": [
        "video editor", "motion graphics", "reels", "tiktok", 
        "adobe premiere", "after effects", "after effect", "edicao de video"
    ],
    "Automation": [
        "zapier", "make", "n8n", "bubble", "automacao", "no-code",
        "automatizacion", "automação", "integrações"
    ],
    "Ads": [
        "facebook ads", "google ads", "gestor de trafego", "gestor de tráfego",
        "media buyer", "performance marketing", "trafego pago"
    ]
}

def classify_row(row):
    """Проверяет строку на совпадения с категориями"""
    # Объединяем заголовок и скиллы в одну строку и приводим к нижнему регистру
    text_to_check = str(row.get('Title', '')).lower() + " " + str(row.get('Skills', '')).lower()
    
    matched_groups = []
    
    for group_name, words in KEYWORDS.items():
        # Если хоть одно слово из списка найдено в тексте
        if any(word in text_to_check for word in words):
            matched_groups.append(group_name)
            
    return matched_groups if matched_groups else None

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"[!] Файл не найден: {INPUT_CSV}")
        return

    print(f"[*] Загружаю данные из {INPUT_CSV}...")
    df = pd.read_csv(INPUT_CSV)
    total_count = len(df)
    print(f"    ✅ Всего профилей: {total_count}")

    # Применяем классификацию
    print("\n[*] Анализирую профили на предмет целевых навыков...")
    df['Matched_Groups'] = df.apply(classify_row, axis=1)

    # Фильтруем: оставляем только тех, у кого список групп не пустой (не None)
    filtered_df = df[df['Matched_Groups'].notna()].copy()

    # Статистика по группам
    print("\n📊 РЕЗУЛЬТАТЫ ФИЛЬТРАЦИИ:")
    group_counts = {}
    # Подсчитываем, сколько попало в каждую категорию
    for groups in filtered_df['Matched_Groups']:
        for group in groups:
            group_counts[group] = group_counts.get(group, 0) + 1
    
    # Красивый вывод
    for group, count in sorted(group_counts.items()):
        print(f"   🔹 {group}: {count} профилей")
    
    print(f"\n   🎯 ИТОГО ЦЕЛЕВЫХ ЛИДОВ: {len(filtered_df)} ({len(filtered_df)/total_count*100:.1f}% от базы)")

    # Сохранение
    if len(filtered_df) > 0:
        filtered_df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')
        print(f"\n✅ Файл сохранен: {OUTPUT_CSV}")
    else:
        print("\n⚠️ Профили по фильтрам не найдены.")

if __name__ == "__main__":
    main()