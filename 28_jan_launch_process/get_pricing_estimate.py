import requests

# Твой ключ
API_KEY = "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"

# Предположительные затраты токенов на 1 фрилансера
# Input: Имя, Скиллы, Страна (примерно 300 токенов)
# Output: JSON с контактами (примерно 150 токенов)
AVG_INPUT_TOKENS = 300
AVG_OUTPUT_TOKENS = 150
TARGET_PROFILES = 100

def calculate_cost(prompt_price, completion_price, profiles):
    """
    prompt_price и completion_price - это цены за 1М токенов (в формате 0.15 или 1.5)
    """
    # Переводим в доллары за токен
    prompt_cost_per_token = prompt_price / 1_000_000
    completion_cost_per_token = completion_price / 1_000_000
    
    cost_per_profile = (AVG_INPUT_TOKENS * prompt_cost_per_token) + \
                       (AVG_OUTPUT_TOKENS * completion_cost_per_token)
    
    total_cost = cost_per_profile * profiles
    return cost_per_profile, total_cost

def get_sonar_pricing():
    print(f"🔍 Запрашиваю цены для моделей Sonar...")
    print(f"   Расчет на основе: {AVG_INPUT_TOKENS} токенов (вход) и {AVG_OUTPUT_TOKENS} токенов (выход) на 1 профайл.\n")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "HTTP-Referer": "http://localhost",
        "X-Title": "Cost Calculator",
    }
    
    try:
        response = requests.get("https://openrouter.ai/api/v1/models", headers=headers)
        models = response.json().get("data", [])
        
        sonar_models = []
        
        for m in models:
            model_id = m.get("id", "").lower()
            # Ищем все модели sonar (small, large, pro, deep-research)
            if "sonar" in model_id:
                pricing = m.get("pricing")
                if pricing:
                    try:
                        p_price = float(pricing.get("prompt", 0))
                        c_price = float(pricing.get("completion", 0))
                        
                        cost_1, cost_100 = calculate_cost(p_price, c_price, TARGET_PROFILES)
                        
                        sonar_models.append({
                            "id": m["id"],
                            "name": m["name"],
                            "prompt_price": p_price,
                            "completion_price": c_price,
                            "cost_one": cost_1,
                            "cost_100": cost_100
                        })
                    except:
                        continue
        
        # Сортируем по цене за 100 профилей
        sonar_models.sort(key=lambda x: x['cost_100'])

        if not sonar_models:
            print("❌ Модели Sonar не найдены.")
            return

        print("="*100)
        print(f"{'МОДЕЛЬ':<55} | {'ЦЕНА ВХОД':<15} | {'ЦЕНА ВЫХОД':<15} | {'$ ЗА 1 ПРОФИЛЬ':<15} | {'$ ЗА 100 ПРОФИЛЕЙ'}")
        print("-" * 100)
        
        for m in sonar_models:
            print(f"{m['id']:<55} | ${m['prompt_price']:<14} | ${m['completion_price']:<14} | ${m['cost_one']:<14.4f} | ${m['cost_100']:.2f}")

        print("\n💡 РЕКОМЕНДАЦИЯ:")
        cheapest = sonar_models[0]
        print(f"   Для обогащения данных лучше всего подходит: {cheapest['id']}")
        print(f"   Обработка 100 фрилансеров обойдется в ~${cheapest['cost_100']:.2f}")

    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    get_sonar_pricing()