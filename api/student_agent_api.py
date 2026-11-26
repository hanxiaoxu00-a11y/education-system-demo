from fastapi import APIRouter, Depends, Path

from db_manager import get_db
from service import student_agent_service as serv
from api_body import student_agent_body as bd
from dao import student_agent_dao as dao

from utils.page import pg

student_agent_router = APIRouter()

# TODO
@student_agent_router.post("/请假",response_model=bd.StudentAgentResp,summary='提交请假申请')
def 请假(db=Depends(get_db)):
    result = {}
    return {'message':'success', 'data': result}

@student_agent_router.post("/心理关怀",response_model=bd.StudentAgentResp,summary='心里官宦')
def 请假(db=Depends(get_db)):
    result = {}
    return {'message':'success', 'data': result}


