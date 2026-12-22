# ==================================================================
# models/__init__.py — 模型导出
# ==================================================================
# 用途：集中导出常用 SQLAlchemy 表映射。
# 难度：⭐（1 星）
# ==================================================================
# 核心概念：
#   - 模型导出
# 工作原理：
#   1. 加载教务、活动、客户、日报、关怀和用户模型。
#   2. 向其他模块提供统一的模型导入入口。
# ==================================================================

"""SQLAlchemy数据库表映射和模型导出。"""
from models.education import ClassHeadteacher, StudentAcademicNode, StudentAdminService, StudentApplication, StudentScore
from models.events import CourseProject, EventLecture, EventRegistration
from models.crm_lead import CrmLead
from models.employee_daily_report import EmployeeDailyReport
from models.care import StudentEmotionLog, StudentFeedbackTicket, StudentPsychAlert, StudentPsychProfile
from models.sys_user import SysUser
__all__ = ['ClassHeadteacher', 'CourseProject', 'CrmLead', 'EmployeeDailyReport', 'EventLecture',
    'EventRegistration', 'StudentAcademicNode', 'StudentAdminService', 'StudentApplication',
    'StudentEmotionLog', 'StudentFeedbackTicket', 'StudentPsychAlert', 'StudentPsychProfile', 'StudentScore',
    'SysUser',]
