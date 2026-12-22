# ==================================================================
# models/crm_lead.py — 意向客户模型
# ==================================================================
# 用途：定义客户档案、负责人及跟进状态的存储结构。
# 难度：⭐（1 星）
# ==================================================================
# 核心概念：
#   - 客户归属、流转状态
# 工作原理：
#   1. 声明 CrmLead 对应的表和列。
#   2. 供线索管理与经营统计使用。
# ==================================================================

from sqlalchemy import Column, Integer, String, Text, DateTime, text
from db_manager import Base

class CrmLead(Base):
    """意向客户表（销售线索与客户跟进）"""
    __tablename__ = 'crm_lead'
    __table_args__ = {'comment': '意向客户表'}
    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键')
    customer_name = Column(String(50), nullable=False, comment='客户姓名（家长或学生本人）')
    contact_info = Column(String(50), nullable=True, comment='联系方式（手机号）')
    # 客户背景与档案（年龄/学历/意向国家/预算）
    background_info = Column(Text, nullable=True, comment='客户背景与档案')
    # 历史跟进记录（按时间倒序的长文本）
    follow_up_history = Column(Text, nullable=True, comment='历史跟进记录')
    # 流转状态：新增意向/跟进中/已签约/已流失
    status = Column(String(20), nullable=False, default='新增意向', server_default=text("'新增意向'"),
        comment='流转状态：新增意向/跟进中/已签约/已流失')
    # 来源渠道：官网/公众号/开放日/转介绍/电话
    source_channel = Column(String(30), nullable=True, comment='来源渠道')
    owner_employee_id = Column(Integer, nullable=False, index=True, comment='负责员工ID（关联 sys_user.id）')
    create_time = Column(DateTime, nullable=False, server_default=text('CURRENT_TIMESTAMP'), comment='创建时间')
    update_time = Column(DateTime, nullable=False,
        server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), comment='更新时间')
