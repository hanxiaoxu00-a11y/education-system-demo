from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from api_body import sys_user_body as bd
from db_manager import get_db
from service.sys_user_service import PasswordError, SysUserService, UserNotFoundError
from fastapi import APIRouter, Header, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from service.sys_user_service import SysUserService
from config import settings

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
def get_user_info(user_id: int, db=Depends(get_db)):
    try:
        return {
            'message': '查询成功',
            'data': SysUserService.get_user_by_id(db, user_id),
        }
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)

router = APIRouter()



@sys_user_router.post('/login', response_model=bd.SysUserResp, summary='账号密码登录')
def login(body: bd.LoginReq, db=Depends(get_db)):
    try:
        return {
            'message': '登录成功',
            'data': SysUserService.login(db, body.username, body.password),
        }
    except (ValueError, SQLAlchemyError) as exc:
        _handle_error(db, exc)
