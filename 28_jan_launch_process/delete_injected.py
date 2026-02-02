import sqlite3

DB_FILE = "workana_sniper.db"

def delete_test_job():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    slug = "test-perfect-shopify-inject-999"
    
    cursor.execute("DELETE FROM seen_jobs WHERE slug = ?", (slug,))
    
    if cursor.rowcount > 0:
        print(f"✅ Тестовый заказ '{slug}' УДАЛЕН из базы.")
    else:
        print(f"❌ Заказ не найден (возможно, уже удален).")
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    delete_test_job()