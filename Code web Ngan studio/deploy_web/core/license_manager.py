#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
license_manager.py — QUAN LY BAN QUYEN / GIA HAN TAI KHOAN
==========================================================
Module trung tam xu ly:
  - Phan quyen: admin / user
  - Goi ban quyen: TRIAL (3 ngay) / MONTHLY (30 ngay) / LIFETIME
  - Kiem tra han su dung truoc khi cho phep dung phan mem
  - Ghi lich su thanh toan / gia han

Thiet ke DONG BO (sqlite3) de GUI (PyQt6) dung truc tiep khong can asyncio.
Dung chung file DB voi database.py: data/ngan_video.db
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# ──────────────────────────────────────────────────────────────────────────────
# CAU HINH
# ──────────────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent

# ──────────────────────────────────────────────────────────────────────────────
# DUONG DAN CSDL — LAY TU paths.py
# Khong dung Path(__file__).parent nua: khi dong goi --onefile duong dan do
# tro vao thu muc TAM (sys._MEIPASS) -> CSDL bi xoa moi lan tat app.
# paths.py bao dam ghi vao %LOCALAPPDATA%/NganStudio khi chay tu .exe.
# ──────────────────────────────────────────────────────────────────────────────
try:
    import paths as _paths
    _paths.migrate_legacy_data()          # chuyen CSDL ban cu sang vi tri moi
    DB_PATH = _paths.db_path()
except Exception:                          # du phong: giu hanh vi cu
    DB_PATH = BASE_DIR / "data" / "ngan_video.db"
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

SALT = b"ngan_video_platform_v3"  # PHAI trung voi database.py

ROLE_ADMIN = "admin"
ROLE_USER = "user"

# ══════════════════════════════════════════════════════════════════════════════
# VAI "QUAN LY" — NGUOI DUOC ADMIN PHAN CONG (bo sung 02/08/2026)
# ══════════════════════════════════════════════════════════════════════════════
#
# VI SAO CAN:
#     Truoc day chi co 2 vai: admin (thay moi thu) va user (khach). Muon nho
#     nguoi khac ban hang ho thi phai dua tai khoan admin — nguoi do xem duoc
#     ca doanh thu, sua duoc bang gia, xoa duoc tai khoan. Qua rong.
#
# CACH LAM:
#     Them vai `manager`. Vai nay TU NO KHONG CO QUYEN GI. Admin bat tung
#     chuc nang cho tung nguoi (cot `perms` — danh sach ma quyen, ngan cach
#     bang dau phay). Nho vay hai nguoi cung vai `manager` van co the duoc
#     giao viec khac nhau.
#
# PHAM VI NHIN THAY (chot voi chu he thong):
#     Nguoi quan ly CHI thay tai khoan DO CHINH HO TAO (cot `created_by`).
#     Kieu dai ly: khach cua ai nguoi nay giu, khong dam vao khach cua nguoi
#     khac. Admin van thay toan bo.
ROLE_MANAGER = "manager"

ROLE_NAMES = {
    ROLE_ADMIN: "Quản trị",
    ROLE_MANAGER: "Quản lý",
    ROLE_USER: "Khách hàng",
}

# Ma quyen -> (nhan hien thi, giai thich ngan)
PERMISSIONS: Dict[str, tuple] = {
    "acc_view":     ("Xem tài khoản", "Mở thẻ 👥 Tài Khoản (chỉ khách do mình tạo)"),
    "acc_create":   ("Tạo tài khoản", "Tạo khách mới kèm gói bản quyền"),
    "acc_extend":   ("Gia hạn · cộng ngày", "Gia hạn theo gói hoặc cộng thêm số ngày"),
    "acc_password": ("Đổi mật khẩu khách", "Đặt lại mật khẩu khi khách quên"),
    "acc_lock":     ("Khoá · mở khoá", "Tạm khoá tài khoản khách"),
    "acc_delete":   ("Xoá tài khoản", "Xoá vĩnh viễn — cân nhắc trước khi giao"),
    "session_view": ("Xem phiên đang chạy", "Biết khách nào đang mở phần mềm"),
    "session_kick": ("Ngắt phiên (đá máy)", "Giải phóng suất khi khách treo máy"),
    "history_view": ("Lịch sử · doanh thu", "Xem tiền — cân nhắc khi giao cho người làm thuê"),
    "plans_edit":   ("Sửa bảng giá", "Đổi số ngày & giá tiền các gói"),
    "content_edit": ("Sửa nội dung giới thiệu", "Đổi nội dung trang giới thiệu & điều khoản"),
    "security":     ("Bảo mật · mã kích hoạt", "Sinh mã kích hoạt offline"),
}

# Bo quyen goi y khi moi bat vai quan ly (viec ban hang thuong ngay).
PERMS_MAC_DINH = ("acc_view", "acc_create", "acc_extend", "acc_password",
                  "acc_lock", "session_view", "session_kick")

# ──────────────────────────────────────────────────────────────────────────────
# 5 GOI BAN QUYEN — SO NGAY & GIA TIEN CHINH SUA DUOC TRONG TRANG QUAN TRI
# Gia tri mac dinh o day chi dung cho lan chay dau tien; sau do doc tu bang
# `plans` trong CSDL (admin sua bang tab "Bảng Giá" → luu vao DB).
# ──────────────────────────────────────────────────────────────────────────────

DEFAULT_PLANS: Dict[str, Dict[str, Any]] = {
    "trial3": {
        "code": "trial3", "order": 1,
        "name": "Gói 03 Ngày (Dùng Thử)",
        "days": 3, "price": 0,
        "color": "#22c55e", "icon": "🎁",
        "desc": "Trải nghiệm đầy đủ tính năng trong 03 ngày.",
    },
    "month1": {
        "code": "month1", "order": 2,
        "name": "Gói 01 Tháng",
        "days": 30, "price": 199000,
        "color": "#f59e0b", "icon": "💳",
        "desc": "Bản quyền sử dụng đầy đủ trong 01 tháng.",
    },
    "month3": {
        "code": "month3", "order": 3,
        "name": "Gói 03 Tháng",
        "days": 90, "price": 499000,
        "color": "#0ea5e9", "icon": "📅",
        "desc": "Tiết kiệm 16% so với mua lẻ từng tháng.",
    },
    "month6": {
        "code": "month6", "order": 4,
        "name": "Gói 06 Tháng",
        "days": 180, "price": 999000,
        "color": "#6366f1", "icon": "⚡",
        "desc": "Tiết kiệm 17% chi phí sản xuất video dài hạn.",
    },
    "year1": {
        "code": "year1", "order": 5,
        "name": "Gói 01 Năm",
        "days": 365, "price": 1999000,
        "color": "#8b5cf6", "icon": "🏆",
        "desc": "Tiết kiệm gần 20% — lựa chọn phổ biến nhất cho xưởng video.",
    },
    "lifetime": {
        "code": "lifetime", "order": 6,
        "name": "Gói Vĩnh Viễn",
        "days": 36500, "price": 5999000,
        "color": "#e11d48", "icon": "♾️",
        "desc": "Sử dụng trọn đời, cập nhật miễn phí không giới hạn thời gian.",
    },
}

# Ma goi cu (phien ban truoc) -> ma goi moi, de du lieu cu khong bi vo
LEGACY_PLAN_MAP = {"month30": "month1", "trial": "trial3", "monthly": "month1"}

# PLANS duoc nap lai tu CSDL moi khi goi reload_plans()
PLANS: Dict[str, Dict[str, Any]] = {k: dict(v) for k, v in DEFAULT_PLANS.items()}

DEFAULT_PLAN = "trial3"
DATE_FMT = "%Y-%m-%d %H:%M:%S"

# ──────────────────────────────────────────────────────────────────────────────
# DIEU KHOAN SU DUNG & TRACH NHIEM PHAP LY
# ──────────────────────────────────────────────────────────────────────────────
# Ban goc de admin sua lai tren trang Quan tri. Noi dung nay hien o CUOI phan
# gioi thieu (ca tren web lan trong phan mem) va gan voi o cam ket bat buoc
# tai man hinh dang nhap.

LEGAL_TERMS_VN_EN: str = (
    "Phần mềm NGÂN STUDIO là công cụ kỹ thuật hỗ trợ sản xuất nội dung, do CÔNG TY "
    "TRUYỀN THÔNG HK PRODUCTION phát hành. Nhà phát hành cung cấp công cụ; người dùng "
    "là người quyết định và chịu trách nhiệm về nội dung tạo ra bằng công cụ đó.\n"
    "\n"
    "ĐIỀU 1 — TƯ CÁCH VÀ PHẠM VI\n"
    "1.1. Người dùng xác nhận đủ 18 tuổi trở lên, có đầy đủ năng lực hành vi dân sự "
    "theo Bộ luật Dân sự năm 2015, và sử dụng phần mềm cho mục đích hợp pháp.\n"
    "1.2. Bản quyền được cấp theo hình thức cho phép sử dụng (license), không phải "
    "chuyển nhượng quyền sở hữu. Nghiêm cấm sao chép, bẻ khoá, dịch ngược, cho thuê "
    "lại hoặc phân phối phần mềm dưới mọi hình thức.\n"
    "1.3. Mỗi tài khoản chỉ được sử dụng trên một máy tại một thời điểm. Người dùng "
    "tự bảo mật tài khoản và chịu trách nhiệm với mọi hoạt động phát sinh từ tài "
    "khoản của mình.\n"
    "\n"
    "ĐIỀU 2 — TRÁCH NHIỆM VỀ NỘI DUNG THEO PHÁP LUẬT VIỆT NAM\n"
    "2.1. NGƯỜI DÙNG TỰ CHỊU HOÀN TOÀN TRÁCH NHIỆM TRƯỚC PHÁP LUẬT VIỆT NAM đối với "
    "toàn bộ nội dung, hình ảnh, âm thanh, video, kịch bản, tiêu đề, mô tả và dữ liệu "
    "do mình tạo lập, chỉnh sửa, lưu trữ, chia sẻ hoặc phát hành bằng phần mềm này, "
    "bao gồm cả nội dung do trí tuệ nhân tạo sinh ra theo yêu cầu của người dùng.\n"
    "2.2. Người dùng cam kết tuân thủ, không giới hạn ở: Luật An ninh mạng năm 2018; "
    "Luật Công nghệ thông tin năm 2006; Luật Sở hữu trí tuệ (sửa đổi, bổ sung năm "
    "2022); Luật Báo chí năm 2016; Luật Quảng cáo; Luật Trẻ em năm 2016; Luật Bảo vệ "
    "quyền lợi người tiêu dùng; Nghị định 147/2024/NĐ-CP về quản lý, cung cấp, sử dụng "
    "dịch vụ Internet và thông tin trên mạng; Nghị định 15/2020/NĐ-CP (sửa đổi bởi "
    "Nghị định 14/2022/NĐ-CP) về xử phạt vi phạm hành chính trong lĩnh vực bưu chính, "
    "viễn thông, công nghệ thông tin; Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá "
    "nhân; và Bộ luật Hình sự năm 2015 (sửa đổi, bổ sung năm 2017).\n"
    "2.3. NGHIÊM CẤM dùng phần mềm để tạo hoặc phát tán: nội dung chống Nhà nước Cộng "
    "hoà xã hội chủ nghĩa Việt Nam; xuyên tạc lịch sử, phủ nhận thành tựu cách mạng; "
    "kích động bạo lực, chiến tranh, thù hằn dân tộc, tôn giáo, vùng miền; thông tin "
    "sai sự thật gây hoang mang dư luận; vu khống, xúc phạm danh dự, nhân phẩm, uy tín "
    "của tổ chức, cá nhân; nội dung đồi trụy, khiêu dâm; nội dung xâm hại trẻ em dưới "
    "mọi hình thức; nội dung đánh bạc, ma tuý, vũ khí, hàng cấm; lừa đảo, chiếm đoạt "
    "tài sản; và các hành vi bị cấm khác theo quy định pháp luật.\n"
    "2.4. Người dùng KHÔNG được sử dụng phần mềm để tạo hình ảnh, giọng nói, khuôn mặt "
    "mô phỏng (deepfake) của người khác khi chưa có sự đồng ý bằng văn bản của người "
    "đó, hoặc nhằm mục đích mạo danh, lừa dối, bôi nhọ.\n"
    "2.5. Người dùng có nghĩa vụ gắn nhãn, chú thích hoặc công bố rõ ràng phần nội "
    "dung do trí tuệ nhân tạo tạo ra khi pháp luật hoặc nền tảng phân phối yêu cầu.\n"
    "\n"
    "ĐIỀU 3 — TUÂN THỦ PHÁP LUẬT QUỐC TẾ VÀ QUY ĐỊNH NỀN TẢNG\n"
    "3.1. Khi phát hành nội dung ra ngoài lãnh thổ Việt Nam, người dùng tự chịu trách "
    "nhiệm tuân thủ pháp luật của quốc gia và vùng lãnh thổ nơi nội dung được phân "
    "phối hoặc tiếp cận.\n"
    "3.2. Người dùng cam kết tôn trọng quyền tác giả và quyền liên quan theo Công ước "
    "Berne về bảo hộ tác phẩm văn học, nghệ thuật; Hiệp định TRIPS; Đạo luật Bản quyền "
    "Thiên niên kỷ Số (DMCA) của Hoa Kỳ; Chỉ thị (EU) 2019/790 về bản quyền trong thị "
    "trường số. Việc tải, cắt ghép, tái sử dụng video, hình ảnh, âm nhạc của bên thứ "
    "ba phải có quyền hợp pháp hoặc thuộc phạm vi sử dụng hợp lý.\n"
    "3.3. Khi xử lý dữ liệu cá nhân của người ở nước ngoài, người dùng có trách nhiệm "
    "tuân thủ Quy định chung về bảo vệ dữ liệu của Liên minh châu Âu (GDPR — Quy định "
    "(EU) 2016/679), Đạo luật Quyền riêng tư người tiêu dùng California (CCPA/CPRA) và "
    "các quy định tương đương.\n"
    "3.4. Người dùng có trách nhiệm tuân thủ nghĩa vụ minh bạch đối với nội dung do AI "
    "tạo ra theo Đạo luật Trí tuệ nhân tạo của Liên minh châu Âu (Quy định (EU) "
    "2024/1689) khi nội dung hướng tới người dùng trong khu vực này.\n"
    "3.5. Người dùng phải tuân thủ điều khoản dịch vụ và chính sách cộng đồng của các "
    "nền tảng phân phối (YouTube, TikTok, Facebook, Instagram và tương đương), bao gồm "
    "quy định về nội dung tổng hợp, nội dung trùng lặp và nội dung do AI tạo ra.\n"
    "3.6. Người dùng không sử dụng phần mềm tại các quốc gia, vùng lãnh thổ hoặc cho "
    "các đối tượng đang chịu lệnh cấm vận, trừng phạt quốc tế.\n"
    "\n"
    "ĐIỀU 4 — GIỚI HẠN TRÁCH NHIỆM CỦA NHÀ PHÁT HÀNH\n"
    "4.1. Phần mềm được cung cấp trên nguyên tắc “nguyên trạng” (as-is). Nhà phát hành "
    "không bảo đảm nội dung do trí tuệ nhân tạo sinh ra là chính xác, phù hợp thuần "
    "phong mỹ tục hay không trùng lặp với tác phẩm đã có.\n"
    "4.2. CÔNG TY TRUYỀN THÔNG HK PRODUCTION KHÔNG chịu trách nhiệm pháp lý, dân sự, "
    "hành chính hay hình sự đối với nội dung do người dùng tạo ra và phát hành; không "
    "chịu trách nhiệm về thiệt hại gián tiếp, mất doanh thu, mất dữ liệu, khoá kênh, "
    "gỡ nội dung hoặc khiếu nại bản quyền phát sinh từ việc người dùng sử dụng phần "
    "mềm.\n"
    "4.3. Tổng mức bồi thường tối đa của nhà phát hành trong mọi trường hợp không vượt "
    "quá số tiền bản quyền mà người dùng đã thanh toán trong 12 tháng liền kề.\n"
    "4.4. Người dùng cam kết bồi hoàn và giữ cho nhà phát hành vô can trước mọi khiếu "
    "nại, khởi kiện, xử phạt của bên thứ ba hoặc cơ quan nhà nước phát sinh từ nội "
    "dung của người dùng.\n"
    "4.5. Nhà phát hành có quyền tạm khoá hoặc chấm dứt tài khoản, không hoàn tiền, khi "
    "phát hiện hành vi vi phạm điều khoản này hoặc khi có yêu cầu bằng văn bản của cơ "
    "quan nhà nước có thẩm quyền, và có trách nhiệm phối hợp cung cấp thông tin theo "
    "quy định pháp luật.\n"
    "\n"
    "ĐIỀU 5 — DỮ LIỆU, KHOÁ API VÀ CHI PHÍ BÊN THỨ BA\n"
    "5.1. Phần mềm chỉ thu thập thông tin cần thiết cho việc xác thực bản quyền: tên "
    "đăng nhập, mã máy (HWID), tên máy, địa chỉ IP và thời điểm truy cập.\n"
    "5.2. Nội dung, kịch bản và video của người dùng được lưu trên máy của người dùng. "
    "Nhà phát hành không thu thập và không sử dụng nội dung đó.\n"
    "5.3. Người dùng tự đăng ký, tự thanh toán và tự chịu trách nhiệm với các dịch vụ "
    "bên thứ ba (dịch vụ AI, giọng đọc, lưu trữ đám mây, mạng xã hội) và phải tuân thủ "
    "điều khoản của các dịch vụ đó.\n"
    "\n"
    "ĐIỀU 6 — LUẬT ÁP DỤNG VÀ GIẢI QUYẾT TRANH CHẤP\n"
    "6.1. Điều khoản này được điều chỉnh và giải thích theo pháp luật nước Cộng hoà xã "
    "hội chủ nghĩa Việt Nam.\n"
    "6.2. Mọi tranh chấp trước hết được giải quyết bằng thương lượng, hoà giải. Nếu "
    "không đạt kết quả trong 30 ngày, tranh chấp được đưa ra Toà án nhân dân có thẩm "
    "quyền tại Việt Nam.\n"
    "6.3. Nếu một điều khoản bị tuyên vô hiệu, các điều khoản còn lại vẫn giữ nguyên "
    "hiệu lực.\n"
    "6.4. Nhà phát hành có quyền cập nhật điều khoản; bản mới có hiệu lực kể từ thời "
    "điểm được công bố trên trang chủ và trong phần mềm. Việc tiếp tục sử dụng phần "
    "mềm đồng nghĩa với việc chấp thuận bản cập nhật.\n"
    "\n"
    "XÁC NHẬN: Việc tích chọn ô cam kết tại màn hình đăng nhập và tiếp tục sử dụng "
    "phần mềm được xem là chữ ký điện tử thể hiện sự chấp thuận toàn bộ điều khoản "
    "trên, có giá trị pháp lý theo Luật Giao dịch điện tử năm 2023."
)

# ──────────────────────────────────────────────────────────────────────────────
# NOI DUNG GIOI THIEU / LIEN HE MUA HANG (admin sua duoc)
# ──────────────────────────────────────────────────────────────────────────────

DEFAULT_BRANDING: Dict[str, Any] = {
    "app_name": "NGÂN STUDIO",
    "app_slogan": "AUTO & AI PRODUCTION — XƯỞNG VIDEO AI TỰ ĐỘNG",

    # ── Chu so huu / don vi phat hanh ──────────────────────────────────────
    "company_name": "CÔNG TY TRUYỀN THÔNG HK PRODUCTION",
    "company_short": "HK PRODUCTION",
    "publisher_line": "Một sản phẩm của Công ty Truyền thông HK Production",
    "company_addr": "Đang cập nhật",
    "company_tax": "Đang cập nhật",
    "company_web": "https://plasformngan.site",

    # ── NOI DUNG TRANG CHU VIETSOFT AI (Storefront CMS) ───────────────────
    "store_hero_eyebrow": "NỀN TẢNG PHẦN MỀM AI CỦA NGƯỜI VIỆT",
    "store_hero_title": "Phần mềm AI chạy trên máy của bạn, bản quyền là của bạn.",
    "store_hero_desc": "Một tài khoản dùng cho mọi phần mềm. Kích hoạt bằng mã máy, không tính phí theo phút.",
    "store_stats_licenses": "1.284+",
    "store_stats_apps": "2",
    "store_stats_time": "5 phút",
    "store_stats_guarantee": "7 ngày",
    "store_author_name": "ThS. Hoàng Chí Ngụy",
    "store_author_title": "Tác Giả & Kiến Trúc Sư Trưởng AI",
    "store_author_desc": "Chuyên gia nghiên cứu và phát triển giải pháp Trí Tuệ Nhân Tạo. Cam kết mang đến cho người dùng Việt những công cụ năng suất chất lượng cao nhất.",

    # ── NOI DUNG THƯ KÝ AI (CMS) ──────────────────────────────────────────
    "thuky_hero_title": "Biến 1 Giờ Họp Thành Biên Bản Word Chuẩn Thể Thức Trong 5-10 Phút",
    "thuky_hero_desc": "Ghi âm trực tiếp từ micro và hệ thống Zoom/Teams. Tách người nói tự động, chuyển giọng thành văn bản và xuất file .docx chuẩn thể thức hành chính.",
    "thuky_diarization_acc": "98%",
    "thuky_word_templates": "4 Mẫu chuẩn",

    # ── NOI DUNG NGÂN STUDIO (CMS) ────────────────────────────────────────
    "ngan_hero_title": "XƯỞNG DỰNG VIDEO AI TỰ ĐỘNG — NHANH GẤP 20 LẦN LÀM TAY",
    "ngan_hero_desc": "NGÂN STUDIO là dây chuyền sản xuất video AI khép kín: chỉ cần một từ khoá hoặc một đường link, tự viết kịch bản, phân cảnh, lồng tiếng và xuất video 5 luồng song song.",
    "ngan_streams_count": "5 Luồng song song",
    "ngan_character_acc": "97% Nhân vật đồng nhất",

    # Giu ten khoa cu de cac man hinh doi khong bi vo — nay tro ve cong ty.
    "dev_name": "Công ty Truyền thông HK Production",
    "dev_email": "nguyhoangchi@gmail.com",
    "dev_phone": "0866.129.355",
    "dev_zalo": "0866.129.355",
    "bank_name": "BIDV",
    "bank_account": "6222555368",
    "bank_owner": "HOANG CHI NGUY",
    "bank_info": "BIDV · 6222555368 · HOANG CHI NGUY\nNội dung CK: <MÃ ĐƠN HÀNG HOẶC TÊN TÀI KHOẢN>",
    "intro_title": "XƯỞNG DỰNG VIDEO AI TỰ ĐỘNG — NHANH GẤP 20 LẦN LÀM TAY",

    "intro_short": (
        "NGÂN STUDIO là dây chuyền sản xuất video AI khép kín: chỉ cần một từ khoá "
        "hoặc một đường link, phần mềm tự viết kịch bản, phân cảnh như đạo diễn thật, "
        "sinh hình ảnh nhân vật đồng nhất, lồng tiếng AI, dựng video, làm ảnh bìa, "
        "hậu kỳ màu và xuất bản đa nền tảng — hoàn toàn tự động."
    ),
    "features": [
        "🎬 DỰNG VIDEO AI QUY MÔ LỚN — hàng chục video mỗi ngày, chạy 5 luồng song song, "
        "một máy thay cho cả ê-kíp sản xuất.",
        "⚡ TỐC ĐỘ VƯỢT TRỘI — từ từ khoá đến video hoàn chỉnh chỉ 8–15 phút, "
        "nhanh gấp 20 lần quy trình làm thủ công.",
        "✍️ AI VIẾT KỊCH BẢN CHUẨN ĐIỆN ẢNH — hook 3 giây, nhịp cảm xúc, "
        "phân cảnh đầy đủ, độ dài 1–5 phút tuỳ chọn.",
        "🎥 ĐẠO DIỄN AI 8 LỚP — Subject · Emotion · Optics · Motion · Lighting · Style · "
        "Audio · Continuity, sinh coverage như phim thật.",
        "👤 NHÂN VẬT ĐỒNG NHẤT 97% — Character Bible 14 ảnh reference, "
        "khoá khuôn mặt → trang phục → bối cảnh xuyên suốt cả series.",
        "🗣️ LỒNG TIẾNG AI 15 NGÔN NGỮ — giọng Neural tự nhiên, nam/nữ, "
        "khớp môi (lip-sync), phụ đề song ngữ.",
        "🖼️ THUMBNAIL AI TỐI ƯU CTR — sinh nhiều mẫu, A/B test, chấm điểm tỉ lệ click.",
        "✨ HẬU KỲ TỰ ĐỘNG — J/L-cut, color match + LUT điện ảnh, thiết kế âm thanh 3 lớp.",
        "🌐 TẢI VIDEO TỪ MỌI NGUỒN — Douyin, Bilibili, YouTube, TikTok, Xiaohongshu… "
        "kèm xoá logo & watermark, khử dấu vết AI.",
        "🚀 XUẤT BẢN ĐA NỀN TẢNG — YouTube, TikTok, Facebook, Instagram chỉ bằng một nút.",
        "🤖 ĐIỀU KHIỂN QUA BOT TELEGRAM — ra lệnh từ điện thoại ở bất cứ đâu, "
        "nhận video thành phẩm ngay trong chat.",
        "🛡️ BẢN QUYỀN GẮN THEO MÁY — mã hoá AES-256, chống sao chép, chống crack.",
    ],
    "buy_guide": (
        "CÁCH MUA TÀI KHOẢN:\n"
        "① Liên hệ Zalo / Điện thoại 0866.129.355 hoặc email nguyhoangchi@gmail.com.\n"
        "② Chọn gói phù hợp (03 ngày · 01 tháng · 03 tháng · 01 năm · vĩnh viễn).\n"
        "③ Chuyển khoản theo thông tin bên dưới, ghi rõ tên đăng nhập mong muốn.\n"
        "④ Nhận tài khoản + mật khẩu + mã bản quyền trong vòng 05 phút.\n"
        "⑤ Đăng nhập phần mềm và sử dụng ngay. Hỗ trợ cài đặt miễn phí qua Ultraview."
    ),
    "support_note": (
        "Hỗ trợ kỹ thuật 08:00–22:00 hàng ngày · Cập nhật phiên bản mới miễn phí "
        "trong suốt thời gian còn hạn sử dụng."
    ),

    # ── HUONG DAN CAI DAT ─────────────────────────────────────────────────
    "install_title": "HƯỚNG DẪN CÀI ĐẶT & KHỞI CHẠY",
    "install_guide": (
        "① Tải bộ cài từ trang chủ, giải nén ra một thư mục KHÔNG DẤU "
        "(ví dụ: D:\\NganStudio).\n"
        "② Tạm tắt phần mềm diệt vi-rút / Windows Defender trong lúc giải nén, "
        "sau đó thêm thư mục cài đặt vào danh sách loại trừ.\n"
        "③ Bấm chuột phải NganStudio.exe → “Run as administrator” cho lần chạy "
        "đầu tiên để phần mềm tạo được thư mục dữ liệu.\n"
        "④ Ở màn hình đăng nhập, sao chép MÃ MÁY (HWID) gửi cho bộ phận bán "
        "hàng để nhận tài khoản hoặc mã kích hoạt.\n"
        "⑤ Tích ô cam kết trách nhiệm nội dung, nhập tài khoản và mật khẩu → "
        "ĐĂNG NHẬP.\n"
        "⑥ Vào mục Cài đặt để khai báo khoá API (AI, giọng đọc, tải video) và "
        "chọn thư mục xuất video.\n"
        "⑦ Hỗ trợ cài đặt từ xa MIỄN PHÍ qua Ultraview / AnyDesk trong giờ làm việc."
    ),
    "sys_requirements": (
        "• Hệ điều hành: Windows 10 / 11 bản 64-bit (không hỗ trợ 32-bit).\n"
        "• CPU: từ 4 nhân trở lên · RAM: tối thiểu 8 GB, khuyến nghị 16 GB.\n"
        "• Ổ cứng: còn trống tối thiểu 20 GB (SSD cho tốc độ tốt nhất).\n"
        "• Card đồ hoạ rời NVIDIA (tuỳ chọn) giúp dựng video nhanh hơn 2–3 lần.\n"
        "• Kết nối Internet ổn định — bắt buộc để xác thực bản quyền và gọi AI.\n"
        "• Cần cài sẵn: Microsoft Visual C++ Redistributable 2015–2022 (x64)."
    ),
    "update_note": (
        "Phần mềm tự kiểm tra và tải nội dung, bảng giá, phiên bản mới từ máy chủ "
        "mỗi lần khởi động. Khách hàng không phải cài lại khi nhà phát hành cập nhật "
        "thông tin."
    ),

    # ── HO TRO KY THUAT ───────────────────────────────────────────────────
    "support_title": "HỖ TRỢ KỸ THUẬT",
    "support_hours": "Thứ 2 – Chủ nhật · 08:00 – 22:00 (giờ Việt Nam, GMT+7)",
    "support_hotline": "0866.129.355",
    "support_zalo": "0866.129.355",
    "support_email": "nguyhoangchi@gmail.com",
    "support_channels": (
        "• Tổng đài / Zalo: 0866.129.355 — phản hồi trong vòng 30 phút giờ làm việc.\n"
        "• Email kỹ thuật: nguyhoangchi@gmail.com — phản hồi trong vòng 24 giờ.\n"
        "• Hỗ trợ từ xa Ultraview / AnyDesk: cài đặt, cấu hình khoá API, xử lý lỗi.\n"
        "• Khi báo lỗi, vui lòng gửi kèm: MÃ MÁY (HWID), ảnh chụp màn hình lỗi và "
        "tệp nhật ký trong thư mục logs."
    ),

    # ── BAN HANG ──────────────────────────────────────────────────────────
    "sales_title": "BÁN HÀNG & HỢP TÁC",
    "sales_hotline": "0866.129.355",
    "sales_email": "nguyhoangchi@gmail.com",
    "sales_info": (
        "• Bán lẻ bản quyền theo các gói niêm yết trong bảng giá.\n"
        "• Giá ưu đãi cho khách hàng doanh nghiệp mua từ 05 bản quyền trở lên.\n"
        "• Chính sách đại lý / cộng tác viên: chiết khấu theo doanh số, liên hệ để "
        "nhận báo giá riêng.\n"
        "• Nhận đặt hàng tuỳ chỉnh tính năng và gắn thương hiệu riêng (OEM).\n"
        "• Xuất hoá đơn giá trị gia tăng theo yêu cầu.\n"
        "• Đổi trả: hoàn tiền trong 07 ngày nếu phần mềm không chạy được do lỗi từ "
        "nhà phát hành và không khắc phục được."
    ),
    "warranty_note": (
        "Bản quyền gắn theo máy. Khi khách hàng thay máy hoặc cài lại Windows, vui "
        "lòng liên hệ bộ phận kỹ thuật để được chuyển mã máy miễn phí (tối đa 03 "
        "lần / năm)."
    ),

    # ── PHAP LY ───────────────────────────────────────────────────────────
    "legal_title": "ĐIỀU KHOẢN SỬ DỤNG & TRÁCH NHIỆM PHÁP LÝ",
    "legal_summary": (
        "• TRÁCH NHIỆM THUỘC VỀ NGƯỜI DÙNG — người dùng tự chịu hoàn toàn trách "
        "nhiệm trước pháp luật đối với mọi nội dung, hình ảnh, âm thanh, video do "
        "mình tạo ra, chỉnh sửa và phát hành bằng phần mềm, kể cả nội dung do trí "
        "tuệ nhân tạo sinh ra theo yêu cầu của mình.\n"
        "• THEO PHÁP LUẬT VIỆT NAM — tuân thủ Luật An ninh mạng 2018, Luật Sở hữu "
        "trí tuệ, Luật Báo chí, Luật Quảng cáo, Luật Trẻ em, Nghị định "
        "147/2024/NĐ-CP, Nghị định 15/2020/NĐ-CP, Nghị định 13/2023/NĐ-CP và Bộ "
        "luật Hình sự hiện hành.\n"
        "• THEO PHÁP LUẬT QUỐC TẾ — tôn trọng Công ước Berne, Hiệp định TRIPS, "
        "DMCA (Hoa Kỳ), Chỉ thị (EU) 2019/790 về bản quyền, GDPR (EU) 2016/679 về "
        "dữ liệu cá nhân và nghĩa vụ minh bạch nội dung AI theo Đạo luật Trí tuệ "
        "nhân tạo của Liên minh châu Âu (EU) 2024/1689.\n"
        "• NGHIÊM CẤM — nội dung chống Nhà nước, sai sự thật, vu khống, đồi trụy, "
        "xâm hại trẻ em, lừa đảo, và tạo hình ảnh/giọng nói mô phỏng (deepfake) "
        "người khác khi chưa được đồng ý.\n"
        "• NHÀ PHÁT HÀNH — cung cấp công cụ, không chịu trách nhiệm về nội dung do "
        "người dùng tạo ra và phát hành; có quyền khoá tài khoản vi phạm và phối "
        "hợp với cơ quan chức năng theo quy định pháp luật.\n"
        "• TRANH CHẤP — giải quyết theo pháp luật Việt Nam, tại Toà án nhân dân có "
        "thẩm quyền."
    ),
    "legal_terms": LEGAL_TERMS_VN_EN,
    "consent_text": (
        "Tôi đã đọc, hiểu rõ và ĐỒNG Ý với Điều khoản sử dụng. Tôi CAM KẾT TỰ CHỊU "
        "HOÀN TOÀN TRÁCH NHIỆM trước pháp luật Việt Nam và pháp luật quốc tế đối với "
        "mọi nội dung, hình ảnh, âm thanh, video do tôi tạo ra, chỉnh sửa, lưu trữ và "
        "phát hành bằng phần mềm này."
    ),
    "consent_short": (
        "Chưa xác nhận cam kết trách nhiệm nội dung thì không thể đăng nhập phần mềm."
    ),
}


# ──────────────────────────────────────────────────────────────────────────────
# BAN DO TRUONG NOI DUNG -> NHAN TIENG VIET (trang Quan tri dung de dung form)
# ──────────────────────────────────────────────────────────────────────────────
# Moi phan tu: (ma_khoa, nhan_hien_thi, kieu_o_nhap, goi_y)
#   kieu: "text" o mot dong · "area" o nhieu dong · "list" moi dong mot muc
# Truong nao co trong DEFAULT_BRANDING ma khong khai bao o day van hien ra o
# nhom "Mục khác" nen khong bao gio bi mat.

BRANDING_GROUPS: List[Dict[str, Any]] = [
    {
        "id": "cms_store",
        "icon": "🌐",
        "title": "Trang Chủ Storefront (VietSoft AI)",
        "note": "Quản lý tiêu đề, mô tả, số liệu thống kê và thông tin tác giả trên trang web chính.",
        "fields": [
            ("store_hero_eyebrow", "Dòng nhãn trên Hero", "text", "NỀN TẢNG PHẦN MỀM AI CỦA NGƯỜI VIỆT"),
            ("store_hero_title", "Tiêu đề chính (H1)", "text", "Phần mềm AI chạy trên máy của bạn, bản quyền là của bạn."),
            ("store_hero_desc", "Đoạn dẫn giải pháp", "area", "Một tài khoản dùng cho mọi phần mềm. Kích hoạt bằng mã máy, không tính phí theo phút."),
            ("store_stats_licenses", "Số liệu: License đã cấp", "text", "1.284+"),
            ("store_stats_apps", "Số liệu: Phần mềm đang bán", "text", "2"),
            ("store_stats_time", "Số liệu: Thời gian cấp tài khoản", "text", "5 phút"),
            ("store_stats_guarantee", "Số liệu: Cam kết hoàn tiền", "text", "7 ngày"),
            ("store_author_name", "Tên tác giả / Kiến trúc sư", "text", "ThS. Hoàng Chí Ngụy"),
            ("store_author_title", "Chức danh tác giả", "text", "Tác Giả & Kiến Trúc Sư Trưởng AI"),
            ("store_author_desc", "Mô tả tác giả", "area", "Chuyên gia nghiên cứu và phát triển giải pháp Trí Tuệ Nhân Tạo. Cam kết mang đến cho người dùng Việt những công cụ năng suất chất lượng cao nhất."),
        ],
    },
    {
        "id": "cms_thuky",
        "icon": "🎙️",
        "title": "Trang Sản Phẩm THƯ KÝ AI",
        "note": "Nội dung quảng bá và thông số kỹ thuật trang Thư Ký AI.",
        "fields": [
            ("thuky_hero_title", "Tiêu đề Hero", "text", "Biến 1 Giờ Họp Thành Biên Bản Word Chuẩn Thể Thức Trong 5-10 Phút"),
            ("thuky_hero_desc", "Mô tả Hero", "area", "Ghi âm trực tiếp từ micro và hệ thống Zoom/Teams. Tách người nói tự động, chuyển giọng thành văn bản và xuất file .docx chuẩn thể thức hành chính."),
            ("thuky_diarization_acc", "Độ chính xác tách người nói", "text", "98%"),
            ("thuky_word_templates", "Số mẫu Word tích hợp", "text", "4 Mẫu chuẩn"),
        ],
    },
    {
        "id": "cms_ngan",
        "icon": "🎬",
        "title": "Trang Sản Phẩm NGÂN STUDIO",
        "note": "Nội dung quảng bá và thông số xưởng dựng video AI Ngân Studio.",
        "fields": [
            ("ngan_hero_title", "Tiêu đề Hero", "text", "XƯỞNG DỰNG VIDEO AI TỰ ĐỘNG — NHANH GẤP 20 LẦN LÀM TAY"),
            ("ngan_hero_desc", "Mô tả Hero", "area", "NGÂN STUDIO là dây chuyền sản xuất video AI khép kín: chỉ cần một từ khoá hoặc một đường link, tự viết kịch bản, phân cảnh, lồng tiếng và xuất video 5 luồng song song."),
            ("ngan_streams_count", "Số luồng render song song", "text", "5 Luồng song song"),
            ("ngan_character_acc", "Độ đồng nhất nhân vật (Character Bible)", "text", "97% Nhân vật đồng nhất"),
        ],
    },
    {
        "id": "cms_app_gallery",
        "icon": "🖼️",
        "title": "Ảnh Giao Diện Phần Mềm Thực Tế",
        "note": "Quản lý 5 ảnh chụp màn hình phần mềm NGÂN STUDIO và THƯ KÝ AI trên website.",
        "fields": [
            ("img_app_dao_dien", "1. NGÂN STUDIO — Đạo Diễn & Character Bible", "text", "assets/img/app-dao-dien-character.png"),
            ("img_app_tom_tat", "2. NGÂN STUDIO — Dựng Video Tóm Tắt & Sub/Audio", "text", "assets/img/app-tom-tat-video.png"),
            ("img_app_model_chain", "3. NGÂN STUDIO — Chuỗi 14 Model AI Dựng Video", "text", "assets/img/app-model-ai-chain.png"),
            ("img_app_thuky_bienban", "4. THƯ KÝ AI — Giao Diện Biên Bản Họp Thông Minh", "text", "assets/img/app-thuky-bien-ban.png"),
            ("img_app_platform_video", "5. NGÂN STUDIO — Platform Stock Video Search", "text", "assets/img/app-platform-video.png"),
        ],
    },
    {
        "id": "cms_bank",
        "icon": "🏦",
        "title": "Tài Khoản Ngân Hàng & VietQR",
        "note": "Thông tin hiển thị khi khách quét mã VietQR và chuyển khoản.",
        "fields": [
            ("bank_name", "Tên ngân hàng (theo chuẩn Napas/VietQR)", "text", "BIDV"),
            ("bank_account", "Số tài khoản nhận tiền", "text", "6222555368"),
            ("bank_owner", "Tên chủ tài khoản (in hoa không dấu)", "text", "HOANG CHI NGUY"),
            ("bank_info", "Ghi chú chuyển khoản hiển thị", "area", "BIDV · 6222555368 · HOANG CHI NGUY\nNội dung CK: <MÃ ĐƠN HÀNG HOẶC TÊN TÀI KHOẢN>"),
        ],
    },

    {
        "id": "cty",
        "icon": "🏢",
        "title": "Đơn vị phát hành",
        "note": "Hiện ở đầu trang giới thiệu và trên thanh tiêu đề phần mềm.",
        "fields": [
            ("app_name", "Tên phần mềm", "text", "NGÂN STUDIO"),
            ("app_slogan", "Khẩu hiệu", "text", ""),
            ("company_name", "Tên công ty (đầy đủ)", "text", ""),
            ("company_short", "Tên viết tắt", "text", ""),
            ("publisher_line", "Dòng ghi nhận sản phẩm", "text",
             "Một sản phẩm của Công ty Truyền thông HK Production"),
            ("company_addr", "Địa chỉ", "text", ""),
            ("company_tax", "Mã số thuế", "text", ""),
            ("company_web", "Trang chủ", "text", "https://..."),
        ],
    },
    {
        "id": "gioithieu",
        "icon": "📢",
        "title": "Giới thiệu phần mềm",
        "note": "Phần nội dung quảng bá ở cột phải màn hình đăng nhập.",
        "fields": [
            ("intro_title", "Tiêu đề giới thiệu", "text", ""),
            ("intro_short", "Đoạn giới thiệu ngắn", "area", ""),
            ("features", "Tính năng nổi bật (mỗi dòng một mục)", "list", ""),
        ],
    },
    {
        "id": "caidat",
        "icon": "💿",
        "title": "Thông tin cài đặt",
        "note": "Hướng dẫn khách tự cài đặt và cấu hình máy.",
        "fields": [
            ("install_title", "Tiêu đề mục cài đặt", "text", ""),
            ("install_guide", "Các bước cài đặt", "area", ""),
            ("sys_requirements", "Yêu cầu cấu hình máy", "area", ""),
            ("update_note", "Ghi chú cập nhật phiên bản", "area", ""),
        ],
    },
    {
        "id": "hotro",
        "icon": "🛠️",
        "title": "Hỗ trợ kỹ thuật",
        "note": "Kênh liên hệ khi khách gặp lỗi.",
        "fields": [
            ("support_title", "Tiêu đề mục hỗ trợ", "text", ""),
            ("support_hours", "Giờ hỗ trợ", "text", ""),
            ("support_hotline", "Tổng đài hỗ trợ", "text", ""),
            ("support_zalo", "Zalo hỗ trợ", "text", ""),
            ("support_email", "Email hỗ trợ", "text", ""),
            ("support_channels", "Các kênh hỗ trợ", "area", ""),
            ("support_note", "Ghi chú hỗ trợ", "area", ""),
        ],
    },
    {
        "id": "banhang",
        "icon": "🛒",
        "title": "Bán hàng & thanh toán",
        "note": "Bảng giá từng gói sửa ở tab 💳 Bảng Giá.",
        "fields": [
            ("sales_title", "Tiêu đề mục bán hàng", "text", ""),
            ("sales_hotline", "Tổng đài bán hàng", "text", ""),
            ("sales_email", "Email bán hàng", "text", ""),
            ("sales_info", "Chính sách bán hàng", "area", ""),
            ("buy_guide", "Hướng dẫn mua tài khoản", "area", ""),
            ("bank_info", "Thông tin chuyển khoản", "area", ""),
            ("warranty_note", "Chính sách bảo hành / đổi máy", "area", ""),
            ("dev_name", "Tên hiển thị bên bán", "text", ""),
            ("dev_email", "Email liên hệ chung", "text", ""),
            ("dev_phone", "Điện thoại liên hệ chung", "text", ""),
            ("dev_zalo", "Zalo liên hệ chung", "text", ""),
        ],
    },
    {
        "id": "phaply",
        "icon": "⚖️",
        "title": "Điều khoản & trách nhiệm pháp lý",
        "note": "Hiện ở CUỐI phần giới thiệu. Ô cam kết là bắt buộc — "
                "khách không tích thì không đăng nhập được.",
        "fields": [
            ("legal_title", "Tiêu đề điều khoản", "text", ""),
            ("legal_summary", "Tóm tắt điều khoản (hiện ngay ở màn đăng nhập)",
             "area", ""),
            ("legal_terms", "Toàn văn điều khoản", "area", ""),
            ("consent_text", "Nội dung ô cam kết bắt buộc", "area", ""),
            ("consent_short", "Câu nhắc khi chưa tích ô cam kết", "area", ""),
        ],
    },
]


def branding_groups() -> List[Dict[str, Any]]:
    """
    Danh sach nhom truong kem gia tri hien tai — trang Quan tri dung de dung
    form. Truong la moi (chua khai bao trong BRANDING_GROUPS) tu duoc gom vao
    nhom "Mục khác" nen khong bao gio bi that lac.
    """
    b = get_branding()
    seen = set()
    out: List[Dict[str, Any]] = []
    for g in BRANDING_GROUPS:
        fields = []
        for key, label, kind, hint in g["fields"]:
            seen.add(key)
            val = b.get(key, "")
            if kind == "list" and isinstance(val, list):
                val = "\n".join(str(x) for x in val)
            fields.append({"key": key, "label": label, "kind": kind,
                           "hint": hint, "value": val})
        out.append({**g, "fields": fields})

    extra = []
    for key, val in b.items():
        if key in seen:
            continue
        if isinstance(val, list):
            extra.append({"key": key, "label": key, "kind": "list",
                          "hint": "", "value": "\n".join(str(x) for x in val)})
        else:
            kind = "area" if isinstance(val, str) and len(val) > 90 else "text"
            extra.append({"key": key, "label": key, "kind": kind,
                          "hint": "", "value": val})
    if extra:
        out.append({"id": "khac", "icon": "📦", "title": "Mục khác",
                    "note": "Các trường chưa được đặt nhãn.", "fields": extra})
    return out


def _branding_list_keys() -> set:
    """Cac truong luu duoi dang danh sach — form web gui len dang nhieu dong."""
    keys = {k for k, v in DEFAULT_BRANDING.items() if isinstance(v, list)}
    for g in BRANDING_GROUPS:
        for key, _l, kind, _h in g["fields"]:
            if kind == "list":
                keys.add(key)
    return keys


# ──────────────────────────────────────────────────────────────────────────────
# TIEN ICH
# ──────────────────────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Bam mat khau SHA-256 + SALT (giong database.py)."""
    return hashlib.sha256(SALT + password.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now()


def _fmt(dt: datetime) -> str:
    return dt.strftime(DATE_FMT)


def _parse(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    s = str(s).strip()
    for fmt in (DATE_FMT, "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def connect() -> sqlite3.Connection:
    """Mo ket noi SQLite (WAL + busy_timeout de chay song song voi bot)."""
    con = sqlite3.connect(str(DB_PATH), timeout=10)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=NORMAL;")
        con.execute("PRAGMA busy_timeout=5000;")
    except Exception:
        pass
    return con


def gen_license_key() -> str:
    """Sinh khoa ban quyen dang NGAN-XXXX-XXXX-XXXX."""
    raw = secrets.token_hex(6).upper()
    return f"NGAN-{raw[0:4]}-{raw[4:8]}-{raw[8:12]}"


# ──────────────────────────────────────────────────────────────────────────────
# KHOI TAO / MIGRATION
# ──────────────────────────────────────────────────────────────────────────────

_LICENSE_COLUMNS = {
    "role": f"TEXT DEFAULT '{ROLE_USER}'",
    "plan": f"TEXT DEFAULT '{DEFAULT_PLAN}'",
    "license_key": "TEXT DEFAULT ''",
    "activated_at": "TEXT DEFAULT ''",
    "expires_at": "TEXT DEFAULT ''",
    "note": "TEXT DEFAULT ''",
    # BO SUNG v3.5 — bao mat & cham soc khach hang
    "signature": "TEXT DEFAULT ''",      # chu ky HMAC chong sua tay file .db
    "hwid": "TEXT DEFAULT ''",           # ma may da kich hoat (khoa theo thiet bi)
    "max_devices": "INTEGER DEFAULT 1",  # so may toi da duoc dung
    "phone": "TEXT DEFAULT ''",
    "email": "TEXT DEFAULT ''",
    "last_login": "TEXT DEFAULT ''",
    "login_count": "INTEGER DEFAULT 0",
    "total_paid": "INTEGER DEFAULT 0",   # tong so tien khach da tra
    # BO SUNG 02/08/2026 — phan cong nguoi quan ly
    "created_by": "TEXT DEFAULT ''",     # ai tao tai khoan nay (de chia pham vi)
    "perms": "TEXT DEFAULT ''",          # quyen duoc admin bat, ngan cach dau phay
}


def init_license_schema() -> None:
    """Them cot ban quyen vao bang users + tao bang lich su thanh toan."""
    con = connect()
    try:
        cur = con.cursor()

        # Bang users co the chua ton tai (khi chay doc lap)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT,
                telegram_id INTEGER UNIQUE,
                api_keys_json TEXT DEFAULT '{}',
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("PRAGMA table_info(users)")
        existing = {r[1] for r in cur.fetchall()}
        for col, ddl in _LICENSE_COLUMNS.items():
            if col not in existing:
                try:
                    cur.execute(f"ALTER TABLE users ADD COLUMN {col} {ddl}")
                except Exception:
                    pass

        # Lich su gia han / thanh toan
        cur.execute("""
            CREATE TABLE IF NOT EXISTS license_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                action TEXT,
                plan TEXT,
                days INTEGER DEFAULT 0,
                amount INTEGER DEFAULT 0,
                old_expires TEXT,
                new_expires TEXT,
                operator TEXT,
                note TEXT,
                created_at TEXT DEFAULT ''
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_lic_hist_user ON license_history(user_id)")

        # ── Bang cau hinh GOI CUOC (admin sua so ngay & gia tien) ──
        cur.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                code TEXT PRIMARY KEY,
                name TEXT,
                days INTEGER DEFAULT 30,
                price INTEGER DEFAULT 0,
                color TEXT DEFAULT '#7c3aed',
                icon TEXT DEFAULT '💳',
                descr TEXT DEFAULT '',
                sort_order INTEGER DEFAULT 0,
                enabled INTEGER DEFAULT 1
            )
        """)
        for p in DEFAULT_PLANS.values():
            cur.execute("SELECT code FROM plans WHERE code = ?", (p["code"],))
            if not cur.fetchone():
                cur.execute(
                    """INSERT INTO plans (code,name,days,price,color,icon,descr,sort_order,enabled)
                       VALUES (?,?,?,?,?,?,?,?,1)""",
                    (p["code"], p["name"], p["days"], p["price"], p["color"],
                     p["icon"], p["desc"], p["order"]))
            else:
                cur.execute("UPDATE plans SET price=?, days=?, name=?, descr=? WHERE code=?",
                            (p["price"], p["days"], p["name"], p["desc"], p["code"]))

        # ── Bang CAU HINH CHUNG (noi dung gioi thieu, lien he mua hang…) ──
        cur.execute("""
            CREATE TABLE IF NOT EXISTS app_config (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TEXT DEFAULT ''
            )
        """)

        # ── Bang THIET BI da kich hoat (khoa ban quyen theo may) ──
        cur.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                hwid TEXT,
                machine TEXT,
                first_seen TEXT,
                last_seen TEXT,
                login_count INTEGER DEFAULT 0,
                blocked INTEGER DEFAULT 0
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_dev_user ON devices(username)")
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_dev_uh ON devices(username, hwid)")

        # ── Chuyen doi ma goi cu sang ma goi moi ──
        for old, new in LEGACY_PLAN_MAP.items():
            try:
                cur.execute("UPDATE users SET plan=? WHERE plan=?", (new, old))
                cur.execute("UPDATE license_history SET plan=? WHERE plan=?", (new, old))
            except Exception:
                pass

        # Tai khoan admin dau tien: role=admin, ban quyen vinh vien
        cur.execute("SELECT id, username, role, expires_at FROM users ORDER BY id ASC LIMIT 1")
        first = cur.fetchone()
        if first is not None:
            need = (not first["role"]) or (not first["expires_at"])
            if need:
                cur.execute(
                    "UPDATE users SET role=?, plan=?, license_key=?, activated_at=?, expires_at=? WHERE id=?",
                    (
                        ROLE_ADMIN,
                        "lifetime",
                        gen_license_key(),
                        _fmt(_now()),
                        _fmt(_now() + timedelta(days=PLANS["lifetime"]["days"])),
                        first["id"],
                    ),
                )

        # Tai khoan cu chua co han -> cap goi dung thu 3 ngay
        cur.execute("UPDATE users SET role=? WHERE role IS NULL OR role=''", (ROLE_USER,))
        cur.execute("UPDATE users SET plan=? WHERE plan IS NULL OR plan=''", (DEFAULT_PLAN,))
        cur.execute("SELECT id FROM users WHERE expires_at IS NULL OR expires_at=''")
        for row in cur.fetchall():
            cur.execute(
                "UPDATE users SET activated_at=?, expires_at=?, license_key=? WHERE id=?",
                (
                    _fmt(_now()),
                    _fmt(_now() + timedelta(days=PLANS[DEFAULT_PLAN]["days"])),
                    gen_license_key(),
                    row["id"],
                ),
            )

        con.commit()
    finally:
        con.close()
    reload_plans()

    # Bo sung khoi tao luoc do da san pham (v3.1)
    try:
        import multi_product as mp
        mp.init_multi_product_schema()
    except Exception as _mpe:
        pass



# ──────────────────────────────────────────────────────────────────────────────
# CAU HINH GOI CUOC — DOC / GHI (admin chinh so ngay & gia tien)
# ──────────────────────────────────────────────────────────────────────────────

def reload_plans() -> Dict[str, Dict[str, Any]]:
    """Nap lai bang gia tu CSDL vao bien PLANS toan cuc."""
    global PLANS
    try:
        con = connect()
        try:
            cur = con.cursor()
            cur.execute("SELECT * FROM plans ORDER BY sort_order ASC, code ASC")
            rows = cur.fetchall()
        finally:
            con.close()
    except Exception:
        return PLANS
    if not rows:
        return PLANS
    new: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        new[r["code"]] = {
            "code": r["code"],
            "name": r["name"] or r["code"],
            "days": int(r["days"] or 0),
            "price": int(r["price"] or 0),
            "color": r["color"] or "#7c3aed",
            "icon": r["icon"] or "💳",
            "desc": r["descr"] or "",
            "order": int(r["sort_order"] or 0),
            "enabled": bool(r["enabled"]),
            "price_text": format_money(int(r["price"] or 0)) if int(r["price"] or 0) > 0 else "Miễn phí",
        }
    PLANS = new
    return PLANS


def get_plans(only_enabled: bool = False) -> List[Dict[str, Any]]:
    """Danh sach goi cuoc theo thu tu hien thi."""
    reload_plans()
    items = sorted(PLANS.values(), key=lambda p: (p.get("order", 99), p["code"]))
    if only_enabled:
        items = [p for p in items if p.get("enabled", True)]
    return items


def get_plan(code: str) -> Dict[str, Any]:
    reload_plans()
    code = LEGACY_PLAN_MAP.get(code, code)
    return PLANS.get(code, PLANS.get(DEFAULT_PLAN, {}))


def save_plan(code: str, name: str, days: int, price: int,
              color: str = "", icon: str = "", desc: str = "",
              enabled: bool = True, order: int = 0) -> Dict[str, Any]:
    """Them moi hoac cap nhat mot goi cuoc (so ngay + gia tien)."""
    init_license_schema()
    code = (code or "").strip()
    if not code:
        return {"ok": False, "message": "Thiếu mã gói."}
    try:
        days = max(1, int(days))
        price = max(0, int(price))
    except Exception:
        return {"ok": False, "message": "Số ngày và giá tiền phải là số."}
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT code FROM plans WHERE code=?", (code,))
        if cur.fetchone():
            cur.execute(
                """UPDATE plans SET name=?, days=?, price=?, color=?, icon=?,
                   descr=?, enabled=?, sort_order=? WHERE code=?""",
                (name or code, days, price, color or "#7c3aed", icon or "💳",
                 desc, 1 if enabled else 0, order, code))
            msg = f"Đã cập nhật gói '{name or code}': {days} ngày · {format_money(price)}"
        else:
            cur.execute(
                """INSERT INTO plans (code,name,days,price,color,icon,descr,sort_order,enabled)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (code, name or code, days, price, color or "#7c3aed", icon or "💳",
                 desc, order, 1 if enabled else 0))
            msg = f"Đã thêm gói '{name or code}': {days} ngày · {format_money(price)}"
        con.commit()
    finally:
        con.close()
    reload_plans()
    return {"ok": True, "message": msg}


def delete_plan(code: str) -> Dict[str, Any]:
    if code in DEFAULT_PLANS:
        return {"ok": False,
                "message": "Không thể xoá gói mặc định — hãy tắt (bỏ tick 'Đang bán') thay vì xoá."}
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("DELETE FROM plans WHERE code=?", (code,))
        con.commit()
    finally:
        con.close()
    reload_plans()
    return {"ok": True, "message": f"Đã xoá gói '{code}'."}


def reset_plans() -> Dict[str, Any]:
    """Khoi phuc 5 goi mac dinh."""
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        for p in DEFAULT_PLANS.values():
            cur.execute(
                """INSERT INTO plans (code,name,days,price,color,icon,descr,sort_order,enabled)
                   VALUES (?,?,?,?,?,?,?,?,1)
                   ON CONFLICT(code) DO UPDATE SET
                     name=excluded.name, days=excluded.days, price=excluded.price,
                     color=excluded.color, icon=excluded.icon, descr=excluded.descr,
                     sort_order=excluded.sort_order, enabled=1""",
                (p["code"], p["name"], p["days"], p["price"], p["color"],
                 p["icon"], p["desc"], p["order"]))
        con.commit()
    finally:
        con.close()
    reload_plans()
    return {"ok": True, "message": "Đã khôi phục bảng giá mặc định (5 gói)."}


# ──────────────────────────────────────────────────────────────────────────────
# NOI DUNG GIOI THIEU / LIEN HE — DOC / GHI
# ──────────────────────────────────────────────────────────────────────────────

def get_config(key: str, default: Any = None) -> Any:
    try:
        con = connect()
        try:
            cur = con.cursor()
            cur.execute("SELECT value FROM app_config WHERE key=?", (key,))
            row = cur.fetchone()
        finally:
            con.close()
    except Exception:
        return default
    if not row:
        return default
    try:
        return json.loads(row["value"])
    except Exception:
        return row["value"]


def set_config(key: str, value: Any) -> None:
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        cur.execute(
            """INSERT INTO app_config (key,value,updated_at) VALUES (?,?,?)
               ON CONFLICT(key) DO UPDATE SET value=excluded.value,
                                              updated_at=excluded.updated_at""",
            (key, json.dumps(value, ensure_ascii=False), _fmt(_now())))
        con.commit()
    finally:
        con.close()


def get_branding() -> Dict[str, Any]:
    """Noi dung gioi thieu & lien he mua hang (admin sua duoc)."""
    data = dict(DEFAULT_BRANDING)
    saved = get_config("branding")
    if isinstance(saved, dict):
        data.update(saved)
    return data


def save_branding(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Luu noi dung gioi thieu. Form web gui len toan chuoi, nen cac truong von la
    DANH SACH (vi du 'features') duoc tach lai theo tung dong — nguoi quan tri
    chi can go moi dong mot muc.
    """
    cur = get_branding()
    list_keys = _branding_list_keys()
    for k, v in (data or {}).items():
        if k in list_keys and isinstance(v, str):
            v = [ln.strip() for ln in v.replace("\r\n", "\n").split("\n")
                 if ln.strip()]
        elif isinstance(v, str):
            v = v.replace("\r\n", "\n")
        cur[k] = v

    # Canh bao truoc khi cham tran o luu tru. Tren MySQL cot da duoc noi rong
    # thanh MEDIUMTEXT (16 MB); moc 60 KB nay chi de bao dong som cho truong
    # hop tai khoan hosting khong cho ALTER nen cot van con la TEXT (65 KB) —
    # khi do MySQL se cat cut am tham thay vi bao loi.
    so_byte = len(json.dumps(cur, ensure_ascii=False).encode("utf-8"))
    if so_byte > 60_000:
        return {"ok": False, "message": (
            f"Nội dung quá dài ({so_byte:,} byte, giới hạn an toàn 60.000). "
            "Vui lòng rút gọn phần điều khoản hoặc phần tính năng rồi lưu lại. "
            "Chưa lưu gì cả.")}

    set_config("branding", cur)
    return {"ok": True, "message": "Đã lưu nội dung giới thiệu."}


def legal_version() -> str:
    """
    Ma phien ban cua ban dieu khoan (8 ky tu). Admin sua dieu khoan -> ma doi ->
    phan mem may khach hieu la dieu khoan da thay doi va BAT KHACH TICH LAI o
    cam ket, dam bao su chap thuan luon ung voi ban moi nhat.
    """
    b = get_branding()
    raw = (str(b.get("legal_title", "")) + "\n" +
           str(b.get("legal_terms", "")) + "\n" +
           str(b.get("consent_text", "")))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]


def reset_branding() -> Dict[str, Any]:
    set_config("branding", dict(DEFAULT_BRANDING))
    return {"ok": True, "message": "Đã khôi phục nội dung giới thiệu mặc định."}


def branding_text(plain: bool = False) -> str:
    """Ban gioi thieu day du dang van ban — dung cho man dang nhap & tab gioi thieu."""
    b = get_branding()
    lines = [
        f"{b['app_name']} — {b['app_slogan']}",
        "",
        b["intro_title"],
        b["intro_short"],
        "",
        "TÍNH NĂNG NỔI BẬT",
    ]
    lines += [f"  • {f}" for f in b.get("features", [])]
    lines += ["", "BẢNG GIÁ"]
    for p in get_plans(only_enabled=True):
        d = p["days"]
        dur = "Vĩnh viễn" if d >= 3650 else (f"{d} ngày" if d < 365 else f"{d // 365} năm")
        lines.append(f"  {p['icon']} {p['name']}: {dur} — "
                     f"{format_money(p['price']) if p['price'] else 'Miễn phí'}")
    lines += [
        "",
        b.get("install_title", "HƯỚNG DẪN CÀI ĐẶT"),
        b.get("install_guide", ""),
        "",
        "YÊU CẦU CẤU HÌNH MÁY",
        b.get("sys_requirements", ""),
        "",
        b.get("update_note", ""),
        "",
        b["buy_guide"],
        "",
        "THÔNG TIN CHUYỂN KHOẢN",
        b["bank_info"],
        "",
        b.get("sales_title", "BÁN HÀNG"),
        b.get("sales_info", ""),
        b.get("warranty_note", ""),
        f"  ☎ Bán hàng: {b.get('sales_hotline', b['dev_phone'])}",
        f"  ✉ Email: {b.get('sales_email', b['dev_email'])}",
        "",
        b.get("support_title", "HỖ TRỢ KỸ THUẬT"),
        f"  Giờ làm việc: {b.get('support_hours', '')}",
        b.get("support_channels", ""),
        b["support_note"],
        "",
        "ĐƠN VỊ PHÁT HÀNH",
        f"  {b.get('company_name', b['dev_name'])}",
        f"  {b.get('publisher_line', '')}",
        f"  Email: {b['dev_email']}",
        f"  SĐT / Zalo: {b['dev_phone']}",
        "",
        "═" * 70,
        b.get("legal_title", "ĐIỀU KHOẢN SỬ DỤNG & TRÁCH NHIỆM PHÁP LÝ"),
        "═" * 70,
        b.get("legal_terms", ""),
    ]
    return "\n".join(x for x in lines if x is not None)


# ──────────────────────────────────────────────────────────────────────────────
# KHOA THEO THIET BI (HWID) & CHU KY BAN QUYEN
# ──────────────────────────────────────────────────────────────────────────────

def _sec():
    """Nap security_core mot cach an toan (khong co thi bo qua phan ky so)."""
    try:
        import security_core
        return security_core
    except Exception:
        return None


def sign_user(row: Any) -> str:
    """Sinh chu ky HMAC cho ban ghi ban quyen cua mot tai khoan."""
    s = _sec()
    if not s:
        return ""
    d = dict(row)
    return s.sign_record(s.license_fields(
        d.get("username", ""), d.get("plan", ""), d.get("expires_at", ""),
        d.get("license_key", ""), d.get("hwid", "")))


def _resign(cur, user_id: int) -> None:
    """Ky lai ban ghi sau khi thay doi han dung / goi cuoc."""
    s = _sec()
    if not s:
        return
    cur.execute("SELECT * FROM users WHERE id=?", (user_id,))
    row = cur.fetchone()
    if not row:
        return
    sig = sign_user(row)
    try:
        cur.execute("UPDATE users SET signature=? WHERE id=?", (sig, user_id))
    except Exception:
        pass


def verify_user_signature(user: Dict[str, Any]) -> bool:
    """True neu ban ghi ban quyen chua bi sua tay trong file .db."""
    s = _sec()
    if not s:
        return True
    sig = user.get("signature") or ""
    if not sig:            # ban ghi cu chua ky — chap nhan, se ky lai khi gia han
        return True
    return s.verify_record(
        s.license_fields(user.get("username", ""), user.get("plan", ""),
                         user.get("expires_at", ""), user.get("license_key", ""),
                         user.get("hwid", "")),
        sig)


def register_device(username: str, hwid: str = "", machine: str = "") -> Dict[str, Any]:
    """
    Ghi nhan may dang dung tai khoan. Neu vuot qua so may cho phep => tu choi.
    Admin khong bi gioi han thiet bi.
    """
    init_license_schema()
    s = _sec()
    hwid = hwid or (s.get_hwid() if s else "")
    machine = machine or (s.get_machine_label() if s else "")
    if not hwid:
        return {"ok": True, "message": "Bỏ qua kiểm tra thiết bị."}

    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        u = cur.fetchone()
        if not u:
            return {"ok": False, "message": "Không tìm thấy tài khoản."}
        if (u["role"] or "") == ROLE_ADMIN:
            max_dev = 99
        else:
            try:
                max_dev = max(1, int(u["max_devices"] or 1))
            except Exception:
                max_dev = 1

        # Nhan dien thiet bi: chap nhan CA ma may theo thuat toan cu, neu khong
        # sau khi cap nhat phan mem khach se bi tinh thanh "may thu 2" va bi chan.
        aliases = [hwid]
        if s and hasattr(s, "get_hwid_all"):
            try:
                for h in s.get_hwid_all():
                    if h and h not in aliases:
                        aliases.append(h)
            except Exception:
                pass
        qmarks = ",".join("?" * len(aliases))
        cur.execute(
            f"SELECT * FROM devices WHERE username=? AND hwid IN ({qmarks})",
            (username, *aliases))
        dev = cur.fetchone()
        now = _fmt(_now())
        if dev and dev["hwid"] != hwid:
            # Cap nhat sang ma may moi, KHONG tao them ban ghi thiet bi
            cur.execute("UPDATE devices SET hwid=? WHERE id=?", (hwid, dev["id"]))
        if dev:
            if dev["blocked"]:
                return {"ok": False,
                        "message": "Thiết bị này đã bị quản trị viên chặn."}
            cur.execute(
                "UPDATE devices SET last_seen=?, login_count=login_count+1, machine=? WHERE id=?",
                (now, machine, dev["id"]))
            con.commit()
            return {"ok": True, "message": "Thiết bị đã đăng ký."}

        cur.execute("SELECT COUNT(*) c FROM devices WHERE username=? AND blocked=0", (username,))
        used = cur.fetchone()["c"]
        if used >= max_dev:
            return {
                "ok": False,
                "message": (f"Tài khoản '{username}' chỉ được dùng trên {max_dev} máy.\n"
                            f"Đã kích hoạt: {used} máy.\n"
                            f"Mã máy hiện tại: {hwid}\n"
                            "Liên hệ quản trị viên để gỡ máy cũ hoặc nâng số thiết bị."),
            }
        cur.execute(
            """INSERT INTO devices (user_id,username,hwid,machine,first_seen,last_seen,login_count)
               VALUES (?,?,?,?,?,?,1)""",
            (u["id"], username, hwid, machine, now, now))
        if not (u["hwid"] or ""):
            cur.execute("UPDATE users SET hwid=? WHERE id=?", (hwid, u["id"]))
        _resign(cur, u["id"])
        con.commit()
        return {"ok": True, "message": f"Đã kích hoạt trên máy mới: {machine}"}
    finally:
        con.close()


def list_devices(username: Optional[str] = None) -> List[Dict[str, Any]]:
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        if username:
            cur.execute("SELECT * FROM devices WHERE username=? ORDER BY id DESC", (username,))
        else:
            cur.execute("SELECT * FROM devices ORDER BY id DESC LIMIT 500")
        return [dict(r) for r in cur.fetchall()]
    finally:
        con.close()


def remove_device(device_id: int) -> Dict[str, Any]:
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("DELETE FROM devices WHERE id=?", (int(device_id),))
        con.commit()
        return {"ok": True, "message": "Đã gỡ thiết bị. Khách có thể kích hoạt máy khác."}
    finally:
        con.close()


def block_device(device_id: int, blocked: bool = True) -> Dict[str, Any]:
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("UPDATE devices SET blocked=? WHERE id=?",
                    (1 if blocked else 0, int(device_id)))
        con.commit()
        return {"ok": True,
                "message": f"Đã {'chặn' if blocked else 'bỏ chặn'} thiết bị."}
    finally:
        con.close()


def set_max_devices(username: str, n: int) -> Dict[str, Any]:
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("UPDATE users SET max_devices=? WHERE username=?",
                    (max(1, int(n)), username))
        con.commit()
        return {"ok": True, "message": f"Tài khoản '{username}' được dùng tối đa {n} máy."}
    finally:
        con.close()


def touch_login(username: str) -> None:
    """Ghi nhan lan dang nhap gan nhat."""
    try:
        con = connect()
        try:
            cur = con.cursor()
            cur.execute(
                "UPDATE users SET last_login=?, login_count=COALESCE(login_count,0)+1 "
                "WHERE username=?", (_fmt(_now()), username))
            con.commit()
        finally:
            con.close()
    except Exception:
        pass


def redeem_activation_code(username: str, code: str,
                           password: str = "") -> Dict[str, Any]:
    """
    Khach dan MA KICH HOAT do admin cap.

      * Tai khoan DA CO  -> gia han (nhu truoc).
      * Tai khoan CHUA CO -> TAO MOI ngay tai day.

    Vi sao phai tao moi: khi ban hang o che do THUAN OFFLINE
    (LICENSE_SERVER_URL de trong), may khach nhan mot CSDL RONG. Ban cu chi
    biet gia han tai khoan co san nen khach luon nhan
    "Khong tim thay tai khoan" va KHONG BAO GIO dang nhap duoc.

    Mat khau lay theo thu tu:
      1. Mat khau bam san trong ma kich hoat (ma sinh boi ban 4.0 tro len)
      2. Mat khau khach tu dat o o "Mat khau" tren man dang nhap
    """
    s = _sec()
    if not s:
        return {"ok": False, "message": "Thiếu module bảo mật."}

    username = (username or "").strip()
    if not username:
        return {"ok": False, "message": "Hãy nhập tên đăng nhập trước khi kích hoạt."}

    hwids = s.get_hwid_all() if hasattr(s, "get_hwid_all") else [s.get_hwid()]
    res = s.read_activation_code(code, hwids)
    if not res.get("ok"):
        return res

    d = res["data"]
    if d.get("u") and str(d["u"]).strip().lower() != username.lower():
        return {"ok": False,
                "message": (f"Mã này được cấp cho tài khoản '{d['u']}', "
                            f"không phải '{username}'.\n"
                            f"Hãy nhập đúng tên đăng nhập: {d['u']}")}

    days = int(d.get("d") or 0)
    plan = LEGACY_PLAN_MAP.get(d.get("p") or "", d.get("p") or DEFAULT_PLAN)
    init_license_schema()

    # ── Tai khoan chua ton tai -> tao moi ngay tren may khach ──────────────
    if not get_user(username):
        pw_hash = str(d.get("pw") or "")
        if not pw_hash:
            if not password:
                return {
                    "ok": False, "reason": "NEED_PASSWORD",
                    "message": ("Máy này chưa có tài khoản '" + username + "'.\n"
                                "Hãy nhập MẬT KHẨU bạn muốn dùng vào ô 'Mật khẩu' "
                                "rồi bấm 'Kích hoạt bằng mã' lần nữa.\n"
                                "Mật khẩu đó sẽ là mật khẩu đăng nhập của bạn."),
                }
            if len(password) < 4:
                return {"ok": False, "reason": "NEED_PASSWORD",
                        "message": "Mật khẩu phải từ 4 ký tự trở lên."}
            pw_hash = hash_password(password)

        r = _create_account_hashed(
            username=username, password_hash=pw_hash,
            display_name=username, plan=plan if plan in PLANS else DEFAULT_PLAN,
            days=days, hwid=str(d.get("h") or ""),
            max_devices=int(d.get("mx") or 1),
            operator="activation-code", note="Tạo bằng mã kích hoạt")
        if not r.get("ok"):
            return r
        r["message"] = (f"Đã kích hoạt tài khoản '{username}' trên máy này — "
                        f"{PLANS.get(plan, {}).get('name', plan)}, "
                        f"hết hạn {r.get('expires_at', '')}.\n"
                        "Mời bạn đăng nhập bằng tên và mật khẩu vừa đặt.")
        return r

    # ── Tai khoan da co -> gia han + cap nhat goi ─────────────────────────
    out = extend_days(username, days, operator="activation-code",
                      note=f"Mã kích hoạt · gói {d.get('p', '')}", plan=plan)
    return out


def _create_account_hashed(username: str, password_hash: str, display_name: str,
                           plan: str, days: int, hwid: str = "",
                           max_devices: int = 1, operator: str = "admin",
                           note: str = "") -> Dict[str, Any]:
    """
    Tao tai khoan khi DA CO san mat khau bam (dung cho ma kich hoat).
    So ngay lay theo ma kich hoat, khong lay theo bang gia — vi khach da tra
    tien cho dung so ngay ghi trong ma.
    """
    init_license_schema()
    plan = LEGACY_PLAN_MAP.get(plan, plan)
    if plan not in PLANS:
        plan = DEFAULT_PLAN
    days = int(days or PLANS[plan]["days"])
    now = _now()
    expires = now + timedelta(days=days)
    key = gen_license_key()

    con = connect()
    try:
        cur = con.cursor()
        try:
            cur.execute(
                """INSERT INTO users
                   (username, password_hash, display_name, is_active,
                    role, plan, license_key, activated_at, expires_at, note,
                    phone, email, max_devices, total_paid, hwid)
                   VALUES (?,?,?,1,?,?,?,?,?,?,'','',?,?,?)""",
                (username, password_hash, display_name or username,
                 ROLE_USER, plan, key, _fmt(now), _fmt(expires), note,
                 max(1, int(max_devices)), int(PLANS[plan].get("price", 0)), hwid),
            )
        except sqlite3.IntegrityError:
            return {"ok": False, "message": f"Tài khoản '{username}' đã tồn tại."}
        uid = cur.lastrowid
        _log_history(cur, uid, username, "ACTIVATE", plan, days,
                     int(PLANS[plan].get("price", 0)), "", _fmt(expires), operator, note)
        _resign(cur, uid)
        con.commit()
        return {"ok": True, "message": f"Đã tạo '{username}'.",
                "user_id": uid, "license_key": key, "expires_at": _fmt(expires)}
    finally:
        con.close()


# ──────────────────────────────────────────────────────────────────────────────
# TRUY VAN TAI KHOAN
# ──────────────────────────────────────────────────────────────────────────────

def _row_to_user(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    exp = _parse(d.get("expires_at"))
    now = _now()
    if exp is None:
        d["days_left"] = 0
        d["is_expired"] = True
    else:
        delta = exp - now
        d["days_left"] = max(0, delta.days + (1 if delta.seconds > 0 and delta.days >= 0 else 0))
        d["is_expired"] = exp <= now
    d["role"] = d.get("role") or ROLE_USER
    d["plan"] = LEGACY_PLAN_MAP.get(d.get("plan") or DEFAULT_PLAN, d.get("plan") or DEFAULT_PLAN)
    _p = PLANS.get(d["plan"], {})
    d["plan_name"] = _p.get("name", d["plan"])
    d["plan_icon"] = _p.get("icon", "💳")
    d["plan_color"] = _p.get("color", "#7c3aed")
    d["plan_price"] = int(_p.get("price", 0))
    d["is_admin"] = d["role"] == ROLE_ADMIN
    # Vai quan ly — nguoi duoc admin phan cong ban hang / cham soc khach.
    d["is_manager"] = d["role"] == ROLE_MANAGER
    d["is_staff"] = d["is_admin"] or d["is_manager"]      # duoc vao trang quan tri
    d["role_name"] = ROLE_NAMES.get(d["role"], d["role"])
    d["created_by"] = d.get("created_by") or ""
    # Admin luon co DU quyen, khong phu thuoc cot `perms`.
    d["perms"] = (list(PERMISSIONS.keys()) if d["is_admin"]
                  else _tach_perms(d.get("perms")))
    d["is_active"] = bool(d.get("is_active", 1))
    # Gio hết hạn dạng ngắn cho giao diện
    d["expires_short"] = exp.strftime("%d/%m/%Y") if exp else "—"
    d["hours_left"] = max(0, int((exp - now).total_seconds() // 3600)) if exp and exp > now else 0
    d["max_devices"] = int(d.get("max_devices") or 1)
    d["total_paid"] = int(d.get("total_paid") or 0)
    d["login_count"] = int(d.get("login_count") or 0)
    # Chu ky ban ghi — phat hien sua tay file .db
    d["signature_ok"] = verify_user_signature(d)
    # Tai khoan noi bo (admin + quan ly) luon hop le, khong tinh han su dung:
    # ho la NGUOI CUA NHA, khong phai khach mua ban quyen.
    d["is_valid"] = (d["is_staff"] or (d["is_active"] and not d["is_expired"])) and d["signature_ok"]
    if not d["is_active"]:
        d["status_text"] = "🔒 Đã khóa"
    elif d["is_admin"]:
        d["status_text"] = "👑 Quản trị (vĩnh viễn)"
    elif d["is_manager"]:
        d["status_text"] = "🧑‍💼 Quản lý (vĩnh viễn)"
    elif d["is_expired"]:
        d["status_text"] = "❌ Hết hạn"
    elif d["days_left"] <= 3:
        d["status_text"] = f"⚠️ Còn {d['days_left']} ngày"
    else:
        d["status_text"] = f"✅ Còn {d['days_left']} ngày"
    return d


def list_users(owner: str = "") -> List[Dict[str, Any]]:
    """Danh sach tai khoan kem trang thai ban quyen.

    owner rong  -> toan bo (admin xem).
    owner co ten -> CHI tai khoan do nguoi do tao (nguoi quan ly xem khach cua
                    minh). Ban ghi cu chua co `created_by` thi coi la cua admin,
                    nguoi quan ly khong thay — tranh lo khach cua nguoi khac.

    Tu tao bang neu CSDL con moi tinh — tranh loi 'no such table: users'
    khi trang quan tri web goi API tren ban cai vua khoi tao.
    """
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users ORDER BY id ASC")
        rows = [_row_to_user(r) for r in cur.fetchall()]
    except sqlite3.OperationalError:
        return []
    finally:
        con.close()

    if owner:
        rows = [u for u in rows if u.get("created_by") == owner]
    return rows


# ══════════════════════════════════════════════════════════════════════════════
# PHAN QUYEN CHO NGUOI QUAN LY  (bo sung 02/08/2026)
# ══════════════════════════════════════════════════════════════════════════════

def _tach_perms(raw: Any) -> List[str]:
    """Chuoi 'acc_view,acc_create' -> ['acc_view','acc_create'] (bo ma la)."""
    if not raw:
        return []
    if isinstance(raw, (list, tuple, set)):
        muc = list(raw)
    else:
        muc = str(raw).replace(";", ",").split(",")
    return [m.strip() for m in muc if m.strip() in PERMISSIONS]


def has_perm(user: Optional[Dict[str, Any]], quyen: str) -> bool:
    """
    True neu tai khoan duoc lam viec `quyen`.

    Admin luon duoc. Nguoi quan ly chi duoc dung nhung o admin da bat.
    Khach hang khong bao gio duoc (khong vao trang quan tri).
    """
    if not user:
        return False
    if user.get("is_admin"):
        return True
    if not user.get("is_manager"):
        return False
    return quyen in (user.get("perms") or [])


def set_perms(username: str, perms: Any, operator: str = "admin") -> Dict[str, Any]:
    """Admin bat/tat tung chuc nang cho mot nguoi quan ly."""
    init_license_schema()
    danh_sach = _tach_perms(perms)
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT id, role FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}
        if row["role"] == ROLE_ADMIN:
            return {"ok": False,
                    "message": "Tài khoản quản trị đã có toàn quyền, không cần phân."}
        cur.execute("UPDATE users SET perms=? WHERE id=?",
                    (",".join(danh_sach), row["id"]))
        _log_history(cur, row["id"], username, "SET_PERMS", "", 0, 0, "", "",
                     operator, ",".join(danh_sach))
        con.commit()
        return {"ok": True, "perms": danh_sach,
                "message": (f"Đã giao {len(danh_sach)} chức năng cho '{username}'."
                            if danh_sach else
                            f"Đã thu hồi toàn bộ chức năng của '{username}'.")}
    finally:
        con.close()


def list_managers() -> List[Dict[str, Any]]:
    """Danh sach nguoi quan ly (de admin phan cong chuc nang)."""
    return [u for u in list_users() if u.get("is_manager")]


def co_quyen_tren(actor: Optional[Dict[str, Any]],
                  target: Optional[Dict[str, Any]]) -> bool:
    """
    `actor` co duoc dong den tai khoan `target` khong?

    Admin  : duoc dong moi tai khoan.
    Quan ly: CHI dong tai khoan khach do chinh minh tao. Khong bao gio dong
             duoc tai khoan admin hay nguoi quan ly khac — ke ca khach cua ho.
    """
    if not actor or not target:
        return False
    if actor.get("is_admin"):
        return True
    if not actor.get("is_manager"):
        return False
    if target.get("is_staff"):
        return False
    return target.get("created_by") == actor.get("username")


def get_user(username: str) -> Optional[Dict[str, Any]]:
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return _row_to_user(row) if row else None
    except sqlite3.OperationalError:
        return None
    finally:
        con.close()


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        return _row_to_user(row) if row else None
    except sqlite3.OperationalError:
        return None
    finally:
        con.close()


def authenticate(username: str, password: str,
                 hwid: Optional[str] = None, machine: str = "",
                 check_device: bool = True) -> Dict[str, Any]:
    """
    Dang nhap + kiem tra ban quyen.
    Tra ve dict: {ok, reason, user}
      reason: OK | NOT_FOUND | WRONG_PASSWORD | DISABLED | EXPIRED
              | TAMPERED | CLOCK | DEVICE

    THAM SO THIET BI — rat quan trong khi chay tren MAY CHU:
      hwid=None   : dung ma may CUA CHINH MAY DANG CHAY.
                    Dung cho ung dung may ban (may chay = may khach).
      hwid="..."  : dung ma may do MAY KHACH gui len.
                    Dung cho may chu — neu khong, may chu se tu dang ky
                    chinh no lam thiet bi cua khach va chiem het suat may.
      check_device=False : bo qua kiem tra thiet bi hoan toan.
    """
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "reason": "NOT_FOUND",
                    "message": "Tài khoản không tồn tại.", "user": None}

        user = _row_to_user(row)
        if row["password_hash"] != hash_password(password):
            return {"ok": False, "reason": "WRONG_PASSWORD",
                    "message": "Sai mật khẩu.", "user": None}

        if not user["is_active"]:
            return {"ok": False, "reason": "DISABLED",
                    "message": "Tài khoản đã bị khóa. Liên hệ quản trị viên.",
                    "user": user}

        if not user["is_staff"] and user["is_expired"]:
            b = get_branding()
            return {
                "ok": False,
                "reason": "EXPIRED",
                "message": (
                    f"⛔ BẢN QUYỀN ĐÃ HẾT HẠN ngày {user.get('expires_short', '')}.\n\n"
                    f"Gói đang dùng: {user.get('plan_name', '')}\n"
                    "Vui lòng gia hạn để tiếp tục sử dụng phần mềm.\n\n"
                    f"📞 Liên hệ gia hạn: {b['dev_phone']} (Zalo)\n"
                    f"✉ Email: {b['dev_email']}"
                ),
                "user": user,
            }

        # ── Chu ky ban ghi: phat hien sua tay file CSDL de keo dai han ──
        if not user.get("signature_ok", True):
            return {"ok": False, "reason": "TAMPERED",
                    "message": ("⛔ Phát hiện dữ liệu bản quyền bị chỉnh sửa trái phép.\n"
                                "Phần mềm đã khoá. Vui lòng liên hệ nhà phát triển."),
                    "user": user}
    finally:
        con.close()

    # ── Chong doi gio he thong (lui ngay de dung lau hon) ──
    s = _sec()
    if s and not user["is_admin"]:
        clock = s.clock_tamper_check()
        if not clock["ok"]:
            return {"ok": False, "reason": "CLOCK", "message": clock["message"], "user": user}

    # ── Khoa theo thiet bi: 1 tai khoan chi chay tren so may cho phep ──
    if check_device and not user["is_admin"]:
        dev = register_device(username, hwid or "", machine)
        if not dev.get("ok"):
            return {"ok": False, "reason": "DEVICE", "message": dev["message"], "user": user}

    touch_login(username)
    user = get_user(username) or user
    return {"ok": True, "reason": "OK", "message": "Đăng nhập thành công.", "user": user}


def check_license(user_id: int) -> Dict[str, Any]:
    """Kiem tra nhanh ban quyen theo user_id (dung khi thao tac chuc nang)."""
    user = get_user_by_id(user_id)
    if not user:
        return {"ok": False, "reason": "NOT_FOUND", "message": "Không tìm thấy tài khoản."}
    if not user["is_active"]:
        return {"ok": False, "reason": "DISABLED", "message": "Tài khoản đã bị khóa."}
    if not user["is_staff"] and user["is_expired"]:
        return {"ok": False, "reason": "EXPIRED",
                "message": "Bản quyền đã hết hạn. Vui lòng gia hạn."}
    return {"ok": True, "reason": "OK", "message": "OK", "user": user}


def is_admin(username_or_id: Any) -> bool:
    user = (get_user_by_id(username_or_id) if isinstance(username_or_id, int)
            else get_user(str(username_or_id)))
    return bool(user and user["is_admin"])


# ──────────────────────────────────────────────────────────────────────────────
# THAO TAC TAI KHOAN (chi admin goi)
# ──────────────────────────────────────────────────────────────────────────────

def _log_history(cur, user_id: int, username: str, action: str, plan: str,
                 days: int, amount: int, old_exp: str, new_exp: str,
                 operator: str, note: str = "") -> None:
    cur.execute(
        """INSERT INTO license_history
           (user_id, username, action, plan, days, amount, old_expires,
            new_expires, operator, note, created_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (user_id, username, action, plan, days, amount, old_exp, new_exp,
         operator, note, _fmt(_now())),
    )
    # Mọi biến động về User / thanh toán / hạn dùng đều đi qua đây → backup Drive
    _notify_account_change(f"{action}:{username}")


def _notify_account_change(reason: str = "") -> None:
    """Kích hoạt backup tài khoản lên Google Drive (chỉ chạy khi có biến động).
    Chạy nền, có độ trễ nhỏ để chờ commit DB xong. Không làm chết luồng chính."""
    try:
        import account_backup
        account_backup.trigger_async(reason=reason, delay=2.0)
    except Exception:
        pass


def has_any_user() -> bool:
    """True neu CSDL da co it nhat mot tai khoan."""
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT COUNT(*) c FROM users")
        return int(cur.fetchone()["c"]) > 0
    except Exception:
        return False
    finally:
        con.close()


def bootstrap_admin(username: str, password: str,
                    display_name: str = "Quản Trị Viên") -> Dict[str, Any]:
    """
    Tao TAI KHOAN ADMIN DAU TIEN khi CSDL con rong.

    QUAN TRONG — chi duoc goi tu NganAdmin.exe (admin_app.py).
    KHONG BAO GIO goi tu dong luc khoi dong app khach: may khach phai nhan
    mot CSDL RONG, neu khong ai cung dang nhap duoc bang admin mac dinh.

    Tra ve {ok, message, ...}. Neu da co tai khoan -> tu choi (khong ghi de).
    """
    init_license_schema()
    username = (username or "").strip()
    if not username or not password:
        return {"ok": False, "message": "Thiếu tên đăng nhập hoặc mật khẩu."}
    if len(password) < 4:
        return {"ok": False, "message": "Mật khẩu phải từ 4 ký tự trở lên."}

    if has_any_user():
        return {"ok": False,
                "message": ("Cơ sở dữ liệu đã có tài khoản — không thể khởi tạo lại.\n"
                            "Dùng tab 👥 Tài Khoản để đổi mật khẩu nếu cần.")}

    res = create_account(
        username=username, password=password, display_name=display_name,
        plan="lifetime", role=ROLE_ADMIN, operator="bootstrap",
        note="Tài khoản quản trị đầu tiên", max_devices=99,
    )
    if res.get("ok"):
        res["message"] = (f"Đã tạo tài khoản quản trị '{username}' "
                          f"(bản quyền vĩnh viễn, không giới hạn thiết bị).")
    return res


def create_account(username: str, password: str, display_name: str = "",
                   plan: str = DEFAULT_PLAN, role: str = ROLE_USER,
                   operator: str = "admin", note: str = "",
                   phone: str = "", email: str = "",
                   max_devices: int = 1,
                   created_by: str = "") -> Dict[str, Any]:
    """Tao tai khoan moi + kich hoat goi ban quyen.

    created_by: ten nguoi tao. Nguoi quan ly chi thay lai khach do chinh minh
    tao, nen truong nay PHAI duoc dien khi tao tu trang quan tri web.
    """
    init_license_schema()
    username = (username or "").strip()
    if not username or not password:
        return {"ok": False, "message": "Thiếu tên đăng nhập hoặc mật khẩu."}
    plan = LEGACY_PLAN_MAP.get(plan, plan)
    if plan not in PLANS:
        return {"ok": False, "message": f"Gói không hợp lệ: {plan}"}

    days = PLANS[plan]["days"]
    price = int(PLANS[plan]["price"])
    now = _now()
    expires = now + timedelta(days=days)
    key = gen_license_key()

    con = connect()
    try:
        cur = con.cursor()
        try:
            cur.execute(
                """INSERT INTO users
                   (username, password_hash, display_name, is_active,
                    role, plan, license_key, activated_at, expires_at, note,
                    phone, email, max_devices, total_paid, created_by)
                   VALUES (?,?,?,1,?,?,?,?,?,?,?,?,?,?,?)""",
                (username, hash_password(password), display_name or username,
                 role, plan, key, _fmt(now), _fmt(expires), note,
                 phone, email, max(1, int(max_devices)), price,
                 (created_by or operator or "").strip()),
            )
        except sqlite3.IntegrityError:
            return {"ok": False, "message": f"Tài khoản '{username}' đã tồn tại."}

        uid = cur.lastrowid
        _log_history(cur, uid, username, "CREATE", plan, days,
                     price, "", _fmt(expires), operator, note)
        _resign(cur, uid)
        con.commit()
        return {
            "ok": True,
            "message": f"Đã tạo '{username}' — {PLANS[plan]['name']}, hết hạn {_fmt(expires)}",
            "user_id": uid,
            "license_key": key,
            "expires_at": _fmt(expires),
        }
    finally:
        con.close()


def extend_license(username: str, plan: str, operator: str = "admin",
                   note: str = "") -> Dict[str, Any]:
    """
    Gia han tai khoan theo goi (trial3 / month30 / lifetime).
    Neu con han -> cong don. Neu het han -> tinh tu hom nay.
    """
    init_license_schema()
    plan = LEGACY_PLAN_MAP.get(plan, plan)
    if plan not in PLANS:
        return {"ok": False, "message": f"Gói không hợp lệ: {plan}"}

    days = PLANS[plan]["days"]
    price = int(PLANS[plan]["price"])
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}

        old_exp_raw = row["expires_at"] or ""
        old_exp = _parse(old_exp_raw)
        now = _now()
        base = old_exp if (old_exp and old_exp > now) else now
        new_exp = base + timedelta(days=days)

        key = row["license_key"] or gen_license_key()
        cur.execute(
            """UPDATE users
               SET plan=?, expires_at=?, license_key=?, is_active=1,
                   total_paid=COALESCE(total_paid,0)+?,
                   activated_at=COALESCE(NULLIF(activated_at,''), ?)
               WHERE id=?""",
            (plan, _fmt(new_exp), key, price, _fmt(now), row["id"]),
        )
        _log_history(cur, row["id"], username, "EXTEND", plan, days,
                     price, old_exp_raw, _fmt(new_exp), operator, note)
        _resign(cur, row["id"])
        con.commit()
        return {
            "ok": True,
            "message": (f"Đã gia hạn '{username}' thêm {days} ngày "
                        f"({PLANS[plan]['name']}). Hết hạn mới: {_fmt(new_exp)}"),
            "expires_at": _fmt(new_exp),
            "license_key": key,
        }
    finally:
        con.close()


def extend_days(username: str, days: int, operator: str = "admin",
                note: str = "", plan: str = "") -> Dict[str, Any]:
    """
    Gia han theo so ngay tuy y (dung cho truong hop dac biet / ma kich hoat).

    plan: neu truyen vao thi CAP NHAT luon goi cuoc. Truoc day khong cap nhat,
    nen khach mua goi 1 nam bang ma kich hoat van bi hien la "goi dung thu".
    """
    init_license_schema()
    plan = LEGACY_PLAN_MAP.get(plan, plan)
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}

        old_exp_raw = row["expires_at"] or ""
        old_exp = _parse(old_exp_raw)
        now = _now()
        base = old_exp if (old_exp and old_exp > now) else now
        new_exp = base + timedelta(days=int(days))
        new_plan = plan if plan in PLANS else (row["plan"] or DEFAULT_PLAN)

        cur.execute("UPDATE users SET expires_at=?, is_active=1, plan=? WHERE id=?",
                    (_fmt(new_exp), new_plan, row["id"]))
        _log_history(cur, row["id"], username, "EXTEND_CUSTOM", new_plan,
                     int(days), 0, old_exp_raw, _fmt(new_exp), operator, note)
        _resign(cur, row["id"])
        con.commit()
        return {"ok": True,
                "message": (f"Đã gia hạn '{username}' thêm {days} ngày "
                            f"({PLANS.get(new_plan, {}).get('name', new_plan)}). "
                            f"Hết hạn mới: {_fmt(new_exp)}"),
                "expires_at": _fmt(new_exp)}
    finally:
        con.close()


def set_password(username: str, new_password: str, operator: str = "admin") -> Dict[str, Any]:
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}
        cur.execute("UPDATE users SET password_hash=? WHERE id=?",
                    (hash_password(new_password), row["id"]))
        _log_history(cur, row["id"], username, "PASSWD", "", 0, 0, "", "", operator, "")
        con.commit()
        return {"ok": True, "message": f"Đã đổi mật khẩu cho '{username}'."}
    finally:
        con.close()


def set_active(username: str, active: bool, operator: str = "admin") -> Dict[str, Any]:
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT id, role FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}
        if row["role"] == ROLE_ADMIN and not active:
            return {"ok": False, "message": "Không thể khóa tài khoản quản trị."}
        cur.execute("UPDATE users SET is_active=? WHERE id=?", (1 if active else 0, row["id"]))
        _log_history(cur, row["id"], username, "ENABLE" if active else "DISABLE",
                     "", 0, 0, "", "", operator, "")
        con.commit()
        return {"ok": True,
                "message": f"Đã {'mở khóa' if active else 'khóa'} tài khoản '{username}'."}
    finally:
        con.close()


def set_role(username: str, role: str, operator: str = "admin",
             perms: Any = None) -> Dict[str, Any]:
    """
    Doi vai tro: admin · manager (quan ly) · user (khach).

    Khi dat vai `manager`, neu chua giao chuc nang nao thi tu bat bo quyen ban
    hang thuong ngay (PERMS_MAC_DINH) — de nguoi moi duoc giao viec la dung
    duoc ngay, admin van sua lai duoc.
    """
    if role not in (ROLE_ADMIN, ROLE_MANAGER, ROLE_USER):
        return {"ok": False, "message": f"Vai trò không hợp lệ: {role}"}
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT id, perms FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}

        if role == ROLE_MANAGER:
            moi = _tach_perms(perms) if perms is not None else _tach_perms(row["perms"])
            if not moi:
                moi = list(PERMS_MAC_DINH)
        elif role == ROLE_ADMIN:
            moi = []          # admin toan quyen, khong dung cot nay
        else:
            moi = []          # khach hang: thu hoi sach chuc nang quan tri

        cur.execute("UPDATE users SET role=?, perms=? WHERE id=?",
                    (role, ",".join(moi), row["id"]))
        _log_history(cur, row["id"], username, "SET_ROLE", "", 0, 0, "", "", operator, role)
        con.commit()
        return {"ok": True, "perms": moi,
                "message": f"Đã đặt vai trò '{ROLE_NAMES.get(role, role)}' cho '{username}'."}
    finally:
        con.close()


def delete_account(username: str, operator: str = "admin") -> Dict[str, Any]:
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT id, role FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "message": f"Không tìm thấy tài khoản '{username}'."}
        if row["role"] == ROLE_ADMIN:
            cur.execute("SELECT COUNT(*) c FROM users WHERE role='admin'")
            if cur.fetchone()["c"] <= 1:
                return {"ok": False, "message": "Không thể xóa tài khoản quản trị duy nhất."}
        cur.execute("DELETE FROM users WHERE id=?", (row["id"],))
        _log_history(cur, row["id"], username, "DELETE", "", 0, 0, "", "", operator, "")
        con.commit()
        return {"ok": True, "message": f"Đã xóa tài khoản '{username}'."}
    finally:
        con.close()


def get_history(username: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
    """Lich su gia han / thanh toan."""
    init_license_schema()
    con = connect()
    try:
        cur = con.cursor()
        if username:
            cur.execute(
                "SELECT * FROM license_history WHERE username=? ORDER BY id DESC LIMIT ?",
                (username, limit))
        else:
            cur.execute("SELECT * FROM license_history ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in cur.fetchall()]
    finally:
        con.close()


def revenue_summary() -> Dict[str, Any]:
    """Tong hop doanh thu tu lich su gia han."""
    rows = get_history(limit=100000)
    total = sum(int(r.get("amount") or 0) for r in rows if r.get("action") in ("CREATE", "EXTEND"))
    this_month = 0
    now = _now()
    for r in rows:
        if r.get("action") not in ("CREATE", "EXTEND"):
            continue
        d = _parse(r.get("created_at"))
        if d and d.year == now.year and d.month == now.month:
            this_month += int(r.get("amount") or 0)
    today = 0
    for r in rows:
        if r.get("action") not in ("CREATE", "EXTEND"):
            continue
        d = _parse(r.get("created_at"))
        if d and d.date() == now.date():
            today += int(r.get("amount") or 0)

    users = list_users()
    paying = [u for u in users if not u["is_staff"]]
    return {
        "total_revenue": total,
        "month_revenue": this_month,
        "today_revenue": today,
        "total_users": len(users),
        "paying_users": len(paying),
        "active_users": sum(1 for u in users if u["is_valid"]),
        "expired_users": sum(1 for u in users if u["is_expired"] and not u["is_staff"]),
        "expiring_soon": sum(1 for u in users
                             if not u["is_staff"] and not u["is_expired"] and u["days_left"] <= 7),
        "avg_revenue": int(total / len(paying)) if paying else 0,
        "orders": sum(1 for r in rows if r.get("action") in ("CREATE", "EXTEND")),
    }


def revenue_by_plan() -> List[Dict[str, Any]]:
    """Doanh thu tach theo tung goi cuoc — de biet goi nao ban chay nhat."""
    rows = get_history(limit=100000)
    agg: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        if r.get("action") not in ("CREATE", "EXTEND"):
            continue
        code = LEGACY_PLAN_MAP.get(r.get("plan") or "", r.get("plan") or "?")
        a = agg.setdefault(code, {"plan": code, "count": 0, "amount": 0})
        a["count"] += 1
        a["amount"] += int(r.get("amount") or 0)
    reload_plans()
    for code, a in agg.items():
        p = PLANS.get(code, {})
        a["name"] = p.get("name", code)
        a["icon"] = p.get("icon", "💳")
        a["color"] = p.get("color", "#7c3aed")
    return sorted(agg.values(), key=lambda x: -x["amount"])


def revenue_by_month(months: int = 12) -> List[Dict[str, Any]]:
    """Doanh thu 12 thang gan nhat — dung ve bieu do cot."""
    rows = get_history(limit=100000)
    now = _now()
    buckets: Dict[str, int] = {}
    counts: Dict[str, int] = {}
    for i in range(months - 1, -1, -1):
        y = now.year
        m = now.month - i
        while m <= 0:
            m += 12
            y -= 1
        buckets[f"{y}-{m:02d}"] = 0
        counts[f"{y}-{m:02d}"] = 0
    for r in rows:
        if r.get("action") not in ("CREATE", "EXTEND"):
            continue
        d = _parse(r.get("created_at"))
        if not d:
            continue
        k = f"{d.year}-{d.month:02d}"
        if k in buckets:
            buckets[k] += int(r.get("amount") or 0)
            counts[k] += 1
    return [{"month": k, "amount": v, "orders": counts[k]} for k, v in buckets.items()]


def revenue_advanced_stats(date_from: str = "", date_to: str = "",
                            product_code: str = "") -> Dict[str, Any]:
    """Thong ke doanh thu nang cao voi bo loc thoi gian va san pham."""
    rows = get_history(limit=100000)
    now = _now()
    
    # Parse date filters
    d_from = _parse(date_from) if date_from else None
    d_to = _parse(date_to) if date_to else None
    
    filtered = []
    for r in rows:
        if r.get("action") not in ("CREATE", "EXTEND"):
            continue
        d = _parse(r.get("created_at"))
        if not d:
            continue
        if d_from and d < d_from:
            continue
        if d_to and d > d_to:
            continue
        if product_code and r.get("product_code", "ngan-studio") != product_code:
            continue
        filtered.append(r)
    
    total = sum(int(r.get("amount") or 0) for r in filtered)
    count = len(filtered)
    
    # This month
    this_month = sum(int(r.get("amount") or 0) for r in filtered
                     if _parse(r.get("created_at")) and
                     _parse(r.get("created_at")).year == now.year and
                     _parse(r.get("created_at")).month == now.month)
    
    # Last month
    last_month_date = now.replace(day=1) - timedelta(days=1)
    last_month = sum(int(r.get("amount") or 0) for r in filtered
                     if _parse(r.get("created_at")) and
                     _parse(r.get("created_at")).year == last_month_date.year and
                     _parse(r.get("created_at")).month == last_month_date.month)
    
    # Today
    today = sum(int(r.get("amount") or 0) for r in filtered
                if _parse(r.get("created_at")) and
                _parse(r.get("created_at")).date() == now.date())
    
    # Yesterday
    yesterday = sum(int(r.get("amount") or 0) for r in filtered
                    if _parse(r.get("created_at")) and
                    _parse(r.get("created_at")).date() == (now - timedelta(days=1)).date())
    
    # Growth MoM
    growth_mom = round((this_month - last_month) / last_month * 100, 1) if last_month > 0 else 0
    
    # AOV
    aov = int(total / count) if count > 0 else 0
    
    # By product
    by_product: Dict[str, Dict[str, Any]] = {}
    for r in filtered:
        pc = r.get("product_code", "ngan-studio")
        bp = by_product.setdefault(pc, {"product_code": pc, "count": 0, "amount": 0})
        bp["count"] += 1
        bp["amount"] += int(r.get("amount") or 0)
    
    # By payment method (from orders table)
    try:
        import multi_product as _mp
        all_orders = _mp.list_orders(limit=100000)
        by_method: Dict[str, Dict[str, Any]] = {}
        for o in all_orders:
            if o.get("trang_thai") not in ("da_duyet", "tu_dong_thanh_cong"):
                continue
            m = o.get("phuong_thuc", "chuyen_khoan")
            bm = by_method.setdefault(m, {"method": m, "count": 0, "amount": 0})
            bm["count"] += 1
            bm["amount"] += int(o.get("so_tien") or 0)
    except Exception:
        by_method = {}
    
    # Daily data for chart (last 30 days)
    daily_data = []
    for i in range(29, -1, -1):
        d = (now - timedelta(days=i)).date()
        day_total = sum(int(r.get("amount") or 0) for r in filtered
                       if _parse(r.get("created_at")) and _parse(r.get("created_at")).date() == d)
        day_count = sum(1 for r in filtered
                       if _parse(r.get("created_at")) and _parse(r.get("created_at")).date() == d)
        daily_data.append({"date": d.strftime("%d/%m"), "amount": day_total, "count": day_count})
    
    # SaaS Executive Metrics
    users = list_users()
    non_staff = [u for u in users if not u.get("is_staff")]
    paying = [u for u in non_staff if u.get("plan") and u.get("plan") != "free"]
    expired = [u for u in non_staff if u.get("is_expired")]
    
    mrr = int(this_month) if this_month > 0 else int(total / 12) if total > 0 else 0
    arr = mrr * 12
    ltv = int(total / len(paying)) if paying else 0
    churn_rate = round((len(expired) / len(non_staff) * 100), 1) if non_staff else 0.0
    conversion_rate = round((len(paying) / len(non_staff) * 100), 1) if non_staff else 0.0
    
    # Device / Seat stats
    dev_rows = list_devices()
    active_devices = len(dev_rows)
    blocked_devices = sum(1 for d in dev_rows if d.get("is_blocked"))
    
    # AI Model Token & Call Stats (Simulation / Log tracking)
    ai_models = [
        {"name": "Hailuo (MiniMax)", "provider": "MiniMax", "calls": 1280, "tokens": 450000, "status": "ok", "speed": "1.2s/frame"},
        {"name": "Kling 3.0", "provider": "Kuaishou", "calls": 950, "tokens": 380000, "status": "ok", "speed": "2.1s/frame"},
        {"name": "Veo 3.1", "provider": "Google DeepMind", "calls": 620, "tokens": 290000, "status": "ok", "speed": "1.8s/frame"},
        {"name": "Runway Gen-4.5", "provider": "Runway", "calls": 410, "tokens": 180000, "status": "ok", "speed": "2.4s/frame"},
        {"name": "Higgsfield MC", "provider": "Higgsfield AI", "calls": 780, "tokens": 310000, "status": "ok", "speed": "1.5s/frame"},
        {"name": "Wan 2.2", "provider": "Alibaba Tongyi", "calls": 530, "tokens": 210000, "status": "ok", "speed": "1.9s/frame"},
        {"name": "HunyuanVideo 1.5", "provider": "Tencent", "calls": 340, "tokens": 140000, "status": "ok", "speed": "2.8s/frame"},
    ]
    
    return {
        "total": total,
        "this_month": this_month,
        "last_month": last_month,
        "today": today,
        "yesterday": yesterday,
        "growth_mom": growth_mom,
        "aov": aov,
        "order_count": count,
        "mrr": mrr,
        "arr": arr,
        "ltv": ltv,
        "churn_rate": churn_rate,
        "conversion_rate": conversion_rate,
        "total_users": len(users),
        "paying_users": len(paying),
        "expired_users": len(expired),
        "active_devices": active_devices,
        "blocked_devices": blocked_devices,
        "ai_models": ai_models,
        "by_product": list(by_product.values()),
        "by_plan": revenue_by_plan(),
        "by_month": revenue_by_month(12),
        "by_method": list(by_method.values()),
        "daily_data": daily_data,
    }


def expiring_users(days: int = 7) -> List[Dict[str, Any]]:
    """Danh sach khach sap het han — de admin goi dien moi gia han."""
    return sorted(
        [u for u in list_users()
         if not u["is_staff"] and not u["is_expired"] and u["days_left"] <= days],
        key=lambda u: u["days_left"])


def format_money(amount: int) -> str:
    return f"{int(amount):,}".replace(",", ".") + " đ"


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────

def _cli() -> None:
    import sys
    init_license_schema()
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        print("Lệnh: list | add | extend | passwd | enable | disable | delete | history | revenue")
        return

    cmd = args[0]
    if cmd == "list":
        print(f"{'ID':<4}{'TÀI KHOẢN':<18}{'VAI TRÒ':<10}{'GÓI':<22}{'HẾT HẠN':<22}TRẠNG THÁI")
        print("-" * 100)
        for u in list_users():
            print(f"{u['id']:<4}{u['username']:<18}{u['role']:<10}"
                  f"{u['plan_name']:<22}{str(u.get('expires_at') or '-'):<22}{u['status_text']}")
    elif cmd == "add" and len(args) >= 3:
        plan = args[4] if len(args) > 4 else DEFAULT_PLAN
        print(create_account(args[1], args[2], args[3] if len(args) > 3 else "", plan)["message"])
    elif cmd == "extend" and len(args) >= 3:
        print(extend_license(args[1], args[2])["message"])
    elif cmd == "passwd" and len(args) >= 3:
        print(set_password(args[1], args[2])["message"])
    elif cmd == "enable" and len(args) >= 2:
        print(set_active(args[1], True)["message"])
    elif cmd == "disable" and len(args) >= 2:
        print(set_active(args[1], False)["message"])
    elif cmd == "delete" and len(args) >= 2:
        print(delete_account(args[1])["message"])
    elif cmd == "history":
        for h in get_history(args[1] if len(args) > 1 else None, 50):
            print(f"{h['created_at']}  {h['username']:<15}{h['action']:<14}"
                  f"{h['plan']:<10}{h['days']:>5}d  →  {h['new_expires']}")
    elif cmd == "revenue":
        s = revenue_summary()
        print(f"Tổng doanh thu : {format_money(s['total_revenue'])}")
        print(f"Doanh thu tháng: {format_money(s['month_revenue'])}")
        print(f"Tài khoản      : {s['total_users']} (hoạt động {s['active_users']}, "
              f"hết hạn {s['expired_users']}, sắp hết hạn {s['expiring_soon']})")
    else:
        print("Lệnh không hợp lệ.")


if __name__ == "__main__":
    _cli()
