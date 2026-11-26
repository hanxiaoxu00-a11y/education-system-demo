# -*- coding: utf-8 -*-
"""
获取 MySQL 数据库 pj1_student_platform 的全部建表语句，
生成可直接拼进 NL2SQL 提示词的 metadata 文本。

依赖: pip install pymysql
"""

import os
import re

import pymysql

from config import settings

# 数据库连接配置（优先读环境变量，避免密码硬编码进代码）
DB_CONFIG = {
    "host": settings.DB_HOST,
    "port": settings.DB_PORT,
    "user": settings.DB_USER,
    "password": settings.DB_PASSWORD,
    "database": settings.DB_NAME,
    "charset": settings.DB_CHARSET,
}


def get_metadata(db_config: dict = None,
                 with_table_comment_header: bool = True,
                 clean_auto_increment: bool = True) -> str:
    """
    读取库内全部表/视图的 CREATE 语句，返回拼接好的 metadata 字符串。

    参数:
        db_config: 自定义连接配置，默认使用 DB_CONFIG
        with_table_comment_header: 是否在每张表前加一行注释头（表名+表注释），便于 LLM 定位
        clean_auto_increment: 是否去掉 DDL 里的 AUTO_INCREMENT=xxx（对 NL2SQL 无用且会漂移）
    """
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
