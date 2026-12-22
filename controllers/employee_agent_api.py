# ==================================================================
# controllers/employee_agent_api.py — 企业助手接口
# ==================================================================
# 用途：接收员工会话消息并返回助手答复。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 功能开关、会话标识
# 工作原理：
#   1. 检查助手开关，获取当前员工和会话参数。
#   2. 将消息交给 converse，返回本轮处理结果。
# ==================================================================

import os
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from schemas.employee_agent_body import Chat, Response
from db_manager import get_db
from core.utils.page import get_current_user_id
from agents.employee.workflow import converse
router = APIRouter(prefix="/employee_agent", tags=["企业智能助手"])

@router.post("/chat", response_model=Response)
def chat(body: Chat, request: Request, uid: int = Depends(get_current_user_id), db=Depends(get_db)):
    if os.getenv("EMPLOYEE_AGENT_ENABLED") != "1":
        raise HTTPException(503, "企业助手未启用")
    from hashlib import sha256
    token = request.headers.get("Idempotency-Key")
    return converse(db, uid, body, sha256(token.encode()).hexdigest() if token else None)

def create_demo_app():
    app = FastAPI(title="企业助手 MVP")
    from controllers.sys_user_api import sys_user_router
    app.include_router(sys_user_router, prefix="/sys/user")
    app.include_router(router)
    return app
