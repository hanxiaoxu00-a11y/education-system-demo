# ==================================================================
# db_manager.py — 数据库会话
# ==================================================================
# 用途：创建 SQLAlchemy 引擎、会话工厂和模型基类。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 引擎、会话生命周期、声明式基类
# 工作原理：
#   1. 读取连接地址并绑定 session_maker。
#   2. 通过 get_db 提供请求会话，在 finally 中关闭。
# ==================================================================

import sqlalchemy
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
from config import settings
engine=sqlalchemy.create_engine(settings.DB_URL)
session_maker = sessionmaker(bind=engine)
Base = declarative_base()

def get_db():
    db_sess = session_maker()
    try:
        yield db_sess
    finally:
        db_sess.close()
