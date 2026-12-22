CREATE TABLE IF NOT EXISTS employee_agent_task (
	payload JSON NOT NULL,
	expires_at BIGINT NOT NULL,
	user_id BIGINT NOT NULL,
	session_key VARCHAR(64) NOT NULL,
	PRIMARY KEY (user_id, session_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS employee_agent_summary (
	covered_until_turn BIGINT NOT NULL,
	version BIGINT NOT NULL,
	payload JSON NOT NULL,
	user_id BIGINT NOT NULL,
	session_key VARCHAR(64) NOT NULL,
	PRIMARY KEY (user_id, session_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS employee_agent_preference (
	user_id BIGINT NOT NULL,
	payload JSON NOT NULL,
	PRIMARY KEY (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
