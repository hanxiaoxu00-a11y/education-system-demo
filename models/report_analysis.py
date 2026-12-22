# ==================================================================
# models/report_analysis.py — 分析报告模型
# ==================================================================
# 用途：定义报告类型、统计周期和分析结果的存储结构。
# 难度：⭐⭐（2 星）
# ==================================================================
# 核心概念：
#   - 统计周期、分析结果
# 工作原理：
#   1. 将报告字段映射到 ReportAnalysis。
#   2. 支持按周期保存和查询历史报告。
# ==================================================================

from sqlalchemy import Column, Date, DateTime, Integer, String, Text
from db_manager import Base

class ReportAnalysis(Base):
    """智能报告表（全域经营/日报汇总/心理周报/投诉周报等通用存储）"""
    __tablename__ = 'report_analysis'
    id = Column(Integer, primary_key=True, comment='主键')
    report_type = Column(String(30), nullable=False, comment='报告类型：全域经营/日报汇总_日/日报汇总_周/心理周报/投诉周报')
    period_type = Column(String(10), nullable=False, default='日', comment='统计粒度：日/周/月')
    period_start = Column(Date, nullable=False, comment='统计周期开始（含）')
    period_end = Column(Date, nullable=False, comment='统计周期结束（不含）')
    metrics_json = Column(Text, comment='确定性统计指标与提取聚合结果（JSON）')
    ai_summary = Column(Text, comment='AI 洞察全文（Markdown）')
    creator_id = Column(Integer, comment='触发人 ID（sys_user.id，系统触发展为空）')
    create_time = Column(DateTime, comment='生成时间')
