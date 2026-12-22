# ==================================================================
# dao/customer_service_dao.py — 客服数据访问
# ==================================================================
# 用途：封装课程、活动与报名的通用存取和专项查询。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 活动关联、报名查重、逻辑删除
# 工作原理：
#   1. 通过 ActiveRecords 操作对应业务表。
#   2. 匹配活动、检查报名关系或执行查询语句。
# ==================================================================

from sqlalchemy import text
from models.events import CourseProject, EventLecture, EventRegistration

class ActiveRecords:
    """共享逻辑删除、分页和写入刷新，事务由调用方提交。"""
    def __init__(self, model, order):
        self.model, self.order = model, order

    def get(self, db, record_id):
        return db.query(self.model).filter_by(id=record_id, is_deleted=0).first()

    def page(self, db, skip=0, limit=10):
        return db.query(self.model).filter_by(is_deleted=0).order_by(self.order).offset(skip).limit(limit).all()

    def add(self, db, **fields):
        row = self.model(**fields)
        db.add(row)
        db.flush()
        db.refresh(row)
        return row

    def update(self, db, record_id, fields):
        row = self.get(db, record_id)
        if row is not None:
            for key, value in fields.items():
                if value is not None:
                    setattr(row, key, value)
            db.flush()
            db.refresh(row)
        return row

    def delete(self, db, record_id):
        return self.update(db, record_id, {"is_deleted": 1}) is not None

projects = ActiveRecords(CourseProject, CourseProject.id.asc())
events = ActiveRecords(EventLecture, EventLecture.start_time.asc())
registrations = ActiveRecords(EventRegistration, EventRegistration.create_time.desc())

def matching_events(db, keyword):
    return db.query(EventLecture).filter(EventLecture.event_name.like(f'%{keyword}%'),
        EventLecture.is_deleted == 0,).order_by(EventLecture.start_time.asc()).all()

def event_lecture_has_registration(db, event_id):
    return db.query(EventRegistration).filter(EventRegistration.event_id == event_id,
        EventRegistration.is_deleted == 0,).count()

def event_registration_check_exists(db, event_id, customer_id_card):
    count = db.query(EventRegistration).filter(EventRegistration.event_id == event_id,
        EventRegistration.customer_id_card == customer_id_card, EventRegistration.status != '已取消',
        EventRegistration.is_deleted == 0,).count()
    return count > 0

def run_select_sql(db, sql):
    """执行一段 SELECT 语句，返回 [ {列名: 值, ...}, ... ]"""
    result = db.execute(text(sql))
    columns = list(result.keys())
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
