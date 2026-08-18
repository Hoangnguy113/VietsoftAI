# -*- coding: utf-8 -*-
"""Kiem thu toan bo may chu quan tri + he thong 1 phien."""
import os, sys, shutil, tempfile, json, time, pathlib

TMP = tempfile.mkdtemp(prefix="ngantest_")
os.environ["NGAN_DATA_DIR"] = TMP
os.environ["NGAN_SESSION_TIMEOUT"] = "6"     # rut ngan de test kip
os.environ["NGAN_HEARTBEAT_SECONDS"] = "2"

APP = str(pathlib.Path(__file__).resolve().parent.parent)
sys.path.insert(0, APP); sys.path.insert(0, APP + "/core")
os.chdir(APP)

import config, core, license_manager as lic, sessions as ss
from app import app

PASS, FAIL = [], []
def ck(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("  [OK]   " if cond else "  [FAIL] ") + name + (("  -> " + str(extra)) if extra and not cond else ""))

print("\n=== 1. KHOI TAO CSDL ===")
ck("CSDL nam trong thu muc test", str(lic.DB_PATH).startswith(TMP), lic.DB_PATH)
ck("Chua co tai khoan nao", not lic.has_any_user())

r = lic.bootstrap_admin("admin", "matkhau123", "Quan Tri")
ck("Tao admin dau tien", r.get("ok"), r)
ck("bootstrap lan 2 bi tu choi", not lic.bootstrap_admin("admin2","x123456").get("ok"))

r = lic.create_account("khach1", "matkhau1", "Khach So 1", plan="trial3", operator="admin")
ck("Tao tai khoan khach", r.get("ok"), r)

print("\n=== 2. CHU KY BAN QUYEN ===")
u = lic.get_user("khach1")
ck("Doc duoc tai khoan khach", u is not None)
ck("Chu ky HMAC hop le", lic.verify_user_signature(u))
ck("Con han su dung", not u["is_expired"], u.get("expires_at"))

c = app.test_client()

print("\n=== 3. API DANG NHAP ===")
r = c.post("/api/auth/login", json={"username":"khach1","password":"sai","machine":"PC-A"})
ck("Sai mat khau -> 401", r.status_code == 401, r.status_code)

r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-A"})
ck("Dang nhap dung -> 200", r.status_code == 200, r.get_json())
d1 = r.get_json(); tok_a = d1.get("session_token")
ck("Nhan duoc session_token", bool(tok_a))
ck("Tra ve thong tin goi", d1["user"]["plan"] == "trial3", d1["user"])

print("\n=== 4. DIEM DANH ===")
r = c.post("/api/auth/heartbeat", json={"session_token": tok_a})
ck("Heartbeat may A -> 200", r.status_code == 200, r.get_json())
r = c.post("/api/auth/heartbeat", json={"session_token": "token-bia-dat"})
ck("Token gia -> 409", r.status_code == 409)

print("\n=== 5. MAY THU 2 DANG NHAP -> BI TU CHOI HAN ===")
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-B"})
ck("May B -> 409 IN_USE", r.status_code == 409, r.get_json())
d = r.get_json()
ck("Bao ro may nao dang giu", d.get("holder",{}).get("machine") == "PC-A", d.get("holder"))
ck("Co dong ho dem nguoc free_in_sec", int(d.get("holder",{}).get("free_in_sec",0)) > 0, d.get("holder"))
r = c.post("/api/auth/heartbeat", json={"session_token": tok_a})
ck("May A VAN chay binh thuong", r.status_code == 200)

print("\n=== 6. KHONG CON DUONG LACH BANG force ===")
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-B","force":True})
ck("May B gui force=true -> VAN 409", r.status_code == 409, r.get_json())
ck("Khong cap ma phien cho B", not (r.get_json() or {}).get("session_token"))
r = c.post("/api/auth/heartbeat", json={"session_token": tok_a})
ck("May A khong he bi da ra", r.status_code == 200, r.get_json())

print("\n=== 6b. CHINH MAY DO MO LAI (trung ma may) ===")
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1",
                                    "machine":"PC-A","hwid":"HWID-PC-A"})
ck("May chua tung khai ma may -> van bi chan", r.status_code == 409, r.get_json())
c.post("/api/auth/logout", json={"session_token": tok_a})
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1",
                                    "machine":"PC-A","hwid":"HWID-PC-A"})
ck("Dang nhap lai kem ma may -> 200", r.status_code == 200, r.get_json())
tok_a = r.get_json().get("session_token")
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1",
                                    "machine":"PC-A","hwid":"HWID-PC-A"})
ck("Trung ma may -> chiem lai phien ngay", r.status_code == 200, r.get_json())
ck("Duoc danh dau reclaimed", bool(r.get_json().get("reclaimed")), r.get_json())
tok_b = r.get_json().get("session_token")

print("\n=== 7. THOAT DUNG CACH ===")
c.post("/api/auth/logout", json={"session_token": tok_b})
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-C"})
ck("Sau logout, may C vao NGAY khong phai cho", r.status_code == 200, r.status_code)
tok_c = r.get_json().get("session_token")

print("\n=== 8. PHIEN CHET TU GIAI PHONG (chong khoa tai khoan) ===")
print(f"  ... cho {config.SESSION_TIMEOUT + 2} giay de mo phong may khach mat dien")
time.sleep(config.SESSION_TIMEOUT + 2)
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-D"})
ck("Phien chet -> may D vao duoc, KHONG bi khoa", r.status_code == 200, r.status_code)
r = c.post("/api/auth/heartbeat", json={"session_token": tok_c})
ck("Token cu het hieu luc", r.status_code == 409)

print("\n=== 9. KHOA TAI KHOAN -> CAT PHIEN ===")
tok_d = None
r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-D2"})
if r.status_code != 200:            # phien cua PC-D con song -> tra suat truoc
    ss.revoke_all("khach1", ss.R_LOGOUT)
    r = c.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-D2"})
tok_d = r.get_json().get("session_token")
lic.set_active("khach1", False, operator="admin")
r = c.post("/api/auth/heartbeat", json={"session_token": tok_d})
ck("Tai khoan bi khoa -> heartbeat 409", r.status_code == 409, r.get_json())
lic.set_active("khach1", True, operator="admin")

print("\n=== 10. TRANG QUAN TRI WEB ===")
w = app.test_client()
r = w.get("/", follow_redirects=False)
ck("Chua dang nhap -> chuyen ve /login", r.status_code == 302 and "/login" in r.headers.get("Location",""))
r = w.post("/login", data={"username":"admin","password":"matkhau123"}, follow_redirects=False)
ck("Admin dang nhap web -> 302", r.status_code == 302, r.status_code)
for path, name in [("/","Tong quan"),("/accounts","Tai khoan"),("/accounts/create","Tao tai khoan"),
                   ("/sessions","Phien dang chay"),("/history","Lich su"),("/plans","Bang gia"),
                   ("/branding","Gioi thieu"),("/security","Bao mat")]:
    r = w.get(path)
    ck(f"Trang {name} ({path})", r.status_code == 200, r.status_code)

print("\n=== 11. THAO TAC TU TRANG QUAN TRI ===")
r = w.post("/accounts/action", data={"act":"extend_days","username":"khach1","days":"30"}, follow_redirects=True)
ck("Cong 30 ngay", r.status_code == 200)
u2 = lic.get_user("khach1")
ck("Han da tang", u2["days_left"] > u["days_left"], f"{u['days_left']} -> {u2['days_left']}")
ck("Chu ky van hop le sau gia han", lic.verify_user_signature(u2))

ss.revoke_all("khach1", ss.R_LOGOUT)          # tra suat truoc, luat moi khong cho ep
r = w.post("/api/auth/login", json={"username":"khach1","password":"matkhau1","machine":"PC-F"})
tok_f = r.get_json().get("session_token")
r = w.post("/accounts/action", data={"act":"kick","username":"khach1"}, follow_redirects=True)
ck("Admin da tai khoan tu web", r.status_code == 200)
r = w.post("/api/auth/heartbeat", json={"session_token": tok_f})
ck("May bi admin da -> 409 ADMIN", r.status_code==409 and r.get_json().get("reason")=="ADMIN", r.get_json())

print("\n=== 12. API PHU ===")
ck("/api/health", c.get("/api/health").status_code == 200)
ck("/api/license/plans", c.get("/api/license/plans").status_code == 200)
ck("/api/branding", c.get("/api/branding").status_code == 200)
ck("404 API tra JSON", c.get("/api/khong-co").get_json() is not None)

print("\n=== 13. BAO CAO CHIA SE TAI KHOAN ===")
rep = ss.sharing_report(hours=24, min_machines=2)
ck("Phat hien khach1 dung nhieu may", any(x["username"]=="khach1" for x in rep), rep)

print("\n" + "="*64)
print(f"  KET QUA: {len(PASS)} DAT / {len(FAIL)} HONG")
if FAIL:
    for f in FAIL: print("   HONG:", f)
print("="*64)
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if FAIL else 0)
