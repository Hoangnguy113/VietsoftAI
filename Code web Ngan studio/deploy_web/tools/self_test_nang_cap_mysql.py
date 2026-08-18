#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/self_test_nang_cap_mysql.py — KIỂM THỬ NÂNG CẤP CSDL MySQL BẢN CŨ
=======================================================================

DỰNG LẠI ĐÚNG TÌNH HUỐNG HỎNG (phát hiện 02/08/2026)
-----------------------------------------------------
Máy chủ đang chạy MySQL, cài từ lược đồ **bản cũ** (bảng `users` chưa có
`created_by` và `perms`). Nay tải mã nguồn mới lên. Nếu không có bước tự thêm
cột, việc tạo tài khoản sẽ hỏng ngay:

    (1054, "Unknown column 'created_by' in 'field list'")

Vì sao lỗi này dễ lọt lưới:
    · `CREATE TABLE IF NOT EXISTS` KHÔNG đụng đến bảng đã tồn tại.
    · Mọi câu `ALTER TABLE` do license_manager sinh ra đều bị `_BO_QUA` nuốt.
    → Cột mới không bao giờ được thêm, mà cũng chẳng có thông báo gì.

Bài kiểm này chạy trên MySQL giả lập, không cần máy chủ thật:

    python3 deploy_web/tools/self_test_nang_cap_mysql.py
"""

import os
import pathlib
import sys
import tempfile

GOC = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))
sys.path.insert(0, str(GOC / "core"))
os.chdir(GOC)

os.environ["NGAN_DATA_DIR"] = tempfile.mkdtemp(prefix="ngan_nangcap_")
os.environ["NGAN_DB_HOST"] = "localhost"
os.environ["NGAN_DB_NAME"] = "kt_nang_cap"
os.environ["NGAN_DB_USER"] = "kt"
os.environ["NGAN_DB_PASS"] = "kt"

from tools import gia_lap_mysql          # noqa: E402
gia_lap_mysql.cai_dat()

import mysql_compat                      # noqa: E402

DAT = 0
HONG = 0

# Hai cột thêm ngày 02/08/2026 — chính là thứ bản cũ còn thiếu.
COT_MOI = ("created_by", "perms")


def kiem(dk: bool, mo_ta: str, chi_tiet: str = "") -> None:
    global DAT, HONG
    if dk:
        DAT += 1
        print(f"  [ĐẠT ] {mo_ta}")
    else:
        HONG += 1
        print(f"  [HỎNG] {mo_ta}" + (f"  → {chi_tiet}" if chi_tiet else ""))


def cot_cua(cur, bang: str) -> set:
    cur.execute(f"SHOW COLUMNS FROM `{bang}`")
    ra = set()
    for r in cur.fetchall():
        ra.add(str(r.get("Field") if isinstance(r, dict) else r[0]))
    return ra


def luoc_do_ban_cu() -> str:
    """Lược đồ hiện tại nhưng ĐÃ GỠ hai cột mới — giả làm bản cài từ trước."""
    sql = (GOC / "core" / "schema_mysql.sql").read_text(encoding="utf-8")
    giu = []
    for dong in sql.splitlines():
        if any(f"`{c}`" in dong and "VARCHAR" in dong.upper() for c in COT_MOI):
            continue
        giu.append(dong)
    return "\n".join(giu)


def main() -> int:
    print("\n" + "=" * 70)
    print("  KIỂM THỬ: NÂNG CẤP CSDL MySQL CÀI TỪ BẢN CŨ")
    print("=" * 70 + "\n")

    con = mysql_compat._mo_ket_noi_tho()
    cur = con.cursor()

    # ── 1. Dựng lại máy chủ cũ ──────────────────────────────────────────────
    print("--- 1. Dựng lại CSDL bản cũ (chưa có cột mới) ---")
    for cau in mysql_compat._tach_cau_lenh(luoc_do_ban_cu()):
        cur.execute(cau)
    con.commit()

    co = cot_cua(cur, "users")
    kiem(all(c not in co for c in COT_MOI),
         "Bảng users đúng là bản cũ, chưa có created_by/perms", str(sorted(co)))

    # Có sẵn dữ liệu thật để chắc chắn nâng cấp không làm mất
    cur.execute(
        "INSERT INTO `users` (`username`,`password_hash`,`display_name`,`role`,"
        "`plan`,`expires_at`) VALUES (%s,%s,%s,%s,%s,%s)",
        ("khach_cu", "bam_gia", "Khách Cũ", "user", "month1", "2027-01-01 00:00:00"))
    con.commit()
    kiem(True, "Đã nạp sẵn một tài khoản khách của bản cũ")

    # ── 2. Nâng cấp ─────────────────────────────────────────────────────────
    print("\n--- 2. Khởi động mã nguồn mới -> tự nâng cấp ---")
    mysql_compat._schema_ready = False
    mysql_compat.ensure_schema(force=True)

    co = cot_cua(cur, "users")
    for c in COT_MOI:
        kiem(c in co, f"Đã tự thêm cột users.{c}")

    # ── 3. Không mất dữ liệu ────────────────────────────────────────────────
    print("\n--- 3. Dữ liệu cũ còn nguyên ---")
    cur.execute("SELECT * FROM `users` WHERE `username`=%s", ("khach_cu",))
    row = cur.fetchone()
    kiem(row is not None, "Tài khoản cũ vẫn còn")
    if row:
        g = (lambda k: row.get(k) if isinstance(row, dict) else None)
        kiem(g("display_name") == "Khách Cũ", "Tên hiển thị giữ nguyên")
        kiem(g("plan") == "month1", "Gói bản quyền giữ nguyên")
        kiem(g("expires_at") == "2027-01-01 00:00:00", "Hạn dùng giữ nguyên")
        kiem(g("created_by") in ("", None), "Cột mới để trống, không phá dữ liệu cũ")

    # ── 4. Việc từng hỏng nay chạy được ─────────────────────────────────────
    print("\n--- 4. Tạo tài khoản (thao tác từng hỏng) ---")
    mysql_compat.apply()
    import license_manager as lic
    r = lic.create_account("khach_moi", "MatKhau#123", "Khách Mới",
                           plan="month1", operator="admin", created_by="admin")
    kiem(r.get("ok"), "Tạo được tài khoản mới", r.get("message", ""))
    u = lic.get_user("khach_moi")
    kiem(u is not None and u.get("created_by") == "admin",
         "Ghi đúng người phụ trách vào cột created_by")

    print("\n--- 5. Phân quyền chạy trên MySQL ---")
    lic.create_account("ql_mysql", "MatKhau#456", "Quản lý", plan="year1",
                       operator="admin", created_by="admin")
    lic.set_role("ql_mysql", "manager", operator="admin")
    q = lic.get_user("ql_mysql")
    kiem(q is not None and q.get("is_manager"), "Đặt được vai Quản lý")
    kiem(bool(q and q.get("perms")), "Lưu và đọc lại được danh sách quyền",
         str(q.get("perms") if q else None))
    lic.set_perms("ql_mysql", ["acc_view", "acc_create"], operator="admin")
    q = lic.get_user("ql_mysql")
    kiem(sorted(q.get("perms") or []) == ["acc_create", "acc_view"],
         "Sửa lại quyền có hiệu lực", str(q.get("perms")))

    # ── 6. Chạy lại lần nữa vô hại ──────────────────────────────────────────
    print("\n--- 6. Khởi động lại lần nữa (phải vô hại) ---")
    truoc = cot_cua(cur, "users")
    mysql_compat._schema_ready = False
    mysql_compat.ensure_schema(force=True)
    kiem(cot_cua(cur, "users") == truoc, "Chạy lại không thêm cột thừa")
    kiem(lic.get_user("khach_moi") is not None, "Dữ liệu vẫn nguyên sau lần chạy lại")

    # ── 7. Bản vẽ và bảng thật khớp nhau ────────────────────────────────────
    print("\n--- 7. Đối chiếu toàn bộ bảng với bản vẽ ---")
    for bang, cots in mysql_compat.cot_theo_ban_ve().items():
        thieu = [t for t, _ in cots if t not in cot_cua(cur, bang)]
        kiem(not thieu, f"Bảng `{bang}` đủ {len(cots)} cột", str(thieu))

    con.close()

    print("\n" + "=" * 70)
    print(f"  ĐẠT : {DAT}          HỎNG: {HONG}")
    print("=" * 70 + "\n")
    return 0 if HONG == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
