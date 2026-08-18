#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/db_compat.py — TU DO CHE DO GHI CSDL PHU HOP VOI HOSTING

VAN DE THAT DA GAP:
    `license_manager.connect()` cua ban desktop luon dat `PRAGMA journal_mode=WAL`.
    WAL can he thong tep ho tro anh xa bo nho dung chung (shared memory mapping).
    Tren MOT SO shared hosting, thu muc home duoc gan qua NFS hoac he thong tep
    mang -> WAL that bai voi loi:

        sqlite3.OperationalError: disk I/O error

    Loi nay xay ra ngay luc tao bang, lam ca trang bao 500 va rat kho doan
    nguyen nhan vi thong bao khong he nhac toi WAL.

    (Da tai hien duoc loi nay tren chinh moi truong kiem thu: WAL va DELETE
     deu hong, TRUNCATE va PERSIST chay binh thuong.)

CACH XU LY:
    Do thu lan luot WAL -> TRUNCATE -> PERSIST -> DELETE, lay che do dau tien
    ghi duoc that su (co tao bang va ghi du lieu), roi thay the ham
    `license_manager.connect` bang ban dung che do do.

    Ket qua ghi vao data/.journal_mode de lan sau khoi do lai.

Goi mot lan luc khoi dong app:  db_compat.apply()
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import license_manager as lic

# Thu tu uu tien: WAL nhanh nhat va cho phep doc-ghi song song tot nhat
_MODES = ("WAL", "TRUNCATE", "PERSIST", "DELETE")

_chosen: str = ""


def _probe(mode: str, db: Path) -> bool:
    """Thu ghi that su bang che do `mode`. True neu chay duoc."""
    try:
        con = sqlite3.connect(str(db), timeout=10)
        try:
            con.execute(f"PRAGMA journal_mode={mode};")
            con.execute("CREATE TABLE IF NOT EXISTS _probe_compat (x TEXT)")
            con.execute("INSERT INTO _probe_compat VALUES ('ok')")
            con.commit()
            con.execute("DROP TABLE IF EXISTS _probe_compat")
            con.commit()
            return True
        finally:
            con.close()
    except Exception:
        return False


def detect(force: bool = False) -> str:
    """Tra ve che do ghi dung duoc. Nho ket qua vao data/.journal_mode."""
    global _chosen
    if _chosen and not force:
        return _chosen

    db = Path(lic.DB_PATH)
    db.parent.mkdir(parents=True, exist_ok=True)
    cache = db.parent / ".journal_mode"

    if not force and cache.exists():
        try:
            v = cache.read_text(encoding="utf-8").strip().upper()
            if v in _MODES:
                _chosen = v
                return v
        except Exception:
            pass

    for mode in _MODES:
        if _probe(mode, db):
            _chosen = mode
            break
    else:
        # Khong che do nao ghi duoc -> thu muc khong co quyen ghi
        _chosen = "DELETE"

    try:
        cache.write_text(_chosen, encoding="utf-8")
    except Exception:
        pass
    return _chosen


def apply() -> str:
    """
    Thay `license_manager.connect` bang ban dung che do ghi da do duoc.

    `sessions.py` goi `lic.connect()` luc chay chu khong giu tham chieu, nen
    thay o day la moi noi deu dung theo.
    """
    mode = detect()

    def connect() -> sqlite3.Connection:
        con = sqlite3.connect(str(lic.DB_PATH), timeout=15)
        con.row_factory = sqlite3.Row
        try:
            con.execute(f"PRAGMA journal_mode={mode};")
            con.execute("PRAGMA synchronous=NORMAL;")
            # Shared hosting cham hon may ban -> cho lau hon khi bi khoa
            con.execute("PRAGMA busy_timeout=8000;")
        except Exception:
            pass
        return con

    lic.connect = connect
    return mode


def status() -> dict:
    db = Path(lic.DB_PATH)
    writable = False
    try:
        probe = db.parent / ".write_probe"
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
        writable = True
    except Exception:
        pass
    return {
        "db_path": str(db),
        "exists": db.is_file(),
        "size_kb": round(db.stat().st_size / 1024, 1) if db.is_file() else 0,
        "dir_writable": writable,
        "journal_mode": _chosen or detect(),
    }
