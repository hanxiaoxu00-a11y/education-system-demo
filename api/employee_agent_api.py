import os
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from api_body.employee_agent_body import Chat, Response
from db_manager import get_db
from utils.page import get_current_user_id
from service.employee_agent_service import converse

router = APIRouter(prefix="/employee_agent", tags=["企业智能助手"])


@router.post("/chat", response_model=Response)
def chat(body: Chat, uid: int = Depends(get_current_user_id), db=Depends(get_db)):
    # 旧系统只有请求头身份，须由可信入口注入。
    if os.getenv("EMPLOYEE_AGENT_ENABLED") != "1":
        raise HTTPException(503, "企业助手未启用，请先配置可信身份入口")
    return converse(db, uid, body)


def create_demo_app():
    """独立演示入口，不导入主程序的数据库初始化任务。"""
    app = FastAPI(title="企业助手 MVP")
    app.include_router(router)
    return app
