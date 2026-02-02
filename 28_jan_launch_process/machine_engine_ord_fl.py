import sqlite3
import re

DB_FILE = "workana_sniper.db"

def clean_text(text):
    """Приводит текст к нижнему регистру"""
    if not text: return ""
    return text.lower().strip()

def extract_min_budget(budget_str):
    """Достает число из бюджета"""
    if not budget_str or "N/A" in budget_str: return 0
    numbers = re.findall(r'\d+', budget_str.replace('.', '').replace(',', ''))
    if numbers:
        return int(numbers[0])
    return 0

def get_matching_users(job_data):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. Подготовка данных
    job_lang = job_data.get('language', '')
    job_budget_raw = job_data.get('budget', '0')
    job_title_lower = clean_text(job_data.get('title', ''))
    job_skills = [s.lower() for s in job_data.get('skills', [])]
    job_min_budget = extract_min_budget(job_budget_raw)

    # 2. SQL запрос
    query = """
        SELECT * FROM users 
        WHERE stage IN ('client_trial', 'client_paid', 'enriched')
        AND (target_languages LIKE ? OR target_languages = 'all')
        AND ? >= min_budget
    """
    
    cursor.execute(query, (f"%{job_lang}%", job_min_budget))
    rows = cursor.fetchall()
    
    # --- ВАЖНО: Ручное преобразование в словарь (100% надежно) ---
    # Получаем названия колонок из структуры БД
    column_names = [desc[0] for desc in cursor.description]
    
    all_users = []
    for row in rows:
        # Создаем словарь: {'skills': '...', 'stage': '...', ...}
        user_dict = dict(zip(column_names, row))
        all_users.append(user_dict)
    # -------------------------------------------------------------

    matched_users = []
    
    for user in all_users:
        # Теперь user - это точно словарь
        user_skills_str = user['skills']
        user_min_budget = user['min_budget']
        user_langs_str = user['target_languages']
        user_profile = user['profile_summary']
        user_tg_id = user['telegram_id']
        user_name = user['workana_username']
        user_email = user['email'] 
        user_stage = user['stage'] 
        user_url = user['workana_url']
        
        # Проверки
        if user_langs_str != 'all' and job_lang not in user_langs_str.lower():
            continue
        
        if user_min_budget > job_min_budget:
            continue
            
        # Match Logic
        user_skills_list = [s.strip().lower() for s in user_skills_str.split(',')]
        combined_job_text = job_title_lower + " " + " ".join(job_skills)
        
        match_found = False
        for skill in user_skills_list:
            if skill and skill in combined_job_text:
                match_found = True
                break
        
        if match_found:
            matched_users.append({
                "username": user_name,
                "telegram_id": user_tg_id,
                "email": user_email,
                "profile": user_profile,
                "skills": user_skills_str,
                "stage": user_stage,       
                "url": user_url
            })

    conn.close()
    return matched_users

# --- ТЕСТ ---
if __name__ == "__main__":
    test_job = {
        "language": "pt",
        "budget": "USD 500 - 1.000", 
        "title": "Especialista Shopify para Otimização",
        "skills": ["Shopify", "Liquido"],
        "slug": "test-shopify"
    }
    
    print("🔍 ТЕСТ ДВИЖКА (Надежная версия с ручным словарем)...")
    matches = get_matching_users(test_job)
    
    print(f"Найдено совпадений: {len(matches)}")
    for u in matches:
        icon = "💎" if u['stage'] == 'client_paid' else "📩"
        print(f"{icon} {u['username']} | Stage: {u['stage']} | Email: {u['email']}")