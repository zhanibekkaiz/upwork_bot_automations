import pandas as pd
import os
import base64
import json
import re
import time
from openai import OpenAI

# --- НАСТРОЙКИ ---
API_KEY = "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"
# ВОЗВРАЩАЕМСЯ СТАБИЛЬНАЯ МОДЕЛЬ (чтобы избежать ошибок 404)
MODEL_NAME = "perplexity/sonar"

# ПУТИ
BASE_DIR = "Workana Freelancers"
INPUT_CSV = os.path.join(BASE_DIR, "master_leads.csv")
OUTPUT_CSV = os.path.join(BASE_DIR, "master_leads_enriched.csv")

# НАСТРОЙКИ
START_INDEX = 0      
LIMIT = 4            

def encode_image(image_path):
    """Читает фото и переводит в base64"""
    try:
        full_path = os.path.join(BASE_DIR, image_path)
        with open(full_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    except Exception as e:
        return None

def get_prompts(row):
    name = row.get('Name', '')
    title = row.get('Title', '')
    country = row.get('Country', '')
    
    # Достаем первую букву фамилии
    surname_initial = ""
    parts = name.split()
    if len(parts) > 2:
        surname_initial = parts[-1].replace(".", "")

    is_brazil = "Brasil" in country or "Brazil" in country
    
    if is_brazil:
        # БЕЗОПАСНЫЙ ПРОМПТ (Никаких под запретами)
        prompt_text = f"""
        Você é um recrutador.
        Preciso verificar se este profissional tem perfis em LinkedIn, GitHub, Instagram.
        
        DADOS:
        Nome: "{name}"
        Título: "{title}"
        País: "{country}"
        
        INSTRUÇÕES:
        1. Use a FOTO para garantir que é a pessoa certa.
        2. Gere hipóteses de sobrenomes comuns para Brasil (Silva, Santos, etc).
        3. Pesquise por essas combinações no Google.
        4. Se encontrar, retorne o link em JSON.
        
        SAÍDA (Apenas JSON):
        {{
          "linkedin": "URL",
          "github": "URL",
          "instagram": "URL",
          "email": "email@exemplo.com",
          "whatsapp": "5511999999999",
          "other": "URL"
        }}
        """
    else:
        # Испанский
        prompt_text = f"""
        Recruiter verification for "{name}", Title: "{title}", Country: "{country}".
        Search profiles (LinkedIn, GitHub, Instagram) using photo.
        Use common surnames.
        Return JSON: {{"linkedin": "...", "github": "...", "instagram": "...", "email": "...", "whatsapp": "..."}}
        """
    
    return prompt_text, is_brazil

def extract_json_fallback(text):
    data = {"linkedin": "", "instagram": "", "facebook": "", "github": "", "behance": "", "email": "", "whatsapp": ""}
    url_pattern = R'https?://[^\s,']+'  # Refined regex
    urls = re.findall(url_pattern, text)
    
    for url in urls:
        if "linkedin.com/in" in url: data["linkedin"] = url
        elif "linkedin.com" in url: data["linkedin"] = url
        elif "github.com" in url: data["github"] = url
        elif "behance.net" in url: data["behanse"] = url
        elif "instagram.com" in url: data["instagram"] = url
        elif "facebook.com" in url: data["facebook"] = url
        elif "wa.me" in url: data["whatsapp"] = url
    
    email_pattern = R'[\w\.-]+@[\w\.-]+\.\w+'
    emails = re.findall(email_pattern, text)
    if emails: data["email"] = emails[0]
    return data

async def main():
    if not os.path.exists(INPUT_CSV):
        print(f"[!] Файл не найден: {INPUT_CSV}")
        return

    if os.path.exists(OUTPUT_CSV):
        print(f"[*] Обновляю файл: {OUTPUT_CSV}")
        df = pd.read_csv(OUTPUT_CSV)
    else:
        print(f"[*] Создаю новый файл.")
        df = pd.read_csv(INPUT_CSV)
        for col in ['LinkedIn', 'Instagram', 'Facebook', 'GitHub', 'Behance', 'Email', 'WhatsApp', 'Sonar_Raw_Response']:
            if col not in df.columns:
                df[col] = ""

    total_rows = len(df)
    if START_INDEX >= total_rows: return
    end_index = min(START_INDEX + LIMIT, total_rows)
    
    print(f"[*] ЗАПУСК V9 (Безопасная модель, чистый код)")
    print(f"[*] Профили: {START_INDEX} - {end_index}")

    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=API_KEY)

    for i in range(START_INDEX, end_index):
        row = df.iloc[i]
        name = row['Name']
        print(f"\n[{i+1}/{total_rows}] {name}...")
        
        # Проверка на Resume
        if pd.notna(row.get('Sonar_Raw_Response')) and row.get('Sonar_Raw_Response') != "":
            print("   ⏭️ Уже обработано.")
            continue

        photo_base64 = encode_image(row['Photo_Path'])
        if not photo_base64:
            print(f"   [!] Нет фото.")
            continue

        prompt_text, is_brazil = get_prompts(row)
        
        messages = [{"role": "user", "content": [{"type": "text", "text": prompt_text}]}]
        if photo_base64:
            messages[0]["content"].append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{photo_base64}"}})

        try:
            start_time = time.time()
            # ВАЖНО: Добавил await (асинхронная функция)
            completion = await client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                max_tokens=1024
            )
            duration = time.time() - start_time
            raw_response = completion.choices[0].message.content
            df.at[i, 'Sonar_Raw_Response'] = raw_response
            
            # Парсинг
            try:
                json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
                if json_match:
                    json_data = json.loads(json_match.group())
                    df.at[i, 'LinkedIn'] = json_data.get('linkedin', '')
                    df.at[i, 'Instagram'] = json_data.get('instagram', '')
                    df.at[i, 'Facebook'] = json_data.get('facebook', '')
                    df.at[i, 'GitHub'] = json_data.get('github', '')
                    df.at[i, 'Behance'] = json_data.get('behance', '')
                    df.at[i, 'Email'] = json_data.get('email', '')
                    df.at[i, 'WhatsApp'] = json_data.get('whatsapp', '')
                    print(f"   ✅ JSON OK ({duration:.1f}s)")
                else:
                    print(f"   ⚠️ Нет JSON, ищу ссылки...")
                    fallback_data = extract_json_fallback(raw_response)
                    df.at[i, 'LinkedIn'] = fallback_data['linkedin']
                    df.at[i, 'Instagram'] = fallback_data['instagram']
                    df.at[i, 'Email'] = df.at[i, 'Email'] = fallback_data['email']
                    df.at[i, 'WhatsApp'] = df.at[i, 'WhatsApp'] = fallback_data['whatsapp']

            except Exception as e:
                print(f"   [!] Ошибка парсинга: {e}")

        except Exception as e:
            print(f"   ❌ Ошибка API: {e}")
            df.at[i, 'Sonar_Raw_Response'] = f"Error: {e}"

        # Сохраняем каждый раз
        df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')

    print(f"\n🎉 ГОТОВО! Проверьте файл.")

if __name__ == "__main__":
    asyncio.run(main())