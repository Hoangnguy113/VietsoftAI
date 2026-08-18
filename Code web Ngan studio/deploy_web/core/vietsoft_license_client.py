#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vietsoft_license_client.py — SDK XÁC THỰC BẢN QUYỀN VÀ CHỐNG CHẠY SONG SONG CHUẨN
==================================================================================
Dùng chung cho TẤT CẢ các phần mềm AI hiện tại và phần mềm mới phát triển thêm:
- NGÂN STUDIO (product_code: 'ngan-studio')
- THƯ KÝ AI (product_code: 'thu-ky-ai')
- Phần mềm 3, 4, 5... (product_code: 'ten-san-pham')

CƠ CHẾ BẢO MẬT & CHỐNG CHẠY SONG SONG (1 TÀI KHOẢN = 1 MÁY ON-LINE):
1. Đăng nhập tạo Phiên (Session) duy nhất kèm mã phần cứng HWID.
2. Luồng Heartbeat chạy ngầm điểm danh mỗi 20 giây.
3. Nếu máy khác đăng nhập tài khoản này -> Phiên máy cũ lập tức bị thu hồi (KICKED).
4. Ngay khi phát hiện bị đẩy hoặc mất quyền, phần mềm gọi `on_kick_callback()` để tự động khóa chức năng hoặc hiển thị thông báo.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Optional

DEFAULT_SERVER_URL = "https://plasformngan.site"


def get_hardware_id() -> str:
    """Tạo mã định danh phần cứng máy tính duy nhất (HWID) từ Mainboard, CPU, Hostname."""
    raw = f"{platform.node()}-{platform.machine()}-{platform.processor()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24].upper()


def get_machine_label() -> str:
    """Lấy tên nhận diện máy tính người dùng."""
    try:
        return socket.gethostname()[:40]
    except Exception:
        return "PC-Windows"


class VietSoftLicenseClient:
    """
    SDK Xác thực bản quyền và Giám sát phiên làm việc thời gian thực.
    
    Cách sử dụng:
    --------------
    client = VietSoftLicenseClient(product_code="thu-ky-ai", server_url="https://plasformngan.site")
    
    # Đăng ký hàm xử lý khi bị máy khác đăng nhập đè lên
    def on_kicked():
        print("Tài khoản của bạn đã được đăng nhập từ một máy tính khác!")
        # Dừng tiến trình xử lý video/ghi âm tại đây
    
    client.on_kick_callback = on_kicked
    
    # Đăng nhập
    res = client.login(username="khachhang01", password="mypassword")
    if res.get("ok"):
        print("Đăng nhập thành công! Hạn dùng:", client.get_expires_at())
    else:
        print("Lỗi đăng nhập:", res.get("message"))
    """

    def __init__(self, product_code: str = "ngan-studio", server_url: str = DEFAULT_SERVER_URL, app_version: str = "3.0.0"):
        self.product_code = product_code
        self.server_url = server_url.rstrip("/")
        self.app_version = app_version
        self.session_token: Optional[str] = None
        self.user_data: Dict[str, Any] = {}
        self.heartbeat_seconds = 20
        self.session_timeout = 60
        self.offline_grace_days = 1
        self._hb_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.on_kick_callback: Optional[Callable[[], None]] = None
        self.is_active = False

    def login(self, username: str, password: str) -> Dict[str, Any]:
        """
        Đăng nhập và mở phiên làm việc mới trên máy chủ.
        """
        url = f"{self.server_url}/api/auth/login"
        payload = {
            "username": username.strip(),
            "password": password,
            "product_code": self.product_code,
            "machine": get_machine_label(),
            "hwid": get_hardware_id(),
            "app_version": self.app_version,
        }
        
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": f"VietSoftApp/{self.product_code}/{self.app_version}"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=12) as res:
                body = json.loads(res.read().decode("utf-8"))
                if body.get("ok"):
                    self.session_token = body.get("session_token")
                    self.user_data = body.get("user", {})
                    self.heartbeat_seconds = body.get("heartbeat_seconds", 20)
                    self.session_timeout = body.get("session_timeout", 60)
                    self.offline_grace_days = body.get("offline_grace_days", 1)
                    self.is_active = True
                    self._start_heartbeat()
                return body
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                return err_data
            except Exception:
                return {"ok": False, "reason": f"HTTP_{e.code}", "message": f"Lỗi phản hồi máy chủ ({e.code})"}
        except Exception as e:
            return {"ok": False, "reason": "NET_ERROR", "message": f"Không thể kết nối máy chủ xác thực: {e}"}

    def _start_heartbeat(self):
        self._stop_event.clear()
        self._hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self._hb_thread.start()

    def _heartbeat_loop(self):
        """Vòng lặp điểm danh ngầm mỗi 20 giây để duy trì phiên và nhận thông báo KICK."""
        while not self._stop_event.wait(self.heartbeat_seconds):
            if not self.session_token:
                break
            url = f"{self.server_url}/api/auth/heartbeat"
            payload = {
                "session_token": self.session_token,
                "product_code": self.product_code,
            }
            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json", "User-Agent": f"VietSoftApp/{self.product_code}"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=8) as res:
                    body = json.loads(res.read().decode("utf-8"))
                    if not body.get("ok"):
                        self.is_active = False
                        if self.on_kick_callback:
                            self.on_kick_callback()
                        break
            except urllib.error.HTTPError as e:
                # Mã lỗi 409 Conflict: Phiên đã bị máy khác đăng nhập đè lên hoặc Admin thu hồi
                if e.code == 409:
                    self.is_active = False
                    if self.on_kick_callback:
                        self.on_kick_callback()
                break
            except Exception:
                # Mất mạng tạm thời -> Vẫn cho phép chạy trong thời gian offline grace
                pass

    def get_expires_at(self) -> str:
        """Lấy ngày giờ hết hạn của bản quyền phần mềm này."""
        return self.user_data.get("expires_at") or self.user_data.get("thoi_han") or "Chưa xác định"

    def logout(self) -> None:
        """Đăng xuất sạch sẽ, trả lại slot máy ngay tức thì."""
        self._stop_event.set()
        self.is_active = False
        if self.session_token:
            url = f"{self.server_url}/api/auth/logout"
            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps({"session_token": self.session_token}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                urllib.request.urlopen(req, timeout=5)
            except Exception:
                pass
            self.session_token = None
