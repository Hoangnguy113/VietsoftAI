#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/multi_product.py — QUẢN LÝ ĐA SẢN PHẨM, ĐƠN HÀNG & GIẤY PHÉP VIETSOFT AI
=============================================================================
Module mở rộng cho hệ thống bán hàng & xác thực đa sản phẩm (v3.1):
- Danh mục sản phẩm (products): NGÂN STUDIO, THƯ KÝ AI...
- Quản lý gói giá theo sản phẩm (plans)
- Đơn hàng & thanh toán (orders: chuyển khoản thủ công / cổng thanh toán)
- Giấy phép người dùng theo từng sản phẩm (user_product_licenses)
- Giải phóng thiết bị (release seat / HWID reset)

Thiết kế an toàn:
- Không sửa đổi logic gốc của NGÂN STUDIO (`users.plan` / `users.expires_at`).
- Hỗ trợ cả SQLite (local dev) và MySQL/MariaDB (cPanel hosting).
"""

from __future__ import annotations

import json
import random
import sqlite3
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import license_manager as lic
import sessions as ss

# ──────────────────────────────────────────────────────────────────────────────
# SẢN PHẨM MẶC ĐỊNH
# ──────────────────────────────────────────────────────────────────────────────
DEFAULT_PRODUCTS = [
    {
        "product_code": "ngan-studio",
        "ten": "NGÂN STUDIO",
        "danh_muc": "Sản xuất video AI",
        "mau_nhan_dien": "#E8B54B",
        "trang_thai": "dang_ban",
        "ho_tro_thu_cong": 1,
        "ho_tro_tu_dong": 1,
    },
    {
        "product_code": "thu-ky-ai",
        "ten": "THƯ KÝ AI",
        "danh_muc": "Trợ lý văn phòng & Biên bản họp",
        "mau_nhan_dien": "#4FD1D9",
        "trang_thai": "dang_ban",
        "ho_tro_thu_cong": 1,
        "ho_tro_tu_dong": 1,
    }
]

# Gói giá mặc định cho THƯ KÝ AI
THUKY_DEFAULT_PLANS = [
    {
        "code": "thuky_trial3",
        "product_code": "thu-ky-ai",
        "name": "Dùng Thử 03 Ngày",
        "days": 3,
        "price": 0,
        "color": "#22c55e",
        "icon": "🎁",
        "descr": "Trải nghiệm đầy đủ tính năng bóc băng và lập biên bản trong 03 ngày.",
        "sort_order": 5,
        "enabled": 1,
    },
    {
        "code": "thuky_1month",
        "product_code": "thu-ky-ai",
        "name": "1 Tháng",
        "days": 30,
        "price": 99000,
        "color": "#4FD1D9",
        "icon": "💳",
        "descr": "Đầy đủ tính năng 8 bước, xuất file Word .docx, hỗ trợ 1 máy.",
        "sort_order": 10,
        "enabled": 1,
    },
    {
        "code": "thuky_3months",
        "product_code": "thu-ky-ai",
        "name": "3 Tháng",
        "days": 90,
        "price": 299000,
        "color": "#4FD1D9",
        "icon": "📅",
        "descr": "Tiết kiệm chi phí, hỗ trợ tải mẫu Word biên bản riêng.",
        "sort_order": 20,
        "enabled": 1,
    },
    {
        "code": "thuky_6months",
        "product_code": "thu-ky-ai",
        "name": "6 Tháng",
        "days": 180,
        "price": 499000,
        "color": "#4FD1D9",
        "icon": "⚡",
        "descr": "Tiết kiệm 16% chi phí cho văn phòng và phòng họp doanh nghiệp.",
        "sort_order": 25,
        "enabled": 1,
    },
    {
        "code": "thuky_1year",
        "product_code": "thu-ky-ai",
        "name": "1 Năm (Phổ biến)",
        "days": 365,
        "price": 999000,
        "color": "#4FD1D9",
        "icon": "🏆",
        "descr": "Tiết kiệm gần 20%, 4 công nghệ ASR & 4 LLM, đồng bộ QR qua LAN.",
        "sort_order": 30,
        "enabled": 1,
    },
    {
        "code": "thuky_lifetime",
        "product_code": "thu-ky-ai",
        "name": "Vĩnh Viễn",
        "days": 36500,
        "price": 2999000,
        "color": "#4FD1D9",
        "icon": "♾️",
        "descr": "Sở hữu trọn đời, toàn bộ bản cập nhật lớn tương lai, hỗ trợ UltraView 1-1.",
        "sort_order": 40,
        "enabled": 1,
    },
]


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _get_db():
    return lic.connect()



# ══════════════════════════════════════════════════════════════════════════════
# KHỞI TẠO BẢNG ĐA SẢN PHẨM (DÙNG CHO SQLITE & MYSQL)
# ══════════════════════════════════════════════════════════════════════════════

def init_multi_product_schema() -> None:
    """Tạo các bảng đa sản phẩm nếu chưa có và nạp dữ liệu ban đầu."""
    with _get_db() as db:
        # 1. Bảng products
        db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_code    VARCHAR(50) PRIMARY KEY,
                ten             VARCHAR(150) NOT NULL,
                danh_muc        VARCHAR(100) DEFAULT 'Phần mềm AI',
                mau_nhan_dien   VARCHAR(20) DEFAULT '#E8B54B',
                trang_thai      VARCHAR(30) DEFAULT 'dang_ban',
                ho_tro_thu_cong INTEGER DEFAULT 1,
                ho_tro_tu_dong  INTEGER DEFAULT 1,
                tao_luc         VARCHAR(30) DEFAULT ''
            )
        """)

        # 2. Bảng user_product_licenses
        db.execute("""
            CREATE TABLE IF NOT EXISTS user_product_licenses (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER NOT NULL,
                product_code    VARCHAR(50) NOT NULL,
                ma_goi_hien_tai VARCHAR(50) DEFAULT '',
                het_han_luc     VARCHAR(30) DEFAULT '',
                trang_thai      VARCHAR(30) DEFAULT 'hoat_dong',
                UNIQUE (user_id, product_code)
            )
        """)

        # 3. Bảng orders
        db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ma_don          VARCHAR(50) UNIQUE NOT NULL,
                user_id         INTEGER,
                username        VARCHAR(150) DEFAULT '',
                customer_name   VARCHAR(150) DEFAULT '',
                customer_phone  VARCHAR(40) DEFAULT '',
                customer_email  VARCHAR(150) DEFAULT '',
                product_code    VARCHAR(50) NOT NULL,
                ma_goi          VARCHAR(50) NOT NULL,
                so_tien         BIGINT DEFAULT 0,
                phuong_thuc     VARCHAR(30) DEFAULT 'chuyen_khoan',
                trang_thai      VARCHAR(30) DEFAULT 'cho_duyet',
                ghi_chu_admin   VARCHAR(500) DEFAULT '',
                tao_luc         VARCHAR(30) DEFAULT '',
                duyet_luc       VARCHAR(30) DEFAULT '',
                duyet_boi       VARCHAR(150) DEFAULT ''
            )
        """)

        # 4. Bảng payment_gateway_config
        db.execute("""
            CREATE TABLE IF NOT EXISTS payment_gateway_config (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                product_code    VARCHAR(50),
                cong            VARCHAR(30) NOT NULL,
                bat             INTEGER DEFAULT 0,
                cau_hinh        TEXT
            )
        """)

        # 5. Thêm cột product_code vào plans nếu chưa có
        try:
            db.execute("ALTER TABLE plans ADD COLUMN product_code VARCHAR(50) DEFAULT 'ngan-studio'")
        except Exception:
            pass

        # 6. Thêm cột product_code vào license_history nếu chưa có
        try:
            db.execute("ALTER TABLE license_history ADD COLUMN product_code VARCHAR(50) DEFAULT 'ngan-studio'")
        except Exception:
            pass

        db.commit()

        # Seed products nếu chưa có
        for p in DEFAULT_PRODUCTS:
            cur = db.execute("SELECT product_code FROM products WHERE product_code = ?", (p["product_code"],))
            if not cur.fetchone():
                db.execute("""
                    INSERT INTO products (product_code, ten, danh_muc, mau_nhan_dien, trang_thai, ho_tro_thu_cong, ho_tro_tu_dong, tao_luc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (p["product_code"], p["ten"], p["danh_muc"], p["mau_nhan_dien"], p["trang_thai"], p["ho_tro_thu_cong"], p["ho_tro_tu_dong"], _now()))
        
        # Seed/Update plans cho thu-ky-ai
        for pl in THUKY_DEFAULT_PLANS:
            cur = db.execute("SELECT code FROM plans WHERE code = ?", (pl["code"],))
            if not cur.fetchone():
                db.execute("""
                    INSERT INTO plans (code, product_code, name, days, price, color, icon, descr, sort_order, enabled)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pl["code"], pl["product_code"], pl["name"], pl["days"], pl["price"], pl["color"], pl["icon"], pl["descr"], pl["sort_order"], pl["enabled"]))
            else:
                db.execute("""
                    UPDATE plans SET price = ?, days = ?, name = ?, descr = ? WHERE code = ?
                """, (pl["price"], pl["days"], pl["name"], pl["descr"], pl["code"]))

        db.commit()


# ══════════════════════════════════════════════════════════════════════════════
# QUẢN LÝ SẢN PHẨM (PRODUCTS)
# ══════════════════════════════════════════════════════════════════════════════

def list_products(only_active: bool = False) -> List[Dict[str, Any]]:
    """Lấy danh sách tất cả sản phẩm."""
    init_multi_product_schema()
    with _get_db() as db:
        sql = "SELECT * FROM products"
        params = ()
        if only_active:
            sql += " WHERE trang_thai = 'dang_ban'"
        sql += " ORDER BY tao_luc ASC"
        cur = db.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
        return rows


def get_product(product_code: str) -> Optional[Dict[str, Any]]:
    """Lấy thông tin chi tiết 1 sản phẩm."""
    init_multi_product_schema()
    with _get_db() as db:
        cur = db.execute("SELECT * FROM products WHERE product_code = ?", (product_code,))
        row = cur.fetchone()
        return dict(row) if row else None


def save_product(product_code: str, ten: str, danh_muc: str, mau_nhan_dien: str,
                 trang_thai: str = "dang_ban", ho_tro_thu_cong: int = 1,
                 ho_tro_tu_dong: int = 1) -> Dict[str, Any]:
    """Tạo mới hoặc cập nhật sản phẩm."""
    init_multi_product_schema()
    with _get_db() as db:
        cur = db.execute("SELECT product_code FROM products WHERE product_code = ?", (product_code,))
        exists = cur.fetchone()
        if exists:
            db.execute("""
                UPDATE products
                SET ten = ?, danh_muc = ?, mau_nhan_dien = ?, trang_thai = ?,
                    ho_tro_thu_cong = ?, ho_tro_tu_dong = ?
                WHERE product_code = ?
            """, (ten, danh_muc, mau_nhan_dien, trang_thai, ho_tro_thu_cong, ho_tro_tu_dong, product_code))
        else:
            db.execute("""
                INSERT INTO products (product_code, ten, danh_muc, mau_nhan_dien, trang_thai, ho_tro_thu_cong, ho_tro_tu_dong, tao_luc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (product_code, ten, danh_muc, mau_nhan_dien, trang_thai, ho_tro_thu_cong, ho_tro_tu_dong, _now()))
        db.commit()
    return {"ok": True, "product_code": product_code}


# ══════════════════════════════════════════════════════════════════════════════
# QUẢN LÝ GÓI GIÁ THEO SẢN PHẨM (PLANS)
# ══════════════════════════════════════════════════════════════════════════════

def list_plans_by_product(product_code: str = "ngan-studio", only_enabled: bool = True) -> List[Dict[str, Any]]:
    """Lấy danh sách các gói giá của 1 sản phẩm."""
    init_multi_product_schema()
    with _get_db() as db:
        sql = "SELECT * FROM plans WHERE (product_code = ? OR (product_code IS NULL AND ? = 'ngan-studio'))"
        params = [product_code, product_code]
        if only_enabled:
            sql += " AND enabled = 1"
        sql += " ORDER BY sort_order ASC, price ASC"
        cur = db.execute(sql, tuple(params))
        rows = [dict(r) for r in cur.fetchall()]
        return rows


# ══════════════════════════════════════════════════════════════════════════════
# QUẢN LÝ ĐƠN HÀNG (ORDERS)
# ══════════════════════════════════════════════════════════════════════════════

def generate_order_code() -> str:
    """Tạo mã đơn hàng dạng VS-YYYYMMDD-XXXX (vd: VS-20260818-8921)."""
    date_str = datetime.now().strftime("%Y%m%d")
    rnd = random.randint(1000, 9999)
    return f"VS-{date_str}-{rnd}"


def create_order(product_code: str, ma_goi: str, customer_name: str = "",
                 customer_phone: str = "", customer_email: str = "",
                 username: str = "", phuong_thuc: str = "chuyen_khoan",
                 user_id: Optional[int] = None) -> Dict[str, Any]:
    """Tạo đơn hàng mới."""
    init_multi_product_schema()
    
    # Tìm giá gói
    so_tien = 0
    with _get_db() as db:
        cur = db.execute("SELECT price FROM plans WHERE code = ?", (ma_goi,))
        p_row = cur.fetchone()
        if p_row:
            so_tien = p_row["price"] if isinstance(p_row, dict) else p_row[0]

        # Nếu có username mà chưa có user_id, tìm user_id
        if username and not user_id:
            u_cur = db.execute("SELECT id FROM users WHERE username = ?", (username,))
            u_row = u_cur.fetchone()
            if u_row:
                user_id = u_row["id"] if isinstance(u_row, dict) else u_row[0]

        ma_don = generate_order_code()
        tao_luc = _now()

        db.execute("""
            INSERT INTO orders (ma_don, user_id, username, customer_name, customer_phone,
                                customer_email, product_code, ma_goi, so_tien, phuong_thuc,
                                trang_thai, tao_luc)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'cho_duyet', ?)
        """, (ma_don, user_id, username, customer_name, customer_phone, customer_email,
              product_code, ma_goi, so_tien, phuong_thuc, tao_luc))
        db.commit()

    return {
        "ok": True,
        "ma_don": ma_don,
        "product_code": product_code,
        "ma_goi": ma_goi,
        "so_tien": so_tien,
        "phuong_thuc": phuong_thuc,
        "trang_thai": "cho_duyet",
        "tao_luc": tao_luc,
        "bank_memo": ma_don,
    }


def get_order(ma_don: str) -> Optional[Dict[str, Any]]:
    """Lấy thông tin 1 đơn hàng theo mã đơn."""
    init_multi_product_schema()
    with _get_db() as db:
        cur = db.execute("SELECT * FROM orders WHERE ma_don = ?", (ma_don,))
        row = cur.fetchone()
        return dict(row) if row else None


def list_orders(status: Optional[str] = None, user_id: Optional[int] = None,
                limit: int = 100) -> List[Dict[str, Any]]:
    """Lấy danh sách đơn hàng."""
    init_multi_product_schema()
    with _get_db() as db:
        sql = "SELECT * FROM orders WHERE 1=1"
        params: List[Any] = []
        if status:
            sql += " AND trang_thai = ?"
            params.append(status)
        if user_id:
            sql += " AND user_id = ?"
            params.append(user_id)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        cur = db.execute(sql, tuple(params))
        rows = [dict(r) for r in cur.fetchall()]
        return rows


def approve_order(ma_don: str, operator: str = "admin") -> Dict[str, Any]:
    """Duyệt đơn hàng và tự động cấp/gia hạn license cho khách."""
    init_multi_product_schema()
    order = get_order(ma_don)
    if not order:
        return {"ok": False, "error": "Đơn hàng không tồn tại."}
    if order["trang_thai"] in ("da_duyet", "tu_dong_thanh_cong"):
        return {"ok": False, "error": "Đơn hàng đã được duyệt trước đó."}

    user_id = order.get("user_id")
    username = order.get("username")
    product_code = order.get("product_code", "ngan-studio")
    ma_goi = order.get("ma_goi")
    so_tien = order.get("so_tien", 0)

    # Lấy thông tin số ngày của gói
    days = 30
    with _get_db() as db:
        cur = db.execute("SELECT days FROM plans WHERE code = ?", (ma_goi,))
        row = cur.fetchone()
        if row:
            days = row["days"] if isinstance(row, dict) else row[0]

    # Nếu chưa có tài khoản, tự tạo tài khoản mới dựa vào username hoặc email
    if not username:
        username = order.get("customer_phone") or order.get("customer_email") or f"user_{ma_don[-4:]}"
    
    # Kiểm tra xem user đã có trong bảng users chưa
    user = lic.get_user(username)
    if not user:
        # Tạo user mới với mật khẩu mặc định 123456
        res = lic.create_account(username=username, password="123456", display_name=order.get("customer_name") or username,
                                 plan=ma_goi if product_code == "ngan-studio" else "trial3",
                                 phone=order.get("customer_phone", ""), email=order.get("customer_email", ""),
                                 operator=operator)
        if not res.get("ok"):
            return {"ok": False, "error": f"Không thể tạo tài khoản cho khách: {res.get('error')}"}
        user = lic.get_user(username)
        user_id = user["id"]

    # Cấp license:
    # 1. Nếu là COMBO hoặc GIỎ HÀNG NHIỀU SẢN PHẨM:
    if product_code in ("combo", "combo_cart"):
        # Cấp bản quyền cho NGÂN STUDIO
        lic.extend_days(username, days=days, operator=operator, note=f"Duyệt đơn COMBO {ma_don}")
        # Cấp bản quyền cho THƯ KÝ AI
        grant_product_license(user_id=user["id"], product_code="thu-ky-ai", ma_goi=ma_goi, days=days, amount=0, operator=operator, note=f"Duyệt đơn COMBO {ma_don}")
    # 2. Nếu là NGÂN STUDIO đơn lẻ:
    elif product_code == "ngan-studio":
        lic.extend_days(username, days=days, operator=operator, note=f"Duyệt đơn {ma_don}")
    # 3. Nếu là sản phẩm khác (vd Thư Ký AI hoặc các sản phẩm AI mới phát triển thêm):
    else:
        grant_product_license(user_id=user["id"], product_code=product_code, ma_goi=ma_goi, days=days, amount=so_tien, operator=operator, note=f"Duyệt đơn {ma_don}")


    # Cập nhật trạng thái đơn hàng
    now_str = _now()
    with _get_db() as db:
        db.execute("""
            UPDATE orders
            SET trang_thai = 'da_duyet', duyet_luc = ?, duyet_boi = ?, user_id = ?, username = ?
            WHERE ma_don = ?
        """, (now_str, operator, user["id"], username, ma_don))
        db.commit()


    return {
        "ok": True,
        "ma_don": ma_don,
        "user_id": user["id"],
        "username": username,
        "product_code": product_code,
        "message": f"Đã duyệt đơn {ma_don} và cấp license {product_code} cho {username}"
    }




def cancel_order(ma_don: str, operator: str = "admin", reason: str = "") -> Dict[str, Any]:
    """Huỷ đơn hàng."""
    init_multi_product_schema()
    with _get_db() as db:
        db.execute("""
            UPDATE orders
            SET trang_thai = 'huy', ghi_chu_admin = ?, duyet_luc = ?, duyet_boi = ?
            WHERE ma_don = ?
        """, (reason, _now(), operator, ma_don))
        db.commit()
    return {"ok": True, "ma_don": ma_don}


# ══════════════════════════════════════════════════════════════════════════════
# QUẢN LÝ GIẤY PHÉP ĐA SẢN PHẨM (USER_PRODUCT_LICENSES)
# ══════════════════════════════════════════════════════════════════════════════

def get_user_product_licenses(user_id: int) -> List[Dict[str, Any]]:
    """Lấy danh sách tất cả license của 1 user theo từng sản phẩm."""
    init_multi_product_schema()
    out = []
    
    # 1. License của NGÂN STUDIO (từ users.plan và users.expires_at)
    with _get_db() as db:
        u_cur = db.execute("SELECT id, username, plan, expires_at, is_active FROM users WHERE id = ?", (user_id,))
        u_row = u_cur.fetchone()
        if u_row:
            u_dict = dict(u_row)
            exp = u_dict.get("expires_at", "")
            is_expired = False
            if exp:
                try:
                    is_expired = datetime.strptime(exp, "%Y-%m-%d %H:%M:%S") < datetime.now()
                except Exception:
                    is_expired = False
            
            out.append({
                "product_code": "ngan-studio",
                "product_name": "NGÂN STUDIO",
                "plan_code": u_dict.get("plan", ""),
                "expires_at": exp,
                "is_expired": is_expired,
                "status": "het_han" if is_expired else ("bi_khoa" if not u_dict.get("is_active") else "hoat_dong")
            })

        # 2. Licenses của các sản phẩm khác (từ user_product_licenses)
        cur = db.execute("""
            SELECT upl.*, p.ten AS product_name, p.mau_nhan_dien
            FROM user_product_licenses upl
            LEFT JOIN products p ON upl.product_code = p.product_code
            WHERE upl.user_id = ?
        """, (user_id,))
        for r in cur.fetchall():
            rd = dict(r)
            exp = rd.get("het_han_luc", "")
            is_expired = False
            if exp:
                try:
                    is_expired = datetime.strptime(exp, "%Y-%m-%d %H:%M:%S") < datetime.now()
                except Exception:
                    is_expired = False
            out.append({
                "product_code": rd["product_code"],
                "product_name": rd.get("product_name") or rd["product_code"],
                "plan_code": rd.get("ma_goi_hien_tai", ""),
                "expires_at": exp,
                "is_expired": is_expired,
                "status": "het_han" if is_expired else rd.get("trang_thai", "hoat_dong")
            })
    return out


def grant_product_license(user_id: int, product_code: str, ma_goi: str,
                          days: int, amount: int = 0, operator: str = "admin",
                          note: str = "") -> Dict[str, Any]:
    """Cấp hoặc gia hạn license của một sản phẩm cho user."""
    init_multi_product_schema()
    now_dt = datetime.now()
    now_str = _now()
    
    with _get_db() as db:
        cur = db.execute("SELECT * FROM user_product_licenses WHERE user_id = ? AND product_code = ?", (user_id, product_code))
        lic_row = cur.fetchone()
        
        old_expires = ""
        if lic_row:
            ld = dict(lic_row)
            old_expires = ld.get("het_han_luc", "")
            
        base_dt = now_dt
        if old_expires:
            try:
                dt_old = datetime.strptime(old_expires, "%Y-%m-%d %H:%M:%S")
                if dt_old > now_dt:
                    base_dt = dt_old
            except Exception:
                base_dt = now_dt
                
        new_expires_dt = base_dt + timedelta(days=days)
        new_expires = new_expires_dt.strftime("%Y-%m-%d %H:%M:%S")

        if lic_row:
            db.execute("""
                UPDATE user_product_licenses
                SET ma_goi_hien_tai = ?, het_han_luc = ?, trang_thai = 'hoat_dong'
                WHERE user_id = ? AND product_code = ?
            """, (ma_goi, new_expires, user_id, product_code))
        else:
            db.execute("""
                INSERT INTO user_product_licenses (user_id, product_code, ma_goi_hien_tai, het_han_luc, trang_thai)
                VALUES (?, ?, ?, ?, 'hoat_dong')
            """, (user_id, product_code, ma_goi, new_expires))

        # Ghi lịch sử
        u_cur = db.execute("SELECT username FROM users WHERE id = ?", (user_id,))
        u_row = u_cur.fetchone()
        username = (u_row["username"] if isinstance(u_row, dict) else u_row[0]) if u_row else str(user_id)

        db.execute("""
            INSERT INTO license_history (user_id, username, product_code, action, plan, days, amount, old_expires, new_expires, operator, note, created_at)
            VALUES (?, ?, ?, 'extend', ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, username, product_code, ma_goi, days, amount, old_expires, new_expires, operator, note, now_str))

        db.commit()

    return {"ok": True, "product_code": product_code, "new_expires": new_expires}


def release_user_seat(username: str) -> Dict[str, Any]:
    """
    Giải phóng máy (HWID reset / thu hồi toàn bộ session đang mở)
    để người dùng có thể đăng nhập trên máy mới.
    """
    with _get_db() as db:
        # Thu hồi các session đang active trong sessions table
        db.execute("UPDATE sessions SET revoked = 1, revoke_reason = 'user_released_seat' WHERE username = ? AND revoked = 0", (username,))
        # Reset HWID trong bảng users nếu có
        db.execute("UPDATE users SET hwid = '' WHERE username = ?", (username,))
        db.commit()
    return {"ok": True, "message": "Đã giải phóng máy thành công. Bạn có thể đăng nhập ngay trên máy mới."}
