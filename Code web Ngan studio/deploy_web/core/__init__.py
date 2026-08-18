#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core/ — LOP LOI DUNG CHUNG VOI BAN DESKTOP

`license_manager.py` va `security_core.py` trong thu muc nay la BAN SAO NGUYEN
VAN tu ma nguon desktop. Ly do phai giong het:

  * `security_core._master_key()` sinh tu hang so cung trong ma nguon (khong
    dinh gi toi phan cung), nen chu ky HMAC tao tren may ban VAN dung tren may
    chu -> chuyen CSDL cu len duoc, khong mat du lieu.
  * `hash_password()` dung chung mot chuoi muoi -> mat khau khach da dat van
    dang nhap duoc binh thuong.

KHI CAP NHAT: neu sua license_manager.py hay security_core.py ben ban desktop,
phai chep lai vao day, neu khong chu ky se lech nhau.

Ca hai file deu goi `import paths`. Vi vay ta them chinh thu muc nay vao
sys.path de chung tim thay `core/paths.py` (ban rut gon cho may chu).
"""

import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
