import os
import re

# Файлы, которые нужно ПОЧИСТИТЬ (замена токена на os.getenv) и ОСТАВИТЬ
files_to_patch = [
    "bot_register_final.py",
    "telegram_sender.py"
]

# Файлы, которые нужно УДАЛИТЬ (содержат старые ключи, тестовые скрипты и временные правки)
files_to_delete = [
    "tavily_test_enrich.py",
    "get_pricing_estimate.py",
    "enrichment_v7_reasoning_pro.py",
    "find_best_llm_from_openrouter.py",
    "fix_orchestrator.py",
    "fix_orchestrator_email.py",
    "update_key.py",
    "test_bot_ping.py"
]

def patch_file(filename):
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()

        # 1. Добавляем импорты если их нет
        if "from dotenv import load_dotenv" not in content:
            content = "import os\nfrom dotenv import load_dotenv\n" + content
            # Вставляем запуск загрузки сразу после import os
            if "load_dotenv()" not in content:
                content = content.replace("import os", "import os\nload_dotenv()", 1)
            print(f"   ✅ Добавлены импорты в {filename}")

        # 2. Заменяем жестко прописанный токен на переменную окружения
        # Регулярное выражение ищет строку: BOT_TOKEN = "8376..."
        pattern = r'(?m)^BOT_TOKEN\s*=\s*".*?"'
        replacement = 'BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")'
        
        if re.search(pattern, content):
            content = re.sub(pattern, replacement, content)
            print(f"   ✅ Заменен BOT_TOKEN на os.getenv в {filename}")
        else:
            print(f"   ℹ️  BOT_TOKEN в {filename} уже исправлен или не найден")

        # Сохраняем изменения
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
            
    except FileNotFoundError:
        print(f"   ⚠️  Файл {filename} не найден (пропущен)")

# --- ВЫПОЛНЕНИЕ СКРИПТА ---

print("🚀 МАССОВЫЙ КЛИНИНГ ФАЙЛОВ")
print("=" * 50)

print("\n1️⃣  ИСПРАВЛЕНИЕ И ПОДДЕРЖКА ФАЙЛОВ (Patching):")
for f in files_to_patch:
    patch_file(f)

print("\n2️⃣  УДАЛЕНИЕ ЛИШНИХ ФАЙЛОВ (Deleting):")
for f in files_to_delete:
    if os.path.exists(f):
        os.remove(f)
        print(f"   🗑️  Удален файл: {f}")
    else:
        print(f"   ℹ️  Файл не найден: {f}")

print("\n" + "=" * 50)
print("✅ ГОТОВО!")
print("Теперь твоя папка чистая:")
print("1. bot_register_final.py и telegram_sender.py используют .env")
print("2. Все тестовые скрипты с ключами удалены.")
print("3. Можно делать git commit.")