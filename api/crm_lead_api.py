from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from api_body.crm_lead_body import CrmLeadRead, CrmLeadCreate, CrmLeadUpdate
from dao.crm_lead_dao import (
    get_lead_by_id, get_leads, create_lead, delete_lead, update_lead
)
from db_manager import get_db
from utils.page import get_current_user_id

crm_lead_router = APIRouter()


# ============================================================
# 接口1：根据 id 查询单个意向客户
# 请求示例：GET /crm_lead/1  （请求头需带 x-user-id）
# ============================================================
@crm_lead_router.get(
    '/{lead_id}',
    response_model=CrmLeadRead,
    summary="查询单个意向客户",
    description="根据客户编号查询意向客户详细信息（含背景档案和跟进记录）"
)
def read_lead(
        lead_id: int,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    lead = get_lead_by_id(db, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail='意向客户不存在')
    return lead


# ============================================================
# 接口2：查询意向客户列表 + 分页 + 筛选
# 请求示例：GET /crm_lead/?customer_name=张&status=跟进中&owner_employee_id=2&page=1&page_size=10  （请求头需带 x-user-id）
# ============================================================
@crm_lead_router.get(
    '/',
    response_model=list[CrmLeadRead],
    summary="查询意向客户列表",
    description="支持按客户姓名模糊搜索、按流转状态筛选、按负责员工筛选，带分页"
)
def read_leads(
        customer_name: str | None = None,
        status: str | None = None,
        owner_employee_id: int | None = None,
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=10, ge=1, le=100),
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    result = get_leads(
        db,
        customer_name=customer_name,
        status=status,
        owner_employee_id=owner_employee_id,
        page=page,
        page_size=page_size
    )
    return result


# ============================================================
# 接口3：新增意向客户
# 请求示例：POST /crm_lead/  （请求头需带 x-user-id: 2）
# 请求体：{"customer_name":"张伟","contact_info":"13800138001","background_info":"19岁，男，高中毕业","follow_up_history":"已电话沟通一次","status":"新增意向","source_channel":"官网"}
# 规则：owner_employee_id 可选传，不传则用请求头 x-user-id 的值
# ============================================================
@crm_lead_router.post(
    '/',
    response_model=CrmLeadRead,
    status_code=201,
    summary="新增意向客户",
    description="录入新的意向客户信息。负责员工ID可选，不传则由请求头x-user-id自动填充；客户编号由数据库自动生成"
)
def add_lead(
        lead_data: CrmLeadCreate,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    try:
        # 把请求体转成字典
        data = lead_data.model_dump()
        # 如果前端没传负责员工ID，就用当前登录员工的ID（从请求头 x-user-id 读取）
        if data.get('owner_employee_id') is None:
            data['owner_employee_id'] = current_user_id
        lead = create_lead(db, data)
        db.commit()
        db.refresh(lead)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail='新增失败，数据不符合约束')
    except SQLAlchemyError:
        db.rollback()
        raise
    return lead


# ============================================================
# 接口4：删除意向客户（物理删除）
# 请求示例：DELETE /crm_lead/1  （请求头需带 x-user-id）
# ============================================================
@crm_lead_router.delete(
    '/{lead_id}',
    status_code=200,
    summary="删除意向客户",
    description="物理删除，直接从数据库中删除该客户记录"
)
def remove_lead(
        lead_id: int,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    try:
        lead = get_lead_by_id(db, lead_id)
        if lead is None:
            raise HTTPException(status_code=404, detail='意向客户不存在')
        delete_lead(db, lead)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise
    return {'detail': '意向客户删除成功'}


# ============================================================
# 接口5：修改意向客户（PATCH 部分修改）
# 请求示例：PATCH /crm_lead/1  请求体：{"status":"已签约","follow_up_history":"已完成签约"}  （请求头需带 x-user-id）
# 可用于一键更新客户流转状态（新增意向/跟进中/已签约/已流失）
# ============================================================
@crm_lead_router.patch(
    "/{lead_id}",
    response_model=CrmLeadRead,
    summary="修改意向客户",
    description="部分修改，只传要改的字段即可；可用于一键更新客户状态"
)
def modify_lead(
        lead_id: int,
        lead_data: CrmLeadUpdate,
        db: Session = Depends(get_db),
        current_user_id: int = Depends(get_current_user_id)
):
    try:
        lead = get_lead_by_id(db, lead_id)
        if lead is None:
            raise HTTPException(status_code=404, detail="意向客户不存在")

        # 只取前端明确传了的字段
        data = lead_data.model_dump(exclude_unset=True)

        # customer_name 和 owner_employee_id 是 NOT NULL 字段，不能被清空成 null
        if "customer_name" in data and data["customer_name"] is None:
            raise HTTPException(status_code=422, detail="客户姓名不能为 null")
        if "owner_employee_id" in data and data["owner_employee_id"] is None:
            raise HTTPException(status_code=422, detail="负责员工ID不能为 null")

        lead = update_lead(db, lead, data)
        db.commit()
        db.refresh(lead)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="修改失败，数据不符合约束")
    except SQLAlchemyError:
        db.rollback()
        raise
    return lead
