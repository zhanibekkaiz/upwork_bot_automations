import os
import re

# Укажи свою папку
TARGET_DIR = r"C:\Users\Jan\Desktop\IndiehackerZhan13\upwork_automation\28_jan_launch_process"

# Регулярные выражения для поиска секретов
PATTERNS = {
    "OpenRouter API Key": r"sk-or-v1-[a-zA-Z0-9_-]{30,}",
    "Telegram Bot Token": r"\d{10}:[A-Za-z0-9_-]{35}",
    "Gmail App Password (16 chars)": r"[a-z]{4} [a-z]{4} [a-z]{4} [a-z]{4}",
    "Email address": r"[\w\.-]+@[\w\.-]+\.\w+", # Просто найдет почты для информации
    "Hardcoded Assignment (VAR=...)": r"(API_KEY|PASSWORD|SENDER_PASSWORD|BOT_TOKEN)\s*=\s*\"[^\"]+\""
}

def scan_directory(directory):
    print(f"🔍 ЗАПУСК БЕЗОПАСНОГО СКАНИРОВАНИЯ...")
    print(f"📂 Путь: {directory}")
    print("=" * 70)
    
    found_any = False

    for root, dirs, files in os.walk(directory):
        # Пропускаем системные папки, чтобы не спамить
        if '__pycache__' in root or '.git' in root:
            continue
        
        for file in files:
            # Проверяем только текстовые файлы, где может быть код
            if file.endswith(('.py', '.txt', '.md', '.env', '.env.example', '.html', '.json')):
                filepath = os.path.join(root, file)
                
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                        
                        for line_no, line in enumerate(lines, 1):
                            # Проверяем каждое правило
                            for name, pattern in PATTERNS.items():
                                match = re.search(pattern, line)
                                
                                # Исключаем .env.example (там заглушки) и комментарии (#)
                                if match and not file.endswith('.env.example'):
                                    if not line.strip().startswith('#'):
                                        print(f"\n🚨 НАЙДЕНО ПОТЕНЦИАЛЬНО: {name}")
                                        print(f"   📄 Файл: {filepath}")
                                        print(f"   📍 Строка {line_no}: {line.strip()[:120]}...")
                                        found_any = True
                                        
                except Exception as e:
                    # Игнорируем ошибки доступа к бинарным файлам
                    pass

    print("\n" + "=" * 70)
    if not found_any:
        print("✅ ПОЗДРАВЛЯЮ! ПРЯМЫХ ССЫЛОК НА КЛЮЧИ В КОДЕ НЕ ОБНАРУЖЕНО.")
        print("   (Файл .env должен быть в папке, но он игнорируется Git)")
    else:
        print("⚠️ ВНИМАНИЕ: Обнаружены секреты!")
        print("   Если найден файл '.env' — это нормально.")
        print("   Если найдены файлы '.py' с реальными ключами — тебе нужно заменить их на os.getenv() или удалить ключ.")

if __name__ == "__main__":
    scan_directory(TARGET_DIR)