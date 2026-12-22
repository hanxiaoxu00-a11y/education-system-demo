# ==================================================================
# core/utils/sendmail.py — 通知邮件
# ==================================================================
# 用途：通过 163 邮件服务发送业务通知。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - SMTP、邮件正文
# 工作原理：
#   1. 按配置构造邮件和收件信息。
#   2. 通过邮件服务器投递消息。
# ==================================================================

import smtplib
from email.mime.text import MIMEText
from config import settings
EMAIL_FROM = settings.EMAIL_FROM
EMAIL_PWD = settings.EMAIL_PWD
EMAIL_HOST = settings.EMAIL_HOST
EMAIL_PORT = settings.EMAIL_PORT

def send_mail_163(text,email_to,subject='学生服务平台通知'):
    msg = MIMEText(text)
    msg['Subject'] = subject
    msg['from'] = EMAIL_FROM
    msg['to'] = email_to
    stmp = smtplib.SMTP()
    stmp.connect(EMAIL_HOST, EMAIL_PORT)
    stmp.login(EMAIL_FROM, EMAIL_PWD)
    stmp.sendmail(EMAIL_FROM, email_to, msg.as_string())
