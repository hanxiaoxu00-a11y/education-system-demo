"""成绩 / 请假 / 投诉板块模型（hxx 组入口）

合并收敛（2026-11-28，DBC-009）：本文件原先重复定义了 StudentScore、
StudentAdminService、StudentFeedbackTicket 三张表，与规范模型
（db_model/student_score.py 等，列集更全且与 sqls/ 建表脚本一致）在同一
MetaData 上冲突，导致 main.py 启动即抛 InvalidRequestError。
现改为从规范模型 re-export，三个 dao_hxx 的 import 路径不变；
请勿在本文件再定义同表模型，新列统一加到规范模型与 sqls/。
"""
from db_model.student_score import StudentScore
from db_model.student_admin_service import StudentAdminService
from db_model.student_feedback_ticket import StudentFeedbackTicket

__all__ = ['StudentScore', 'StudentAdminService', 'StudentFeedbackTicket']
