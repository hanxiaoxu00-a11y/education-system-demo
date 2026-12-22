# ==================================================================
# controllers/customer_service_api.py — 客服业务接口
# ==================================================================
# 用途：暴露课程、讲座、报名管理和自然语言查询接口。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 活动报名、自然语言查询
# 工作原理：
#   1. 按路径解析业务对象与操作类型。
#   2. 调用客服服务，用 respond 统一包装结果。
# ==================================================================

from fastapi import APIRouter, Depends, Path, Query
from db_manager import get_db
from services import customer_service_service as serv
from schemas import customer_service_body as bd
from core.utils.page import pg
customer_service_router = APIRouter()

def respond(action, fn, *args):
    try:
        result = fn(*args)
        if action in ("修改", "删除"):
            data, message = result
            return {"message": message, "data": None if action == "删除" else data}
        return {"message": "success", "data": result}
    except Exception as exc:
        return {"message": f"{action}失败：{exc}", "data": None}

@customer_service_router.post('/课程与项目/新增', response_model=bd.Resp, summary='新增课程与项目')
def course_project_add(body: bd.CourseProjectAdd, db=Depends(get_db)):
    return respond("新增", serv.course_project_add, db, body)

@customer_service_router.put('/课程与项目/修改', response_model=bd.Resp, summary='修改课程与项目')
def course_project_update(body: bd.CourseProjectUpdate, project_id: int = Query(999, description='课程与项目ID'), db=Depends(get_db)):
    return respond("修改", serv.course_project_update, db, project_id, body)

@customer_service_router.delete('/课程与项目/删除', response_model=bd.Resp, summary='删除课程与项目')
def course_project_delete(project_id: int = Query(999, description='课程与项目ID'), db=Depends(get_db)):
    return respond("删除", serv.course_project_delete, db, project_id)

@customer_service_router.get('/课程与项目/列表', response_model=bd.Resp, summary='课程与项目列表')
def course_project_list(p=Depends(pg), db=Depends(get_db)):
    return respond("查询", serv.course_project_list, db, p['skip'], p['limit'])

@customer_service_router.post('/课程与项目/自然语言查询', response_model=bd.Resp, summary='课程与项目-自然语言转SQL查询')
def course_project_nl_query(body: bd.NlQueryBody, db=Depends(get_db)):
    return respond("查询", serv.nl2sql_query, db, 'course_project', body.question)

@customer_service_router.post('/活动与讲座/新增', response_model=bd.Resp, summary='新增活动与讲座')
def event_lecture_add(body: bd.EventLectureAdd, db=Depends(get_db)):
    return respond("新增", serv.event_lecture_add, db, body)

@customer_service_router.put('/活动与讲座/修改', response_model=bd.Resp, summary='修改活动与讲座')
def event_lecture_update(body: bd.EventLectureUpdate, event_id: int = Query(999, description='活动ID'), db=Depends(get_db)):
    return respond("修改", serv.event_lecture_update, db, event_id, body)

@customer_service_router.delete('/活动与讲座/删除', response_model=bd.Resp, summary='删除活动与讲座')
def event_lecture_delete(event_id: int = Query(999, description='活动ID'), db=Depends(get_db)):
    return respond("删除", serv.event_lecture_delete, db, event_id)

@customer_service_router.get('/活动与讲座/列表', response_model=bd.Resp, summary='活动与讲座列表')
def event_lecture_list(p=Depends(pg), db=Depends(get_db)):
    return respond("查询", serv.event_lecture_list, db, p['skip'], p['limit'])

@customer_service_router.post('/活动与讲座/自然语言查询', response_model=bd.Resp, summary='活动与讲座-自然语言转SQL查询')
def event_lecture_nl_query(body: bd.NlQueryBody, db=Depends(get_db)):
    return respond("查询", serv.nl2sql_query, db, 'event_lecture', body.question)

@customer_service_router.post('/活动报名/新增', response_model=bd.Resp, summary='新增活动报名')
def event_registration_add(body: bd.EventRegistrationAdd, db=Depends(get_db)):
    return respond("新增", serv.event_registration_add, db, body)

@customer_service_router.put('/活动报名/修改', response_model=bd.Resp, summary='修改活动报名')
def event_registration_update(body: bd.EventRegistrationUpdate, registration_id: int = Query(999, description='报名记录ID'), db=Depends(get_db)):
    return respond("修改", serv.event_registration_update, db, registration_id, body)

@customer_service_router.delete('/活动报名/删除', response_model=bd.Resp, summary='删除活动报名')
def event_registration_delete(registration_id: int = Query(999, description='报名记录ID'), db=Depends(get_db)):
    return respond("删除", serv.event_registration_delete, db, registration_id)

@customer_service_router.post('/活动报名/按名称报名', response_model=bd.Resp, summary='按活动名称直接报名（供 AI 工作流调用）')
def event_registration_add_by_name(body: bd.EventRegistrationAddByName, db=Depends(get_db)):
    return respond("新增", serv.event_registration_add_by_name, db, body)

@customer_service_router.get('/活动报名/列表', response_model=bd.Resp, summary='活动报名列表')
def event_registration_list(p=Depends(pg), db=Depends(get_db)):
    return respond("查询", serv.event_registration_list, db, p['skip'], p['limit'])

@customer_service_router.post('/活动报名/自然语言查询', response_model=bd.Resp, summary='活动报名-自然语言转SQL查询')
def event_registration_nl_query(body: bd.NlQueryBody, db=Depends(get_db)):
    return respond("查询", serv.nl2sql_query, db, 'event_registration', body.question)
