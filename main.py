from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parent / 'static'
from fastapi.openapi.utils import get_openapi          # 新增（Dify 端点用）

# ============ 同事的模块 ============
from utils.init_data import init_database
from api.sys_user_api import sys_user_router
from api.student_agent_api import student_agent_router
from api.crm_lead_api import crm_lead_router
from api.employee_daily_report_api import employee_daily_report_router
from api.customer_service_api import customer_service_router
from api.report_api import report_router

# ============ 你的模块 ============
from api import api_contact_hxx
from api import api_student_score_hxx
from api import api_student_leave_hxx
from api import api_student_feedback_hxx
from api import api_daily_report_hxx
from api.employee_agent_api import router as employee_agent_router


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
app.include_router(student_agent_router, prefix='/student_agent', tags=["学生智能助手  |  丘桦东"])
app.include_router(sys_user_router, prefix='/sys/user', tags=["用户管理"])
app.include_router(report_router, prefix='/report', tags=["智能报告  |  全域经营分析"])
app.include_router(crm_lead_router, prefix='/crm_lead', tags=["意向客户管理模块  |  企业智能助手"])
app.include_router(employee_daily_report_router, prefix='/employee_daily_report', tags=["员工日报管理模块  |  企业智能助手"])
app.include_router(customer_service_router, prefix='/customer_service', tags=["客服Agent  |  留学课程活动"])

app.include_router(api_contact_hxx.router)
app.include_router(api_student_score_hxx.router)
app.include_router(api_student_leave_hxx.router)
app.include_router(api_student_feedback_hxx.router)
app.include_router(api_daily_report_hxx.router)
app.include_router(employee_agent_router)


@app.get("/", include_in_schema=False)
def root():
    """平台首页：移动端优先的轻量前端（智能报告中心 + 三大助手预留入口）"""
    return FileResponse(STATIC_DIR / 'index.html')


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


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

# 启动时检查库/表/测试数据, 缺失则自动创建, 已存在则不做任何操作
init_database()


if __name__ == "__main__":
    import os
    from datetime import date, timedelta

    from report.weekly_feedback import send_weekly_report
    from report.daily_summary import send_summary

    # ======================================================================
    # 新增：运行 main.py 就直接发这三份邮件（不需要任何环境变量）
    # ======================================================================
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
    # ======================================================================
    # 新增结束
    # ======================================================================

    import uvicorn
    # host 用 0.0.0.0，这样 Dify 容器才能通过 host.docker.internal 访问到
    uvicorn.run(app, host="0.0.0.0", port=8000)
