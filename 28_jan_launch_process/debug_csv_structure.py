import csv
import os

CSV_FILE = "Workana Freelancers/master_leads.csv"

if not os.path.exists(CSV_FILE):
    print(f"❌ Файл не найден: {CSV_FILE}")
else:
    print(f"🔍 Анализ файла: {CSV_FILE}\n")
    
    with open(CSV_FILE, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        
        # 1. Выводим заголовки
        print("--- ЗАГОЛОВКИ (Column Names) ---")
        print(reader.fieldnames)
        print("\n")
        
        # 2. Выводим первую строку данных как пример
        print("--- ПЕРВАЯ СТРОКА ДАННЫХ (Пример) ---")
        try:
            first_row = next(reader)
            for key, value in first_row.items():
                print(f"{key}: {value}")
        except StopIteration:
            print("Файл пустой или нет данных")