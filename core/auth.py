# ==================================================================
# core/auth.py — 身份与访问控制
# ==================================================================
# 用途：签发并验证登录令牌，限制员工及学生接口访问。
# 难度：⭐⭐⭐⭐（4 星）
# ==================================================================
# 核心概念：
#   - JWT、身份校验、本人访问
# 工作原理：
#   1. 解析令牌并查询当前有效用户。
#   2. 结合接口类型和请求中的身份字段检查访问范围。
# ==================================================================

import os
import secrets
import time
import jwt
from dotenv import dotenv_values
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from dao.sys_user_dao import get_user_by_id
from db_manager import get_db

# 未配置固定密钥时仅支持本地单进程，重启后重新登录。
_KEY = os.getenv("JWT_SECRET") or dotenv_values(".env").get("JWT_SECRET") or secrets.token_urlsafe(48)
if len(_KEY.encode()) < 32:
    raise RuntimeError("JWT_SECRET 至少需要 32 字节")
TTL = 3600
bearer = HTTPBearer(auto_error=False)

def issue(uid):
    now = int(time.time())
    return jwt.encode(dict(sub=str(uid), iat=now, exp=now+TTL, iss="education", aud="platform"),
                      _KEY, algorithm="HS256")

def principal(token=Depends(bearer), db=Depends(get_db)):
    try:
        payload = jwt.decode(token.credentials if token else "", _KEY, algorithms=["HS256"],
                             audience="platform", issuer="education", options={"require":["sub","exp","iat"]})
        user = get_user_by_id(db, int(payload["sub"]))
        if not user or user.status != "正常":
            raise ValueError()
        return user
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(401, "请重新登录", headers={"WWW-Authenticate":"Bearer"}) from None

def employee(user=Depends(principal)):
    if user.user_type != "EMPLOYEE":
        raise HTTPException(403, "仅限员工")
    return user.id

async def student_access(request: Request, user=Depends(principal)):
    route = request.url.path.rsplit("/",1)[-1]
    if route in ("心理关怀", "投诉或建议"):
        if user.user_type != "STUDENT":
            raise HTTPException(403, "请由学生本人登录")
        return
    body = await request.json() if await request.body() else {}
    if not isinstance(body, dict):
        raise HTTPException(422, "需要 JSON 对象")
    if route in ("工单处理","发送学业提醒","待审批列表","审批"):
        employee(user)
        if route in ("待审批列表","审批") and body.get("approver_id") != user.id:
            raise HTTPException(403, "审批人身份不匹配")
    elif user.user_type != "EMPLOYEE":
        target = str(body.get("student_id", "")).strip()
        if user.user_type != "STUDENT" or target != (str(user.id) if target.isdigit() else user.username):
            raise HTTPException(403, "只能访问本人信息")
