#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
email_notification.py — DỊCH VỤ THÔNG BÁO EMAIL TỰ ĐỘNG KHI CÓ ĐƠN HÀNG MỚI
========================================================================
Gửi email thông báo tức thì đến nguyhoangchi@gmail.com khi có khách hàng
đặt mua hoặc chuyển khoản thanh toán bản quyền phần mềm VietSoft AI.
"""

from __future__ import annotations

import logging
import os
import smtplib
import threading
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, Optional

logger = logging.getLogger("VietSoft.EmailNotification")

ADMIN_EMAIL = os.environ.get("ADMIN_ALERT_EMAIL", "nguyhoangchi@gmail.com")
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_FROM = os.environ.get("SMTP_FROM", "VietSoft AI <no-reply@vietsoft.ai>")


def format_currency(amount: int) -> str:
    """Định dạng số tiền sang định dạng tiền tệ Việt Nam (VD: 399.000đ)."""
    try:
        return f"{int(amount):,}đ".replace(",", ".")
    except Exception:
        return f"{amount}đ"


def build_order_email_content(order: Dict[str, Any]) -> Dict[str, str]:
    """Tạo tiêu đề, nội dung Text và HTML cho email thông báo đơn hàng."""
    ma_don = order.get("ma_don", "VS-UNKNOWN")
    product_code = order.get("product_code", "")
    prod_name = "NGÂN STUDIO" if product_code == "ngan-studio" else ("THƯ KÝ AI" if product_code == "thu-ky-ai" else product_code)
    ma_goi = order.get("ma_goi", "")
    amount = order.get("so_tien", 0)
    formatted_amount = format_currency(amount)
    
    cust_name = order.get("customer_name") or "Khách vãng lai"
    cust_phone = order.get("customer_phone") or "Chưa cung cấp"
    cust_email = order.get("customer_email") or "Chưa cung cấp"
    username = order.get("username") or cust_phone
    phuong_thuc = order.get("phuong_thuc") or "Chuyển khoản VietQR"
    created_at = order.get("created_at") or datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    subject = f"🔔 [VIETSOFT AI] Có đơn hàng mới: {ma_don} - {prod_name} ({formatted_amount})"

    vietqr_url = f"https://img.vietqr.io/image/BIDV-6222555368-compact2.png?amount={amount}&addInfo={ma_don}&accountName=HOANG%20CHI%20NGUY"

    # Plain text version
    text_body = f"""
======================================================================
🔔 VIETSOFT AI — THÔNG BÁO ĐƠN HÀNG THANH TOÁN MỚI
======================================================================
Mã đơn hàng: {ma_don}
Thời gian tạo: {created_at}

SẢN PHẨM & GÓI:
- Phần mềm: {prod_name} ({product_code})
- Gói cước: {ma_goi}
- Số tiền: {formatted_amount}
- Phương thức: {phuong_thuc}

THÔNG TIN KHÁCH HÀNG:
- Họ và tên: {cust_name}
- Số điện thoại: {cust_phone}
- Email: {cust_email}
- Tài khoản web/app: {username}

TÀI KHOẢN NHẬN TIỀN:
- Ngân hàng: BIDV (PGD Đông Gia Lai)
- Số tài khoản: 6222555368
- Chủ tài khoản: HOANG CHI NGUY
- Nội dung CK: {ma_don}

Xem mã VietQR đơn hàng:
{vietqr_url}
======================================================================
    """.strip()

    # HTML version (Responsive & Modern)
    html_body = f"""
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{subject}</title>
<style>
  body {{ margin:0; padding:20px; background:#0b0e14; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif; color:#e2e8f0; }}
  .card {{ max-width:600px; margin:0 auto; background:#151b26; border:1px solid #2d3748; border-radius:12px; overflow:hidden; box-shadow:0 10px 30px rgba(0,0,0,0.5); }}
  .head {{ background:linear-gradient(135deg, #1e293b, #0f172a); padding:24px; border-bottom:1px solid #334155; text-align:center; }}
  .badge {{ display:inline-block; padding:4px 12px; border-radius:20px; background:#059669; color:#fff; font-size:12px; font-weight:700; letter-spacing:1px; margin-bottom:8px; }}
  .title {{ margin:0; font-size:22px; color:#f8fafc; font-weight:800; }}
  .body {{ padding:24px; }}
  .info-table {{ width:100%; border-collapse:collapse; margin-bottom:20px; }}
  .info-table td {{ padding:10px 8px; border-bottom:1px solid #242f42; font-size:14px; }}
  .info-table td.lbl {{ color:#94a3b8; width:38%; }}
  .info-table td.val {{ color:#f1f5f9; font-weight:600; }}
  .price-highlight {{ font-size:18px; color:#fbbf24; font-weight:800; }}
  .qr-box {{ text-align:center; background:#0f172a; border:1px dashed #38bdf8; border-radius:8px; padding:16px; margin:20px 0; }}
  .qr-box img {{ max-width:180px; height:auto; border-radius:6px; background:#fff; padding:6px; }}
  .foot {{ background:#0f172a; padding:16px; text-align:center; font-size:12px; color:#64748b; border-top:1px solid #1e293b; }}
  .btn {{ display:inline-block; padding:10px 20px; background:#eab308; color:#000; font-weight:700; text-decoration:none; border-radius:6px; margin-top:10px; }}
</style>
</head>
<body>
  <div class="card">
    <div class="head">
      <span class="badge">ĐƠN HÀNG MỚI</span>
      <h1 class="title">VietSoft AI — Có Khách Đặt Mua Phần Mềm</h1>
      <p style="color:#94a3b8;font-size:13px;margin:4px 0 0;">Mã đơn: <b style="color:#38bdf8;">{ma_don}</b> · {created_at}</p>
    </div>
    <div class="body">
      <table class="info-table">
        <tr>
          <td class="lbl">Phần mềm đặt mua:</td>
          <td class="val" style="color:#38bdf8;font-size:16px;">{prod_name}</td>
        </tr>
        <tr>
          <td class="lbl">Gói cước / Thời hạn:</td>
          <td class="val">{ma_goi}</td>
        </tr>
        <tr>
          <td class="lbl">Số tiền thanh toán:</td>
          <td class="val price-highlight">{formatted_amount}</td>
        </tr>
        <tr>
          <td class="lbl">Phương thức:</td>
          <td class="val">{phuong_thuc}</td>
        </tr>
        <tr>
          <td class="lbl">Họ tên khách hàng:</td>
          <td class="val">{cust_name}</td>
        </tr>
        <tr>
          <td class="lbl">Số điện thoại:</td>
          <td class="val"><a href="tel:{cust_phone}" style="color:#38bdf8;text-decoration:none;">{cust_phone}</a></td>
        </tr>
        <tr>
          <td class="lbl">Email khách:</td>
          <td class="val">{cust_email}</td>
        </tr>
        <tr>
          <td class="lbl">Tài khoản đăng nhập:</td>
          <td class="val">{username}</td>
        </tr>
      </table>

      <div class="qr-box">
        <div style="font-weight:700;color:#38bdf8;margin-bottom:8px;font-size:14px;">MÃ VIETQR CHUYỂN KHOẢN BIDV ĐÃ CẤP CHO KHÁCH</div>
        <img src="{vietqr_url}" alt="Mã VietQR BIDV {ma_don}">
        <p style="font-size:12px;color:#94a3b8;margin:8px 0 0;">
          <b>BIDV</b> · STK: <b>6222555368</b> · CTK: <b>HOANG CHI NGUY</b><br>
          Nội dung CK: <b style="color:#fbbf24;">{ma_don}</b>
        </p>
      </div>
    </div>
    <div class="foot">
      Hệ thống thông báo tự động VietSoft AI · Gửi đến {ADMIN_EMAIL}
    </div>
  </div>
</body>
</html>
    """.strip()

    return {
        "subject": subject,
        "text": text_body,
        "html": html_body
    }


def _send_email_worker(order: Dict[str, Any], recipient: str):
    """Hàm gửi email chạy nền trong background thread."""
    content = build_order_email_content(order)
    
    # 1. Ghi log đơn hàng vào file notification log cục bộ
    try:
        log_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "order_notifications.log")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] SENT ALERT TO {recipient}:\n")
            f.write(content["text"] + "\n" + ("-" * 70) + "\n")
    except Exception as e:
        logger.warning(f"Không thể ghi log đơn hàng: {e}")

    # 2. Gửi qua SMTP nếu có cấu hình tài khoản
    if not SMTP_USER or not SMTP_PASS:
        logger.info(f"[EMAIL NOTIFICATION] Đã lưu thông báo đơn {order.get('ma_don')} cho {recipient} (SMTP chưa cấu hình user/pass).")
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = content["subject"]
        msg["From"] = SMTP_FROM
        msg["To"] = recipient
        msg["Date"] = datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0700")

        part1 = MIMEText(content["text"], "plain", "utf-8")
        part2 = MIMEText(content["html"], "html", "utf-8")
        msg.attach(part1)
        msg.attach(part2)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_FROM, [recipient], msg.as_string())

        logger.info(f"✓ Đã gửi email thông báo đơn {order.get('ma_don')} thành công tới {recipient}")
    except Exception as err:
        logger.error(f"Lỗi khi gửi email thông báo qua SMTP: {err}")


def notify_new_order_email(order: Dict[str, Any], recipient: Optional[str] = None):
    """
    Kích hoạt gửi email thông báo đơn hàng mới chạy nền (Asynchronous).
    Không làm chậm luồng xử lý chính của website.
    """
    target = recipient or ADMIN_EMAIL
    thread = threading.Thread(
        target=_send_email_worker,
        args=(order, target),
        daemon=True,
        name=f"email-alert-{order.get('ma_don', 'new')}"
    )
    thread.start()
