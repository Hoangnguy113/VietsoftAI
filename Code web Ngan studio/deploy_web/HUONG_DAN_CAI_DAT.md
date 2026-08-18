# HƯỚNG DẪN CÀI ĐẶT — plasformngan.site

Thư mục `deploy_web/` này là **toàn bộ máy chủ**: vừa là trang quản trị web,
vừa là API bản quyền cho phần mềm NganStudio trên máy khách.

Cập nhật 02/08/2026 · Đã chạy **226 mục kiểm thử, 0 hỏng** trước khi bàn giao.

> **Đang cập nhật từ bản cũ lên?** Đọc thẳng **phần 6B — MySQL**. Bản 02/08 có
> thêm hai cột `created_by` và `perms` trong bảng `users`; máy chủ chạy MySQL
> phải nâng cấp lược đồ, nếu không sẽ hỏng chức năng tạo tài khoản.

---

## 1. CHUẨN BỊ (5 phút)

Đăng nhập cPanel, kiểm tra có mục **Setup Python App** không.

- **Có** → làm tiếp bước 2.
- **Không có** → hosting của bạn chỉ chạy PHP, **không chạy được bản này**.
  Cần đổi sang gói có Python, hoặc thuê VPS. Báo lại để tôi hướng dẫn.

---

## 2. TẠO ỨNG DỤNG PYTHON

Vào **cPanel → Setup Python App → Create Application**:

| Ô | Điền |
|---|---|
| Python version | **3.9 trở lên** (chọn bản cao nhất có) |
| Application root | `plasformngan` |
| Application URL | chọn `plasformngan.site` (để trống phần sau) |
| Application startup file | `passenger_wsgi.py` |
| Application Entry point | `application` |

⚠️ **Application root để ngoài `public_html`.** Đặt ngoài thì mã nguồn và cơ sở
dữ liệu không tải trực tiếp qua trình duyệt được.

> Ứng dụng đang chạy trên hosting Tenten dùng thư mục
> `/home/esk4ew57tbjz/plasformngan` với Python 3.10. **Các lệnh phía dưới ghi
> theo đúng thư mục này** — nếu anh đặt tên khác thì thay lại cho khớp.

Bấm **Create**. cPanel sẽ hiện một dòng lệnh dạng
`source /home/xxx/virtualenv/plasformngan/3.10/bin/activate` — **copy giữ lại**,
bước 5 cần.

---

## 3. TẢI MÃ NGUỒN LÊN

**cPanel → File Manager → vào thư mục `plasformngan`** (vừa được tạo).

Nén cả thư mục `deploy_web` thành `.zip` ở máy bạn, Upload lên `plasformngan`, rồi
**Extract**. Kết quả phải thấy `passenger_wsgi.py` **nằm ngay trong `plasformngan/`**,
không lồng thêm một cấp thư mục nữa.

Cấu trúc đúng:

```
plasformngan/
├── passenger_wsgi.py     ← Passenger tìm đúng tên này
├── app.py
├── config.py
├── requirements.txt
├── core/
├── templates/
├── static/
├── tools/
└── data/                 ← CSDL nằm đây
```

---

## 4. PHÂN QUYỀN THƯ MỤC DATA

Trong File Manager, chuột phải `data/` → **Change Permissions** → đặt **755**.

Thư mục này phải ghi được, nếu không sẽ lỗi *"attempt to write a readonly database"*.

---

## 5. CÀI THƯ VIỆN

**cPanel → Terminal** (hoặc SSH), dán lần lượt:

```bash
source /home/xxx/virtualenv/plasformngan/3.10/bin/activate    # dòng đã copy ở bước 2
cd ~/plasformngan
pip install -r requirements.txt
```

Chỉ có 4 thư viện (Flask, Werkzeug, Jinja2, PyMySQL) nên rất nhanh.

Không có Terminal? Dùng **Setup Python App → ô "Configuration files" →
nhập `requirements.txt` → Run Pip Install**.

---

## 6. CHUYỂN DỮ LIỆU CŨ LÊN

Trên máy bạn, tìm file cơ sở dữ liệu — thường ở một trong hai chỗ:

```
%LOCALAPPDATA%\NganStudio\ngan_video.db
D:\Ngan PLAFFOM\data\ngan_video.db
```

Upload file đó vào `plasformngan/data/`, rồi chạy trong Terminal:

```bash
cd ~/plasformngan && python tools/migrate_db.py
```

Kết quả mong đợi:

```
Tong tai khoan     : 3
Tai khoan quan tri : 1  (admin)
[OK] Toan bo chu ky ban quyen hop le tren may chu nay.
```

> **Vì sao chuyển được?** Chữ ký chống sửa dữ liệu sinh từ hằng số cứng trong
> mã nguồn, không dính tới phần cứng máy. Nên chữ ký tạo trên Windows vẫn xác
> minh đúng trên Linux — mật khẩu và hạn dùng của khách giữ nguyên.
> *Đã kiểm chứng bằng chính file `ngan_video.db` của bạn: 3 tài khoản, chữ ký hợp lệ 100%.*

**Chưa có dữ liệu cũ?** Bỏ qua bước này — mở `https://plasformngan.site/setup`
để tạo tài khoản quản trị đầu tiên. Trang đó tự khoá sau khi dùng xong.

---

## 6B. MySQL — KHUYẾN NGHỊ DÙNG TRÊN SHARED HOSTING

### Vì sao nên đổi sang MySQL

Thư mục home trên shared hosting thường gắn qua hệ thống tệp mạng. Ở đó SQLite
hay báo `disk I/O error` hoặc `database is locked` khi nhiều khách điểm danh
cùng lúc. MySQL không dính vấn đề này, lại xem/sửa được bằng phpMyAdmin.

**Không bắt buộc.** Không khai báo gì thì ứng dụng vẫn chạy SQLite như cũ.

### Bước 1 — Tạo cơ sở dữ liệu

**cPanel → MySQL Databases**:

1. *Create New Database*: đặt tên, ví dụ `nganstudio` → cPanel tự thêm tiền tố
   thành `esk4ew57tbjz_nganstudio`.
2. *Add New User*: ví dụ `ngan`, đặt mật khẩu mạnh → thành `esk4ew57tbjz_ngan`.
3. *Add User To Database* → tích **ALL PRIVILEGES** → Make Changes.

**Ghi lại đủ tên có tiền tố** — thiếu tiền tố là không kết nối được.

### Bước 2 — Khai báo cho ứng dụng

**cPanel → Setup Python App → ứng dụng `plasformngan` → Environment variables**:

| Biến | Giá trị |
|---|---|
| `NGAN_DB_HOST` | `localhost` |
| `NGAN_DB_NAME` | `esk4ew57tbjz_nganstudio` |
| `NGAN_DB_USER` | `esk4ew57tbjz_ngan` |
| `NGAN_DB_PASS` | mật khẩu vừa đặt |
| `NGAN_DB_PORT` | `3306` *(không bắt buộc)* |

Bấm **Save** rồi **Restart**.

> Chỉ cần khai `NGAN_DB_NAME` và `NGAN_DB_USER` là ứng dụng tự chuyển sang
> MySQL. Bỏ trống thì quay về SQLite, không phải sửa mã nguồn.

### Bước 3 — Tạo bảng

Ứng dụng **tự tạo bảng khi khởi động**. Muốn chắc chắn hoặc muốn thấy báo cáo
rõ ràng thì chạy:

```bash
source /home/esk4ew57tbjz/virtualenv/plasformngan/3.10/bin/activate
cd ~/plasformngan
pip install -r requirements.txt      # cần PyMySQL
python tools/tao_mysql.py
```

Lệnh này chạy **bao nhiêu lần cũng được**:

- CSDL trống → tạo đủ 7 bảng
- CSDL bản cũ → thêm cột còn thiếu, **giữ nguyên dữ liệu**
- CSDL đã đúng → báo *"không có gì phải làm"*

**Không dùng được Terminal?** Vào phpMyAdmin → chọn CSDL → tab **Import** →
chọn `core/nang_cap_mysql.sql` → **Go**. File này làm đúng việc như trên.

### Bước 4 — Mang dữ liệu cũ lên

Trên máy Windows, chạy:

```
python deploy_web\tools\xuat_du_lieu_mysql.py
```

Nó đọc `ngan_video.db` và sinh một file `.sql` gồm cả cấu trúc lẫn dữ liệu.
Import file đó qua phpMyAdmin → tab **Import**.

> **Mật khẩu và hạn dùng của khách giữ nguyên.** Chữ ký chống sửa dữ liệu sinh
> từ hằng số trong mã nguồn, không dính tới phần cứng, nên chữ ký tạo trên
> Windows vẫn xác minh đúng trên máy chủ Linux/MySQL.

### Bước 5 — Xác nhận

Mở `https://plasformngan.site/api/health`, phải thấy:

```json
{"ok": true, "db_engine": "mysql", "db": "innodb", ...}
```

Còn thấy `"db_engine": "sqlite"` nghĩa là biến môi trường chưa nhận — kiểm tra
lại tên có tiền tố và bấm **Restart**.

### ⚠️ Nâng cấp từ bản trước 02/08/2026

Bảng `users` có thêm `created_by` và `perms` (phân quyền người quản lý).
`CREATE TABLE IF NOT EXISTS` **không đụng đến bảng đã có**, nên phải chạy
`python tools/tao_mysql.py` (hoặc Import `core/nang_cap_mysql.sql`).

Bỏ qua bước này thì tạo tài khoản sẽ lỗi:

```
(1054, "Unknown column 'created_by' in 'field list'")
```

Từ bản 02/08 ứng dụng đã **tự thêm cột lúc khởi động**, nhưng nếu tài khoản
hosting không có quyền `ALTER` thì vẫn phải làm tay bằng phpMyAdmin.

**Khách tạo trước 02/08 chưa có người phụ trách** (`created_by` rỗng) nên chỉ
tài khoản quản trị nhìn thấy. Muốn giao cho một người quản lý thì sửa cột đó
trong phpMyAdmin:

```sql
UPDATE users SET created_by = 'ten_nguoi_quan_ly'
WHERE username IN ('khach1', 'khach2');
```

---

## 7. BẬT HTTPS

**cPanel → SSL/TLS Status → Run AutoSSL** cho `plasformngan.site`.

Đợi cấp xong (vài phút), rồi vào **Setup Python App → Environment variables**,
thêm biến:

```
NGAN_FORCE_HTTPS = 1
```

Bấm **Restart** ứng dụng.

⚠️ Bật biến này **trước khi** có chứng chỉ SSL sẽ làm bạn không đăng nhập được
(cookie chỉ gửi qua HTTPS).

---

## 8. KHỞI ĐỘNG & KIỂM TRA

**Setup Python App → Restart**. Sau đó mở:

| Địa chỉ | Kết quả đúng |
|---|---|
| `https://plasformngan.site/api/health` | JSON `{"ok": true, ...}` |
| `https://plasformngan.site/login` | Trang đăng nhập quản trị |

Đăng nhập bằng tài khoản admin trong cơ sở dữ liệu.

---

## 9. CÁC TRANG QUẢN TRỊ

| Trang | Làm gì |
|---|---|
| 📊 Tổng Quan | Số tài khoản, doanh thu, ai đang online, ai sắp hết hạn |
| 👥 Tài Khoản | Gia hạn, đổi mật khẩu, khoá, đá khỏi máy, xoá |
| ➕ Tạo Tài Khoản | Tạo khách mới kèm kích hoạt gói ngay |
| 🔴 Phiên Đang Chạy | Ai đang mở phần mềm, máy nào, IP nào — đá thủ công được |
| 🧾 Lịch Sử · Doanh Thu | Nhật ký thao tác + doanh thu theo tháng/gói |
| 💳 Bảng Giá | Sửa số ngày và giá từng gói |
| 📢 Giới Thiệu | Nội dung hiện trong phần mềm khách |
| 🛡️ Bảo Mật | Cảnh báo tài khoản bị chia sẻ, thiết bị cũ |

---

## 10. API CHO PHẦN MỀM KHÁCH

| Endpoint | Việc |
|---|---|
| `POST /api/auth/login` | Đăng nhập. Trả `session_token`. **409 `IN_USE`** nếu máy khác đang dùng |
| `POST /api/auth/heartbeat` | Điểm danh mỗi 20 giây. **409 `KICKED`** khi bị đá |
| `POST /api/auth/logout` | Thoát, giải phóng suất ngay |
| `POST /api/auth/redeem` | Đổi mã kích hoạt |
| `GET /api/health` | Kiểm tra server sống |
| `GET /api/license/plans` | Bảng giá |
| `GET /api/branding` | Nội dung giới thiệu |

### Luồng "1 tài khoản = 1 phiên"

```
Máy A đăng nhập  → session_token A
                   ↓ heartbeat mỗi 20 giây → 200 OK
Máy B đăng nhập  → 409 IN_USE  {holder: {machine:"PC-A", idle_sec:12}}
                   → phần mềm hỏi "Vẫn đăng nhập và đẩy máy đó ra?"
                   → gọi lại kèm force=true → 200 OK
Máy A heartbeat  → 409 KICKED → phần mềm tự thoát  (≤ 20 giây)
```

**Chống khoá tài khoản:** phiên không điểm danh quá 60 giây tự hết hiệu lực.
Khách mất điện hay phần mềm treo vẫn đăng nhập lại được bình thường, không cần
bạn can thiệp.

---

## 11. ĐỔI CẤU HÌNH

**Setup Python App → Environment variables** (không sửa `config.py`, để lần
cập nhật sau không bị ghi đè):

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `NGAN_HEARTBEAT_SECONDS` | 20 | Bao lâu điểm danh một lần |
| `NGAN_SESSION_TIMEOUT` | 60 | Mất liên lạc bao lâu thì phiên chết |
| `NGAN_ASK_BEFORE_KICK` | 1 | `1` hỏi xác nhận, `0` đá luôn |
| `NGAN_EMERGENCY_ENABLED` | 1 | Cho phép mã khẩn cấp khi server sập |
| `NGAN_EMERGENCY_HOURS` | 24 | Mã khẩn cấp chạy được bao lâu |
| `NGAN_LOGIN_MAX_FAILS` | 8 | Sai bao nhiêu lần thì chặn IP |
| `NGAN_LOGIN_BLOCK_MINUTES` | 15 | Chặn IP trong bao lâu |
| `NGAN_SINGLE_SESSION_STRICT` | 1 | `1` từ chối hẳn máy thứ 2, `0` quay về lối cũ |
| `NGAN_OFFLINE_GRACE_DAYS` | 1 | Số ngày dùng được bằng vé ngoại tuyến |
| `NGAN_FORCE_HTTPS` | 0 | Bật sau khi có SSL |
| `NGAN_DATA_DIR` | `data/` | Đổi chỗ chứa CSDL (chỉ dùng với SQLite) |
| `NGAN_DB_HOST` | `localhost` | **MySQL** — xem phần 6B |
| `NGAN_DB_NAME` | *(trống)* | **MySQL** — có giá trị là tự chuyển sang MySQL |
| `NGAN_DB_USER` | *(trống)* | **MySQL** |
| `NGAN_DB_PASS` | *(trống)* | **MySQL** |
| `NGAN_DB_PORT` | 3306 | **MySQL** |

Đổi xong phải bấm **Restart**.

---

## 12. KHI GẶP LỖI

| Hiện tượng | Nguyên nhân & cách sửa |
|---|---|
| Lỗi 500 trắng trang | Xem `~/plasformngan/stderr.log`. Thường do chưa `pip install -r requirements.txt` |
| `attempt to write a readonly database` | `data/` chưa có quyền ghi → đặt 755 |
| `disk I/O error` khi tạo bảng | Đã xử lý sẵn: app tự dò chế độ ghi SQLite phù hợp (WAL → TRUNCATE → PERSIST → DELETE). Xem chế độ đang dùng ở `/api/health` mục `db`. Nếu vẫn lỗi thì `data/` không ghi được |
| Đăng nhập xong bị đá về `/login` | Bật `NGAN_FORCE_HTTPS=1` khi chưa có SSL. Tắt đi hoặc cấp SSL |
| `/setup` báo đã có tài khoản | Đúng — dùng `/login` |
| 404 mọi trang | `passenger_wsgi.py` bị lồng sâu một cấp thư mục |
| Khách báo "đang dùng ở máy khác" mà không phải | Vào 🔴 Phiên Đang Chạy → đá phiên đó ra |
| `Unknown column 'created_by'` khi tạo tài khoản | CSDL MySQL còn ở bản cũ → chạy `python tools/tao_mysql.py` (phần 6B) |
| Trang báo "Chưa kết nối được cơ sở dữ liệu" | Sai `NGAN_DB_PASS`, hoặc user chưa được gán ALL PRIVILEGES. Thông báo trên trang ghi rõ lỗi gốc |
| `/api/health` vẫn báo `"db_engine": "sqlite"` | Biến môi trường chưa nhận — thiếu tiền tố tài khoản trong tên CSDL, hoặc chưa bấm Restart |
| Người quản lý không thấy khách nào | Khách tạo trước 02/08 có `created_by` rỗng → xem cuối phần 6B |

---

## 13. VIỆC CÒN LẠI ✅ ĐÃ XONG

Năm việc phía máy khách nêu trong bản bàn giao trước **đã làm xong ngày
01–02/08/2026**: `license_client.py` bỏ gửi mã máy và có `heartbeat()`/`logout()`,
`session_guard.py` điểm danh nền, `login_gate.py` bỏ ô "Mã máy",
`.env` đã trỏ về `plasformngan.site`, và `server.py` (máy chủ nội bộ trong EXE)
đã đồng bộ với bản web này.

Chỉ còn: **đóng gói lại `NganStudio.exe`** bằng `DONG_GOI_VA_GIAO.bat`.

---

## 14. TỰ KIỂM TRA

Chạy lại bộ kiểm thử bất cứ lúc nào (dùng CSDL tạm, không đụng dữ liệu thật):

```bash
cd ~/plasformngan
python tools/self_test.py                  # trang quản trị + API      -> 49/49
python tools/self_test_single_session.py   # 1 tài khoản = 1 luồng     -> 24/24
python tools/self_test_phan_quyen.py       # vai Quản lý & phân quyền  -> 36/36
python tools/self_test_noi_dung.py         # nội dung & pháp lý        -> toàn bộ đạt
python tools/self_test_nang_cap_mysql.py   # nâng cấp CSDL bản cũ      -> 23/23
python tools/self_test_mysql.py            # MySQL thật (cần biến môi trường)
```
