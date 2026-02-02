import sys

required_modules = {
    'playwright': 'playwright',
    'asyncio': 'asyncio', # Встроен, но проверим
    'loguru': 'loguru',
    'beautifulsoup4': 'bs4',
    'aiohttp': 'aiohttp'
}

print("🔍 Проверка зависимостей...\n")
missing = []

for mod_name, import_name in required_modules.items():
    try:
        if mod_name == 'asyncio':
            import asyncio
            ver = "Встроен в Python"
        else:
            mod = __import__(mod_name)
            ver = getattr(mod, '__version__', 'Версия не найдена')
        print(f"✅ {mod_name:<20} | Версия: {ver}")
    except ImportError:
        print(f"❌ {mod_name:<20} | НЕ УСТАНОВЛЕН")
        missing.append(mod_name)

if missing:
    print(f"\n⚠️ Не хватает библиотек: {', '.join(missing)}")
    print("Установи их командой:")
    print(f"pip install {' '.join(missing)}")
else:
    print("\n🎉 Все готово к работе!")