from sqlalchemy import Column, Date, DateTime, Integer, String, Text

from db_manager import Base


class ReportAnalysis(Base):
    """智能报告表（全域经营/日报汇总/心理周报/投诉周报等通用存储）

    幂等键：report_type + period_start + period_end 唯一。
    """

    __tablename__ = 'report_analysis'

    id = Column(Integer, primary_key=True, comment='主键')
    report_type = Column(String(30), nullable=False,
                         comment='报告类型：全域经营/日报汇总_日/日报汇总_周/心理周报/投诉周报')
    period_type = Column(String(10), nullable=False, default='日', comment='统计粒度：日/周/月')
    period_start = Column(Date, nullable=False, comment='统计周期开始（含）')
    period_end = Column(Date, nullable=False, comment='统计周期结束（不含）')
    metrics_json = Column(Text, comment='确定性统计指标与提取聚合结果（JSON）')
    ai_summary = Column(Text, comment='AI 洞察全文（Markdown）')
    creator_id = Column(Integer, comment='触发人 ID（sys_user.id，系统触发展为空）')
    create_time = Column(DateTime, comment='生成时间')
