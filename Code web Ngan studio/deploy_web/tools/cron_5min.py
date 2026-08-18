#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cron_5min.py — TOOL CHAY TREN MAY CHU, 5 PHUT MOT LAN
=====================================================
Muc dich: giu DU LIEU LUON DONG NHAT giua trang quan tri web
(www.plasformngan.site) va phan mem khach dang chay o cac may.

NAM VIEC NO LAM MOI LAN CHAY
----------------------------
1. DON PHIEN CHET      — phien mat lien lac qua SESSION_TIMEOUT (60 giay) bi
                         danh dau da chet. Khong co buoc nay, khach bi mat dien
                         hoac treo may se KHONG DANG NHAP LAI DUOC.
2. CAT TAI KHOAN HET HAN — tai khoan het han / bi khoa ma van dang co phien
                         song thi thu hoi ngay, khong doi den lan diem danh sau.
3. BAO DUNG CHUNG TAI KHOAN — mot tai khoan xuat hien tren qua nhieu may khac
                         nhau trong 24 gio -> ghi canh bao de nguoi ban biet.
4. DON LICH SU CU      — xoa ban ghi phien cu hon 30 ngay cho CSDL nhe.
5. KIEM TRA + SAO LUU CSDL — integrity_check cua SQLite, roi sao luu mot ban
                         theo ngay (giu 14 ngay gan nhat).

KET QUA ghi vao  data/cron_5min.log  va  data/cron_status.json
(trang quan tri doc file json nay de hien "lan dong bo gan nhat").

CAI DAT TREN cPANEL
-------------------
cPanel -> Cron Jobs -> Add New Cron Job
  Common settings : Every Five Minutes  (*/5 * * * *)
  Command         :
      /home/TAIKHOAN/virtualenv/plasformngan.site/3.11/bin/python \
      /home/TAIKHOAN/plasformngan.site/tools/cron_5min.py >/dev/null 2>&1

  (Thay TAIKHOAN bang ten tai khoan cPanel that. Duong dan python lay o
   Setup Python App -> dong "Enter to the virtual environment".)

CHAY THU BANG TAY
-----------------
      python tools/cron_5min.py            -> chay va in ket qua
      python tools/cron_5min.py --dry-run  -> chi xem, khong sua gi
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
for _p in (str(BASE_DIR), str(BASE_DIR / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config                     # noqa: E402
import license_manager as lic     # noqa: E402
import sessions as ss             # noqa: E402

# ── Cau hinh ─────────────────────────────────────────────────────────────────
LOG_FILE = config.DATA_DIR / "cron_5min.log"
STATUS_FILE = config.DATA_DIR / "cron_status.json"
BACKUP_DIR = config.DATA_DIR / "backups"
LOG_MAX_BYTES = 2 * 1024 * 1024        # 2 MB thi cat bot
KEEP_BACKUP_DAYS = 14
SHARING_HOURS = 24
SHARING_MIN_MACHINES = 3
PURGE_AFTER_DAYS = 30

DRY = "--dry-run" in sys.argv or "-n" in sys.argv
QUIET = "--quiet" in sys.argv or "-q" in sys.argv


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg: str) -> None:
    line = f"[{now_str()}] {msg}"
    if not QUIET:
        print(line)
    try:
        # Cat bot log khi qua to, tranh day o dia shared hosting
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > LOG_MAX_BYTES:
            keep = LOG_FILE.read_text(encoding="utf-8",
                                      errors="replace").splitlines()[-3000:]
            LOG_FILE.write_text("\n".join(keep) + "\n", encoding="utf-8")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════════════
# 1. DON PHIEN CHET
# ══════════════════════════════════════════════════════════════════════════════

def buoc_1_don_phien_chet() -> int:
    if DRY:
        con = lic.connect()
        try:
            cutoff = (datetime.now()
                      - timedelta(seconds=config.SESSION_TIMEOUT)
                      ).strftime("%Y-%m-%d %H:%M:%S")
            n = con.execute(
                "SELECT COUNT(*) FROM sessions WHERE revoked=0 "
                "AND (last_seen IS NULL OR last_seen < ?)", (cutoff,)).fetchone()[0]
        finally:
            con.close()
        log(f"1. [thử] Sẽ dọn {n} phiên chết")
        return int(n)

    n = ss.reap_stale()
    log(f"1. Dọn phiên chết: {n} phiên (không điểm danh quá "
        f"{config.SESSION_TIMEOUT} giây)")
    return n


# ══════════════════════════════════════════════════════════════════════════════
# 2. CAT PHIEN CUA TAI KHOAN HET HAN / BI KHOA
# ══════════════════════════════════════════════════════════════════════════════

def buoc_2_cat_tai_khoan_het_han() -> int:
    """
    Tai khoan het han hoac bi khoa ma van dang co phien song -> thu hoi ngay.
    Bo qua tai khoan quan tri.
    """
    cat = 0
    try:
        for s in ss.list_sessions(active_only=True, limit=1000):
            u = lic.get_user(s.get("username", ""))
            if not u:
                ly_do, hop_le = "NO_USER", False
            elif u.get("is_admin"):
                continue
            elif u.get("is_expired"):
                ly_do, hop_le = "EXPIRED", False
            elif not u.get("is_active"):
                ly_do, hop_le = "DISABLED", False
            else:
                continue

            if not hop_le:
                if not DRY:
                    ss.revoke_by_id(int(s["id"]), reason=ly_do)
                cat += 1
                log(f"   → cắt phiên '{s.get('username')}' "
                    f"({s.get('machine_label') or 'không rõ máy'}) — {ly_do}")
    except Exception as e:
        log(f"2. ⚠ Lỗi khi cắt tài khoản hết hạn: {e}")
        return 0

    log(f"2. Cắt tài khoản hết hạn/bị khóa: {cat} phiên")
    return cat


# ══════════════════════════════════════════════════════════════════════════════
# 3. BAO DUNG CHUNG TAI KHOAN
# ══════════════════════════════════════════════════════════════════════════════

def buoc_3_bao_dung_chung() -> list:
    try:
        bao = ss.sharing_report(hours=SHARING_HOURS,
                                min_machines=SHARING_MIN_MACHINES)
    except Exception as e:
        log(f"3. ⚠ Lỗi khi lập báo cáo dùng chung: {e}")
        return []

    if not bao:
        log(f"3. Dùng chung tài khoản: không có dấu hiệu bất thường")
        return []

    log(f"3. ⚠ NGHI NGỜ DÙNG CHUNG TÀI KHOẢN — {len(bao)} tài khoản:")
    for r in bao:
        log(f"   • {r['username']}: {r['machines']} máy khác nhau, "
            f"{r['ips']} địa chỉ IP, {r['logins']} lần đăng nhập "
            f"trong {SHARING_HOURS} giờ")
    return bao


# ══════════════════════════════════════════════════════════════════════════════
# 4. DON LICH SU CU
# ══════════════════════════════════════════════════════════════════════════════

def buoc_4_don_lich_su() -> int:
    if DRY:
        log("4. [thử] Bỏ qua dọn lịch sử")
        return 0
    try:
        n = ss.purge_old(days=PURGE_AFTER_DAYS)
    except Exception as e:
        log(f"4. ⚠ Lỗi dọn lịch sử: {e}")
        return 0
    log(f"4. Dọn lịch sử phiên cũ hơn {PURGE_AFTER_DAYS} ngày: xóa {n} bản ghi")
    return n


# ══════════════════════════════════════════════════════════════════════════════
# 5. KIEM TRA + SAO LUU CSDL
# ══════════════════════════════════════════════════════════════════════════════

def _db_path() -> Path:
    try:
        return Path(lic.db_path())
    except Exception:
        return config.DATA_DIR / "ngan_video.db"


def buoc_5_kiem_tra_va_sao_luu() -> dict:
    db = _db_path()
    ket_qua = {"integrity": "unknown", "backup": "", "error": ""}

    if not db.exists():
        ket_qua["error"] = f"Không thấy CSDL: {db}"
        log(f"5. ⚠ {ket_qua['error']}")
        return ket_qua

    # 5a. Kiem tra toan ven
    try:
        con = sqlite3.connect(str(db), timeout=10)
        try:
            v = con.execute("PRAGMA quick_check").fetchone()[0]
        finally:
            con.close()
        ket_qua["integrity"] = str(v)
        if str(v).lower() != "ok":
            log(f"5. ⚠⚠ CSDL CÓ VẤN ĐỀ: {v}  — cần kiểm tra ngay!")
        else:
            log("5. Kiểm tra CSDL: OK")
    except Exception as e:
        ket_qua["error"] = str(e)
        log(f"5. ⚠ Không kiểm tra được CSDL: {e}")

    if DRY:
        return ket_qua

    # 5b. Sao luu 1 ban moi ngay (chay 5 phut/lan nhung chi ghi de trong ngay)
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        dich = BACKUP_DIR / f"{db.stem}_{datetime.now():%Y%m%d}.db"
        # sqlite backup API an toan hon copy file khi CSDL dang duoc ghi
        src = sqlite3.connect(str(db), timeout=15)
        dst = sqlite3.connect(str(dich))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        ket_qua["backup"] = str(dich)

        # Xoa ban sao luu qua han
        han = datetime.now() - timedelta(days=KEEP_BACKUP_DAYS)
        xoa = 0
        for f in BACKUP_DIR.glob(f"{db.stem}_*.db"):
            try:
                if datetime.fromtimestamp(f.stat().st_mtime) < han:
                    f.unlink()
                    xoa += 1
            except Exception:
                pass
        log(f"   Sao lưu: {dich.name}"
            + (f" (xóa {xoa} bản cũ)" if xoa else ""))
    except Exception as e:
        ket_qua["error"] = (ket_qua["error"] + " | " if ket_qua["error"] else "") + str(e)
        log(f"5. ⚠ Không sao lưu được: {e}")

    return ket_qua


# ══════════════════════════════════════════════════════════════════════════════
# CHAY
# ══════════════════════════════════════════════════════════════════════════════

def main() -> int:
    bat_dau = datetime.now()
    log("─" * 68)
    log(f"BẮT ĐẦU ĐỒNG BỘ 5 PHÚT{'  [CHẾ ĐỘ THỬ — không sửa gì]' if DRY else ''}")

    try:
        lic.init_license_schema()
        ss.init_schema()
    except Exception as e:
        log(f"⚠ Không mở được CSDL: {e}")
        return 1

    phien_chet = buoc_1_don_phien_chet()
    het_han = buoc_2_cat_tai_khoan_het_han()
    dung_chung = buoc_3_bao_dung_chung()
    lich_su = buoc_4_don_lich_su()
    csdl = buoc_5_kiem_tra_va_sao_luu()

    try:
        thong_ke = ss.stats()
    except Exception:
        thong_ke = {}

    giay = (datetime.now() - bat_dau).total_seconds()
    dang_online = thong_ke.get("online", "—")
    log(f"XONG sau {giay:.2f} giây — đang online: {dang_online} phiên")

    trang_thai = {
        "last_run": now_str(),
        "duration_seconds": round(giay, 3),
        "dry_run": DRY,
        "reaped_stale": phien_chet,
        "revoked_expired": het_han,
        "sharing_alerts": dung_chung,
        "purged_history": lich_su,
        "db_integrity": csdl.get("integrity", ""),
        "db_backup": csdl.get("backup", ""),
        "errors": csdl.get("error", ""),
        "active_sessions": thong_ke.get("online", 0),
        "distinct_machines": thong_ke.get("machines", 0),
        "session_timeout": config.SESSION_TIMEOUT,
        "heartbeat_seconds": config.HEARTBEAT_SECONDS,
    }
    try:
        STATUS_FILE.write_text(
            json.dumps(trang_thai, ensure_ascii=False, indent=2),
            encoding="utf-8")
    except Exception as e:
        log(f"⚠ Không ghi được cron_status.json: {e}")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:            # pragma: no cover
        import traceback
        log(f"⚠⚠ LỖI KHÔNG LƯỜNG TRƯỚC: {e}")
        log(traceback.format_exc())
        sys.exit(1)
