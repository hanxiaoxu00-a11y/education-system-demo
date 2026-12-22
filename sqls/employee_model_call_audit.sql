CREATE TABLE IF NOT EXISTS employee_model_call_audit (
	trace_id VARCHAR(32) NOT NULL,
	seq INTEGER NOT NULL,
	user_id BIGINT NOT NULL,
	session_key VARCHAR(64) NOT NULL,
	turn_no BIGINT NOT NULL,
	turn_status VARCHAR(32) NOT NULL,
	purpose VARCHAR(32) NOT NULL,
	model VARCHAR(128) NOT NULL,
	status VARCHAR(32) NOT NULL,
	elapsed_ms INTEGER NOT NULL,
	prompt_tokens INTEGER,
	completion_tokens INTEGER,
	total_tokens INTEGER,
	created_at DATETIME NOT NULL DEFAULT now(),
	PRIMARY KEY (trace_id, seq),
    INDEX ix_employee_call_time (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
