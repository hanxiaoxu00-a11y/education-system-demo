# ==================================================================
# tests/mock_servers/external_mock.py — 外部系统模拟服务
# ==================================================================
# 用途：为教务和 CRM 客户端提供本地 HTTP 测试接口。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 模拟接口、故障场景
# 工作原理：
#   1. 按测试场景选择正常或异常响应。
#   2. 返回学业节点、成绩、申请和时间线样例。
# ==================================================================

"""教务 / CRM mock 服务：本地联调与集成测试用，不连真实系统。

启动（仓库根目录）：
    python tests/mock_servers/external_mock.py
默认端口 18081；把 ACADEMIC_BASE_URL / CRM_BASE_URL 指到 http://127.0.0.1:18081。

按学号前缀返回不同场景，便于覆盖异常分支：
    zhangwei / 其他 -> 正常数据
    empty*          -> 空列表
    missing*        -> 404
    error*          -> 500
    slow*           -> 延迟 6 秒（触发读超时）
    dirty*          -> 含脏数据（缺字段/类型错误）
"""
from __future__ import annotations

import time

from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

app = FastAPI(title='external-mock')

NODES = [
    {'node_id': 'EX-20270108-01', 'type': 'exam', 'title': '宏观经济学期末考试',
     'course': '宏观经济学', 'time': '2027-01-08T09:00:00+08:00', 'location': 'A301'},
    {'node_id': 'DDL-20261215-01', 'type': 'DDL', 'title': '统计学习论文截止',
     'course': '统计学习方法', 'time': '2026-12-15T23:59:00+08:00'},
]

SCORES = [
    {'course_name': '英语', 'score': 88.0, 'semester': '2025-2026-1', 'credit': 3.0},
]

APPLICATIONS = [
    {'application_id': 'APP-001', 'stage': '文书', 'status': '进行中',
     'progress_note': 'PS 二审中', 'updated_at': '2026-11-25T18:00:00+08:00',
     'missing_materials': [{'name': '推荐信', 'owner': 'student'}]},
]


def _scenario(student_no: str) -> str:
    value = (student_no or '').lower()
    for name in ('empty', 'missing', 'error', 'slow', 'dirty'):
        if value.startswith(name):
            return name
    return 'ok'


def _maybe_fail(student_no: str):
    scenario = _scenario(student_no)
    if scenario == 'missing':
        return JSONResponse({'code': 404, 'message': '学号不存在'}, status_code=404)
    if scenario == 'error':
        return JSONResponse({'code': 500, 'message': '上游故障'}, status_code=500)
    if scenario == 'slow':
        time.sleep(6)
    return None


@app.get('/api/v1/students/{student_no}/nodes')
def list_nodes(student_no: str, date_from: str | None = Query(None, alias='from'),
               date_to: str | None = Query(None, alias='to')):
    failure = _maybe_fail(student_no)
    if failure is not None:
        return failure
    scenario = _scenario(student_no)
    if scenario == 'empty':
        return {'code': 0, 'data': []}
    data = list(NODES)
    if scenario == 'dirty':
        data += [{'node_id': 'bad', 'title': '缺时间'}, {'node_id': 'bad2'}]
    return {'code': 0, 'data': data}


@app.get('/api/v1/students/{student_no}/scores')
def list_scores(student_no: str, semester: str | None = None):
    failure = _maybe_fail(student_no)
    if failure is not None:
        return failure
    if _scenario(student_no) == 'empty':
        return {'code': 0, 'data': []}
    data = list(SCORES)
    if _scenario(student_no) == 'dirty':
        data.append({'course_name': '坏成绩', 'score': 'N/A'})
    return {'code': 0, 'data': data}


@app.get('/api/v1/students/{student_no}/applications')
def list_applications(student_no: str):
    failure = _maybe_fail(student_no)
    if failure is not None:
        return failure
    if _scenario(student_no) == 'empty':
        return {'code': 0, 'data': []}
    return {'code': 0, 'data': list(APPLICATIONS)}


@app.get('/api/v1/applications/{application_id}/timeline')
def get_timeline(application_id: str):
    return {'code': 0, 'data': [
        {'time': '2026-11-20 10:00', 'stage': '文书', 'status': '进行中', 'note': '提交初稿'},
        {'time': '2026-11-25 18:00', 'stage': '文书', 'status': '进行中', 'note': '二审中'},
    ]}


if __name__ == '__main__':
    import uvicorn

    uvicorn.run(app, host='127.0.0.1', port=18081)
