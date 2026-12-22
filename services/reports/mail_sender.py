# ==================================================================
# services/reports/mail_sender.py — 报告邮件发送
# ==================================================================
# 用途：通过 SMTP 投递 HTML 报告。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - SMTP、SSL、STARTTLS
# 工作原理：
#   1. 设置主题、发件人和收件人，按端口选择加密方式。
#   2. 登录邮件服务器并发送，结束时关闭连接。
# ==================================================================

import smtplib
from email.header import Header
from email.mime.text import MIMEText
from email.utils import formataddr
from config import settings

def send_mail(to_addr: str, subject: str, html_body: str):
    """发送 HTML 邮件（QQ 邮箱 465 端口走 SSL）"""
    msg = MIMEText(html_body, "html", "utf-8")
    msg["Subject"] = Header(subject, "utf-8")
    msg["From"] = formataddr(("学生综管系统", settings.EMAIL_FROM))
    msg["To"] = to_addr
    if settings.EMAIL_PORT == 465:
        server = smtplib.SMTP_SSL(settings.EMAIL_HOST, settings.EMAIL_PORT, timeout=20)
    else:
        server = smtplib.SMTP(settings.EMAIL_HOST, settings.EMAIL_PORT, timeout=20)
        server.starttls()
    try:
        server.login(settings.EMAIL_FROM, settings.EMAIL_PWD)
        server.sendmail(settings.EMAIL_FROM, [to_addr], msg.as_string())
    finally:
        server.quit()
