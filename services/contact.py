# ==================================================================
# services/contact.py — 通讯录服务
# ==================================================================
# 用途：清理检索词并控制联系方式的返回范围。
# 难度：⭐（1 星）
# ==================================================================
# 核心概念：
#   - 空白处理、字段可见性
# 工作原理：
#   1. 去掉首尾空白，空关键词直接返回空列表。
#   2. 向 DAO 传递数量上限和公开字段选项。
# ==================================================================

from dao import contact

def query_contacts(db, keyword, limit=10, *, public_only=False):
    if not keyword.strip():
        return []
    return contact.query_contacts(db, keyword=keyword.strip(), limit=limit, public_only=public_only)
