import streamlit as st
import sqlite3

st.set_page_config(
    page_title="Workana Sniper",
    page_icon="🎯",
    layout="centered"
)

st.title("🚀 Workana Sniper Bot")
st.markdown("### Получай заказы первыми и зарабатывай больше.")

# Блок Цены
col1, col2, col3 = st.columns(3)

with col1:
    st.info("**Базовый**")
    st.write("Уведомления в Telegram")
    st.markdown("**$9.99 / мес**")

with col2:
    st.success("**Профи**")
    st.write("Авто-отправка + Аналитика")
    st.markdown("**$29.99 / мес**")

with col3:
    st.warning("**Агентство**")
    st.write("Несколько аккаунтов")
    st.markdown("**$99.99 / мес**")

st.markdown("---")

# Блок "Как начать" (Для колд-аутрича)
st.subheader("📲 Как начать получать заказы?")

st.markdown("""
1. **Подпишись на бота в Telegram:**
   Нажми кнопку ниже, чтобы бот запомнил тебя и начал искать заказы.
   
   [🚀 Запустить бота в Telegram](https://t.me/ВАШ_БОТ_ЮЗЕРНЕЙМ/start)
   
2. **Настройте фильтры:**
   Укажите свои навыки (Shopify, Python) и минимальный бюджет.
   
3. **Ждите уведомлений:**
   Бот пришлет заказ, когда он появится на Workana.
""")

# Статистика (Берем из базы)
conn = sqlite3.connect('workana_sniper.db')
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM users")
total_users = cursor.fetchone()[0]
conn.close()

st.metric("Активных пользователей", total_users)
st.metric("Заказов обработано сегодня", "142") # Плейсхолдер