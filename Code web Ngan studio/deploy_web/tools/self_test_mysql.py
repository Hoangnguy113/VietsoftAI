#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/self_test_mysql.py — CHAY LAI TOAN BO KIEM THU TREN NEN MySQL
===================================================================

HAI CHE DO, TU NHAN BIET
------------------------

A. TREN MAY CHU THAT (sau khi da upload va khai bao bien moi truong)
       python tools/self_test_mysql.py
   -> Ket noi MySQL that bang NGAN_DB_*, tao mot bo bang trong CSDL kiem thu
      rieng, chay het bai kiem tra roi don sach.

   ⚠ BAT BUOC dat NGAN_DB_NAME tro toi mot CSDL RIENG DE KIEM THU, khong
     duoc tro vao CSDL dang ban hang — bai kiem tra co xoa bang.

B. TREN MAY LAP TRINH (khong co MySQL)
       python tools/self_test_mysql.py --gia-lap
   -> Dung trinh dieu khien gia lap trong tools/gia_lap_mysql.py. Van bat duoc
      loi quen dich dau `?`, loi ten cot, loi logic phien. Khong bat duoc loi
      rieng cua MySQL (bang ma, che do nghiem ngat).

Bai kiem tra o day KIEM CHUNG LOP mysql_compat, khong lap lai toan bo
tools/self_test.py. Chay ca hai file de phu het.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
for p in (str(APP), str(APP / "core"), str(APP / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

GIA_LAP = "--gia-lap" in sys.argv or "--fake" in sys.argv

DAT, HONG = 0, 0


def ck(ten: str, dieu_kien: bool, ghi_chu: str = "") -> None:
    global DAT, HONG
    if dieu_kien:
        DAT += 1
        print(f"  [OK]   {ten}")
    else:
        HONG += 1
        print(f"  [HỎNG] {ten}" + (f"   → {ghi_chu}" if ghi_chu else ""))


def main() -> int:
    global DAT, HONG

    print("=" * 66)
    print("  KIỂM THỬ LỚP TƯƠNG THÍCH MySQL")
    print("=" * 66)

    if GIA_LAP:
        import gia_lap_mysql
        gia_lap_mysql.cai_dat()
        os.environ.setdefault("NGAN_DB_NAME", "ngan_kiemthu")
        os.environ.setdefault("NGAN_DB_USER", "kiemthu")
        os.environ.setdefault("NGAN_DB_PASS", "kiemthu")
        print("  Chế độ: GIẢ LẬP (không cần máy chủ MySQL)\n")
    else:
        print("  Chế độ: MySQL THẬT\n")

    import mysql_compat

    print("=== 1. CẤU HÌNH & KẾT NỐI ===")
    ck("Đã khai báo đủ thông tin MySQL", mysql_compat.enabled(),
       "thiếu NGAN_DB_NAME hoặc NGAN_DB_USER")
    if not mysql_compat.enabled():
        print("\n  Dừng: chưa cấu hình MySQL. Đặt các biến môi trường:")
        print("     NGAN_DB_HOST NGAN_DB_NAME NGAN_DB_USER NGAN_DB_PASS")
        print("  Hoặc chạy thử không cần MySQL:  --gia-lap")
        return 1

    print(f"  Đích: {mysql_compat.describe()}")
    suc_khoe = mysql_compat.health()
    ck("Kết nối được máy chủ MySQL", suc_khoe.get("ok"), suc_khoe.get("message"))
    if not suc_khoe.get("ok"):
        return 1
    print(f"  Phiên bản: {suc_khoe.get('version')}")

    print("\n=== 2. TẠO LƯỢC ĐỒ ===")
    mysql_compat.ensure_schema(force=True)
    ck("Chạy được schema_mysql.sql", True)

    import license_manager as lic
    import sessions as ss
    mysql_compat.apply()

    con = lic.connect()
    try:
        cur = con.cursor()
        can = ["users", "plans", "license_history", "app_config",
               "devices", "sessions"]
        for bang in can:
            try:
                cur.execute(f"SELECT COUNT(*) AS c FROM {bang}")
                cur.fetchone()
                ck(f"Bảng '{bang}' tồn tại", True)
            except Exception as e:
                ck(f"Bảng '{bang}' tồn tại", False, str(e)[:120])
    finally:
        con.close()

    print("\n=== 3. DẤU '?' ĐÃ ĐƯỢC DỊCH THÀNH '%s' ===")
    # Cau lenh trong ma nguon viet theo kieu SQLite. Neu lop dich hong thi
    # MySQL se bao loi cu phap ngay o day.
    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT COUNT(*) c FROM plans WHERE code=?", ("trial3",))
        ck("Câu lệnh dùng '?' chạy được", cur.fetchone()["c"] >= 0)
        cur.execute("SELECT value FROM app_config WHERE key=?", ("x",))
        cur.fetchall()
        ck("Từ khoá 'key' được đặt dấu nháy huyền đúng", True)
    except Exception as e:
        ck("Câu lệnh dùng '?' chạy được", False, str(e)[:160])
    finally:
        con.close()

    print("\n=== 4. ĐỌC DÒNG BẰNG TÊN CỘT LẪN CHỈ SỐ ===")
    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT code, name, days FROM plans ORDER BY sort_order LIMIT 1")
        r = cur.fetchone()
        ck("Đọc theo tên cột  row['code']", bool(r and r["code"]), r)
        ck("Đọc theo chỉ số   row[0]", bool(r and r[0] == r["code"]), r)
        ck("dict(row) chạy được", isinstance(dict(r), dict))
        ck("row.keys() có đủ cột", set(dict(r).keys()) == {"code", "name", "days"})
    except Exception as e:
        ck("Đọc dòng dữ liệu", False, str(e)[:160])
    finally:
        con.close()

    print("\n=== 5. EMOJI TRONG TÊN GÓI (bảng mã utf8mb4) ===")
    plans = lic.get_plans()
    ck("Đọc được bảng giá", len(plans) >= 5, f"{len(plans)} gói")
    co_icon = [p for p in plans if (p.get("icon") or "").strip()]
    ck("Biểu tượng gói không bị mất", len(co_icon) >= 4,
       f"chỉ {len(co_icon)} gói còn biểu tượng — kiểm tra CHARSET utf8mb4")

    print("\n=== 6. TÀI KHOẢN & CHỮ KÝ BẢN QUYỀN ===")
    ten = f"kt_{int(time.time())}"
    r = lic.create_account(ten, "matkhau123", "Tài Khoản Kiểm Thử",
                           plan="trial3", operator="self_test")
    ck("Tạo được tài khoản", r.get("ok"), r.get("message"))
    u = lic.get_user(ten)
    ck("Đọc lại được tài khoản", u is not None)
    ck("Chữ ký HMAC hợp lệ sau khi qua MySQL", lic.verify_user_signature(u))
    ck("Tên hiển thị tiếng Việt không bị lỗi",
       u and u.get("display_name") == "Tài Khoản Kiểm Thử", u.get("display_name") if u else "")
    ck("Còn hạn sử dụng", u and not u["is_expired"], u.get("expires_at") if u else "")

    a = lic.authenticate(ten, "matkhau123", check_device=False)
    ck("Đăng nhập đúng mật khẩu", a.get("ok"), a.get("message"))
    ck("Sai mật khẩu bị từ chối",
       not lic.authenticate(ten, "sai-bet", check_device=False).get("ok"))

    print("\n=== 7. LUẬT 1 TÀI KHOẢN = 1 MÁY ===")
    ss.init_schema()
    ss.revoke_all(ten, "ADMIN")
    s1 = ss.open_session(ten, machine_label="MAY-A", ip="1.1.1.1")
    ck("Máy A mở được phiên", s1.get("ok"), s1)
    ck("Máy A điểm danh 200", ss.touch(s1["token"]).get("ok"))

    s2 = ss.open_session(ten, machine_label="MAY-B", ip="2.2.2.2")
    ck("Máy B bị chặn", not s2.get("ok") and s2.get("reason") == "IN_USE", s2)
    h = s2.get("holder") or {}
    ck("Báo đúng tên máy đang giữ phiên", h.get("machine") == "MAY-A", h)
    ck("Có đủ 4 khoá cho hộp thoại hỏi người dùng",
       {"machine", "ip", "idle_sec", "since"} <= set(h.keys()), list(h.keys()))

    # CHẾ ĐỘ NGHIÊM NGẶT (chốt 01/08/2026): tham số `force` bị BỎ QUA có ý.
    # Trước đây phần này còn kiểm theo luật cũ ("ép là vào được") nên báo hỏng
    # oan mỗi lần chạy — đã sửa cho khớp luật đang dùng.
    s3 = ss.open_session(ten, machine_label="MAY-B", ip="2.2.2.2", force=True)
    ck("Ép force=True VẪN bị từ chối", not s3.get("ok"), s3)
    ck("Vẫn nêu đúng lý do IN_USE", s3.get("reason") == "IN_USE", s3)
    t1 = ss.touch(s1["token"])
    ck("Máy A KHÔNG bị đẩy ra, chạy tiếp bình thường", t1.get("ok"), t1)

    # Máy A thoát đúng cách -> máy B mới vào được
    ss.close_session(s1["token"])
    s4 = ss.open_session(ten, machine_label="MAY-B", ip="2.2.2.2")
    ck("Máy A thoát rồi thì máy B vào được", s4.get("ok"), s4)
    ck("Máy B chạy bình thường", ss.touch(s4["token"]).get("ok"))
    ck("Mã phiên cũ của máy A hết hiệu lực", not ss.touch(s1["token"]).get("ok"))

    print("\n=== 8. LỊCH SỬ & BÁO CÁO ===")
    ls = lic.get_history(ten, limit=10)
    ck("Ghi được lịch sử cấp phép", len(ls) >= 1, f"{len(ls)} dòng")
    ck("Thống kê phiên chạy được", "online" in ss.stats(), ss.stats())
    ck("Báo cáo dùng chung chạy được",
       isinstance(ss.sharing_report(hours=24, min_machines=1), list))

    print("\n=== 9. DỌN DẸP ===")
    ss.revoke_all(ten, "ADMIN")
    xoa = lic.delete_account(ten, operator="self_test")
    ck("Xoá được tài khoản kiểm thử", xoa.get("ok"), xoa.get("message"))
    ck("Tài khoản đã biến mất", lic.get_user(ten) is None)

    print("\n" + "=" * 66)
    print(f"  KẾT QUẢ: {DAT} ĐẠT / {HONG} HỎNG"
          + ("   (chế độ giả lập)" if GIA_LAP else "   (MySQL thật)"))
    print("=" * 66)
    return 0 if HONG == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
