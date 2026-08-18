#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
app.py — MAY CHU QUAN TRI + BAN QUYEN  (plasformngan.site)
==========================================================

Mot ung dung Flask lam DONG THOI hai viec:

  A. TRANG QUAN TRI WEB  — thay the 7 the cua admin_center.py, dung tren trinh
     duyet o bat ky dau. Dang nhap bang tai khoan admin trong CSDL.

  B. API BAN QUYEN       — phan mem NganStudio.exe tren may khach goi len de
     dang nhap, diem danh (heartbeat) va thoat. Day la noi thuc thi luat
     "1 tai khoan = 1 phien dang song".

VI SAO DUNG FLASK MA KHONG DUNG FastAPI:
     cPanel chay ung dung Python qua Passenger, ma Passenger noi chuyen bang
     giao thuc WSGI. Flask la WSGI thuan -> cam vao chay ngay. FastAPI la ASGI,
     phai them lop chuyen doi (a2wsgi), nang hon va de loi tren shared hosting.

CHAY THU TAI MAY:
     python app.py                 -> http://127.0.0.1:8000
CHAY THAT TREN cPANEL:
     Passenger tu nap qua passenger_wsgi.py
"""

from __future__ import annotations

import functools
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
for _p in (str(BASE_DIR), str(BASE_DIR / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from flask import (Flask, flash, jsonify, redirect, render_template,
                   request, session, url_for)

import config
import core                      # noqa: F401  (dat core/ vao sys.path)
import license_manager as lic
import multi_product as mp
import payment_gateways as pg
import email_notification as email_notif
import db_compat
import mysql_compat
import sessions as ss


# ══════════════════════════════════════════════════════════════════════════════
# KHOI TAO
# ══════════════════════════════════════════════════════════════════════════════

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config.update(
    SECRET_KEY=config.SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Chi gui cookie qua HTTPS khi da co chung chi. Tren cPanel bat HTTPS
    # (AutoSSL) roi dat NGAN_FORCE_HTTPS=1 de siet chat hon.
    SESSION_COOKIE_SECURE=os.environ.get("NGAN_FORCE_HTTPS", "0") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)
# Giu nguyen tieng Viet co dau trong JSON tra ve (Flask 3 dat o day,
# khong con dung JSON_AS_ASCII nhu ban cu)
try:
    app.json.ensure_ascii = False
except Exception:
    pass

# ══════════════════════════════════════════════════════════════════════════════
# CHON DONG CO CO SO DU LIEU
# ══════════════════════════════════════════════════════════════════════════════
#
# Da khai bao NGAN_DB_NAME + NGAN_DB_USER  -> chay MySQL/MariaDB (cPanel,
#     quan ly qua phpMyAdmin). Bang duoc tao san tu core/schema_mysql.sql.
# Chua khai bao                            -> chay SQLite nhu truoc, khong doi gi.
#
# Vi sao nen dung MySQL tren shared hosting: thu muc home thuong duoc gan qua
# he thong tep mang, o do SQLite hay bao "disk I/O error" hoac "database is
# locked" khi nhieu khach diem danh cung luc. MySQL khong dinh van de nay.
#
DB_ENGINE = "sqlite"
DB_JOURNAL_MODE = ""
DB_ERROR = ""            # loi ket noi CSDL, hien ra man hinh thay vi loi 500 trong

if mysql_compat.enabled():
    DB_ENGINE = "mysql"
    DB_JOURNAL_MODE = "innodb"
    try:
        mysql_compat.apply()
    except Exception as _e:
        # KHONG de ca ung dung chet o day. Sai mat khau CSDL la loi cau hinh
        # hay gap nhat luc moi cai; neu de no nem ngoai le thi Passenger chi
        # tra ve mot trang 500 trang tron, khong ai doan duoc nguyen nhan.
        # Thay vao do van khoi dong, roi bao loi that ro o moi trang.
        DB_ERROR = str(_e)
else:
    # SQLite: do va chon che do ghi chay duoc TRUOC khi tao bang — neu khong
    # ca trang se bao loi 500 rat kho doan nguyen nhan.
    try:
        DB_JOURNAL_MODE = db_compat.apply()
    except Exception as _e:
        DB_ERROR = str(_e)

if not DB_ERROR:
    try:
        lic.init_license_schema()
        ss.init_schema()
    except Exception as _e:
        DB_ERROR = str(_e)


TRANG_LOI_CSDL = """<!doctype html><html lang="vi"><meta charset="utf-8">
<title>Chưa kết nối được cơ sở dữ liệu</title>
<style>
 body{font-family:system-ui,Segoe UI,Arial,sans-serif;background:#0f1021;color:#e5e7eb;
      margin:0;display:flex;min-height:100vh;align-items:center;justify-content:center}
 .hop{max-width:680px;padding:34px 38px;background:#1a1b34;border:1px solid #33355e;
      border-radius:14px;line-height:1.65}
 h1{color:#fca5a5;font-size:21px;margin:0 0 6px}
 code{background:#0b0c1c;padding:2px 7px;border-radius:5px;color:#a5b4fc;
      font-size:13px;display:inline-block;margin:2px 0}
 .ct{background:#0b0c1c;padding:12px 14px;border-radius:8px;color:#fca5a5;
     font-size:12.5px;word-break:break-all;margin:14px 0}
 ol{padding-left:20px} li{margin:7px 0}
</style>
<div class=hop>
  <h1>Chưa kết nối được cơ sở dữ liệu</h1>
  <p>Máy chủ đã khởi động nhưng không mở được cơ sở dữ liệu MySQL.</p>
  <div class=ct>%(loi)s</div>
  <p><b>Cách khắc phục</b> — cPanel → Setup Python App → ứng dụng
     <code>plasformngan</code> → mục <i>Biến môi trường</i>:</p>
  <ol>
    <li>Kiểm tra <code>NGAN_DB_PASS</code> đúng mật khẩu tài khoản MySQL chưa
        (giá trị mặc định <code>DAN-MAT-KHAU-VAO-DAY</code> là chỗ giữ tạm,
        phải thay bằng mật khẩu thật).</li>
    <li>Kiểm tra <code>NGAN_DB_USER</code> đã được gán <b>ALL PRIVILEGES</b>
        cho <code>NGAN_DB_NAME</code> trong <i>MySQL Databases</i> chưa.</li>
    <li>Bấm <b>Save</b> rồi <b>Restart</b> ứng dụng.</li>
  </ol>
</div></html>"""


@app.before_request
def _chan_khi_csdl_hong():
    """Mọi trang đều báo lỗi rõ ràng khi chưa nối được CSDL."""
    if not DB_ERROR:
        return None
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "reason": "DB_ERROR",
                        "message": "Máy chủ chưa kết nối được cơ sở dữ liệu.",
                        "detail": DB_ERROR}), 503
    return TRANG_LOI_CSDL % {"loi": DB_ERROR}, 503

# Chong do mat khau: dem so lan sai theo IP (giu trong bo nho tien trinh)
_fail_counter: dict = {}


def _client_ip() -> str:
    """IP that cua khach — cPanel/Cloudflare dat sau proxy nen phai doc header."""
    for h in ("CF-Connecting-IP", "X-Forwarded-For", "X-Real-IP"):
        v = request.headers.get(h, "")
        if v:
            return v.split(",")[0].strip()[:45]
    return (request.remote_addr or "")[:45]


def _too_many_fails(ip: str) -> bool:
    rec = _fail_counter.get(ip)
    if not rec:
        return False
    n, until = rec
    if datetime.now() > until:
        _fail_counter.pop(ip, None)
        return False
    return n >= config.LOGIN_MAX_FAILS


def _note_fail(ip: str) -> None:
    n, until = _fail_counter.get(ip, (0, datetime.now()))
    if datetime.now() > until:
        n = 0
    _fail_counter[ip] = (n + 1,
                         datetime.now() + timedelta(minutes=config.LOGIN_BLOCK_MINUTES))


def _clear_fails(ip: str) -> None:
    _fail_counter.pop(ip, None)


# ══════════════════════════════════════════════════════════════════════════════
# PHAN A — API CHO PHAN MEM KHACH
# ══════════════════════════════════════════════════════════════════════════════

def _api_user_payload(u: dict) -> dict:
    return {
        "id": u.get("id"),
        "username": u.get("username", ""),
        "display_name": u.get("display_name", ""),
        "role": u.get("role", "user"),
        "is_admin": bool(u.get("is_admin")),
        "plan": u.get("plan", ""),
        "plan_name": u.get("plan_name", ""),
        "expires_at": u.get("expires_at", ""),
        "days_left": u.get("days_left", 0),
        "license_key": u.get("license_key", ""),
    }


@app.get("/api/health")
def api_health():
    """
    Phan mem khach goi de biet may chu con song (dung cho man hinh mat mang).
    NganAdmin.exe cung goi truoc khi mo trang quan tri.
    """
    out = {
        "ok": True,
        "service": "ngan-license",
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "heartbeat_seconds": config.HEARTBEAT_SECONDS,
        "session_timeout": config.SESSION_TIMEOUT,
        "db": DB_JOURNAL_MODE,
        "db_engine": DB_ENGINE,
    }
    # So phien dang song
    try:
        out["active_sessions"] = ss.stats().get("online", 0)
    except Exception:
        out["active_sessions"] = None
    # Lan chay gan nhat cua tool dong bo 5 phut (tools/cron_5min.py)
    try:
        import json as _json
        f = config.DATA_DIR / "cron_status.json"
        if f.exists():
            st = _json.loads(f.read_text(encoding="utf-8"))
            out["last_sync"] = st.get("last_run", "")
            out["last_sync_alerts"] = len(st.get("sharing_alerts") or [])
            out["db_integrity"] = st.get("db_integrity", "")
        else:
            out["last_sync"] = ""
    except Exception:
        out["last_sync"] = ""
    return jsonify(out)


@app.post("/api/auth/login")
def api_login():
    """
    Dang nhap tu phan mem khach.

    Nhan  : {username, password, machine, hwid, app_version, offline_runs}
    Tra ve: 200 {session_token, user, heartbeat_seconds}
            401 sai tai khoan / mat khau
            403 het han / bi khoa
            409 {reason:"IN_USE", holder:{...}} — TU CHOI HAN.

    LUAT NGHIEM NGAT (chot 01/08/2026): may thu 2 KHONG bao gio vao duoc khi
    may 1 con phien song. Tham so `force` cua ban cu bi BO QUA co y — de ban
    phan mem khach cu (neu con luu hanh) cung khong lach duoc.
    """
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    machine = str(data.get("machine", ""))[:60]
    hwid = str(data.get("hwid", ""))[:80]
    version = str(data.get("app_version", ""))[:20]
    ip = _client_ip()

    if not username or not password:
        return jsonify({"ok": False, "message": "Thiếu tên đăng nhập hoặc mật khẩu."}), 400

    if _too_many_fails(ip):
        return jsonify({
            "ok": False, "reason": "TOO_MANY",
            "message": f"Sai quá nhiều lần. Thử lại sau {config.LOGIN_BLOCK_MINUTES} phút.",
        }), 429

    # check_device=False: DA BO KHOA THEO MA MAY. Gio khoa theo PHIEN.
    res = lic.authenticate(username, password, hwid=None, machine=machine,
                           check_device=False)
    if not res.get("ok"):
        _note_fail(ip)
        code = 403 if res.get("reason") in ("EXPIRED", "DISABLED") else 401
        return jsonify({"ok": False, "reason": res.get("reason"),
                        "message": res.get("message", "Đăng nhập thất bại.")}), code

    _clear_fails(ip)
    user = res["user"]
    product_code = str(data.get("product_code", "ngan-studio")).strip() or "ngan-studio"
    user_payload = _api_user_payload(user)
    user_payload["product_code"] = product_code

    # Neu dang nhap vao san pham khac (vd Thư Ký AI) va khong phai admin -> kiem tra license san pham do
    if product_code != "ngan-studio" and not user.get("is_admin"):
        user_lics = mp.get_user_product_licenses(user["id"])
        matching_lic = next((l for l in user_lics if l["product_code"] == product_code), None)
        if not matching_lic or matching_lic.get("is_expired") or matching_lic.get("status") != "hoat_dong":
            return jsonify({
                "ok": False,
                "reason": "EXPIRED",
                "message": f"Bản quyền sản phẩm '{product_code}' chưa được kích hoạt hoặc đã hết hạn.",
            }), 403
        user_payload["plan"] = matching_lic.get("plan_code", "")
        user_payload["expires_at"] = matching_lic.get("expires_at", "")

    # Nhan bao cao cac phien da chay ngoai tuyen tu lan online truoc — dung de
    # phat hien chia se tai khoan bang cach rut day mang.
    try:
        runs = data.get("offline_runs") or []
        if isinstance(runs, list) and runs:
            ss.record_offline_runs(user["username"], hwid, machine, runs)
    except Exception:
        pass

    opened = ss.open_session(user["username"], machine_label=machine, ip=ip,
                             app_version=version, hwid=hwid)
    if not opened.get("ok"):
        # TU CHOI — may khac dang giu phien. Khong co duong di tiep.
        return jsonify({
            "ok": False,
            "reason": "IN_USE",
            "holder": opened.get("holder", {}),
            "message": opened.get("message", ""),
        }), 409

    lic.touch_login(user["username"])
    return jsonify({
        "ok": True,
        "session_token": opened["token"],
        "kicked": opened.get("kicked", 0),
        "reclaimed": bool(opened.get("reclaimed")),
        "user": user_payload,
        "heartbeat_seconds": config.HEARTBEAT_SECONDS,
        "session_timeout": config.SESSION_TIMEOUT,
        "offline_grace_days": config.OFFLINE_GRACE_DAYS,
    })


@app.post("/api/auth/heartbeat")
def api_heartbeat():
    """
    Diem danh — phan mem khach goi moi HEARTBEAT_SECONDS giay.

    200 {ok:true, days_left}          -> tiep tuc lam viec
    409 {ok:false, reason:"KICKED"}   -> may khac da dang nhap, PHAI THOAT
    """
    data = request.get_json(silent=True) or {}
    token = str(data.get("session_token", ""))
    product_code = str(data.get("product_code", "")).strip()

    r = ss.touch(token)
    if not r.get("ok"):
        return jsonify({"ok": False, "reason": r.get("reason"),
                        "message": r.get("message", "")}), 409

    # Kiem tra luon han ban quyen — het han thi cat ngay, khong doi lan sau
    u = lic.get_user(r["username"])
    if not u:
        ss.close_session(token)
        return jsonify({"ok": False, "reason": "NO_USER",
                        "message": "Tài khoản không còn tồn tại."}), 409
    
    if not u.get("is_admin"):
        if product_code and product_code != "ngan-studio":
            user_lics = mp.get_user_product_licenses(u["id"])
            matching_lic = next((l for l in user_lics if l["product_code"] == product_code), None)
            if not matching_lic or matching_lic.get("is_expired") or matching_lic.get("status") != "hoat_dong":
                ss.close_session(token)
                return jsonify({"ok": False, "reason": "EXPIRED",
                                "message": f"Bản quyền '{product_code}' đã hết hạn. Vui lòng gia hạn."}), 409
        elif u.get("is_expired"):
            ss.close_session(token)
            return jsonify({"ok": False, "reason": "EXPIRED",
                            "message": "Bản quyền đã hết hạn. Vui lòng gia hạn."}), 409

    if not u.get("is_active"):

        ss.close_session(token)
        return jsonify({"ok": False, "reason": "DISABLED",
                        "message": "Tài khoản đã bị khóa."}), 409

    return jsonify({"ok": True, "days_left": u.get("days_left", 0),
                    "beats": r.get("beats", 0)})


@app.post("/api/auth/logout")
def api_logout():
    """Thoat phan mem dung cach — giai phong suat ngay lap tuc."""
    data = request.get_json(silent=True) or {}
    ss.close_session(str(data.get("session_token", "")))
    return jsonify({"ok": True})


@app.post("/api/auth/redeem")
def api_redeem():
    """Doi ma kich hoat / ma khan cap do nguoi ban cap."""
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    code = str(data.get("code", "")).strip()
    if not username or not code:
        return jsonify({"ok": False, "message": "Thiếu tài khoản hoặc mã."}), 400
    res = lic.redeem_activation_code(username, code)
    return jsonify(res), (200 if res.get("ok") else 400)


@app.get("/api/license/plans")
def api_plans():
    return jsonify({"ok": True, "plans": lic.get_plans(only_enabled=True)})


@app.get("/api/branding")
def api_branding():
    return jsonify({"ok": True, "branding": lic.get_branding()})


@app.get("/api/site/content")
def api_site_content():
    """
    Goi CHUNG cho phan mem may khach: noi dung gioi thieu + bang gia trong MOT
    lan goi. May khach goi khi khoi dong de hien dung nhung gi admin vua sua
    tren web (khong phai gui lai ban cai dat).
    """
    return jsonify({
        "ok": True,
        "branding": lic.get_branding(),
        "plans": lic.get_plans(only_enabled=True),
        "legal_version": lic.legal_version(),
    })


# ── CÁC API ĐA SẢN PHẨM & ĐƠN HÀNG (v3.1) ──────────────────────────────────

@app.get("/api/products")
def api_products():
    """Danh sách sản phẩm đang bán kèm các gói giá tương ứng."""
    products = mp.list_products(only_active=True)
    out = []
    for p in products:
        p_plans = mp.list_plans_by_product(p["product_code"], only_enabled=True)
        out.append({**p, "plans": p_plans})
    return jsonify({"ok": True, "products": out})


@app.get("/api/products/<product_code>")
def api_product_detail(product_code: str):
    """Chi tiết một sản phẩm kèm gói giá."""
    p = mp.get_product(product_code)
    if not p:
        return jsonify({"ok": False, "message": "Không tìm thấy sản phẩm."}), 404
    p_plans = mp.list_plans_by_product(product_code, only_enabled=True)
    return jsonify({"ok": True, "product": {**p, "plans": p_plans}})


@app.post("/api/orders")
def api_create_order():
    """
    Tạo đơn hàng mới từ storefront hoặc tài khoản khách.
    Hỗ trợ chuyển khoản ngân hàng (VietQR) hoặc cổng tự động.
    """
    data = request.get_json(silent=True) or {}
    product_code = str(data.get("product_code", "")).strip()
    ma_goi = str(data.get("ma_goi", "")).strip()
    name = str(data.get("customer_name", "")).strip()
    phone = str(data.get("customer_phone", "")).strip()
    email = str(data.get("customer_email", "")).strip()
    username = str(data.get("username", "")).strip()
    method = str(data.get("phuong_thuc", "chuyen_khoan")).strip() or "chuyen_khoan"

    if not product_code or not ma_goi:
        return jsonify({"ok": False, "message": "Thiếu mã sản phẩm hoặc gói giá."}), 400

    res = mp.create_order(
        product_code=product_code,
        ma_goi=ma_goi,
        customer_name=name,
        customer_phone=phone,
        customer_email=email,
        username=username,
        phuong_thuc=method
    )

    amount = res.get("so_tien", 0)
    memo = res.get("ma_don", "")
    bank_info = pg.get_default_bank_info()
    bank_name = bank_info.get("bank_name", "BIDV")
    bank_account = bank_info.get("account_number", "6222555368")
    account_name = bank_info.get("account_name", "HOANG CHI NGUY")

    qr_url = pg.generate_vietqr_url(
        bank_name=bank_name,
        account_number=bank_account,
        amount=amount,
        memo=memo,
        account_name=account_name
    )

    payment_url = ""
    if method == "vnpay":
        return_url = url_for("api_vnpay_return", _external=True)
        payment_url = pg.create_vnpay_payment_url(
            order_id=memo,
            amount=amount,
            order_desc=f"Thanh toan don hang {memo} - {product_code}",
            return_url=return_url,
            ip_addr=request.remote_addr or "127.0.0.1"
        )

    # Tự động kích hoạt thông báo Email về nguyhoangchi@gmail.com
    try:
        email_notif.notify_new_order_email({
            **res,
            "product_code": product_code,
            "ma_goi": ma_goi,
            "customer_name": name,
            "customer_phone": phone,
            "customer_email": email,
            "username": username,
            "phuong_thuc": method,
            "so_tien": amount,
            "ma_don": memo
        })
    except Exception as _mail_err:
        app.logger.warning(f"Lỗi thông báo email đơn hàng: {_mail_err}")

    return jsonify({
        **res,
        "payment_url": payment_url,
        "bank_info": {
            "bank_name": bank_name,
            "account_number": bank_account,
            "account_name": account_name,
            "amount": amount,
            "memo": memo,
            "qr_image": qr_url,
            "zalo_hotline": bank_info.get("zalo_hotline", "0866.129.355"),
        }
    })


@app.get("/api/orders/<ma_don>")
def api_get_order(ma_don: str):
    """Tra cứu trạng thái đơn hàng."""
    o = mp.get_order(ma_don)
    if not o:
        return jsonify({"ok": False, "message": "Không tìm thấy đơn hàng."}), 404
    return jsonify({"ok": True, "order": o})


@app.route("/api/payments/webhook/<cong>", methods=["GET", "POST"])
def api_payment_webhook(cong: str):
    """Webhook nhận thông báo thanh toán tự động (PayOS/VNPay/Momo/ZaloPay)."""
    payload = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict()
    result = pg.process_payment_webhook(cong, payload)
    return jsonify(result)


@app.get("/api/payments/vnpay-return")
def api_vnpay_return():
    """Trang xử lý khi khách hàng hoàn tất thanh toán VNPay và quay lại web."""
    params = request.args.to_dict()
    is_valid, order_id, resp_code = pg.verify_vnpay_response(params)
    if is_valid and order_id:
        mp.approve_order(order_id, operator="vnpay_return")
        flash(f"Thanh toán thành công đơn hàng {order_id}! Bản quyền đã được kích hoạt.", "ok")
        return redirect("/tai-khoan.html")
    else:
        flash(f"Giao dịch chưa hoàn tất hoặc có lỗi (Mã lỗi: {resp_code}).", "error")
        return redirect("/index.html")



@app.get("/api/account/licenses")
def api_account_licenses():
    """Lấy danh sách license của tài khoản hiện tại."""
    username = request.args.get("username") or session.get("user")
    if not username:
        return jsonify({"ok": False, "message": "Yêu cầu đăng nhập."}), 401
    u = lic.get_user(username)
    if not u:
        return jsonify({"ok": False, "message": "Không tìm thấy người dùng."}), 404
    lics = mp.get_user_product_licenses(u["id"])
    return jsonify({"ok": True, "user": _api_user_payload(u), "licenses": lics})


@app.get("/api/account/orders")
def api_account_orders():
    """Lịch sử đơn hàng của tài khoản hiện tại."""
    username = request.args.get("username") or session.get("user")
    if not username:
        return jsonify({"ok": False, "message": "Yêu cầu đăng nhập."}), 401
    u = lic.get_user(username)
    if not u:
        return jsonify({"ok": False, "message": "Không tìm thấy người dùng."}), 404
    orders = mp.list_orders(user_id=u["id"], limit=50)
    return jsonify({"ok": True, "orders": orders})


@app.post("/api/account/release-seat")
def api_account_release_seat():
    """Giải phóng máy (HWID reset / thu hồi toàn bộ session đang mở)."""
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip() or session.get("user")
    if not username:
        return jsonify({"ok": False, "message": "Yêu cầu đăng nhập."}), 401
    res = mp.release_user_seat(username)
    return jsonify(res)



# ══════════════════════════════════════════════════════════════════════════════
# PHAN A2 — TRANG CONG KHAI (khach xem truoc khi mua)
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/gioi-thieu")
def page_public_intro():
    return render_template("public_intro.html",
                           b=lic.get_branding(),
                           plans=lic.get_plans(only_enabled=True))


@app.get("/dieu-khoan")
def page_public_legal():
    return render_template("public_legal.html", b=lic.get_branding())


# ══════════════════════════════════════════════════════════════════════════════
# PHAN B — TRANG QUAN TRI WEB
# ══════════════════════════════════════════════════════════════════════════════

def nguoi_dang_dang_nhap():
    """
    Ban ghi day du cua nguoi dang mo trang quan tri (doc lai tu CSDL moi lan,
    KHONG tin cookie). Nho vay admin thu hoi quyen la co hieu luc ngay, khong
    phai doi nguoi kia dang xuat.
    """
    ten = session.get("admin_user")
    return lic.get_user(ten) if ten else None


def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("admin_user"):
            return redirect(url_for("page_login", next=request.path))
        u = nguoi_dang_dang_nhap()
        # Bi xoa / bi khoa / bi ha xuong khach hang -> day ra ngay
        if not u or not u.get("is_staff") or not u.get("is_active"):
            session.clear()
            flash("Tài khoản không còn quyền vào trang quản trị.", "error")
            return redirect(url_for("page_login"))
        return fn(*a, **kw)
    return wrapper


def can_quyen(*ma_quyen: str):
    """
    Chan theo CHUC NANG, khong theo vai tro.

    Admin qua het. Nguoi quan ly chi qua duoc nhung viec admin da bat cho ho
    o trang 🔑 Phân Quyền. Vao thang bang duong dan cung bi chan — khong chi
    an nut tren giao dien.
    """
    def deco(fn):
        @functools.wraps(fn)
        @login_required
        def wrapper(*a, **kw):
            u = nguoi_dang_dang_nhap()
            if not any(lic.has_perm(u, q) for q in ma_quyen):
                flash("Bạn chưa được giao chức năng này. "
                      "Liên hệ quản trị viên để được cấp quyền.", "error")
                return redirect(url_for("page_overview"))
            return fn(*a, **kw)
        return wrapper
    return deco


def chi_admin(fn):
    """Viec chi mot minh admin duoc lam (phan quyen, dat vai tro)."""
    @functools.wraps(fn)
    @login_required
    def wrapper(*a, **kw):
        u = nguoi_dang_dang_nhap()
        if not u or not u.get("is_admin"):
            flash("Chỉ tài khoản quản trị mới mở được trang này.", "error")
            return redirect(url_for("page_overview"))
        return fn(*a, **kw)
    return wrapper


def pham_vi_xem() -> str:
    """
    Ten chu so huu de loc danh sach tai khoan.

    Admin  -> "" (thay toan bo).
    Quan ly -> chinh ten ho (chi thay khach do minh tao).
    """
    u = nguoi_dang_dang_nhap()
    if not u or u.get("is_admin"):
        return ""
    return u.get("username", "")


# Menu ben trai: (ten ham, bieu tuong, nhan, ma quyen can co)
# Quyen rong "" = ai dang nhap duoc deu thay.
MENU = [
    ("page_overview", "📊", "Tổng Quan", ""),
    ("page_admin_cms", "🌐", "Quản Trị Web CMS", "content_edit"),
    ("page_admin_revenue", "📈", "Báo Cáo Doanh Thu", "history_view"),
    ("page_admin_products", "📦", "Sản Phẩm", "plans_edit"),
    ("page_admin_orders", "🛒", "Đơn Hàng", "acc_view"),
    ("page_accounts", "👥", "Tài Khoản", "acc_view"),
    ("page_create", "➕", "Tạo Tài Khoản", "acc_create"),
    ("page_sessions", "🔴", "Phiên Đang Chạy", "session_view"),
    ("page_history", "🧾", "Lịch Sử · Doanh Thu", "history_view"),
    ("page_plans", "💳", "Bảng Giá", "plans_edit"),
    ("page_branding", "📢", "Giới Thiệu", "content_edit"),
    ("page_security", "🛡️", "Bảo Mật", "security"),
    ("page_phan_quyen", "🔑", "Phân Quyền", "__admin__"),
]




@app.context_processor
def inject_globals():
    u = nguoi_dang_dang_nhap() if session.get("admin_user") else None

    def _duoc_xem(ma: str) -> bool:
        if not ma:
            return True
        if ma == "__admin__":
            return bool(u and u.get("is_admin"))
        return lic.has_perm(u, ma)

    return {
        "SITE_NAME": config.SITE_NAME,
        "SITE_DOMAIN": config.SITE_DOMAIN,
        "current_admin": session.get("admin_user"),
        "nguoi_dung": u,
        # Giao dien goi được: {% if co_quyen('acc_delete') %}…{% endif %}
        "co_quyen": (lambda ma: lic.has_perm(u, ma)),
        "money": lic.format_money,
        "now": datetime.now(),
        # Chi hien the ma nguoi nay duoc vao — bam vao cung bi chan lai o route.
        "nav": [(ep, icon, label) for ep, icon, label, ma in MENU if _duoc_xem(ma)],
    }


# ── Cai dat lan dau ──────────────────────────────────────────────────────────

@app.route("/setup", methods=["GET", "POST"])
def page_setup():
    """Chi chay duoc khi CSDL con RONG — tao tai khoan quan tri dau tien."""
    if lic.has_any_user():
        return redirect(url_for("page_login"))

    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        p2 = request.form.get("password2", "")
        name = request.form.get("display_name", "").strip() or "Quản Trị Viên"
        if len(p) < 6:
            flash("Mật khẩu phải từ 6 ký tự trở lên.", "error")
        elif p != p2:
            flash("Hai ô mật khẩu không khớp.", "error")
        else:
            res = lic.bootstrap_admin(u, p, name)
            if res.get("ok"):
                flash("Đã tạo tài khoản quản trị. Hãy đăng nhập.", "ok")
                return redirect(url_for("page_login"))
            flash(res.get("message", "Không tạo được tài khoản."), "error")

    return render_template("setup.html")


# ── Dang nhap / thoat ────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def page_login():
    if not lic.has_any_user():
        return redirect(url_for("page_setup"))

    if request.method == "POST":
        ip = _client_ip()
        if _too_many_fails(ip):
            flash(f"Sai quá nhiều lần. Thử lại sau {config.LOGIN_BLOCK_MINUTES} phút.",
                  "error")
            return render_template("login.html")

        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        res = lic.authenticate(u, p, hwid=None, check_device=False)

        # Vao duoc trang quan tri: tai khoan quan tri HOAC nguoi quan ly da
        # duoc admin phan cong. Khach hang thi khong — du dung mat khau.
        if res.get("ok") and res["user"].get("is_staff"):
            _clear_fails(ip)
            session.permanent = True
            session["admin_user"] = res["user"]["username"]
            session["admin_name"] = res["user"].get("display_name", "")
            session["admin_role"] = res["user"].get("role", "")
            lic.touch_login(res["user"]["username"])
            return redirect(request.args.get("next") or url_for("page_overview"))

        _note_fail(ip)
        if res.get("ok"):
            flash("Tài khoản này không có quyền quản trị.", "error")
        else:
            flash(res.get("message", "Sai tên đăng nhập hoặc mật khẩu."), "error")

    return render_template("login.html")


@app.get("/logout")
def page_logout():
    session.clear()
    return redirect(url_for("page_login"))


# ── 1. Tong quan ─────────────────────────────────────────────────────────────

@app.get("/")
@login_required
def page_overview():
    # Người quản lý chỉ thấy số liệu của khách do chính mình tạo.
    chu = pham_vi_xem()
    users = lic.list_users(owner=chu)
    rev = lic.revenue_summary()
    live = ss.list_sessions(active_only=True)
    if chu:
        cua_toi = {u["username"] for u in users}
        live = [s for s in live if s.get("username") in cua_toi]
        # Không cho người làm thuê nhìn thấy doanh thu toàn hệ thống.
        if not lic.has_perm(nguoi_dang_dang_nhap(), "history_view"):
            rev = {k: 0 for k in rev} if isinstance(rev, dict) else rev
    return render_template(
        "overview.html",
        total=len(users),
        actives=len([u for u in users if u["is_active"] and not u["is_expired"]]),
        expired=len([u for u in users if u["is_expired"] and not u["is_admin"]]),
        locked=len([u for u in users if not u["is_active"]]),
        revenue=rev,
        online=live,
        expiring=lic.expiring_users(7),
        by_plan=lic.revenue_by_plan(),
        by_month=lic.revenue_by_month(6),
    )


# ── 2. Tai khoan ─────────────────────────────────────────────────────────────

@app.get("/accounts")
@can_quyen("acc_view")
def page_accounts():
    q = request.args.get("q", "").strip().lower()
    only = request.args.get("only", "")
    # Người quản lý chỉ thấy khách do chính mình tạo (xem pham_vi_xem).
    users = lic.list_users(owner=pham_vi_xem())
    if q:
        users = [u for u in users
                 if q in u["username"].lower()
                 or q in (u.get("display_name") or "").lower()
                 or q in (u.get("phone") or "")
                 or q in (u.get("email") or "").lower()]
    if only == "expired":
        users = [u for u in users if u["is_expired"] and not u["is_admin"]]
    elif only == "locked":
        users = [u for u in users if not u["is_active"]]
    elif only == "active":
        users = [u for u in users if u["is_active"] and not u["is_expired"]]

    live = {s["username"] for s in ss.list_sessions(active_only=True)}
    return render_template("accounts.html", users=users, q=q, only=only,
                           plans=lic.get_plans(), online=live)


@app.post("/accounts/action")
@can_quyen("acc_view", "acc_extend", "acc_password",
           "acc_lock", "acc_delete", "session_kick")
def accounts_action():
    op = session.get("admin_user", "admin")
    f = request.form
    act = f.get("act", "")
    username = f.get("username", "").strip()

    if not username:
        flash("Thiếu tên tài khoản.", "error")
        return redirect(url_for("page_accounts"))

    # ── Hai lớp chặn trước khi làm bất cứ việc gì ────────────────────────────
    #
    # Lớp 1 — ĐÚNG NGƯỜI: người quản lý chỉ đụng được khách do chính mình tạo,
    #         không bao giờ đụng được admin hay người quản lý khác.
    # Lớp 2 — ĐÚNG VIỆC : mỗi thao tác đòi một mã quyền riêng. Gửi thẳng biểu
    #         mẫu (bỏ qua giao diện) vẫn bị chặn ở đây.
    toi = nguoi_dang_dang_nhap()
    muc_tieu = lic.get_user(username)
    if not muc_tieu:
        flash(f"Không tìm thấy tài khoản '{username}'.", "error")
        return redirect(url_for("page_accounts"))
    if not lic.co_quyen_tren(toi, muc_tieu):
        flash("Tài khoản này không thuộc phạm vi bạn được giao.", "error")
        return redirect(url_for("page_accounts"))

    QUYEN_THEO_VIEC = {
        "extend_plan": "acc_extend",
        "extend_days": "acc_extend",
        "password": "acc_password",
        "toggle": "acc_lock",
        "role": "__admin__",          # đặt vai trò: chỉ admin
        "delete": "acc_delete",
        "kick": "session_kick",
    }
    can = QUYEN_THEO_VIEC.get(act)
    if can == "__admin__":
        if not (toi and toi.get("is_admin")):
            flash("Chỉ quản trị viên mới đổi được vai trò tài khoản.", "error")
            return redirect(url_for("page_accounts"))
    elif can and not lic.has_perm(toi, can):
        flash("Bạn chưa được giao chức năng này.", "error")
        return redirect(url_for("page_accounts"))

    if act == "extend_plan":
        res = lic.extend_license(username, f.get("plan", ""), operator=op,
                                 note=f.get("note", ""))
    elif act == "extend_days":
        try:
            days = int(f.get("days", "0"))
        except ValueError:
            days = 0
        res = lic.extend_days(username, days, operator=op, note=f.get("note", ""))
    elif act == "password":
        pw = f.get("new_password", "")
        res = (lic.set_password(username, pw, operator=op) if len(pw) >= 6
               else {"ok": False, "message": "Mật khẩu phải từ 6 ký tự."})
    elif act == "toggle":
        res = lic.set_active(username, f.get("active") == "1", operator=op)
    elif act == "role":
        res = lic.set_role(username, f.get("role", "user"), operator=op)
    elif act == "delete":
        if username == session.get("admin_user"):
            res = {"ok": False, "message": "Không thể tự xoá tài khoản đang đăng nhập."}
        else:
            res = lic.delete_account(username, operator=op)
            ss.revoke_all(username, ss.R_ADMIN)
    elif act == "kick":
        n = ss.revoke_all(username, ss.R_ADMIN)
        res = {"ok": True, "message": f"Đã kết thúc {n} phiên của {username}."}
    else:
        res = {"ok": False, "message": "Thao tác không hợp lệ."}

    # Khoa / xoa / doi mat khau -> cat phien dang chay cua nguoi do
    if res.get("ok") and act in ("password", "toggle") :
        ss.revoke_all(username, ss.R_ADMIN)

    flash(res.get("message", "Xong."), "ok" if res.get("ok") else "error")
    return redirect(request.referrer or url_for("page_accounts"))


# ── 3. Tao tai khoan ─────────────────────────────────────────────────────────

@app.route("/accounts/create", methods=["GET", "POST"])
@can_quyen("acc_create")
def page_create():
    if request.method == "POST":
        f = request.form
        res = lic.create_account(
            username=f.get("username", "").strip(),
            password=f.get("password", ""),
            display_name=f.get("display_name", "").strip(),
            plan=f.get("plan", "trial3"),
            # Người quản lý KHÔNG được tự tạo tài khoản quản trị cho mình.
            role=(f.get("role", "user")
                  if (nguoi_dang_dang_nhap() or {}).get("is_admin") else "user"),
            operator=session.get("admin_user", "admin"),
            note=f.get("note", "").strip(),
            phone=f.get("phone", "").strip(),
            email=f.get("email", "").strip(),
            # Ghi lại ai tạo — về sau chỉ người đó (và admin) thấy khách này.
            created_by=session.get("admin_user", "admin"),
        )
        flash(res.get("message", "Xong."), "ok" if res.get("ok") else "error")
        if res.get("ok"):
            return redirect(url_for("page_accounts", q=f.get("username", "").strip()))

    return render_template("create.html", plans=lic.get_plans(only_enabled=True))


# ── 4. Phien dang chay ───────────────────────────────────────────────────────

@app.get("/sessions")
@can_quyen("session_view")
def page_sessions():
    return render_template(
        "sessions.html",
        live=ss.list_sessions(active_only=True),
        recent=ss.list_sessions(active_only=False, limit=100),
        sharing=ss.sharing_report(hours=24, min_machines=3),
        offline_overlap=ss.offline_overlap_report(days=30),
        timeout=config.SESSION_TIMEOUT,
        beat=config.HEARTBEAT_SECONDS,
    )


@app.post("/sessions/kick")
@can_quyen("session_kick")
def sessions_kick():
    sid = request.form.get("id", "")
    if sid.isdigit() and ss.revoke_by_id(int(sid)):
        flash("Đã kết thúc phiên. Máy đó sẽ tự thoát trong "
              f"{config.HEARTBEAT_SECONDS} giây.", "ok")
    else:
        flash("Không tìm thấy phiên.", "error")
    return redirect(url_for("page_sessions"))


# ── 5. Lich su & doanh thu ───────────────────────────────────────────────────

@app.get("/history")
@can_quyen("history_view")
def page_history():
    who = request.args.get("username", "").strip() or None
    rows = lic.get_history(who, limit=400)

    # Người quản lý chỉ được xem lịch sử của khách do chính mình tạo — không
    # nhìn thấy doanh thu toàn hệ thống.
    chu = pham_vi_xem()
    if chu:
        cua_toi = {u["username"] for u in lic.list_users(owner=chu)} | {chu}
        rows = [r for r in rows if r.get("username") in cua_toi]

    return render_template("history.html",
                           rows=rows,
                           who=who or "",
                           revenue=lic.revenue_summary(),
                           by_plan=lic.revenue_by_plan(),
                           by_month=lic.revenue_by_month(12),
                           chi_cua_toi=bool(chu))


# ── 9. Phan quyen cho nguoi quan ly (CHI ADMIN) ──────────────────────────────

@app.route("/phan-quyen", methods=["GET", "POST"])
@chi_admin
def page_phan_quyen():
    """
    Nơi admin giao việc cho người khác.

    Hai thao tác:
      · Đổi vai trò   — nâng một tài khoản khách lên "Quản lý", hoặc hạ xuống.
      · Giao chức năng — tích đúng những việc người đó được làm.

    Người quản lý CHỈ thấy khách do chính họ tạo, nên giao việc ở đây là an
    toàn: không ai đụng được khách của người khác.
    """
    op = session.get("admin_user", "admin")

    if request.method == "POST":
        f = request.form
        act = f.get("act", "")
        username = f.get("username", "").strip()
        if not username:
            flash("Thiếu tên tài khoản.", "error")
            return redirect(url_for("page_phan_quyen"))

        if username == op:
            flash("Không thể tự đổi quyền của chính mình.", "error")
            return redirect(url_for("page_phan_quyen"))

        if act == "set_role":
            res = lic.set_role(username, f.get("role", "user"), operator=op)
        elif act == "set_perms":
            res = lic.set_perms(username, f.getlist("perms"), operator=op)
        else:
            res = {"ok": False, "message": "Thao tác không hợp lệ."}

        flash(res.get("message", "Xong."), "ok" if res.get("ok") else "error")
        return redirect(url_for("page_phan_quyen"))

    tat_ca = lic.list_users()
    quan_ly = [u for u in tat_ca if u.get("is_manager")]
    # Đếm số khách mỗi người quản lý đang phụ trách — để admin biết ai đang giữ gì.
    for u in quan_ly:
        u["so_khach"] = sum(1 for k in tat_ca
                            if k.get("created_by") == u["username"] and not k.get("is_staff"))

    return render_template(
        "phan_quyen.html",
        quan_ly=quan_ly,
        ung_vien=[u for u in tat_ca if not u.get("is_staff")],
        admins=[u for u in tat_ca if u.get("is_admin")],
        danh_muc_quyen=lic.PERMISSIONS,
    )


# ── 6. Bang gia ──────────────────────────────────────────────────────────────

@app.route("/plans", methods=["GET", "POST"])
@can_quyen("plans_edit")
def page_plans():
    if request.method == "POST":
        f = request.form
        act = f.get("act", "save")
        if act == "reset":
            lic.reset_plans()
            flash("Đã khôi phục bảng giá mặc định.", "ok")
        elif act == "delete":
            res = lic.delete_plan(f.get("code", ""))
            flash(res.get("message", "Xong."), "ok" if res.get("ok") else "error")
        else:
            try:
                res = lic.save_plan(
                    code=f.get("code", "").strip(),
                    name=f.get("name", "").strip(),
                    days=int(f.get("days", "30") or 30),
                    price=int(f.get("price", "0") or 0),
                    color=f.get("color", "#7c3aed"),
                    icon=f.get("icon", "💳"),
                    descr=f.get("descr", "").strip(),
                    sort_order=int(f.get("sort_order", "0") or 0),
                    enabled=f.get("enabled") == "1",
                )
                flash(res.get("message", "Đã lưu."), "ok" if res.get("ok") else "error")
            except ValueError:
                flash("Số ngày và giá phải là số.", "error")
        return redirect(url_for("page_plans"))

    return render_template("plans.html", plans=lic.get_plans())


# ── 7. Gioi thieu / lien he ──────────────────────────────────────────────────

@app.route("/branding", methods=["GET", "POST"])
@can_quyen("content_edit")
def page_branding():
    if request.method == "POST":
        if request.form.get("act") == "reset":
            lic.reset_branding()
            flash("Đã khôi phục nội dung mặc định.", "ok")
        else:
            kq = lic.save_branding({k: v for k, v in request.form.items()
                                    if k not in ("act", "nhom")})
            if kq.get("ok"):
                flash("Đã lưu nội dung. Phần mềm của khách sẽ nhận nội dung mới "
                      "ngay ở lần khởi động kế tiếp.", "ok")
            else:
                flash(kq.get("message", "Không lưu được nội dung."), "error")
        return redirect(url_for("page_branding")
                        + ("#" + request.form.get("nhom", "")
                           if request.form.get("nhom") else ""))
    return render_template("branding.html",
                           b=lic.get_branding(),
                           groups=lic.branding_groups())


# ── 8. Bao mat / thiet bi ────────────────────────────────────────────────────

@app.route("/security", methods=["GET", "POST"])
@can_quyen("security")
def page_security():
    if request.method == "POST":
        f = request.form
        act = f.get("act", "")
        if act == "remove_device":
            lic.remove_device(int(f.get("id", "0") or 0))
            flash("Đã xoá thiết bị.", "ok")
        elif act == "block_device":
            lic.block_device(int(f.get("id", "0") or 0), f.get("blocked") == "1")
            flash("Đã cập nhật thiết bị.", "ok")
        elif act == "max_devices":
            lic.set_max_devices(f.get("username", ""), int(f.get("n", "1") or 1))
            flash("Đã đổi giới hạn máy.", "ok")
        return redirect(url_for("page_security"))

    return render_template("security.html",
                           devices=lic.list_devices(),
                           users=lic.list_users(),
                           sharing=ss.sharing_report(hours=24, min_machines=2),
                           cfg=config)


# ── 10. Quan ly San Pham & Don Hang (v3.1) ──────────────────────────────────

@app.route("/quan-tri/noi-dung-web", methods=["GET", "POST"])
@can_quyen("content_edit")
def page_admin_cms():
    if request.method == "POST":
        if request.form.get("act") == "reset":
            lic.reset_branding()
            flash("Đã khôi phục nội dung mặc định của toàn bộ website.", "ok")
        else:
            kq = lic.save_branding({k: v for k, v in request.form.items()
                                    if k not in ("act", "nhom")})
            if kq.get("ok"):
                flash("Đã lưu thay đổi nội dung website thành công! Nội dung mới đã được cập nhật.", "ok")
            else:
                flash(kq.get("message", "Không lưu được nội dung."), "error")
        return redirect(url_for("page_admin_cms")
                        + ("#" + request.form.get("nhom", "")
                           if request.form.get("nhom") else ""))
    return render_template("admin_cms_editor.html",
                           b=lic.get_branding(),
                           groups=lic.branding_groups())


@app.route("/quan-tri/san-pham", methods=["GET", "POST"])

@can_quyen("plans_edit")
def page_admin_products():
    if request.method == "POST":
        p_code = request.form.get("product_code", "").strip()
        p_name = request.form.get("ten", "").strip()
        p_cat = request.form.get("danh_muc", "Phần mềm AI").strip()
        p_color = request.form.get("mau_nhan_dien", "#4FD1D9").strip()
        p_status = request.form.get("trang_thai", "dang_ban").strip()
        if p_code and p_name:
            mp.save_product(p_code, p_name, p_cat, p_color, p_status)
            flash(f"Đã lưu sản phẩm '{p_name}'.", "ok")
        else:
            flash("Vui lòng điền đủ mã và tên sản phẩm.", "error")
        return redirect(url_for("page_admin_products"))

    prods = mp.list_products()
    for p in prods:
        plans = mp.list_plans_by_product(p["product_code"], only_enabled=False)
        p["plan_count"] = len(plans)
    return render_template("admin_products.html", products=prods)


@app.get("/quan-tri/don-hang")
@can_quyen("acc_view")
def page_admin_orders():
    st = request.args.get("status", "").strip() or None
    orders = mp.list_orders(status=st, limit=100)
    # Gắn tên sản phẩm
    prod_map = {p["product_code"]: p["ten"] for p in mp.list_products()}
    for o in orders:
        o["product_name"] = prod_map.get(o.get("product_code"), o.get("product_code"))
    pending_count = len(mp.list_orders(status="cho_duyet"))
    return render_template("admin_orders.html", orders=orders, current_status=st, pending_count=pending_count)


@app.post("/quan-tri/don-hang/action")
@can_quyen("acc_extend", "acc_create")
def page_admin_orders_action():
    ma_don = request.form.get("ma_don", "").strip()
    act = request.form.get("action", "").strip()
    operator = session.get("admin_user", "admin")
    if act == "approve":
        res = mp.approve_order(ma_don, operator=operator)
        if res.get("ok"):
            flash(f"Đã duyệt đơn {ma_don} và kích hoạt bản quyền thành công!", "ok")
        else:
            flash(f"Lỗi khi duyệt đơn: {res.get('error')}", "error")
    elif act == "cancel":
        mp.cancel_order(ma_don, operator=operator, reason="Admin huỷ đơn")
        flash(f"Đã huỷ đơn hàng {ma_don}.", "ok")
    return redirect(url_for("page_admin_orders"))


# ── 11. Báo Cáo Doanh Thu Chuyên Sâu ─────────────────────────────────────────

@app.get("/quan-tri/doanh-thu")
@can_quyen("history_view")
def page_admin_revenue():
    """Trang báo cáo doanh thu chuyên sâu với biểu đồ và KPI."""
    date_from = request.args.get("from", "").strip()
    date_to = request.args.get("to", "").strip()
    product = request.args.get("product", "").strip()
    
    stats = lic.revenue_advanced_stats(
        date_from=date_from,
        date_to=date_to,
        product_code=product
    )
    products = mp.list_products()
    expiring = lic.expiring_users(14)
    
    return render_template(
        "admin_revenue.html",
        stats=stats,
        products=products,
        expiring=expiring,
        date_from=date_from,
        date_to=date_to,
        current_product=product,
    )


@app.get("/quan-tri/doanh-thu/export-csv")
@can_quyen("history_view")
def page_admin_revenue_csv():
    """Xuất báo cáo doanh thu ra file CSV."""
    import csv
    import io
    
    rows = lic.get_history(limit=100000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Thời gian", "Tài khoản", "Thao tác", "Gói", "Số ngày",
                     "Số tiền", "Hạn cũ", "Hạn mới", "Người thực hiện", "Ghi chú"])
    for r in rows:
        if r.get("action") not in ("CREATE", "EXTEND"):
            continue
        writer.writerow([
            r.get("created_at", ""),
            r.get("username", ""),
            r.get("action", ""),
            r.get("plan", ""),
            r.get("days", 0),
            r.get("amount", 0),
            r.get("old_expires", ""),
            r.get("new_expires", ""),
            r.get("operator", ""),
            r.get("note", ""),
        ])
    
    from flask import Response
    now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=doanh-thu-vietsoft-{now_str}.csv"}
    )



# ── Tien ich ─────────────────────────────────────────────────────────────────

@app.errorhandler(404)
def _404(e):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "message": "Không có endpoint này."}), 404
    return render_template("error.html", code=404,
                           msg="Không tìm thấy trang."), 404


@app.errorhandler(500)
def _500(e):
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "message": "Lỗi máy chủ."}), 500
    return render_template("error.html", code=500,
                           msg="Máy chủ gặp lỗi."), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"  {config.SITE_NAME} — quan tri: http://127.0.0.1:{port}")
    print(f"  CSDL: {lic.DB_PATH}")
    app.run(host="0.0.0.0", port=port, debug=config.DEBUG)
