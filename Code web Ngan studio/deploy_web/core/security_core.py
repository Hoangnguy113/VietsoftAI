#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
security_core.py — LOI BAO MAT & CHONG SAO CHEP
================================================
Nhiem vu:
  1. HWID  — sinh ma dinh danh may tinh duy nhat (CPU + MainBoard + O dia + MAC).
  2. Ky so — ky va xac thuc goi ban quyen bang HMAC-SHA256 (khong sua duoc file DB).
  3. Ma hoa — ma hoa/giai ma chuoi & file cau hinh bang AES-256 (fallback XOR+HMAC).
  4. Chong gia mao — phat hien doi gio he thong, phat hien sua DB thu cong.
  5. Kich hoat offline — sinh/kiem tra "ma kich hoat" gan voi HWID de ban cho khach.

Nguyen tac: KHONG co token hop le => KHONG chay duoc phan mem.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

BASE_DIR = Path(__file__).parent

# Duong dan ghi duoc — xem chu thich trong paths.py.
# File guard (.ngan_guard) phai ton tai lau dai, khong duoc nam o thu muc tam,
# neu khong co che chong doi gio he thong se mat tac dung sau moi lan tat app.
try:
    import paths as _paths
    DATA_DIR = _paths.data_dir()
except Exception:
    DATA_DIR = BASE_DIR / "data"
    DATA_DIR.mkdir(parents=True, exist_ok=True)

# Ho so may + dau van tay thoi gian (chong doi gio he thong)
_GUARD_FILE = DATA_DIR / ".ngan_guard"

# Ma may DA CHOT cho lan cai dat nay (chong HWID nhay lung tung giua cac lan chay)
_HWID_FILE = DATA_DIR / ".ngan_hwid"

# ──────────────────────────────────────────────────────────────────────────────
# KHOA BI MAT — chia nho de khong lo nguyen chuoi trong file .exe
# ──────────────────────────────────────────────────────────────────────────────

_K1 = b"Ng@n-Stud1o"
_K2 = b"-Ho@ngCh1Nguy-"
_K3 = b"v3.5-2026#Pr0Lic"
_K4 = bytes([0x5A, 0x3C, 0x91, 0x7E, 0xB2, 0x44, 0xD9, 0x06])


def _master_key() -> bytes:
    """Khoa chu — ghep tu 4 manh + bam 2 vong SHA-512."""
    raw = _K1 + _K2 + _K3 + _K4
    h1 = hashlib.sha512(raw).digest()
    return hashlib.sha256(h1 + _K3).digest()          # 32 byte


# ──────────────────────────────────────────────────────────────────────────────
# 1. HWID — DINH DANH MAY TINH
# ──────────────────────────────────────────────────────────────────────────────

def _win_query(cmd: str) -> str:
    """Chay lenh WMIC/PowerShell tren Windows, tra ve chuoi rong neu loi."""
    try:
        si = None
        if os.name == "nt":
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        out = subprocess.check_output(
            cmd, shell=True, stderr=subprocess.DEVNULL, timeout=8, startupinfo=si)
        return out.decode("utf-8", "ignore").strip()
    except Exception:
        return ""


# Cac gia tri "rac" ma nha san xuat hay dien bua vao BIOS -> khong dung lam ID
_JUNK_ID = {
    "", "0", "00", "none", "null", "n/a", "na", "default string", "system serial number",
    "to be filled by o.e.m.", "to be filled by oem", "to be filled by o.e.m",
    "chassis serial number", "base board serial number", "not applicable",
    "not specified", "unknown", "filled by oem", "oem", "x.x.x",
    "ffffffff-ffff-ffff-ffff-ffffffffffff", "00000000-0000-0000-0000-000000000000",
}


def _clean_id(v: str) -> str:
    """Chuan hoa & loai bo gia tri rac."""
    v = " ".join(str(v or "").split()).strip()
    return "" if v.lower() in _JUNK_ID else v


def _win_prop(wmic_cls: str, cim_cls: str, prop: str) -> str:
    """
    Doc mot thuoc tinh phan cung tren Windows.

    Windows 11 24H2 tro di da GO BO wmic.exe -> phai co duong lui bang
    PowerShell/CIM, neu khong toan bo thanh phan dinh danh se rong va
    ma may (HWID) nhay lung tung giua cac lan chay.
    """
    out = _win_query(f"wmic {wmic_cls} get {prop}")
    val = ""
    if out:
        lines = [l.strip() for l in out.splitlines() if l.strip()]
        # Dong dau la ten cot -> bo qua
        if len(lines) >= 2 and lines[0].lower().replace(" ", "") == prop.lower():
            val = lines[1]
        elif len(lines) == 1 and lines[0].lower().replace(" ", "") != prop.lower():
            val = lines[0]
    val = _clean_id(val)
    if val:
        return val[:64]

    ps = ("powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "
          f"\"(Get-CimInstance -ClassName {cim_cls} | Select-Object -First 1 "
          f"-ExpandProperty {prop})\"")
    out = _win_query(ps)
    lines = [l.strip() for l in out.splitlines() if l.strip()] if out else []
    return _clean_id(lines[0])[:64] if lines else ""


def _mac_id() -> str:
    """
    Dia chi MAC — CHI dung khi that su doc duoc tu card mang.

    uuid.getnode() khi khong doc duoc phan cung se tra ve mot SO NGAU NHIEN
    (bit multicast = 1) KHAC NHAU moi lan chay -> phai loai bo, neu khong
    ma may se doi sau moi lan mo phan mem va giay phep lap tuc mat hieu luc.
    """
    try:
        node = uuid.getnode()
    except Exception:
        return ""
    if (node >> 40) & 0x01:            # bit multicast -> gia tri ngau nhien
        return ""
    return f"{node:012X}"


def _raw_machine_parts() -> Dict[str, str]:
    """
    Thanh phan phan cung theo CACH CU (ban <= 3.9).

    GIU NGUYEN de con tinh lai duoc ma may cu -> nhung ma kich hoat da phat
    cho khach truoc day van dung duoc sau khi cap nhat.
    """
    parts: Dict[str, str] = {
        "node": platform.node() or "",
        "machine": platform.machine() or "",
        "processor": platform.processor() or "",
        "system": platform.system() or "",
        "mac": f"{uuid.getnode():012X}",
    }
    if os.name == "nt":
        cpu = _win_query("wmic cpu get ProcessorId")
        parts["cpu_id"] = "".join(cpu.split()[1:])[:32] if cpu else ""
        bb = _win_query("wmic baseboard get SerialNumber")
        parts["board"] = "".join(bb.split()[1:])[:32] if bb else ""
        bios = _win_query("wmic csproduct get UUID")
        parts["bios"] = "".join(bios.split()[1:])[:40] if bios else ""
        dsk = _win_query("wmic diskdrive get SerialNumber")
        parts["disk"] = "".join(dsk.split()[1:])[:32] if dsk else ""
    else:
        try:
            parts["board"] = Path("/etc/machine-id").read_text().strip()[:32]
        except Exception:
            parts["board"] = ""
        parts["cpu_id"] = ""
        parts["bios"] = ""
        parts["disk"] = ""
    return parts


def _stable_machine_parts() -> Dict[str, str]:
    """
    Thanh phan phan cung ON DINH (ban 4.0) — dung de sinh ma may chinh thuc.

    CO Y LOAI BO nhung thu HAY THAY DOI, tung lam khach mat ban quyen oan:
      * serial o dia   -> doi khi cam/rut USB, gan them o cung
      * dia chi MAC    -> doi khi bat/tat Wi-Fi, VPN, docking, may ao
      * ten may (node) -> doi khi nguoi dung doi ten may tinh
      * platform.processor() -> chuoi mo ta, khong on dinh giua cac ban Windows

    CHI GIU: UUID BIOS + serial bo mach chu + ProcessorId — deu nam trong
    phan cung, khong doi khi cai lai Windows.
    """
    parts: Dict[str, str] = {"os": platform.system() or ""}
    if os.name == "nt":
        parts["bios"] = _win_prop("csproduct", "Win32_ComputerSystemProduct", "UUID")
        parts["board"] = _win_prop("baseboard", "Win32_BaseBoard", "SerialNumber")
        parts["cpu_id"] = _win_prop("cpu", "Win32_Processor", "ProcessorId")
    else:
        for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
            try:
                v = _clean_id(Path(f).read_text().strip())
                if v:
                    parts["board"] = v[:40]
                    break
            except Exception:
                continue
        parts.setdefault("board", "")
        parts["bios"] = ""
        parts["cpu_id"] = ""
    return parts


def _digest_to_hwid(blob: str) -> str:
    dig = hmac.new(_master_key(), blob.encode("utf-8"), hashlib.sha256).hexdigest().upper()
    return "NGAN-" + "-".join(dig[i:i + 4] for i in (0, 4, 8, 12))


def _hwid_legacy() -> str:
    """Ma may theo thuat toan CU (de chap nhan ma kich hoat da phat truoc day)."""
    parts = _raw_machine_parts()
    return _digest_to_hwid("|".join(f"{k}={v}" for k, v in sorted(parts.items())))


def _hwid_computed() -> Tuple[str, Dict[str, str]]:
    """Tinh ma may tu phan cung on dinh. Tra (hwid, cac_thanh_phan)."""
    parts = _stable_machine_parts()
    good = {k: v for k, v in parts.items() if v and k != "os"}
    if not good:
        # Khong doc duoc gi tu phan cung -> danh dung MAC/ten may lam duong lui,
        # nhung chi khi MAC that su doc duoc (khong phai so ngau nhien).
        mac = _mac_id()
        parts["mac"] = mac
        parts["node"] = platform.node() or ""
        good = {k: v for k, v in parts.items() if v and k != "os"}
    blob = "|".join(f"{k}={v}" for k, v in sorted(parts.items()) if v)
    return _digest_to_hwid(blob), {k: v for k, v in parts.items() if v}


# ── Ghi nho ma may cho lan cai dat nay ────────────────────────────────────────
# Ly do: mot so may doc thieu thanh phan phan cung o lan chay nay nhung lai doc
# duoc o lan chay khac (wmic bi go bo, dich vu WMI treo, chay bang quyen khac...).
# Neu de ma may tu tinh lai moi lan, khach se bi bao "giay phep cap cho may khac"
# mot cach ngau nhien. Vi vay: CHOT ma may ngay lan dau va giu nguyen, chi tinh
# lai khi phan cung thuc su da thay doi han (khong con thanh phan nao trung).

def _hwid_pin_read() -> Optional[Dict[str, Any]]:
    try:
        d = decrypt_json(_HWID_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and d.get("hwid") else None
    except Exception:
        return None


def _hwid_pin_write(hwid: str, parts: Dict[str, str]) -> None:
    try:
        _HWID_FILE.write_text(
            encrypt_json({"hwid": hwid, "parts": parts,
                          "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}),
            encoding="utf-8")
        if os.name == "nt":
            try:
                subprocess.call(f'attrib +h "{_HWID_FILE}"', shell=True)
            except Exception:
                pass
    except Exception:
        pass


_HWID_CACHE: Optional[str] = None


def get_hwid() -> str:
    """
    Ma may dang NGAN-XXXX-XXXX-XXXX-XXXX (20 ky tu HEX).

    ON DINH tuyet doi tren cung mot may (da chot lai o lan chay dau),
    van khac nhau giua cac may khac nhau.
    """
    global _HWID_CACHE
    if _HWID_CACHE:
        return _HWID_CACHE

    now_hwid, now_parts = _hwid_computed()
    pin = _hwid_pin_read()

    if pin:
        old_parts = pin.get("parts") or {}
        shared = [k for k in ("bios", "board", "cpu_id")
                  if old_parts.get(k) and old_parts.get(k) == now_parts.get(k)]
        # Con it nhat 1 thanh phan phan cung trung -> VAN LA MAY DO.
        # Hoac lan nay khong doc duoc gi ca (WMI loi) -> tin ban da chot.
        readable = any(now_parts.get(k) for k in ("bios", "board", "cpu_id"))
        if shared or not readable:
            _HWID_CACHE = str(pin["hwid"])
            if now_parts and shared:
                _hwid_pin_write(_HWID_CACHE, now_parts)   # cap nhat anh chup moi
            return _HWID_CACHE

    _HWID_CACHE = now_hwid
    _hwid_pin_write(now_hwid, now_parts)
    return _HWID_CACHE


def get_hwid_all() -> list:
    """
    TAT CA ma may duoc coi la hop le cho may nay.

    Gom: ma dang dung · ma vua tinh · ma theo thuat toan cu.
    Nho danh sach nay, ma kich hoat phat truoc khi cap nhat phan mem
    VAN DUNG DUOC, va may doc thieu thanh phan phan cung khong bi khoa oan.
    """
    out = []
    for fn in (get_hwid, lambda: _hwid_computed()[0], _hwid_legacy):
        try:
            v = fn()
            if v and v not in out:
                out.append(v)
        except Exception:
            continue
    pin = _hwid_pin_read()
    if pin and pin.get("hwid") and pin["hwid"] not in out:
        out.append(str(pin["hwid"]))
    return out


def hwid_matches(candidate: str) -> bool:
    """True neu 'candidate' la ma may cua chinh may nay (chap nhan ban cu)."""
    c = (candidate or "").strip().upper()
    if not c:
        return True
    return c in {h.upper() for h in get_hwid_all()}


def get_machine_label() -> str:
    """Ten may hien thi cho admin de nhan dien thiet bi cua khach."""
    return (f"{platform.node() or '?'} · {platform.system() or ''} "
            f"{platform.machine() or ''}").strip()


# ──────────────────────────────────────────────────────────────────────────────
# 2. MA HOA / GIAI MA
# ──────────────────────────────────────────────────────────────────────────────

def _has_aes() -> bool:
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: F401
        return True
    except Exception:
        return False


def encrypt_text(plain: str, key: Optional[bytes] = None) -> str:
    """Ma hoa chuoi -> base64 an toan. Uu tien AES-256-GCM, fallback XOR+HMAC."""
    key = key or _master_key()
    data = plain.encode("utf-8")
    if _has_aes():
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        nonce = os.urandom(12)
        ct = AESGCM(key).encrypt(nonce, data, None)
        return "A1:" + base64.urlsafe_b64encode(nonce + ct).decode()
    # Fallback: keystream SHA-256 + the xac thuc HMAC
    nonce = os.urandom(16)
    stream = b""
    counter = 0
    while len(stream) < len(data):
        stream += hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        counter += 1
    ct = bytes(a ^ b for a, b in zip(data, stream))
    tag = hmac.new(key, nonce + ct, hashlib.sha256).digest()[:16]
    return "X1:" + base64.urlsafe_b64encode(nonce + tag + ct).decode()


def decrypt_text(token: str, key: Optional[bytes] = None) -> Optional[str]:
    """Giai ma chuoi do encrypt_text sinh ra. Tra None neu sai/bi sua."""
    key = key or _master_key()
    try:
        if token.startswith("A1:"):
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            raw = base64.urlsafe_b64decode(token[3:])
            return AESGCM(key).decrypt(raw[:12], raw[12:], None).decode("utf-8")
        if token.startswith("X1:"):
            raw = base64.urlsafe_b64decode(token[3:])
            nonce, tag, ct = raw[:16], raw[16:32], raw[32:]
            if not hmac.compare_digest(
                    tag, hmac.new(key, nonce + ct, hashlib.sha256).digest()[:16]):
                return None
            stream = b""
            counter = 0
            while len(stream) < len(ct):
                stream += hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
                counter += 1
            return bytes(a ^ b for a, b in zip(ct, stream)).decode("utf-8")
    except Exception:
        return None
    return None


def encrypt_json(obj: Any) -> str:
    return encrypt_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def decrypt_json(token: str) -> Optional[Any]:
    s = decrypt_text(token)
    if s is None:
        return None
    try:
        return json.loads(s)
    except Exception:
        return None


# ──────────────────────────────────────────────────────────────────────────────
# 3. KY SO BAN GHI BAN QUYEN (chong sua tay file .db)
# ──────────────────────────────────────────────────────────────────────────────

def sign_record(fields: Dict[str, Any]) -> str:
    """Ky mot ban ghi ban quyen. Bat ky sua doi nao cung lam chu ky sai."""
    payload = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hmac.new(_master_key(), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_record(fields: Dict[str, Any], signature: str) -> bool:
    if not signature:
        return False
    return hmac.compare_digest(sign_record(fields), str(signature))


def license_fields(username: str, plan: str, expires_at: str,
                   license_key: str, hwid: str = "") -> Dict[str, Any]:
    """Bo truong chuan dung de ky ban quyen mot tai khoan."""
    return {
        "u": str(username or ""),
        "p": str(plan or ""),
        "e": str(expires_at or ""),
        "k": str(license_key or ""),
        "h": str(hwid or ""),
    }


# ──────────────────────────────────────────────────────────────────────────────
# 4. MA KICH HOAT OFFLINE (ban cho khach qua Zalo / Email)
# ──────────────────────────────────────────────────────────────────────────────

# PHAI trung voi license_manager.SALT / database.py — de bam mat khau nhung
# duoc vao ma kich hoat (khong import license_manager de tranh import vong).
_PW_SALT = b"ngan_video_platform_v3"


def hash_password(password: str) -> str:
    return hashlib.sha256(_PW_SALT + (password or "").encode("utf-8")).hexdigest()


def make_activation_code(username: str, plan: str, days: int, hwid: str,
                         password: str = "", max_devices: int = 1) -> str:
    """
    Sinh ma kich hoat gan voi HWID cu the.
    Khach gui HWID -> admin sinh ma -> khach dan vao phan mem.
    Ma chi dung duoc dung tren may co HWID do.

    MOI (v4.0): nhung kem MAT KHAU da bam va so may cho phep, de ma kich hoat
    TU TAO DUOC TAI KHOAN tren may sach. Truoc day ma chi gia han duoc tai
    khoan CO SAN, nen khach cai moi khong bao gio dang nhap noi.
    """
    body = {
        "u": username, "p": plan, "d": int(days), "h": hwid,
        "t": datetime.now().strftime("%Y%m%d%H%M%S"),
        "v": 2, "mx": max(1, int(max_devices or 1)),
    }
    if password:
        body["pw"] = hash_password(password)
    raw = encrypt_json(body)
    checksum = hmac.new(_master_key(), raw.encode(), hashlib.sha256).hexdigest()[:8].upper()
    packed = base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
    return f"NGANKEY.{packed}.{checksum}"


def read_activation_code(code: str, expect_hwid: Optional[Any] = None) -> Dict[str, Any]:
    """
    Doc & kiem tra ma kich hoat. Tra {ok, message, data}.

    expect_hwid: bo qua (None) · mot ma may · hoac DANH SACH ma may hop le.
    Truyen danh sach de chap nhan ca ma may theo thuat toan cu.
    """
    try:
        code = (code or "").strip()
        for ch in (" ", "\n", "\r", "\t", " "):
            code = code.replace(ch, "")
        if not code.startswith("NGANKEY."):
            return {"ok": False, "message": "Mã kích hoạt không đúng định dạng."}
        parts = code.split(".")
        if len(parts) != 3:
            return {"ok": False, "message": "Mã kích hoạt không đúng định dạng."}
        _, packed, checksum = parts
        pad = "=" * (-len(packed) % 4)
        raw = base64.urlsafe_b64decode(packed + pad).decode()
        if hmac.new(_master_key(), raw.encode(),
                    hashlib.sha256).hexdigest()[:8].upper() != checksum.upper():
            return {"ok": False, "message": "Mã kích hoạt bị sai hoặc đã bị chỉnh sửa."}
        data = decrypt_json(raw)
        if not data:
            return {"ok": False, "message": "Không giải mã được mã kích hoạt."}

        code_hwid = str(data.get("h") or "").strip().upper()
        if expect_hwid and code_hwid:
            if isinstance(expect_hwid, (list, tuple, set)):
                allowed = {str(x).strip().upper() for x in expect_hwid if x}
            else:
                allowed = {str(expect_hwid).strip().upper()}
            if code_hwid not in allowed:
                mine = " / ".join(sorted(allowed))
                return {"ok": False,
                        "message": ("Mã kích hoạt này được cấp cho máy khác.\n"
                                    f"Mã máy ghi trong mã: {code_hwid}\n"
                                    f"Mã máy của bạn: {mine}\n\n"
                                    "Hãy gửi lại ĐÚNG mã máy ở trên cho người bán "
                                    "để nhận mã kích hoạt mới.")}
        return {"ok": True, "message": "Mã hợp lệ.", "data": data}
    except Exception as e:
        return {"ok": False, "message": f"Mã kích hoạt lỗi: {e}"}


# ──────────────────────────────────────────────────────────────────────────────
# 5. CHONG DOI GIO HE THONG
# ──────────────────────────────────────────────────────────────────────────────

def _guard_read() -> Dict[str, Any]:
    try:
        d = decrypt_json(_GUARD_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _guard_write(d: Dict[str, Any]) -> None:
    try:
        _GUARD_FILE.write_text(encrypt_json(d), encoding="utf-8")
        if os.name == "nt":
            try:
                subprocess.call(f'attrib +h "{_GUARD_FILE}"', shell=True)
            except Exception:
                pass
    except Exception:
        pass


def clock_tamper_check() -> Dict[str, Any]:
    """
    Phat hien nguoi dung lui dong ho may de keo dai ban quyen.
    Luu moc thoi gian lon nhat da thay; neu gio hien tai < moc do - 1 ngay => canh bao.
    """
    now = datetime.now()
    g = _guard_read()
    last = g.get("last_seen")
    tampered = False
    if last:
        try:
            last_dt = datetime.strptime(last, "%Y-%m-%d %H:%M:%S")
            if now < last_dt - timedelta(days=1):
                tampered = True
        except Exception:
            pass
    if not tampered:
        g["last_seen"] = now.strftime("%Y-%m-%d %H:%M:%S")
        g["hwid"] = get_hwid()
        g["runs"] = int(g.get("runs", 0)) + 1
        _guard_write(g)
    return {
        "ok": not tampered,
        "tampered": tampered,
        "message": ("Phát hiện đồng hồ hệ thống bị chỉnh lùi. "
                    "Vui lòng đặt lại đúng ngày giờ thực để tiếp tục sử dụng.")
        if tampered else "OK",
        "runs": int(g.get("runs", 0)),
    }


def first_run_at() -> str:
    g = _guard_read()
    if "first_run" not in g:
        g["first_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _guard_write(g)
    return g["first_run"]


# ──────────────────────────────────────────────────────────────────────────────
# 6. CHONG GO ROI / DICH NGUOC (chi bat khi chay ban dong goi .exe)
# ──────────────────────────────────────────────────────────────────────────────

def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def anti_debug() -> bool:
    """True neu phat hien dang bi go roi (chi kiem tra khi chay ban .exe)."""
    if not is_frozen():
        return False
    try:
        if sys.gettrace() is not None:
            return True
        if os.name == "nt":
            import ctypes
            if ctypes.windll.kernel32.IsDebuggerPresent():
                return True
    except Exception:
        pass
    return False


def integrity_report() -> Dict[str, Any]:
    """Bao cao tong hop tinh trang bao mat — hien o trang quan tri."""
    clock = clock_tamper_check()
    return {
        "hwid": get_hwid(),
        "machine": get_machine_label(),
        "first_run": first_run_at(),
        "runs": clock.get("runs", 0),
        "clock_ok": clock["ok"],
        "clock_message": clock["message"],
        "frozen": is_frozen(),
        "debugger": anti_debug(),
        "aes": _has_aes(),
    }


if __name__ == "__main__":
    import pprint
    pprint.pprint(integrity_report())
    code = make_activation_code("demo", "month30", 30, get_hwid())
    print("\nMã kích hoạt mẫu:\n", code)
    pprint.pprint(read_activation_code(code, get_hwid()))
