-- =====================================================================
-- TalentMatch Pro - Views, functions, stored procedures and triggers
-- Run with the mysql client (uses DELIMITER):  mysql -u root -p < 02_routines.sql
-- The API sets the session variable @app_user_id so triggers can record WHO made a change.
-- =====================================================================
USE talentmatch;

-- ------------------------------ VIEWS ------------------------------
CREATE OR REPLACE VIEW vw_hiring_funnel AS
SELECT j.job_id, j.title, c.name AS company,
       COUNT(a.application_id)                                          AS total_applications,
       SUM(a.status = 'shortlisted')                                    AS shortlisted,
       SUM(a.status = 'interview')                                      AS interviewing,
       SUM(a.status = 'selected')                                       AS selected,
       SUM(a.status = 'rejected')                                       AS rejected,
       ROUND(100 * SUM(a.status IN ('shortlisted','interview','selected'))
             / NULLIF(COUNT(a.application_id), 0), 1)                   AS advance_rate_pct,
       ROUND(100 * SUM(a.status = 'selected')
             / NULLIF(COUNT(a.application_id), 0), 1)                   AS selection_rate_pct
FROM jobs j
JOIN companies c ON c.company_id = j.company_id
LEFT JOIN applications a ON a.job_id = j.job_id
GROUP BY j.job_id, j.title, c.name;

CREATE OR REPLACE VIEW vw_skill_demand AS
SELECT s.skill_id, s.name AS skill, s.category,
       COUNT(DISTINCT js.job_id)                       AS open_jobs,
       SUM(js.importance = 'required')                 AS as_required,
       (SELECT COUNT(*) FROM candidate_skills cs WHERE cs.skill_id = s.skill_id) AS candidates_with_skill
FROM skills s
JOIN job_skills js ON js.skill_id = s.skill_id
JOIN jobs j ON j.job_id = js.job_id AND j.status = 'open'
GROUP BY s.skill_id, s.name, s.category;

CREATE OR REPLACE VIEW vw_monthly_applications AS
SELECT DATE_FORMAT(applied_at, '%Y-%m') AS month,
       COUNT(*) AS applications,
       SUM(status = 'selected') AS hires,
       ROUND(AVG(match_score), 1) AS avg_match_score
FROM applications
GROUP BY DATE_FORMAT(applied_at, '%Y-%m');

CREATE OR REPLACE VIEW vw_candidate_overview AS
SELECT ca.candidate_id, u.full_name, u.email, ca.location, ca.total_experience_years,
       (SELECT COUNT(*) FROM candidate_skills cs WHERE cs.candidate_id = ca.candidate_id) AS skill_count,
       (SELECT COUNT(*) FROM applications a WHERE a.candidate_id = ca.candidate_id)       AS application_count
FROM candidates ca JOIN users u ON u.user_id = ca.user_id;

DELIMITER $$

-- ----------------------------- FUNCTION ----------------------------
DROP FUNCTION IF EXISTS fn_candidate_experience_years$$
CREATE FUNCTION fn_candidate_experience_years(p_candidate_id INT UNSIGNED)
RETURNS DECIMAL(4,1)
READS SQL DATA
BEGIN
  DECLARE v_years DECIMAL(6,1);
  SELECT ROUND(COALESCE(SUM(DATEDIFF(COALESCE(end_date, CURDATE()), start_date)), 0) / 365.25, 1)
    INTO v_years FROM experience WHERE candidate_id = p_candidate_id;
  RETURN LEAST(v_years, 60);
END$$

-- ------------------------- STORED PROCEDURES -----------------------
-- Transactional application: all-or-nothing, with business-rule validation.
DROP PROCEDURE IF EXISTS sp_apply_for_job$$
CREATE PROCEDURE sp_apply_for_job(
  IN p_job_id INT UNSIGNED, IN p_candidate_id INT UNSIGNED, IN p_cover_letter TEXT,
  IN p_match_score DECIMAL(5,2), IN p_breakdown JSON, OUT p_application_id INT UNSIGNED)
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    RESIGNAL;
  END;

  START TRANSACTION;
    IF NOT EXISTS (SELECT 1 FROM jobs WHERE job_id = p_job_id FOR UPDATE) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Job does not exist';
    END IF;
    -- BEFORE INSERT trigger on applications enforces open status + deadline.
    INSERT INTO applications (job_id, candidate_id, cover_letter, match_score, score_breakdown)
    VALUES (p_job_id, p_candidate_id, p_cover_letter, p_match_score, p_breakdown);
    SET p_application_id = LAST_INSERT_ID();
  COMMIT;
END$$

DROP PROCEDURE IF EXISTS sp_update_application_status$$
CREATE PROCEDURE sp_update_application_status(
  IN p_application_id INT UNSIGNED, IN p_new_status VARCHAR(20), IN p_user_id INT UNSIGNED)
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET @app_user_id = NULL;
    RESIGNAL;
  END;

  START TRANSACTION;
    SET @app_user_id = p_user_id;
    -- BEFORE UPDATE trigger validates the transition; AFTER UPDATE trigger writes history + audit.
    UPDATE applications SET status = p_new_status WHERE application_id = p_application_id;
    IF ROW_COUNT() = 0 AND NOT EXISTS (SELECT 1 FROM applications WHERE application_id = p_application_id) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Application does not exist';
    END IF;
  COMMIT;
  SET @app_user_id = NULL;
END$$

DROP PROCEDURE IF EXISTS sp_schedule_interview$$
CREATE PROCEDURE sp_schedule_interview(
  IN p_application_id INT UNSIGNED, IN p_interviewer_id INT UNSIGNED, IN p_scheduled_at DATETIME,
  IN p_duration SMALLINT UNSIGNED, IN p_mode VARCHAR(10), IN p_location VARCHAR(300),
  OUT p_interview_id INT UNSIGNED)
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET @app_user_id = NULL;
    RESIGNAL;
  END;

  START TRANSACTION;
    SET @app_user_id = p_interviewer_id;
    -- Interviewer double-booking check (overlapping time windows)
    IF EXISTS (SELECT 1 FROM interviews
               WHERE interviewer_id = p_interviewer_id AND status = 'scheduled'
                 AND p_scheduled_at < DATE_ADD(scheduled_at, INTERVAL duration_minutes MINUTE)
                 AND DATE_ADD(p_scheduled_at, INTERVAL p_duration MINUTE) > scheduled_at
               FOR UPDATE) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Interviewer already has an interview at that time';
    END IF;
    INSERT INTO interviews (application_id, interviewer_id, scheduled_at, duration_minutes, mode, location_or_link)
    VALUES (p_application_id, p_interviewer_id, p_scheduled_at, p_duration, p_mode, p_location);
    SET p_interview_id = LAST_INSERT_ID();
  COMMIT;
  SET @app_user_id = NULL;
END$$

DROP PROCEDURE IF EXISTS sp_hiring_funnel$$
CREATE PROCEDURE sp_hiring_funnel(IN p_job_id INT UNSIGNED)
BEGIN
  SELECT status, COUNT(*) AS total
  FROM applications
  WHERE p_job_id IS NULL OR job_id = p_job_id
  GROUP BY status
  ORDER BY FIELD(status, 'applied','shortlisted','interview','selected','rejected');
END$$

-- ------------------------------ TRIGGERS ---------------------------
-- ----- users -----
DROP TRIGGER IF EXISTS trg_users_ai$$
CREATE TRIGGER trg_users_ai AFTER INSERT ON users FOR EACH ROW
BEGIN
  INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
  VALUES ('users', NEW.user_id, 'INSERT',
          JSON_OBJECT('email', NEW.email, 'role_id', NEW.role_id, 'is_active', NEW.is_active),
          COALESCE(@app_user_id, NEW.user_id));
END$$

DROP TRIGGER IF EXISTS trg_users_au$$
CREATE TRIGGER trg_users_au AFTER UPDATE ON users FOR EACH ROW
BEGIN
  IF NOT (OLD.email <=> NEW.email AND OLD.role_id <=> NEW.role_id AND OLD.is_active <=> NEW.is_active
          AND OLD.password_hash <=> NEW.password_hash) THEN
    INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
    VALUES ('users', NEW.user_id, 'UPDATE',
            JSON_OBJECT('email', OLD.email, 'role_id', OLD.role_id, 'is_active', OLD.is_active,
                        'password_changed', FALSE),
            JSON_OBJECT('email', NEW.email, 'role_id', NEW.role_id, 'is_active', NEW.is_active,
                        'password_changed', NOT (OLD.password_hash <=> NEW.password_hash)),
            @app_user_id);
  END IF;
END$$

-- ----- jobs -----
DROP TRIGGER IF EXISTS trg_jobs_ai$$
CREATE TRIGGER trg_jobs_ai AFTER INSERT ON jobs FOR EACH ROW
BEGIN
  INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
  VALUES ('jobs', NEW.job_id, 'INSERT',
          JSON_OBJECT('title', NEW.title, 'status', NEW.status, 'location', NEW.location),
          @app_user_id);
END$$

DROP TRIGGER IF EXISTS trg_jobs_au$$
CREATE TRIGGER trg_jobs_au AFTER UPDATE ON jobs FOR EACH ROW
BEGIN
  INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
  VALUES ('jobs', NEW.job_id, 'UPDATE',
          JSON_OBJECT('title', OLD.title, 'status', OLD.status, 'location', OLD.location),
          JSON_OBJECT('title', NEW.title, 'status', NEW.status, 'location', NEW.location),
          @app_user_id);
END$$

DROP TRIGGER IF EXISTS trg_jobs_ad$$
CREATE TRIGGER trg_jobs_ad AFTER DELETE ON jobs FOR EACH ROW
BEGIN
  INSERT INTO audit_log (table_name, record_id, action, old_values, changed_by)
  VALUES ('jobs', OLD.job_id, 'DELETE',
          JSON_OBJECT('title', OLD.title, 'status', OLD.status), @app_user_id);
END$$

-- ----- applications -----
DROP TRIGGER IF EXISTS trg_applications_bi$$
CREATE TRIGGER trg_applications_bi BEFORE INSERT ON applications FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(10);
  DECLARE v_deadline DATE;
  SELECT status, deadline INTO v_status, v_deadline FROM jobs WHERE job_id = NEW.job_id;
  IF v_status IS NULL OR v_status <> 'open' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Job is not open for applications';
  END IF;
  IF v_deadline IS NOT NULL AND v_deadline < CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Application deadline has passed';
  END IF;
  SET NEW.status = 'applied';
END$$

DROP TRIGGER IF EXISTS trg_applications_ai$$
CREATE TRIGGER trg_applications_ai AFTER INSERT ON applications FOR EACH ROW
BEGIN
  INSERT INTO application_status_history (application_id, old_status, new_status, changed_by_user_id)
  VALUES (NEW.application_id, NULL, NEW.status, @app_user_id);
  INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
  VALUES ('applications', NEW.application_id, 'INSERT',
          JSON_OBJECT('job_id', NEW.job_id, 'candidate_id', NEW.candidate_id,
                      'status', NEW.status, 'match_score', NEW.match_score),
          @app_user_id);
END$$

-- Enforces the recruitment workflow state machine at the database level.
DROP TRIGGER IF EXISTS trg_applications_bu$$
CREATE TRIGGER trg_applications_bu BEFORE UPDATE ON applications FOR EACH ROW
BEGIN
  IF NOT (OLD.status <=> NEW.status) THEN
    IF NOT (
         (OLD.status = 'applied'     AND NEW.status IN ('shortlisted','rejected')) OR
         (OLD.status = 'shortlisted' AND NEW.status IN ('interview','rejected'))   OR
         (OLD.status = 'interview'   AND NEW.status IN ('selected','rejected'))
       ) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Illegal application status transition';
    END IF;
  END IF;
END$$

DROP TRIGGER IF EXISTS trg_applications_au$$
CREATE TRIGGER trg_applications_au AFTER UPDATE ON applications FOR EACH ROW
BEGIN
  IF NOT (OLD.status <=> NEW.status) THEN
    INSERT INTO application_status_history (application_id, old_status, new_status, changed_by_user_id)
    VALUES (NEW.application_id, OLD.status, NEW.status, @app_user_id);
    INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
    VALUES ('applications', NEW.application_id, 'UPDATE',
            JSON_OBJECT('status', OLD.status), JSON_OBJECT('status', NEW.status), @app_user_id);
  END IF;
END$$

-- ----- interviews -----
DROP TRIGGER IF EXISTS trg_interviews_bi$$
CREATE TRIGGER trg_interviews_bi BEFORE INSERT ON interviews FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(20);
  SELECT status INTO v_status FROM applications WHERE application_id = NEW.application_id;
  IF v_status IS NULL OR v_status NOT IN ('shortlisted','interview') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only shortlisted candidates can be interviewed';
  END IF;
END$$

DROP TRIGGER IF EXISTS trg_interviews_ai$$
CREATE TRIGGER trg_interviews_ai AFTER INSERT ON interviews FOR EACH ROW
BEGIN
  -- Scheduling the first interview automatically moves the application to the interview stage.
  UPDATE applications SET status = 'interview'
   WHERE application_id = NEW.application_id AND status = 'shortlisted';
  INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
  VALUES ('interviews', NEW.interview_id, 'INSERT',
          JSON_OBJECT('application_id', NEW.application_id, 'scheduled_at', NEW.scheduled_at,
                      'interviewer_id', NEW.interviewer_id),
          @app_user_id);
END$$

DROP TRIGGER IF EXISTS trg_feedback_ai$$
CREATE TRIGGER trg_feedback_ai AFTER INSERT ON interview_feedback FOR EACH ROW
BEGIN
  UPDATE interviews SET status = 'completed' WHERE interview_id = NEW.interview_id AND status = 'scheduled';
  INSERT INTO audit_log (table_name, record_id, action, new_values, changed_by)
  VALUES ('interview_feedback', NEW.feedback_id, 'INSERT',
          JSON_OBJECT('interview_id', NEW.interview_id, 'rating', NEW.rating,
                      'recommendation', NEW.recommendation), NEW.submitted_by);
END$$

DELIMITER ;
