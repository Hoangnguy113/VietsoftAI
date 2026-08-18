#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
passenger_wsgi.py — CUA VAO CHO cPANEL

cPanel chay ung dung Python bang Phusion Passenger. Passenger tim file co ten
DUNG NHU VAY o thu muc goc ung dung, va lay bien ten `application`.

KHONG DOI TEN FILE NAY.

Neu trang bao loi 500, xem log tai:
    ~/logs/<ten-mien>/  hoac  stderr.log trong thu muc ung dung
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Dua thu muc ung dung va core/ vao duong dan tim module
for _p in (str(BASE_DIR), str(BASE_DIR / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Mot so goi cPanel chay Passenger voi thu muc lam viec khac -> ep ve dung cho
try:
    os.chdir(str(BASE_DIR))
except Exception:
    pass

from app import app as application   # noqa: E402  Passenger doc bien nay


# Chay thu truc tiep tren VPS/may that: python passenger_wsgi.py
if __name__ == "__main__":
    application.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
