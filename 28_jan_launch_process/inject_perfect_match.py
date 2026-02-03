import sqlite3
from datetime import datetime

DB_FILE = "workana_sniper.db"

def inject_perfect_match():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Генерируем УНИКАЛЬНЫЙ слог на основе текущего времени (секунды)
    # Это гарантирует, что заказ будет новым и не будет конфликтовать с предыдущими
    unique_slug = f"test-shopify-perfect-{int(datetime.now().timestamp())}"
    
    job = {
        "slug": unique_slug,
        "title": "Otimização Crítica e Aumento de Vendas em Loja Shopify",
        "budget": "USD 500 - 1.000", 
        "bids_count": 0,
        "country": "BR",
        "language": "pt",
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
        print(f"\n👀 ЖДИ 10-20 СЕКУНД. Воркер его подхватит.")
        
    except Exception as e:
        print(f"❌ Ошибка при записи в БД: {e}")
    
    conn.close()

if __name__ == "__main__":
    inject_perfect_match()