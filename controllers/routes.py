# ==================================================================
# controllers/routes.py — 路由装配
# ==================================================================
# 用途：统一注册用户、学生和员工接口及访问条件。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - APIRouter、Depends、访问控制
# 工作原理：
#   1. 为学生接口挂载 student_access，为员工路由组挂载 employee。
#   2. 合并各路由器，供 main.py 注册。
# ==================================================================

from fastapi import APIRouter, Depends
from core.auth import employee, student_access
from controllers.sys_user_api import sys_user_router
from controllers.student_agent_api import student_agent_router
from controllers.crm_lead_api import crm_lead_router
from controllers.employee_daily_report_api import employee_daily_report_router
from controllers.customer_service_api import customer_service_router
from controllers.report_api import report_router
from controllers import contact, student_score, student_leave, student_feedback, daily_report
from controllers.employee_agent_api import router as employee_agent_router
router = APIRouter()
router.include_router(student_agent_router, dependencies=[Depends(student_access)], prefix='/student_agent', tags=["学生智能助手  |  丘桦东"])
router.include_router(sys_user_router, prefix='/sys/user', tags=["用户管理"])
protected = APIRouter(dependencies=[Depends(employee)])
protected.include_router(report_router, prefix='/report', tags=["智能报告  |  全域经营分析"])
protected.include_router(crm_lead_router, prefix='/crm_lead', tags=["意向客户管理模块  |  企业智能助手"])
protected.include_router(employee_daily_report_router, prefix='/employee_daily_report', tags=["员工日报管理模块  |  企业智能助手"])
protected.include_router(customer_service_router, prefix='/customer_service', tags=["客服Agent  |  留学课程活动"])
protected.include_router(contact.router)
protected.include_router(student_score.router)
protected.include_router(student_leave.router)
protected.include_router(student_feedback.router)
protected.include_router(daily_report.router)
protected.include_router(employee_agent_router)
router.include_router(protected)
