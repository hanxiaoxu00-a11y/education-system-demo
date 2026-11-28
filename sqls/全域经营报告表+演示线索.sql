-- -------------------------------------------------------------
-- 全域经营报告：智能报告表 + 按契约 3.3 文本规范补充的演示线索
-- 依赖：建库+建表+插入模拟数据.sql 先建好 crm_lead（本脚本演示线索 id 接续其 8 条）
-- 幂等：重复执行时建表语句依赖 MySQL 1050/1060 忽略；INSERT 带固定主键，
--       仅在删库重建的全量导入场景执行。
-- -------------------------------------------------------------

-- 1. 智能报告表（report_type 预留：日报汇总_日/日报汇总_周/心理周报/投诉周报）
CREATE TABLE `report_analysis` (
  `id`           INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `report_type`  VARCHAR(30)  NOT NULL                COMMENT '报告类型：全域经营/日报汇总_日/日报汇总_周/心理周报/投诉周报',
  `period_type`  VARCHAR(10)  NOT NULL DEFAULT '日'   COMMENT '统计粒度：日/周/月',
  `period_start` DATE         NOT NULL                COMMENT '统计周期开始（含）',
  `period_end`   DATE         NOT NULL                COMMENT '统计周期结束（不含）',
  `metrics_json` TEXT                                 COMMENT '确定性统计指标与提取聚合结果（JSON）',
  `ai_summary`   TEXT                                 COMMENT 'AI 洞察全文（Markdown）',
  `creator_id`   INT UNSIGNED DEFAULT NULL            COMMENT '触发人ID（sys_user.id，系统触发展为空）',
  `create_time`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_report_period` (`report_type`, `period_start`, `period_end`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='智能报告表';

-- 2. 演示线索（按《跨Agent契约》3.3 文本内容规范写入，供全域经营报告提取演示）
--    id=9 覆盖"跟进中超期未动"样本（最后跟进距今约 20 天，落入默认 14 天风险名单）
--    id=12 覆盖"已流失 + 流失原因"样本；follow_up_history 为契约约定的 JSON 数组追加式
INSERT INTO `crm_lead` (`id`,`customer_name`,`contact_info`,`background_info`,`follow_up_history`,`status`,`source_channel`,`owner_employee_id`,`create_time`,`update_time`) VALUES
(9,'孙悦','13800138009',
 '【基本信息】孙悦，26岁。【教育背景】国内一本院校英语专业本科毕业。【留学意向】意向国家英国，目标学历硕士，计划 2027 年秋季入学，预算 40 万。【来源渠道】转介绍（李梅家长推荐）。【特殊诉求】关注 QS 排名前 100 院校',
 '[{"time":"2026-11-08 10:30","employee":"李娜","channel":"电话","content":"首次沟通英国硕士申请方案","outcome":"意向明确，约定发送院校清单"},{"time":"2026-11-10 15:00","employee":"李娜","channel":"邮件","content":"发送 5 所院校方案与费用明细","outcome":"已读，等待家长反馈"}]',
 '跟进中','转介绍',3,NOW() - INTERVAL 22 DAY,NOW() - INTERVAL 20 DAY),
(10,'郑凯','13800138010',
 '【基本信息】郑凯，19岁。【教育背景】国内大二在读，商科。【留学意向】意向国家澳洲，目标学历本科（转学），计划 2027 年 2 月入学，预算 60 万。【来源渠道】讲座活动（11.15 澳洲留学分享会）。【特殊诉求】关注跨专业转学分政策',
 '[]',
 '新增意向','讲座活动',2,NOW() - INTERVAL 1 DAY,NOW() - INTERVAL 1 DAY),
(11,'高远','13800138011',
 '【基本信息】高远，17岁。【教育背景】国际高中在读（A-Level）。【留学意向】意向国家加拿大，目标学历本科，计划 2027 年 9 月入学，预算 80 万。【来源渠道】广告投放（朋友圈信息流）。【特殊诉求】目标多伦多大学，关注签证材料',
 '[{"time":"2026-11-12 14:00","employee":"王强","channel":"面谈","content":"确认申请院校名单与文书规划","outcome":"已签约，缴纳首期服务费"},{"time":"2026-11-25 09:30","employee":"王强","channel":"电话","content":"材料清单核对","outcome":"已签约，材料收集中"}]',
 '已签约','广告投放',3,NOW() - INTERVAL 20 DAY,NOW() - INTERVAL 3 DAY),
(12,'冯雪','13800138012',
 '【基本信息】冯雪，24岁。【教育背景】国内双非院校市场营销本科毕业。【留学意向】意向国家德国，目标学历硕士，计划 2027 冬季学期入学，预算 25 万。【来源渠道】官网咨询（留资表单）。【特殊诉求】关注免学费与德语要求',
 '[{"time":"2026-11-15 11:00","employee":"李娜","channel":"电话","content":"介绍德国硕士申请流程","outcome":"对服务周期有顾虑"},{"time":"2026-11-25 16:30","employee":"李娜","channel":"电话","content":"反馈最终决定","outcome":"已流失，流失原因：服务不满，认为响应太慢，选择自行办理"}]',
 '已流失','官网咨询',2,NOW() - INTERVAL 15 DAY,NOW() - INTERVAL 3 DAY);
