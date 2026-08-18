#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/paths.py — BAN RUT GON CHO MAY CHU WEB

`license_manager.py` va `security_core.py` duoc chep NGUYEN VAN tu ban desktop
(de chu ky HMAC va cach bam mat khau giong het nhau). Ca hai deu goi:

        import paths as _paths
        DB_PATH  = _paths.db_path()
        DATA_DIR = _paths.data_dir()

Ban desktop ghi vao %LOCALAPPDATA%\\NganStudio. Tren may chu Linux/cPanel thi
khong co duong dan do, nen file nay thay the: moi thu ghi vao thu muc `data/`
canh ma nguon (hoac duong dan dat trong bien moi truong NGAN_DATA_DIR).

QUAN TRONG: giu nguyen ten ham va gia tri tra ve, khong doi.
"""

from __future__ import annotations

import os
from pathlib import Path

# Thu muc goc cua ung dung web (deploy_web/)
APP_DIR = Path(__file__).resolve().parent.parent

# Cho phep dat CSDL ra ngoai web root — an toan hon tren shared hosting,
# vi thu muc public_html co the bi truy cap truc tiep qua trinh duyet.
_env = os.environ.get("NGAN_DATA_DIR", "").strip()
_DATA_DIR = Path(_env) if _env else (APP_DIR / "data")

try:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    # Host chan tao thu muc -> lui ve thu muc tam de app khong chet han
    import tempfile
    _DATA_DIR = Path(tempfile.gettempdir()) / "ngan_data"
    _DATA_DIR.mkdir(parents=True, exist_ok=True)


def app_data_dir() -> Path:
    return _DATA_DIR


def data_dir() -> Path:
    return _DATA_DIR


def db_path() -> Path:
    """File CSDL SQLite dung chung (users, plans, devices, sessions...)."""
    return _DATA_DIR / "ngan_video.db"


def license_ticket_path() -> Path:
    """Khong dung tren may chu, giu de tuong thich chu ky ham."""
    return _DATA_DIR / "license.dat"


def logs_dir() -> Path:
    d = _DATA_DIR / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def migrate_legacy_data() -> None:
    """Ban desktop dung ham nay de doi cho CSDL. Tren may chu: khong can lam gi."""
    return None
