import sqlite3

conn = sqlite3.connect("workana_sniper.db")
cursor = conn.cursor()

# 1. Смотрим все таблицы в базе
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("📂 НАЙДЕННЫЕ ТАБЛИЦЫ В БАЗЕ:")
found = False
for table in tables:
    print(f"   - {table[0]}")
    # Если это таблица с фрилансерами (обычно users или freelancers), проверяем структуру
    if 'user' in table[0].lower() or 'freelancer' in table[0].lower():
        print(f"\n🔍 СТРУКТУРА ТАБЛИЦЫ '{table[0]}':")
        cursor.execute(f"PRAGMA table_info({table[0]})")
        columns = cursor.fetchall()
        has_user_col = False
        for col in columns:
            col_name = col[1]
            print(f"   📝 Колонка: {col_name} (Тип: {col[2]})")
            if col_name == 'username':
                has_user_col = True
        
        if has_user_col:
            found = True
            # Ищем нашего shopify_master_br, чтобы убедиться, что он тут
            cursor.execute(f"SELECT * FROM {table[0]} WHERE username = ?", ("shopify_master_br",))
            if cursor.fetchone():
                print(f"   ✅ Юзер shopify_master_br найден в этой таблице!")
                print(f"\n👉 ТЕБЕ НУЖНО ИСПРАВИТЬ SQL ЗАПРОС В UPDATE: Используй таблицу '{table[0]}'")

if not found:
    print("\n❌ Не удалось найти таблицу с колонкой 'username'.")
    print("   Попробуем найти по ID юзера (если он 1)...")
    # Попытка найти по другим признакам
    for table in tables:
        try:
            cursor.execute(f"SELECT * FROM {table[0]} LIMIT 1")
            # Если ошибка не вылетела, там есть данные
            # Просто выведем название, чтобы пользователь проверил сам
            pass
        except:
            pass

conn.close()