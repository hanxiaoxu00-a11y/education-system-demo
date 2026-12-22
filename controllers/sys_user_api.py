# ==================================================================
# controllers/sys_user_api.py — 用户接口
# ==================================================================
# 用途：处理账号登录和用户信息查询。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 账号校验、Bearer 令牌
# 工作原理：
#   1. 登录时校验账号，查询时检查访问身份。
#   2. 登录成功后签发令牌，返回用户资料。
# ==================================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from schemas import sys_user_body as bd
from db_manager import get_db
from services.sys_user_service import PasswordError, SysUserService, UserNotFoundError
from core.auth import issue, principal, TTL
sys_user_router = APIRouter()

def _handle_error(db, exc: Exception):
    """用户不存在返回 404，账号密码错误返回 401，其它参数问题返回 400，数据库异常返回 500"""
    db.rollback()
    if isinstance(exc, UserNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, PasswordError):
        raise HTTPException(status_code=401, detail=str(exc))
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=400, detail=str(exc))
    raise HTTPException(status_code=500, detail='数据库操作失败')

@sys_user_router.get('/info', response_model=bd.SysUserResp, summary='根据用户ID获取用户信息')
def get_user_info(user_id: int, db=Depends(get_db), user=Depends(principal)):
    if user.id != user_id and user.employee_role != "管理员":
        raise HTTPException(403, "只能查询本人")
    try:
        return {'message': '查询成功', 'data': SysUserService.get_user_by_id(db, user_id),}
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)

@sys_user_router.post('/login', response_model=bd.LoginResp, summary='账号密码登录')
def login(body: bd.LoginReq, db=Depends(get_db)):
    try:
        user = SysUserService.login(db, body.username, body.password)
        return {"access_token": issue(user["id"]), "token_type": "bearer", "expires_in": TTL,
            'message': '登录成功', 'data': user,}
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)
