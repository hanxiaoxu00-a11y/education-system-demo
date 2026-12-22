"""业务执行前按员工角色限制工具范围。"""
def allowed(intent, role):
    if intent == "team":
        return role in ("管理员", "领导")
    if intent in {"scores", "add_score", "edit_score", "leaves", "approve", "tickets", "handle"}:
        return role == "管理员"
    return intent in {"hello", "unknown", "guide", "contact", "daily", "submit", "leads", "add_lead", "lead_status"}
