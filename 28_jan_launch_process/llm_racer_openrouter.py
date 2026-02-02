import asyncio
import aiohttp
import json

API_KEY = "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"

# Приоритет моделей: Китайские (дешевые) -> Западные (бэкап)
CANDIDATE_MODELS = [
    "deepseek/deepseek-chat",               
    "qwen/qwen-2.5-72b-instruct:free",     
    "zhipuai/glm-4-flash:free",            
    "meta-llama/llama-3-8b-instruct:free", 
    "openai/gpt-4o-mini"                   
]

TIMEOUT_PER_MODEL = 8 

class LLMRacer:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    async def generate_pitch(self, job_title, job_description, user_profile_text, workana_url, language="en"):
        """
        Генерация ПИТЧА.
        !!! ДОБАВЛЕН ПАРАМЕТР workana_url !!!
        """
        
        # Определяем язык
        lang_map = {
            "pt": "PORTUGUÊS",
            "es": "ESPAÑOL",
            "en": "ENGLISH"
        }
        target_lang = lang_map.get(language, "ENGLISH")

        # ОБНОВЛЕННЫЙ ПРОМПТ (с просьбой вставить ссылку)
        system_prompt = f"""
        Ты профессиональный фрилансер. Пиши отклик (Proposal) на языке {target_lang}.
        
        СТРОГАЯ СТРУКТУРА ОТКЛИКА:
        
        1. [Понимание]: В 1 предложении покажи, что ты точно понял суть проблемы клиента.
        2. [Опыт + Доказательство]: Напиши 1-2 предложения о своем релевантном опыте, используя информацию ниже.
        3. [Call to Action]: Предложи следующий шаг.
        
        ВАЖНО: В пункте 2 обязательно вставь ссылку на портфолио: {workana_url}
        
        Данные о фрилансере (Опыт): {user_profile_text}
        """
        
        user_message = f"PROJECT TITLE: {job_title}\nDESCRIPTION: {job_description}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "Workana Sniper"
        }

        payload_template = {
            "model": "", 
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "max_tokens": 300,
            "temperature": 0.7
        }

        # ЛОГИКА ГОНКИ
        for model_name in CANDIDATE_MODELS:
            print(f"🏎 Пробуем модель: {model_name}...")
            
            payload = payload_template.copy()
            payload["model"] = model_name

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        self.base_url, 
                        headers=headers, 
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=TIMEOUT_PER_MODEL)
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            content = data['choices'][0]['message']['content']
                            print(f"✅ Победитель: {model_name}")
                            return content, model_name
                        else:
                            continue
                            
            except asyncio.TimeoutError:
                print(f"⏱ Тайм-аут ({model_name}). Переходим к следующей...")
                continue
            except Exception as e:
                continue

        return None, None 