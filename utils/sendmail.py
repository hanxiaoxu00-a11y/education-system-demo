import smtplib
from email.mime.text import MIMEText
import random

from config import settings

EMAIL_FROM = settings.EMAIL_FROM
EMAIL_PWD = settings.EMAIL_PWD
EMAIL_HOST = settings.EMAIL_HOST
EMAIL_PORT = settings.EMAIL_PORT

r = random.randint(1000,9999)

def send_mail_163(text,email_to,subject='学生服务平台通知'):

    # 初始化邮箱的格式
    msg = MIMEText(text)
    msg['Subject'] = subject
    # 创建发件人对象
    msg['from'] = EMAIL_FROM
    # 创建收件人
    msg['to'] = email_to
    # 创建发邮件服务的对象
    stmp = smtplib.SMTP()
    # 定义发邮件服务的对象的地址和端口
    stmp.connect(EMAIL_HOST, EMAIL_PORT)
    # 定义用户的用户名和授权码
    stmp.login(EMAIL_FROM, EMAIL_PWD)
    stmp.sendmail(EMAIL_FROM, email_to, msg.as_string())

if __name__ == '__main__':


    print("即将开始发邮件")
    text = str(random.randint(100000, 999999))
    send_mail_163(text, EMAIL_FROM)
    print("验证码发送成功")

    new_text = str(input("请输入你收到的验证码"))

    if text == new_text:
        print("验证通过")
    else:
        print("对不起")
    pass

