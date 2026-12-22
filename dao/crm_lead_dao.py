# ==================================================================
# dao/crm_lead_dao.py — 线索数据访问
# ==================================================================
# 用途：操作意向客户记录并支持分页筛选。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 负责人过滤、分页
# 工作原理：
#   1. 按编号定位或按姓名、状态、负责人筛选。
#   2. 读取列表或执行新增、修改和删除。
# ==================================================================

from sqlalchemy.orm import Session
from models.crm_lead import CrmLead

def get_lead_by_id(db: Session, lead_id: int):
    return db.query(CrmLead).filter(CrmLead.id == lead_id).first()

def get_leads(db: Session, customer_name: str | None = None, status: str | None = None,
        owner_employee_id: int | None = None, page: int = 1, page_size: int = 10):
    query = db.query(CrmLead)
    if customer_name:
        query = query.filter(CrmLead.customer_name.like(f'%{customer_name}%'))
    if status:
        query = query.filter(CrmLead.status == status)
    if owner_employee_id is not None:
        query = query.filter(CrmLead.owner_employee_id == owner_employee_id)
    offset = (page - 1) * page_size
    return query.order_by(CrmLead.id.desc()).offset(offset).limit(page_size).all()

def create_lead(db: Session, lead_data: dict):
    lead = CrmLead(**lead_data)
    db.add(lead)
    db.flush()  # 预执行，拿到自增 id
    return lead

def delete_lead(db: Session, lead: CrmLead):
    db.delete(lead)
    db.flush()

def update_lead(db: Session, lead: CrmLead, data: dict):
    for field, value in data.items():
        setattr(lead, field, value)
    db.flush()
    return lead
