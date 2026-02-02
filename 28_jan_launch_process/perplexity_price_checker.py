import requests

def get_perplexity_pricing():
    url = "https://openrouter.ai/api/v1/models"
    
    print("🔍 Запрашиваю список моделей с OpenRouter...")
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        print(f"✅ Всего моделей найдено: {len(data['data'])}\n")
        
        # Фильтруем только Perplexity
        perplexity_models = [m for m in data['data'] if 'perplexity' in m.get('id', '').lower()]
        
        if not perplexity_models:
            print("❌ Модели Perplexity не найдены.")
            return

        print(f"{'Название модели':<50} | {'Вход ($/1M)':<12} | {'Выход ($/1M)':<12} | {'Категория'}")
        print("-" * 100)

        for model in perplexity_models:
            name = model['name']
            model_id = model['id']
            pricing = model.get('pricing', {})
            
            # Цены приходят в виде строки "2.5e-6" или float. Нужно конвертировать в $ за 1М.
            # Умножаем на 1,000,000
            try:
                price_in_raw = float(pricing.get('prompt', 0))
                price_out_raw = float(pricing.get('completion', 0))
                
                price_in = price_in_raw * 1_000_000
                price_out = price_out_raw * 1_000_000
                
                # Форматирование для красивого вывода
                p_in_str = f"${price_in:.2f}" if price_in > 0 else "N/A"
                p_out_str = f"${price_out:.2f}" if price_out > 0 else "N/A"
                
                # Простая логика категоризации для Waterfall
                category = "EXPENSIVE (Deep/Pro)"
                if price_in < 2.0: 
                    category = "CHEAP (Standard)"
                elif price_in < 10.0:
                    category = "MEDIUM (Reasoning)"

                print(f"{name:<50} | {p_in_str:<12} | {p_out_str:<12} | {category}")
                
            except Exception as e:
                print(f"{name:<50} | Ошибка данных: {e}")

    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка запроса: {e}")

if __name__ == "__main__":
    get_perplexity_pricing()