# ==================================================================
# services/crm_lead.py — 意向客户服务
# ==================================================================
# 用途：处理客户线索的增删改查和业务错误。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 业务异常、写入事务
# 工作原理：
#   1. 读取目标或按条件查询客户列表。
#   2. 在写入事务内调用线索 DAO，并处理记录不存在的情况。
# ==================================================================

from core.transactions import write_operation
from core.errors import BusinessError
from dao.crm_lead_dao import (get_lead_by_id, get_leads, create_lead, delete_lead, update_lead)

def read_lead(lead_id, db, current_user_id):
    lead = get_lead_by_id(db, lead_id)
    if lead is None:
        raise BusinessError(status_code=404, detail='意向客户不存在')
    return lead

def read_leads(customer_name, status, owner_employee_id, page, page_size, db, current_user_id):
    return get_leads(db, customer_name=customer_name, status=status, owner_employee_id=owner_employee_id,
        page=page, page_size=page_size)

def add_lead(lead_data, db, current_user_id):
    with write_operation(db, "新增"):
        data = lead_data.model_dump()
        if data.get('owner_employee_id') is None:
            data['owner_employee_id'] = current_user_id
        lead = create_lead(db, data)
    return lead

def remove_lead(lead_id, db, current_user_id):
    with write_operation(db, "删除"):
        lead = read_lead(lead_id, db, current_user_id)
        delete_lead(db, lead)
    return {'detail': '意向客户删除成功'}

def modify_lead(lead_id, lead_data, db, current_user_id):
    with write_operation(db, "修改"):
        lead = read_lead(lead_id, db, current_user_id)
        data = lead_data.model_dump(exclude_unset=True)
        # customer_name 和 owner_employee_id 是 NOT NULL 字段，不能被清空成 null
        if "customer_name" in data and data["customer_name"] is None:
            raise BusinessError(status_code=422, detail="客户姓名不能为 null")
        if "owner_employee_id" in data and data["owner_employee_id"] is None:
            raise BusinessError(status_code=422, detail="负责员工ID不能为 null")
        lead = update_lead(db, lead, data)
    return lead
