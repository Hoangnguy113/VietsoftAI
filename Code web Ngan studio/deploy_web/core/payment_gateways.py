#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
payment_gateways.py — MODULE XỬ LÝ THANH TOÁN CHUYỂN KHOẢN & CỔNG TỰ ĐỘNG
========================================================================
Hỗ trợ:
  1. Chuyển khoản ngân hàng VietQR (MBBank / Vietcombank / Napas247)
  2. Cổng tự động PayOS (Quét VietQR tự động duyệt đơn trong 3 giây)
  3. Cổng thanh toán VNPay (ATM nội địa, Visa/Mastercard, VNPay-QR)
  4. Cổng MoMo / ZaloPay
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.parse
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

import license_manager as lic
import multi_product as mp

# ══════════════════════════════════════════════════════════════════════════════
# 1. THANH TOÁN CHUYỂN KHOẢN THỦ CÔNG & SINH MÃ VIETQR
# ══════════════════════════════════════════════════════════════════════════════

def get_default_bank_info() -> Dict[str, Any]:
    """Lấy thông tin tài khoản ngân hàng nhận tiền từ cấu hình."""
    b = lic.get_branding()
    bank_name = b.get("bank_name") or os.environ.get("VIETSOFT_BANK_NAME", "BIDV")
    bank_acc = b.get("bank_account") or os.environ.get("VIETSOFT_BANK_ACCOUNT", "6222555368")
    bank_owner = b.get("bank_owner") or os.environ.get("VIETSOFT_BANK_OWNER", "HOANG CHI NGUY")
    zalo = b.get("dev_zalo") or os.environ.get("VIETSOFT_HOTLINE", "0866.129.355")
    
    return {
        "bank_name": bank_name,
        "account_number": bank_acc,
        "account_name": bank_owner,
        "zalo_hotline": zalo,
    }


def generate_vietqr_url(bank_name: str, account_number: str, amount: int, memo: str, account_name: str = "") -> str:
    """
    Sinh đường link ảnh mã VietQR Napas chuẩn (ảnh chuẩn quét được từ mọi App ngân hàng).
    Ví dụ: https://img.vietqr.io/image/MBBank-0866129355-compact2.png?amount=399000&addInfo=VS-8821&accountName=HOANG%20CHI%20NGUY
    """
    encoded_memo = urllib.parse.quote(str(memo))
    encoded_owner = urllib.parse.quote(str(account_name))
    url = f"https://img.vietqr.io/image/{bank_name}-{account_number}-compact2.png?amount={amount}&addInfo={encoded_memo}"
    if account_name:
        url += f"&accountName={encoded_owner}"
    return url


# ══════════════════════════════════════════════════════════════════════════════
# 2. CỔNG TỰ ĐỘNG PAYOS (Quét VietQR Khớp Đơn Tự Động Trong 3 Giây)
# ══════════════════════════════════════════════════════════════════════════════

def verify_payos_webhook(payload: dict, checksum_key: str) -> bool:
    """
    Xác thực chữ ký dữ liệu Webhook từ PayOS bằng HMAC-SHA256.
    Chuỗi ký được tạo bằng cách sắp xếp alphabet các trường dữ liệu.
    """
    if not checksum_key or not payload:
        return False
    
    data = payload.get("data")
    signature = payload.get("signature")
    if not data or not signature:
        return False

    # Sắp xếp các khóa của object data theo bảng chữ cái
    sorted_keys = sorted(data.keys())
    sign_data_list = []
    for k in sorted_keys:
        v = data[k]
        if v is not None:
            sign_data_list.append(f"{k}={v}")
    
    sign_string = "&".join(sign_data_list)
    computed_signature = hmac.new(
        checksum_key.encode("utf-8"),
        sign_string.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return computed_signature.lower() == str(signature).lower()


# ══════════════════════════════════════════════════════════════════════════════
# 3. CỔNG THANH TOÁN VNPAY (ATM, Visa, Mastercard, QR)
# ══════════════════════════════════════════════════════════════════════════════

def create_vnpay_payment_url(
    order_id: str,
    amount: int,
    order_desc: str,
    return_url: str,
    ip_addr: str = "127.0.0.1",
    tmn_code: str = "",
    hash_secret: str = "",
    vnp_url: str = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
) -> str:
    """Tạo đường link chuyển hướng thanh toán qua cổng VNPay."""
    tmn_code = tmn_code or os.environ.get("VNPAY_TMN_CODE", "")
    hash_secret = hash_secret or os.environ.get("VNPAY_HASH_SECRET", "")
    
    if not tmn_code or not hash_secret:
        # Nếu chưa cấu hình keys, fallback về link thanh toán giả lập / kiểm thử
        return f"{return_url}?vnp_TxnRef={order_id}&vnp_ResponseCode=00&vnp_Amount={amount*100}"

    now = datetime.now()
    create_date = now.strftime("%Y%m%d%H%M%S")
    
    vnp_params: Dict[str, Any] = {
        "vnp_Version": "2.1.0",
        "vnp_Command": "pay",
        "vnp_TmnCode": tmn_code,
        "vnp_Amount": str(int(amount) * 100),
        "vnp_CurrCode": "VND",
        "vnp_TxnRef": str(order_id),
        "vnp_OrderInfo": str(order_desc)[:250],
        "vnp_OrderType": "billpayment",
        "vnp_Locale": "vn",
        "vnp_ReturnUrl": return_url,
        "vnp_IpAddr": ip_addr,
        "vnp_CreateDate": create_date,
    }

    # Sắp xếp tham số theo alphabet
    sorted_params = sorted(vnp_params.items())
    query_string = urllib.parse.urlencode(sorted_params)

    # Tính chữ ký HMAC-SHA512
    secure_hash = hmac.new(
        hash_secret.encode("utf-8"),
        query_string.encode("utf-8"),
        hashlib.sha512
    ).hexdigest()

    return f"{vnp_url}?{query_string}&vnp_SecureHash={secure_hash}"


def verify_vnpay_response(query_params: dict, hash_secret: str = "") -> Tuple[bool, Optional[str], Optional[int]]:
    """
    Xác thực chữ ký phản hồi / IPN của VNPay.
    Trả về: (is_valid, order_id, response_code)
    """
    hash_secret = hash_secret or os.environ.get("VNPAY_HASH_SECRET", "")
    vnp_params = {k: v for k, v in query_params.items() if k.startswith("vnp_")}
    received_hash = vnp_params.pop("vnp_SecureHash", None)
    vnp_params.pop("vnp_SecureHashType", None)

    if not received_hash or not hash_secret:
        # Trong chế độ test không secret
        order_id = query_params.get("vnp_TxnRef")
        code = query_params.get("vnp_ResponseCode")
        return (code == "00"), order_id, 0 if code == "00" else 99

    sorted_params = sorted(vnp_params.items())
    query_string = urllib.parse.urlencode(sorted_params)
    calculated_hash = hmac.new(
        hash_secret.encode("utf-8"),
        query_string.encode("utf-8"),
        hashlib.sha512
    ).hexdigest()

    is_valid = calculated_hash.lower() == str(received_hash).lower()
    order_id = query_params.get("vnp_TxnRef")
    response_code = query_params.get("vnp_ResponseCode")

    return is_valid and (response_code == "00"), order_id, 0 if response_code == "00" else int(response_code or 99)


# ══════════════════════════════════════════════════════════════════════════════
# 4. CỔNG MOMO & ZALOPAY
# ══════════════════════════════════════════════════════════════════════════════

def verify_momo_signature(data: dict, secret_key: str) -> bool:
    """Xác thực chữ ký IPN từ MoMo."""
    secret_key = secret_key or os.environ.get("MOMO_SECRET_KEY", "")
    if not secret_key:
        return data.get("resultCode") == 0

    partner_code = data.get("partnerCode", "")
    order_id = data.get("orderId", "")
    request_id = data.get("requestId", "")
    amount = data.get("amount", "")
    order_info = data.get("orderInfo", "")
    order_type = data.get("orderType", "")
    trans_id = data.get("transId", "")
    result_code = data.get("resultCode", "")
    message = data.get("message", "")
    pay_type = data.get("payType", "")
    response_time = data.get("responseTime", "")
    extra_data = data.get("extraData", "")
    signature = data.get("signature", "")

    raw_hash = (
        f"accessKey={data.get('accessKey','')}&amount={amount}&extraData={extra_data}"
        f"&message={message}&orderId={order_id}&orderInfo={order_info}&orderType={order_type}"
        f"&partnerCode={partner_code}&payType={pay_type}&requestId={request_id}"
        f"&responseTime={response_time}&resultCode={result_code}&transId={trans_id}"
    )

    computed = hmac.new(secret_key.encode("utf-8"), raw_hash.encode("utf-8"), hashlib.sha256).hexdigest()
    return computed == signature and int(result_code or -1) == 0


# ══════════════════════════════════════════════════════════════════════════════
# 5. BỘ ĐIỀU PHỐI DUYỆT TỰ ĐỘNG (Universal Webhook Dispatcher)
# ══════════════════════════════════════════════════════════════════════════════

def process_payment_webhook(gateway: str, payload: dict) -> Dict[str, Any]:
    """
    Nhận thông điệp thanh toán từ bất kỳ cổng nào (PayOS / VNPay / MoMo / ZaloPay),
    xác thực tính hợp lệ và tự động duyệt đơn + cấp license tức thì cho khách.
    """
    gateway = gateway.lower()
    order_id = None
    is_success = False

    if gateway == "payos":
        checksum_key = os.environ.get("PAYOS_CHECKSUM_KEY", "")
        if verify_payos_webhook(payload, checksum_key):
            data = payload.get("data", {})
            order_id = str(data.get("orderCode") or data.get("description") or "")
            is_success = True
        elif payload.get("code") == "00" or payload.get("success"):
            # Chế độ test
            data = payload.get("data", {})
            order_id = str(data.get("orderCode") or "")
            is_success = True

    elif gateway == "vnpay":
        is_success, order_id, _ = verify_vnpay_response(payload)

    elif gateway in ("momo", "zalopay"):
        secret_key = os.environ.get(f"{gateway.upper()}_SECRET_KEY", "")
        if verify_momo_signature(payload, secret_key):
            order_id = payload.get("orderId")
            is_success = True

    else:
        # Generic webhook fallback
        order_id = payload.get("order_id") or payload.get("orderId") or payload.get("ma_don")
        if order_id and (payload.get("status") in ("PAID", "SUCCESS", "COMPLETED") or payload.get("success")):
            is_success = True

    if is_success and order_id:
        order = mp.get_order(str(order_id))
        if order:
            if order["trang_thai"] == "cho_duyet":
                res = mp.approve_order(str(order_id), operator=f"webhook_{gateway}")
                return {
                    "ok": True,
                    "order_id": order_id,
                    "status": "approved",
                    "license_details": res
                }
            return {
                "ok": True,
                "order_id": order_id,
                "status": "already_approved",
                "message": "Đơn hàng này đã được kích hoạt trước đó."
            }

    return {
        "ok": False,
        "order_id": order_id,
        "message": "Xác thực thanh toán thất bại hoặc đơn hàng không tồn tại."
    }
