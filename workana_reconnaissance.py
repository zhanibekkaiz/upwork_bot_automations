#!/usr/bin/env python3
"""
Workana Reconnaissance Script
Проверяет API возможности, барьеры и собирает данные фрилансеров с Workana.
"""

import asyncio
import json
import time
import random
import csv
from datetime import datetime
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin

import requests
from playwright.async_api import async_playwright, BrowserContext, Page
from bs4 import BeautifulSoup

# --- КОНФИГУРАЦИЯ ---
API_BASE_URL = "https://www.workana.com"
JOBS_API_URL = "https://www.workana.com/jobs?language=en&page={page}"
FREELANCERS_URL = "https://www.workana.com/en/freelancers?page={page}"
OUTPUT_DIR = "workana_recon"
MAX_PAGES_TO_TEST = 3
REQUEST_DELAY = 2  # секунды между запросами

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
}

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def save_json(data: Any, filename: str) -> None:
    """Сохраняет данные в JSON файл."""
    import os
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = f"{OUTPUT_DIR}/{filename}"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"   ✅ Данные сохранены в {filepath}")

def save_csv(data: List[Dict], filename: str) -> None:
    """Сохраняет данные в CSV файл."""
    import os
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = f"{OUTPUT_DIR}/{filename}"
    if not data:
        print(f"   ⚠️ Нет данных для сохранения в {filepath}")
        return
    
    keys = data[0].keys()
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)
    print(f"   ✅ CSV сохранен в {filepath} ({len(data)} записей)")

# --- ПРОВЕРКА API И БАРЬЕРОВ ---
async def test_api_access() -> Dict[str, Any]:
    """Проверяет доступность API и наличие барьеров."""
    print("🔍 ПРОВЕРКА API И БАРЬЕРОВ WORKANA")
    results = {
        "api_jobs_accessible": False,
        "api_freelancers_accessible": False,
        "requires_auth": False,
        "has_captcha": False,
        "has_cloudflare": False,
        "rate_limiting": False,
        "blocked": False,
        "details": {}
    }
    
    # Тест API проектов
    print("   - Тестирую API проектов...")
    try:
        response = requests.get(JOBS_API_URL.format(page=1), headers=HEADERS, timeout=10)
        if response.status_code == 200:
            try:
                data = response.json()
                if "results" in data:
                    results["api_jobs_accessible"] = True
                    results["details"]["jobs_api_sample"] = data.get("results", {}).get("results", [])[:2]
                    print(f"      OK API проектов доступно, статус {response.status_code}")
                else:
                    print(f"      ⚠️ API ответил, но структура неожиданная")
            except json.JSONDecodeError:
                print(f"      ❌ Ответ не JSON (возможно HTML)")
        elif response.status_code == 403 or response.status_code == 429:
            results["rate_limiting"] = True
            print(f"      ⚠️ Rate limiting или доступ запрещен: {response.status_code}")
        else:
            print(f"      ❌ API проектов недоступно: {response.status_code}")
    except Exception as e:
        print(f"      ❌ Ошибка при запросе API проектов: {e}")
    
    # Тест страницы фрилансеров
    print("   - Тестирую страницу фрилансеров...")
    try:
        response = requests.get(FREELANCERS_URL.format(page=1), headers=HEADERS, timeout=10)
        if response.status_code == 200:
            results["api_freelancers_accessible"] = True
            print(f"      ✅ Страница фрилансеров доступна, статус {response.status_code}")
            
            # Проверяем на наличие капчи или Cloudflare
            if "cloudflare" in response.text.lower() or "cf-challenge" in response.text:
                results["has_cloudflare"] = True
                print("      ⚠️ Обнаружен Cloudflare")
            if "recaptcha" in response.text.lower() or "g-recaptcha" in response.text:
                results["has_captcha"] = True
                print("      ⚠️ Обнаружена капча")
            if "login" in response.text.lower() and "password" in response.text.lower():
                results["requires_auth"] = True
                print("      ⚠️ Требуется авторизация")
        else:
            print(f"      ❌ Страница фрилансеров недоступна: {response.status_code}")
    except Exception as e:
        print(f"      ❌ Ошибка при запросе страницы фрилансеров: {e}")
    
    # Проверка через Playwright на наличие динамических барьеров
    print("   - Проверяю динамические барьеры через браузер...")
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=HEADERS["User-Agent"])
            page = await context.new_page()
            
            await page.goto(FREELANCERS_URL.format(page=1), wait_until="domcontentloaded", timeout=15000)
            
            # Проверка на капчу
            captcha_selectors = [
                'iframe[src*="recaptcha"]',
                'iframe[src*="hcaptcha"]',
                'div.g-recaptcha',
                'div.h-captcha',
                'div[data-sitekey]'
            ]
            for selector in captcha_selectors:
                if await page.query_selector(selector):
                    results["has_captcha"] = True
                    print(f"      ⚠️ Обнаружена капча ({selector})")
                    break
            
            # Проверка на Cloudflare
            if await page.query_selector('#challenge-form, .cf-browser-verification, #cf-challenge-running'):
                results["has_cloudflare"] = True
                print("      ⚠️ Обнаружен Cloudflare challenge")
            
            # Проверка на блокировку
            content = await page.content()
            if "blocked" in content.lower() or "access denied" in content.lower():
                results["blocked"] = True
                print("      ⚠️ Страница заблокирована")
            
            await browser.close()
    except Exception as e:
        print(f"      ⚠️ Ошибка при проверке через браузер: {e}")
    
    return results

# --- СБОР ДАННЫХ С ПРОЕКТОВ ---
async def collect_jobs_data(max_pages: int = 3) -> List[Dict]:
    """Собирает данные о проектах через API."""
    print(f"\n📊 СБОР ДАННЫХ С ПРОЕКТОВ (макс. {max_pages} страниц)")
    all_jobs = []
    
    for page_num in range(1, max_pages + 1):
        print(f"   - Страница {page_num}...")
        try:
            response = requests.get(JOBS_API_URL.format(page=page_num), headers=HEADERS, timeout=10)
            if response.status_code != 200:
                print(f"      ❌ Ошибка {response.status_code}, прерываю")
                break
            
            data = response.json()
            jobs = data.get("results", {}).get("results", [])
            if not jobs:
                print(f"      ⚠️ Нет данных на странице {page_num}")
                break
            
            for job in jobs:
                # Очищаем HTML теги из заголовка
                title_html = job.get("title", "")
                soup = BeautifulSoup(title_html, "html.parser")
                title_clean = soup.get_text().strip()
                
                # Извлекаем страну из HTML
                country_html = job.get("country", "")
                country_soup = BeautifulSoup(country_html, "html.parser")
                country_text = country_soup.get_text().strip() if country_html else ""
                
                job_data = {
                    "slug": job.get("slug", ""),
                    "title": title_clean,
                    "author": job.get("authorName", ""),
                    "description": job.get("description", ""),
                    "budget": job.get("budget", ""),
                    "country": country_text,
                    "rating": job.get("rating", {}).get("value", "0.00"),
                    "posted_date": job.get("postedDate", ""),
                    "total_bids": job.get("totalBids", ""),
                    "skills": [skill.get("anchorText", "") for skill in job.get("skills", [])],
                    "is_hourly": job.get("isHourly", False),
                    "has_verified_payment": job.get("hasVerifiedPaymentMethod", False),
                    "url": f"https://www.workana.com/job/{job.get('slug', '')}"
                }
                all_jobs.append(job_data)
            
            print(f"      OK Добавлено {len(jobs)} проектов")
            
            # Пауза между запросами
            await asyncio.sleep(REQUEST_DELAY + random.uniform(0.5, 1.5))
            
        except Exception as e:
            print(f"      ❌ Ошибка при обработке страницы {page_num}: {e}")
            break
    
    print(f"   Всего собрано проектов: {len(all_jobs)}")
    return all_jobs

# --- СБОР ДАННЫХ С ПРОФИЛЕЙ ФРИЛАНСЕРОВ ---
async def collect_freelancers_data(max_pages: int = 2) -> List[Dict]:
    """Собирает данные о фрилансерах через парсинг HTML."""
    print(f"\n👥 СБОР ДАННЫХ С ПРОФИЛЕЙ ФРИЛАНСЕРОВ (макс. {max_pages} страниц)")
    all_freelancers = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=HEADERS["User-Agent"])
        page = await context.new_page()
        
        for page_num in range(1, max_pages + 1):
            print(f"   - Страница фрилансеров {page_num}...")
            url = FREELANCERS_URL.format(page=page_num)
            
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(3000)  # Ждем загрузки контента
                
                # Получаем HTML и парсим
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")
                
                # Ищем карточки фрилансеров (селекторы могут измениться)
                freelancer_cards = soup.select(".worker-item, .freelancer-card, .profile-card, .result-item")
                
                if not freelancer_cards:
                    # Попробуем альтернативные селекторы
                    freelancer_cards = soup.select("[data-testid='freelancer-card'], .user-card, .freelancer-item")
                
                if not freelancer_cards:
                    print(f"      ⚠️ Не найдены карточки фрилансеров на странице {page_num}")
                    # Сохраняем HTML для отладки
                    with open(f"{OUTPUT_DIR}/freelancers_page_{page_num}.html", "w", encoding="utf-8") as f:
                        f.write(html)
                    break
                
                print(f"      OK Найдено {len(freelancer_cards)} карточек")
                
                for card in freelancer_cards[:10]:  # Ограничимся 10 на странице для теста
                    try:
                        # Извлекаем данные (селекторы могут отличаться)
                        name_elem = card.select_one(".name, .username, h3, h4")
                        name = name_elem.get_text().strip() if name_elem else "N/A"
                        
                        title_elem = card.select_one(".title, .specialty, .profession")
                        title = title_elem.get_text().strip() if title_elem else "N/A"
                        
                        country_elem = card.select_one(".country, .location, [data-country]")
                        country = country_elem.get_text().strip() if country_elem else "N/A"
                        
                        rating_elem = card.select_one(".rating, .stars, [data-rating]")
                        rating = rating_elem.get_text().strip() if rating_elem else "N/A"
                        
                        hourly_rate_elem = card.select_one(".hourly-rate, .rate, .price")
                        hourly_rate = hourly_rate_elem.get_text().strip() if hourly_rate_elem else "N/A"
                        
                        profile_link_elem = card.select_one("a[href*='/freelancer/'], a[href*='/profile/']")
                        profile_url = urljoin(API_BASE_URL, profile_link_elem["href"]) if profile_link_elem else "N/A"
                        
                        skills_elements = card.select(".skill-tag, .tag, .badge")
                        skills = [skill.get_text().strip() for skill in skills_elements[:5]]
                        
                        freelancer_data = {
                            "name": name,
                            "title": title,
                            "country": country,
                            "rating": rating,
                            "hourly_rate": hourly_rate,
                            "profile_url": profile_url,
                            "skills": skills,
                            "source_page": page_num
                        }
                        all_freelancers.append(freelancer_data)
                        
                    except Exception as e:
                        print(f"      ⚠️ Ошибка при парсинге карточки: {e}")
                        continue
                
                # Пауза между страницами
                await asyncio.sleep(REQUEST_DELAY + random.uniform(1, 3))
                
            except Exception as e:
                print(f"      ❌ Ошибка при обработке страницы {page_num}: {e}")
                break
        
        await browser.close()
    
    print(f"   Всего собрано фрилансеров: {len(all_freelancers)}")
    return all_freelancers

# --- ПРОВЕРКА ДАННЫХ С ПРОФИЛЯ ФРИЛАНСЕРА ---
async def inspect_freelancer_profile(profile_url: str) -> Dict[str, Any]:
    """Инспектирует конкретный профиль фрилансера для понимания доступных данных."""
    print(f"\n🔍 ИНСПЕКЦИЯ ПРОФИЛЯ ФРИЛАНСЕРА: {profile_url}")
    profile_data = {
        "url": profile_url,
        "public_data_available": False,
        "contact_info_available": False,
        "portfolio_available": False,
        "skills": [],
        "details": {}
    }
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=HEADERS["User-Agent"])
        page = await context.new_page()
        
        try:
            await page.goto(profile_url, wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(2000)
            
            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            
            # Проверяем наличие публичных данных
            profile_sections = [
                ("name", ".profile-name, h1, .user-name"),
                ("title", ".profile-title, .headline, .profession"),
                ("description", ".profile-description, .bio, .about"),
                ("skills", ".skills-list, .expertise-tags, .tags"),
                ("portfolio", ".portfolio-items, .work-samples, .projects"),
                ("contact", ".contact-info, .email, .phone, .website"),
                ("reviews", ".reviews, .testimonials, .feedback")
            ]
            
            for field, selector in profile_sections:
                elements = soup.select(selector)
                if elements:
                    profile_data["details"][field] = elements[0].get_text().strip()[:200] if elements[0].get_text().strip() else "Found but empty"
                else:
                    profile_data["details"][field] = "Not found"
            
            # Определяем доступность данных
            if profile_data["details"]["name"] != "Not found":
                profile_data["public_data_available"] = True
            
            if any("@" in profile_data["details"].get(field, "") or "http" in profile_data["details"].get(field, "") 
                   for field in ["contact", "website"]):
                profile_data["contact_info_available"] = True
            
            if profile_data["details"]["portfolio"] != "Not found":
                profile_data["portfolio_available"] = True
            
            # Извлекаем навыки
            skills_elements = soup.select(".skill-tag, .tag, .badge, .expertise-item")
            profile_data["skills"] = [skill.get_text().strip() for skill in skills_elements[:10]]
            
            # Делаем скриншот для анализа
            screenshot_path = f"{OUTPUT_DIR}/profile_inspect.png"
            await page.screenshot(path=screenshot_path)
            profile_data["screenshot"] = screenshot_path
            
            print(f"      OK Профиль проинспектирован")
            print(f"        - Публичные данные: {'Да' if profile_data['public_data_available'] else 'Нет'}")
            print(f"        - Контакты: {'Да' if profile_data['contact_info_available'] else 'Нет'}")
            print(f"        - Портфолио: {'Да' if profile_data['portfolio_available'] else 'Нет'}")
            print(f"        - Навыков найдено: {len(profile_data['skills'])}")
            
        except Exception as e:
            print(f"      ❌ Ошибка при инспекции профиля: {e}")
            profile_data["error"] = str(e)
        
        await browser.close()
    
    return profile_data

# --- ОСНОВНАЯ ФУНКЦИЯ ---
async def main():
    print("=" * 60)
    print("WORKANA RECONNAISSANCE SCRIPT")
    print("=" * 60)
    
    import os
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 1. Проверка API и барьеров
    barriers = await test_api_access()
    save_json(barriers, "barriers_check.json")
    print(f"\n📋 РЕЗУЛЬТАТЫ ПРОВЕРКИ БАРЬЕРОВ:")
    for key, value in barriers.items():
        if key != "details":
            print(f"   - {key}: {value}")
    
    # 2. Сбор данных проектов
    if barriers.get("api_jobs_accessible"):
        jobs_data = await collect_jobs_data(max_pages=MAX_PAGES_TO_TEST)
        save_json(jobs_data, "jobs_data.json")
        save_csv(jobs_data, "jobs_data.csv")
    else:
        print("\n⚠️ API проектов недоступно, пропускаем сбор данных проектов")
        jobs_data = []
    
    # 3. Сбор данных фрилансеров
    if barriers.get("api_freelancers_accessible") and not barriers.get("blocked"):
        freelancers_data = await collect_freelancers_data(max_pages=2)
        save_json(freelancers_data, "freelancers_data.json")
        save_csv(freelancers_data, "freelancers_data.csv")
        
        # 4. Инспекция одного профиля для детального анализа
        if freelancers_data:
            sample_profile = freelancers_data[0].get("profile_url")
            if sample_profile and sample_profile != "N/A":
                profile_analysis = await inspect_freelancer_profile(sample_profile)
                save_json(profile_analysis, "profile_analysis.json")
    else:
        print("\n⚠️ Страница фрилансеров недоступна или заблокирована")
    
    # 5. Генерация отчета
    report = {
        "timestamp": datetime.now().isoformat(),
        "barriers_check": barriers,
        "jobs_collected": len(jobs_data),
        "freelancers_collected": len(freelancers_data) if 'freelancers_data' in locals() else 0,
        "recommendations": []
    }
    
    # Рекомендации
    if barriers.get("has_captcha"):
        report["recommendations"].append("Использовать headless браузер с обходом капчи через сервисы типа 2captcha")
    if barriers.get("rate_limiting"):
        report["recommendations"].append("Добавить случайные задержки между запросами и ротацию User-Agent")
    if barriers.get("requires_auth"):
        report["recommendations"].append("Требуется авторизация - возможно, нужны куки сессии")
    if barriers.get("api_jobs_accessible"):
        report["recommendations"].append("API проектов доступно - можно собирать данные о заказах")
    if barriers.get("api_freelancers_accessible"):
        report["recommendations"].append("Страница фрилансеров доступна - можно парсить HTML")
    
    save_json(report, "recon_report.json")
    
    print("\n" + "=" * 60)
    print("OK РАЗВЕДКА ЗАВЕРШЕНА")
    print("=" * 60)
    print(f"\n📊 ИТОГИ:")
    print(f"   - Проверено барьеров: {len(barriers)}")
    print(f"   - Собрано проектов: {len(jobs_data)}")
    print(f"   - Собрано фрилансеров: {len(freelancers_data) if 'freelancers_data' in locals() else 0}")
    print(f"   - Отчеты сохранены в папке '{OUTPUT_DIR}/'")
    print(f"\n🎯 РЕКОМЕНДАЦИИ:")
    for i, rec in enumerate(report["recommendations"], 1):
        print(f"   {i}. {rec}")

if __name__ == "__main__":
    asyncio.run(main())