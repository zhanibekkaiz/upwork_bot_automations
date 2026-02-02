import requests
import json
import time
from tavily import TavilyClient

# --- 1. КОНФИГУРАЦИЯ ---
TAVILY_API_KEY = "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"
OPENROUTER_API_KEY = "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"  # <--- ВСТАВЬ СВОЙ КЛЮЧ OPENROUTER СЮДА
MODEL_ID = "deepseek/deepseek-r1"

# Инициализация Tavily
tavily_client = TavilyClient(api_key=TAVILY_API_KEY)

# --- 2. ДАННЫЕ (5 ФРИЛАНСЕРОВ) ---
# Формат: name, title, country
test_freelancers = [
    {
        "name": "Breno S. B.",
        "title": "Software Architect",
        "country": "Brasil"
    },
    {
        "name": "Milton V. O.",
        "title": "T.I / FULLSTACK DEV / SEO / CRYPTO",
        "country": "Brasil"
    },
    {
        "name": "Jean C.",
        "title": "Especialista em Wordpress",
        "country": "Brasil"
    },
    {
        "name": "Dayvid J.",
        "title": "Expert UI/UX Design | AI para negócios",
        "country": "Brasil"
    },
    {
        "name": "Sebastiao M.",
        "title": "Full Stack Developer",
        "country": "Brasil"
    }
]

# --- 3. ФУНКЦИИ ---

def call_openrouter_llm(system_prompt, user_content):
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "http://localhost", 
        "X-Title": "Freelancer Enrichment Script",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": MODEL_ID,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.1,
        "response_format": {"type": "json_object"} 
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"❌ Ошибка API LLM: {e}")
        return None

def analyze_data(search_results, extracted_html=None, original_query_name=""):
    """
    DeepSeek анализирует данные.
    Задача: Распознать полное имя (например Jean C -> Jean Carlos) и найти контакт.
    """
    
    # Формируем контекст из поиска
    context = f"ORIGINAL QUERY: {original_query_name}\n"
    context += "SEARCH RESULTS:\n"
    
    for r in search_results.get("results", []):
        content_preview = r.get('content', '')
        raw_preview = r.get('raw_content', '')
        context += f"URL: {r['url']}\nTitle: {r['title']}\nSnippet: {content_preview}\n"
        if raw_preview:
            # Если есть raw_content, даем модели возможность узнать настоящее имя
            context += f"Raw Page Data: {raw_preview[:3000]}...\n"
        context += "---\n"

    # Если выкачали HTML (Водопад Шаг 2)
    if extracted_html:
        context += "\nFULL EXTRACTED HTML:\n"
        for url, html in extracted_html.items():
            context += f"URL: {url}\n{html[:8000]}\n"
            
    system_prompt = """
    Твоя задача - найти Email или Телефон.
    
    ЛОГИКА РАБОТЫ:
    1. Обрати внимание, что в оригинальном запросе имя может быть сокращено (например "Jean C.").
    2. Проанализируй результаты поиска. Найди страницу и определи полное реальное имя (например "Jean Carlos").
    3. Используй полное имя, чтобы найти контактную информацию на этой же странице или по ссылкам.
    
    ВОЗВРАТИ JSON:
    1. Если контакты найдены:
       { "status": "success", "email": "...", "phone": "...", "source": "...", "full_name_found": "..." }
    2. Если контактов НЕТ, но есть явная ссылка на портфолио/LinkedIn/Behance (который мы еще не обработали):
       { "status": "need_extraction", "target_url": "https://...", "reason": "Ссылка ведет на основной сайт/профиль, но контакт не в сниппете" }
    3. Если ничего не найдено:
       { "status": "fail", "reason": "..." }
    """
    return call_openrouter_llm(system_prompt, context)

def run_waterfall(name, title, country):
    # Очистка строки поиска: убираем точки, лишние символы, как ты просил
    clean_name = name.replace(".", "")
    query_text = f"{clean_name} {title} {country}"
    
    print(f"\n{'='*15} {name} ({title}) {'='*15}")
    print(f"🔎 Поисковый запрос: {query_text}")
    
    # --- ШАГ 1: Поиск Tavily ---
    try:
        search_data = tavily_client.search(
            query=query_text,
            search_depth="basic", 
            max_results=5,
            include_raw_content=True
        )
    except Exception as e:
        print(f"Ошибка Tavily Search: {e}")
        return

    # --- ШАГ 2: Анализ (DeepSeek) ---
    # Передаем оригинальный запрос, чтобы модель знала, что искать
    analysis_text = analyze_data(search_data, original_query_name=query_text)
    
    if not analysis_text: return
    
    try:
        analysis = json.loads(analysis_text)
    except json.JSONDecodeError:
        print("❌ LLM вернул не JSON:", analysis_text)
        return

    status = analysis.get("status")
    full_name = analysis.get("full_name_found", "")

    if full_name:
        print(f"👤 Модель распознала полное имя: {full_name}")

    if status == "success":
        print("✅ [ШАГ 1] КОНТАКТ НАЙДЕН!")
        print(f"Email: {analysis.get('email')}")
        print(f"Phone: {analysis.get('phone')}")
        print(f"Source: {analysis.get('source')}")
        return analysis

    elif status == "need_extraction":
        target_url = analysis.get("target_url")
        print(f"🔎 [ШАГ 1] Контакта в сниппете нет. Извлекаю данные с: {target_url}")
        
        # --- ШАГ 3: Экстракция HTML ---
        try:
            extract_result = tavily_client.extract(urls=[target_url])
            extracted_content = extract_result.get("results", {})
            
            # --- ШАГ 4: Финальный анализ ---
            print("🧠 [ШАГ 2] Анализирую полный HTML...")
            final_analysis_text = analyze_data(search_data, extracted_content, query_text)
            
            if final_analysis_text:
                final_analysis = json.loads(final_analysis_text)
                if final_analysis.get("status") == "success":
                    print("✅ [ШАГ 2] КОНТАКТ НАЙДЕН В HTML!")
                    print(f"Email: {final_analysis.get('email')}")
                    print(f"Source: {final_analysis.get('source')}")
                    return final_analysis
                else:
                    print("❌ В HTML контакта не найдено.")
        except Exception as e:
            print(f"Ошибка Tavily Extract: {e}")

    elif status == "fail":
        print("❌ Поиск не дал результатов.")

# --- 4. ЗАПУСК ---

if __name__ == "__main__":
    print(f"🚀 ЗАПУСК НА {len(test_freelancers)} ФРИЛАНСЕРОВ")
    
    for i, f in enumerate(test_freelancers):
        print(f"\n>>> {i+1} из {len(test_freelancers)} <<<")
        run_waterfall(f['name'], f['title'], f['country'])
        
        # Пауза, чтобы не спамить API
        time.sleep(2)
        
    print("\n✅ ВСЕ РАБОТЫ ЗАВЕРШЕНЫ.")