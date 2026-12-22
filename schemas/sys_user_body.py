# ==================================================================
# schemas/sys_user_body.py — 用户接口契约
# ==================================================================
# 用途：定义登录请求、用户资料和令牌响应。
# 难度：⭐（1 星）
# ==================================================================
# 核心概念：
#   - 长度约束、令牌有效期
# 工作原理：
#   1. 限制登录账号与密码长度。
#   2. 声明登录成功后返回的凭据类型和有效期。
# ==================================================================

from pydantic import BaseModel, Field

class LoginReq(BaseModel):
    """账号密码登录"""
    username: str = Field(..., max_length=50, description='登录账号/学号')
    password: str = Field(..., max_length=128, description='登录密码')

class SysUserResp(BaseModel):
    message: str
    data: dict

class LoginResp(SysUserResp):
    access_token: str
    token_type: str
    expires_in: int
