import os
import re

print("🛡️ БЕЗОПАСНАЯ МИГРАЦИЯ НА .ENV")

# 1. Собираем данные из твоих текущих файлов
# ------------------------------------------------

# Из llm_racer_openrouter.py
try:
    with open("llm_racer_openrouter.py", "r", encoding="utf-8") as f:
        content = f.read()
        match = re.search(r'API_KEY = "(.*?)"', content)
        or_key = match.group(1) if match else "NOT_FOUND"
except:
    or_key = "NOT_FOUND"

# Из orchestrator.py
try:
    with open("orchestrator.py", "r", encoding="utf-8") as f:
        content = f.read()
        match = re.search(r'API_KEY = "(.*?)"', content)
        orch_key = match.group(1) if match else "NOT_FOUND"
        
        match = re.search(r'BOT_TOKEN = "(.*?)"', content)
        bot_token = match.group(1) if match else "NOT_FOUND"
except:
    orch_key = "NOT_FOUND"
    bot_token = "NOT_FOUND"

# Из emailer.py
try:
    with open("emailer.py", "r", encoding="utf-8") as f:
        content = f.read()
        match = re.search(r'SENDER_EMAIL = "(.*?)"', content)
        sender_email = match.group(1) if match else "NOT_FOUND"
        
        match = re.search(r'SENDER_PASSWORD = "(.*?)"', content)
        sender_pass = match.group(1) if match else "NOT_FOUND"
except:
    sender_email = "NOT_FOUND"
    sender_pass = "NOT_FOUND"

# ------------------------------------------------
# 2. Создаем файл .env (Секреты лежат тут, его не грузим в Git)
# ------------------------------------------------

env_content = f"""# API KEYS (НЕ ЗАЛИВАТЬ ЭТОТ ФАЙЛ НА GITHUB)
OPENROUTER_API_KEY={or_key}
TELEGRAM_BOT_TOKEN={bot_token}
GMAIL_SENDER={sender_email}
GMAIL_PASSWORD={sender_pass}
"""

with open(".env", "w", encoding="utf-8") as f:
    f.write(env_content)

print("✅ Файл .env создан с текущими секретами.")

# ------------------------------------------------
# 3. Создаем .gitignore (Файл защиты)
# ------------------------------------------------

gitignore_content = """# Environment variables (Секреты)
.env

# Database
*.db

# Python Cache
__pycache__/
*.pyc
*.pyo

# Logs
*.log

# Photos / Personal data
photos/
Workana Freelancers/
"""

with open(".gitignore", "w", encoding="utf-8") as f:
    f.write(gitignore_content)

print("✅ Файл .gitignore создан (блокирует .env и базу от Git).")

# ------------------------------------------------
# 4. Создаем .env.example (Публичный шаблон)
# ------------------------------------------------

example_content = """# API KEYS (Скопируй этот файл в .env и вставь свои ключи)
OPENROUTER_API_KEY=sk-or-v1-...
TELEGRAM_BOT_TOKEN=...
GMAIL_SENDER=your_email@gmail.com
GMAIL_PASSWORD=xxxx xxxx xxxx xxxx
"""

with open(".env.example", "w", encoding="utf-8") as f:
    f.write(example_content)

print("✅ Файл .env.example создан (можно грузить на GitHub).")

# ------------------------------------------------
# 5. Обновляем Python файлы (используем load_dotenv)
# ------------------------------------------------

def patch_python_file(filename, replacements):
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Добавляем импорт в начало, если его нет
    if "from dotenv import load_dotenv" not in content:
        content = "import os\nfrom dotenv import load_dotenv\n" + content
        # Добавляем загрузку сразу после
        content = content.replace(
            "import os",
            "import os\nload_dotenv()",
            1 # Заменить только первое вхождение
        )
    
    # Заменяем значения на os.getenv(...)
    for key, var_name in replacements:
        content = content.replace(key, f'os.getenv("{var_name}")')
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"   ✅ Обновлен файл: {filename}")

patch_python_file("llm_racer_openrouter.py", [("API_KEY", "OPENROUTER_API_KEY")])
patch_python_file("orchestrator.py", [("API_KEY", "OPENROUTER_API_KEY"), ("BOT_TOKEN", "TELEGRAM_BOT_TOKEN")])
patch_python_file("emailer.py", [("SENDER_EMAIL", "GMAIL_SENDER"), ("SENDER_PASSWORD", "GMAIL_PASSWORD")])

print("\n" + "=" * 50)
print("🎉 Миграция завершена!")
print("Теперь твой код безопасен для GitHub.")
print("Проверь файл .env, если все ключи верны - можно делать git commit.")