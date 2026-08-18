#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/mysql_compat.py — CHAY MA NGUON SQLite TREN MySQL / MariaDB
================================================================

VAN DE
------
`license_manager.py` va `sessions.py` duoc viet cho SQLite: dung dau `?` lam
cho dien tham so, doc dong bang `row["cot"]`, goi `PRAGMA`, va khai bao bang
bang cu phap SQLite. Hosting cPanel (tenten.vn) cung cap MySQL/MariaDB kem
phpMyAdmin, khong co SQLite.

CACH GIAI QUYET
---------------
KHONG sua 87 cau lenh SQL rai rac trong ma nguon (de sot, kho kiem thu). Thay
vao do dat MOT LOP DEM giua ma nguon va PyMySQL, lop nay:

  1. Doi dau `?` thanh `%s`            — cho dien tham so cua PyMySQL
  2. Dich cau lenh sang phuong ngu MySQL bang thu vien `sqlglot`
     (tu dat dau nhay huyen cho tu khoa nhu `key`, doi AUTOINCREMENT…)
  3. Tra ve dong du lieu vua truy cap duoc bang TEN COT lan CHI SO
     (`row["username"]` va `row[0]` deu chay) — ban SQLite dung ca hai kieu
  4. Nuot cac cau `PRAGMA` va `CREATE TABLE/INDEX`:
     lieu do MySQL khong hieu, va luoc do da duoc tao san tu
     `core/schema_mysql.sql`
  5. Doi `PRAGMA table_info(x)` thanh `SHOW COLUMNS FROM x`, giu nguyen vi tri
     `r[1]` = ten cot nhu ma nguon dang mong doi

Ket qua: `license_manager.py` va `sessions.py` GIU NGUYEN, khong sua mot dong.

BAT CHE DO MySQL
----------------
Dat cac bien moi truong (cPanel -> Setup Python App -> Environment variables):

    NGAN_DB_HOST = localhost
    NGAN_DB_NAME = taikhoan_nganstudio
    NGAN_DB_USER = taikhoan_ngan
    NGAN_DB_PASS = <mat khau>
    NGAN_DB_PORT = 3306          (khong bat buoc)

Khong dat NGAN_DB_NAME -> ung dung tu dong chay tiep bang SQLite nhu cu.
Nho vay ban co the quay lai SQLite bat cu luc nao ma khong phai sua ma nguon.

Goi mot lan luc khoi dong:   mysql_compat.apply()
"""

from __future__ import annotations

import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

BASE_DIR = Path(__file__).resolve().parent
SCHEMA_FILE = BASE_DIR / "schema_mysql.sql"

_lock = threading.Lock()
_applied = False
_schema_ready = False


# ══════════════════════════════════════════════════════════════════════════════
# CAU HINH
# ══════════════════════════════════════════════════════════════════════════════

def config() -> Dict[str, Any]:
    return {
        "host": os.environ.get("NGAN_DB_HOST", "localhost").strip() or "localhost",
        "port": int(os.environ.get("NGAN_DB_PORT", "3306") or 3306),
        "user": os.environ.get("NGAN_DB_USER", "").strip(),
        "password": os.environ.get("NGAN_DB_PASS", ""),
        "database": os.environ.get("NGAN_DB_NAME", "").strip(),
    }


def enabled() -> bool:
    """True khi da khai bao du thong tin ket noi MySQL."""
    c = config()
    return bool(c["database"] and c["user"])


def describe() -> str:
    c = config()
    if not enabled():
        return "SQLite (chua cau hinh MySQL)"
    return f"MySQL {c['user']}@{c['host']}:{c['port']}/{c['database']}"


# ══════════════════════════════════════════════════════════════════════════════
# DICH CAU LENH SQLite -> MySQL
# ══════════════════════════════════════════════════════════════════════════════

_cache: Dict[str, Optional[str]] = {}

# Cau lenh chi co y nghia voi SQLite -> bo qua (luoc do da tao tu file .sql)
_BO_QUA = re.compile(
    r"^\s*(PRAGMA\b"
    r"|CREATE\s+(UNIQUE\s+)?INDEX\b"
    r"|CREATE\s+TABLE\b"
    r"|ALTER\s+TABLE\b"
    r"|VACUUM\b"
    r"|ANALYZE\b)",
    re.IGNORECASE)

_PRAGMA_TABLE_INFO = re.compile(
    r"^\s*PRAGMA\s+table_info\s*\(\s*[\"'`]?(\w+)[\"'`]?\s*\)", re.IGNORECASE)


def _dich(sql: str) -> Optional[str]:
    """
    Dich mot cau lenh sang MySQL.
    Tra ve None nghia la "bo qua cau nay, coi nhu da chay xong".
    """
    if sql in _cache:
        return _cache[sql]

    ket_qua: Optional[str]

    if _BO_QUA.match(sql):
        ket_qua = None
    else:
        try:
            import sqlglot
            ket_qua = sqlglot.transpile(sql, read="sqlite", write="mysql")[0]
        except Exception:
            # Chua cai sqlglot, hoac cau lenh no khong doc duoc -> dung ban du
            # phong. Hau het cau lenh trong du an la SQL chuan nen chay duoc,
            # chi phai xu ly rieng cac TU KHOA cua MySQL bi dung lam ten cot.
            ket_qua = _dat_dau_nhay_tu_khoa(sql)

    if ket_qua is not None:
        ket_qua = ket_qua.replace("?", "%s")

    _cache[sql] = ket_qua
    return ket_qua


# Ten cot trong du an trung voi tu khoa cua MySQL -> phai boc dau nhay huyen.
# `key` va `value` nam trong bang app_config.
_TU_KHOA = ("key", "value")

_RE_TU_KHOA = {
    tk: re.compile(r"(?<![\w`.'\"])" + tk + r"(?![\w`'\"])", re.IGNORECASE)
    for tk in _TU_KHOA
}


def _dat_dau_nhay_tu_khoa(sql: str) -> str:
    """
    Ban du phong khi khong co sqlglot: boc dau nhay huyen quanh cac ten cot
    trung tu khoa MySQL, nhung KHONG dung toi phan nam trong chuoi nhay don.
    """
    # Tach cau lenh thanh cac doan ngoai chuoi / trong chuoi
    doan = re.split(r"('(?:[^']|'')*')", sql)
    for i in range(0, len(doan), 2):          # chi xu ly doan NGOAI chuoi
        for tk, rx in _RE_TU_KHOA.items():
            doan[i] = rx.sub(f"`{tk}`", doan[i])
    return "".join(doan)


# ══════════════════════════════════════════════════════════════════════════════
# DONG DU LIEU — TRUY CAP DUOC BANG TEN COT LAN CHI SO
# ══════════════════════════════════════════════════════════════════════════════

class Row(dict):
    """
    Giong `sqlite3.Row` nhung ke thua `dict` nen `dict(row)` van chay.

        row["username"]   -> theo ten cot
        row[0]            -> theo thu tu cot
        row.keys()        -> danh sach ten cot
    """

    __slots__ = ()

    def __getitem__(self, k):
        if isinstance(k, int):
            try:
                return list(self.values())[k]
            except IndexError:
                raise IndexError(f"Dòng chỉ có {len(self)} cột, không có cột {k}")
        return dict.__getitem__(self, k)

    def __iter__(self):
        # sqlite3.Row lap qua GIA TRI; dict lap qua KHOA.
        # Ma nguon dung `dict(row)` (can khoa) va `for r in cur.fetchall()`
        # (lap qua danh sach dong, khong lien quan). Giu nguyen kieu dict de
        # `dict(row)` chay dung.
        return dict.__iter__(self)


# ══════════════════════════════════════════════════════════════════════════════
# BOC CON TRO VA KET NOI
# ══════════════════════════════════════════════════════════════════════════════

class Cursor:
    """Con tro bat chuoc sqlite3.Cursor."""

    def __init__(self, raw):
        self._c = raw
        self._cot_gia: Optional[List[Row]] = None   # ket qua gia lap (PRAGMA)

    # ── Chay cau lenh ────────────────────────────────────────────────────────

    def execute(self, sql: str, params: Sequence = ()):
        self._cot_gia = None

        # PRAGMA table_info(x) -> SHOW COLUMNS, giu r[1] = ten cot
        m = _PRAGMA_TABLE_INFO.match(sql)
        if m:
            bang = m.group(1)
            try:
                self._c.execute(f"SHOW COLUMNS FROM `{bang}`")
                cot = self._c.fetchall()
            except Exception:
                cot = []
            # sqlite tra (cid, name, type, notnull, dflt, pk) -> r[1] la ten
            self._cot_gia = [
                Row({"cid": i, "name": (r.get("Field") if isinstance(r, dict) else r[0]),
                     "type": "", "notnull": 0, "dflt_value": None, "pk": 0})
                for i, r in enumerate(cot)]
            return self

        cau = _dich(sql)
        if cau is None:                 # cau lenh danh rieng cho SQLite
            self._cot_gia = []
            return self

        self._c.execute(cau, tuple(params) if params else None)
        return self

    def executemany(self, sql: str, seq):
        cau = _dich(sql)
        if cau is None:
            return self
        self._c.executemany(cau, [tuple(p) for p in seq])
        return self

    # ── Lay ket qua ──────────────────────────────────────────────────────────

    def fetchone(self):
        if self._cot_gia is not None:
            return self._cot_gia[0] if self._cot_gia else None
        r = self._c.fetchone()
        return Row(r) if r is not None else None

    def fetchall(self) -> List[Row]:
        if self._cot_gia is not None:
            return list(self._cot_gia)
        return [Row(r) for r in self._c.fetchall()]

    def fetchmany(self, size: int = 1) -> List[Row]:
        if self._cot_gia is not None:
            return list(self._cot_gia[:size])
        return [Row(r) for r in self._c.fetchmany(size)]

    def __iter__(self):
        return iter(self.fetchall())

    # ── Thuoc tinh ───────────────────────────────────────────────────────────

    @property
    def lastrowid(self):
        return self._c.lastrowid

    @property
    def rowcount(self):
        return self._c.rowcount

    @property
    def description(self):
        return self._c.description

    def close(self):
        try:
            self._c.close()
        except Exception:
            pass


class Connection:
    """Ket noi bat chuoc sqlite3.Connection."""

    def __init__(self, raw):
        self._con = raw
        self.row_factory = None       # ma nguon co gan thuoc tinh nay, cho phep

    def cursor(self) -> Cursor:
        return Cursor(self._con.cursor())

    def execute(self, sql: str, params: Sequence = ()) -> Cursor:
        """sqlite3.Connection.execute() — tien tay tao con tro roi chay luon."""
        cur = self.cursor()
        cur.execute(sql, params)
        return cur

    def executemany(self, sql: str, seq) -> Cursor:
        cur = self.cursor()
        cur.executemany(sql, seq)
        return cur

    def commit(self):
        self._con.commit()

    def rollback(self):
        try:
            self._con.rollback()
        except Exception:
            pass

    def close(self):
        try:
            self._con.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        if a and a[0]:
            self.rollback()
        else:
            self.commit()
        return False


# ══════════════════════════════════════════════════════════════════════════════
# MO KET NOI
# ══════════════════════════════════════════════════════════════════════════════

def _mo_ket_noi_tho():
    import pymysql
    from pymysql.cursors import DictCursor

    c = config()
    return pymysql.connect(
        host=c["host"], port=c["port"], user=c["user"],
        password=c["password"], database=c["database"],
        charset="utf8mb4",              # BAT BUOC: ten goi cuoc co emoji
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=10,
        read_timeout=30,
        write_timeout=30,
        init_command="SET SESSION sql_mode='STRICT_TRANS_TABLES'",
    )


def connect() -> Connection:
    """Ham thay the cho `license_manager.connect()`."""
    ensure_schema()
    return Connection(_mo_ket_noi_tho())


# ══════════════════════════════════════════════════════════════════════════════
# TAO LUOC DO LAN DAU
# ══════════════════════════════════════════════════════════════════════════════

def _bo_ghi_chu(dong: str) -> str:
    """
    Bo phan ghi chu `--` o cuoi dong, NHUNG khong dung toi dau `--` nam trong
    chuoi (vi du gia tri mac dinh '#7c3aed' khong sao, nhung neu sau nay co
    chuoi chua '--' thi van an toan).
    """
    trong_nhay = False
    i = 0
    while i < len(dong):
        c = dong[i]
        if c == "'":
            trong_nhay = not trong_nhay
        elif not trong_nhay and c == "-" and dong[i:i + 2] == "--":
            return dong[:i]
        i += 1
    return dong


def _tach_cau_lenh(sql_text: str) -> List[str]:
    """
    Tach file .sql thanh tung cau lenh.

    Phai bo ghi chu `--` TRUOC khi cat theo dau `;`, ke ca ghi chu nam CUOI
    DONG (vi du "`signature` VARCHAR(128) DEFAULT '',  -- chu ky HMAC").
    Neu chi bo nhung dong bat dau bang `--` thi phan ghi chu con lai se dinh
    vao cau lenh va lam hong cu phap.
    """
    sach = "\n".join(_bo_ghi_chu(d) for d in sql_text.splitlines())
    return [c.strip() for c in sach.split(";") if c.strip()]


def ensure_schema(force: bool = False) -> None:
    """
    Chay `schema_mysql.sql` mot lan de chac chan cac bang da ton tai.
    Moi cau lenh deu la CREATE TABLE IF NOT EXISTS nen chay lai vo hai.
    """
    global _schema_ready
    if _schema_ready and not force:
        return
    with _lock:
        if _schema_ready and not force:
            return
        if not SCHEMA_FILE.exists():
            raise FileNotFoundError(f"Thiếu file lược đồ: {SCHEMA_FILE}")

        con = _mo_ket_noi_tho()
        try:
            cur = con.cursor()
            for cau in _tach_cau_lenh(SCHEMA_FILE.read_text(encoding="utf-8")):
                cur.execute(cau)
            con.commit()
            _them_cot_thieu(cur, con)
            _nang_cap_cot(cur, con)
        finally:
            con.close()
        _schema_ready = True


# Cac cot can noi rong cho ban da cai tu truoc. CREATE TABLE IF NOT EXISTS
# KHONG sua duoc bang da ton tai, nen phai ALTER rieng.
#   (ten_bang, ten_cot, kieu_moi, kieu_cu_can_doi)
_CAN_NOI_RONG = [
    ("app_config", "value", "MEDIUMTEXT", ("text",)),
]


def cot_theo_ban_ve() -> Dict[str, List[tuple]]:
    """
    Doc `schema_mysql.sql` -> {ten_bang: [(ten_cot, khai_bao), ...]}

    Ban ve la NGUON SU THAT DUY NHAT ve cau truc bang. Doc thang tu do thay vi
    chep cung danh sach cot vao day, de sau nay them cot moi chi phai sua mot
    cho.
    """
    if not SCHEMA_FILE.exists():
        return {}
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    ra: Dict[str, List[tuple]] = {}
    for m in re.finditer(
            r"CREATE TABLE IF NOT EXISTS `(\w+)`\s*\((.*?)\n\)\s*ENGINE", sql, re.S):
        ten_bang, than = m.group(1), m.group(2)
        cot = []
        for dong in than.splitlines():
            d = dong.strip().rstrip(",")
            if not d or d.startswith("--"):
                continue
            if re.match(r"^(PRIMARY|UNIQUE|KEY|CONSTRAINT|INDEX|FOREIGN)\b", d, re.I):
                continue
            k = re.match(r"^`(\w+)`\s+(.+?)\s*$", d)
            if k:
                cot.append((k.group(1), re.sub(r"\s*--.*$", "", k.group(2)).strip()))
        if cot:
            ra[ten_bang] = cot
    return ra


def _them_cot_thieu(cur, con) -> None:
    """
    Them cac cot co trong ban ve nhung chua co trong bang that.

    VI SAO PHAI LAM O DAY (loi phat hien 02/08/2026):
        `CREATE TABLE IF NOT EXISTS` KHONG dong den bang da ton tai, con moi
        cau `ALTER TABLE` do license_manager sinh ra deu bi _BO_QUA nuot di
        (co y: tren may chu, luoc do lay tu file .sql). Hai dieu do cong lai
        khien CSDL MySQL cai tu ban cu KHONG BAO GIO nhan duoc cot moi.

        Hau qua that: ngay 02/08 bang `users` them `created_by` va `perms`.
        May chu cu se hong ngay khi tao tai khoan:
            (1054, "Unknown column 'created_by' in 'field list'")

        Ham nay bit ke ho do: moi lan khoi dong, doi chieu bang that voi ban ve
        va tu them phan con thieu. Chay lai vo hai.

    KHONG bao gio XOA hay SUA cot san co — chi THEM. Muon doi kieu cot thi
    khai o `_CAN_NOI_RONG` de co buoc kiem tra rieng.
    """
    for bang, cots in cot_theo_ban_ve().items():
        # Dung SHOW COLUMNS chu KHONG dung information_schema: cau nay chay
        # duoc tren ca MySQL that lan ban gia lap dung de kiem thu, nho vay
        # buoc nang cap nay duoc kiem chung truoc khi len may chu.
        try:
            cur.execute(f"SHOW COLUMNS FROM `{bang}`")
            dang_co = set()
            for r in cur.fetchall():
                v = r.get("Field") if isinstance(r, dict) else r[0]
                dang_co.add(str(v))
            if not dang_co:
                continue                      # bang chua ton tai -> CREATE lo roi
        except Exception as e:
            print(f"[CSDL] Khong doc duoc cot cua `{bang}`: {e}")
            continue

        for ten, khai_bao in cots:
            if ten in dang_co:
                continue
            try:
                cur.execute(f"ALTER TABLE `{bang}` ADD COLUMN `{ten}` {khai_bao}")
                con.commit()
                print(f"[CSDL] Da them cot {bang}.{ten} ({khai_bao})")
            except Exception as e:
                # Khong lam sap ung dung — bao that ro de nguoi quan tri chay
                # tools/tao_mysql.py bang tay.
                print(f"[CSDL] KHONG them duoc {bang}.{ten}: {e}")
                print(f"[CSDL] Hay chay:  python tools/tao_mysql.py")


def _nang_cap_cot(cur, con) -> None:
    """
    Noi rong cac cot da chat so voi du lieu hien nay. Chay lai vo hai: chi
    ALTER khi kieu cot dang thuc su la kieu cu.

    VI SAO CAN: bang `app_config` doi truoc dung TEXT (65 KB). Noi dung gioi
    thieu + huong dan cai dat + dieu khoan phap ly nay da ~18 KB va se con dai
    them. MySQL chay che do khong nghiem ngat se CAT CUT am tham thay vi bao
    loi, lam hong chuoi JSON.
    """
    for bang, cot, kieu_moi, kieu_cu in _CAN_NOI_RONG:
        try:
            cur.execute(
                "SELECT DATA_TYPE FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s "
                "AND COLUMN_NAME = %s", (bang, cot))
            row = cur.fetchone()
            if not row:
                continue
            hien_tai = str(
                row.get("DATA_TYPE") if isinstance(row, dict) else row[0]
            ).strip().lower()
            if hien_tai not in kieu_cu:
                continue          # da rong roi, khong dung den
            cur.execute(f"ALTER TABLE `{bang}` MODIFY `{cot}` {kieu_moi}")
            con.commit()
            print(f"[CSDL] Da noi rong {bang}.{cot}: {hien_tai} -> {kieu_moi}")
        except Exception as e:
            # Khong duoc lam sap ung dung chi vi mot buoc noi rong that bai
            # (vi du tai khoan hosting khong co quyen ALTER).
            print(f"[CSDL] Bo qua noi rong {bang}.{cot}: {e}")


def seed_plans() -> int:
    """
    Nap bang gia mac dinh neu bang `plans` con rong.
    (Ban SQLite lam viec nay trong init_license_schema, ma ta da nuot di.)
    """
    import license_manager as lic

    con = connect()
    try:
        cur = con.cursor()
        cur.execute("SELECT COUNT(*) AS c FROM plans")
        if int(cur.fetchone()["c"]) > 0:
            return 0
        n = 0
        for p in lic.DEFAULT_PLANS.values():
            cur.execute(
                "INSERT INTO plans (code,name,days,price,color,icon,descr,"
                "sort_order,enabled) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1)",
                (p["code"], p["name"], p["days"], p["price"], p["color"],
                 p["icon"], p["desc"], p["order"]))
            n += 1
        con.commit()
        return n
    finally:
        con.close()


# ══════════════════════════════════════════════════════════════════════════════
# GAN VAO MA NGUON
# ══════════════════════════════════════════════════════════════════════════════

def apply() -> bool:
    """
    Thay `license_manager.connect` bang ban MySQL.
    Tra ve True neu da chuyen sang MySQL, False neu van dung SQLite.

    Goi TRUOC moi thao tac CSDL (ngay dau app.py).
    """
    global _applied
    if not enabled():
        return False
    if _applied:
        return True

    import license_manager as lic

    ensure_schema()
    lic.connect = connect            # type: ignore[assignment]

    # sessions.py goi lic.connect() nen tu dong dung theo, khong can sua gi.
    try:
        import sessions as ss
        if getattr(ss, "lic", None) is not None:
            ss.lic.connect = connect     # type: ignore[assignment]
    except Exception:
        pass

    seed_plans()
    _applied = True
    return True


def health() -> Dict[str, Any]:
    """Kiem tra nhanh ket noi — dung cho /api/health va tools/self_test_mysql.py."""
    if not enabled():
        return {"ok": False, "engine": "sqlite", "message": "Chưa cấu hình MySQL"}
    try:
        con = _mo_ket_noi_tho()
        try:
            cur = con.cursor()
            cur.execute("SELECT VERSION() AS v")
            phien_ban = cur.fetchone()["v"]
            # Bang co the chua duoc tao (lan chay dau) — khong coi la loi ket noi
            try:
                cur.execute("SELECT COUNT(*) AS c FROM users")
                so_tk = cur.fetchone()["c"]
            except Exception:
                so_tk = None
        finally:
            con.close()
        return {"ok": True, "engine": "mysql", "version": phien_ban,
                "users": so_tk, "schema_ready": so_tk is not None,
                "target": describe()}
    except Exception as e:
        return {"ok": False, "engine": "mysql", "message": str(e),
                "target": describe()}
