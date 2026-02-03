import sqlite3

DB_FILE = "workana_sniper.db"
TARGET_SLUG = "test-perfect-shopify-inject-999"

def force_job():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. Проверяем, есть ли заказ вообще
    cursor.execute("SELECT slug, title, processed FROM seen_jobs WHERE slug = ?", (TARGET_SLUG,))
    job = cursor.fetchone()
    
    if not job:
        print(f"❌ ОШИБКА: Заказ с slug '{TARGET_SLUG}' НЕ найден в БД!")
        print("   Значит, скрипт inject_perfect_match обманул или сработал с ошибкой.")
    else:
        slug, title, processed = job
        print(f"🔍 Заказ найден: {title}")
        print(f"   Текущий статус processed: {processed}")
        
        # 2. Сбрасываем статус в 0 (Новый)
        cursor.execute("UPDATE seen_jobs SET processed = 0 WHERE slug = ?", (TARGET_SLUG,))
        conn.commit()
        
        print(f"✅ ЖЕСТКИЙ СБРОС: Статус изменен на 0.")
        print(f"\n👀 СМОТРИ В КОНСОЛЬ ВОРКЕРА!")
        print(f"   Через 5-10 секунд он должен найти этот заказ и запустить ИИ.")

    conn.close()

if __name__ == "__main__":
    force_job()