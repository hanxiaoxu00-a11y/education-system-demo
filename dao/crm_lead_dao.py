from sqlalchemy.orm import Session

from db_model.crm_lead_model import CrmLead


# 根据 id 查询单个意向客户
def get_lead_by_id(db: Session, lead_id: int):
    return db.query(CrmLead).filter(CrmLead.id == lead_id).first()


# 查询意向客户列表 + 分页 + 筛选
# 支持按客户姓名模糊搜索、按流转状态筛选、按负责员工ID筛选
def get_leads(
        db: Session,
        customer_name: str | None = None,
        status: str | None = None,
        owner_employee_id: int | None = None,
        page: int = 1,
        page_size: int = 10
):
    # 基础查询
    query = db.query(CrmLead)

    # 客户姓名模糊搜索
    if customer_name:
        query = query.filter(CrmLead.customer_name.like(f'%{customer_name}%'))

    # 流转状态精确筛选
    if status:
        query = query.filter(CrmLead.status == status)

    # 负责员工ID精确筛选
    if owner_employee_id is not None:
        query = query.filter(CrmLead.owner_employee_id == owner_employee_id)

    # 计算跳过多少条
    offset = (page - 1) * page_size

    # 执行查询：按 id 降序（最新的在前），再分页
    result = (
        query
        .order_by(CrmLead.id.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )
    return result


# 新增意向客户
# lead_data 是一个字典（已包含 owner_employee_id，由 API 层从请求头填充）
def create_lead(db: Session, lead_data: dict):
    lead = CrmLead(**lead_data)
    db.add(lead)
    db.flush()  # 预执行，拿到自增 id
    return lead


# 删除意向客户（物理删除，直接从数据库删掉）
def delete_lead(db: Session, lead: CrmLead):
    db.delete(lead)
    db.flush()


# 修改意向客户（只改前端传了的字段）
def update_lead(db: Session, lead: CrmLead, data: dict):
    for field, value in data.items():
        setattr(lead, field, value)
    db.flush()
    return lead
