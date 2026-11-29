-- 班级-班主任映射表：学生 sys_user.department = class_name，教师 sys_user.id = teacher_id
CREATE TABLE IF NOT EXISTS `class_headteacher` (
  `id`          INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `class_name`  VARCHAR(50)  NOT NULL                COMMENT '班级（对应学生 sys_user.department）',
  `teacher_id`  INT UNSIGNED NOT NULL                COMMENT '班主任（sys_user.id）',
  `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_class_name` (`class_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='班级班主任映射表';
  UNIQUE KEY `uk_class_name` (`class_name`),
  KEY `idx_head_teacher` (`teacher_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='班级-班主任映射表';

INSERT INTO `class_headteacher` (`class_name`, `teacher_id`) VALUES
-- 演示数据：4 个演示班级统一挂到王建国（sys_user.id = 1）
-- 用 INSERT IGNORE，重复执行不会因为唯一键冲突而中断初始化
INSERT IGNORE INTO `class_headteacher` (`class_name`, `teacher_id`) VALUES
('新加坡项目2025级', 1),
('酒店运营2025级', 1),
('专升本2025级', 1),
('德国双元制2025级', 1);

-- 历史请假单回填审批人（此前 approver_id 为 NULL）
UPDATE `student_admin_service` s
JOIN `sys_user` u ON u.id = s.student_id
JOIN `class_headteacher` c ON c.class_name = u.department
SET s.approver_id = c.teacher_id
WHERE s.approver_id IS NULL AND s.status = '待审批';
