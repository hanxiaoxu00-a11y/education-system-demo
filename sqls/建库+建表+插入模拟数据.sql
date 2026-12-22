create database edu_ai;
show databases ;
use edu_ai;
show tables;

-- =============================================================
-- 教育服务 AI 智能体项目 · 建表脚本
-- 环境：MySQL 8.0 / 5.7（utf8mb4）
-- 说明：可重复执行，会先删库重建，仅用于演示环境
-- =============================================================
DROP DATABASE IF EXISTS `edu_ai`;
CREATE DATABASE `edu_ai` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `edu_ai`;

-- -------------------------------------------------------------
-- 1. 统一用户表（员工 + 学生）
-- -------------------------------------------------------------
CREATE TABLE `sys_user` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `username`      VARCHAR(50)  NOT NULL                COMMENT '登录账号',
  `password_hash` VARCHAR(128) NOT NULL                COMMENT '密码哈希（演示用假值）',
  `real_name`     VARCHAR(50)  NOT NULL                COMMENT '真实姓名',
  `user_type`     VARCHAR(20)  NOT NULL                COMMENT '用户大类：STUDENT=学生 / EMPLOYEE=员工',
  `employee_role` VARCHAR(20)  DEFAULT NULL            COMMENT '员工角色：顾问/主管/管理员',
  `department`    VARCHAR(50)  DEFAULT NULL            COMMENT '所属部门或班级',
  `contact_info`  VARCHAR(50)  DEFAULT NULL            COMMENT '手机号或邮箱',
  `email`         VARCHAR(50)  DEFAULT NULL            COMMENT '邮箱（用于通知）',
  `status`        VARCHAR(10)  NOT NULL DEFAULT '正常' COMMENT '账号状态：正常/禁用',
  `create_time`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`),
  KEY `idx_user_type` (`user_type`),
  KEY `idx_real_name` (`real_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='统一用户表';

-- -------------------------------------------------------------
-- 2. 意向客户表（CRM）
-- -------------------------------------------------------------
CREATE TABLE `crm_lead` (
  `id`                INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `customer_name`     VARCHAR(50)  NOT NULL                COMMENT '客户姓名（家长或学生本人）',
  `contact_info`      VARCHAR(50)  DEFAULT NULL            COMMENT '联系方式（手机号）',
  `background_info`   TEXT                                 COMMENT '客户背景与档案（年龄/学历/意向国家/预算）',
  `follow_up_history` TEXT                                 COMMENT '历史跟进记录（按时间倒序的长文本）',
  `status`            VARCHAR(20)  NOT NULL DEFAULT '新增意向' COMMENT '流转状态：新增意向/跟进中/已签约/已流失',
  `source_channel`    VARCHAR(30)  DEFAULT NULL            COMMENT '来源渠道：官网/公众号/开放日/转介绍/电话',
  `owner_employee_id` INT UNSIGNED NOT NULL                COMMENT '负责员工ID（关联 sys_user.id）',
  `create_time`       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time`       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_owner` (`owner_employee_id`),
  KEY `idx_lead_status` (`status`),
  KEY `idx_lead_create_time` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='意向客户表';

-- -------------------------------------------------------------
-- 3. 员工日报表
-- -------------------------------------------------------------
CREATE TABLE `employee_daily_report` (
  `id`          INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `employee_id` INT UNSIGNED NOT NULL                COMMENT '员工ID（关联 sys_user.id）',
  `report_date` DATE         NOT NULL                COMMENT '日报所属日期',
  `content`     TEXT         NOT NULL                COMMENT '结构化后的日报文本',
  `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_report_emp` (`employee_id`),
  KEY `idx_report_date` (`report_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='员工日报表';

-- -------------------------------------------------------------
-- 4. 学生成绩表
-- -------------------------------------------------------------
CREATE TABLE `student_score` (
  `id`          INT UNSIGNED  NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`  INT UNSIGNED  NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `course_name` VARCHAR(50)   NOT NULL                COMMENT '课程名称',
  `score`       DECIMAL(5,2)  NOT NULL                COMMENT '成绩（0-100，支持小数）',
  `semester`    VARCHAR(20)   DEFAULT NULL            COMMENT '学期，如 2025-2026-1',
  `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_score_student` (`student_id`),
  KEY `idx_score_course` (`course_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学生成绩表';

-- -------------------------------------------------------------
-- 5. 学生行政服务表（请假、考务申请）
-- -------------------------------------------------------------
CREATE TABLE `student_admin_service` (
  `id`                  INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`          INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `service_type`        VARCHAR(20)  NOT NULL                COMMENT '服务类型：请假/考务查询/证明开具',
  `start_time`          DATETIME     DEFAULT NULL            COMMENT '开始时间（请假用）',
  `end_time`            DATETIME     DEFAULT NULL            COMMENT '结束时间（请假用）',
  `reason`              VARCHAR(255) DEFAULT NULL            COMMENT '申请事由',
  `status`              VARCHAR(20)  NOT NULL DEFAULT '待审批' COMMENT '审批状态：待审批/已通过/已驳回',
  `approver_id`         INT UNSIGNED DEFAULT NULL            COMMENT '审批人/班主任ID（关联 sys_user.id）',
  `related_academic_id` INT UNSIGNED DEFAULT NULL            COMMENT '关联教务节点ID（关联 student_academic_node.id）',
  `approve_comment`     VARCHAR(500) DEFAULT NULL            COMMENT '审批意见',
  `approve_time`        DATETIME     DEFAULT NULL            COMMENT '审批时间',
  `create_time`         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time`         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_admin_student` (`student_id`),
  KEY `idx_admin_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学生行政服务表';

-- -------------------------------------------------------------
-- 6. 学生心理健康画像表
-- -------------------------------------------------------------
CREATE TABLE `student_psych_profile` (
  `id`                  INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`          INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id，唯一）',
  `latest_emotion_tag`  VARCHAR(20)  DEFAULT NULL            COMMENT '最新情绪标签：平稳/焦虑/低落/兴奋',
  `emotion_score`       TINYINT UNSIGNED DEFAULT NULL        COMMENT '情绪分值 0-100（越高越平稳）',
  `last_interaction_time` DATETIME   DEFAULT NULL            COMMENT '最近一次交互时间',
  `emotion_history`     TEXT                                 COMMENT '历史情绪波动（JSON 字符串，演示用）',
  `update_time`         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_psych_student` (`student_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学生心理健康画像表';

-- -------------------------------------------------------------
-- 7. 心理预警表
-- -------------------------------------------------------------
CREATE TABLE `student_psych_alert` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`    INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `trigger_reason` TEXT        NOT NULL                COMMENT '触发原因（AI提取的关键词或原句）',
  `risk_level`    VARCHAR(10)  NOT NULL                COMMENT '风险等级：高/中/低',
  `status`        VARCHAR(20)  NOT NULL DEFAULT '未处理' COMMENT '处理状态：未处理/跟进中/已解除',
  `teacher_id`    INT UNSIGNED DEFAULT NULL            COMMENT '负责跟进的老师ID（关联 sys_user.id）',
  `create_time`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_alert_student` (`student_id`),
  KEY `idx_alert_status` (`status`),
  KEY `idx_alert_level` (`risk_level`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='心理预警表';

-- -------------------------------------------------------------
-- 8. 售后反馈工单表
-- -------------------------------------------------------------
CREATE TABLE `student_feedback_ticket` (
  `id`          INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`  INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `content`     VARCHAR(255) NOT NULL                COMMENT '投诉/反馈内容摘要',
  `detail`      TEXT                                 COMMENT '详细反馈内容',
  `status`      VARCHAR(20)  NOT NULL DEFAULT '待处理' COMMENT '处理进度：待处理/处理中/已解决',
  `solution`    TEXT                                 COMMENT '最终解决方案',
  `is_notified` TINYINT(1)   NOT NULL DEFAULT 0      COMMENT '是否已通知学生：0否 1是',
  `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_ticket_student` (`student_id`),
  KEY `idx_ticket_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='售后反馈工单表';

-- -------------------------------------------------------------
-- 9. 课程与项目表
-- -------------------------------------------------------------
CREATE TABLE `course_project` (
  `id`              INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `is_deleted`      TINYINT      NOT NULL DEFAULT 0 COMMENT '是否删除：0否 1是',
  `project_name`    VARCHAR(100) NOT NULL                COMMENT '项目/课程名称',
  `category`        VARCHAR(30)  DEFAULT NULL            COMMENT '类别：学历提升/职业教育/语言培训/背景提升',
  `description`     TEXT                                 COMMENT '项目详情介绍',
  `target_audience` VARCHAR(255) DEFAULT NULL            COMMENT '适合人群/学历要求/年龄区间',
  `tuition_range`   VARCHAR(50)  DEFAULT NULL            COMMENT '学费区间（人话描述，便于直接回答）',
  PRIMARY KEY (`id`),
  KEY `idx_project_category` (`category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='课程与项目表';

-- -------------------------------------------------------------
-- 10. 活动与讲座表
-- -------------------------------------------------------------
CREATE TABLE `event_lecture` (
  `id`                   INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `is_deleted`      TINYINT      NOT NULL DEFAULT 0 COMMENT '是否删除：0否 1是',
  `event_name`           VARCHAR(100) NOT NULL                COMMENT '活动/讲座名称',
  `event_type`           VARCHAR(20)  DEFAULT NULL            COMMENT '类型：线上/线下',
  `start_time`           DATETIME     NOT NULL                COMMENT '开始时间',
  `location`             VARCHAR(255) DEFAULT NULL            COMMENT '地点或线上链接',
  `max_participants`     INT UNSIGNED DEFAULT NULL            COMMENT '最大报名人数',
  `current_participants` INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '当前报名人数',
  PRIMARY KEY (`id`),
  KEY `idx_event_time` (`start_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='活动与讲座表';

-- -------------------------------------------------------------
-- 11. 活动报名表
-- -------------------------------------------------------------
CREATE TABLE `event_registration` (
  `id`               INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `is_deleted`      TINYINT      NOT NULL DEFAULT 0 COMMENT '是否删除：0否 1是',
  `event_id`         INT UNSIGNED NOT NULL                COMMENT '关联活动ID（event_lecture.id）',
  `customer_id_card` VARCHAR(18)  NOT NULL                COMMENT '报名客户身份证号',
  `customer_name`    VARCHAR(50)  NOT NULL                COMMENT '报名客户姓名',
  `customer_phone`   VARCHAR(20)  NOT NULL                COMMENT '报名客户电话',
  `status`           VARCHAR(20)  NOT NULL DEFAULT '已报名' COMMENT '报名状态：已报名/已签到/已取消',
  `create_time`      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_reg_event` (`event_id`),
  KEY `idx_reg_id_card` (`customer_id_card`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='活动报名表';

-- -------------------------------------------------------------
-- 12.【补充】学业节点表（考试 / DDL / 答辩）
-- -------------------------------------------------------------
CREATE TABLE `student_academic_node` (
  `id`          INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`  INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `node_type`   VARCHAR(20)  NOT NULL                COMMENT '节点类型：考试/DDL/答辩/开学',
  `title`       VARCHAR(100) NOT NULL                COMMENT '节点标题',
  `course_name` VARCHAR(50)  DEFAULT NULL            COMMENT '关联课程名称',
  `node_time`   DATETIME     NOT NULL                COMMENT '节点时间（考试开始或截止时间）',
  `reminded`    SMALLINT     NOT NULL DEFAULT 0      COMMENT '是否已发送提醒：0否 1是',
  PRIMARY KEY (`id`),
  KEY `idx_node_student` (`student_id`),
  KEY `idx_node_time` (`node_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学业节点表（考务/DDL）';

-- -------------------------------------------------------------
-- 13.【补充】情绪打卡流水表（周报趋势用）
-- -------------------------------------------------------------
CREATE TABLE `student_emotion_log` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`    INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `log_date`      DATE         NOT NULL                COMMENT '打卡日期',
  `emotion_tag`   VARCHAR(20)  NOT NULL                COMMENT '情绪标签：平稳/焦虑/低落/兴奋',
  `emotion_score` TINYINT UNSIGNED NOT NULL            COMMENT '情绪分值 0-100（越高越平稳）',
  `source`        VARCHAR(20)  NOT NULL DEFAULT '对话' COMMENT '来源：对话/打卡/老师记录',
  `remark`        VARCHAR(255) DEFAULT NULL            COMMENT '备注（脱敏后的一句话描述）',
  `risk_level`        VARCHAR(10)  DEFAULT NULL            COMMENT '风险等级：高/中/低（B 阶段结构化落库，可空兼容历史数据）',
  `risk_dimensions`   TEXT         DEFAULT NULL            COMMENT '风险维度 JSON 数组：学业压力/孤独感/文化冲突/睡眠食欲异常/绝望感/人际困扰',
  PRIMARY KEY (`id`),
  KEY `idx_emotion_student_date` (`student_id`, `log_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='情绪打卡流水表';

-- -------------------------------------------------------------
-- 14.【补充】留学申请进度表（进度追踪用）
-- -------------------------------------------------------------
CREATE TABLE `student_application` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `student_id`    INT UNSIGNED NOT NULL                COMMENT '学生ID（关联 sys_user.id）',
  `stage`         VARCHAR(20)  NOT NULL                COMMENT '阶段：文书/院校申请/签证/行前',
  `status`        VARCHAR(20)  NOT NULL DEFAULT '未开始' COMMENT '状态：未开始/进行中/已完成/异常',
  `progress_note` VARCHAR(255) DEFAULT NULL            COMMENT '进度说明（可直接回给学生的文案）',
  `update_time`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_app_student` (`student_id`),
  KEY `idx_app_stage` (`stage`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='留学申请进度表';


-- =============================================================
-- 测试数据：覆盖 4 种线索状态 / 3 周时间跨度 / 5 名学生 / 多门课程
-- 时间用 NOW()、CURDATE() 生成，保证导入后永远是"最近两周"的数据
-- =============================================================
USE `edu_ai`;

-- 1. 用户：4 名员工 + 5 名学生 密码123456
INSERT INTO `sys_user` (`id`,`username`,`password_hash`,`real_name`,`user_type`,`employee_role`,`department`,`contact_info`,`email`,`status`) VALUES
(1,'wangjianguo','e10adc3949ba59abbe56e057f20f883e','王建国','EMPLOYEE','主管','学历咨询部','13800138000','wangjianguo@example.com','正常'),
(2,'lisiyuan',   'e10adc3949ba59abbe56e057f20f883e','李思远','EMPLOYEE','顾问','学历咨询部','13800138002','lisiyuan@example.com','正常'),
(3,'chenxiaowen','e10adc3949ba59abbe56e057f20f883e','陈晓雯','EMPLOYEE','顾问','学历咨询部','13800138003','chenxiaowen@example.com','正常'),
(4,'zhangmingyang','e10adc3949ba59abbe56e057f20f883e','张明洋','EMPLOYEE','管理员','IT部','13800138004','zhangmingyang@example.com','正常'),
(5,'zhangwei',   'e10adc3949ba59abbe56e057f20f883e','张伟','STUDENT',NULL,'新加坡项目2025级','13800138001','zhangwei@example.com','正常'),
(6,'lina',       'e10adc3949ba59abbe56e057f20f883e','李娜','STUDENT',NULL,'酒店运营2025级','13800138005','lina@example.com','正常'),
(7,'wangfang',   'e10adc3949ba59abbe56e057f20f883e','王芳','STUDENT',NULL,'专升本2025级','13800138006','wangfang@example.com','正常'),
(8,'chenhao',    'e10adc3949ba59abbe56e057f20f883e','陈浩','STUDENT',NULL,'德国双元制2025级','13800138007','chenhao@example.com','正常'),
(9,'liuyang',    'e10adc3949ba59abbe56e057f20f883e','刘洋','STUDENT',NULL,'新加坡项目2025级','13800138008','liuyang@example.com','正常');

-- 2. 意向客户（8 条，覆盖新增意向/跟进中/已签约/已流失，时间跨 3 周）
INSERT INTO `crm_lead` (`id`,`customer_name`,`contact_info`,`background_info`,`follow_up_history`,`status`,`source_channel`,`owner_employee_id`,`create_time`) VALUES
(1,'张伟','13800138001','19岁，男，高中毕业，想读新加坡本科，预算25万，家长关注就业率','【最近】官网表单留资，已电话沟通一次，家长想先看学费明细','新增意向','官网',2,NOW() - INTERVAL 1 DAY),
(2,'李梅','13800138002','李娜母亲，17岁女儿，报6+6酒店运营班，已看过开放日','已签约，等待入学测试安排','已签约','开放日',2,NOW() - INTERVAL 12 DAY),
(3,'王强','13800138003','王芳父亲，22岁专科毕业，咨询一年制专升本','跟进中，家长在对比澳门方案，价格敏感','跟进中','转介绍',3,NOW() - INTERVAL 5 DAY),
(4,'陈丽','13800138004','陈浩母亲，20岁，想走德国双元制，关心德语B1和永居','新增，待发送德语培训方案','新增意向','公众号',3,NOW() - INTERVAL 2 DAY),
(5,'刘军','13800138005','刘洋父亲，18岁，咨询新加坡2+2','已流失：预算不足，转向国内民办本科','已流失','官网',2,NOW() - INTERVAL 20 DAY),
(6,'赵敏','13800138006','19岁女生，职高毕业，想读9+6航空运营','跟进中，等家长回复体检时间','跟进中','开放日',3,NOW() - INTERVAL 8 DAY),
(7,'周涛','13800138007','18岁，高二在读，咨询0.5+1+2项目','新增，微信已加，待首次电话','新增意向','官网',2,NOW() - INTERVAL 3 DAY),
(8,'吴静','13800138008','21岁，本科在读，咨询本升硕一年制','已签约，材料准备中','已签约','转介绍',3,NOW() - INTERVAL 15 DAY);

-- 3. 员工日报（2 名顾问，覆盖今天/昨天/前天）
INSERT INTO `employee_daily_report` (`employee_id`,`report_date`,`content`,`create_time`) VALUES
(2,CURDATE(),'【今日进展】电话回访 6 位家长，2 位确定参加周六开放日。【关键产出】张伟家长确认预算 25 万，进入方案阶段。【风险】刘洋家长预算不足，可能流失。',NOW()),
(2,CURDATE() - INTERVAL 1 DAY,'【今日进展】接待开放日到访 3 组家庭。【关键产出】李梅完成签约。【待办】跟进王强家长的澳门方案对比。',NOW() - INTERVAL 1 DAY),
(3,CURDATE(),'【今日进展】整理德国双元制德语B1培训资料。【关键产出】陈丽家长方案已发送。【风险】德语B1通过率是家长最大顾虑。',NOW()),
(3,CURDATE() - INTERVAL 1 DAY,'【今日进展】回访 4 位跟进中客户。【关键产出】赵敏家长约定下周体检。【待办】吴静材料清单核对。',NOW() - INTERVAL 1 DAY),
(3,CURDATE() - INTERVAL 2 DAY,'【今日进展】参加部门周会，同步本月转化数据。【关键产出】本周个人新增线索 3 条。【待办】完善专升本对比表。',NOW() - INTERVAL 2 DAY),
(1,CURDATE(),'【今日进展】主持学历咨询部晨会，复盘本周线索转化。【关键产出】新加坡2+2项目新增 2 位意向客户。【风险】德国双元制德语B1周期长，需提前规划。',NOW()),
(1,CURDATE() - INTERVAL 1 DAY,'【今日进展】陪同开放日到访家庭参观校区。【关键产出】与教研确认0.5/1+2课程排期。【待办】跟进重点客户签约材料。',NOW() - INTERVAL 1 DAY),
(1,CURDATE() - INTERVAL 2 DAY,'【今日进展】梳理本月部门日报提交情况。【关键产出】提交率提升至 100%。【待办】下周组织产品培训。',NOW() - INTERVAL 2 DAY),
(4,CURDATE(),'【今日进展】处理企业微信IT工单 5 单，全部当日解决。【关键产出】完成学生档案系统权限配置。【待办】周五前完成打印机巡检。',NOW()),
(4,CURDATE() - INTERVAL 1 DAY,'【今日进展】维护学历认证系统账号与权限。【关键产出】为 3 位新同事开通系统账号。【待办】整理系统操作手册。',NOW() - INTERVAL 1 DAY),
(4,CURDATE() - INTERVAL 2 DAY,'【今日进展】配合事业部完成会议室设备调试。【关键产出】开放日现场设备零故障。【待办】更新设备台账。',NOW() - INTERVAL 2 DAY);

-- 4. 学生成绩（5 名学生，多门课程）
INSERT INTO `student_score` (`student_id`,`course_name`,`score`,`semester`) VALUES
(5,'学术英语',78.00,'2025-2026-1'),
(5,'数学',65.00,'2025-2026-1'),
(5,'新加坡文化概览',88.00,'2025-2026-1'),
(5,'计算机基础',72.00,'2025-2026-1'),
(5,'Python 程序设计',70.00,'2025-2026-1'),
(5,'数据库 SQL',90.00,'2025-2026-1'),
(6,'酒店管理概论',85.00,'2025-2026-1'),
(6,'服务礼仪',90.00,'2025-2026-1'),
(6,'英语口语',76.00,'2025-2026-1'),
(7,'市场营销',82.00,'2025-2026-1'),
(7,'管理学原理',79.00,'2025-2026-1'),
(8,'德语B1',71.00,'2025-2026-1'),
(8,'机械制图',84.00,'2025-2026-1'),
(9,'学术英语',68.00,'2025-2026-1'),
(9,'数学',59.00,'2025-2026-1');

-- 5. 学业节点（考试 / DDL）—— 统一落在本周（周一~周日）内，便于周报演示"考试周节点"与前后均值
INSERT INTO `student_academic_node` (`id`,`student_id`,`node_type`,`title`,`course_name`,`node_time`) VALUES
(1,5,'考试','新加坡项目期中考试','学术英语',DATE_ADD(DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY), INTERVAL 2 DAY) + INTERVAL 9 HOUR),
(2,5,'DDL','计算机基础课程论文提交截止','计算机基础',DATE_ADD(DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY), INTERVAL 4 DAY) + INTERVAL 18 HOUR),
(3,6,'考试','酒店服务礼仪实操考核','服务礼仪',DATE_ADD(DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY), INTERVAL 3 DAY) + INTERVAL 9 HOUR),
(4,8,'考试','德语B1模拟考','德语B1',DATE_ADD(DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY), INTERVAL 1 DAY) + INTERVAL 9 HOUR),
(5,9,'DDL','学术英语课程作业截止','学术英语',DATE_ADD(DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY), INTERVAL 0 DAY) + INTERVAL 18 HOUR);

-- 6. 学生行政服务（请假 / 考务）
INSERT INTO `student_admin_service` (`id`,`student_id`,`service_type`,`start_time`,`end_time`,`reason`,`status`,`approver_id`,`related_academic_id`,`create_time`) VALUES
(1,5,'请假',NOW() + INTERVAL 2 DAY,NOW() + INTERVAL 4 DAY,'家里有事需要回老家','待审批',2,1,NOW() - INTERVAL 2 HOUR),
(2,6,'请假',NOW() - INTERVAL 3 DAY,NOW() - INTERVAL 1 DAY,'发烧就医','已通过',2,NULL,NOW() - INTERVAL 4 DAY),
(3,7,'请假',NOW() + INTERVAL 1 DAY,NOW() + INTERVAL 1 DAY,'办理护照','待审批',3,NULL,NOW() - INTERVAL 5 HOUR),
(4,8,'请假',NOW() + INTERVAL 6 DAY,NOW() + INTERVAL 8 DAY,'回老家参加婚礼','已驳回',3,4,NOW() - INTERVAL 1 DAY),
(5,9,'考务查询',NULL,NULL,'查询本学期考试安排','已通过',2,NULL,NOW() - INTERVAL 3 DAY);

-- 7. 心理画像（分值越高越平稳）
INSERT INTO `student_psych_profile` (`student_id`,`latest_emotion_tag`,`emotion_score`,`last_interaction_time`,`emotion_history`) VALUES
(5,'焦虑',35,NOW() - INTERVAL 6 HOUR,'[{"d":"-12","s":52},{"d":"-8","s":46},{"d":"-4","s":39},{"d":"-1","s":35}]'),
(6,'平稳',82,NOW() - INTERVAL 1 DAY,'[{"d":"-10","s":78},{"d":"-5","s":80},{"d":"-1","s":82}]'),
(7,'平稳',75,NOW() - INTERVAL 2 DAY,'[{"d":"-9","s":72},{"d":"-2","s":75}]'),
(8,'焦虑',48,NOW() - INTERVAL 8 HOUR,'[{"d":"-11","s":55},{"d":"-6","s":50},{"d":"-2","s":48}]'),
(9,'低落',41,NOW() - INTERVAL 20 HOUR,'[{"d":"-13","s":58},{"d":"-7","s":47},{"d":"-1","s":41}]');

-- 8. 心理预警
INSERT INTO `student_psych_alert` (`student_id`,`trigger_reason`,`risk_level`,`status`,`teacher_id`,`create_time`) VALUES
(5,'连续两周情绪分值下降，出现"撑不住""不想去上课"等表述','高','未处理',2,NOW() - INTERVAL 6 HOUR),
(8,'提到"考试前睡不着""怕考不过B1"，持续焦虑','中','跟进中',3,NOW() - INTERVAL 8 HOUR),
(9,'作业截止前情绪低落，回避与同学交流','中','未处理',2,NOW() - INTERVAL 20 HOUR),
(6,'已恢复平稳，预警解除','低','已解除',2,NOW() - INTERVAL 6 DAY);

-- 9. 情绪打卡流水（3 名学生 × 近两周，制造周报趋势）
INSERT INTO `student_emotion_log` (`student_id`,`log_date`,`emotion_tag`,`emotion_score`,`source`,`remark`,`risk_level`,`risk_dimensions`) VALUES
(5,CURDATE() - INTERVAL 13 DAY,'平稳',54,'打卡','开学初状态正常','低','[]'),
(5,CURDATE() - INTERVAL 11 DAY,'焦虑',48,'对话','提到课程听不懂','中','["学业压力"]'),
(5,CURDATE() - INTERVAL 9 DAY,'焦虑',45,'对话','数学小测成绩不理想','中','["学业压力"]'),
(5,CURDATE() - INTERVAL 7 DAY,'焦虑',42,'打卡','睡眠变差','中','["睡眠食欲异常","学业压力"]'),
(5,CURDATE() - INTERVAL 5 DAY,'低落',38,'对话','说"最近有点撑不住"','高','["绝望感","学业压力"]'),
(5,CURDATE() - INTERVAL 3 DAY,'低落',36,'对话','回避社团活动','中','["孤独感","人际困扰"]'),
(5,CURDATE() - INTERVAL 1 DAY,'焦虑',35,'打卡','考试临近','中','["学业压力"]'),
(6,CURDATE() - INTERVAL 12 DAY,'平稳',76,'打卡',NULL,'低','[]'),
(6,CURDATE() - INTERVAL 8 DAY,'平稳',79,'打卡',NULL,'低','[]'),
(6,CURDATE() - INTERVAL 4 DAY,'兴奋',84,'对话','实操考核拿了高分','低','[]'),
(6,CURDATE() - INTERVAL 1 DAY,'平稳',82,'打卡',NULL,'低','[]'),
(8,CURDATE() - INTERVAL 10 DAY,'焦虑',56,'对话','德语听力跟不上','中','["学业压力","文化冲突"]'),
(8,CURDATE() - INTERVAL 6 DAY,'焦虑',50,'打卡',NULL,'中','["学业压力"]'),
(8,CURDATE() - INTERVAL 2 DAY,'焦虑',48,'对话','担心B1考不过','中','["学业压力"]'),
(9,CURDATE() - INTERVAL 9 DAY,'平稳',58,'打卡',NULL,'低','[]'),
(9,CURDATE() - INTERVAL 5 DAY,'低落',47,'对话','和室友相处不顺','中','["人际困扰"]'),
(9,CURDATE() - INTERVAL 1 DAY,'低落',41,'打卡',NULL,'中','["人际困扰","孤独感"]'),
(7,CURDATE() - INTERVAL 6 DAY,'焦虑',55,'对话','一个人在国外很想家，周末没人说话','中','["孤独感"]'),
(7,CURDATE() - INTERVAL 2 DAY,'焦虑',52,'对话','和当地同学文化差异大，融不进圈子，饮食也不习惯','中','["孤独感","文化冲突"]');

-- 10. 售后反馈工单
INSERT INTO `student_feedback_ticket` (`student_id`,`content`,`detail`,`status`,`solution`,`is_notified`,`create_time`) VALUES
(7,'签证进度长期没有反馈','提交材料两周，系统状态一直是"审核中"，家长很焦虑。','处理中',NULL,0,NOW() - INTERVAL 3 DAY),
(6,'宿舍安排与承诺不符','招生时承诺双人间，实际安排四人间。','已解决','已协调调换至双人间，并补偿一个月餐费。',1,NOW() - INTERVAL 9 DAY),
(5,'课程安排与宣传不一致','宣传是12个月理论课，实际排课只有9个月。','待处理',NULL,0,NOW() - INTERVAL 1 DAY),
(9,'希望增加晚自习辅导','英语基础弱，希望有老师答疑。','待处理',NULL,0,NOW() - INTERVAL 2 DAY);

-- 11. 课程与项目
INSERT INTO `course_project` (`project_name`,`category`,`description`,`target_audience`,`tuition_range`) VALUES
('2+2新加坡定向培养本科班','学历提升','国内2年+新加坡2年，第四年获世界排名200-500名大学本科学位，第三年新加坡公费0学费。','应往届初中毕业生，14-16岁','四年总计约30-31万'),
('0.5/1+2新加坡定向培养本科班','学历提升','国内0.5/1年预科+新加坡2年，毕业获新加坡本科学位，学历受教育部认证。','高二在读、应往届高中毕业或中职中技同等学历，16-19岁','两年半至三年总计约25-26万'),
('2+2+1本硕连读','学历提升','初中起点，2+2本科后直升硕士，最快1年制硕士毕业，可申请TOP200名校。','应往届初中毕业生','本科30-31万，硕士另计'),
('6+6酒店运营大专就业班','职业教育','6个月理论+6个月带薪实习，一年获大专文凭，实习薪资6000-8000元/月，100%推荐就业。','职高、中专、中职、技校学生，年满17岁','学费低，含带薪实习'),
('9+6航空运营大专就业班','职业教育','9个月理论+6个月带薪实习，无语言要求，就业薪资可达15000元/月以上。','职高、中专、中职、技校学生，年满17岁','学费低，含带薪实习'),
('中德精英人才共建计划（双元制）','职业教育','德国双元制职业培训，免学费享补贴，考取IHK/HWK证书后与企业签约，工作两年可申请永居，可免德福免APS升学。','18-35岁，高中及以上学历，需德语B1','免学费，银行低息贷款支持'),
('一年制专升本 / 本升硕','学历提升','国内专科/本科毕业后赴新加坡读1年至1.5年，获合作大学本科或硕士学位，回国可认证。','专科或本科毕业生','约10-15万');

-- 12. 活动与讲座（时间都在未来，保证"近期活动"可查）
INSERT INTO `event_lecture` (`id`,`event_name`,`event_type`,`start_time`,`location`,`max_participants`,`current_participants`) VALUES
(1,'新加坡招生官见面会（广州站）','线下',NOW() + INTERVAL 5 DAY,'广州市越秀区东风东路723号高教大厦二楼',60,38),
(2,'德国双元制项目说明会','线上',NOW() + INTERVAL 9 DAY,'腾讯会议（报名后发送链接）',200,84),
(3,'新加坡留学政策与签证答疑','线上',NOW() + INTERVAL 14 DAY,'视频号直播',500,120),
(4,'往届学员经验分享会','线下',NOW() - INTERVAL 6 DAY,'高教大厦三楼会议室',40,40);

-- 13. 活动报名
INSERT INTO `event_registration` (`event_id`,`customer_id_card`,`customer_name`,`customer_phone`,`status`,`create_time`) VALUES
(1,'440101199001011233','张伟','13800138001','已报名',NOW() - INTERVAL 1 DAY),
(1,'440101199203025676','陈丽','13800138004','已报名',NOW() - INTERVAL 2 DAY),
(2,'440101199203025676','陈丽','13800138004','已报名',NOW() - INTERVAL 2 DAY),
(3,'440101198805103454','王强','13800138003','已报名',NOW() - INTERVAL 5 DAY),
(4,'440101199507072340','李梅','13800138002','已签到',NOW() - INTERVAL 7 DAY);

-- 14. 申请进度
INSERT INTO `student_application` (`student_id`,`stage`,`status`,`progress_note`) VALUES
(5,'文书','进行中','个人陈述初稿已完成，等待顾问批注'),
(5,'院校申请','未开始','预计下月开放申请通道'),
(5,'签证','未开始','待录取通知后启动'),
(7,'文书','已完成','简历与学习计划已定稿'),
(7,'院校申请','进行中','已提交2所院校，等待审核'),
(7,'签证','未开始','材料清单已发送家长'),
(6,'签证','已完成','学生准证已获批，等待行前指导'),
(8,'文书','进行中','德语动机信修改中');

-- =============================================================
-- 自检：执行完看一眼行数是否对得上
-- =============================================================
SELECT 'sys_user' AS 表名, COUNT(*) AS 行数 FROM sys_user
UNION ALL SELECT 'crm_lead',              COUNT(*) FROM crm_lead
UNION ALL SELECT 'employee_daily_report', COUNT(*) FROM employee_daily_report
UNION ALL SELECT 'student_score',         COUNT(*) FROM student_score
UNION ALL SELECT 'student_admin_service', COUNT(*) FROM student_admin_service
UNION ALL SELECT 'student_psych_profile', COUNT(*) FROM student_psych_profile
UNION ALL SELECT 'student_psych_alert',   COUNT(*) FROM student_psych_alert
UNION ALL SELECT 'student_emotion_log',   COUNT(*) FROM student_emotion_log
UNION ALL SELECT 'student_feedback_ticket',COUNT(*) FROM student_feedback_ticket
UNION ALL SELECT 'course_project',        COUNT(*) FROM course_project
UNION ALL SELECT 'event_lecture',         COUNT(*) FROM event_lecture
UNION ALL SELECT 'event_registration',    COUNT(*) FROM event_registration
UNION ALL SELECT 'student_application',   COUNT(*) FROM student_application
UNION ALL SELECT 'student_academic_node', COUNT(*) FROM student_academic_node;






