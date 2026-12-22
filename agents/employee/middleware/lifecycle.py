# ==================================================================
# agents/employee/middleware/lifecycle.py — 会话中间件
# ==================================================================
# 用途：管理每轮对话的历史、权限检查和调用指标。
# 难度：⭐⭐⭐⭐⭐（5 星）
# ==================================================================
# 核心概念：
#   - LangGraph、会话历史、用量统计
# 工作原理：
#   1. 按员工和会话加载历史与摘要。
#   2. 运行本轮处理函数，记录用量、耗时和记忆保存结果。
# ==================================================================

from langgraph.graph import StateGraph, START, END
from .metrics import ConversationMetrics, Turn

def build_graph():
    metrics = ConversationMetrics()
    graph = StateGraph(Turn)
    graph.add_node("before", metrics.before_agent)
    graph.add_node("execute", lambda state, config: config["configurable"]["run_turn"]())
    graph.add_node("after", metrics.after_agent)
    graph.add_edge(START, "before")
    graph.add_edge("before", "execute")
    graph.add_edge("execute", "after")
    graph.add_edge("after", END)
    return graph.compile()
graph = build_graph()
