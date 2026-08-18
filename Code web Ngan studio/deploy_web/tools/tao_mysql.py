#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/tao_mysql.py — TẠO & NÂNG CẤP CƠ SỞ DỮ LIỆU MySQL CHO plasformngan.site
=============================================================================

MỘT LỆNH DUY NHẤT, CHẠY BAO NHIÊU LẦN CŨNG ĐƯỢC
------------------------------------------------
    cd ~/plasformngan && python tools/tao_mysql.py

    · CSDL trống      → tạo đủ 7 bảng.
    · CSDL bản cũ     → thêm những cột còn thiếu, GIỮ NGUYÊN dữ liệu.
    · CSDL đã đúng    → báo "không có gì phải làm".

VÌ SAO PHẢI CÓ FILE NÀY (02/08/2026)
------------------------------------
`core/mysql_compat.py` CỐ Ý bỏ qua mọi câu `ALTER TABLE` — trên máy chủ, lược
đồ được tạo sẵn từ `core/schema_mysql.sql` chứ không để ứng dụng tự sửa bảng.
Cách làm này an toàn, nhưng có một hệ quả: **bản MySQL đã cài trước đó sẽ
không tự thêm cột mới.**

Ngày 02/08/2026 bảng `users` có thêm hai cột `created_by` và `perms` (phân
quyền cho người được giao quản lý). Nếu không chạy file này, máy chủ cũ sẽ báo
lỗi ngay khi tạo tài khoản:

    (1054, "Unknown column 'created_by' in 'field list'")

KHÔNG DÙNG ĐƯỢC TERMINAL?
-------------------------
Chạy `python tools/tao_mysql.py --xuat-sql` để sinh file `nang_cap_mysql.sql`,
rồi Import file đó qua **phpMyAdmin → tab Import**.

CÁCH LẤY DANH SÁCH CỘT ĐÚNG
---------------------------
File này KHÔNG chép cứng tên cột. Nó đọc thẳng `core/schema_mysql.sql` — bản
vẽ gốc — nên về sau thêm cột mới vào lược đồ là công cụ tự biết, không phải
sửa hai nơi.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

GOC = Path(__file__).resolve().parent.parent
for _p in (str(GOC), str(GOC / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FILE_LUOC_DO = GOC / "core" / "schema_mysql.sql"


# ══════════════════════════════════════════════════════════════════════════════
# ĐỌC BẢN VẼ
# ══════════════════════════════════════════════════════════════════════════════

def doc_luoc_do() -> Dict[str, List[Tuple[str, str]]]:
    """
    Đọc core/schema_mysql.sql -> {tên_bảng: [(tên_cột, phần khai báo), ...]}

    Phần khai báo giữ nguyên văn (kiểu dữ liệu + DEFAULT) để câu ALTER sinh ra
    khớp đúng với bảng tạo mới — không lệch kiểu giữa máy cũ và máy mới.
    """
    if not FILE_LUOC_DO.exists():
        raise SystemExit(f"Không tìm thấy bản vẽ: {FILE_LUOC_DO}")

    sql = FILE_LUOC_DO.read_text(encoding="utf-8")
    ket_qua: Dict[str, List[Tuple[str, str]]] = {}

    for m in re.finditer(
            r"CREATE TABLE IF NOT EXISTS `(\w+)`\s*\((.*?)\n\)\s*ENGINE", sql, re.S):
        ten_bang, than = m.group(1), m.group(2)
        cot: List[Tuple[str, str]] = []
        for dong in than.splitlines():
            d = dong.strip().rstrip(",")
            if not d or d.startswith("--"):
                continue
            # Bỏ qua khai báo khoá: PRIMARY KEY / UNIQUE KEY / KEY / CONSTRAINT
            if re.match(r"^(PRIMARY|UNIQUE|KEY|CONSTRAINT|INDEX|FOREIGN)\b", d, re.I):
                continue
            k = re.match(r"^`(\w+)`\s+(.+?)\s*$", d)
            if k:
                khai_bao = re.sub(r"\s*--.*$", "", k.group(2)).strip()
                cot.append((k.group(1), khai_bao))
        if cot:
            ket_qua[ten_bang] = cot
    return ket_qua


def cau_lenh_tao_bang() -> List[str]:
    """Tách file .sql thành từng câu lệnh CREATE TABLE / INSERT rời."""
    sql = FILE_LUOC_DO.read_text(encoding="utf-8")
    sql = re.sub(r"^\s*--.*$", "", sql, flags=re.M)          # bỏ dòng chú thích
    return [c.strip() for c in sql.split(";") if c.strip()]


# ══════════════════════════════════════════════════════════════════════════════
# CHẠY THẬT TRÊN MÁY CHỦ
# ══════════════════════════════════════════════════════════════════════════════

def ket_noi():
    """Mở kết nối MySQL bằng đúng các biến môi trường mà app.py dùng."""
    import mysql_compat

    if not mysql_compat.enabled():
        raise SystemExit(
            "\n  CHƯA KHAI BÁO MySQL.\n"
            "  Vào cPanel → Setup Python App → Environment variables, thêm:\n"
            "      NGAN_DB_HOST = localhost\n"
            "      NGAN_DB_NAME = <tên cơ sở dữ liệu>\n"
            "      NGAN_DB_USER = <tên người dùng>\n"
            "      NGAN_DB_PASS = <mật khẩu>\n"
            "  Rồi bấm Restart và chạy lại lệnh này.\n")

    import pymysql
    c = mysql_compat.thong_so() if hasattr(mysql_compat, "thong_so") else None
    if c is None:                       # bản cũ chưa tách hàm -> đọc thẳng biến
        c = {
            "host": os.environ.get("NGAN_DB_HOST", "localhost") or "localhost",
            "port": int(os.environ.get("NGAN_DB_PORT", "3306") or 3306),
            "user": os.environ.get("NGAN_DB_USER", "").strip(),
            "password": os.environ.get("NGAN_DB_PASS", ""),
            "database": os.environ.get("NGAN_DB_NAME", "").strip(),
        }
    return pymysql.connect(charset="utf8mb4", autocommit=True, **c)


def cot_dang_co(cur, ten_bang: str) -> Dict[str, str]:
    try:
        cur.execute(f"SHOW COLUMNS FROM `{ten_bang}`")
    except Exception:
        return {}
    ra = {}
    for r in cur.fetchall():
        ten = r[0] if not isinstance(r, dict) else r.get("Field")
        ra[str(ten)] = ""
    return ra


def main() -> int:
    xuat_sql = "--xuat-sql" in sys.argv

    print("\n" + "=" * 70)
    print("  TẠO & NÂNG CẤP CƠ SỞ DỮ LIỆU MySQL")
    print("=" * 70)

    ban_ve = doc_luoc_do()
    print(f"  Bản vẽ  : {FILE_LUOC_DO.name} — {len(ban_ve)} bảng")

    # ── Chế độ sinh file .sql cho phpMyAdmin ────────────────────────────────
    if xuat_sql:
        ra = GOC / "core" / "nang_cap_mysql.sql"
        dong = [
            "-- nang_cap_mysql.sql — sinh tự động bởi tools/tao_mysql.py",
            "-- Import qua phpMyAdmin: chọn cơ sở dữ liệu → tab Import → Choose File → Go.",
            "-- Chạy nhiều lần không sao: bảng đã có thì bỏ qua, cột đã có thì bỏ qua.",
            "",
            "SET NAMES utf8mb4;",
            "",
            "-- ── 1. Tạo bảng còn thiếu ──────────────────────────────────────",
        ]
        for c in cau_lenh_tao_bang():
            dong.append(c + ";")
        dong += [
            "",
            "-- ── 2. Thêm cột còn thiếu cho cơ sở dữ liệu đã cài từ trước ────",
            "-- MySQL không có 'ADD COLUMN IF NOT EXISTS', nên phải hỏi",
            "-- INFORMATION_SCHEMA trước rồi mới chạy — đó là việc của thủ tục dưới đây.",
            "",
            "DROP PROCEDURE IF EXISTS ngan_them_cot;",
            "DELIMITER $$",
            "CREATE PROCEDURE ngan_them_cot(",
            "    IN p_bang VARCHAR(64), IN p_cot VARCHAR(64), IN p_khai_bao TEXT)",
            "BEGIN",
            "  IF NOT EXISTS (SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS",
            "                 WHERE TABLE_SCHEMA = DATABASE()",
            "                   AND TABLE_NAME   = p_bang",
            "                   AND COLUMN_NAME  = p_cot) THEN",
            "    SET @c = CONCAT('ALTER TABLE `', p_bang, '` ADD COLUMN `',",
            "                    p_cot, '` ', p_khai_bao);",
            "    PREPARE s FROM @c; EXECUTE s; DEALLOCATE PREPARE s;",
            "  END IF;",
            "END$$",
            "DELIMITER ;",
            "",
        ]
        for bang, cots in ban_ve.items():
            dong.append(f"-- {bang}")
            for ten, khai_bao in cots:
                kb = khai_bao.replace("'", "''")
                dong.append(f"CALL ngan_them_cot('{bang}', '{ten}', '{kb}');")
            dong.append("")
        dong.append("DROP PROCEDURE IF EXISTS ngan_them_cot;")
        dong.append("")
        ra.write_text("\n".join(dong), encoding="utf-8")
        print(f"\n  Đã ghi: {ra}")
        print("  Import file này qua phpMyAdmin → tab Import.\n")
        return 0

    # ── Chế độ chạy thẳng trên máy chủ ──────────────────────────────────────
    con = ket_noi()
    cur = con.cursor()
    cur.execute("SELECT VERSION()")
    print(f"  Máy chủ : MySQL {cur.fetchone()[0]}")
    cur.execute("SELECT DATABASE()")
    print(f"  CSDL    : {cur.fetchone()[0]}\n")

    da_tao, da_them = 0, 0

    print("① TẠO BẢNG CÒN THIẾU")
    for c in cau_lenh_tao_bang():
        if not c.upper().startswith("CREATE TABLE"):
            continue
        ten = re.search(r"`(\w+)`", c)
        ten = ten.group(1) if ten else "?"
        co_truoc = bool(cot_dang_co(cur, ten))
        cur.execute(c)
        if co_truoc:
            print(f"  · {ten:18s} đã có")
        else:
            print(f"  + {ten:18s} VỪA TẠO")
            da_tao += 1

    print("\n② THÊM CỘT CÒN THIẾU (giữ nguyên dữ liệu cũ)")
    for bang, cots in ban_ve.items():
        dang_co = cot_dang_co(cur, bang)
        thieu = [(t, k) for t, k in cots if t not in dang_co]
        if not thieu:
            print(f"  · {bang:18s} đủ {len(cots)} cột")
            continue
        for ten, khai_bao in thieu:
            cau = f"ALTER TABLE `{bang}` ADD COLUMN `{ten}` {khai_bao}"
            try:
                cur.execute(cau)
                print(f"  + {bang}.{ten} — đã thêm ({khai_bao})")
                da_them += 1
            except Exception as e:
                print(f"  ! {bang}.{ten} — LỖI: {e}")
                print(f"    Câu lệnh: {cau}")

    print("\n③ KIỂM TRA LẠI")
    hong = 0
    for bang, cots in ban_ve.items():
        dang_co = cot_dang_co(cur, bang)
        thieu = [t for t, _ in cots if t not in dang_co]
        if thieu:
            hong += 1
            print(f"  [HỎNG] `{bang}` vẫn thiếu: {', '.join(thieu)}")
        else:
            print(f"  [ĐẠT ] `{bang}` — {len(cots)} cột")

    print("\n" + "=" * 70)
    if hong:
        print(f"  CÒN {hong} BẢNG CHƯA ĐÚNG — xem thông báo lỗi bên trên.")
    else:
        print(f"  XONG. Tạo mới {da_tao} bảng · thêm {da_them} cột.")
        if not da_tao and not da_them:
            print("  Cơ sở dữ liệu đã đúng sẵn, không có gì phải làm.")
        print("\n  Bước tiếp: cPanel → Setup Python App → Restart,")
        print("  rồi mở /api/health xem có \"db_engine\": \"mysql\" không.")
    print("=" * 70 + "\n")

    con.close()
    return 1 if hong else 0


if __name__ == "__main__":
    sys.exit(main())
