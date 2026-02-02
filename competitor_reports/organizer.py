import os
import shutil

# 📂 Настройки путей: "." означает "текущая папка"
SOURCE_DIR = "."

# 🗺️ КАРТА СОРТИРОВКИ
MAPPING = {
    "01_FREELANCE": [
        "Workana", "PeoplePerHour", "Freelance.de", "LatHire", 
        "Guru", "Truelancer", "Torre", "CloudDevs", "Upwork", 
        "Fiverr"
    ],
    "02_LOGISTICS": [
        "uShip", "Dat_One", "Truckstop", "123Loadboard", 
        "Uber_Freight", "Freightquote", "GetTransport", "Freightos", 
        "Echo_Global", "Shipwell", "SeaRates", "FreightMango"
    ],
    "03_HANDYMAN": [
        "Airtasker", "Bark", "TaskRabbit", "Thumbtack", 
        "Angi", "HireAHelper"
    ]
}

def organize_files():
    print(f"📦 Сортировка файлов прямо здесь...\n")
    
    stats = {"01_FREELANCE": 0, "02_LOGISTICS": 0, "03_HANDYMAN": 0, "Unknown": 0}
    
    # Получаем список всех txt файлов в текущей папке
    all_files = [f for f in os.listdir(SOURCE_DIR) if f.endswith(".txt")]
    
    for filename in all_files:
        # Игнорируем сам скрипт, если он вдруг txt (на всякий случай)
        if filename == "organizer.py": continue

        file_path = os.path.join(SOURCE_DIR, filename)
        moved = False
        
        for folder_name, keywords in MAPPING.items():
            # Создаем папку если нет
            target_folder = os.path.join(SOURCE_DIR, folder_name)
            os.makedirs(target_folder, exist_ok=True)
            
            clean_name = filename.lower().replace("_", " ")
            
            if any(kw.lower().replace("_", " ") in clean_name for kw in keywords):
                target_path = os.path.join(target_folder, filename)
                try:
                    shutil.move(file_path, target_path)
                    print(f"   ✅ {filename} -> {folder_name}")
                    stats[folder_name] += 1
                    moved = True
                    break
                except Exception as e:
                    print(f"   ❌ Ошибка с {filename}: {e}")
        
        if not moved:
            print(f"   ⚠️ НЕ РАСПОЗНАН: {filename}")
            stats["Unknown"] += 1

    print(f"\n📊 ИТОГИ СОРТИРОВКИ:")
    print(f"   🔹 Freelance: {stats['01_FREELANCE']}")
    print(f"   🔹 Logistics: {stats['02_LOGISTICS']}")
    print(f"   🔹 Handyman:  {stats['03_HANDYMAN']}")
    
    total_moved = sum(stats.values()) - stats['Unknown']
    print(f"\n✨ Всего обработано: {total_moved}")

if __name__ == "__main__":
    organize_files()