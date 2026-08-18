#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/self_test_client_end_to_end.py — KIEM THU TU DAU DEN CUOI

Khac voi self_test_single_session.py (chi thu phia may chu), file nay:
    * Bat may chu Flask THAT tren 127.0.0.1
    * Goi bang chinh `license_client.py` cua may khach — tuc la di qua HTTP
      that, qua ham login() that, qua session_guard that.
    * Gia lap 2 may khac nhau bang cach doi ma may (HWID) va thu muc du lieu.

    python3 deploy_web/tools/self_test_client_end_to_end.py
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent.parent          # D:\Ngan PLAFFOM
WEB = GOC / "deploy_web"

_TMP = Path(tempfile.mkdtemp(prefix="ngan_e2e_"))
os.environ["NGAN_DATA_DIR"] = str(_TMP / "server")
os.environ["NGAN_SESSION_TIMEOUT"] = "60"
os.environ["NGAN_HEARTBEAT_SECONDS"] = "20"
os.environ["NGAN_LOGIN_MAX_FAILS"] = "9999"
(_TMP / "server").mkdir(parents=True, exist_ok=True)

_dem = {"ok": 0, "loi": 0}


def kiem(ten: str, dieu_kien: bool, chi_tiet: str = "") -> None:
    if dieu_kien:
        _dem["ok"] += 1
        print(f"  [DAT ] {ten}")
    else:
        _dem["loi"] += 1
        print(f"  [HONG] {ten}" + (f"\n         -> {chi_tiet}" if chi_tiet else ""))


# ══════════════════════════════════════════════════════════════════════════════
# 1. BAT MAY CHU THAT
# ══════════════════════════════════════════════════════════════════════════════

def bat_may_chu(cong: int):
    for p in (str(WEB), str(WEB / "core")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import app as webapp
    import license_manager as slic

    slic.init_license_schema()
    r = slic.create_account("khach_e2e", "MatKhau@123", "Khach E2E",
                            plan="year1", operator="e2e")
    if not r.get("ok") and "tồn tại" not in str(r.get("message", "")):
        raise SystemExit("Khong tao duoc tai khoan: " + str(r.get("message")))

    from werkzeug.serving import make_server
    may_chu = make_server("127.0.0.1", cong, webapp.app, threaded=True)
    t = threading.Thread(target=may_chu.serve_forever, daemon=True)
    t.start()
    return may_chu


# ══════════════════════════════════════════════════════════════════════════════
# 2. GIA LAP MAY KHACH
# ══════════════════════════════════════════════════════════════════════════════

class MayKhach:
    """Mot may khach gia lap: rieng ma may, rieng thu muc du lieu."""

    def __init__(self, ten: str, hwid: str, cong: int):
        self.ten = ten
        self.hwid = hwid
        self.thu_muc = _TMP / ten
        self.thu_muc.mkdir(parents=True, exist_ok=True)
        self.cong = cong

    def _nap(self):
        """Nap license_client sach voi ma may + thu muc rieng cua may nay."""
        for m in list(sys.modules):
            if m in ("license_client", "paths", "license_manager",
                     "security_core", "site_config", "session_guard"):
                del sys.modules[m]

        sys.path.insert(0, str(GOC))
        os.environ["LICENSE_SERVER_URL"] = f"http://127.0.0.1:{self.cong}"
        os.environ["NGAN_APP_DATA_DIR"] = str(self.thu_muc)

        import paths
        paths.app_data_dir = lambda: self.thu_muc                    # type: ignore
        paths.data_dir = lambda: self.thu_muc                        # type: ignore
        paths.db_path = lambda: self.thu_muc / "ngan_video.db"       # type: ignore
        paths.license_ticket_path = lambda: self.thu_muc / "license.dat"   # type: ignore
        paths.offline_log_path = lambda: self.thu_muc / "offline.dat"      # type: ignore

        import license_client as lc
        lc._hwid = lambda: self.hwid                                 # type: ignore
        lc._machine = lambda: f"MAY-{self.ten}"                      # type: ignore
        lc._hwid_ok = lambda c: c == self.hwid                       # type: ignore
        lc._sync_local = lambda u, p: None                           # type: ignore
        lc._working_base = ""
        return lc

    def dang_nhap(self, user="khach_e2e", mk="MatKhau@123", force=False):
        lc = self._nap()
        return lc.login(user, mk, force=force)

    def diem_danh(self, token: str):
        lc = self._nap()
        return lc.heartbeat(token)

    def thoat(self, token: str):
        lc = self._nap()
        return lc.logout(token)


def main() -> int:
    cong = 8931
    print("\n" + "=" * 70)
    print("  KIEM THU TU DAU DEN CUOI — MAY KHACH THAT GOI MAY CHU THAT")
    print("=" * 70)
    may_chu = bat_may_chu(cong)
    time.sleep(0.6)
    print(f"  May chu: http://127.0.0.1:{cong}\n")

    A = MayKhach("mayA", "HWID-AAA", cong)
    B = MayKhach("mayB", "HWID-BBB", cong)

    try:
        # ── 1. May A dang nhap ─────────────────────────────────────────────
        print("--- 1. May A dang nhap qua HTTP that ---")
        ra = A.dang_nhap()
        kiem("May A vao duoc", ra.get("ok") and ra.get("mode") == "online", str(ra))
        token_a = ra.get("session_token", "")
        kiem("Co ma phien", bool(token_a))

        # ── 2. May B bi chan ───────────────────────────────────────────────
        print("--- 2. May B dang nhap khi A dang chay ---")
        rb = B.dang_nhap()
        kiem("May B bi chan", not rb.get("ok"), str(rb))
        kiem("Che do tra ve la 'in_use'", rb.get("mode") == "in_use", str(rb))
        kiem("KHONG lui xuong CSDL cuc bo", rb.get("mode") != "local", str(rb))
        h = rb.get("holder") or {}
        kiem("Biet may nao dang giu", "mayA" in str(h.get("machine", "")), str(h))
        kiem("Co dong ho dem nguoc", int(h.get("free_in_sec", 0)) > 0, str(h))

        # ── 3. B co tinh ep force ──────────────────────────────────────────
        print("--- 3. May B ep force=True (ban cu / co tinh lach) ---")
        rf = B.dang_nhap(force=True)
        kiem("Van bi chan", not rf.get("ok") and rf.get("mode") == "in_use", str(rf))

        # ── 4. May A van chay ──────────────────────────────────────────────
        print("--- 4. May A khong bi anh huong ---")
        hb = A.diem_danh(token_a)
        kiem("May A diem danh binh thuong", hb.get("ok"), str(hb))

        # ── 5. A thoat -> B vao ngay ───────────────────────────────────────
        print("--- 5. May A thoat phan mem -> B vao duoc ---")
        A.thoat(token_a)
        rb2 = B.dang_nhap()
        kiem("May B vao duoc ngay", rb2.get("ok") and rb2.get("mode") == "online",
             str(rb2))
        token_b = rb2.get("session_token", "")
        kiem("May A khong diem danh duoc nua", not A.diem_danh(token_a).get("ok"))

        # ── 6. Mat may chu -> khong duoc lui ve CSDL cuc bo ────────────────
        print("--- 6. Tat may chu, may C (chua tung online) dang nhap ---")
        may_chu.shutdown()
        time.sleep(0.4)
        C = MayKhach("mayC", "HWID-CCC", cong)
        rc = C.dang_nhap()
        kiem("Bi chan (khong lui ve CSDL trong may)", not rc.get("ok"), str(rc))
        kiem("Che do la 'offline', khong phai 'local'",
             rc.get("mode") == "offline", str(rc))
        tb = rc.get("message", "")
        kiem("Thong bao noi ro la loi KET NOI MAY CHU",
             "KHÔNG KẾT NỐI ĐƯỢC MÁY CHỦ" in tb.upper(), tb)
        kiem("Noi ro day KHONG phai loi sai tai khoan/mat khau",
             "KHÔNG phải lỗi sai tài khoản" in tb, tb)
        kiem("Khong he nhac 'tai khoan khong ton tai'",
             "không tồn tại" not in rc.get("message", "").lower(),
             rc.get("message", ""))

        # ── 7. May B da tung online -> duoc dung ve ngan han ───────────────
        print("--- 7. May B (da tung online) mat mang -> dung ve ngoai tuyen ---")
        rb3 = B.dang_nhap()
        kiem("May B chay duoc bang ve ngoai tuyen",
             rb3.get("ok") and rb3.get("mode") == "offline_ticket", str(rb3))
        kiem("Co canh bao ro rang cho nguoi dung",
             "MÁY CHỦ" in rb3.get("warning", "").upper(), rb3.get("warning", ""))

        # ── 8. Nhat ky ngoai tuyen duoc ghi lai ────────────────────────────
        print("--- 8. Nhat ky chay ngoai tuyen ---")
        nk = B.thu_muc / "offline.dat"
        kiem("Da ghi nhat ky de bao ve may chu", nk.exists(), str(nk))

        # ── 9. Bat lai may chu -> nhat ky duoc gui len ─────────────────────
        print("--- 9. Bat lai may chu -> may khach bao cao thoi gian offline ---")
        may_chu2 = bat_may_chu(cong)
        time.sleep(0.6)
        rb4 = B.dang_nhap()
        kiem("May B dang nhap online tro lai", rb4.get("ok")
             and rb4.get("mode") == "online", str(rb4))
        kiem("Nhat ky da duoc gui va xoa sach",
             (not nk.exists()) or nk.read_text(encoding="utf-8").strip() in ("[]", ""),
             nk.read_text(encoding="utf-8") if nk.exists() else "(khong co)")

        # Doc thang file CSDL CUA MAY CHU (khong dung module dang bi may khach
        # nap de, vi module do tro vao CSDL cua may khach).
        import sqlite3
        con = sqlite3.connect(str(_TMP / "server" / "ngan_video.db"))
        try:
            n = con.execute("SELECT COUNT(*) FROM offline_runs "
                            "WHERE username='khach_e2e'").fetchone()[0]
        finally:
            con.close()
        kiem(f"May chu da ghi nhan phien ngoai tuyen (thuc te: {n})", n >= 1)

        may_chu2.shutdown()

    finally:
        try:
            may_chu.shutdown()
        except Exception:
            pass

    print("\n" + "=" * 70)
    print(f"  DAT : {_dem['ok']}          HONG: {_dem['loi']}")
    print("=" * 70 + "\n")
    return 0 if _dem["loi"] == 0 else 1


if __name__ == "__main__":
    try:
        ma = main()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
    sys.exit(ma)
