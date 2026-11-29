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


# if __name__ == "__main__":
#     # 单独测发邮件用
#     send_mail(
#         to_addr="hanxiaoxu00@hotmail.com",
#         subject="【测试】邮件通道验证",
#         html_body="<h3>这是一封测试邮件</h3><p>如果收到，说明 SMTP 配置正确。</p>",
#     )
#     print("发送成功")