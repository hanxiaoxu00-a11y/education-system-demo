CREATE TABLE IF NOT EXISTS employee_agent_turn (
 user_id BIGINT NOT NULL,
 session_key CHAR(64) CHARACTER SET ascii NOT NULL,
 turn_no BIGINT NOT NULL,
 payload JSON NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(user_id, session_key, turn_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
