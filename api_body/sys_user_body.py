from pydantic import BaseModel, Field


class LoginReq(BaseModel):
    """账号密码登录"""

    username: str = Field(..., max_length=50, description='登录账号/学号')
    password: str = Field(..., max_length=128, description='登录密码')


class SysUserResp(BaseModel):
    message: str
    data: dict
