# -*- coding: utf-8 -*-
"""
客服 Agent 的数据访问层（DAO）

只负责和数据库打交道：增、删、改、查。
业务逻辑不写在这里，放到 service 里。

三张表：
    course_project      课程与项目表
    event_lecture       活动与讲座表
    event_registration  活动报名表
"""
from sqlalchemy import text

from db_model.course_project import CourseProject
from db_model.event_lecture import EventLecture
from db_model.event_registration import EventRegistration


# ============================================================
# 1. 课程与项目表 course_project
# ============================================================
def course_project_add(db, project_name, category=None, description=None,
                       target_audience=None, tuition_range=None):
    """新增一条课程与项目记录，返回新增后的对象"""
    row = CourseProject(
        project_name=project_name,
        category=category,
        description=description,
        target_audience=target_audience,
        tuition_range=tuition_range,
    )
    db.add(row)
    db.commit()
    # 提交后刷新，才能拿到数据库生成的自增 id
    db.refresh(row)
    return row


def course_project_get_by_id(db, project_id):
    """
    按 id 查一条记录，查不到返回 None
    逻辑删除：只查 is_deleted = 0 的记录
    """
    return db.query(CourseProject).filter(
        CourseProject.id == project_id,
        CourseProject.is_deleted == 0,
    ).first()


def course_project_list(db, skip=0, limit=10):
    """分页查询全部记录（只查未删除的）"""
    return (db.query(CourseProject)
            .filter(CourseProject.is_deleted == 0)
            .order_by(CourseProject.id.asc())
            .offset(skip)
            .limit(limit)
            .all())


def course_project_update(db, project_id, update_dict):
    """
    按 id 修改记录
    update_dict 里只放需要改的字段，值为 None 的字段跳过
    """
    row = course_project_get_by_id(db, project_id)
    if row is None:
        return None

    for key, value in update_dict.items():
        if value is not None:
            setattr(row, key, value)

    db.commit()
    db.refresh(row)
    return row


def course_project_delete(db, project_id):
    """
    按 id 删除记录（逻辑删除，不真删数据）
    删除成功返回 True，查不到返回 False
    """
    row = course_project_get_by_id(db, project_id)
    if row is None:
        return False
    # 逻辑删除：只打标记，数据保留在库里
    row.is_deleted = 1
    db.commit()
    return True


# ============================================================
# 2. 活动与讲座表 event_lecture
# ============================================================
def event_lecture_add(db, event_name, start_time, event_type=None,
                      location=None, max_participants=None, current_participants=0):
    """新增一条活动与讲座记录，返回新增后的对象"""
    row = EventLecture(
        event_name=event_name,
        event_type=event_type,
        start_time=start_time,
        location=location,
        max_participants=max_participants,
        current_participants=current_participants,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def event_lecture_get_by_id(db, event_id):
    """按 id 查一条记录，查不到返回 None（只查未删除的）"""
    return db.query(EventLecture).filter(
        EventLecture.id == event_id,
        EventLecture.is_deleted == 0,
    ).first()


def event_lecture_list(db, skip=0, limit=10):
    """分页查询全部记录，按开始时间升序排列（只查未删除的）"""
    return (db.query(EventLecture)
            .filter(EventLecture.is_deleted == 0)
            .order_by(EventLecture.start_time.asc())
            .offset(skip)
            .limit(limit)
            .all())


def event_lecture_update(db, event_id, update_dict):
    """
    按 id 修改记录
    update_dict 里只放需要改的字段，值为 None 的字段跳过
    """
    row = event_lecture_get_by_id(db, event_id)
    if row is None:
        return None

    for key, value in update_dict.items():
        if value is not None:
            setattr(row, key, value)

    db.commit()
    db.refresh(row)
    return row


def event_lecture_find_by_name(db, keyword):
    """
    按活动名称模糊查找活动（供"按名称报名"使用）

    匹配规则：
        1. 先精确匹配
        2. 再模糊匹配（LIKE %keyword%）
        3. 有多条时，优先选未满员的
        4. 都没满员时，选开始时间最近的

    查不到返回 None（只查未删除的）
    """
    # 1. 先试精确匹配
    exact = db.query(EventLecture).filter(
        EventLecture.event_name == keyword,
        EventLecture.is_deleted == 0,
    ).first()
    if exact is not None:
        return exact

    # 2. 模糊匹配
    candidates = db.query(EventLecture).filter(
        EventLecture.event_name.like(f'%{keyword}%'),
        EventLecture.is_deleted == 0,
    ).order_by(EventLecture.start_time.asc()).all()

    if not candidates:
        return None

    # 3. 优先返回未满员的
    for item in candidates:
        if item.max_participants is None:
            return item
        if item.current_participants is not None and item.current_participants < item.max_participants:
            return item

    # 4. 全部满员时，返回最近的（让后续逻辑给出"已满"提示）
    return candidates[0]


def event_lecture_delete(db, event_id):
    """
    按 id 删除记录（逻辑删除，不真删数据）
    删除成功返回 True，查不到返回 False
    """
    row = event_lecture_get_by_id(db, event_id)
    if row is None:
        return False
    # 逻辑删除：只打标记
    row.is_deleted = 1
    db.commit()
    return True


def event_lecture_has_registration(db, event_id):
    """检查这个活动下面还有没有有效报名记录（只算未删除的），有就返回条数"""
    return db.query(EventRegistration).filter(
        EventRegistration.event_id == event_id,
        EventRegistration.is_deleted == 0,
    ).count()


# ============================================================
# 3. 活动报名表 event_registration
# ============================================================
def event_registration_add(db, event_id, customer_id_card, customer_name,
                           customer_phone, status='已报名'):
    """新增一条活动报名记录，返回新增后的对象"""
    row = EventRegistration(
        event_id=event_id,
        customer_id_card=customer_id_card,
        customer_name=customer_name,
        customer_phone=customer_phone,
        status=status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def event_registration_get_by_id(db, registration_id):
    """按 id 查一条记录，查不到返回 None（只查未删除的）"""
    return db.query(EventRegistration).filter(
        EventRegistration.id == registration_id,
        EventRegistration.is_deleted == 0,
    ).first()


def event_registration_check_exists(db, event_id, customer_id_card):
    """
    检查这个身份证是否已经报名过这个活动（防重复报名）

    返回 True 表示已存在有效报名（未删除，且状态不是"已取消"）
    """
    count = db.query(EventRegistration).filter(
        EventRegistration.event_id == event_id,
        EventRegistration.customer_id_card == customer_id_card,
        EventRegistration.status != '已取消',
        EventRegistration.is_deleted == 0,
    ).count()
    return count > 0


def event_registration_list(db, skip=0, limit=10):
    """分页查询全部记录，按创建时间倒序排列（只查未删除的）"""
    return (db.query(EventRegistration)
            .filter(EventRegistration.is_deleted == 0)
            .order_by(EventRegistration.create_time.desc())
            .offset(skip)
            .limit(limit)
            .all())


def event_registration_update(db, registration_id, update_dict):
    """
    按 id 修改记录
    update_dict 里只放需要改的字段，值为 None 的字段跳过
    """
    row = event_registration_get_by_id(db, registration_id)
    if row is None:
        return None

    for key, value in update_dict.items():
        if value is not None:
            setattr(row, key, value)

    db.commit()
    db.refresh(row)
    return row


def event_registration_delete(db, registration_id):
    """
    按 id 删除记录（逻辑删除，不真删数据）
    删除成功返回 True，查不到返回 False
    """
    row = event_registration_get_by_id(db, registration_id)
    if row is None:
        return False
    # 逻辑删除：只打标记
    row.is_deleted = 1
    db.commit()
    return True


# ============================================================
# 4. 自然语言转 SQL 查询用：执行一段查询 SQL
# ============================================================
def run_select_sql(db, sql):
    """
    执行一段 SELECT 语句，返回 [ {列名: 值, ...}, ... ]

    这里只给 NL2SQL 用，SQL 一定是 service 层已经校验过的查询语句。
    """
    result = db.execute(text(sql))
    # 取出列名
    columns = list(result.keys())
    # 每行转成一个字典
    rows = []
    for item in result.fetchall():
        row_dict = {}
        for index, column_name in enumerate(columns):
            value = item[index]
            # 时间类型转成字符串，否则接口返回 JSON 会报错
            if hasattr(value, 'strftime'):
                value = value.strftime('%Y-%m-%d %H:%M:%S')
            row_dict[column_name] = value
        rows.append(row_dict)
    return rows
