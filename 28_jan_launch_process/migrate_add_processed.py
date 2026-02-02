import sqlite3

DB_FILE = "workana_sniper.db"

def migrate():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        # Добавляем колонку processed, если её нет
        cursor.execute("ALTER TABLE seen_jobs ADD COLUMN processed INTEGER DEFAULT 0")
        print("✅ Колонка 'processed' добавлена в таблицу seen_jobs")
    except sqlite3.OperationalError:
        print("ℹ️ Колонка 'processed' уже существует")
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()