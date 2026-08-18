#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/xuat_du_lieu_mysql.py — XUAT CSDL SQLite RA FILE .sql CHO phpMyAdmin
==========================================================================

VIEC NO LAM
-----------
Doc file `ngan_video.db` (SQLite) tren may Windows cua ban, roi sinh mot file
`.sql` chuan MySQL gom:

    1. Toan bo cau CREATE TABLE (lay tu core/schema_mysql.sql)
    2. Cau INSERT cho tung dong du lieu that (tai khoan, goi cuoc, lich su…)

File nay Import thang qua phpMyAdmin (tab Import -> Choose File -> Go).

VI SAO CHU KY BAN QUYEN VAN HOP LE SAU KHI CHUYEN
-------------------------------------------------
`security_core._master_key()` sinh tu hang so cung trong ma nguon, khong dinh
gi toi phan cung. Chu ky HMAC tao tren Windows van xac minh dung tren may chu
Linux/MySQL. Mat khau cung bam bang chuoi muoi co dinh nen giu nguyen.

CACH DUNG
---------
    python tools/xuat_du_lieu_mysql.py
        -> tu tim CSDL o cac vi tri quen thuoc

    python tools/xuat_du_lieu_mysql.py "D:/Ngan PLAFFOM/data/ngan_video.db"
        -> chi ro duong dan

    python tools/xuat_du_lieu_mysql.py --ra ngan_mysql.sql
        -> dat ten file ket qua

CAC COT KHONG CO TRONG LUOC DO MySQL SE BI BO QUA (vi du bang `tasks`,
`settings`, `telegram_sessions` cua ban desktop — may chu khong dung toi).
"""

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

APP = Path(__file__).resolve().parent.parent
SCHEMA_FILE = APP / "core" / "schema_mysql.sql"

# Chi chuyen nhung bang may chu THAT SU dung
BANG_CAN = ["plans", "users", "license_history", "app_config", "devices"]

# Cot hop le cua tung bang trong luoc do MySQL
COT_HOP_LE: Dict[str, List[str]] = {
    "users": [
        "id", "username", "password_hash", "display_name", "telegram_id",
        "api_keys_json", "is_active", "created_at", "role", "plan",
        "license_key", "activated_at", "expires_at", "note", "signature",
        "hwid", "max_devices", "phone", "email", "last_login", "login_count",
        "total_paid",
    ],
    "plans": ["code", "name", "days", "price", "color", "icon", "descr",
              "sort_order", "enabled"],
    "license_history": ["id", "user_id", "username", "action", "plan", "days",
                        "amount", "old_expires", "new_expires", "operator",
                        "note", "created_at"],
    "app_config": ["key", "value", "updated_at"],
    "devices": ["id", "user_id", "username", "hwid", "machine", "first_seen",
                "last_seen", "login_count", "blocked"],
}

VI_TRI_QUEN_THUOC = [
    APP / "data" / "ngan_video.db",
    APP.parent / "data" / "ngan_video.db",
    Path(os.environ.get("LOCALAPPDATA", "")) / "NganStudio" / "ngan_video.db",
    Path("D:/Ngan PLAFFOM/data/ngan_video.db"),
]


# ══════════════════════════════════════════════════════════════════════════════
# TIEN ICH
# ══════════════════════════════════════════════════════════════════════════════

def thoat_chuoi(v: Any) -> str:
    """Bien mot gia tri Python thanh hang so SQL an toan cho MySQL."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (bytes, bytearray)):
        return "0x" + v.hex()
    s = str(v)
    s = (s.replace("\\", "\\\\").replace("'", "\\'")
          .replace("\n", "\\n").replace("\r", "\\r")
          .replace("\x00", ""))
    return f"'{s}'"


def tim_csdl(chi_dinh: Optional[str]) -> Path:
    if chi_dinh:
        p = Path(chi_dinh)
        if not p.exists():
            raise SystemExit(f"Không thấy file: {p}")
        return p
    for p in VI_TRI_QUEN_THUOC:
        try:
            if p.exists():
                return p
        except Exception:
            continue
    raise SystemExit(
        "Không tự tìm được ngan_video.db.\n"
        "Hãy chỉ rõ đường dẫn:\n"
        '   python tools/xuat_du_lieu_mysql.py "D:/Ngan PLAFFOM/data/ngan_video.db"')


def cot_cua_bang(con: sqlite3.Connection, bang: str) -> List[str]:
    try:
        return [r[1] for r in con.execute(f"PRAGMA table_info(`{bang}`)")]
    except Exception:
        return []


# ══════════════════════════════════════════════════════════════════════════════
# XUAT
# ══════════════════════════════════════════════════════════════════════════════

def xuat(db: Path, ra: Path) -> Dict[str, int]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row

    dong: List[str] = []
    dem: Dict[str, int] = {}

    dong.append("-- " + "═" * 72)
    dong.append("--  NGAN AI STUDIO — DU LIEU CHUYEN TU SQLite SANG MySQL")
    dong.append(f"--  Nguon : {db}")
    dong.append(f"--  Sinh luc: {datetime.now():%Y-%m-%d %H:%M:%S}")
    dong.append("--")
    dong.append("--  CACH DUNG: phpMyAdmin -> chon CSDL -> tab Import ->")
    dong.append("--             Choose File -> chon file nay -> Go")
    dong.append("-- " + "═" * 72)
    dong.append("")
    dong.append("SET NAMES utf8mb4;")
    dong.append("SET FOREIGN_KEY_CHECKS = 0;")
    dong.append("")

    # ── 1. Luoc do bang ──────────────────────────────────────────────────────
    dong.append("-- " + "─" * 72)
    dong.append("--  PHAN 1 — TAO BANG")
    dong.append("-- " + "─" * 72)
    dong.append("")
    if SCHEMA_FILE.exists():
        dong.append(SCHEMA_FILE.read_text(encoding="utf-8"))
    else:
        dong.append(f"-- ⚠ Khong thay {SCHEMA_FILE} — hay import file do truoc.")
    dong.append("")

    # ── 2. Du lieu ───────────────────────────────────────────────────────────
    dong.append("-- " + "─" * 72)
    dong.append("--  PHAN 2 — DU LIEU")
    dong.append("-- " + "─" * 72)
    dong.append("")

    for bang in BANG_CAN:
        co = cot_cua_bang(con, bang)
        if not co:
            dong.append(f"-- (bo qua) Ban SQLite khong co bang `{bang}`")
            dong.append("")
            dem[bang] = 0
            continue

        # Chi giu cot vua co o SQLite vua co trong luoc do MySQL
        dung = [c for c in COT_HOP_LE[bang] if c in co]
        bo = [c for c in co if c not in COT_HOP_LE[bang]]

        hang = list(con.execute(
            f"SELECT {', '.join('`' + c + '`' for c in dung)} FROM `{bang}`"))
        dem[bang] = len(hang)

        dong.append(f"-- ── {bang}: {len(hang)} dòng ─────────────────────────")
        if bo:
            dong.append(f"--    (bỏ qua cột máy chủ không dùng: {', '.join(bo)})")
        # Xoa du lieu cu de import lai nhieu lan khong bi trung khoa chinh
        dong.append(f"DELETE FROM `{bang}`;")

        if not hang:
            dong.append("")
            continue

        ten_cot = ", ".join(f"`{c}`" for c in dung)
        # Chia lo 100 dong mot cau INSERT cho nhe
        for i in range(0, len(hang), 100):
            lo = hang[i:i + 100]
            gia_tri = ",\n  ".join(
                "(" + ", ".join(thoat_chuoi(r[c]) for c in dung) + ")"
                for r in lo)
            dong.append(f"INSERT INTO `{bang}` ({ten_cot}) VALUES\n  {gia_tri};")
        dong.append("")

    dong.append("SET FOREIGN_KEY_CHECKS = 1;")
    dong.append("")
    dong.append("-- HET")

    con.close()
    ra.write_text("\n".join(dong), encoding="utf-8")
    return dem


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ra_ten = "ngan_mysql.sql"
    if "--ra" in sys.argv:
        try:
            ra_ten = sys.argv[sys.argv.index("--ra") + 1]
        except IndexError:
            pass

    db = tim_csdl(args[0] if args else None)
    ra = Path(ra_ten)
    if not ra.is_absolute():
        ra = Path.cwd() / ra

    print(f"  Nguồn : {db}")
    dem = xuat(db, ra)
    print(f"  Kết quả: {ra}  ({ra.stat().st_size / 1024:.1f} KB)")
    print()
    for bang, n in dem.items():
        print(f"     {bang:20s} {n:5d} dòng")
    print()
    print("  Bước tiếp theo:")
    print("     phpMyAdmin → chọn cơ sở dữ liệu → tab Import →")
    print(f"     Choose File → {ra.name} → Go")
    return 0


if __name__ == "__main__":
    sys.exit(main())
