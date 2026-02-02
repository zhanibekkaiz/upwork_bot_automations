import sqlite3
from datetime import datetime

DB_FILE = "workana_sniper.db"

def inject_perfect_job():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Заказ, который 100% совпадет с shopify_master_br
    job = {
        "slug": "test-perfect-shopify-inject-999",
        "title": "Otimização Crítica e Aumento de Vendas em Loja Shopify",
        "budget": "USD 500 - 1.000", 
        "bids_count": 0,
        "country": "BR",
        "language": "pt",
        # "url": "http://workana.com/job/test", # <-- УБРАЛ ЭТУ СТРОКУ
        "first_seen": datetime.now()
    }
    
    try:
        columns = ', '.join(job.keys())
        placeholders = ', '.join('?' * len(job))
        sql = f"INSERT INTO seen_jobs ({columns}) VALUES ({placeholders})"
        cursor.execute(sql, tuple(job.values()))
        
        conn.commit()
        print("✅ ИДЕАЛЬНЫЙ ЗАКАЗ ВПРЫСНУТ В БАЗУ!")
        print(f"   Slug: {job['slug']}")
        print(f"   Title: {job['title']}")
        print(f"   Статус: processed = 0")
        print(f"\n👀 ЖДИ 10-15 СЕКУНД. Воркер ДОЛЖЕН его подхватить и отправить в TG!")
        
    except sqlite3.IntegrityError:
        print("⚠️ Такой заказ уже есть (возможно, ты запускал тест раньше).")
    
    conn.close()

if __name__ == "__main__":
    inject_perfect_job()