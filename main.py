from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi          # ← 新增（Dify 端点用）

# ============ 同事的模块 ============
from utils.init_data import init_database
from api.sys_user_api import sys_user_router
# from api.student_agent_api import student_agent_router   # ← 如果同事有这个文件，取消注释

# ============ 你的模块 ============
from api import api_contact_hxx
from api import api_student_score_hxx
from api import api_student_leave_hxx
from api import api_student_feedback_hxx
from api import api_daily_report_hxx


app = FastAPI(
    title='学生留学平台',
    description='提供客户智能助手,企业智能助手,学生智能助手',
    version='1.0.0',
)

# 允许 Dify / 前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ 注册路由 ============
# app.include_router(student_agent_router, prefix='/student_agent', tags=["学生智能助手  |  丘桦东"])   # ← 同事的，文件存在才开
app.include_router(sys_user_router, prefix='/sys/user', tags=["用户管理"])                             # ← 同事的

app.include_router(api_contact_hxx.router)                                                              # ← 你的
app.include_router(api_student_score_hxx.router)                                                        # ← 你的
app.include_router(api_student_leave_hxx.router)                                                        # ← 你的
app.include_router(api_student_feedback_hxx.router)                                                     # ← 你的
app.include_router(api_daily_report_hxx.router)                                                         # ← 你的（扩展）


@app.get("/")
def root():
    return {"message": "服务已启动", "docs": "/docs"}


# ============ 专门给 Dify 用的 Schema 端点（同事的） ============
@app.get("/dify/sysuser_openapi.json", include_in_schema=False)
async def dify_openapi():
    return get_openapi(
        title="Dify Custom Tools",
        version="1.0.0",
        description="仅供 Dify 调用的工具集合",
        routes=sys_user_router.routes,
        openapi_version="3.0.2",
    )


# 启动时检查库/表/测试数据（同事的）
init_database()


if __name__ == "__main__":
    import os
    from datetime import date, timedelta

    # 演示时启动就发邮件（默认开启；如不想发，设置环境变量 SEND_REPORT_ON_START=0）
    if os.getenv("SEND_REPORT_ON_START", "1") == "1":
        from report.weekly_feedback import send_weekly_report
        from report.daily_summary import send_summary

        today = date.today()

        # ① 昨天的日报汇总
        yesterday = today - timedelta(days=1)
        send_summary(yesterday, yesterday, "day")

        # ② 上周的周报汇总（上周一到上周日）
        last_sunday = today - timedelta(days=1)
        last_monday = last_sunday - timedelta(days=6)
        send_summary(last_monday, last_sunday, "week")

        # ③ 投诉周报
        send_weekly_report()

    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)