#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/gia_lap_mysql.py — TRINH DIEU KHIEN MySQL GIA LAP (CHI DE KIEM THU)
=========================================================================

DUNG DE LAM GI
--------------
May tinh dung de phat trien khong phai luc nao cung cai duoc MySQL. File nay
gia lap thu vien `pymysql` nhung ben duoi luu bang SQLite trong bo nho, DONG
THOI AP DAT DUNG NHUNG RANG BUOC CUA MySQL de bat loi som:

  * Chi chap nhan cho dien tham so `%s` — dung `?` la bao loi ngay
    (bat duoc loi quen dich cau lenh)
  * Tra ve dong du lieu dang `dict` giong `pymysql.cursors.DictCursor`
  * Hieu duoc luoc do MySQL trong `core/schema_mysql.sql`
    (ENGINE=InnoDB, `KEY ... (...)`, TINYINT, AUTO_INCREMENT…)
  * Hieu `SHOW COLUMNS FROM x` va `SELECT VERSION()`

KHONG DUNG FILE NAY TREN MAY CHU THAT. Tren may chu, `mysql_compat.py` nap
`pymysql` that. File nay chi duoc cac script kiem thu goi vao.

  from tools import gia_lap_mysql
  gia_lap_mysql.cai_dat()        # tu day tro di `import pymysql` -> ban gia lap
"""

from __future__ import annotations

import re
import sqlite3
import sys
import types
from typing import Any, Dict, List, Optional, Sequence

_kho: Dict[str, sqlite3.Connection] = {}      # ten CSDL -> ket noi dung chung


# ══════════════════════════════════════════════════════════════════════════════
# DICH CAU LENH MySQL -> SQLite (chi phuc vu gia lap)
# ══════════════════════════════════════════════════════════════════════════════

def _bo_duoi_bang(sql: str) -> str:
    """Bo ENGINE=..., DEFAULT CHARSET=..., COLLATE=... o cuoi CREATE TABLE."""
    return re.sub(
        r"\)\s*ENGINE\s*=\s*\w+.*?$", ")", sql,
        flags=re.IGNORECASE | re.DOTALL)


def _tach_chi_muc(sql: str):
    """
    SQLite khong cho khai bao `KEY tenchimuc (cot)` ben trong CREATE TABLE.
    Tach chung ra thanh cac cau CREATE INDEX rieng.
    Tra ve (cau_create_table, [cac_cau_create_index]).
    """
    m = re.match(r"^\s*CREATE\s+TABLE\s+(IF\s+NOT\s+EXISTS\s+)?`?(\w+)`?\s*\((.*)\)\s*$",
                 sql, re.IGNORECASE | re.DOTALL)
    if not m:
        return sql, []

    bang = m.group(2)
    than = m.group(3)

    # Tach theo dau phay o muc ngoac ngoai cung
    phan: List[str] = []
    sau = 0
    hien = ""
    for ch in than:
        if ch == "(":
            sau += 1
        elif ch == ")":
            sau -= 1
        if ch == "," and sau == 0:
            phan.append(hien)
            hien = ""
        else:
            hien += ch
    if hien.strip():
        phan.append(hien)

    giu: List[str] = []
    chi_muc: List[str] = []
    for p in phan:
        s = p.strip()
        mk = re.match(r"^(UNIQUE\s+)?KEY\s+`?(\w+)`?\s*\((.+)\)$", s, re.IGNORECASE)
        if mk:
            duy_nhat = "UNIQUE " if mk.group(1) else ""
            chi_muc.append(
                f"CREATE {duy_nhat}INDEX IF NOT EXISTS {mk.group(2)} "
                f"ON {bang} ({mk.group(3)})")
            continue
        giu.append(s)

    return f"CREATE TABLE IF NOT EXISTS `{bang}` (\n  " + ",\n  ".join(giu) + "\n)", chi_muc


def _kieu_du_lieu(sql: str) -> str:
    """Doi kieu rieng cua MySQL sang kieu SQLite hieu duoc."""
    sql = re.sub(r"\bINT\s+NOT\s+NULL\s+AUTO_INCREMENT\b",
                 "INTEGER", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bAUTO_INCREMENT\b", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bTINYINT\s*\(\s*\d+\s*\)", "INTEGER", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bBIGINT\b", "INTEGER", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bVARCHAR\s*\(\s*\d+\s*\)", "TEXT", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bINT\b", "INTEGER", sql, flags=re.IGNORECASE)
    return sql


def _ddl(sql: str) -> List[str]:
    """Chuyen mot cau CREATE TABLE cua MySQL thanh cac cau SQLite tuong duong."""
    sql = _bo_duoi_bang(sql)
    ban_bang, chi_muc = _tach_chi_muc(sql)
    ban_bang = _kieu_du_lieu(ban_bang)
    # PRIMARY KEY (`id`) rieng + cot INTEGER -> gop lai cho SQLite tu tang
    ban_bang = re.sub(r"`id`\s+INTEGER\b", "`id` INTEGER PRIMARY KEY AUTOINCREMENT",
                      ban_bang, count=1, flags=re.IGNORECASE)
    if "PRIMARY KEY AUTOINCREMENT" in ban_bang.upper():
        ban_bang = re.sub(r",\s*PRIMARY\s+KEY\s*\(\s*`?id`?\s*\)", "",
                          ban_bang, flags=re.IGNORECASE)
    return [ban_bang] + chi_muc


# ══════════════════════════════════════════════════════════════════════════════
# CON TRO GIA LAP
# ══════════════════════════════════════════════════════════════════════════════

class _Cursor:
    def __init__(self, con: sqlite3.Connection):
        self._con = con
        self._cur = con.cursor()

    def execute(self, sql: str, params: Optional[Sequence] = None):
        sql = (sql or "").strip()

        # ── Rang buoc quan trong nhat: MySQL KHONG hieu dau `?` ─────────────
        if "?" in re.sub(r"'[^']*'", "", sql):
            raise RuntimeError(
                "SQL còn dấu '?' — MySQL chỉ nhận '%s'. "
                f"Câu lệnh chưa được dịch:\n  {sql[:200]}")

        # SHOW COLUMNS FROM x
        m = re.match(r"^SHOW\s+COLUMNS\s+FROM\s+`?(\w+)`?", sql, re.IGNORECASE)
        if m:
            self._cur.execute(f"PRAGMA table_info(`{m.group(1)}`)")
            hang = self._cur.fetchall()
            self._gia = [{"Field": r[1], "Type": r[2], "Null": "YES",
                          "Key": "", "Default": r[4], "Extra": ""} for r in hang]
            return self

        if re.match(r"^SELECT\s+VERSION\s*\(\s*\)", sql, re.IGNORECASE):
            self._gia = [{"v": "8.0.0-gia-lap"}]
            return self

        if re.match(r"^SET\s+", sql, re.IGNORECASE):
            self._gia = []
            return self

        self._gia = None

        # CREATE TABLE cua MySQL -> nhieu cau SQLite
        if re.match(r"^CREATE\s+TABLE\b", sql, re.IGNORECASE):
            for cau in _ddl(sql):
                self._cur.execute(cau)
            return self

        self._cur.execute(sql.replace("%s", "?"), tuple(params or ()))
        return self

    def executemany(self, sql: str, seq):
        if "?" in re.sub(r"'[^']*'", "", sql):
            raise RuntimeError(f"SQL còn dấu '?': {sql[:200]}")
        self._gia = None
        self._cur.executemany(sql.replace("%s", "?"), [tuple(p) for p in seq])
        return self

    def _dong(self, r) -> Dict[str, Any]:
        return {k: r[k] for k in r.keys()}

    def fetchone(self):
        if getattr(self, "_gia", None) is not None:
            return self._gia[0] if self._gia else None
        r = self._cur.fetchone()
        return self._dong(r) if r is not None else None

    def fetchall(self):
        if getattr(self, "_gia", None) is not None:
            return list(self._gia)
        return [self._dong(r) for r in self._cur.fetchall()]

    def fetchmany(self, size=1):
        if getattr(self, "_gia", None) is not None:
            return list(self._gia[:size])
        return [self._dong(r) for r in self._cur.fetchmany(size)]

    @property
    def lastrowid(self):
        return self._cur.lastrowid

    @property
    def rowcount(self):
        return self._cur.rowcount

    @property
    def description(self):
        return self._cur.description

    def close(self):
        try:
            self._cur.close()
        except Exception:
            pass


class _Connection:
    def __init__(self, ten_csdl: str):
        if ten_csdl not in _kho:
            con = sqlite3.connect(f"file:{ten_csdl}?mode=memory&cache=shared",
                                  uri=True, check_same_thread=False)
            con.row_factory = sqlite3.Row
            _kho[ten_csdl] = con
        self._con = _kho[ten_csdl]

    def cursor(self):
        return _Cursor(self._con)

    def commit(self):
        self._con.commit()

    def rollback(self):
        self._con.rollback()

    def close(self):
        pass            # giu ket noi de du lieu trong bo nho khong bi xoa


# ══════════════════════════════════════════════════════════════════════════════
# CAI DAT
# ══════════════════════════════════════════════════════════════════════════════

def cai_dat() -> None:
    """Dang ky module `pymysql` gia lap vao sys.modules."""
    gia = types.ModuleType("pymysql")

    def connect(**kw):
        return _Connection(kw.get("database", "test"))

    gia.connect = connect                       # type: ignore[attr-defined]
    gia.Error = Exception                       # type: ignore[attr-defined]

    con_tro = types.ModuleType("pymysql.cursors")
    con_tro.DictCursor = object                 # type: ignore[attr-defined]
    gia.cursors = con_tro                       # type: ignore[attr-defined]

    sys.modules["pymysql"] = gia
    sys.modules["pymysql.cursors"] = con_tro


def xoa_du_lieu() -> None:
    """Xoa sach CSDL gia lap giua cac lan kiem thu."""
    _kho.clear()
