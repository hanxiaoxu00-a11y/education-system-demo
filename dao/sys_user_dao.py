from sqlalchemy import select

from db_model.sys_user import SysUser


def get_user_by_id(db, user_id: int) -> SysUser | None:
    """按用户 ID 查询用户"""
    return db.get(SysUser, user_id)


def get_user_by_username(db, username: str) -> SysUser | None:
    """按登录账号（学号/工号）查询用户"""
    key = (username or '').strip()
    if not key:
        return None
    return db.scalar(select(SysUser).where(SysUser.username == key))
