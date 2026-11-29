import hashlib

from dao import sys_user_dao as dao


class UserNotFoundError(ValueError):
    """用户 ID 未匹配到账号"""


class PasswordError(ValueError):
    """账号或密码错误、账号不可用"""


def _hash_password(password: str) -> str:
    # 演示数据使用 md5(明文) 存储，保持兼容；正式鉴权方案见 docs/issues.md ISSUE-001
    return hashlib.md5((password or '').encode('utf-8')).hexdigest()


def _to_dict(user) -> dict:
    """对外返回的用户信息，不包含 password_hash"""
    return {
        'id': user.id,
        'username': user.username,
        'real_name': user.real_name,
        'user_type': user.user_type,
        'employee_role': user.employee_role,
        'department': user.department,
        'contact_info': user.contact_info,
        'email': user.email,
        'status': user.status,
    }


class SysUserService:
    @staticmethod
    def get_user_by_id(db, user_id: int) -> dict:
        user = dao.get_user_by_id(db, user_id)
        if user is None:
            raise UserNotFoundError('用户不存在')
        return _to_dict(user)

    @staticmethod
    def login(db, username: str, password: str) -> dict:
        user = dao.get_user_by_username(db, username)
        if user is None or _hash_password(password) != user.password_hash:
            raise PasswordError('账号或密码错误')
        if user.status != '正常':
            raise PasswordError('账号已禁用')
        return _to_dict(user)
