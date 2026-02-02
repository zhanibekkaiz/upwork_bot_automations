import sqlite3
from datetime import datetime

DB_FILE = "workana_sniper.db"

def reset_perfect_job():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    slug = "test-perfect-shopify-inject-999"
    
    # Обновляем заказ: сбрасываем processed в 0 и обновляем время
    cursor.execute("""
        UPDATE seen_jobs 
        SET processed = 0,
            title = ?,
            first_seen = ?
        WHERE slug = ?
    """, (
        "Otimização Crítica e Aumento de Vendas em Loja Shopify (RESET TEST)",
        datetime.now(),
        slug
    ))
    
    if cursor.rowcount > 0:
        conn.commit()
        print("✅ ЗАКАЗ ПЕРЕЗАГРУЖЕН (Статус сброшен на Новый)")
        print(f"   Slug: {slug}")
        print(f"   Title: Otimização Crítica...")
        print(f"\n👀 Воркер должен увидеть его как 'НОВЫЙ' через 10 секунд!")
    else:
        print("❌ Заказ не найден (возможно, ты его уже удалил).")
    
    conn.close()

if __name__ == "__main__":
    reset_perfect_job()