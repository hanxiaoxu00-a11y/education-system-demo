# ==================================================================
# controllers/contact.py — 通讯录接口
# ==================================================================
# 用途：提供员工联系方式关键词查询。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 关键词查询、HTTP 状态码
# 工作原理：
#   1. 接收关键词和数据库会话。
#   2. 调用通讯录服务，返回匹配结果或未找到提示。
# ==================================================================

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from services.contact import query_contacts
from db_manager import get_db
router = APIRouter(prefix="/employee", tags=["员工通讯录"])

@router.get("/contacts", summary="按关键词查询员工联系方式")
def get_contacts(keyword: str = Query(..., description="姓名/部门/岗位关键词，如：运维、会计、行政"),
    limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db),):
    rows = query_contacts(db, keyword=keyword, limit=limit)
    if not rows:
        raise HTTPException(status_code=404, detail="未查询到相关联系人")
    return {"code": 0, "msg": "success" if rows else "未查询到相关联系人", "keyword": keyword, "count": len(rows),
        "data": rows,}
