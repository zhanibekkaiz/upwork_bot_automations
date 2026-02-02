import sqlite3
from datetime import datetime

DB_FILE = "workana_sniper.db"

def create_tables():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # 1. ТАБЛИЦА ФРИЛАНСЕРОВ (Реализует 3-уровневую воронку)
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    
                    -- ИДЕНТИФИКАЦИЯ WORKANA
                    workana_username TEXT UNIQUE,
                    workana_url TEXT,
                    skills TEXT,           -- 'shopify, react'
                    country TEXT,          -- 'BR', 'ES'
                    rating REAL,           -- 4.8
                    
                    -- КОНТАКТЫ (Для БАЗЫ 2: Enriched)
                    email TEXT,
                    linkedin_url TEXT,
                    whatsapp TEXT,
                    contact_source TEXT,   -- 'tavily', 'manual'
                    
                    -- ВОРОНКА (3 БАЗЫ)
                    stage TEXT DEFAULT 'raw', -- 'raw' (База 1), 'enriched' (База 2), 'client_trial', 'client_paid' (База 3)
                    
                    -- ЛОГИКА АУТРИЧА (Для БАЗЫ 2)
                    outreach_status TEXT DEFAULT 'pending', -- 'pending', 'active', 'stopped', 'converted'
                    emails_sent_count INTEGER DEFAULT 0,
                    last_email_date DATE,
                    opens_count INTEGER DEFAULT 0,
                    
                    -- НАСТРОЙКИ БОТА (Для БАЗЫ 3)
                    telegram_id INTEGER,
                    workana_cookie TEXT,
                    profile_summary TEXT,  -- "Эксперт Shopify..."
                    min_budget INTEGER DEFAULT 0,
                    target_languages TEXT, -- 'pt,es'
                    
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''')

    # 2. ТАБЛИЦА ЗАКАЗОВ (Хранилище того, что наш Scout)
    cursor.execute('''CREATE TABLE IF NOT EXISTS seen_jobs (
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
    print("✅ Таблицы созданы успешно.")

def seed_test_data():
    """Заполняем БД тестовыми данными, чтобы было с чем работать"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Включаем доступ по именам колонок (чтобы не запутаться в индексах)
    conn.row_factory = sqlite3.Row

    # --- ТЕСТОВЫЕ ФРИЛАНСЕРЫ ---

    # Фрилансер 1: БАЗА 3 (Клиент) - Наш идеальный юзер
    # Shopify эксперт, хочет PT, бюджет от 300
    user1 = {
        "workana_username": "shopify_master_br",
        "workana_url": "https://workana.com/user/shopify_master_br",
        "skills": "shopify, liquid, seo, cro",
        "country": "BR",
        "rating": 5.0,
        "email": "client1@gmail.com",
        "stage": "client_paid", # БАЗА 3
        "telegram_id": 999888777,
        "profile_summary": "Senior Shopify Developer. Optimization expert. 10 years exp.",
        "min_budget": 300,
        "target_languages": "pt,es"
    }

    # Фрилансер 2: БАЗА 1 (Raw) - Только нашли, контактов нет
    # Дизайнер логотипов
    user2 = {
        "workana_username": "logo_designer_novice",
        "workana_url": "https://workana.com/user/logo_guy",
        "skills": "logo, design, illustrator",
        "country": "MX",
        "rating": 4.2,
        "email": None, # Нет контакта!
        "stage": "raw", # БАЗА 1
        "telegram_id": None,
        "min_budget": 50,
        "target_languages": "es"
    }

    # Фрилансер 3: БАЗА 2 (Enriched) - Есть email, ведется аутрич
    # Редактор видео
    user3 = {
        "workana_username": "video_editor_pro",
        "workana_url": "https://workana.com/user/video_editor",
        "skills": "video editing, premiere, after effects, reels",
        "country": "AR",
        "rating": 4.8,
        "email": "video_editor_arg@gmail.com", # ЕСТЬ КОНТАКТ
        "stage": "enriched", # БАЗА 2
        "outreach_status": "active", # Сейчас рассылаем ему письма
        "telegram_id": None,
        "min_budget": 200,
        "target_languages": "es"
    }

    # Вставка
    for u in [user1, user2, user3]:
        try:
            columns = ', '.join(u.keys())
            placeholders = ', '.join('?' * len(u))
            sql = f"INSERT INTO users ({columns}) VALUES ({placeholders})"
            cursor.execute(sql, tuple(u.values()))
        except sqlite3.IntegrityError:
            print(f"⚠️ Юзер {u['workana_username']} уже существует.")

    # --- ТЕСТОВЫЙ ЗАКАЗ ---
    # Допустим, мы уже спарсили этот заказ и сохранили в БД
    job = {
        "slug": "test-shopify-opt-123",
        "title": "Especialista Shopify para Otimização de Loja",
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
    except sqlite3.IntegrityError:
        pass # Заказ уже есть

    conn.commit()
    conn.close()
    print("📊 Тестовые данные добавлены:")
    print("   1. Shopify Master (Client/База 3) - должен сработать")
    print("   2. Logo Designer (Raw/База 1) - нет контакта")
    print("   3. Video Editor (Enriched/База 2) - есть email, но не та специализация")

if __name__ == "__main__":
    create_tables()
    seed_test_data()
    print("\n🚀 БАЗА ДАННЫХ ГОТОВА К РАБОТЕ!")