import json
from datetime import date, datetime, timedelta

from api_body.student_agent_body import EMOTION_TAG_CHOICES, RISK_LEVEL_CHOICES
from dao import student_agent_dao as dao
from integration import build_academic_client, build_crm_client
from integration.base import ExternalNotFoundError, ExternalServiceError
from utils.sendmail import send_mail_163

# 高危：自伤、自杀、伤人倾向
HIGH_RISK_KEYWORDS = (
    '自杀', '自残', '轻生', '不想活', '活不下去', '结束生命', '伤害自己', '想死',
)
# 中风险：明显情绪困扰
MID_RISK_KEYWORDS = (
    '崩溃', '绝望', '抑郁', '失眠', '焦虑', '撑不住', '压力很大', '害怕',
)
ANXIETY_KEYWORDS = ('焦虑', '紧张', '压力', '考试', '失眠', '担心')
LOW_KEYWORDS = ('难过', '低落', '伤心', '孤独', '想家', '委屈', '哭')
HAPPY_KEYWORDS = ('开心', '高兴', '兴奋', '期待', '顺利')

EMOTION_SCORE = {
    '平稳': 80,
    '兴奋': 90,
    '焦虑': 45,
    '低落': 35,
}

# 相同内容在窗口内重复提交视为同一次请求（幂等），不重复建单
DUPLICATE_WINDOW = timedelta(minutes=10)
# 同一学生 30 分钟内重复高危只保留一条预警（ISSUE-038），避免老师被反复轰炸
ALERT_DEDUP_WINDOW = timedelta(minutes=30)

# 否定词/转述标记：用于降低"我没有想死""我同学想自杀"这类句子的误判
NEGATION_WORDS = ('没有', '不想', '不会', '并不', '并没有', '不是', '并非', '从不', '从未', '没', '不', '未', '别')
THIRD_PERSON_CUES = (
    '同学', '朋友', '室友', '舍友', '同事', '别人', '有人',
    '他说', '她说', '他想', '她想', '他觉得', '她觉得',
    '他最近', '她最近', '他总', '她总',
)


class StudentNotFoundError(ValueError):
    """学号/用户 ID 未匹配到学生账号"""


def _get_student(db, student_id):
    student = dao.get_student(db, student_id)
    if student is None:
        raise StudentNotFoundError('未找到该学生，请核对学号')
    return student


def _is_negated(text: str, index: int) -> bool:
    """关键词前紧邻否定词时，视为否定表达（如"没有想死"）"""
    prefix = text[max(0, index - 6):index]
    return any(prefix.endswith(word) for word in NEGATION_WORDS)


def _is_third_person(text: str, index: int) -> bool:
    """关键词附近出现他人指代时，视为转述他人而非本人风险"""
    prefix = text[max(0, index - 12):index]
    return any(cue in prefix for cue in THIRD_PERSON_CUES)


def _detect_risk(text: str) -> str:
    for keyword in HIGH_RISK_KEYWORDS:
        start = text.find(keyword)
        while start != -1:
            if not _is_negated(text, start) and not _is_third_person(text, start):
                return '高'
            start = text.find(keyword, start + len(keyword))
    if any(k in text for k in MID_RISK_KEYWORDS):
        return '中'
    return '低'


def _detect_emotion(text: str) -> str:
    if any(k in text for k in ANXIETY_KEYWORDS):
        return '焦虑'
    if any(k in text for k in LOW_KEYWORDS):
        return '低落'
    if any(k in text for k in HAPPY_KEYWORDS):
        return '兴奋'
    return '平稳'


def submit_leave(db, body) -> dict:
    """提交请假/行政申请，写入 student_admin_service（待审批）"""
    student = _get_student(db, body.student_id)

    content = (body.reason or body.content or '').strip()
    if not content:
        raise ValueError('请补充请假事由')
    service_type = (body.service_type or '请假').strip()[:20]
    if service_type == '请假' and not (body.start_time and body.end_time):
        raise ValueError('请补充请假开始和结束时间')
    if body.start_time and body.end_time and body.end_time < body.start_time:
        raise ValueError('结束时间不能早于开始时间')

    now = datetime.now()
    reason = content[:255]
    existing = dao.find_recent_admin_service(
        db, student.id, service_type, reason, body.start_time, body.end_time,
        now - DUPLICATE_WINDOW,
    )
    if existing is not None:
        return {'message': 'success', 'data': {
            'id': existing.id,
            'student_name': student.real_name,
            'service_type': existing.service_type,
            'status': existing.status,
            'approver_id': existing.approver_id,
            'related_academic_id': existing.related_academic_id,
            'create_time': existing.create_time.strftime('%Y-%m-%d %H:%M:%S')
            if existing.create_time else None,
            'approver_notified': False,
            'duplicate': True,
        }}

    # 缓考场景：自动从 reason 关键词匹配学生的学业节点
    related_academic_id = body.related_academic_id
    if not related_academic_id and service_type == '缓考':
        node = dao.find_academic_node_by_keyword(db, student.id, reason)
        if node:
            related_academic_id = node.id

    # 按学生班级确定班主任；未配置映射时 approver_id 为 None，并在响应里给出警告
    mapping = dao.get_headteacher(db, student.department)
    approver_id = mapping.teacher_id if mapping else None
    row = dao.create_admin_service(
        db,
        student_id=student.id,
        service_type=service_type,
        start_time=body.start_time,
        end_time=body.end_time,
        reason=reason,
        approver_id=approver_id,
        related_academic_id=related_academic_id,
        now=now,
    )
    # 在 commit 前取好返回值，避免 expire_on_commit 触发额外查询
    data = {
        'id': row.id,
        'student_name': student.real_name,
        'service_type': row.service_type,
        'status': row.status,
        'approver_id': approver_id,
        'related_academic_id': row.related_academic_id,
        'create_time': now.strftime('%Y-%m-%d %H:%M:%S'),
    }
    db.commit()

    # 推送班主任审批（邮件）；无映射时明确返回警告，便于排查
    data['approver_notified'] = False
    if approver_id is None:
        data['warning'] = f'班级 {student.department} 未配置班主任，申请待分配审批人'
    else:
        teacher = dao.get_user(db, approver_id)
        if teacher:
            text = (
                f"{student.real_name}（{student.department}）提交了{row.service_type}申请，"
                f"单号 {row.id}，事由：{content[:100]}。请及时审批。"
            )
            data['approver_notified'] = _send_email(
                teacher.email or teacher.contact_info, '新的行政申请待审批', text
            )
    return {'message': 'success', 'data': data}


def _psych_remark(content: str, trigger_reason: str) -> str:
    """情绪流水 remark：优先用模型给老师看的客观摘要，缺省才用首句，不存整段对话"""
    reason = ' '.join((trigger_reason or '').split())
    if reason:
        return reason[:255]
    return _summarize(content)[:255]


def handle_psychology(db, body) -> dict:
    """记录情绪画像与流水，高危时写入心理预警

    风险/情绪判定以 Dify 模型的结构化输出为准（ISSUE-034）；只有模型未传或
    parse_ok=false 时才回退关键词判定，并在返回体标 risk_source=fallback。
    高危 30 分钟内重复触发复用同一预警（ISSUE-038），邮件只发一次。
    """
    student = _get_student(db, body.student_id)

    content = (body.content or '').strip()
    if not content:
        raise ValueError('心理关怀内容不能为空')

    now = datetime.now()
    model_risk = body.risk_level
    if model_risk in RISK_LEVEL_CHOICES and body.parse_ok is not False:
        risk_level = model_risk
        risk_source = 'model'
    else:
        risk_level = _detect_risk(content)
        risk_source = 'fallback'

    emotion_tag = body.emotion_tag
    if emotion_tag not in EMOTION_TAG_CHOICES:
        emotion_tag = _detect_emotion(content)
    emotion_score = body.emotion_score
    if emotion_score is None:
        emotion_score = 20 if risk_level == '高' else EMOTION_SCORE[emotion_tag]
    if risk_level == '高':
        # 高危时情绪分不高估：模型给的高分压回困扰区间，标签缺省按低落
        emotion_score = min(emotion_score, 20)
        if body.emotion_tag is None:
            emotion_tag = '低落'

    reason_text = ' '.join((body.trigger_reason or '').split())
    evidence = [item for item in (body.risk_evidence or []) if item][:3]
    trigger_reason = reason_text
    if evidence:
        prefix = '；原话：' if trigger_reason else '原话：'
        trigger_reason = trigger_reason + prefix + '；'.join(evidence)
    trigger_reason = (trigger_reason or content)[:1000]

    profile = dao.save_psych_profile(db, student.id, emotion_tag, emotion_score, now)
    dao.create_emotion_log(
        db,
        student_id=student.id,
        log_date=date.today(),
        emotion_tag=emotion_tag,
        emotion_score=emotion_score,
        remark=_psych_remark(content, reason_text),
        source=(body.source or '对话')[:20],
        risk_level=risk_level,
        risk_dimensions=body.report_dimensions,
    )

    alert_id = None
    teacher_id = None
    teacher_name = None
    duplicate = False
    if risk_level == '高':
        # 30 分钟内已有未解除的高危预警：复用，不重复建单/发邮件
        recent = dao.find_recent_psych_alert(db, student.id, now - ALERT_DEDUP_WINDOW)
        if recent is not None:
            alert_id = recent.id
            teacher_id = recent.teacher_id
            duplicate = True
        else:
            # 按班级映射分配跟进老师，与请假审批人同一来源
            mapping = dao.get_headteacher(db, student.department)
            teacher_id = mapping.teacher_id if mapping else None
            alert = dao.create_psych_alert(
                db,
                student_id=student.id,
                trigger_reason=trigger_reason,
                risk_level=risk_level,
                teacher_id=teacher_id,
            )
            alert_id = alert.id
        if teacher_id:
            teacher = dao.get_user(db, teacher_id)
            teacher_name = teacher.real_name if teacher else None

    data = {
        'student_name': student.real_name,
        'profile_id': profile.id,
        'emotion_tag': emotion_tag,
        'emotion_score': emotion_score,
        'risk_level': risk_level,
        'risk_source': risk_source,
        'risk_dimensions': list(body.risk_dimensions or []),
        'report_dimensions': list(body.report_dimensions or []),
        'need_human': bool(body.need_human) or risk_level == '高',
        'suggested_action': (body.suggested_action or '')[:50],
        'alert_id': alert_id,
        'teacher_id': teacher_id,
        'teacher_name': teacher_name,
        'duplicate': duplicate,
    }
    db.commit()

    # 高危预警邮件通知跟进老师（同一事件只发一次）；无班主任映射时明确告警
    if alert_id is not None:
        data['teacher_notified'] = False
        if duplicate:
            pass
        elif teacher_id is None:
            data['warning'] = f'班级 {student.department} 未配置班主任，高危预警待分配跟进老师'
        else:
            teacher = dao.get_user(db, teacher_id)
            if teacher:
                text = (
                    f"【心理高危预警】学生 {student.real_name}（{student.department}，学号 {student.username}）"
                    f"触发高危预警，预警单号 {alert_id}。触发原因：{trigger_reason[:300]}。"
                    f"请尽快联系学生介入干预，并在企业助手中更新跟进状态。"
                )
                data['teacher_notified'] = _send_email(
                    teacher.email or teacher.contact_info, '学生心理高危预警', text
                )
    return {'message': 'success', 'data': data}


def _summarize(detail: str) -> str:
    """无 AI 摘要时的兜底：取首句，避免直接截断半句话"""
    text = ' '.join(detail.split())
    for sep in ('。', '！', '？', '.', '!', '?'):
        idx = text.find(sep)
        if 0 < idx < 60:
            return text[:idx + 1]
    return text[:60]


def submit_feedback(db, body) -> dict:
    """提交投诉/建议，生成售后反馈工单"""
    student = _get_student(db, body.student_id)

    detail = (body.content or '').strip()
    if not detail:
        raise ValueError('反馈内容不能为空')

    summary = (getattr(body, 'summary', None) or '').strip() or _summarize(detail)
    summary = summary[:255]
    now = datetime.now()
    existing = dao.find_recent_feedback_ticket(
        db, student.id, detail, now - DUPLICATE_WINDOW
    )
    if existing is not None:
        return {'message': 'success', 'data': {
            'id': existing.id,
            'student_name': student.real_name,
            'summary': existing.content,
            'status': existing.status,
            'expected_hours': 24,
            'create_time': existing.create_time.strftime('%Y-%m-%d %H:%M:%S')
            if existing.create_time else None,
            'duplicate': True,
        }}

    row = dao.create_feedback_ticket(db, student.id, summary, detail, now)
    data = {
        'id': row.id,
        'student_name': student.real_name,
        'summary': summary,
        'status': row.status,
        'expected_hours': 24,
        'create_time': now.strftime('%Y-%m-%d %H:%M:%S'),
    }
    db.commit()
    return {'message': 'success', 'data': data}


def _send_email(to_addr: str, subject: str, text: str) -> bool:
    """统一走邮件通知；没有邮箱地址或发送失败返回 False"""
    if not to_addr or '@' not in to_addr:
        return False
    try:
        send_mail_163(text, to_addr, subject=subject)
        return True
    except Exception as exc:  # SMTP 异常不影响主流程
        print(f'  · 邮件发送失败 {to_addr}: {exc}')
        return False


def _naive(value: datetime) -> datetime:
    """外部时间可能带时区，统一转成本地 naive，便于比较与格式化。"""
    return value.astimezone().replace(tzinfo=None) if value.tzinfo else value


def get_academic(db, student_id) -> dict:
    """查询本人成绩与未来学业节点；配置教务地址时优先实时拉取，失败降级本地缓存"""
    student = _get_student(db, student_id)
    source = 'local'
    warning = None
    client = build_academic_client()

    if client is not None:
        try:
            now = datetime.now()
            score_rows = client.list_scores(student.username)
            node_rows = [
                n for n in client.list_nodes(student.username)
                if _naive(n['node_time']) >= now
            ]
            scores = [
                {
                    'course_name': s['course_name'],
                    'score': float(s['score']),
                    'semester': s.get('semester'),
                }
                for s in score_rows
            ]
            nodes = [
                {
                    'node_type': n.get('node_type') or 'DDL',
                    'title': n['title'],
                    'course_name': n.get('course_name'),
                    'node_time': _naive(n['node_time']).strftime('%Y-%m-%d %H:%M'),
                }
                for n in node_rows
            ]
            source = 'external'
        except ExternalNotFoundError:
            # 外部系统没有该学生：返回空，不回退本地演示数据
            scores, nodes = [], []
            source = 'external'
        except ExternalServiceError as exc:
            warning = f'教务系统暂不可用，已展示本地缓存：{exc.message}'
            source = 'local_cache'

    if source != 'external':
        scores = [
            {'course_name': s.course_name, 'score': float(s.score), 'semester': s.semester}
            for s in dao.list_scores(db, student.id)
        ]
        nodes = [
            {
                'node_type': n.node_type,
                'title': n.title,
                'course_name': n.course_name,
                'node_time': n.node_time.strftime('%Y-%m-%d %H:%M'),
            }
            for n in dao.list_academic_nodes(db, student.id)
        ]

    data = {
        'student_name': student.real_name,
        'scores': scores,
        'upcoming_nodes': nodes,
        'source': source,
    }
    if warning:
        data['warning'] = warning
    return {'message': 'success', 'data': data}


def get_progress(db, student_id) -> dict:
    """查询本人行政申请、投诉工单、留学申请进度；配置 CRM 地址时优先实时拉取"""
    student = _get_student(db, student_id)
    source = 'local'
    warning = None
    crm = build_crm_client()

    if crm is not None:
        try:
            applications = [
                {
                    'stage': a['stage'],
                    'status': a['status'],
                    'progress_note': a['progress_note'],
                    'update_time': _naive(a['updated_at']).strftime('%Y-%m-%d %H:%M')
                    if a.get('updated_at') else None,
                    'missing_materials': a.get('missing_materials') or [],
                }
                for a in crm.list_applications(student.username)
            ]
            source = 'external'
        except ExternalNotFoundError:
            applications = []
            source = 'external'
        except ExternalServiceError as exc:
            warning = f'CRM 暂不可用，已展示本地缓存：{exc.message}'
            source = 'local_cache'

    if source != 'external':
        applications = [
            {
                'stage': a.stage,
                'status': a.status,
                'progress_note': a.progress_note,
                'update_time': a.update_time.strftime('%Y-%m-%d %H:%M') if a.update_time else None,
            }
            for a in dao.list_applications(db, student.id)
        ]

    data = {
        'student_name': student.real_name,
        'admin_services': [
            {
                'id': a.id,
                'service_type': a.service_type,
                'status': a.status,
                'reason': a.reason,
                'approve_comment': a.approve_comment,
                'approve_time': a.approve_time.strftime('%Y-%m-%d %H:%M') if a.approve_time else None,
                'create_time': a.create_time.strftime('%Y-%m-%d %H:%M') if a.create_time else None,
            }
            for a in dao.list_admin_services(db, student.id)
        ],
        'tickets': [
            {
                'id': t.id,
                'summary': t.content,
                'status': t.status,
                'solution': t.solution,
                'update_time': t.update_time.strftime('%Y-%m-%d %H:%M') if t.update_time else None,
            }
            for t in dao.list_feedback_tickets(db, student.id)
        ],
        'applications': applications,
        'source': source,
    }
    if warning:
        data['warning'] = warning
    return {'message': 'success', 'data': data}


def handle_ticket(db, body) -> dict:
    """老师处理工单；已解决时邮件通知学生"""
    ticket = dao.get_feedback_ticket(db, body.ticket_id)
    if ticket is None:
        raise ValueError('工单不存在')
    if body.status not in ('待处理', '处理中', '已解决'):
        raise ValueError('非法的工单状态')

    now = datetime.now()
    try:
        history = json.loads(ticket.process_history or '[]')
    except ValueError:
        history = []
    history.append({
        'time': now.strftime('%Y-%m-%d %H:%M:%S'),
        'status': body.status,
        'operator': body.operator,
        'note': body.note or body.solution,
    })
    ticket.status = body.status
    ticket.process_history = json.dumps(history, ensure_ascii=False)
    ticket.update_time = now
    if body.solution:
        ticket.solution = body.solution

    email_sent = False
    if body.status == '已解决':
        student = dao.get_student(db, str(ticket.student_id))
        contact = (student.email or student.contact_info) if student else ''
        text = f"你的反馈「{ticket.content}」已解决。解决方案：{body.solution or body.note or '详见工单'}。"
        email_sent = _send_email(contact, '投诉反馈处理结果通知', text)
        if email_sent:
            ticket.is_notified = 1

    data = {
        'id': ticket.id,
        'status': ticket.status,
        'is_notified': ticket.is_notified,
        'email_sent': email_sent,
    }
    db.commit()
    return {'message': 'success', 'data': data}


def send_academic_reminders(db, hours: int = 24) -> dict:
    """扫描未来 hours 小时内的学业节点并邮件提醒，供定时任务调用"""
    rows = dao.list_due_academic_nodes(db, hours)
    sent, skipped = 0, []
    for node, user in rows:
        if node.reminded:
            skipped.append({'node_id': node.id, 'student_name': user.real_name,
                            'reason': '已提醒过'})
            continue
        text = (
            f"提醒：{node.node_type}「{node.title}」将于 "
            f"{node.node_time.strftime('%Y-%m-%d %H:%M')} 开始/截止，请提前准备。"
        )
        if _send_email(user.email or user.contact_info, '学业节点提醒', text):
            node.reminded = 1
            sent += 1
        else:
            skipped.append({'node_id': node.id, 'student_name': user.real_name,
                            'reason': '无邮箱或发送失败'})
    db.commit()
    return {
        'message': 'success',
        'data': {'due': len(rows), 'sent': sent, 'skipped': skipped},
    }


def pending_services(db, approver_id: int) -> dict:
    """班主任待审批列表"""
    items = []
    for r in dao.list_pending_services(db, approver_id):
        stu = dao.get_user(db, r.student_id)
        items.append({
            'id': r.id,
            'student_name': stu.real_name if stu else str(r.student_id),
            'service_type': r.service_type,
            'reason': r.reason,
            'start_time': r.start_time.strftime('%Y-%m-%d %H:%M') if r.start_time else None,
            'end_time': r.end_time.strftime('%Y-%m-%d %H:%M') if r.end_time else None,
            'create_time': r.create_time.strftime('%Y-%m-%d %H:%M') if r.create_time else None,
        })
    return {'message': 'success', 'data': {'pending': items}}


def approve_service(db, body) -> dict:
    """班主任审批，结果邮件通知学生"""
    row = dao.get_admin_service(db, body.service_id)
    if row is None:
        raise ValueError('申请单不存在')
    if body.action not in ('已通过', '已驳回'):
        raise ValueError('action 仅支持 已通过/已驳回')
    if row.status != '待审批':
        raise ValueError(f'该申请当前状态为 {row.status}，不能重复审批')
    if row.approver_id and body.approver_id != row.approver_id:
        raise ValueError('审批人与该申请指定的班主任不一致')

    now = datetime.now()
    row.status = body.action
    row.approver_id = body.approver_id
    row.approve_comment = body.comment or ''
    row.approve_time = now
    row.update_time = now

    student = dao.get_user(db, row.student_id)
    notified = False
    if student:
        text = (
            f"你的{row.service_type}申请（单号 {row.id}）审批结果：{body.action}。"
            f"审批意见：{body.comment or '无'}。"
        )
        notified = _send_email(student.email or student.contact_info, '行政申请审批结果', text)
    data = {
        'id': row.id,
        'status': row.status,
        'approver_id': row.approver_id,
        'approve_comment': row.approve_comment,
        'approve_time': row.approve_time.strftime('%Y-%m-%d %H:%M') if row.approve_time else None,
        'student_notified': notified,
    }
    db.commit()
    return {'message': 'success', 'data': data}

