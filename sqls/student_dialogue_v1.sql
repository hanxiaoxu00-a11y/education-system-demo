CREATE TABLE IF NOT EXISTS class_headteacher (
 id INT NOT NULL AUTO_INCREMENT PRIMARY KEY, class_name VARCHAR(50) NOT NULL UNIQUE,
 teacher_id INT NOT NULL, create_time DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
ALTER TABLE student_feedback_ticket ADD COLUMN conversation_history JSON NULL, ADD COLUMN session_id VARCHAR(64) NULL;
ALTER TABLE student_psych_profile ADD COLUMN profile_json JSON NULL, ADD COLUMN version INT NOT NULL DEFAULT 0;
ALTER TABLE student_emotion_log ADD COLUMN profile_snapshot JSON NULL, ADD COLUMN session_id VARCHAR(64) NULL;
CREATE TABLE student_dialogue_turn (
 id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
 student_id INT NOT NULL,
 topic VARCHAR(16) NOT NULL,
 session_id VARCHAR(64) NOT NULL,
 request_id VARCHAR(64) NOT NULL,
 turn_no INT NOT NULL,
 payload JSON NOT NULL,
 created_at DATETIME NOT NULL,
 UNIQUE KEY uq_request (student_id,topic,session_id,request_id),
 UNIQUE KEY uq_turn (student_id,topic,session_id,turn_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
