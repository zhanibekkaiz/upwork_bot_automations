import os
import re

print("🔍 УНИВЕРСАЛЬНЫЙ СКАНЕР ПРОЕКТА")
print("=" * 60)

files_with_keys = []
files_with_llmracer_class = []

# Сканируем только файлы в корне (исключая папки с фотографиями)
for filename in os.listdir('.'):
    if filename.endswith('.py') and filename not in ["universal_scanner.py", "check_api_key.py"]:
        try:
            with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
                # 1. Ищем определение переменной API_KEY
                match = re.search(r'API_KEY\s*=\s*"(.*?)"', content)
                if match:
                    key = match.group(1)
                    if key.startswith("sk-or-v1"):
                        files_with_keys.append((filename, key))
                
                # 2. Ищем класс LLMRacer (чтобы понять, где находится логика)
                if 'class LLMRacer' in content:
                    files_with_llmracer_class.append(filename)
                    
        except Exception as e:
            # Игнорируем ошибки чтения
            pass

print("\n📁 НАЙДЕННЫЕ ФАЙЛЫ С API КЛЮЧАМИ:")
if not files_with_keys:
    print("   ❌ Файлы с ключами OpenRouter не найдены.")
else:
    for fname, key in files_with_keys:
        print(f"   📄 {fname}")
        print(f"      Ключ: {key[:15]}...{key[-4:]}")

print("\n🤖 НАЙДЕННЫЕ ФАЙЛЫ С КЛАССОМ LLMRacer:")
if not files_with_llmracer_class:
    print("   ❌ Класс LLMRacer не найден нигде.")
else:
    for fname in files_with_llmracer_class:
        print(f"   -> {fname}")

print("\n" + "=" * 60)
print("🔍 АНАЛИЗ ИМПОРТОВ В ORCHESTRATOR.PY:")
try:
    with open("orchestrator.py", 'r', encoding='utf-8') as f:
        orch_content = f.read()
        # Ищем строку from ... import
        import_match = re.search(r'from\s+(\S+)\s+import', orch_content)
        if import_match:
            imported_module = import_match.group(1)
            print(f"   👉 Orchestrator импортирует из: {imported_module}")
            
            # Проверяем, есть ли этот файл
            if os.path.exists(f"{imported_module}.py"):
                print(f"      ✅ Файл {imported_module}.py найден.")
                
                # Проверяем ключ в ИМЕННО этом файле
                with open(f"{imported_module}.py", 'r', encoding='utf-8') as mod_file:
                    key_match = re.search(r'API_KEY\s*=\s*"(.*?)"', mod_file.read())
                    if key_match:
                        k = key_match.group(1)
                        print(f"      🔑 Ключ внутри: {k[:15]}...{k[-4:]}")
                    else:
                        print(f"      ❌ Ключ API_KEY не найден внутри файла!")
            else:
                print(f"      ❌ Файл {imported_module}.py НЕ НАЙДЕН В ПАПКЕ!")
        else:
            print("   ❌ Не удалось найти импорты в orchestrator.py")
except Exception as e:
    print(f"   ❌ Ошибка чтения orchestrator.py: {e}")

print("\n" + "=" * 60)
print("💡 ЧТО ДЕЛАТЬ:")
print("   1. Если в списке 'ФАЙЛЫ С API КЛЮЧАМИ' несколько файлов — удали лишние ключи.")
print("   2. Проверь, чтобы Orchestrator импортировал тот файл, где РАБОЧИЙ ключ.")