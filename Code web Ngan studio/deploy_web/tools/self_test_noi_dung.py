#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
self_test_noi_dung.py — CHAY THU PHAN NOI DUNG & PHAP LY
========================================================

Kiem tra ba viec, khong can may chu that:

  1. Trang cong khai (/gioi-thieu, /dieu-khoan) dung duoc, hien du cac muc
     cai dat · ho tro ky thuat · ban hang · bang gia · dieu khoan phap ly.
  2. Trang quan tri 📢 Nội Dung: sua noi dung -> luu -> doc lai dung y.
  3. API /api/site/content tra du noi dung + bang gia cho phan mem may khach.

CACH CHAY:
     python tools/self_test_noi_dung.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
os.environ.setdefault("NGAN_DATA_DIR", tempfile.mkdtemp(prefix="ngan_test_"))
for p in (str(BASE), str(BASE / "core")):
    if p not in sys.path:
        sys.path.insert(0, p)

import app as web                                        # noqa: E402
import license_manager as lic                            # noqa: E402

SO_LOI = 0


def kiem(ten: str, dieu_kien: bool, ghi_chu: str = "") -> None:
    global SO_LOI
    if dieu_kien:
        print(f"  ✔ {ten}")
    else:
        SO_LOI += 1
        print(f"  ✘ {ten}" + (f"  → {ghi_chu}" if ghi_chu else ""))


def main() -> int:
    lic.init_license_schema()
    lic.reset_branding()
    lic.reset_plans()
    web.app.config["TESTING"] = True
    c = web.app.test_client()

    print("\n① TRANG CÔNG KHAI")
    r = c.get("/gioi-thieu")
    html = r.get_data(as_text=True)
    kiem("Mở được /gioi-thieu", r.status_code == 200, f"HTTP {r.status_code}")
    kiem("Ghi nhận HK Production", "HK Production" in html)
    kiem("Không còn dòng “phát triển bởi Hoàng Chí”",
         "phát triển bởi: Hoàng Chí" not in html)
    kiem("Có mục hướng dẫn cài đặt", "CÀI ĐẶT" in html.upper())
    kiem("Có yêu cầu cấu hình máy", "Windows 10" in html)
    kiem("Có mục hỗ trợ kỹ thuật", "HỖ TRỢ KỸ THUẬT" in html.upper())
    kiem("Có mục bán hàng", "BÁN HÀNG" in html.upper())
    kiem("Có bảng giá", "Bảng giá" in html or "BẢNG GIÁ" in html.upper())
    kiem("Có điều khoản pháp lý ở cuối", "TRÁCH NHIỆM" in html.upper())
    kiem("Nêu luật Việt Nam", "Luật An ninh mạng" in html)
    kiem("Nêu luật quốc tế", "Berne" in html and "GDPR" in html)

    r = c.get("/dieu-khoan")
    html2 = r.get_data(as_text=True)
    kiem("Mở được /dieu-khoan", r.status_code == 200, f"HTTP {r.status_code}")
    kiem("Có nội dung ô cam kết bắt buộc",
         "CHỊU" in html2.upper() and "TRÁCH NHIỆM" in html2.upper())

    print("\n② API CHO PHẦN MỀM MÁY KHÁCH")
    r = c.get("/api/site/content")
    d = r.get_json() or {}
    kiem("API trả về ok", bool(d.get("ok")), str(d)[:120])
    b = d.get("branding") or {}
    kiem("Có nội dung giới thiệu", bool(b.get("intro_title")))
    kiem("Có hướng dẫn cài đặt", bool(b.get("install_guide")))
    kiem("Có thông tin hỗ trợ", bool(b.get("support_channels")))
    kiem("Có chính sách bán hàng", bool(b.get("sales_info")))
    kiem("Có điều khoản pháp lý", len(b.get("legal_terms") or "") > 2000)
    kiem("Có nội dung ô cam kết", bool(b.get("consent_text")))
    kiem("Có mã phiên bản điều khoản", bool(d.get("legal_version")))
    kiem("Có bảng giá", len(d.get("plans") or []) > 0)

    print("\n③ SỬA NỘI DUNG TRÊN TRANG QUẢN TRỊ")
    lic.save_branding({
        "support_hotline": "0999.888.777",
        "sales_info": "Dòng một\nDòng hai",
        "features": "Tính năng A\n\nTính năng B\n",
    })
    b2 = lic.get_branding()
    kiem("Lưu được ô một dòng", b2["support_hotline"] == "0999.888.777")
    kiem("Giữ nguyên xuống dòng ở ô nhiều dòng",
         b2["sales_info"] == "Dòng một\nDòng hai")
    kiem("Ô danh sách tách đúng theo dòng",
         b2["features"] == ["Tính năng A", "Tính năng B"],
         str(b2["features"]))
    kiem("Không làm mất các mục khác", bool(b2.get("legal_terms")))

    v1 = lic.legal_version()
    lic.save_branding({"legal_terms": (b2.get("legal_terms") or "") + " (v2)"})
    kiem("Sửa điều khoản thì mã phiên bản đổi", lic.legal_version() != v1)

    nhom = lic.branding_groups()
    ma_nhom = [g["id"] for g in nhom]
    kiem("Trang quản trị đủ 6 nhóm nội dung",
         all(x in ma_nhom for x in
             ("cty", "gioithieu", "caidat", "hotro", "banhang", "phaply")),
         str(ma_nhom))
    tat_ca_khoa = {f["key"] for g in nhom for f in g["fields"]}
    thieu = set(lic.get_branding()) - tat_ca_khoa
    kiem("Không trường nào bị bỏ sót khỏi form", not thieu, str(thieu))

    print("\n③b CHẶN NỘI DUNG QUÁ DÀI (chống MySQL cắt cụt âm thầm)")
    truoc = lic.get_branding()["legal_terms"]
    qua_dai = lic.save_branding({"legal_terms": "X" * 70_000})
    kiem("Từ chối lưu khi vượt 60.000 byte", not qua_dai.get("ok"),
         str(qua_dai)[:100])
    kiem("Báo rõ là chưa lưu gì cả", "Chưa lưu" in qua_dai.get("message", ""))
    kiem("Nội dung cũ không bị hỏng",
         lic.get_branding()["legal_terms"] == truoc)
    vua_du = lic.save_branding({"support_note": "Y" * 500})
    kiem("Nội dung dài vừa phải vẫn lưu bình thường", vua_du.get("ok"))

    print("\n③c CỘT app_config.value ĐÃ NỚI RỘNG")
    from pathlib import Path as _P
    sql = (_P(BASE) / "core" / "schema_mysql.sql").read_text("utf-8")
    kiem("schema_mysql.sql dùng MEDIUMTEXT", "`value`      MEDIUMTEXT" in sql)
    kiem("Không còn dùng TEXT cho app_config",
         "`value`      TEXT" not in sql)
    import mysql_compat
    kiem("Có bước tự nới rộng cột cho bản đã cài trước",
         hasattr(mysql_compat, "_nang_cap_cot"))
    kiem("Khai báo đúng cột cần nới",
         ("app_config", "value", "MEDIUMTEXT", ("text",))
         in mysql_compat._CAN_NOI_RONG)

    lic.reset_branding()

    print("\n④ BẢN GIỚI THIỆU DẠNG VĂN BẢN")
    vb = lic.branding_text()
    kiem("Có phần cài đặt", "CÀI ĐẶT" in vb.upper())
    kiem("Có phần hỗ trợ", "HỖ TRỢ" in vb.upper())
    kiem("Có phần bán hàng", "BÁN HÀNG" in vb.upper())
    kiem("Điều khoản nằm ở cuối", vb.strip().endswith("Luật Giao dịch điện tử "
                                                      "năm 2023."))

    print()
    if SO_LOI:
        print(f"✘ CÓ {SO_LOI} MỤC CHƯA ĐẠT.")
        return 1
    print("✔ TẤT CẢ CÁC MỤC ĐỀU ĐẠT.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
