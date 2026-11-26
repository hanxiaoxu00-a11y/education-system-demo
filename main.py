from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


from api import api_contact_hxx
from api import api_student_score_hxx
from api import api_student_leave_hxx
from api import api_student_feedback_hxx


app = FastAPI(
    title="海外教育平台服务",
    description="为 Dify 员工助手提供数据接口",
    version="1.0.0",
)

# 允许 Dify / 前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- 注册子路由 ----------
app.include_router(api_contact_hxx.router)
app.include_router(api_student_score_hxx.router)
app.include_router(api_student_leave_hxx.router)
app.include_router(api_student_feedback_hxx.router)

@app.get("/")
def root():
    return {"message": "服务已启动", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)