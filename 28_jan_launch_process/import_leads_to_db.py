import sqlite3
import csv
import os

# Пути
DB_FILE = "workana_sniper.db"
CSV_FILE = "Workana Freelancers/master_leads.csv"

def clean_skills(skills_str):
    """
    Очищает строку скиллов от дубликатов и мусора.
    Превращает 'Node.js, Node.js, Python' в 'Node.js, Python'
    """
    if not skills_str: return ""
    
    # Разбиваем по запятой, убираем пробелы
    skills_list = [s.strip() for s in skills_str.split(',')]
    
    # Убираем пустые строки
    skills_list = [s for s in skills_list if s]
    
    # Оставляем только уникальные (set) и снова собираем в строку
    unique_skills = sorted(list(set(skills_list)))
    
    return ", ".join(unique_skills)

def import_leads():
    if not os.path.exists(CSV_FILE):
        print(f"❌ Файл {CSV_FILE} не найден!")
        return

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    conn.row_factory = sqlite3.Row

    print(f"📂 Чтение файла: {CSV_FILE}")
    
    imported_count = 0
    skipped_count = 0
    error_count = 0

    with open(CSV_FILE, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        
        print("🔄 Начинаем импорт (очистка скиллов включена)...\n")
        
        for row in reader:
            # ИСПРАВЛЕННЫЕ КЛЮЧИ (СОВПАДАЮТ С ТВОИМ CSV)
            username = row.get('Name')
            url = row.get('URL')
            country = row.get('Country')
            
            # Берем "сырые" скиллы и чистим их функцией clean_skills
            raw_skills = row.get('Skills', '')
            skills = clean_skills(raw_skills)
            
            # Доп данные (если есть)
            title = row.get('Title', '')
            
            # Проверка на обязательные поля
            if not username or not url:
                skipped_count += 1
                continue

            # Проверка на дубликаты в БД
            cursor.execute("SELECT id FROM users WHERE workana_username = ?", (username,))
            exists = cursor.fetchone()

            if exists:
                skipped_count += 1
                continue 
            
            try:
                cursor.execute("""
                    INSERT INTO users (
                        workana_username, workana_url, skills, country, 
                        stage, created_at
                    ) VALUES (?, ?, ?, ?, 'raw', datetime('now'))
                """, (username, url, skills, country))
                
                imported_count += 1
                
                # Вывод прогресса каждые 50 импортированных
                if imported_count % 50 == 0:
                    print(f"   Импортировано: {imported_count}...")
                    
            except Exception as e:
                print(f"❌ Ошибка при импорте юзера {username}: {e}")
                error_count += 1
                continue

    conn.commit()
    conn.close()
    
    print(f"\n{'='*40}")
    print(f"✅ ИМПОРТ ЗАВЕРШЕН!")
    print(f"📥 Успешно добавлено: {imported_count}")
    print(f"⏭ Пропущено (дубликаты): {skipped_count}")
    print(f"❌ Ошибок: {error_count}")
    print(f"{'='*40}")
    print("\nТеперь все эти люди в базе данных (статус 'raw').")

if __name__ == "__main__":
    import_leads()