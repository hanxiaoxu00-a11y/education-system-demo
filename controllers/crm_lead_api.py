# ==================================================================
# controllers/crm_lead_api.py — 客户线索接口
# ==================================================================
# 用途：提供意向客户的检索、录入、修改和删除入口。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 筛选、分页、局部更新
# 工作原理：
#   1. 解析筛选条件或线索数据，取得当前员工编号。
#   2. 调用线索服务并按响应模型返回。
# ==================================================================

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from schemas.crm_lead_body import CrmLeadRead, CrmLeadCreate, CrmLeadUpdate
from services import crm_lead as business
from db_manager import get_db
from core.utils.page import get_current_user_id
crm_lead_router = APIRouter()

@crm_lead_router.get('/{lead_id}', response_model=CrmLeadRead, summary="查询单个意向客户",
    description="根据客户编号查询意向客户详细信息（含背景档案和跟进记录）")

def read_lead(lead_id: int, db: Session = Depends(get_db), current_user_id: int = Depends(get_current_user_id)):
    return business.read_lead(lead_id, db, current_user_id)

@crm_lead_router.get('/', response_model=list[CrmLeadRead], summary="查询意向客户列表",
    description="支持按客户姓名模糊搜索、按流转状态筛选、按负责员工筛选，带分页")

def read_leads(customer_name: str | None = None, status: str | None = None,
        owner_employee_id: int | None = None, page: int = Query(default=1, ge=1),
        page_size: int = Query(default=10, ge=1, le=100), db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)):
    return business.read_leads(customer_name, status, owner_employee_id, page, page_size, db, current_user_id)
# 请求体：{"customer_name":"张伟","contact_info":"13800138001","background_info":"19岁，男，高中毕业","follow_up_history":"已电话沟通一次","status":"新增意向","source_channel":"官网"}
@crm_lead_router.post('/', response_model=CrmLeadRead, status_code=201, summary="新增意向客户",
    description="录入新的意向客户信息。负责员工ID可选，不传则由请求头x-user-id自动填充；客户编号由数据库自动生成")

def add_lead(lead_data: CrmLeadCreate, db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)):
    return business.add_lead(lead_data, db, current_user_id)

@crm_lead_router.delete('/{lead_id}', status_code=200, summary="删除意向客户", description="物理删除，直接从数据库中删除该客户记录")
def remove_lead(lead_id: int, db: Session = Depends(get_db), current_user_id: int = Depends(get_current_user_id)):
    return business.remove_lead(lead_id, db, current_user_id)
# 可用于一键更新客户流转状态（新增意向/跟进中/已签约/已流失）
@crm_lead_router.patch("/{lead_id}", response_model=CrmLeadRead, summary="修改意向客户",
    description="部分修改，只传要改的字段即可；可用于一键更新客户状态")

def modify_lead(lead_id: int, lead_data: CrmLeadUpdate, db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)):
    return business.modify_lead(lead_id, lead_data, db, current_user_id)
