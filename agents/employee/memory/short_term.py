from dao import employee_memory

class History(list):
    """按业务语义压缩早期对话，只保留固定词表中的主题。"""
    def __init__(self, items, summary):
        super().__init__(items)
        self.pending = (None, None)
        self.summary = employee_memory.Summary(summary, getattr(summary, "topics", ()))

    def archive(self):
        question, intent, _ = self.pop(0)
        self.summary[intent] = self.summary.get(intent, 0) + 1
        label = {"guide": "入职咨询", "contact": "联系部门", "daily": "个人日报查询",
                 "team": "部门日报查询", "submit": "日报提交", "leads": "客户查询",
                 "add_lead": "新增客户", "lead_status": "客户状态更新", "cancel": "取消任务"}.get(intent)
        if not label:
            return
        terms = {"guide": ("门禁", "工牌", "报销", "考勤", "入职材料"),
                 "contact": ("财务", "人事", "行政", "技术", "市场")}
        detail = "、".join(t for t in terms.get(intent, ()) if t in question)
        topic = label + ("（" + detail + "）" if detail else "")
        topics = self.summary.topics
        if topic in topics:
            topics.remove(topic)
        topics.append(topic)
        del topics[:-8]
