# ==================================================================
# main.py — 应用入口
# ==================================================================
# 用途：装配 FastAPI、网页资源、业务路由和异常响应。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - FastAPI、静态资源、异常处理
# 工作原理：
#   1. 注册中间件、业务异常处理器和总路由。
#   2. 提供首页、静态文件和用户接口的 OpenAPI 描述。
# ==================================================================

"""应用组装入口。启动不建库、不执行脚本、不发送邮件。"""
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from controllers.routes import router, sys_user_router
from core.errors import BusinessError
from core.log_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "views"
app = FastAPI(title='学生留学平台', description='提供客户智能助手,企业智能助手,学生智能助手', version='1.0.0',)

@app.exception_handler(BusinessError)
async def business_error(request, exc):
    level = logging.ERROR if exc.status_code >= 500 else logging.WARNING
    logger.log(level, "业务异常 %s %s HTTP %s", request.method,
               getattr(request.scope.get("route"), "path", "-"), exc.status_code)
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
# 允许 Dify / 前端跨域访问
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"],
    allow_headers=["*"],)
app.include_router(router)

@app.get("/", include_in_schema=False)
def root():
    """平台首页：移动端优先的轻量前端（智能报告中心 + 三大助手预留入口）"""
    return FileResponse(STATIC_DIR / 'index.html')
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/dify/sysuser_openapi.json", include_in_schema=False)
async def dify_openapi():
    return get_openapi(title="Dify Custom Tools", version="1.0.0", description="仅供 Dify 调用的工具集合",
        routes=sys_user_router.routes, openapi_version="3.0.2",)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
