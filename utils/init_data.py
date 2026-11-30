# -*- coding: utf-8 -*-
"""
数据库初始化。

启动时检查：库不存在 / 表不存在 / 数据为空，就执行 sqls 下的脚本补齐；
三者都已存在则什么都不做。

执行顺序：
    1. sqls/建库+建表+插入模拟数据.sql
    2. sqls/员工信息表+部门表.sql
    3. sqls/售后反馈工单表新增字段+插数.sql

说明：
- 库名以 config.settings.DB_NAME 为准，SQL 脚本里的建库/删库/USE/SHOW/查询语句会被忽略。
- 本模块只补缺失，不做表结构变更；需要改结构时，由开发者手动删除数据库后重启应用。
"""

from pathlib import Path

import pymysql

from config import settings

# sqls 目录与项目根目录同级
SQL_DIR = Path(__file__).resolve().parent.parent / 'sqls'

SQL_FILES = [
    '建库+建表+插入模拟数据.sql',
    '客服Agent测试数据_三张表各50条.sql',
    '员工信息表+部门表.sql',
    '售后反馈工单表新增字段+插数.sql',
    '班级班主任映射表.sql',
    '全域经营报告表+演示线索.sql',
]

# 判断"表/数据是否已存在"的基准表
BASE_TABLE = 'sys_user'

# 演示数据里邮箱要指向测试邮箱（.env 的 EMAIL_FROM）的用户：班主任王建国、学生张伟。
# SQL 脚本里是 example.com 占位地址，不回填的话审批/预警通知发不出去。
DEMO_MAIL_USERS = ('wangjianguo', 'zhangwei')

# 不执行的库级/查询类语句
SKIP_PREFIXES = ('SHOW', 'USE', 'SELECT', 'CREATE DATABASE', 'DROP DATABASE')

# 可忽略的 MySQL 错误码：表已存在 / 列已存在
IGNORABLE_ERRORS = (1050, 1060)


def _connect(with_db: bool = True) -> pymysql.connections.Connection:
    kwargs = {
        'host': settings.DB_HOST,
        'port': settings.DB_PORT,
        'user': settings.DB_USER,
        'password': settings.DB_PASSWORD,
        'charset': settings.DB_CHARSET,
        'autocommit': True,
    }
    if with_db:
        kwargs['database'] = settings.DB_NAME
    return pymysql.connect(**kwargs)


def _database_exists() -> bool:
    conn = _connect(with_db=False)
    try:
        with conn.cursor() as cur:
            cur.execute('SHOW DATABASES LIKE %s', (settings.DB_NAME,))
            return cur.fetchone() is not None
    finally:
        conn.close()


def _create_database():
    conn = _connect(with_db=False)
    try:
        with conn.cursor() as cur:
            cur.execute(
                f'CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` '
                f'DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'
            )
    finally:
        conn.close()


def _table_exists(cur, table: str) -> bool:
    cur.execute(
        'SELECT COUNT(*) FROM information_schema.tables '
        'WHERE table_schema = %s AND table_name = %s',
        (settings.DB_NAME, table),
    )
    return cur.fetchone()[0] > 0


def _has_data(cur) -> bool:
    cur.execute(f'SELECT COUNT(*) FROM `{BASE_TABLE}`')
    return cur.fetchone()[0] > 0


def _split_sql(sql_text: str) -> list:
    """按分号切分 SQL，跳过 -- 行注释，字符串内部的引号与分号不参与切分"""
    statements, buf = [], []
    quote = None
    i, length = 0, len(sql_text)

    while i < length:
        ch = sql_text[i]

        if quote:
            buf.append(ch)
            if ch == '\\' and quote != '`' and i + 1 < length:
                # 反斜杠转义，原样带走下一个字符
                buf.append(sql_text[i + 1])
                i += 2
                continue
            if ch == quote:
                # 相邻两个引号是转义写法，不算结束
                if i + 1 < length and sql_text[i + 1] == quote:
                    buf.append(sql_text[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue

        if ch in ("'", '"', '`'):
            quote = ch
            buf.append(ch)
            i += 1
            continue

        if ch == '-' and sql_text.startswith('--', i):
            # 行注释，跳到行尾（保留换行，避免两条语句粘连）
            nl = sql_text.find('\n', i)
            i = length if nl == -1 else nl
            continue

        if ch == ';':
            stmt = ''.join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue

        buf.append(ch)
        i += 1

    tail = ''.join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def _is_skipped(stmt: str) -> bool:
    head = stmt.lstrip('( \t\r\n').upper()
    return head.startswith(SKIP_PREFIXES)


def _run_scripts(conn):
    executed = 0
    for filename in SQL_FILES:
        path = SQL_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f'找不到初始化脚本: {path}')

        # 脚本里写死了演示库名，统一替换成配置里的库名，避免建到别的库里
        sql_text = path.read_text(encoding='utf-8-sig')
        sql_text = sql_text.replace('`edu_ai`', f'`{settings.DB_NAME}`')
        sql_text = sql_text.replace("`EDU_AI`", f'`{settings.DB_NAME}`')

        with conn.cursor() as cur:
            for stmt in _split_sql(sql_text):
                if _is_skipped(stmt):
                    continue
                try:
                    cur.execute(stmt)
                except pymysql.err.MySQLError as exc:
                    # 重复执行时表/列已存在，跳过即可
                    if exc.args and exc.args[0] in IGNORABLE_ERRORS:
                        continue
                    raise RuntimeError(
                        f'执行 {filename} 失败: {exc}\n{stmt[:200]}'
                    ) from exc
                executed += 1
    print(f'  ✔ 已执行 {executed} 条 SQL 语句')
    with conn.cursor() as cur:
        _sync_demo_emails(cur)


def _sync_demo_emails(cur):
    """把演示用户的邮箱指向 .env 的 EMAIL_FROM（SQL 脚本里是 example.com 占位地址）"""
    if not settings.EMAIL_FROM:
        return
    cur.execute(
        f'UPDATE `sys_user` SET `email` = %s WHERE `username` IN ({",".join(["%s"] * len(DEMO_MAIL_USERS))})',
        (settings.EMAIL_FROM, *DEMO_MAIL_USERS),
    )


def _missing_columns(cur) -> list[str]:
    """关键新增列检测：库已存在但缺列时给出重建提示（init_data 不做结构变更）"""
    expected = {'student_emotion_log': ('risk_level', 'risk_dimensions')}
    missing = []
    for table, cols in expected.items():
        cur.execute(f"SHOW COLUMNS FROM `{table}`")
        existing = {row[0] for row in cur.fetchall()}
        missing.extend(f'{table}.{c}' for c in cols if c not in existing)
    return missing


def init_database():
    """
    库/表/数据缺失时自动补齐，全部存在则直接返回。
    """
    if not _database_exists():
        _create_database()
        print(f'  ✔ 已创建数据库 {settings.DB_NAME}')
    else:
        print(f'  · 数据库 {settings.DB_NAME} 已存在')

    conn = _connect()
    try:
        with conn.cursor() as cur:
            tables_ready = _table_exists(cur, BASE_TABLE)
            data_ready = tables_ready and _has_data(cur)

        if tables_ready and data_ready:
            with conn.cursor() as cur:
                missing = _missing_columns(cur)
            if missing:
                print(f'  ⚠ 表结构缺少新增列：{", ".join(missing)}')
                print('  ⚠ 请删除数据库后重启以重建表（init_data 不做结构变更，否则相关接口会 500）')
            else:
                print('  · 表与测试数据已存在, 跳过初始化')
            return

        reason = '缺少数据表' if not tables_ready else '数据表为空'
        print(f'  · {reason}, 开始导入 sqls 脚本')
        _run_scripts(conn)
        print('  ✔ 数据库初始化完成')
    finally:
        conn.close()


if __name__ == '__main__':
    init_database()
