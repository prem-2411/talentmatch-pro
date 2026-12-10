-- =====================================================================
-- TalentMatch Pro - Database schema (MySQL 8.x, InnoDB, utf8mb4)
-- Normalized to 3NF. Run order: 01_schema.sql -> 02_routines.sql -> 03_seed.sql
-- =====================================================================
CREATE DATABASE IF NOT EXISTS talentmatch
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE talentmatch;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS audit_log, interview_feedback, interviews, application_status_history,
  applications, job_certifications, job_skills, jobs, certifications, experience, education,
  candidate_skills, skills, candidates, recruiters, companies, users, roles;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------- Access control ----------
CREATE TABLE roles (
  role_id   TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name      VARCHAR(20) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE users (
  user_id       INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  email         VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  full_name     VARCHAR(150) NOT NULL,
  role_id       TINYINT UNSIGNED NOT NULL,
  is_active     BOOLEAN NOT NULL DEFAULT TRUE,
  created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_users_role FOREIGN KEY (role_id) REFERENCES roles(role_id),
  CONSTRAINT chk_users_email CHECK (email LIKE '%_@_%.__%')
) ENGINE=InnoDB;

-- ---------- Companies & recruiters ----------
CREATE TABLE companies (
  company_id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name       VARCHAR(150) NOT NULL UNIQUE,
  industry   VARCHAR(100) NULL,
  website    VARCHAR(255) NULL
) ENGINE=InnoDB;

CREATE TABLE recruiters (
  recruiter_id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  user_id      INT UNSIGNED NOT NULL UNIQUE,
  company_id   INT UNSIGNED NOT NULL,
  job_title    VARCHAR(100) NULL,
  CONSTRAINT fk_recruiters_user    FOREIGN KEY (user_id)    REFERENCES users(user_id)       ON DELETE CASCADE,
  CONSTRAINT fk_recruiters_company FOREIGN KEY (company_id) REFERENCES companies(company_id)
) ENGINE=InnoDB;

-- ---------- Candidates ----------
CREATE TABLE candidates (
  candidate_id           INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  user_id                INT UNSIGNED NOT NULL UNIQUE,
  phone                  VARCHAR(30)  NULL,
  headline               VARCHAR(200) NULL,
  summary                TEXT NULL,
  location               VARCHAR(120) NULL,
  open_to_relocation     BOOLEAN NOT NULL DEFAULT FALSE,
  total_experience_years DECIMAL(4,1) NOT NULL DEFAULT 0,
  resume_path            VARCHAR(500) NULL,
  resume_text            MEDIUMTEXT NULL,
  created_at             TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at             TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_candidates_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT chk_cand_exp CHECK (total_experience_years >= 0 AND total_experience_years <= 60)
) ENGINE=InnoDB;

CREATE TABLE skills (
  skill_id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name     VARCHAR(80) NOT NULL UNIQUE,
  category VARCHAR(50) NULL
) ENGINE=InnoDB;

CREATE TABLE candidate_skills (
  candidate_id INT UNSIGNED NOT NULL,
  skill_id     INT UNSIGNED NOT NULL,
  proficiency  TINYINT UNSIGNED NOT NULL DEFAULT 3,      -- 1 (beginner) .. 5 (expert)
  years_used   DECIMAL(3,1) NULL,
  PRIMARY KEY (candidate_id, skill_id),
  CONSTRAINT fk_cs_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE,
  CONSTRAINT fk_cs_skill     FOREIGN KEY (skill_id)     REFERENCES skills(skill_id)         ON DELETE CASCADE,
  CONSTRAINT chk_cs_prof CHECK (proficiency BETWEEN 1 AND 5)
) ENGINE=InnoDB;

CREATE TABLE education (
  education_id   INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  candidate_id   INT UNSIGNED NOT NULL,
  degree_level   ENUM('high_school','diploma','bachelor','master','doctorate') NOT NULL,
  field_of_study VARCHAR(120) NULL,
  institution    VARCHAR(150) NULL,
  end_year       SMALLINT UNSIGNED NULL,
  CONSTRAINT fk_edu_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE experience (
  experience_id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  candidate_id  INT UNSIGNED NOT NULL,
  title         VARCHAR(120) NOT NULL,
  company       VARCHAR(150) NOT NULL,
  start_date    DATE NOT NULL,
  end_date      DATE NULL,                                -- NULL = current role
  description   TEXT NULL,
  CONSTRAINT fk_exp_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE,
  CONSTRAINT chk_exp_dates CHECK (end_date IS NULL OR end_date >= start_date)
) ENGINE=InnoDB;

CREATE TABLE certifications (
  certification_id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  candidate_id     INT UNSIGNED NOT NULL,
  name             VARCHAR(150) NOT NULL,
  issuer           VARCHAR(150) NULL,
  year_obtained    SMALLINT UNSIGNED NULL,
  CONSTRAINT fk_cert_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Jobs ----------
CREATE TABLE jobs (
  job_id             INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  recruiter_id       INT UNSIGNED NOT NULL,
  company_id         INT UNSIGNED NOT NULL,
  title              VARCHAR(150) NOT NULL,
  description        TEXT NOT NULL,
  location           VARCHAR(120) NULL,
  is_remote          BOOLEAN NOT NULL DEFAULT FALSE,
  employment_type    ENUM('full_time','part_time','contract','internship') NOT NULL DEFAULT 'full_time',
  min_experience     DECIMAL(4,1) NOT NULL DEFAULT 0,
  max_experience     DECIMAL(4,1) NULL,
  required_education ENUM('high_school','diploma','bachelor','master','doctorate') NULL,
  salary_min         INT UNSIGNED NULL,
  salary_max         INT UNSIGNED NULL,
  status             ENUM('draft','open','closed') NOT NULL DEFAULT 'open',
  posted_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deadline           DATE NULL,
  CONSTRAINT fk_jobs_recruiter FOREIGN KEY (recruiter_id) REFERENCES recruiters(recruiter_id),
  CONSTRAINT fk_jobs_company   FOREIGN KEY (company_id)   REFERENCES companies(company_id),
  CONSTRAINT chk_jobs_exp    CHECK (max_experience IS NULL OR max_experience >= min_experience),
  CONSTRAINT chk_jobs_salary CHECK (salary_max IS NULL OR salary_min IS NULL OR salary_max >= salary_min),
  INDEX idx_jobs_status_posted (status, posted_at),
  INDEX idx_jobs_location (location),
  INDEX idx_jobs_recruiter (recruiter_id),
  FULLTEXT INDEX ft_jobs_text (title, description)
) ENGINE=InnoDB;

CREATE TABLE job_skills (
  job_id     INT UNSIGNED NOT NULL,
  skill_id   INT UNSIGNED NOT NULL,
  importance ENUM('required','preferred') NOT NULL DEFAULT 'required',
  PRIMARY KEY (job_id, skill_id),
  CONSTRAINT fk_js_job   FOREIGN KEY (job_id)   REFERENCES jobs(job_id)     ON DELETE CASCADE,
  CONSTRAINT fk_js_skill FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE,
  INDEX idx_js_skill (skill_id)
) ENGINE=InnoDB;

CREATE TABLE job_certifications (
  job_certification_id INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  job_id INT UNSIGNED NOT NULL,
  name   VARCHAR(150) NOT NULL,
  CONSTRAINT fk_jc_job FOREIGN KEY (job_id) REFERENCES jobs(job_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Applications ----------
CREATE TABLE applications (
  application_id  INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  job_id          INT UNSIGNED NOT NULL,
  candidate_id    INT UNSIGNED NOT NULL,
  status          ENUM('applied','shortlisted','interview','selected','rejected') NOT NULL DEFAULT 'applied',
  match_score     DECIMAL(5,2) NULL,
  score_breakdown JSON NULL,
  cover_letter    TEXT NULL,
  applied_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_app_job       FOREIGN KEY (job_id)       REFERENCES jobs(job_id)             ON DELETE CASCADE,
  CONSTRAINT fk_app_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE,
  CONSTRAINT uq_app_job_candidate UNIQUE (job_id, candidate_id),       -- no duplicate applications
  CONSTRAINT chk_app_score CHECK (match_score IS NULL OR match_score BETWEEN 0 AND 100),
  INDEX idx_app_job_status (job_id, status),
  INDEX idx_app_candidate (candidate_id),
  INDEX idx_app_applied_at (applied_at)
) ENGINE=InnoDB;

CREATE TABLE application_status_history (
  history_id         INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  application_id     INT UNSIGNED NOT NULL,
  old_status         VARCHAR(20) NULL,
  new_status         VARCHAR(20) NOT NULL,
  changed_by_user_id INT UNSIGNED NULL,
  changed_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_hist_app FOREIGN KEY (application_id) REFERENCES applications(application_id) ON DELETE CASCADE,
  INDEX idx_hist_app (application_id, changed_at)
) ENGINE=InnoDB;

-- ---------- Interviews ----------
CREATE TABLE interviews (
  interview_id     INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  application_id   INT UNSIGNED NOT NULL,
  interviewer_id   INT UNSIGNED NOT NULL,                -- users.user_id (recruiter or admin)
  scheduled_at     DATETIME NOT NULL,
  duration_minutes SMALLINT UNSIGNED NOT NULL DEFAULT 45,
  mode             ENUM('online','onsite','phone') NOT NULL DEFAULT 'online',
  location_or_link VARCHAR(300) NULL,
  status           ENUM('scheduled','completed','cancelled') NOT NULL DEFAULT 'scheduled',
  created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_int_app         FOREIGN KEY (application_id) REFERENCES applications(application_id) ON DELETE CASCADE,
  CONSTRAINT fk_int_interviewer FOREIGN KEY (interviewer_id) REFERENCES users(user_id),
  CONSTRAINT chk_int_duration CHECK (duration_minutes BETWEEN 10 AND 480),
  INDEX idx_int_interviewer_time (interviewer_id, scheduled_at),
  INDEX idx_int_app (application_id)
) ENGINE=InnoDB;

CREATE TABLE interview_feedback (
  feedback_id    INT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  interview_id   INT UNSIGNED NOT NULL UNIQUE,
  rating         TINYINT UNSIGNED NOT NULL,
  recommendation ENUM('strong_hire','hire','no_hire','strong_no_hire') NOT NULL,
  comments       TEXT NULL,
  submitted_by   INT UNSIGNED NOT NULL,
  submitted_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_fb_interview FOREIGN KEY (interview_id) REFERENCES interviews(interview_id) ON DELETE CASCADE,
  CONSTRAINT fk_fb_user      FOREIGN KEY (submitted_by) REFERENCES users(user_id),
  CONSTRAINT chk_fb_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;

-- ---------- Audit ----------
CREATE TABLE audit_log (
  audit_id    BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  table_name  VARCHAR(64) NOT NULL,
  record_id   INT UNSIGNED NOT NULL,
  action      ENUM('INSERT','UPDATE','DELETE') NOT NULL,
  old_values  JSON NULL,
  new_values  JSON NULL,
  changed_by  INT UNSIGNED NULL,
  changed_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_audit_table_record (table_name, record_id),
  INDEX idx_audit_changed_at (changed_at)
) ENGINE=InnoDB;
