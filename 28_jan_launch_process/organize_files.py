import csv
import shutil
import os
from collections import OrderedDict

# --- НАСТРОЙКИ ПУТЕЙ ---
# Текущие файлы и папки (как у тебя сейчас)
OLD_CSV_1 = "workana_leads_V17_STABLE.csv"
OLD_CSV_2 = "workana_leads_V18_FINAL.csv"
OLD_PHOTO_DIR_1 = "freelancer_photos_v17"
OLD_PHOTO_DIR_2 = "freelancer_photos_v18"

# Новая структура (куда все перенесем)
NEW_BASE_DIR = "E-commerce & Shopify Experts"
NEW_PHOTO_DIR = os.path.join(NEW_BASE_DIR, "photos")
NEW_MASTER_CSV = os.path.join(NEW_BASE_DIR, "master_leads.csv")

def process_csv_file(csv_path, photo_source_dir, data_dict):
    """Читает CSV, копирует фото, обновляет пути, добавляет в словарь"""
    if not os.path.exists(csv_path):
        print(f"   [!] Файл {csv_path} не найден, пропускаю.")
        return

    print(f"[*] Обрабатываю файл: {csv_path}")
    
    try:
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            # Проверяем, есть ли колонки
            fieldnames = reader.fieldnames
            
            for row in reader:
                url = row.get('URL', '')
                if not url: continue

                # Если URL уже есть (дубль), пропускаем (хотя prioritize V18 обычно логичнее, тут просто первый победит)
                if url in data_dict:
                    continue

                # Работа с фото
                old_photo_path = row.get('Photo_Path', '')
                filename = os.path.basename(old_photo_path) # Берем только имя файла
                
                # Формируем новый путь: photos/Filename.jpg
                new_photo_relative_path = f"photos/{filename}"
                
                # Копируем файл, если он существует и еще не скопирован
                if "Not downloaded" not in old_photo_path and filename:
                    # Ищем файл в старой папке (v17 или v18)
                    # old_photo_path может быть полным путем или относительным
                    source_file_full = None
                    
                    # Пробуем найти файл напрямую по пути из CSV
                    if os.path.exists(old_photo_path):
                        source_file_full = old_photo_path
                    # Пробуем найти в указанной папке (если в CSV было только имя файла)
                    elif os.path.exists(os.path.join(photo_source_dir, filename)):
                        source_file_full = os.path.join(photo_source_dir, filename)
                    # Пробуем найти в текущей директории
                    elif os.path.exists(filename):
                        source_file_full = filename
                    
                    if source_file_full:
                        dest_file_full = os.path.join(NEW_PHOTO_DIR, filename)
                        try:
                            if not os.path.exists(dest_file_full):
                                shutil.copy2(source_file_full, dest_file_full)
                                # print(f"      📸 Скопирован файл: {filename}")
                            else:
                                pass # print(f"      ⏭️ Файл уже есть: {filename}")
                        except Exception as e:
                            print(f"      [!] Ошибка копирования {filename}: {e}")
                    
                    # Обновляем путь в данных
                    row['Photo_Path'] = new_photo_relative_path
                else:
                    row['Photo_Path'] = "Not downloaded"

                # Добавляем в общий словарь (ключ - URL)
                data_dict[url] = row

    except Exception as e:
        print(f"   [!] Ошибка чтения CSV {csv_path}: {e}")

def main():
    print("🚀 Запуск консолидации данных...")
    
    # 1. Создаем новые папки
    os.makedirs(NEW_PHOTO_DIR, exist_ok=True)
    print(f"✅ Папка '{NEW_PHOTO_DIR}' готова.")

    # Словарь для уникальных профилей
    all_leads_dict = OrderedDict()

    # 2. Обрабатываем первую партию (V17)
    process_csv_file(OLD_CSV_1, OLD_PHOTO_DIR_1, all_leads_dict)

    # 3. Обрабатываем вторую партию (V18)
    process_csv_file(OLD_CSV_2, OLD_PHOTO_DIR_2, all_leads_dict)

    # 4. Записываем объединенный MASTER файл
    print(f"\n[*] Записываю мастер-файл: {NEW_MASTER_CSV}")
    
    # Определяем заголовки (берем из первого попавшегося элемента или задаем дефолтные)
    fieldnames = ['Name', 'Title', 'Country', 'Hourly_Rate', 'Skills', 'Status', 'Photo_Path', 'URL', 'Languages']
    
    # Читаем реальные заголовки из первого файла, чтобы не потерять данные, если вдруг там что-то еще есть
    # Но для чистоты лучше использовать стандартный набор + Languages
    
    with open(NEW_MASTER_CSV, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        
        for url, row in all_leads_dict.items():
            # Добавляем пустую колонку Languages, если её еще нет
            if 'Languages' not in row:
                row['Languages'] = ''
            writer.writerow(row)

    print(f"✅ ГОТОВО!")
    print(f"   📁 Общая папка: {NEW_BASE_DIR}")
    print(f"   📁 Всего фото: {len(os.listdir(NEW_PHOTO_DIR))}")
    print(f"   📊 Всего профилей в CSV: {len(all_leads_dict)}")
    print(f"\n👉 Теперь можешь удалить старые папки v17 и v18, если всё ок.")

if __name__ == "__main__":
    main()