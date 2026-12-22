# ==================================================================
# services/student_rules.py — 学生规则工具
# ==================================================================
# 用途：按关键词匹配学业节点，并保存学生关怀画像。
# 难度：⭐⭐⭐（3 星）
# ==================================================================
# 核心概念：
#   - 关键词评分、画像更新
# 工作原理：
#   1. 学业路径对候选节点评分，选出最匹配的一项。
#   2. 关怀路径把情绪和风险信息整理为画像记录。
# ==================================================================

import json
from datetime import datetime
from models.care import StudentPsychProfile
from models.education import StudentAcademicNode
from dao.student_agent_dao import list_academic_nodes

def find_academic_node_by_keyword(db, student_id: int, keyword: str) -> StudentAcademicNode | None:
    """从 reason/content 中反向匹配学生的学业节点（title 或 course_name 出现在 keyword 里）"""
    if not keyword:
        return None
    # 不做 SQL contains（keyword 通常是完整句子，title 是短语，contains 方向反了）
    nodes = list_academic_nodes(db, student_id, only_future=False)
    if not nodes:
        return None
    kw_lower = keyword.lower()
    scored = []
    for n in nodes:
        title_match = (n.title or '') in kw_lower
        course_match = (n.course_name or '') in kw_lower if n.course_name else False
        if title_match or course_match:
            # 考试节点优先级最高，title 匹配 > course 匹配
            score = 0
            if n.node_type in ('考试', 'EXAM', 'exam'):
                score += 10
            if title_match:
                score += 5
            scored.append((score, n))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]

def save_psych_profile(db, student_id: int, emotion_tag: str, emotion_score: int,
                       now: datetime, profile) -> StudentPsychProfile:
    history = []
    if profile and profile.emotion_history:
        try:
            history = json.loads(profile.emotion_history)
            if not isinstance(history, list):
                history = []
        except (TypeError, ValueError):
            history = []
    history.append({'time': now.strftime('%Y-%m-%d %H:%M:%S'), 'tag': emotion_tag, 'score': emotion_score,})
    history = history[-20:]
    if profile is None:
        profile = StudentPsychProfile(student_id=student_id, update_time=now)
        db.add(profile)
    profile.latest_emotion_tag = emotion_tag
    profile.emotion_score = emotion_score
    profile.last_interaction_time = now
    profile.emotion_history = json.dumps(history, ensure_ascii=False)
    profile.update_time = now
    db.flush()
    return profile
