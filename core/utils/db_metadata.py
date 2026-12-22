# ==================================================================
# core/utils/db_metadata.py — 数据库结构导出
# ==================================================================
# 用途：收集 MySQL 数据表的建表语句。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 表元数据、建表语句
# 工作原理：
#   1. 连接配置指定的数据库并枚举表。
#   2. 读取表结构并整理 SQL 文本。
# ==================================================================


"""获取 MySQL 数据库 pj1_student_platform 的全部建表语句，"""
import re
import pymysql
from config import settings
# 数据库连接配置（优先读环境变量，避免密码硬编码进代码）
DB_CONFIG = {"host": settings.DB_HOST, "port": settings.DB_PORT, "user": settings.DB_USER,
    "password": settings.DB_PASSWORD, "database": settings.DB_NAME, "charset": settings.DB_CHARSET,}

def get_metadata(db_config: dict = None, with_table_comment_header: bool = True,
                 clean_auto_increment: bool = True) -> str:
    """读取库内全部表/视图的 CREATE 语句，返回拼接好的 metadata 字符串。"""
    cfg = dict(db_config or DB_CONFIG)
    conn = pymysql.connect(**cfg)
    try:
        parts = [f"-- database: {cfg['database']}"]
        with conn.cursor() as cur:
            # SHOW FULL TABLES: 第二列区分 BASE TABLE / VIEW
            cur.execute("SHOW FULL TABLES")
            tables = cur.fetchall()
            parts.append(f"-- 共 {len(tables)} 个表/视图\n")
            for name, table_type in tables:
                if table_type == "VIEW":
                    cur.execute("SHOW CREATE VIEW `%s`" % name)
                else:
                    cur.execute("SHOW CREATE TABLE `%s`" % name)
                ddl = cur.fetchone()[1]
                if clean_auto_increment:
                    ddl = re.sub(r"\s*AUTO_INCREMENT=\d+", "", ddl)
                header = ""
                if with_table_comment_header:
                    # 从 DDL 里提取表注释，没有则为空
                    m = re.search(r"COMMENT='((?:[^']|'')*)'", ddl.split("\n")[-1])
                    comment = m.group(1) if m else ""
                    kind = "视图" if table_type == "VIEW" else "表"
                    header = f"-- [{kind}] {name} {comment}\n".rstrip() + "\n"
                parts.append(f"{header}{ddl};\n")
        return "\n".join(parts)
    finally:
        conn.close()
if __name__ == "__main__":
    metadata = get_metadata()
    print(metadata)
