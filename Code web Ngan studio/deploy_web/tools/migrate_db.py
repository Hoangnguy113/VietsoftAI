#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/migrate_db.py — CHUYEN CSDL TU MAY BAN LEN MAY CHU

Vi sao chuyen duoc an toan:
    `security_core._master_key()` sinh tu HANG SO CUNG trong ma nguon, khong
    dinh gi toi phan cung. Nen chu ky HMAC cua tung ban ghi ban quyen tao tren
    may Windows cua ban VAN XAC MINH DUNG tren may chu Linux.
    `hash_password()` cung dung chung chuoi muoi -> mat khau khach giu nguyen.

CACH DUNG
---------
1. Tren may ban, tim file CSDL:
       %LOCALAPPDATA%\\NganStudio\\ngan_video.db
   (hoac D:\\Ngan PLAFFOM\\data\\ngan_video.db neu chay tu ma nguon)

2. Tai file do len server, dat vao:  deploy_web/data/ngan_video.db

3. Chay:
       python tools/migrate_db.py

   Hoac tro thang toi file vua tai len o cho khac:
       python tools/migrate_db.py /home/user/upload/ngan_video.db

Script se: sao luu ban dang co -> chep ban moi vao -> them cac bang con thieu
(sessions) -> kiem tra va bao cao so tai khoan doc duoc.
"""

from __future__ import annotations

import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
for p in (str(APP_DIR), str(APP_DIR / "core")):
    if p not in sys.path:
        sys.path.insert(0, p)

import core          # noqa: E402,F401
import license_manager as lic   # noqa: E402
import db_compat                # noqa: E402
import sessions as ss           # noqa: E402


def _need_tables(db: Path) -> list:
    con = sqlite3.connect(str(db))
    try:
        cur = con.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        have = {r[0] for r in cur.fetchall()}
        return [t for t in ("users", "license_history", "plans") if t not in have]
    finally:
        con.close()


def main() -> int:
    target = lic.DB_PATH
    print("=" * 64)
    print("  CHUYEN CSDL LEN MAY CHU")
    print("=" * 64)
    print(f"  Dich: {target}")

    src = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else None

    if src:
        if not src.is_file():
            print(f"\n  [LOI] Khong thay file nguon: {src}")
            return 1
        missing = _need_tables(src)
        if missing:
            print(f"\n  [LOI] File nguon thieu bang: {', '.join(missing)}")
            print("        Day co ve khong phai CSDL cua NganStudio.")
            return 1

        if target.exists():
            bak = target.with_name(
                f"ngan_video_backup_{datetime.now():%Y%m%d_%H%M%S}.db")
            shutil.copy2(target, bak)
            print(f"  Da sao luu ban cu -> {bak.name}")

        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        print(f"  Da chep {src.name} vao vi tri CSDL.")
    else:
        if not target.exists():
            print("\n  [LOI] Chua co CSDL nao.")
            print("        Hay tai ngan_video.db len thu muc data/ roi chay lai,")
            print("        hoac chay:  python tools/migrate_db.py <duong-dan-file>")
            return 1
        print("  Dung file CSDL dang co trong data/.")

    # Them cac bang/cot con thieu (khong lam mat du lieu cu)
    mode = db_compat.apply()
    print(f"\n  Che do ghi CSDL: {mode}")
    print("  Cap nhat cau truc bang...")
    lic.init_license_schema()
    ss.init_schema()
    print("  -> Da them bang `sessions` va cac cot ban quyen con thieu.")

    # Bao cao
    users = lic.list_users()
    admins = [u for u in users if u["is_admin"]]
    actives = [u for u in users if u["is_active"] and not u["is_expired"]]
    expired = [u for u in users if u["is_expired"] and not u["is_admin"]]

    bad_sig = []
    for u in users:
        try:
            if not lic.verify_user_signature(u):
                bad_sig.append(u["username"])
        except Exception:
            pass

    print("\n" + "-" * 64)
    print("  KET QUA")
    print("-" * 64)
    print(f"  Tong tai khoan     : {len(users)}")
    print(f"  Tai khoan quan tri : {len(admins)}"
          + (f"  ({', '.join(a['username'] for a in admins)})" if admins else ""))
    print(f"  Dang con han       : {len(actives)}")
    print(f"  Da het han         : {len(expired)}")
    print(f"  So goi ban quyen   : {len(lic.get_plans())}")
    print(f"  Ban ghi lich su    : {len(lic.get_history(limit=100000))}")

    if bad_sig:
        print(f"\n  [CANH BAO] {len(bad_sig)} tai khoan co chu ky khong khop:")
        for n in bad_sig[:10]:
            print(f"     - {n}")
        print("  Cac tai khoan nay se bi bao 'TAMPERED' khi dang nhap.")
        print("  Cach sua: vao trang quan tri, gia han lai (se ky lai tu dong).")
    else:
        print("\n  [OK] Toan bo chu ky ban quyen hop le tren may chu nay.")

    if not admins:
        print("\n  [LUU Y] CSDL khong co tai khoan quan tri nao ->")
        print("          ban se khong dang nhap duoc vao trang quan tri.")
        return 1

    print("\n  Xong. Mo https://www.plasformngan.site/login de dang nhap.")
    print("=" * 64)
    return 0


if __name__ == "__main__":
    sys.exit(main())
