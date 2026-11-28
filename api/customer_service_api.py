# -*- coding: utf-8 -*-
"""
客服 Agent 的接口层（API）

三张表，每张表 5 个接口：
    课程与项目表  course_project      -> 新增 / 修改 / 删除 / 列表 / 自然语言查询
    活动与讲座表  event_lecture       -> 新增 / 修改 / 删除 / 列表 / 自然语言查询
    活动报名表    event_registration  -> 新增 / 修改 / 删除 / 列表 / 自然语言查询
"""
from fastapi import APIRouter, Depends, Path, Query

from db_manager import get_db
from service import customer_service_service as serv
from api_body import customer_service_body as bd

from utils.page import pg

customer_service_router = APIRouter()


# ============================================================
# 1. 课程与项目表 course_project
# ============================================================
@customer_service_router.post('/课程与项目/新增', response_model=bd.Resp, summary='新增课程与项目')
def course_project_add(body: bd.CourseProjectAdd, db=Depends(get_db)):
    """新增一条课程与项目记录"""
    try:
        result = serv.course_project_add(db, body)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'新增失败：{exc}', 'data': None}


@customer_service_router.put('/课程与项目/修改', response_model=bd.Resp, summary='修改课程与项目')
def course_project_update(body: bd.CourseProjectUpdate, project_id: int = Query(999, description='课程与项目ID'), db=Depends(get_db)):
    """按 id 修改课程与项目，只改传了值的字段"""
    try:
        result, message = serv.course_project_update(db, project_id, body)
        return {'message': message, 'data': result}
    except Exception as exc:
        return {'message': f'修改失败：{exc}', 'data': None}


@customer_service_router.delete('/课程与项目/删除', response_model=bd.Resp, summary='删除课程与项目')
def course_project_delete(project_id: int = Query(999, description='课程与项目ID'), db=Depends(get_db)):
    """按 id 删除课程与项目"""
    try:
        ok, message = serv.course_project_delete(db, project_id)
        return {'message': message, 'data': None}
    except Exception as exc:
        return {'message': f'删除失败：{exc}', 'data': None}


@customer_service_router.get('/课程与项目/列表', response_model=bd.Resp, summary='课程与项目列表')
def course_project_list(p=Depends(pg), db=Depends(get_db)):
    """分页查询课程与项目"""
    try:
        result = serv.course_project_list(db, p['skip'], p['limit'])
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'查询失败：{exc}', 'data': None}


@customer_service_router.post('/课程与项目/自然语言查询', response_model=bd.Resp, summary='课程与项目-自然语言转SQL查询')
def course_project_nl_query(body: bd.NlQueryBody, db=Depends(get_db)):
    """
    用大白话查询课程与项目表
    例如：{"question": "有没有适合高中生的语言培训？"}
    """
    try:
        result = serv.nl2sql_query(db, 'course_project', body.question)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'查询失败：{exc}', 'data': None}


# ============================================================
# 2. 活动与讲座表 event_lecture
# ============================================================
@customer_service_router.post('/活动与讲座/新增', response_model=bd.Resp, summary='新增活动与讲座')
def event_lecture_add(body: bd.EventLectureAdd, db=Depends(get_db)):
    """新增一条活动与讲座记录"""
    try:
        result = serv.event_lecture_add(db, body)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'新增失败：{exc}', 'data': None}


@customer_service_router.put('/活动与讲座/修改', response_model=bd.Resp, summary='修改活动与讲座')
def event_lecture_update(body: bd.EventLectureUpdate, event_id: int = Query(999, description='活动ID'), db=Depends(get_db)):
    """按 id 修改活动与讲座，只改传了值的字段"""
    try:
        result, message = serv.event_lecture_update(db, event_id, body)
        return {'message': message, 'data': result}
    except Exception as exc:
        return {'message': f'修改失败：{exc}', 'data': None}


@customer_service_router.delete('/活动与讲座/删除', response_model=bd.Resp, summary='删除活动与讲座')
def event_lecture_delete(event_id: int = Query(999, description='活动ID'), db=Depends(get_db)):
    """按 id 删除活动与讲座，活动下还有报名记录时不允许删"""
    try:
        ok, message = serv.event_lecture_delete(db, event_id)
        return {'message': message, 'data': None}
    except Exception as exc:
        return {'message': f'删除失败：{exc}', 'data': None}


@customer_service_router.get('/活动与讲座/列表', response_model=bd.Resp, summary='活动与讲座列表')
def event_lecture_list(p=Depends(pg), db=Depends(get_db)):
    """分页查询活动与讲座，按开始时间升序"""
    try:
        result = serv.event_lecture_list(db, p['skip'], p['limit'])
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'查询失败：{exc}', 'data': None}


@customer_service_router.post('/活动与讲座/自然语言查询', response_model=bd.Resp, summary='活动与讲座-自然语言转SQL查询')
def event_lecture_nl_query(body: bd.NlQueryBody, db=Depends(get_db)):
    """
    用大白话查询活动与讲座表
    例如：{"question": "最近一个月有哪些线上讲座？"}
    """
    try:
        result = serv.nl2sql_query(db, 'event_lecture', body.question)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'查询失败：{exc}', 'data': None}


# ============================================================
# 3. 活动报名表 event_registration
# ============================================================
@customer_service_router.post('/活动报名/新增', response_model=bd.Resp, summary='新增活动报名')
def event_registration_add(body: bd.EventRegistrationAdd, db=Depends(get_db)):
    """新增一条活动报名记录，成功后对应活动的报名人数 +1"""
    try:
        result = serv.event_registration_add(db, body)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'新增失败：{exc}', 'data': None}


@customer_service_router.put('/活动报名/修改', response_model=bd.Resp, summary='修改活动报名')
def event_registration_update(body: bd.EventRegistrationUpdate, registration_id: int = Query(999, description='报名记录ID'), db=Depends(get_db)):
    """按 id 修改活动报名，只改传了值的字段"""
    try:
        result, message = serv.event_registration_update(db, registration_id, body)
        return {'message': message, 'data': result}
    except Exception as exc:
        return {'message': f'修改失败：{exc}', 'data': None}


@customer_service_router.delete('/活动报名/删除', response_model=bd.Resp, summary='删除活动报名')
def event_registration_delete(registration_id: int = Query(999, description='报名记录ID'), db=Depends(get_db)):
    """按 id 删除活动报名，成功后对应活动的报名人数 -1"""
    try:
        ok, message = serv.event_registration_delete(db, registration_id)
        return {'message': message, 'data': None}
    except Exception as exc:
        return {'message': f'删除失败：{exc}', 'data': None}


@customer_service_router.post('/活动报名/按名称报名', response_model=bd.Resp, summary='按活动名称直接报名（供 AI 工作流调用）')
def event_registration_add_by_name(body: bd.EventRegistrationAddByName, db=Depends(get_db)):
    """
    客户在聊天里说活动名称即可报名。

    请求体示例：
        {
          "event_name": "德国双元制项目说明会",
          "customer_name": "张三",
          "customer_phone": "13800138001",
          "customer_id_card": "440101199001011233"
        }

    后端会自动：
        1. 按名称模糊匹配活动
        2. 检查是否重复报名
        3. 检查名额是否已满
        4. 写入报名表并把活动报名人数 +1
    """
    try:
        result = serv.event_registration_add_by_name(db, body)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'新增失败：{exc}', 'data': None}


@customer_service_router.get('/活动报名/列表', response_model=bd.Resp, summary='活动报名列表')
def event_registration_list(p=Depends(pg), db=Depends(get_db)):
    """分页查询活动报名，按创建时间倒序"""
    try:
        result = serv.event_registration_list(db, p['skip'], p['limit'])
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'查询失败：{exc}', 'data': None}


@customer_service_router.post('/活动报名/自然语言查询', response_model=bd.Resp, summary='活动报名-自然语言转SQL查询')
def event_registration_nl_query(body: bd.NlQueryBody, db=Depends(get_db)):
    """
    用大白话查询活动报名表
    例如：{"question": "活动1有哪些人报名了？"}
    """
    try:
        result = serv.nl2sql_query(db, 'event_registration', body.question)
        return {'message': 'success', 'data': result}
    except Exception as exc:
        return {'message': f'查询失败：{exc}', 'data': None}
