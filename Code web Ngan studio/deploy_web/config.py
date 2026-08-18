#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
config.py — CAU HINH MAY CHU QUAN TRI + BAN QUYEN

Moi thu deu co gia tri mac dinh hop ly, chay duoc ngay khong can sua.
Muon doi thi dat BIEN MOI TRUONG trong cPanel (Setup Python App -> Environment
variables), KHONG sua truc tiep file nay de lan cap nhat sau khong bi ghi de.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# ── Thu muc du lieu (CSDL, khoa bi mat, log) ─────────────────────────────────
_env_data = os.environ.get("NGAN_DATA_DIR", "").strip()
DATA_DIR = Path(_env_data) if _env_data else (BASE_DIR / "data")
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _persistent_secret(name: str) -> str:
    """
    Doc khoa bi mat tu bien moi truong; neu chua co thi sinh ngau nhien va luu
    vao file de lan khoi dong sau van dung khoa cu (khong lam dang xuat toan bo).
    """
    env = os.environ.get(name, "").strip()
    if env:
        return env
    f = DATA_DIR / f".{name.lower()}"
    try:
        if f.exists():
            v = f.read_text(encoding="utf-8").strip()
            if v:
                return v
        v = secrets.token_urlsafe(48)
        f.write_text(v, encoding="utf-8")
        try:
            os.chmod(f, 0o600)
        except Exception:
            pass
        return v
    except Exception:
        # Khong ghi duoc file -> dung khoa tam (moi lan khoi dong se khac)
        return secrets.token_urlsafe(48)


# ── Khoa bi mat ──────────────────────────────────────────────────────────────
SECRET_KEY = _persistent_secret("NGAN_SECRET_KEY")   # ky cookie trang quan tri
JWT_SECRET = _persistent_secret("NGAN_JWT_SECRET")   # ky token cho phan mem khach
JWT_ALGORITHM = "HS256"
JWT_HOURS = 24

# ── Ten mien / thuong hieu ───────────────────────────────────────────────────
SITE_NAME = os.environ.get("NGAN_SITE_NAME", "NGAN AI STUDIO")
SITE_DOMAIN = os.environ.get("NGAN_SITE_DOMAIN", "plasformngan.site")

# ══════════════════════════════════════════════════════════════════════════════
# HE THONG "1 TAI KHOAN = 1 PHIEN"
# ══════════════════════════════════════════════════════════════════════════════
#
# Phan mem khach diem danh (heartbeat) moi HEARTBEAT_SECONDS giay.
# Phien khong diem danh qua SESSION_TIMEOUT giay bi coi la da chet.
#
# VI SAO PHAI CO TIMEOUT: neu khach mat dien hoac phan mem bi treo, phien cu
# van con "song" trong CSDL. Khong co timeout thi khach KHONG DANG NHAP LAI
# DUOC cho toi khi ban vao xoa tay. Timeout = 3 nhip diem danh bi lo.
#
HEARTBEAT_SECONDS = int(os.environ.get("NGAN_HEARTBEAT_SECONDS", "15"))
SESSION_TIMEOUT = int(os.environ.get("NGAN_SESSION_TIMEOUT", "45"))

# ── CƠ CHẾ 1 TÀI KHOẢN = 1 MÁY DUY NHẤT (TỰ ĐỘNG THOÁT MÁY THỨ NHẤT) ────────
#
# Khi máy 2 đăng nhập -> Thu hồi phiên máy 1 ngay lập tức (R_KICKED).
# Máy 1 gửi heartbeat định kỳ (15s) sẽ nhận mã 409 KICKED và tự động đóng phần mềm.
# Đảm bảo tài khoản cấp ra chỉ chạy được trên ĐÚNG 1 MÁY TẠI MỘT THỜI ĐIỂM.
#
SINGLE_SESSION_STRICT = os.environ.get(
    "NGAN_SINGLE_SESSION_STRICT", "0") not in ("0", "false", "False")

# Cho phép máy sau tự động chiếm quyền & đẩy máy trước ra
AUTO_KICK_FIRST_MACHINE = True
ASK_BEFORE_KICK = False

# ── Ve dung ngoai tuyen (offline) ────────────────────────────────────────────
# So ngay toi da may khach duoc dung bang "ve" luu trong may khi mat mang.
# Giam tu 3 xuong 1 de thu hep ke ho chay song song bang cach rut day mang.
OFFLINE_GRACE_DAYS = int(os.environ.get("NGAN_OFFLINE_GRACE_DAYS", "1"))

# ══════════════════════════════════════════════════════════════════════════════
# CHE DO KHAN CAP
# ══════════════════════════════════════════════════════════════════════════════
#
# Binh thuong phan mem BAT BUOC online. Neu may chu nay sap, khach se khong lam
# viec duoc. Bat cong tac nay len de phan mem chap nhan "ma khan cap" do ban
# cap tay, cho khach chay tam EMERGENCY_HOURS gio.
#
EMERGENCY_ENABLED = os.environ.get("NGAN_EMERGENCY_ENABLED", "1") not in ("0", "false", "False")
EMERGENCY_HOURS = int(os.environ.get("NGAN_EMERGENCY_HOURS", "24"))

# ── Gioi han dang nhap sai (chong do mat khau) ───────────────────────────────
LOGIN_MAX_FAILS = int(os.environ.get("NGAN_LOGIN_MAX_FAILS", "8"))
LOGIN_BLOCK_MINUTES = int(os.environ.get("NGAN_LOGIN_BLOCK_MINUTES", "15"))

# ── Khac ─────────────────────────────────────────────────────────────────────
DEBUG = os.environ.get("NGAN_DEBUG", "0") in ("1", "true", "True")
TIMEZONE_LABEL = "GMT+7"
