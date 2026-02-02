import sqlite3

DB_FILE = "workana_sniper.db"

def promote_to_enriched():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    print("🔄 Перемещаем 5 фрилансеров из RAW в ENRICHED...\n")
    
    # 1. Находим 5 первых пользователей со статусом 'raw'
    cursor.execute("SELECT workana_username FROM users WHERE stage='raw' LIMIT 5")
    raw_users = cursor.fetchall()
    
    if not raw_users:
        print("⚠️ Нет юзеров со статусом RAW для перевода.")
        return

    moved_count = 0
    
    for (username,) in raw_users:
        # Генерируем тестовый email (заменяем пробелы на точки для валидности)
        # Например: "Breno S. B." -> "breno.s.b.@gmail.com"
        test_email = f"{username.replace(' ', '.').lower()}@gmail.com"
        
        # Обновляем статус в базе
        cursor.execute("""
            UPDATE users 
            SET stage = 'enriched',
                email = ?,
                outreach_status = 'active' -- Готовы к рассылке
            WHERE workana_username = ?
        """, (test_email, username))
        
        print(f"✅ {username} -> ENRICHED")
        print(f"   Email: {test_email}")
        moved_count += 1

    conn.commit()
    conn.close()
    
    print(f"\n🎉 Готово! В статус 'enriched' перемещено: {moved_count} чел.")

if __name__ == "__main__":
    promote_to_enriched()