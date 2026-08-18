-- ═══════════════════════════════════════════════════════════════════════════
--  schema_mysql.sql — LUOC DO CO SO DU LIEU MySQL / MariaDB
--  Ngan AI Studio — may chu quan tri + ban quyen (www.plasformngan.site)
-- ═══════════════════════════════════════════════════════════════════════════
--
--  DUNG O DAU
--    · Import truc tiep qua phpMyAdmin (tab Import), HOAC
--    · Ung dung tu chay file nay lan dau khoi dong (mysql_compat.ensure_schema)
--
--  VI SAO KHONG DE MA NGUON TU SINH BANG NHU BAN SQLite
--    Ban SQLite khai bao cot kieu TEXT roi dat UNIQUE/PRIMARY KEY len do.
--    MySQL KHONG cho danh chi muc tren cot TEXT neu khong khai do dai
--    (loi 1170: "BLOB/TEXT column used in key specification without a key
--    length"). Nen moi cot co tham gia chi muc deu doi sang VARCHAR co do dai
--    ro rang. Cac cot chi de doc/ghi thuan tuy thi giu TEXT.
--
--  BANG MA utf8mb4 LA BAT BUOC
--    Ten goi cuoc co bieu tuong (🎁 💳 📅 🏆 ♾️). Bang ma utf8 cu cua MySQL
--    chi chua duoc 3 byte -> emoji bi cat thanh dau hoi. utf8mb4 chua du 4 byte.
--
--  NGAY / GIO
--    Cac cot expires_at, created_at, last_seen... giu kieu VARCHAR(30) dung
--    dinh dang 'YYYY-MM-DD HH:MM:SS' GIONG HET ban SQLite. Ma nguon dang so
--    sanh chuoi truc tiep; doi sang DATETIME se lam sai logic con han/het han.
--    Dinh dang nay so sanh chuoi van ra dung thu tu thoi gian.
-- ═══════════════════════════════════════════════════════════════════════════

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;


-- ───────────────────────────────────────────────────────────────────────────
--  users — TAI KHOAN KHACH HANG VA QUAN TRI
-- ───────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `users` (
  `id`            INT           NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(150)  NOT NULL,
  `password_hash` VARCHAR(255)  NOT NULL,
  `display_name`  VARCHAR(255)      DEFAULT '',
  `telegram_id`   BIGINT            DEFAULT NULL,
  `api_keys_json` TEXT,
  `is_active`     TINYINT(1)        DEFAULT 1,
  `created_at`    VARCHAR(30)       DEFAULT '',

  -- Ban quyen
  `role`          VARCHAR(30)       DEFAULT 'user',
  `plan`          VARCHAR(50)       DEFAULT 'trial3',
  `license_key`   VARCHAR(60)       DEFAULT '',
  `activated_at`  VARCHAR(30)       DEFAULT '',
  `expires_at`    VARCHAR(30)       DEFAULT '',
  `note`          VARCHAR(500)      DEFAULT '',

  -- Bao mat & cham soc khach hang (v3.5)
  `signature`     VARCHAR(128)      DEFAULT '',   -- chu ky HMAC-SHA256, 64 ky tu
  `hwid`          VARCHAR(128)      DEFAULT '',   -- giu lai cho ban cu, khong con dung
  `max_devices`   INT               DEFAULT 1,
  `phone`         VARCHAR(40)       DEFAULT '',
  `email`         VARCHAR(150)      DEFAULT '',
  `last_login`    VARCHAR(30)       DEFAULT '',
  `login_count`   INT               DEFAULT 0,
  `total_paid`    BIGINT            DEFAULT 0,

  -- Phan cong nguoi quan ly (02/08/2026)
  -- created_by: ai tao tai khoan nay. Nguoi quan ly CHI thay khach do chinh
  --             minh tao, nen cot nay quyet dinh pham vi nhin thay.
  -- perms     : danh sach chuc nang admin da giao, ngan cach bang dau phay.
  --             Vi du 'acc_view,acc_create,acc_extend'. Admin khong dung cot
  --             nay vi luon co toan quyen.
  `created_by`    VARCHAR(150)      DEFAULT '',
  `perms`         VARCHAR(500)      DEFAULT '',

  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_username` (`username`),
  UNIQUE KEY `uq_users_telegram` (`telegram_id`),
  KEY `idx_users_expires` (`expires_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ───────────────────────────────────────────────────────────────────────────
--  plans — BANG GIA GOI CUOC
-- ───────────────────────────────────────────────────────────────────────────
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


-- ───────────────────────────────────────────────────────────────────────────
--  license_history — LICH SU GIA HAN / THANH TOAN
-- ───────────────────────────────────────────────────────────────────────────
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


-- ───────────────────────────────────────────────────────────────────────────
--  app_config — CAU HINH CHUNG (gioi thieu, lien he mua hang…)
--  Luu y: `key` va `value` deu la TU KHOA cua MySQL -> bat buoc dat trong
--  dau nhay huyen. Lop mysql_compat tu them dau nhay khi dich cau lenh.
-- ───────────────────────────────────────────────────────────────────────────
--  `value` phai la MEDIUMTEXT (16 MB), KHONG dung TEXT (65 KB).
--  Ban noi dung gioi thieu + huong dan cai dat + dieu khoan phap ly hien da
--  chiem ~18 KB (utf8mb4 moi chu tieng Viet la 3 byte). Neu de TEXT, nguoi
--  quan tri dan mot ban dieu khoan dai hon la MySQL CAT CUT AM THAM -> chuoi
--  JSON hong -> phan mem tuot ve noi dung mac dinh ma khong bao loi.
CREATE TABLE IF NOT EXISTS `app_config` (
  `key`        VARCHAR(100) NOT NULL,
  `value`      MEDIUMTEXT,
  `updated_at` VARCHAR(30)      DEFAULT '',
  PRIMARY KEY (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ───────────────────────────────────────────────────────────────────────────
--  devices — MAY DA KICH HOAT (giu lai cho tuong thich ban cu)
-- ───────────────────────────────────────────────────────────────────────────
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


-- ───────────────────────────────────────────────────────────────────────────
--  sessions — PHIEN DANG SONG  (luat "1 tai khoan = 1 may cung luc")
--
--  Day la bang duoc GHI NHIEU NHAT: moi khach diem danh 20 giay mot lan se
--  cap nhat last_seen va beats. Dung InnoDB de khoa theo DONG chu khong khoa
--  ca bang — day chinh la ly do chuyen tu SQLite sang MySQL.
-- ───────────────────────────────────────────────────────────────────────────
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


-- ───────────────────────────────────────────────────────────────────────────
--  offline_runs — NHAT KY CHAY NGOAI TUYEN
--  May khach tu khai bao khi online lai. Dung de phat hien hai may cung mot
--  tai khoan chay ngoai tuyen CHONG LAN thoi gian (bang chung chia se).
-- ───────────────────────────────────────────────────────────────────────────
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


-- ───────────────────────────────────────────────────────────────────────────
--  products — DANH MUC CAC SAN PHAM TRONG HE THONG VIETSOFT AI (v3.1)
-- ───────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `products` (
  `product_code`     VARCHAR(50)  NOT NULL,
  `ten`              VARCHAR(150) NOT NULL,
  `danh_muc`         VARCHAR(100)     DEFAULT 'Phần mềm AI',
  `mau_nhan_dien`    VARCHAR(20)      DEFAULT '#E8B54B',
  `trang_thai`       VARCHAR(30)      DEFAULT 'dang_ban',
  `ho_tro_thu_cong`  TINYINT(1)       DEFAULT 1,
  `ho_tro_tu_dong`   TINYINT(1)       DEFAULT 1,
  `tao_luc`          VARCHAR(30)      DEFAULT '',
  PRIMARY KEY (`product_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ───────────────────────────────────────────────────────────────────────────
--  user_product_licenses — BAN QUYEN TUNG SAN PHAM CHO MOI TAI KHOAN (v3.1)
-- ───────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `user_product_licenses` (
  `id`               INT          NOT NULL AUTO_INCREMENT,
  `user_id`          INT          NOT NULL,
  `product_code`     VARCHAR(50)  NOT NULL,
  `ma_goi_hien_tai`  VARCHAR(50)      DEFAULT '',
  `het_han_luc`      VARCHAR(30)      DEFAULT '',
  `trang_thai`       VARCHAR(30)      DEFAULT 'hoat_dong',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_product` (`user_id`, `product_code`),
  KEY `idx_upl_expires` (`het_han_luc`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ───────────────────────────────────────────────────────────────────────────
--  orders — DON HANG VA GIAO DICH THANH TOAN (v3.1)
-- ───────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `orders` (
  `id`               INT          NOT NULL AUTO_INCREMENT,
  `ma_don`           VARCHAR(50)  NOT NULL,
  `user_id`          INT              DEFAULT NULL,
  `username`         VARCHAR(150)     DEFAULT '',
  `customer_name`    VARCHAR(150)     DEFAULT '',
  `customer_phone`   VARCHAR(40)      DEFAULT '',
  `customer_email`   VARCHAR(150)     DEFAULT '',
  `product_code`     VARCHAR(50)  NOT NULL,
  `ma_goi`           VARCHAR(50)  NOT NULL,
  `so_tien`          BIGINT           DEFAULT 0,
  `phuong_thuc`      VARCHAR(30)      DEFAULT 'chuyen_khoan',
  `trang_thai`       VARCHAR(30)      DEFAULT 'cho_duyet',
  `ghi_chu_admin`    VARCHAR(500)     DEFAULT '',
  `tao_luc`          VARCHAR(30)      DEFAULT '',
  `duyet_luc`        VARCHAR(30)      DEFAULT '',
  `duyet_boi`        VARCHAR(150)     DEFAULT '',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_orders_madon` (`ma_don`),
  KEY `idx_orders_status` (`trang_thai`),
  KEY `idx_orders_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ───────────────────────────────────────────────────────────────────────────
--  payment_gateway_config — CAU HINH CONG THANH TOAN TU DONG (v3.1)
-- ───────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `payment_gateway_config` (
  `id`               INT          NOT NULL AUTO_INCREMENT,
  `product_code`     VARCHAR(50)      DEFAULT NULL,
  `cong`             VARCHAR(30)  NOT NULL,
  `bat`              TINYINT(1)       DEFAULT 0,
  `cau_hinh`         TEXT,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


SET FOREIGN_KEY_CHECKS = 1;

