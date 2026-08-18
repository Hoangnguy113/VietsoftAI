#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wsgi_app.py — CUA VAO WSGI THAT SU CUA UNG DUNG
===============================================

VI SAO KHONG DUNG TEN passenger_wsgi.py
---------------------------------------
Trong cPanel -> Setup Python App, o o "Application startup file" ta khai bao
ten tep khoi dong. cPanel se TU SINH DE len file `passenger_wsgi.py` mot doan
trung gian dang:

        wsgi = imp.load_source('wsgi', '<ten tep khoi dong>')
        application = wsgi.application

Neu ta khai bao chinh `passenger_wsgi.py` lam tep khoi dong thi doan tren tro
NGUOC VE CHINH NO -> nap lai vo han -> ung dung khong khoi dong duoc, va may
chu web (LiteSpeed) lui ve phuc vu tep tinh, sinh ra loi 404 hoac liet ke thu
muc rat kho doan nguyen nhan.

Vi vay: giu ten RIENG cho tep khoi dong (`wsgi_app.py`) va de cPanel tu quan
ly `passenger_wsgi.py`.

CAI DAT
-------
cPanel -> Setup Python App -> ung dung `plasformngan`:
        Application startup file : wsgi_app.py
        Application Entry point  : application
Roi bam Save va Restart.

CHAY THU TRUC TIEP TREN VPS/MAY THAT
------------------------------------
        python wsgi_app.py
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Dua thu muc ung dung va core/ vao duong dan tim module
for _p in (str(BASE_DIR), str(BASE_DIR / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Mot so goi cPanel chay ung dung voi thu muc lam viec khac -> ep ve dung cho,
# neu khong cac duong dan tuong doi (templates/, data/) se tro sai cho.
try:
    os.chdir(str(BASE_DIR))
except Exception:
    pass

from app import app as application   # noqa: E402  cPanel doc bien nay


if __name__ == "__main__":
    application.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
