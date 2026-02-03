import re

print("🔧 ИСПРАВЛЕНИЕ СИНТАКСИСА ПОСЛЕ МИГРАЦИИ...")

# Карта исправлений для каждого файла
# Формат: (Сломанная часть, Правильная часть)
fixes_map = {
    "orchestrator.py": [
        ('os.getenv("TELEGRAM_BOT_TOKEN") = "8376185038:AAEyP8z1ATntiydALZZ20eSJujwPsiXtD04"', 'BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")'),
        ('os.getenv("OPENROUTER_API_KEY") = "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"', 'API_KEY = os.getenv("OPENROUTER_API_KEY")'),
        ('# <-- ВСТАВЬ СЮДА ТОКЕН...', '') # Убираем лишний комментарий, если мешает
    ],
    "emailer.py": [
        ('os.getenv("GMAIL_SENDER") = "sales@northernbridgesllc.com"', 'SENDER_EMAIL = os.getenv("GMAIL_SENDER")'),
        ('os.getenv("GMAIL_PASSWORD") = "afeo fqck vfgs smdn"', 'SENDER_PASSWORD = os.getenv("GMAIL_PASSWORD")')
    ],
    "llm_racer_openrouter.py": [
        ('os.getenv("OPENROUTER_API_KEY") = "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"', 'API_KEY = os.getenv("OPENROUTER_API_KEY")')
    ]
}

def fix_file(filename, patterns):
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    changes_made = 0
    for broken_line, correct_line in patterns:
        if broken_line in content:
            content = content.replace(broken_line, correct_line)
            changes_made += 1
    
    if changes_made > 0:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Исправлен файл: {filename}")
    else:
        print(f"ℹ️ Файл {filename} уже в порядке или паттерн не найден.")

for f_name, patterns in fixes_map.items():
    try:
        fix_file(f_name, patterns)
    except FileNotFoundError:
        print(f"⚠️ Файл {f_name} не найден")

print("\n✅ Синтаксис восстановлен!")