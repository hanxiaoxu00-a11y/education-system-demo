# ==================================================================
# core/transactions.py — 写入事务
# ==================================================================
# 用途：统一管理业务提交、异常回滚和约束冲突。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 装饰器、提交与回滚
# 工作原理：
#   1. 通过装饰器或上下文管理器包裹写操作。
#   2. 成功提交，失败回滚，按入口处理约束错误。
# ==================================================================

from functools import wraps

def transactional(fn):
    """只在业务操作整体成功后提交。"""
    @wraps(fn)
    def run(db, *args, **kwargs):
        try:
            result = fn(db, *args, **kwargs)
            db.commit()
            return result
        except Exception:
            db.rollback()
            raise
    return run
from contextlib import contextmanager
from sqlalchemy.exc import IntegrityError
from core.errors import BusinessError

@contextmanager
def write_operation(db, action):
    try:
        yield
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BusinessError(409, f"{action}失败，数据不符合约束") from exc
    except Exception:
        db.rollback()
        raise
