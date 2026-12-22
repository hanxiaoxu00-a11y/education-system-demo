# ==================================================================
# dao/sys_user_dao.py — 账号查询
# ==================================================================
# 用途：为登录和身份验证查找用户记录。
# 难度：⭐（1 星）
# ==================================================================
# 核心概念：
#   - 用户名、主键
# 工作原理：
#   1. 选择用户名或用户编号作为查询条件。
#   2. 返回对应的 SysUser 或空结果。
# ==================================================================

from sqlalchemy import select
from models.sys_user import SysUser

def get_user_by_id(db, user_id: int) -> SysUser | None:
    return db.get(SysUser, user_id)

def get_user_by_username(db, username: str) -> SysUser | None:
    key = (username or '').strip()
    if not key:
        return None
    return db.scalar(select(SysUser).where(SysUser.username == key))
