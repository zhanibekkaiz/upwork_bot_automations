import sqlite3

DB_FILE = "workana_sniper.db"

def update_test_user():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    username = "shopify_master_br"
    new_email = "wdswmm@gmail.com"
    new_stage = "enriched"
    
    # 1. Обновляем Email (используем workana_username)
    cursor.execute("UPDATE users SET email = ? WHERE workana_username = ?", (new_email, username))
    
    # 2. Обновляем Stage
    cursor.execute("UPDATE users SET stage = ? WHERE workana_username = ?", (new_stage, username))
    
    conn.commit()
    
    # Проверка
    cursor.execute("SELECT workana_username, email, stage FROM users WHERE workana_username = ?", (username,))
    result = cursor.fetchone()
    
    if result:
        print(f"✅ Юзер обновлен:")
        print(f"   User: {result[0]}")
        print(f"   Email: {result[1]}")
        print(f"   Stage: {result[2]}")
        print(f"\n👉 Теперь при обработке заказа уйдет письмо на {new_email}")
    else:
        print("❌ Юзер shopify_master_br не найден в таблице users")
    
    conn.close()

if __name__ == "__main__":
    update_test_user()