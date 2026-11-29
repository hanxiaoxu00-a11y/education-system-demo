from sqlalchemy import Column, DateTime, Integer, String, Text

from db_manager import Base


class CrmLead(Base):
    """意向客户表（销售线索与客户跟进）"""

    __tablename__ = 'crm_lead'

    id = Column(Integer, primary_key=True, comment='主键')
    customer_name = Column(String(50), nullable=False, comment='客户姓名')
    contact_info = Column(String(100), comment='联系方式')
    background_info = Column(Text, comment='客户背景与档案')
    follow_up_history = Column(Text, comment='历史跟进记录（JSON/长文本）')
    status = Column(String(20), nullable=False, default='新增意向',
                   comment='流转状态：新增意向/跟进中/已签约/已流失')
    source_channel = Column(String(30), comment='来源渠道：官网/公众号/开放日/转介绍/电话/讲座活动/广告投放/官网咨询')
    owner_employee_id = Column(Integer, nullable=False, comment='负责员工 ID（sys_user.id）')
    create_time = Column(DateTime, comment='创建时间')
    update_time = Column(DateTime, comment='更新时间')
