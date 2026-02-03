import os
load_dotenv()
from dotenv import load_dotenv
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ================== НАСТРОЙКИ ==================
SENDER_EMAIL = os.getenv("GMAIL_SENDER")
SENDER_PASSWORD = os.getenv("GMAIL_PASSWORD")
# ==============================================

def send_job_alert(recipient_email, username, job_title, job_url, pitch_text, budget):
    """
    Отправляет уведомление о заказе на почту.
    """
    subject = f"🚀 Заказ на Workana: {budget} | {job_title}"
    
    # HTML шаблон письма
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 10px; padding: 30px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            
            <div style="text-align: center; margin-bottom: 20px;">
                <h2 style="color: #2c3e50;">Workana Sniper 🔍</h2>
                <p style="color: #7f8c8d;">Мы нашли для вас подходящий заказ</p>
            </div>

            <div style="background-color: #e8f4f8; padding: 15px; border-left: 5px solid #3498db; margin-bottom: 20px;">
                <h3 style="margin: 0 0 10px 0; color: #2980b9;">{job_title}</h3>
                <p style="margin: 0; font-weight: bold; color: #27ae60;">💰 Бюджет: {budget}</p>
            </div>

            <p style="color: #34495e; line-height: 1.6;">Привет, {username}!</p>
            <p style="color: #34495e; line-height: 1.6;">
                Наш ИИ проанализировал этот заказ и подготовил черновик отклика, который поможет тебе выиграть проект:
            </p>
            
            <div style="background-color: #f9f9f9; border: 1px solid #ddd; padding: 15px; border-radius: 5px; font-family: monospace; color: #555;">
                {pitch_text.replace(chr(10), '<br>')}
            </div>

            <div style="margin-top: 30px; text-align: center;">
                <a href="{job_url}" style="background-color: #27ae60; color: #ffffff; padding: 12px 25px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Открыть заказ на Workana</a>
                <p style="margin-top: 15px; font-size: 12px; color: #95a5a6;">Если вы хотите отписаться от этих писем, просто ответьте "STOP" на это письмо.</p>
            </div>
        </div>
    </body>
    </html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Workana Sniper <{os.getenv("GMAIL_SENDER")}>"
    msg["To"] = recipient_email

    part = MIMEText(html_body, "html")
    msg.attach(part)

    try:
        server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        server.login(os.getenv("GMAIL_SENDER"), os.getenv("GMAIL_PASSWORD"))
        server.sendmail(os.getenv("GMAIL_SENDER"), recipient_email, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"❌ Ошибка отправки Email ({recipient_email}): {e}")
        return False
