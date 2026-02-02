import sqlite3

DB_FILE = "workana_sniper.db"

def check_skills():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    print("🔍 ПРОВЕРКА: Как сохранились скиллы в базе?\n")
    
    # Ищем 3-х случайных юзеров из импортированных (stage='raw')
    # И тех, у кого скиллы не пустые
    query = """
        SELECT workana_username, country, skills 
        FROM users 
        WHERE stage='raw' AND skills IS NOT NULL AND skills != ''
        LIMIT 3
    """
    
    cursor.execute(query)
    rows = cursor.fetchall()
    
    if not rows:
        print("❌ Не нашлось юзеров с скиллами (странно).")
    else:
        for i, (username, country, skills) in enumerate(rows, 1):
            print(f"--- Юзер #{i} ---")
            print(f"Name: {username}")
            print(f"Country: {country}")
            print(f"Skills (из БД):")
            print(f"{skills}") # Выводим как есть
            
            # Проверка: нет ли дубликатов?
            skills_list = skills.split(', ')
            if len(skills_list) == len(set(skills_list)):
                print("✅ Дубликатов НЕ обнаружено (Очистка сработала!)")
            else:
                print("⚠️ Есть дубликаты (Ошибка очистки)")
            print("-" * 40)

    conn.close()

if __name__ == "__main__":
    check_skills()