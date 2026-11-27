from fastapi import FastAPI
import uvicorn
from fastapi.openapi.utils import get_openapi

from api.student_agent_api import student_agent_router
from api.sys_user_api import sys_user_router

from utils.init_data import init_database

from api.sys_user_api import sys_user_router

app = FastAPI(title='学生留学平台',description='提供客户智能助手,企业智能助手,学生智能助手',version='1.0.0')

app.include_router(student_agent_router,prefix='/student_agent',tags=["学生智能助手  |  丘桦东"])
app.include_router(sys_user_router,prefix='/sys/user',tags=["用户管理"])

# 专门给 Dify 用的 Schema 端点
@app.get("/dify/sysuser_openapi.json", include_in_schema=False) # include_in_schema=False 防止它出现在主文档里
async def dify_openapi():
    # 只针对 sys_user_router.routes 生成 Schema
    schema = get_openapi(
        title="Dify Custom Tools",
        version="1.0.0",
        description="仅供 Dify 调用的工具集合",
        routes=sys_user_router.routes, 
        openapi_version="3.0.2"    # 建议降级到 3.0.2，避免 Dify 解析 3.1 报错
    )
    return schema

# 启动时检查库/表/测试数据, 缺失则自动创建, 已存在则不做任何操作
init_database()

if __name__ == '__main__':

    uvicorn.run(app, host='0.0.0.0', port=8000)