import sqlite3
from datetime import datetime

DB_FILE = "workana_sniper.db"

def view_recent_jobs():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Берем последние 10 заказов
    cursor.execute("SELECT * FROM seen_jobs ORDER BY first_seen DESC LIMIT 10")
    rows = cursor.fetchall()
    
    print(f"{'='*90}")
    print(f"📊 ПОСЛЕДНИЕ 10 ЗАКАЗОВ В БАЗЕ ДАННЫХ:")
    print(f"{'='*90}")
    
    for row in rows:
        # Распаковываем данные по порядку колонок (как в CREATE TABLE)
        slug, title, budget, bids, country, lang, timestamp = row
        
        # Форматируем дату
        dt = datetime.fromisoformat(timestamp)
        time_str = dt.strftime("%H:%M:%S")
        
        print(f"\n[{time_str}] [{lang.upper()}] {title[:60]}...")
        print(f"💰 {budget} | 🌍 {country} | ⚔️ Bids: {bids}")
        print(f"🔗 Slug: {slug}")

    conn.close()

if __name__ == "__main__":
    view_recent_jobs()