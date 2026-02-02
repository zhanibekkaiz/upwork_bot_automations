import asyncio
import sqlite3
from orchestrator import process_new_job
from loguru import logger

DB_FILE = "workana_sniper.db"

def get_unprocessed_jobs():
    """Достает заказы из БД, которые еще не обработаны"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # УБРАЛ 'url' из запроса, потому что этой колонки нет в таблице БД
    cursor.execute("""
        SELECT slug, title, budget, bids_count, country, language 
        FROM seen_jobs 
        WHERE processed = 0
        LIMIT 5
    """)
    rows = cursor.fetchall()
    
    # Превращаем в словари
    jobs = []
    for row in rows:
        # row[0] это slug, row[1] title и т.д.
        # Сконструируем URL сами
        job_url = f"https://www.workana.com/job/{row[0]}"
        
        jobs.append({
            "slug": row[0],
            "title": row[1],
            "budget": row[2],
            "bids_count": row[3],
            "country": row[4],
            "language": row[5],
            "url": job_url,       # Вставляем сконструированную ссылку
            "skills": [] 
        })
    
    conn.close()
    return jobs

def mark_as_processed(slugs):
    """Помечает заказы как обработанные"""
    if not slugs: return
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    with conn:
        for slug in slugs:
            cursor.execute("UPDATE seen_jobs SET processed = 1 WHERE slug = ?", (slug,))
    conn.close()

async def main_worker():
    logger.add("worker.log", rotation="10 MB")
    logger.info("🚀 ЗАПУСК РАБОЧЕГО ЦИКЛА (Worker Loop) - ИСПРАВЛЕННАЯ ВЕРСИЯ")
    
    while True:
        try:
            # 1. Ищем работу
            new_jobs = get_unprocessed_jobs()
            
            if new_jobs:
                logger.info(f"📥 Найдено новых заказов: {len(new_jobs)}")
                
                processed_slugs = []
                
                for job in new_jobs:
                    logger.info(f"   -> Обработка: {job['title'][:50]}...")
                    
                    # 2. Отправляем в Орхестратор
                    await process_new_job(job)
                    
                    processed_slugs.append(job['slug'])
                
                # 3. Помечаем как сделанные
                mark_as_processed(processed_slugs)
                logger.success(f"✅ Пачка обработана. Спим 10 сек...")
            else:
                logger.debug("😴 Новых заказов нет...")
            
            await asyncio.sleep(10)
            
        except Exception as e:
            logger.error(f"❌ Ошибка в цикле: {e}")
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main_worker())