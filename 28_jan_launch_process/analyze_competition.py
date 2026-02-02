import pandas as pd
import re
from collections import defaultdict

# Загрузка данных (предполагаем, что файл рядом)
FILE_PATH = "workana_orders_1251_global_market_data.csv"

def parse_time_ago(time_str):
    """
    Превращает 'Hace 4 horas' или 'Publicado: Hace 2 minutos' в количество минут.
    """
    if not isinstance(time_str, str):
        return 99999 # Если данных нет, считаем очень старым

    time_str = time_str.lower()
    
    # Ищем число и слово
    match = re.search(r'(\d+)\s*(hora|minuto|dia|mes|semana)', time_str)
    if not match:
        return 99999

    amount = int(match.group(1))
    unit = match.group(2)

    if 'minuto' in unit or 'min' in unit:
        return amount
    elif 'hora' in unit or 'hour' in unit:
        return amount * 60
    elif 'dia' in unit or 'day' in unit:
        return amount * 60 * 24
    elif 'semana' in unit or 'week' in unit:
        return amount * 60 * 24 * 7
    else:
        return 99999

def main():
    print("📊 Загрузка данных...")
    try:
        df = pd.read_csv(FILE_PATH)
    except FileNotFoundError:
        print("❌ Файл не найден. Убедись, что workana_orders_1251_global_market_data.csv лежит рядом.")
        return

    # Очистка данных: убираем строки где нет времени
    df = df.dropna(subset=['Published', 'Bids_Count'])
    
    # Парсим время в минуты
    df['minutes_ago'] = df['Published'].apply(parse_time_ago)
    
    # Парсим количество заявок (убираем текст, оставляем цифры)
    df['bids_clean'] = df['Bids_Count'].apply(lambda x: int(re.sub(r'\D', '', str(x))) if pd.notna(x) else 0)

    # Группировка по временным интервалам
    buckets = {
        "0-1 час": (0, 60),
        "1-4 часа": (60, 240),
        "4-24 часа": (240, 1440),
        "1-3 дня": (1440, 4320),
        "> 3 дней": (4320, 999999)
    }

    results = {}

    print(f"\n{'Время публикации':<15} | {'Кол-во заказов':<15} | {'Средние заявки':<15} | {'Макс. заявки':<15}")
    print("-" * 70)

    for label, (min_m, max_m) in buckets.items():
        # Фильтруем_df по времени
        subset = df[(df['minutes_ago'] >= min_m) & (df['minutes_ago'] < max_m)]
        
        if len(subset) == 0:
            continue
            
        count = len(subset)
        avg_bids = subset['bids_clean'].mean()
        max_bids = subset['bids_clean'].max()
        
        results[label] = {
            "count": count,
            "avg_bids": round(avg_bids, 1),
            "max_bids": max_bids
        }
        
        print(f"{label:<15} | {count:<15} | {avg_bids:<15} | {max_bids:<15}")

    # --- ДОПОЛНИТЕЛЬНЫЙ ИНСАЙТ: Самые горячие ниши ---
    print("\n🔥 АНАЛИЗ: Где самая бешеная конкуренция (Более 50 заявок)?")
    hot_jobs = df[df['bids_clean'] > 50]
    if not hot_jobs.empty:
        print(f"Найдено {len(hot_jobs)} 'горячих' заказов.")
        print("Примеры заголовков:")
        for title in hot_jobs['Title'].head(5):
            print(f" - {title[:70]}...")
    else:
        print("Заказов с >50 заявками не найдено (или данные старые).")

if __name__ == "__main__":
    main()