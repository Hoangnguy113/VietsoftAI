#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/sessions.py — "1 TAI KHOAN = 1 PHIEN DANG SONG"

NGUYEN LY (giong Netflix / Spotify):
    May chu giu mot phien dang song cho moi tai khoan. Phan mem khach diem danh
    (heartbeat) lien tuc. Ai dang nhap sau se THU HOI phien truoc.

    May A dang nhap  -> tao phien A
                        | heartbeat moi 20 giay -> 200 OK
    May B dang nhap  -> (hoi xac nhan) -> thu hoi phien A, tao phien B
    May A heartbeat  -> 409 KICKED  -> phan mem tu thoat (<= 20 giay)

VI SAO PHAI CO reap_stale():
    Neu khach mat dien / phan mem treo, phien cu khong duoc dong tu te. Khong
    don thi tai khoan bi KHOA CUNG, khach khong vao lai duoc. Phien khong diem
    danh qua SESSION_TIMEOUT giay se bi coi la da chet va tu dong giai phong.

Bang `sessions` nam chung file CSDL voi `users`, dung ket noi cua
license_manager de bao dam cung mot duong dan va cung che do WAL.
"""

from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import license_manager as lic  # noqa: E402  (core/ da nam trong sys.path)

import config

# Ly do thu hoi phien
R_KICKED = "KICKED"      # bi may khac dang nhap de len
R_LOGOUT = "LOGOUT"      # nguoi dung thoat phan mem dung cach
R_ADMIN = "ADMIN"       # quan tri vien da thu cong
R_EXPIRED = "EXPIRED"     # het han ban quyen
R_STALE = "STALE"       # mat lien lac qua lau


# ──────────────────────────────────────────────────────────────────────────────
# TAO BANG
# ──────────────────────────────────────────────────────────────────────────────

def _has_column(cur, table: str, column: str) -> bool:
    """Kiem tra cot da ton tai chua (chay duoc ca SQLite lan MySQL qua lop dem)."""
    try:
        cur.execute(f"PRAGMA table_info({table})")
        return any((r[1] if not isinstance(r, dict) else r.get("name")) == column
                   for r in cur.fetchall())
    except Exception:
        return True          # khong do duoc thi coi nhu co, tranh lam hong app


def init_schema() -> None:
    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT NOT NULL,
                token         TEXT NOT NULL UNIQUE,
                machine_label TEXT DEFAULT '',
                hwid          TEXT DEFAULT '',
                ip            TEXT DEFAULT '',
                app_version   TEXT DEFAULT '',
                created_at    TEXT DEFAULT '',
                last_seen     TEXT DEFAULT '',
                beats         INTEGER DEFAULT 0,
                revoked       INTEGER DEFAULT 0,
                revoke_reason TEXT DEFAULT ''
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sess_user "
                    "ON sessions(username, revoked)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sess_token ON sessions(token)")

        # ── Nang cap tu ban cu: bo sung cot ma may ──────────────────────────
        if not _has_column(cur, "sessions", "hwid"):
            try:
                cur.execute("ALTER TABLE sessions ADD COLUMN hwid TEXT DEFAULT ''")
            except Exception:
                pass

        # ── CHOT CHAN CUNG O TANG CSDL ─────────────────────────────────────
        # Chi so DUY NHAT MOT PHAN: moi tai khoan nhieu nhat MOT dong revoked=0.
        # Du hai may bam dang nhap cung mot phan nghin giay, CSDL van chi cho
        # MOT dong ton tai — dong thu hai bi tu choi ngay tu tang thap nhat.
        # (SQLite ho tro partial index tu 3.8.0; MySQL khong — o do ta dua vao
        #  giao dich + kiem tra lai sau khi chen, xem open_session.)
        # Don du lieu cu truoc: CSDL dang chay co the dang co nhieu phien song
        # cua cung mot tai khoan (di san cua luat cu) -> tao chi so se that bai.
        # Giu lai phien MOI NHAT, thu hoi cac phien con lai.
        try:
            cur.execute(
                "UPDATE sessions SET revoked=1, revoke_reason=? WHERE revoked=0 "
                "AND id NOT IN (SELECT MAX(id) FROM sessions WHERE revoked=0 "
                "               GROUP BY username)", (R_KICKED,))
        except Exception:
            pass

        try:
            cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_sess_one_live "
                        "ON sessions(username) WHERE revoked=0")
        except Exception:
            pass

        # ── Nhat ky cac phien CHAY NGOAI TUYEN do may khach khai bao ───────
        # Dung de phat hien chia se tai khoan bang cach rut day mang: neu hai
        # ma may khac nhau cua cung mot tai khoan co khoang offline CHONG LAN
        # nhau thi chac chan da co 2 luong chay song song.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS offline_runs (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                username   TEXT NOT NULL,
                hwid       TEXT DEFAULT '',
                machine    TEXT DEFAULT '',
                started_at TEXT DEFAULT '',
                ended_at   TEXT DEFAULT '',
                reported_at TEXT DEFAULT ''
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_off_user "
                    "ON offline_runs(username, started_at)")
        con.commit()
    finally:
        con.close()


def _now() -> datetime:
    return datetime.now()


def _fmt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _parse(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.strptime(str(s).strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _age_seconds(last_seen: Optional[str]) -> int:
    d = _parse(last_seen)
    if not d:
        return 10 ** 9
    return max(0, int((_now() - d).total_seconds()))


# ──────────────────────────────────────────────────────────────────────────────
# DON PHIEN CHET
# ──────────────────────────────────────────────────────────────────────────────

def reap_stale(con: Optional[sqlite3.Connection] = None) -> int:
    """
    Danh dau cac phien mat lien lac qua SESSION_TIMEOUT giay la da chet.
    Goi truoc moi lan kiem tra "tai khoan co dang duoc dung khong".
    """
    own = con is None
    con = con or lic.connect()
    try:
        cutoff = _fmt(_now() - timedelta(seconds=config.SESSION_TIMEOUT))
        cur = con.cursor()
        cur.execute(
            "UPDATE sessions SET revoked=1, revoke_reason=? "
            "WHERE revoked=0 AND (last_seen IS NULL OR last_seen < ?)",
            (R_STALE, cutoff))
        n = cur.rowcount or 0
        if own:
            con.commit()
        return n
    finally:
        if own:
            con.close()


# ──────────────────────────────────────────────────────────────────────────────
# TRUY VAN
# ──────────────────────────────────────────────────────────────────────────────

def active_session(username: str,
                   con: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
    """Phien dang song cua mot tai khoan (None neu khong co)."""
    own = con is None
    con = con or lic.connect()
    try:
        reap_stale(con)
        cur = con.cursor()
        cur.execute(
            "SELECT * FROM sessions WHERE username=? AND revoked=0 "
            "ORDER BY id DESC LIMIT 1", (username,))
        row = cur.fetchone()
        if own:
            con.commit()
        if not row:
            return None
        d = dict(row)
        d["idle_sec"] = _age_seconds(d.get("last_seen"))
        return d
    finally:
        if own:
            con.close()


def get_by_token(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM sessions WHERE token=?", (token,))
        row = cur.fetchone()
        if not row:
            return None
        d = dict(row)
        d["idle_sec"] = _age_seconds(d.get("last_seen"))
        return d
    finally:
        con.close()


def list_sessions(active_only: bool = True, limit: int = 300) -> List[Dict[str, Any]]:
    con = lic.connect()
    try:
        reap_stale(con)
        cur = con.cursor()
        if active_only:
            cur.execute("SELECT * FROM sessions WHERE revoked=0 "
                        "ORDER BY last_seen DESC LIMIT ?", (limit,))
        else:
            cur.execute("SELECT * FROM sessions ORDER BY id DESC LIMIT ?", (limit,))
        rows = [dict(r) for r in cur.fetchall()]
        con.commit()
        for d in rows:
            d["idle_sec"] = _age_seconds(d.get("last_seen"))
            d["online"] = (d["revoked"] == 0
                           and d["idle_sec"] < config.SESSION_TIMEOUT)
        return rows
    finally:
        con.close()


def stats() -> Dict[str, Any]:
    rows = list_sessions(active_only=True)
    return {
        "online": len(rows),
        "machines": len({r.get("machine_label") for r in rows if r.get("machine_label")}),
    }


# ──────────────────────────────────────────────────────────────────────────────
# MO / DONG PHIEN
# ──────────────────────────────────────────────────────────────────────────────

def revoke_all(username: str, reason: str = R_KICKED,
               con: Optional[sqlite3.Connection] = None) -> int:
    own = con is None
    con = con or lic.connect()
    try:
        cur = con.cursor()
        cur.execute(
            "UPDATE sessions SET revoked=1, revoke_reason=? "
            "WHERE username=? AND revoked=0", (reason, username))
        n = cur.rowcount or 0
        if own:
            con.commit()
        return n
    finally:
        if own:
            con.close()


def _holder_payload(h: Dict[str, Any]) -> Dict[str, Any]:
    """Thong tin may dang giu phien — de man dang nhap hien cho nguoi dung."""
    idle = _age_seconds(h.get("last_seen"))
    return {
        "machine": h.get("machine_label") or "(không rõ)",
        "ip": h.get("ip") or "",
        "idle_sec": idle,
        "since": h.get("created_at") or "",
        # Con bao nhieu giay nua phien nay tu het hieu luc neu may kia da tat
        # dot ngot. Man dang nhap dung so nay lam dong ho dem nguoc.
        "free_in_sec": max(0, int(config.SESSION_TIMEOUT) - idle),
        "timeout_sec": int(config.SESSION_TIMEOUT),
    }


def _in_use_result(h: Dict[str, Any]) -> Dict[str, Any]:
    p = _holder_payload(h)
    return {
        "ok": False,
        "reason": "IN_USE",
        "holder": p,
        "message": (
            f"Tài khoản đang được dùng trên máy {p['machine']} "
            f"(hoạt động {p['idle_sec']} giây trước). "
            f"Hãy thoát phần mềm ở máy đó rồi đăng nhập lại."
        ),
    }


def open_session(username: str, machine_label: str = "", ip: str = "",
                 app_version: str = "", hwid: str = "",
                 force: bool = False) -> Dict[str, Any]:
    """
    Mo phien moi cho tai khoan — LUAT NGHIEM NGAT "1 TAI KHOAN = 1 LUONG".

    Khi config.SINGLE_SESSION_STRICT (mac dinh):
        * Dang co phien song  -> TU CHOI ({ok:False, reason:"IN_USE"}).
          KHONG co duong lach: tham so `force` bi BO QUA hoan toan.
        * Ngoai le duy nhat: phien dang giu co CUNG MA MAY (hwid) voi may dang
          goi -> chinh may do mo lai phan mem sau khi treo/crash, cho chiem lai
          ngay de khach khong phai cho het thoi gian cho.

    Tra ve:
      {ok: True,  token, kicked, reclaimed}   — vao duoc
      {ok: False, reason: "IN_USE", holder}   — may khac dang dung
    """
    init_schema()
    hwid = str(hwid or "").strip()[:80]
    con = lic.connect()
    try:
        cur = con.cursor()

        # Khoa ghi ngay tu dau giao dich -> hai yeu cau dong thoi bi xep hang,
        # khong the cung doc thay "khong co ai giu phien". SQLite: BEGIN
        # IMMEDIATE. MySQL/lop dem: bo qua, da co kiem tra lai sau khi chen.
        try:
            cur.execute("BEGIN IMMEDIATE")
        except Exception:
            pass

        reap_stale(con)

        # Con may nao dang giu phien?
        cur.execute(
            "SELECT * FROM sessions WHERE username=? AND revoked=0 "
            "ORDER BY id DESC LIMIT 1", (username,))
        row = cur.fetchone()
        holder = dict(row) if row else None

        reclaimed = False
        if holder:
            same_machine = bool(hwid) and str(holder.get("hwid") or "") == hwid
            auto_kick = getattr(config, "AUTO_KICK_FIRST_MACHINE", True)
            if config.SINGLE_SESSION_STRICT and not same_machine and not auto_kick:
                # TU CHOI khi chay che do khoa cung hoan toan.
                con.commit()
                return _in_use_result(holder)
            if not config.SINGLE_SESSION_STRICT and not force and not auto_kick:
                con.commit()
                return _in_use_result(holder)
            reclaimed = same_machine

        # Toi day: hoac khong co ai giu, hoac tu dong thu hoi phien may 1 (R_KICKED), hoac chinh may nay giu (chiem lai).
        kicked = revoke_all(username, R_LOGOUT if reclaimed else R_KICKED, con)

        token = secrets.token_urlsafe(32)
        now = _fmt(_now())
        cur.execute(
            "INSERT INTO sessions (username, token, machine_label, hwid, ip, "
            "app_version, created_at, last_seen, beats, revoked, revoke_reason) "
            "VALUES (?,?,?,?,?,?,?,?,0,0,'')",
            (username, token, str(machine_label or "")[:60], hwid,
             str(ip or "")[:45], str(app_version or "")[:20], now, now))
        con.commit()

        # ── KIEM TRA LAI SAU KHI CHEN (chong dua tren MySQL, noi khong co
        #    partial unique index). Neu vi ly do nao do van co 2 dong song,
        #    dong nao co id NHO HON thang; dong cua ta phai tu rut lui.
        cur.execute("SELECT id, token FROM sessions WHERE username=? AND revoked=0 "
                    "ORDER BY id ASC", (username,))
        live = [dict(r) for r in cur.fetchall()]
        if len(live) > 1 and live[0].get("token") != token:
            cur.execute("UPDATE sessions SET revoked=1, revoke_reason=? "
                        "WHERE token=?", (R_LOGOUT, token))
            con.commit()
            winner = next((r for r in live if r.get("token") != token), None)
            if winner:
                cur.execute("SELECT * FROM sessions WHERE id=?", (winner["id"],))
                w = cur.fetchone()
                if w:
                    return _in_use_result(dict(w))
            return {"ok": False, "reason": "IN_USE", "holder": {},
                    "message": "Tài khoản vừa được đăng nhập trên máy khác."}

        return {"ok": True, "token": token, "kicked": kicked,
                "reclaimed": reclaimed}
    except Exception:
        try:
            con.rollback()
        except Exception:
            pass
        raise
    finally:
        con.close()


def touch(token: str) -> Dict[str, Any]:
    """
    Diem danh. Phan mem khach goi moi HEARTBEAT_SECONDS giay.

    Tra ve:
      {ok: True, username, beats}
      {ok: False, reason: "NO_SESSION" | "KICKED" | "ADMIN" | "EXPIRED" | "STALE"}
    """
    if not token:
        return {"ok": False, "reason": "NO_SESSION",
                "message": "Thiếu mã phiên."}

    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT * FROM sessions WHERE token=?", (token,))
        row = cur.fetchone()
        if not row:
            return {"ok": False, "reason": "NO_SESSION",
                    "message": "Phiên không tồn tại. Hãy đăng nhập lại."}

        s = dict(row)
        if s["revoked"]:
            reason = s.get("revoke_reason") or R_KICKED
            msg = {
                R_KICKED: "Tài khoản của bạn vừa được đăng nhập ở máy khác.",
                R_ADMIN: "Phiên làm việc đã bị quản trị viên kết thúc.",
                R_EXPIRED: "Tài khoản đã hết hạn sử dụng.",
                R_STALE: "Phiên đã hết hiệu lực do mất kết nối quá lâu.",
                R_LOGOUT: "Phiên đã đóng.",
            }.get(reason, "Phiên đã kết thúc.")
            return {"ok": False, "reason": reason, "message": msg}

        # Mat lien lac qua lau -> coi nhu chet, buoc dang nhap lai
        if _age_seconds(s.get("last_seen")) > config.SESSION_TIMEOUT:
            cur.execute("UPDATE sessions SET revoked=1, revoke_reason=? WHERE id=?",
                        (R_STALE, s["id"]))
            con.commit()
            return {"ok": False, "reason": R_STALE,
                    "message": "Mất kết nối quá lâu, hãy đăng nhập lại."}

        cur.execute(
            "UPDATE sessions SET last_seen=?, beats=beats+1 WHERE id=?",
            (_fmt(_now()), s["id"]))
        con.commit()
        return {"ok": True, "username": s["username"], "beats": s["beats"] + 1}
    finally:
        con.close()


def close_session(token: str) -> bool:
    """Nguoi dung thoat phan mem — giai phong suat NGAY, khong doi timeout."""
    if not token:
        return False
    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute(
            "UPDATE sessions SET revoked=1, revoke_reason=? "
            "WHERE token=? AND revoked=0", (R_LOGOUT, token))
        con.commit()
        return (cur.rowcount or 0) > 0
    finally:
        con.close()


def revoke_by_id(session_id: int, reason: str = R_ADMIN) -> bool:
    con = lic.connect()
    try:
        cur = con.cursor()
        cur.execute("UPDATE sessions SET revoked=1, revoke_reason=? WHERE id=?",
                    (reason, int(session_id)))
        con.commit()
        return (cur.rowcount or 0) > 0
    finally:
        con.close()


def purge_old(days: int = 30) -> int:
    """Xoa lich su phien cu cho nhe CSDL."""
    con = lic.connect()
    try:
        cutoff = _fmt(_now() - timedelta(days=max(1, days)))
        cur = con.cursor()
        cur.execute("DELETE FROM sessions WHERE revoked=1 AND created_at < ?",
                    (cutoff,))
        n = cur.rowcount or 0
        con.commit()
        return n
    finally:
        con.close()


# ──────────────────────────────────────────────────────────────────────────────
# PHAT HIEN CHIA SE TAI KHOAN
# ──────────────────────────────────────────────────────────────────────────────

def sharing_report(hours: int = 24, min_machines: int = 3) -> List[Dict[str, Any]]:
    """
    Bo ma may nghia la mot tai khoan dung duoc o VO HAN may, chi khong duoc
    CUNG LUC. Ham nay bu lai: liet ke tai khoan xuat hien tren qua nhieu may
    khac nhau trong `hours` gio — dau hieu dang bi chia se.
    """
    con = lic.connect()
    try:
        cutoff = _fmt(_now() - timedelta(hours=max(1, hours)))
        cur = con.cursor()
        cur.execute(
            "SELECT username, COUNT(DISTINCT machine_label) AS machines, "
            "       COUNT(DISTINCT ip) AS ips, COUNT(*) AS logins "
            "FROM sessions WHERE created_at >= ? AND machine_label <> '' "
            "GROUP BY username HAVING machines >= ? "
            "ORDER BY machines DESC", (cutoff, int(min_machines)))
        return [dict(r) for r in cur.fetchall()]
    finally:
        con.close()


# ──────────────────────────────────────────────────────────────────────────────
# NHAT KY CHAY NGOAI TUYEN  (bit ke ho "rut day mang de chay nhieu may")
# ──────────────────────────────────────────────────────────────────────────────

def record_offline_runs(username: str, hwid: str, machine: str,
                        runs: List[Dict[str, Any]]) -> int:
    """
    Ghi lai cac khoang thoi gian may khach da chay bang VE NGOAI TUYEN.

    May khach tu khai bao o lan dang nhap online ke tiep. Khong the tin tuyet
    doi (khach co the sua), nhung ke chia se tai khoan thuong khong biet ma
    van gui — du de bat qua tang.
    """
    if not runs:
        return 0
    init_schema()
    con = lic.connect()
    try:
        cur = con.cursor()
        now = _fmt(_now())
        n = 0
        for r in runs[:50]:
            s = str(r.get("start", ""))[:30]
            e = str(r.get("end", ""))[:30]
            if not s:
                continue
            cur.execute(
                "SELECT id FROM offline_runs WHERE username=? AND hwid=? "
                "AND started_at=?", (username, str(hwid or "")[:80], s))
            if cur.fetchone():
                continue
            cur.execute(
                "INSERT INTO offline_runs (username, hwid, machine, started_at,"
                " ended_at, reported_at) VALUES (?,?,?,?,?,?)",
                (username, str(hwid or "")[:80], str(machine or "")[:60], s, e, now))
            n += 1
        con.commit()
        return n
    finally:
        con.close()


def offline_overlap_report(days: int = 30) -> List[Dict[str, Any]]:
    """
    Liet ke tai khoan co HAI MA MAY khac nhau chay ngoai tuyen CHONG LAN thoi
    gian nhau — bang chung ro rang cua viec dung chung tai khoan.
    """
    con = lic.connect()
    try:
        cutoff = _fmt(_now() - timedelta(days=max(1, days)))
        cur = con.cursor()
        cur.execute("SELECT * FROM offline_runs WHERE started_at >= ? "
                    "ORDER BY username, started_at", (cutoff,))
        rows = [dict(r) for r in cur.fetchall()]
    except Exception:
        return []
    finally:
        con.close()

    by_user: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        by_user.setdefault(r["username"], []).append(r)

    out: List[Dict[str, Any]] = []
    for user, items in by_user.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if (a.get("hwid") or "") == (b.get("hwid") or ""):
                    continue
                a1, a2 = _parse(a.get("started_at")), _parse(a.get("ended_at"))
                b1, b2 = _parse(b.get("started_at")), _parse(b.get("ended_at"))
                if not (a1 and a2 and b1 and b2):
                    continue
                if a1 < b2 and b1 < a2:            # hai khoang chong lan nhau
                    out.append({
                        "username": user,
                        "machine_a": a.get("machine") or "(không rõ)",
                        "machine_b": b.get("machine") or "(không rõ)",
                        "from": max(a1, b1).strftime("%Y-%m-%d %H:%M:%S"),
                        "to": min(a2, b2).strftime("%Y-%m-%d %H:%M:%S"),
                    })
                    break
            else:
                continue
            break
    return out
