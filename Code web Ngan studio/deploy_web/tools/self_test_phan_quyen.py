#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/self_test_phan_quyen.py — KIỂM THỬ VAI "QUẢN LÝ" & PHÂN CÔNG CHỨC NĂNG
============================================================================

Chốt ngày 02/08/2026. Trang quản trị web trước đây chỉ có admin vào được;
muốn nhờ người khác bán hàng thì phải đưa tài khoản admin — người đó xem được
cả doanh thu, sửa được bảng giá, xoá được tài khoản. Quá rộng.

Nay thêm vai `manager` (Quản lý):
    · Tự nó KHÔNG có quyền gì — admin bật từng chức năng ở trang 🔑 Phân Quyền.
    · CHỈ thấy khách do chính mình tạo (kiểu đại lý).
    · Không bao giờ đụng được admin hay người quản lý khác.

    python3 deploy_web/tools/self_test_phan_quyen.py

Chạy trên CSDL tạm, không đụng dữ liệu thật.
"""

import os
import pathlib
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="ngan_phanquyen_")
os.environ["NGAN_DATA_DIR"] = TMP

APP = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, APP)
sys.path.insert(0, APP + "/core")
os.chdir(APP)

import license_manager as lic          # noqa: E402
import sessions as ss                  # noqa: E402
import app as webapp                   # noqa: E402

DAT = 0
HONG = 0

ADMIN, ADMIN_PW = "sep", "MatKhau#Sep1"
QL_A, QL_PW = "quanly_a", "MatKhau#QlA1"
QL_B, QL_PW_B = "quanly_b", "MatKhau#QlB1"


def kiem(dk: bool, mo_ta: str, chi_tiet: str = "") -> None:
    global DAT, HONG
    if dk:
        DAT += 1
        print(f"  [ĐẠT ] {mo_ta}")
    else:
        HONG += 1
        print(f"  [HỎNG] {mo_ta}" + (f"  → {chi_tiet}" if chi_tiet else ""))


def dang_nhap(c, ten, mk):
    return c.post("/login", data={"username": ten, "password": mk},
                  follow_redirects=False)


def main() -> int:
    print("\n" + "=" * 70)
    print("  KIỂM THỬ: PHÂN QUYỀN CHO NGƯỜI ĐƯỢC GIAO QUẢN LÝ")
    print("=" * 70)
    print(f"  CSDL tạm: {TMP}\n")

    lic.init_license_schema()
    ss.init_schema()

    lic.bootstrap_admin(ADMIN, ADMIN_PW, "Ông chủ")
    lic.create_account(QL_A, QL_PW, "Quản lý A", plan="year1",
                       operator=ADMIN, created_by=ADMIN)
    lic.create_account(QL_B, QL_PW_B, "Quản lý B", plan="year1",
                       operator=ADMIN, created_by=ADMIN)

    webapp.app.config["TESTING"] = True

    # ── 1. Khách hàng thường không vào được trang quản trị ───────────────────
    print("--- 1. Khách hàng thường thử vào trang quản trị ---")
    lic.create_account("khach_thuong", "MatKhau#K1", "Khách", plan="month1",
                       operator=ADMIN, created_by=ADMIN)
    with webapp.app.test_client() as c:
        dang_nhap(c, "khach_thuong", "MatKhau#K1")
        r = c.get("/accounts", follow_redirects=False)
        kiem(r.status_code == 302 and "/login" in r.headers.get("Location", ""),
             "Khách hàng bị đẩy về màn đăng nhập", f"mã {r.status_code}")

    # ── 2. Nâng lên vai Quản lý ──────────────────────────────────────────────
    print("--- 2. Admin giao quyền quản lý ---")
    with webapp.app.test_client() as c:
        dang_nhap(c, ADMIN, ADMIN_PW)
        r = c.get("/phan-quyen")
        kiem(r.status_code == 200, "Admin mở được trang 🔑 Phân Quyền")

        c.post("/phan-quyen", data={"act": "set_role", "username": QL_A,
                                    "role": "manager"})
        u = lic.get_user(QL_A)
        kiem(u["is_manager"], "Đã nâng được lên vai Quản lý")
        kiem(bool(u["perms"]), "Có sẵn bộ chức năng bán hàng thường ngày")
        kiem("plans_edit" not in u["perms"], "KHÔNG tự có quyền sửa bảng giá")

        # Giao đúng 3 việc
        c.post("/phan-quyen", data={"act": "set_perms", "username": QL_A,
                                    "perms": ["acc_view", "acc_create", "acc_extend"]})
        u = lic.get_user(QL_A)
        kiem(sorted(u["perms"]) == ["acc_create", "acc_extend", "acc_view"],
             "Giao đúng 3 chức năng đã tích", str(u["perms"]))

        c.post("/phan-quyen", data={"act": "set_role", "username": QL_B,
                                    "role": "manager"})

    # ── 3. Người quản lý vào trang quản trị ──────────────────────────────────
    print("--- 3. Người quản lý đăng nhập ---")
    with webapp.app.test_client() as c:
        r = dang_nhap(c, QL_A, QL_PW)
        kiem(r.status_code == 302 and "/login" not in r.headers.get("Location", ""),
             "Người quản lý đăng nhập được", r.headers.get("Location", ""))

        kiem(c.get("/accounts").status_code == 200, "Mở được thẻ 👥 Tài Khoản")
        kiem(c.get("/accounts/create").status_code == 200, "Mở được thẻ ➕ Tạo Tài Khoản")

        # Việc CHƯA được giao -> bị chặn, đá về Tổng quan
        for duong_dan, ten in (("/history", "Lịch sử · doanh thu"),
                               ("/plans", "Bảng giá"),
                               ("/branding", "Nội dung giới thiệu"),
                               ("/security", "Bảo mật"),
                               ("/sessions", "Phiên đang chạy")):
            r = c.get(duong_dan, follow_redirects=False)
            kiem(r.status_code == 302, f"Bị chặn ở {ten} (chưa được giao)",
                 f"mã {r.status_code}")

        # Trang chỉ dành cho admin
        r = c.get("/phan-quyen", follow_redirects=False)
        kiem(r.status_code == 302, "KHÔNG mở được trang 🔑 Phân Quyền")

        # Menu bên trái chỉ hiện thẻ được giao
        html = c.get("/").get_data(as_text=True)
        kiem("Bảng Giá" not in html, "Menu không hiện thẻ Bảng Giá")
        kiem("Phân Quyền" not in html, "Menu không hiện thẻ Phân Quyền")
        kiem("Tài Khoản" in html, "Menu vẫn hiện thẻ Tài Khoản")

        # ── 4. Tạo khách -> tự gắn tên người phụ trách ───────────────────────
        print("--- 4. Phạm vi: chỉ thấy khách do chính mình tạo ---")
        c.post("/accounts/create", data={
            "username": "khach_cua_a", "password": "MatKhau#A1",
            "display_name": "Khách của A", "plan": "month1"})
        k = lic.get_user("khach_cua_a")
        kiem(k is not None, "Người quản lý tạo được khách")
        kiem(k and k["created_by"] == QL_A, "Khách được gắn đúng người phụ trách")

        html = c.get("/accounts").get_data(as_text=True)
        kiem("khach_cua_a" in html, "Thấy khách của chính mình")
        kiem("khach_thuong" not in html, "KHÔNG thấy khách của admin")
        kiem(QL_B not in html, "KHÔNG thấy người quản lý khác")

        # ── 5. Không đụng được tài khoản ngoài phạm vi ───────────────────────
        print("--- 5. Chặn đụng vào tài khoản ngoài phạm vi ---")
        c.post("/accounts/action", data={"act": "extend_days",
                                         "username": "khach_thuong", "days": "30"})
        kiem(lic.get_user("khach_thuong")["days_left"] <= 31,
             "Không gia hạn được khách của admin")

        c.post("/accounts/action", data={"act": "toggle",
                                         "username": ADMIN, "active": "0"})
        kiem(lic.get_user(ADMIN)["is_active"], "Không khoá được tài khoản admin")

        c.post("/accounts/action", data={"act": "delete", "username": QL_B})
        kiem(lic.get_user(QL_B) is not None, "Không xoá được người quản lý khác")

        # ── 6. Gửi thẳng biểu mẫu cho việc chưa được giao ────────────────────
        print("--- 6. Gửi thẳng biểu mẫu (bỏ qua giao diện) ---")
        c.post("/accounts/action", data={"act": "delete", "username": "khach_cua_a"})
        kiem(lic.get_user("khach_cua_a") is not None,
             "Không xoá được dù là khách của mình (chưa được giao quyền xoá)")

        c.post("/accounts/action", data={"act": "password",
                                         "username": "khach_cua_a",
                                         "new_password": "MatKhauMoi#1"})
        kiem(not lic.authenticate("khach_cua_a", "MatKhauMoi#1",
                                  check_device=False).get("ok"),
             "Không đổi được mật khẩu (chưa được giao quyền)")

        # Việc ĐÃ được giao thì làm được
        c.post("/accounts/action", data={"act": "extend_days",
                                         "username": "khach_cua_a", "days": "30"})
        kiem(lic.get_user("khach_cua_a")["days_left"] > 31,
             "Gia hạn được khách của mình (đã được giao quyền)")

        # Người quản lý không tự nâng mình lên admin
        c.post("/accounts/action", data={"act": "role", "username": "khach_cua_a",
                                         "role": "admin"})
        kiem(not lic.get_user("khach_cua_a")["is_admin"],
             "Không tự phong quản trị cho ai được")

    # ── 7. Thu hồi quyền có hiệu lực ngay ────────────────────────────────────
    print("--- 7. Thu hồi quyền giữa chừng ---")
    with webapp.app.test_client() as c:
        dang_nhap(c, QL_A, QL_PW)
        kiem(c.get("/accounts").status_code == 200, "Đang vào được thẻ Tài Khoản")

        lic.set_perms(QL_A, [], operator=ADMIN)          # admin thu hồi sạch
        r = c.get("/accounts", follow_redirects=False)
        kiem(r.status_code == 302,
             "Thu hồi chức năng -> chặn NGAY, không đợi đăng xuất")

        lic.set_role(QL_A, "user", operator=ADMIN)       # hạ xuống khách hàng
        r = c.get("/", follow_redirects=False)
        kiem(r.status_code == 302 and "/login" in r.headers.get("Location", ""),
             "Hạ xuống khách hàng -> bị đẩy khỏi trang quản trị")

    # ── 8. Khách do người quản lý tạo vẫn còn sau khi thu hồi ────────────────
    kiem(lic.get_user("khach_cua_a") is not None,
         "Thu hồi vai trò KHÔNG làm mất khách đã tạo")
    kiem(len(lic.list_users(owner=ADMIN)) >= 2,
         "Admin vẫn thấy toàn bộ tài khoản mình tạo")
    kiem(len(lic.list_users()) > len(lic.list_users(owner=QL_A)),
         "Admin thấy nhiều hơn người quản lý")

    print("\n" + "=" * 70)
    print(f"  ĐẠT : {DAT}          HỎNG: {HONG}")
    print("=" * 70 + "\n")
    return 0 if HONG == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
