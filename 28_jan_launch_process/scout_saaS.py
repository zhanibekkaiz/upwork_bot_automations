import asyncio
import sqlite3
import json
import random
import re
import os
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from loguru import logger
from datetime import datetime

# --- КОНФИГУРАЦИЯ ---
DB_FILE = "workana_sniper.db"
# Настройки Прокси (Оставь пустым, если пока без прокси)
# Формат: "http://username:password@ip:port" или "socks5://..."
RESIDENTIAL_PROXY = os.getenv("WORKANA_PROXY", "") 

LANGUAGES = ['pt', 'es', 'en'] 
CHECK_INTERVAL_SECONDS = 45  # Как часто проверять новые заказы

# Инициализация Логера
logger.add("scout.log", rotation="10 MB", level="INFO")

def init_db():
    """Создаем таблицу БД, если ее нет"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Таблица для истории заказов (чтобы не спамить)
    c.execute('''CREATE TABLE IF NOT EXISTS seen_jobs (
                    slug TEXT PRIMARY KEY,
                    title TEXT,
                    budget TEXT,
                    bids_count INTEGER,
                    country TEXT,
                    language TEXT,
                    first_seen TIMESTAMP
                )''')
    conn.commit()
    conn.close()

def is_job_new(slug):
    """Проверяем, видели ли мы этот заказ раньше"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT 1 FROM seen_jobs WHERE slug = ?", (slug,))
    exists = c.fetchone()
    conn.close()
    return exists is None

def save_job_to_db(job_data):
    """Сохраняем новый заказ в БД"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute('''INSERT INTO seen_jobs (slug, title, budget, bids_count, country, language, first_seen)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''', 
                     (job_data['slug'], job_data['title'], job_data['budget'], 
                      job_data['bids_count'], job_data['country'], job_data['language'], 
                      datetime.now()))
        conn.commit()
    except sqlite3.IntegrityError:
        pass # Уже существует (многопоточность)
    conn.close()
    return True

async def handle_response(response):
    """Перехватчик JSON ответов"""
    try:
        # Ловим API запросы с вакансиями
        if "jobs?" in response.url and "application/json" in response.headers.get("content-type", ""):
            data = await response.json()
            
            # Обработка разных структур ответа Workana
            jobs_list = []
            if 'results' in data and isinstance(data['results'], dict):
                jobs_list = data['results'].get('results', [])
            elif 'results' in data and isinstance(data['results'], list):
                jobs_list = data['results']

            if jobs_list:
                await process_jobs(jobs_list, response.url)
                
    except Exception as e:
        logger.error(f"Ошибка обработки ответа: {e}")

async def process_jobs(jobs, url):
    """Анализ списка заказов и фильтрация новых"""
    
    # Определяем язык из URL (напр. ?language=pt)
    current_lang = "unknown"
    if "language=pt" in url: current_lang = "pt"
    elif "language=es" in url: current_lang = "es"
    elif "language=en" in url: current_lang = "en"

    new_jobs_count = 0

    for job in jobs:
        try:
            # 1. Slug (ID)
            slug = job.get('slug', '')
            if not slug: continue

            # Если уже видели — пропускаем
            if not is_job_new(slug):
                continue

            # 2. Заголовок (чистим HTML)
            title_html = job.get('title', 'N/A')
            title_clean = BeautifulSoup(title_html, "html.parser").get_text().strip()

            # 3. Бюджет
            budget = job.get('budget', 'N/A')

            # 4. Заявки (конкуренция)
            bids_raw = str(job.get('totalBids', '0'))
            bids_count = int(re.sub(r'\D', '', bids_raw) or 0)

            # 5. Страна (Парсим HTML флага)
            country_html = job.get('country', '')
            country_code = "Unknown"
            # Ищем код класса флага, например 'flag-br'
            flag_match = re.search(r'flag-(\w+)', country_html)
            if flag_match:
                country_code = flag_match.group(1).upper() # BR, ES, US

            # --- ФИЛЬТРЫ (Hard Filter) ---
            # Пример: Игнорируем заказы с огромной конкуренцией (>50 заявок)
            if bids_count > 50:
                logger.debug(f"⏭ Пропуск (много заявок): {title_clean}")
                continue
            
            # Пример: Игнорируем дешевые заказы
            if "Menos de USD 50" in budget:
                logger.debug(f"⏭ Пропуск (низкий бюджет): {title_clean}")
                continue

            # --- ЭТО НОВЫЙ ЛИД! ---
            new_jobs_count += 1
            
            # Формируем данные
            job_data = {
                "slug": slug,
                "title": title_clean,
                "budget": budget,
                "bids_count": bids_count,
                "country": country_code,
                "language": current_lang,
                "url": f"https://www.workana.com/job/{slug}",
                "skills": [s.get('name') if isinstance(s, dict) else s for s in job.get('skills', [])]
            }

            # Сохраняем в БД
            save_job_to_db(job_data)

            # 🚀 ВЫЗОВ МОДУЛЯ B (THE BRAIN)
            # ТУТ БУДЕТ КОД, КОТОРЫЙ ОТПРАВЛЯЕТ job_data В AI И ЗАТЕМ В TELEGRAM
            logger.success(f"🔥 НОВЫЙ ЛИД ДЛЯ БОТА: [{current_lang.upper()}] {title_clean}")
            logger.info(f"   💰 {budget} | 🌍 {country_code} | ⚔️ Bids: {bids_count}")
            
            # Временная заглушка для AI модуля:
            # await send_to_ai_and_telegram(job_data) 

        except Exception as e:
            logger.error(f"Ошибка парсинга одного заказа: {e}")
            continue

    if new_jobs_count > 0:
        logger.info(f"📦 Найдено новых лидов в этом запросе: {new_jobs_count}")

async def start_scout():
    logger.info("🚀 Запуск Workana Sniper Scout (SaaS Mode)...")
    init_db()

    proxy_config = {}
    if RESIDENTIAL_PROXY:
        proxy_config = {"server": RESIDENTIAL_PROXY}
        logger.info(f"🕵️ Используется прокси: {RESIDENTIAL_PROXY}")
    else:
        logger.warning("⚠️ Прокси не настроен. Работаем без прокси (Осторожно!)")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True, 
            proxy=proxy_config if proxy_config else None,
            args=["--disable-blink-features=AutomationControlled"]
        )
        
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        
        page = await context.new_page()
        
        # Включаем перехват
        page.on("response", handle_response)

        logger.info("👀 Мониторинг запущен. Ожидание заказов...")

        while True:
            for lang in LANGUAGES:
                try:
                    # Идем только на ПЕРВУЮ страницу (самые свежие)
                    url = f"https://www.workana.com/jobs?language={lang}&page=1"
                    
                    await page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    
                    # Ждем, чтобы API успело ответить
                    await asyncio.sleep(random.uniform(2, 4))
                    
                except Exception as e:
                    logger.error(f"Ошибка навигации ({lang}): {e}")
            
            logger.info(f"😴 Цикл завершен. Спим {CHECK_INTERVAL_SECONDS} сек...")
            await asyncio.sleep(CHECK_INTERVAL_SECONDS)

if __name__ == "__main__":
    try:
        asyncio.run(start_scout())
    except KeyboardInterrupt:
        logger.info("Остановка бота...")