# ==================================================================
# scheduler/send_reports.py — 报告发送入口
# ==================================================================
# 用途：一次运行发送昨日日报汇总、上周周报汇总和投诉周报。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 自然周、报告投递
# 工作原理：
#   1. 计算昨天和上一自然周的起止日期。
#   2. 分别调用两次 send_summary 和一次 send_weekly_report。
# ==================================================================

"""手工或定时执行，启动 Web 服务时不发送邮件。"""
from datetime import date, timedelta

def run():
    from services.reports.weekly_feedback import send_weekly_report
    from services.reports.daily_summary import send_summary
    yesterday = date.today() - timedelta(days=1)
    send_summary(yesterday, yesterday, "day")
    sunday = date.today() - timedelta(days=date.today().weekday() + 1)
    send_summary(sunday - timedelta(days=6), sunday, "week")
    send_weekly_report()
if __name__ == "__main__":
    run()
