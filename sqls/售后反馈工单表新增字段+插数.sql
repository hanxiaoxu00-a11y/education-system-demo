ALTER TABLE `student_feedback_ticket`
  ADD COLUMN `process_history` TEXT NULL COMMENT '处理履历，JSON数组：[{"time":"...","status":"...","operator":"...","note":"..."}]'
  AFTER `solution`;
  
  
-- id=1 签证进度：处理中，3天前创建
UPDATE `student_feedback_ticket`
SET `process_history` = JSON_ARRAY(
    JSON_OBJECT(
        'time', DATE_FORMAT(`create_time`, '%Y-%m-%d %H:%i:%s'),
        'status', '待处理',
        'operator', '',
        'note', '学生提交反馈工单'
    ),
    JSON_OBJECT(
        'time', DATE_FORMAT(`create_time` + INTERVAL 2 HOUR, '%Y-%m-%d %H:%i:%s'),
        'status', '处理中',
        'operator', '招生顾问',
        'note', '已联系学生，等待签证进度反馈'
    )
)
WHERE `id` = 1;

-- id=2 宿舍：已解决，9天前创建，已通知
UPDATE `student_feedback_ticket`
SET `process_history` = JSON_ARRAY(
    JSON_OBJECT('time', DATE_FORMAT(`create_time`, '%Y-%m-%d %H:%i:%s'),
                'status', '待处理', 'operator', '', 'note', '学生提交反馈工单'),
    JSON_OBJECT('time', DATE_FORMAT(`create_time` + INTERVAL 1 DAY, '%Y-%m-%d %H:%i:%s'),
                'status', '处理中', 'operator', '行政部', 'note', '核实宿舍分配情况，与宿管沟通'),
    JSON_OBJECT('time', DATE_FORMAT(`create_time` + INTERVAL 8 DAY, '%Y-%m-%d %H:%i:%s'),
                'status', '已解决', 'operator', '行政部', 'note', '已协调调换至双人间，并补偿一个月餐费，已通知学生')
)
WHERE `id` = 2;

-- id=3 课程安排：待处理，1天前创建
UPDATE `student_feedback_ticket`
SET `process_history` = JSON_ARRAY(
    JSON_OBJECT('time', DATE_FORMAT(`create_time`, '%Y-%m-%d %H:%i:%s'),
                'status', '待处理', 'operator', '', 'note', '学生提交反馈工单')
)
WHERE `id` = 3;

-- id=4 晚自习辅导：待处理，2天前创建
UPDATE `student_feedback_ticket`
SET `process_history` = JSON_ARRAY(
    JSON_OBJECT('time', DATE_FORMAT(`create_time`, '%Y-%m-%d %H:%i:%s'),
                'status', '待处理', 'operator', '', 'note', '学生提交反馈工单')
)
WHERE `id` = 4;  