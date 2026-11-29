ALTER TABLE sys_user                  ADD COLUMN email VARCHAR(50) DEFAULT NULL;
ALTER TABLE student_academic_node     ADD COLUMN reminded SMALLINT NOT NULL DEFAULT 0;
ALTER TABLE student_admin_service     ADD COLUMN approve_comment VARCHAR(500) DEFAULT NULL,
                                      ADD COLUMN approve_time DATETIME DEFAULT NULL;
