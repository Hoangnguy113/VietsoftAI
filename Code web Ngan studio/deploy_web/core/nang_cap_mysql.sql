-- nang_cap_mysql.sql — sinh tự động bởi tools/tao_mysql.py
-- Import qua phpMyAdmin: chọn cơ sở dữ liệu → tab Import → Choose File → Go.
-- Chạy nhiều lần không sao: bảng đã có thì bỏ qua, cột đã có thì bỏ qua.

SET NAMES utf8mb4;

-- ── 1. Tạo bảng còn thiếu ──────────────────────────────────────
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
CREATE TABLE IF NOT EXISTS `users` (
  `id`            INT           NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(150)  NOT NULL,
  `password_hash` VARCHAR(255)  NOT NULL,
  `display_name`  VARCHAR(255)      DEFAULT '',
  `telegram_id`   BIGINT            DEFAULT NULL,
  `api_keys_json` TEXT,
  `is_active`     TINYINT(1)        DEFAULT 1,
  `created_at`    VARCHAR(30)       DEFAULT '',

  `role`          VARCHAR(30)       DEFAULT 'user',
  `plan`          VARCHAR(50)       DEFAULT 'trial3',
  `license_key`   VARCHAR(60)       DEFAULT '',
  `activated_at`  VARCHAR(30)       DEFAULT '',
  `expires_at`    VARCHAR(30)       DEFAULT '',
  `note`          VARCHAR(500)      DEFAULT '',

  `signature`     VARCHAR(128)      DEFAULT '',   -- chu ky HMAC-SHA256, 64 ky tu
  `hwid`          VARCHAR(128)      DEFAULT '',   -- giu lai cho ban cu, khong con dung
  `max_devices`   INT               DEFAULT 1,
  `phone`         VARCHAR(40)       DEFAULT '',
  `email`         VARCHAR(150)      DEFAULT '',
  `last_login`    VARCHAR(30)       DEFAULT '',
  `login_count`   INT               DEFAULT 0,
  `total_paid`    BIGINT            DEFAULT 0,






  `created_by`    VARCHAR(150)      DEFAULT '',
  `perms`         VARCHAR(500)      DEFAULT '',

  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_username` (`username`),
  UNIQUE KEY `uq_users_telegram` (`telegram_id`),
  KEY `idx_users_expires` (`expires_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `plans` (
  `code`       VARCHAR(50)  NOT NULL,
  `name`       VARCHAR(150)     DEFAULT '',
  `days`       INT              DEFAULT 30,
  `price`      BIGINT           DEFAULT 0,
  `color`      VARCHAR(20)      DEFAULT '#7c3aed',
  `icon`       VARCHAR(20)      DEFAULT '',
  `descr`      VARCHAR(500)     DEFAULT '',
  `sort_order` INT              DEFAULT 0,
  `enabled`    TINYINT(1)       DEFAULT 1,
  PRIMARY KEY (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `license_history` (
  `id`          INT          NOT NULL AUTO_INCREMENT,
  `user_id`     INT          NOT NULL,
  `username`    VARCHAR(150)     DEFAULT '',
  `action`      VARCHAR(50)      DEFAULT '',
  `plan`        VARCHAR(50)      DEFAULT '',
  `days`        INT              DEFAULT 0,
  `amount`      BIGINT           DEFAULT 0,
  `old_expires` VARCHAR(30)      DEFAULT '',
  `new_expires` VARCHAR(30)      DEFAULT '',
  `operator`    VARCHAR(150)     DEFAULT '',
  `note`        VARCHAR(500)     DEFAULT '',
  `created_at`  VARCHAR(30)      DEFAULT '',
  PRIMARY KEY (`id`),
  KEY `idx_lic_hist_user` (`user_id`),
  KEY `idx_lic_hist_name` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `app_config` (
  `key`        VARCHAR(100) NOT NULL,
  `value`      MEDIUMTEXT,
  `updated_at` VARCHAR(30)      DEFAULT '',
  PRIMARY KEY (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `devices` (
  `id`          INT          NOT NULL AUTO_INCREMENT,
  `user_id`     INT              DEFAULT 0,
  `username`    VARCHAR(150)     DEFAULT '',
  `hwid`        VARCHAR(128)     DEFAULT '',
  `machine`     VARCHAR(150)     DEFAULT '',
  `first_seen`  VARCHAR(30)      DEFAULT '',
  `last_seen`   VARCHAR(30)      DEFAULT '',
  `login_count` INT              DEFAULT 0,
  `blocked`     TINYINT(1)       DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_dev_user` (`username`),
  UNIQUE KEY `idx_dev_uh` (`username`, `hwid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `sessions` (
  `id`            INT          NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(150) NOT NULL,
  `token`         VARCHAR(64)  NOT NULL,
  `machine_label` VARCHAR(100)     DEFAULT '',
  `hwid`          VARCHAR(80)      DEFAULT '',
  `ip`            VARCHAR(60)      DEFAULT '',
  `app_version`   VARCHAR(30)      DEFAULT '',
  `created_at`    VARCHAR(30)      DEFAULT '',
  `last_seen`     VARCHAR(30)      DEFAULT '',
  `beats`         INT              DEFAULT 0,
  `revoked`       TINYINT(1)       DEFAULT 0,
  `revoke_reason` VARCHAR(30)      DEFAULT '',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_sess_token` (`token`),
  KEY `idx_sess_user` (`username`, `revoked`),
  KEY `idx_sess_seen` (`last_seen`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS `offline_runs` (
  `id`          INT          NOT NULL AUTO_INCREMENT,
  `username`    VARCHAR(150) NOT NULL,
  `hwid`        VARCHAR(80)      DEFAULT '',
  `machine`     VARCHAR(100)     DEFAULT '',
  `started_at`  VARCHAR(30)      DEFAULT '',
  `ended_at`    VARCHAR(30)      DEFAULT '',
  `reported_at` VARCHAR(30)      DEFAULT '',
  PRIMARY KEY (`id`),
  KEY `idx_off_user` (`username`, `started_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
SET FOREIGN_KEY_CHECKS = 1;

-- ── 2. Thêm cột còn thiếu cho cơ sở dữ liệu đã cài từ trước ────
-- MySQL không có 'ADD COLUMN IF NOT EXISTS', nên phải hỏi
-- INFORMATION_SCHEMA trước rồi mới chạy — đó là việc của thủ tục dưới đây.

DROP PROCEDURE IF EXISTS ngan_them_cot;
DELIMITER $$
CREATE PROCEDURE ngan_them_cot(
    IN p_bang VARCHAR(64), IN p_cot VARCHAR(64), IN p_khai_bao TEXT)
BEGIN
  IF NOT EXISTS (SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS
                 WHERE TABLE_SCHEMA = DATABASE()
                   AND TABLE_NAME   = p_bang
                   AND COLUMN_NAME  = p_cot) THEN
    SET @c = CONCAT('ALTER TABLE `', p_bang, '` ADD COLUMN `',
                    p_cot, '` ', p_khai_bao);
    PREPARE s FROM @c; EXECUTE s; DEALLOCATE PREPARE s;
  END IF;
END$$
DELIMITER ;

-- users
CALL ngan_them_cot('users', 'id', 'INT           NOT NULL AUTO_INCREMENT');
CALL ngan_them_cot('users', 'username', 'VARCHAR(150)  NOT NULL');
CALL ngan_them_cot('users', 'password_hash', 'VARCHAR(255)  NOT NULL');
CALL ngan_them_cot('users', 'display_name', 'VARCHAR(255)      DEFAULT ''''');
CALL ngan_them_cot('users', 'telegram_id', 'BIGINT            DEFAULT NULL');
CALL ngan_them_cot('users', 'api_keys_json', 'TEXT');
CALL ngan_them_cot('users', 'is_active', 'TINYINT(1)        DEFAULT 1');
CALL ngan_them_cot('users', 'created_at', 'VARCHAR(30)       DEFAULT ''''');
CALL ngan_them_cot('users', 'role', 'VARCHAR(30)       DEFAULT ''user''');
CALL ngan_them_cot('users', 'plan', 'VARCHAR(50)       DEFAULT ''trial3''');
CALL ngan_them_cot('users', 'license_key', 'VARCHAR(60)       DEFAULT ''''');
CALL ngan_them_cot('users', 'activated_at', 'VARCHAR(30)       DEFAULT ''''');
CALL ngan_them_cot('users', 'expires_at', 'VARCHAR(30)       DEFAULT ''''');
CALL ngan_them_cot('users', 'note', 'VARCHAR(500)      DEFAULT ''''');
CALL ngan_them_cot('users', 'signature', 'VARCHAR(128)      DEFAULT '''',');
CALL ngan_them_cot('users', 'hwid', 'VARCHAR(128)      DEFAULT '''',');
CALL ngan_them_cot('users', 'max_devices', 'INT               DEFAULT 1');
CALL ngan_them_cot('users', 'phone', 'VARCHAR(40)       DEFAULT ''''');
CALL ngan_them_cot('users', 'email', 'VARCHAR(150)      DEFAULT ''''');
CALL ngan_them_cot('users', 'last_login', 'VARCHAR(30)       DEFAULT ''''');
CALL ngan_them_cot('users', 'login_count', 'INT               DEFAULT 0');
CALL ngan_them_cot('users', 'total_paid', 'BIGINT            DEFAULT 0');
CALL ngan_them_cot('users', 'created_by', 'VARCHAR(150)      DEFAULT ''''');
CALL ngan_them_cot('users', 'perms', 'VARCHAR(500)      DEFAULT ''''');

-- plans
CALL ngan_them_cot('plans', 'code', 'VARCHAR(50)  NOT NULL');
CALL ngan_them_cot('plans', 'name', 'VARCHAR(150)     DEFAULT ''''');
CALL ngan_them_cot('plans', 'days', 'INT              DEFAULT 30');
CALL ngan_them_cot('plans', 'price', 'BIGINT           DEFAULT 0');
CALL ngan_them_cot('plans', 'color', 'VARCHAR(20)      DEFAULT ''#7c3aed''');
CALL ngan_them_cot('plans', 'icon', 'VARCHAR(20)      DEFAULT ''''');
CALL ngan_them_cot('plans', 'descr', 'VARCHAR(500)     DEFAULT ''''');
CALL ngan_them_cot('plans', 'sort_order', 'INT              DEFAULT 0');
CALL ngan_them_cot('plans', 'enabled', 'TINYINT(1)       DEFAULT 1');

-- license_history
CALL ngan_them_cot('license_history', 'id', 'INT          NOT NULL AUTO_INCREMENT');
CALL ngan_them_cot('license_history', 'user_id', 'INT          NOT NULL');
CALL ngan_them_cot('license_history', 'username', 'VARCHAR(150)     DEFAULT ''''');
CALL ngan_them_cot('license_history', 'action', 'VARCHAR(50)      DEFAULT ''''');
CALL ngan_them_cot('license_history', 'plan', 'VARCHAR(50)      DEFAULT ''''');
CALL ngan_them_cot('license_history', 'days', 'INT              DEFAULT 0');
CALL ngan_them_cot('license_history', 'amount', 'BIGINT           DEFAULT 0');
CALL ngan_them_cot('license_history', 'old_expires', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('license_history', 'new_expires', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('license_history', 'operator', 'VARCHAR(150)     DEFAULT ''''');
CALL ngan_them_cot('license_history', 'note', 'VARCHAR(500)     DEFAULT ''''');
CALL ngan_them_cot('license_history', 'created_at', 'VARCHAR(30)      DEFAULT ''''');

-- app_config
CALL ngan_them_cot('app_config', 'key', 'VARCHAR(100) NOT NULL');
CALL ngan_them_cot('app_config', 'value', 'MEDIUMTEXT');
CALL ngan_them_cot('app_config', 'updated_at', 'VARCHAR(30)      DEFAULT ''''');

-- devices
CALL ngan_them_cot('devices', 'id', 'INT          NOT NULL AUTO_INCREMENT');
CALL ngan_them_cot('devices', 'user_id', 'INT              DEFAULT 0');
CALL ngan_them_cot('devices', 'username', 'VARCHAR(150)     DEFAULT ''''');
CALL ngan_them_cot('devices', 'hwid', 'VARCHAR(128)     DEFAULT ''''');
CALL ngan_them_cot('devices', 'machine', 'VARCHAR(150)     DEFAULT ''''');
CALL ngan_them_cot('devices', 'first_seen', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('devices', 'last_seen', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('devices', 'login_count', 'INT              DEFAULT 0');
CALL ngan_them_cot('devices', 'blocked', 'TINYINT(1)       DEFAULT 0');

-- sessions
CALL ngan_them_cot('sessions', 'id', 'INT          NOT NULL AUTO_INCREMENT');
CALL ngan_them_cot('sessions', 'username', 'VARCHAR(150) NOT NULL');
CALL ngan_them_cot('sessions', 'token', 'VARCHAR(64)  NOT NULL');
CALL ngan_them_cot('sessions', 'machine_label', 'VARCHAR(100)     DEFAULT ''''');
CALL ngan_them_cot('sessions', 'hwid', 'VARCHAR(80)      DEFAULT ''''');
CALL ngan_them_cot('sessions', 'ip', 'VARCHAR(60)      DEFAULT ''''');
CALL ngan_them_cot('sessions', 'app_version', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('sessions', 'created_at', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('sessions', 'last_seen', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('sessions', 'beats', 'INT              DEFAULT 0');
CALL ngan_them_cot('sessions', 'revoked', 'TINYINT(1)       DEFAULT 0');
CALL ngan_them_cot('sessions', 'revoke_reason', 'VARCHAR(30)      DEFAULT ''''');

-- offline_runs
CALL ngan_them_cot('offline_runs', 'id', 'INT          NOT NULL AUTO_INCREMENT');
CALL ngan_them_cot('offline_runs', 'username', 'VARCHAR(150) NOT NULL');
CALL ngan_them_cot('offline_runs', 'hwid', 'VARCHAR(80)      DEFAULT ''''');
CALL ngan_them_cot('offline_runs', 'machine', 'VARCHAR(100)     DEFAULT ''''');
CALL ngan_them_cot('offline_runs', 'started_at', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('offline_runs', 'ended_at', 'VARCHAR(30)      DEFAULT ''''');
CALL ngan_them_cot('offline_runs', 'reported_at', 'VARCHAR(30)      DEFAULT ''''');

DROP PROCEDURE IF EXISTS ngan_them_cot;
