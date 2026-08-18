#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/self_test_single_session.py — KIEM THU LUAT "1 TAI KHOAN = 1 LUONG"
==========================================================================

Chay tren MOT CSDL TAM (khong dung toi du lieu that), gia lap nhieu may khach
bang cach gui ma may (hwid) khac nhau.

    python3 deploy_web/tools/self_test_single_session.py

Cac kich ban duoc kiem chung:
    1.  May A dang nhap                      -> vao duoc
    2.  May B dang nhap luc A con chay       -> BI TU CHOI (409 IN_USE)
    3.  May B co tinh gui force=true         -> VAN BI TU CHOI
    4.  May A thoat dung cach                -> B vao duoc ngay
    5.  Diem danh cua A sau khi B vao        -> bi chan
    6.  May A tat dot ngot (khong thoat)     -> B bi chan; qua thoi gian cho
                                                thi B vao duoc
    7.  Chinh may do mo lai (trung hwid)     -> vao ngay, khong phai cho
    8.  20 may bam dang nhap cung luc        -> DUNG 1 may thang
    9.  Tai khoan het han / bi khoa          -> chan, khong chiem suat
   10.  Bao cao chay ngoai tuyen chong lan   -> phat hien dung
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

# ── CSDL tam, khong dung toi du lieu that ───────────────────────────────────
_TMP = Path(tempfile.mkdtemp(prefix="ngan_selftest_"))
os.environ["NGAN_DATA_DIR"] = str(_TMP)
os.environ["NGAN_SESSION_TIMEOUT"] = "60"
os.environ["NGAN_HEARTBEAT_SECONDS"] = "20"
os.environ["NGAN_LOGIN_MAX_FAILS"] = "9999"      # khong chan IP khi thu

APP_DIR = Path(__file__).resolve().parent.parent
for p in (str(APP_DIR), str(APP_DIR / "core")):
    if p not in sys.path:
        sys.path.insert(0, p)

import app as webapp                     # noqa: E402
import config                            # noqa: E402
import license_manager as lic            # noqa: E402
import sessions as ss                    # noqa: E402

USER = "khach_thu"
PASS = "MatKhau@123"

_dem = {"ok": 0, "loi": 0}


def kiem(ten: str, dieu_kien: bool, chi_tiet: str = "") -> None:
    if dieu_kien:
        _dem["ok"] += 1
        print(f"  [DAT ] {ten}")
    else:
        _dem["loi"] += 1
        print(f"  [HONG] {ten}" + (f"\n         -> {chi_tiet}" if chi_tiet else ""))


def dang_nhap(client, hwid: str, may: str = "", force: bool = False,
              user: str = USER, mat_khau: str = PASS):
    body = {"username": user, "password": mat_khau,
            "machine": may or f"MAY-{hwid}", "hwid": hwid,
            "app_version": "4.0"}
    if force:
        body["force"] = True
    r = client.post("/api/auth/login", json=body)
    return r.status_code, r.get_json() or {}


def diem_danh(client, token: str):
    r = client.post("/api/auth/heartbeat", json={"session_token": token})
    return r.status_code, r.get_json() or {}


def thoat(client, token: str):
    return client.post("/api/auth/logout", json={"session_token": token})


def lam_cu_phien(username: str, giay: int) -> None:
    """Gia lap may tat dot ngot: keo last_seen lui `giay` giay."""
    from datetime import datetime, timedelta
    moc = (datetime.now() - timedelta(seconds=giay)).strftime("%Y-%m-%d %H:%M:%S")
    con = lic.connect()
    try:
        con.execute("UPDATE sessions SET last_seen=? WHERE username=? AND revoked=0",
                    (moc, username))
        con.commit()
    finally:
        con.close()


def main() -> int:
    print("\n" + "=" * 70)
    print("  KIEM THU: 1 TAI KHOAN = 1 LUONG DANG CHAY")
    print("=" * 70)
    print(f"  CSDL tam    : {_TMP}")
    print(f"  Che do siet : {config.SINGLE_SESSION_STRICT}")
    print(f"  Thoi gian cho: {config.SESSION_TIMEOUT} giay\n")

    lic.init_license_schema()
    ss.init_schema()
    r = lic.create_account(USER, PASS, "Khach Thu", plan="year1",
                           operator="selftest")
    if not r.get("ok"):
        print("  Khong tao duoc tai khoan thu:", r.get("message"))
        return 2

    webapp.app.config["TESTING"] = True
    c = webapp.app.test_client()

    # ── 1. May A dang nhap ─────────────────────────────────────────────────
    print("--- 1. May A dang nhap ---")
    ma, da = dang_nhap(c, "HWID-A")
    kiem("May A vao duoc", ma == 200 and da.get("session_token"), str(da))
    token_a = da.get("session_token", "")

    # ── 2. May B bi tu choi ────────────────────────────────────────────────
    print("--- 2. May B dang nhap khi A dang chay ---")
    mb, db = dang_nhap(c, "HWID-B")
    kiem("May B bi tu choi (409)", mb == 409, f"status={mb}")
    kiem("Ly do la IN_USE", db.get("reason") == "IN_USE", str(db))
    kiem("Khong cap ma phien cho B", not db.get("session_token"), str(db))
    h = db.get("holder") or {}
    kiem("Co ten may dang giu", bool(h.get("machine")), str(h))
    kiem("Co dong ho dem nguoc free_in_sec",
         isinstance(h.get("free_in_sec"), int) and h["free_in_sec"] > 0, str(h))

    # ── 3. B co tinh gui force=true ────────────────────────────────────────
    print("--- 3. May B gui force=true (ban phan mem cu / ke co tinh lach) ---")
    mf, df = dang_nhap(c, "HWID-B", force=True)
    kiem("force=true VAN bi tu choi", mf == 409 and not df.get("session_token"),
         f"status={mf} {df}")

    # ── 4. A van chay binh thuong ──────────────────────────────────────────
    print("--- 4. May A khong bi anh huong ---")
    mh, dh = diem_danh(c, token_a)
    kiem("May A diem danh binh thuong", mh == 200 and dh.get("ok"), str(dh))

    # ── 5. A thoat dung cach -> B vao duoc ngay ────────────────────────────
    print("--- 5. May A thoat -> B vao duoc ngay ---")
    thoat(c, token_a)
    mb2, db2 = dang_nhap(c, "HWID-B")
    kiem("May B vao duoc sau khi A thoat",
         mb2 == 200 and db2.get("session_token"), str(db2))
    token_b = db2.get("session_token", "")

    print("--- 6. Ma phien cu cua A het hieu luc ---")
    ma2, da2 = diem_danh(c, token_a)
    kiem("May A bi chan khi diem danh bang ma cu", ma2 == 409, str(da2))

    # ── 7. B tat dot ngot ──────────────────────────────────────────────────
    print("--- 7. May B tat dot ngot (khong thoat dung cach) ---")
    mc, dc = dang_nhap(c, "HWID-C")
    kiem("May C bi chan ngay sau do", mc == 409, f"status={mc}")

    lam_cu_phien(USER, config.SESSION_TIMEOUT - 10)
    mc2, dc2 = dang_nhap(c, "HWID-C")
    kiem("Chua het thoi gian cho -> van bi chan", mc2 == 409, f"status={mc2}")

    lam_cu_phien(USER, config.SESSION_TIMEOUT + 5)
    mc3, dc3 = dang_nhap(c, "HWID-C")
    kiem(f"Qua {config.SESSION_TIMEOUT}s -> May C vao duoc",
         mc3 == 200 and dc3.get("session_token"), str(dc3))
    token_c = dc3.get("session_token", "")

    # ── 8. Chinh may do mo lai (trung hwid) ────────────────────────────────
    print("--- 8. Chinh may C mo lai phan mem sau khi treo ---")
    mc4, dc4 = dang_nhap(c, "HWID-C")
    kiem("Trung ma may -> vao ngay, khong phai cho",
         mc4 == 200 and dc4.get("session_token"), str(dc4))
    kiem("Duoc danh dau la khoi phuc phien", bool(dc4.get("reclaimed")), str(dc4))
    token_c2 = dc4.get("session_token", "")
    kiem("Ma phien cu cua chinh may do het hieu luc",
         diem_danh(c, token_c)[0] == 409)
    kiem("Ma phien moi dung duoc", diem_danh(c, token_c2)[0] == 200)

    # ── 9. Nhieu may bam cung luc ──────────────────────────────────────────
    print("--- 9. 20 may bam dang nhap cung mot luc (chong dua) ---")
    thoat(c, token_c2)
    ket_qua = []
    khoa = threading.Lock()

    def _thu(i: int):
        cl = webapp.app.test_client()
        st, data = dang_nhap(cl, f"HWID-DUA-{i}")
        with khoa:
            ket_qua.append((st, data.get("session_token", "")))

    luong = [threading.Thread(target=_thu, args=(i,)) for i in range(20)]
    for t in luong:
        t.start()
    for t in luong:
        t.join()

    thang = [k for k in ket_qua if k[0] == 200 and k[1]]
    kiem(f"Dung 1/20 may thang cuoc (thuc te: {len(thang)})", len(thang) == 1,
         str([k[0] for k in ket_qua]))

    con = lic.connect()
    try:
        song = con.execute(
            "SELECT COUNT(*) FROM sessions WHERE username=? AND revoked=0",
            (USER,)).fetchone()[0]
    finally:
        con.close()
    kiem(f"CSDL chi con 1 phien song (thuc te: {song})", song == 1)

    if thang:
        thoat(c, thang[0][1])

    # ── 10. Tai khoan bi khoa / het han khong chiem suat ───────────────────
    print("--- 10. Tai khoan bi khoa ---")
    lic.set_active(USER, False, operator="selftest")
    mk, dk = dang_nhap(c, "HWID-KHOA")
    kiem("Tai khoan bi khoa -> chan (403)", mk == 403, f"status={mk} {dk}")
    con = lic.connect()
    try:
        song2 = con.execute(
            "SELECT COUNT(*) FROM sessions WHERE username=? AND revoked=0",
            (USER,)).fetchone()[0]
    finally:
        con.close()
    kiem("Khong tao phien rac khi bi tu choi", song2 == 0, f"con {song2} phien")
    lic.set_active(USER, True, operator="selftest")

    print("--- 11. Sai mat khau ---")
    ms, ds = dang_nhap(c, "HWID-SAI", mat_khau="sai-be-bet")
    kiem("Sai mat khau -> 401", ms == 401, f"status={ms}")

    # ── 12. Phat hien chay ngoai tuyen song song ───────────────────────────
    print("--- 12. Phat hien hai may chay ngoai tuyen chong lan ---")
    ss.record_offline_runs(USER, "HWID-X", "MAY-X", [
        {"start": "2026-07-30 08:00:00", "end": "2026-07-30 12:00:00"}])
    ss.record_offline_runs(USER, "HWID-Y", "MAY-Y", [
        {"start": "2026-07-30 10:00:00", "end": "2026-07-30 14:00:00"}])
    bc = ss.offline_overlap_report(days=3650)
    kiem("Bat duoc 2 may chay ngoai tuyen song song",
         any(x["username"] == USER for x in bc), str(bc))

    ss.record_offline_runs("khach_sach", "HWID-Z", "MAY-Z", [
        {"start": "2026-07-30 08:00:00", "end": "2026-07-30 09:00:00"}])
    ss.record_offline_runs("khach_sach", "HWID-Z2", "MAY-Z2", [
        {"start": "2026-07-30 10:00:00", "end": "2026-07-30 11:00:00"}])
    bc2 = ss.offline_overlap_report(days=3650)
    kiem("Khong bao oan khi hai khoang KHONG chong lan",
         not any(x["username"] == "khach_sach" for x in bc2), str(bc2))

    # ── Ket luan ───────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print(f"  DAT : {_dem['ok']}          HONG: {_dem['loi']}")
    print("=" * 70 + "\n")
    return 0 if _dem["loi"] == 0 else 1


if __name__ == "__main__":
    try:
        ma_thoat = main()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
    sys.exit(ma_thoat)
