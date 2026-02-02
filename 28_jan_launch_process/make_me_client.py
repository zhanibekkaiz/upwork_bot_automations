import sqlite3

DB_FILE = "workana_sniper.db"

def update_my_id():
    # Вставь СВОЙ РЕАЛЬНЫЙ ID сюда
    MY_REAL_TELEGRAM_ID = 252776402  # <-- СЮДА ВСТАВЬ СВОЙ ID
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Делаем тебя клиентом (обновляем shopify_master_br)
    cursor.execute("""
        UPDATE users 
        SET telegram_id = ?,
            stage = 'client_paid'
        WHERE workana_username = 'shopify_master_br'
    """, (MY_REAL_TELEGRAM_ID,))
    
    conn.commit()
    conn.close()
    
    print(f"✅ Твой ID ({MY_REAL_TELEGRAM_ID}) привязан к клиенту shopify_master_br.")
    print(f"Теперь перезапусти инъекцию: python inject_perfect_match.py")

if __name__ == "__main__":
    update_my_id()