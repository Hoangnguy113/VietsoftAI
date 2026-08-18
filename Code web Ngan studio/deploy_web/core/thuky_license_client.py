#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
thuky_license_client.py — MODULE XÁC THỰC BẢN QUYỀN THƯ KÝ AI QUA WEB
======================================================================
Dành riêng cho ứng dụng THƯ KÝ AI (desktop / local Python app):
- Đăng nhập xác thực với máy chủ VietSoft AI / plasformngan.site
- Điểm danh (heartbeat) định kỳ theo `heartbeat_seconds`
- Hỗ trợ lưu vé bản quyền offline (offline grace period)
- Đăng xuất giải phóng phiên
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
PRODUCT_CODE = "thu-ky-ai"
APP_VERSION = "2.0.0"


def get_hardware_id() -> str:
    """Tạo mã phần cứng định danh máy tính (HWID)."""
    raw = f"{platform.node()}-{platform.machine()}-{platform.processor()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24].upper()


def get_machine_label() -> str:
    """Tên nhận diện máy tính."""
    try:
        return socket.gethostname()[:40]
    except Exception:
        return "PC-Windows"


class ThuKyLicenseClient:
    def __init__(self, server_url: str = DEFAULT_SERVER_URL):
        self.server_url = server_url.rstrip("/")
        self.session_token: Optional[str] = None
        self.user_data: Dict[str, Any] = {}
        self.heartbeat_seconds = 20
        self.session_timeout = 60
        self.offline_grace_days = 1
        self._hb_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.on_kick_callback: Optional[Callable[[], None]] = None

    def login(self, username: str, password: str) -> Dict[str, Any]:
        """
        Đăng nhập với máy chủ VietSoft AI.
        Gọi endpoint: POST /api/auth/login kèm `product_code=thu-ky-ai`.
        """
        url = f"{self.server_url}/api/auth/login"
        payload = {
            "username": username.strip(),
            "password": password,
            "product_code": PRODUCT_CODE,
            "machine": get_machine_label(),
            "hwid": get_hardware_id(),
            "app_version": APP_VERSION,
        }
        
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": f"ThuKyAI/{APP_VERSION}"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as res:
                body = json.loads(res.read().decode("utf-8"))
                if body.get("ok"):
                    self.session_token = body.get("session_token")
                    self.user_data = body.get("user", {})
                    self.heartbeat_seconds = body.get("heartbeat_seconds", 20)
                    self.session_timeout = body.get("session_timeout", 60)
                    self.offline_grace_days = body.get("offline_grace_days", 1)
                    self._start_heartbeat()
                return body
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                return err_data
            except Exception:
                return {"ok": False, "reason": f"HTTP_{e.code}", "message": f"Lỗi máy chủ ({e.code})"}
        except Exception as e:
            return {"ok": False, "reason": "NET_ERROR", "message": f"Không thể kết nối máy chủ xác thực: {e}"}

    def _start_heartbeat(self):
        self._stop_event.clear()
        self._hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self._hb_thread.start()

    def _heartbeat_loop(self):
        while not self._stop_event.wait(self.heartbeat_seconds):
            if not self.session_token:
                break
            url = f"{self.server_url}/api/auth/heartbeat"
            payload = {
                "session_token": self.session_token,
                "product_code": PRODUCT_CODE,
            }
            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json", "User-Agent": f"ThuKyAI/{APP_VERSION}"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=8) as res:
                    body = json.loads(res.read().decode("utf-8"))
                    if not body.get("ok"):
                        if self.on_kick_callback:
                            self.on_kick_callback()
                        break
            except urllib.error.HTTPError as e:
                # 409: Bị đẩy do hết hạn hoặc phiên bị thu hồi
                if e.code == 409 and self.on_kick_callback:
                    self.on_kick_callback()
                break
            except Exception:
                # Mất mạng tạm thời -> tiếp tục thử trong vòng grace period
                pass

    def logout(self) -> None:
        """Đăng xuất và kết thúc phiên làm việc."""
        self._stop_event.set()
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
            self.user_data = {}
