from fastapi import FastAPI
import uvicorn


from api.student_agent_api import student_agent_router
from api.customer_service_api import customer_service_router

from utils.init_data import init_database

app = FastAPI(title='沃林信息管理系统',description='提供学生基本信息管理,考核成绩管理,就业管理三个核心功能模块',version='1.0.0')

app.include_router(student_agent_router,prefix='/student_agent',tags=["学生智能助手  |  丘桦东"])
app.include_router(customer_service_router,prefix='/customer_service',tags=["客服Agent  |  留学课程活动"])

# 启动时检查库/表/测试数据, 缺失则自动创建, 已存在则不做任何操作
init_database()

if __name__ == '__main__':

    # host 用 0.0.0.0，这样 Dify 容器才能通过 host.docker.internal 访问到
    uvicorn.run(app, host='0.0.0.0', port=8000)
