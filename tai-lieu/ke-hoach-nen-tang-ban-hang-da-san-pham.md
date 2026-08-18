# VIETSOFT AI — Kế hoạch nền tảng bán hàng &amp; quản lý tài khoản/license đa sản phẩm

> Kế hoạch kiến trúc (chưa code). Nối tiếp `ke-hoach-vietsoft-ai.md` (giao diện storefront
> tĩnh, đã build) và `ke-hoach-nang-cap-giao-dien-v2.md` (bổ sung nội dung/bố cục).
> Tài liệu này cộng thêm **tầng backend + database + quản trị** để storefront tĩnh có
> chỗ bán hàng thật, dùng chung với hệ thống NGÂN STUDIO đang chạy tại
> `https://plasformngan.site/`.
>
> Phiên bản: 3.1 · Ngày: 18/08/2026 · Quyết định kiến trúc tóm tắt tại `CLAUDE.md`
>
> **Đổi so với bản 3.0**: bản 3.0 suy đoán kiến trúc qua frontend JS. Bản này đọc thẳng
> mã nguồn Flask thật tại `Code web Ngan studio/deploy_web/` (`app.py`, `config.py`,
> `core/schema_mysql.sql`, `core/sessions.py`) — sửa lại toàn bộ phần API/database/phiên
> đăng nhập cho khớp sự thật, không suy đoán nữa.

---

## 0. TÓM TẮT MỘT PHÚT

Xây một hệ thống "mẹ": bán và quản lý **nhiều phần mềm** trên cùng một tài khoản khách
hàng, một cơ chế xác thực, một trang quản trị — bao trùm bên ngoài
`https://plasformngan.site/` hiện có (đang chạy thật cho NGÂN STUDIO) chứ không viết lại
nó, đúng như chủ dự án đã xác nhận: **"để nguyên không sửa."**

Hệ thống thật hiện tại là **Flask + Jinja2 + SQLite/MySQL**, chỉ quản lý MỘT sản phẩm
(NGÂN STUDIO) — bảng `users` có sẵn cột `plan`/`expires_at`/`license_key` ngay trên dòng
tài khoản, ngầm định một tài khoản chỉ có một gói duy nhất. Việc phải làm: **thêm** một
lớp license đa sản phẩm bên cạnh (không sửa cột cũ), thêm sản phẩm/gói/đơn hàng, thêm khu
vực "tài khoản của tôi" và trang quản trị mở rộng — mọi thứ cộng thêm, không đụng vào
logic đang chạy.

---

## 1. RÀNG BUỘC ĐÃ CHỐT

| Hạng mục | Đã chốt |
|---|---|
| Hosting | Shared hosting cPanel, Tenten (`id.tenten.vn`), qua Passenger WSGI |
| Công nghệ nền | Flask (Python) + MySQL/SQLite — xác nhận qua đọc mã nguồn thật |
| `https://plasformngan.site/` | **"Để nguyên không sửa"** (xác nhận trực tiếp từ chủ dự án) — không đổi 1 dòng code trong `deploy_web/`, chỉ đọc để bao trùm |
| Cơ chế phiên đăng nhập | **Giữ nguyên tuyệt đối** — xem mục 2, đây là phần dễ làm hỏng nhất nếu đụng vào |
| Danh sách sản phẩm | Không hardcode — quản lý qua bảng `products` + trang quản trị |
| Thanh toán | Thủ công (đã có, tổng quát hoá đa sản phẩm) VÀ tự động (VNPay/Momo/ZaloPay/PayOS, tích hợp API thật sau khi có thông tin merchant) — làm cả hai, không phân kỳ trước/sau |
| Giao diện | Ba tầng tách biệt — xem mục 6 |

---

## 2. CƠ CHẾ PHIÊN ĐĂNG NHẬP THẬT (đọc từ `deploy_web/config.py` + `core/sessions.py`)

**Xác nhận lại với chủ dự án, đúng 100%:**

> Máy thứ 2 bị từ chối thẳng (409 IN_USE), không cảnh báo, không đếm ngược, không có
> tham số force — chỉ khi máy 1 tự thoát hoặc hết heartbeat 60 giây thì máy khác mới
> vào được.

Chi tiết kỹ thuật (để Giai đoạn B code đúng, không suy đoán lại):

- `SINGLE_SESSION_STRICT = True` mặc định, biến môi trường `NGAN_SINGLE_SESSION_STRICT`.
  Chốt ngày 01/08/2026, có ghi chú thẳng trong code "không có nút đẩy máy kia ra, không
  có tham số force".
- `HEARTBEAT_SECONDS = 20` (client gọi `/api/auth/heartbeat` mỗi 20 giây),
  `SESSION_TIMEOUT = 60` (phiên không điểm danh quá 60 giây bị coi là chết).
- Ngoại lệ duy nhất: đúng máy đó (trùng HWID) mở lại sau khi treo/crash được "reclaim"
  phiên ngay lập tức, không phải chờ hết timeout.
- `OFFLINE_GRACE_DAYS = 1`: máy khách được dùng tối đa 1 ngày ở chế độ ngoại tuyến bằng
  "vé" lưu cục bộ; khi online lại phải báo cáo `offline_runs` để hệ thống đối chiếu chồng
  lấn thời gian giữa hai máy (`core/sessions.py: offline_overlap_report`).
- **Quyết định thiết kế cho nền tảng đa sản phẩm: phạm vi "1 phiên" áp dụng ở cấp tài
  khoản** — dùng lại NGUYÊN VẸN bảng `sessions` hiện có, không tách phiên theo sản phẩm.
  Một tài khoản đang mở NGÂN STUDIO trên máy A thì cũng không đăng nhập Thư Ký AI được
  trên máy B — đúng tinh thần "1 tài khoản = 1 nơi online" đã chốt.
- **Tuyệt đối không sửa `core/sessions.py`, `core/security_core.py`, các route
  `/api/auth/*` trong `app.py`.** Nếu Thư Ký AI cần gọi các route này (mục 8), chỉ thêm
  tham số mới có giá trị mặc định giữ nguyên hành vi cũ cho client NGÂN STUDIO hiện tại,
  không đổi chữ ký hay logic đã có.

---

## 3. KHẢO SÁT HỆ THỐNG HIỆN CÓ (đọc trực tiếp `Code web Ngan studio/deploy_web/`)

### 3.1 Route thật đang chạy (đọc từ `app.py`)

```
API JSON (may khach NGAN STUDIO goi):
  GET  /api/health                  con song, heartbeat_seconds, session_timeout, so phien
  POST /api/auth/login              {username,password,machine,hwid,app_version,offline_runs}
                                     -> {session_token,user,heartbeat_seconds,...} | 401/403/409
  POST /api/auth/heartbeat          {session_token} -> {ok,days_left,beats} | 409 KICKED/EXPIRED/DISABLED
  POST /api/auth/logout             {session_token}
  POST /api/auth/redeem             {username,code} — doi ma kich hoat/ma khan cap
  GET  /api/license/plans           danh sach goi dang ban
  GET  /api/branding                noi dung thuong hieu (b.*)
  GET  /api/site/content            branding + plans + legal_version trong 1 lan goi

Trang cong khai (Jinja2, server-render):
  GET  /gioi-thieu                  = public_intro.html
  GET  /dieu-khoan                  = public_legal.html

Trang quan tri (Jinja2, server-render, dang nhap qua session cookie Flask):
  /setup  /login  /overview  /accounts (+ /accounts/create)  /sessions  /history
  /phan-quyen  /plans  /branding  /security
```

**KHÔNG có** `/api/tasks/*`, `/api/execution-mode`, `/ws/progress`, `/api/admin/*` (REST
JSON đầy đủ), `/api/auth/telegram-link` ở bất kỳ đâu trong mã nguồn được cung cấp — dù
các file `dashboard.html`, `admin.html`, `js/api.js`, `js/app.js`, `js/websocket.js`,
`js/admin.js` ở thư mục gốc `Code web Ngan studio/` (ngoài `deploy_web/`) có gọi các
route này. Đã hỏi lại, chủ dự án trả lời "để nguyên không sửa" cho `plasformngan.site` —
hiểu là: **không đụng gì tới `deploy_web/` đang chạy thật; nhóm file gọi API không tồn
tại kể trên coi như NGOÀI PHẠM VI của kế hoạch này**, không giả định nó đã chạy được,
không nhúng vào storefront cho tới khi có xác nhận riêng nó chạy ở đâu.

### 3.2 Database thật (đọc từ `core/schema_mysql.sql`)

```
users              tai khoan khach hang + admin. CHUA CO khai niem da san pham:
                    plan/expires_at/license_key nam THANG tren dong user (1 user = 1 goi).
                    Cot dang dung: id, username, password_hash, display_name, telegram_id,
                    is_active, role, plan, license_key, activated_at, expires_at, note,
                    signature (HMAC), max_devices, phone, email, last_login, login_count,
                    total_paid, created_by, perms.

plans              goi gia. code (PK), name, days, price, color, icon, descr, sort_order,
                    enabled. Ngam dinh CHI CO GOI CUA NGAN STUDIO, khong co product_code.

license_history     lich su gia han/thanh toan: user_id, username, action, plan, days,
                    amount, old_expires, new_expires, operator, note, created_at.

app_config          key-value MEDIUMTEXT — noi dung branding/gioi thieu/dieu khoan
                    (b.app_name, b.intro_title, b.buy_guide, b.bank_info... da thay dung
                    trong public_intro.html mà tôi đọc trước đó).

devices             may da kich hoat — GIU LAI CHO TUONG THICH BAN CU, comment trong
                    schema noi ro "khong con dung" (khoa theo HWID da doi sang khoa theo
                    phien o bang sessions).

sessions            phien dang song, dung InnoDB khoa theo dong. Xem muc 2.

offline_runs        nhat ky chay ngoai tuyen, dung phat hien chia se tai khoan.
```

Toàn bộ bảng trên **giữ nguyên, không sửa cột, không sửa logic**. Cơ chế nâng cấp có sẵn
(`core/mysql_compat.py` → chỉ thêm cột, không xoá/sửa) là khuôn mẫu bắt buộc theo khi
thêm bất kỳ cột mới nào.

---

## 4. THIẾT KẾ DATABASE ĐA SẢN PHẨM (chỉ thêm, không sửa bảng cũ)

### 4.1 Bảng mới

```
products
  product_code      PK, vd "ngan-studio", "thu-ky-ai"
  ten                tên hiển thị
  danh_muc            "San xuat video AI" / "Tro ly van phong"
  mau_nhan_dien        mã hex, khớp ke-hoach-vietsoft-ai.md mục 3.2
  trang_thai            dang_ban / tam_an / sap_ra_mat
  ho_tro_thu_cong        bool
  ho_tro_tu_dong          bool
  tao_luc

user_product_licenses                  (bảng MỚI — tương đương account_product_licenses
                                         trong kế hoạch trước, đổi tên khớp bảng `users`
                                         thật thay vì bảng "accounts" tưởng tượng)
  id                PK
  user_id            FK -> users.id
  product_code       FK -> products
  ma_goi_hien_tai      FK -> plans.code (dùng chung bảng plans hiện có, xem mục 4.2)
  het_han_luc          định dạng VARCHAR(30) 'YYYY-MM-DD HH:MM:SS' — GIỮ ĐÚNG kiểu chuỗi
                       như `users.expires_at` thật (không đổi sang DATETIME, lý do đã ghi
                       sẵn trong schema thật: so sánh chuỗi trực tiếp trong code cũ)
  trang_thai            hoat_dong / het_han / bi_khoa
  UNIQUE (user_id, product_code)      -- mỗi tài khoản 1 license đang hoạt động / sản phẩm

  Đường đi dữ liệu cho NGÂN STUDIO: giữ nguyên `users.plan`/`users.expires_at` làm nguồn
  sự thật (client cũ, `deploy_web` cũ đọc thẳng cột này, không đổi). Khi tài khoản đó mua
  thêm Thư Ký AI, ghi vào `user_product_licenses` — KHÔNG đụng `users.plan`. Với sản phẩm
  hoàn toàn mới sau này, cũng luôn ghi vào bảng mới này, `users.plan/expires_at` coi như
  "hạn dùng của riêng NGÂN STUDIO, vì lý do lịch sử" — ghi rõ comment này trong code.

orders
  id                PK
  ma_don             mã hiển thị cho khách, vd VS-20260818-0001
  user_id            FK -> users.id, NULL nếu khách chưa có tài khoản (tạo tài khoản khi
                      admin duyệt đơn thủ công lần mua đầu)
  product_code       FK -> products
  ma_goi              FK -> plans.code
  so_tien
  phuong_thuc         chuyen_khoan / vnpay / momo / zalopay / payos
  trang_thai            cho_duyet / da_duyet / tu_dong_thanh_cong / huy / hoan_tien
  ghi_chu_admin
  tao_luc / duyet_luc / duyet_boi

payment_gateway_config
  id                PK
  product_code       FK -> products, null = áp dụng toàn nền tảng
  cong               vnpay / momo / zalopay / payos
  bat                 bool
  cau_hinh             JSON (merchant id, secret... điền khi có thông tin thật)
```

### 4.2 Bảng cũ, chỉ thêm cột (không đổi ý nghĩa cột hiện có)

```
plans   + product_code VARCHAR(50) DEFAULT 'ngan-studio'
        -- toàn bộ dòng đang có tự động thuộc về ngan-studio (đúng thực tế), gói của
        -- sản phẩm mới thêm dòng mới với product_code tương ứng. PRIMARY KEY `code`
        -- hiện tại là toàn cục — CẦN đổi PK thành (product_code, code) hoặc đặt ràng
        -- buộc UNIQUE(product_code, code) để hai sản phẩm có thể cùng dùng mã gói
        -- "1-thang" mà không đụng nhau. Đây là thay đổi cấu trúc, không phải chỉ thêm
        -- cột — đánh dấu rủi ro cần kiểm thử kỹ ở Giai đoạn B (mục 9), KHÔNG được làm
        -- khi `plans` đang có dữ liệu thật mà chưa backup.

license_history + product_code VARCHAR(50) DEFAULT 'ngan-studio'
```

`users`, `sessions`, `devices`, `offline_runs`, `app_config` — **không đổi gì**, không
thêm cột, không sửa. Nội dung branding đa sản phẩm (mô tả riêng từng sản phẩm) dùng khoá
tiền tố mới trong `app_config` (vd `product.thu-ky-ai.intro_title`) thay vì đổi cấu trúc
bảng — bảng này vốn là key-value nên không cần đổi schema.

---

## 5. API MỚI CẦN BỔ SUNG

Nguyên tắc: route cũ (`/api/auth/*`, `/api/license/plans`, `/api/branding`,
`/api/site/content`) **giữ nguyên endpoint và hợp đồng dữ liệu**, chỉ thêm tham số mới có
giá trị mặc định để không đổi hành vi với client NGÂN STUDIO hiện tại (client cũ không
gửi tham số mới → chạy y như bây giờ).

```
Đăng nhập (mở rộng có kiểm soát):
  POST /api/auth/login    thêm tham số tuỳ chọn `product_code` (mặc định "ngan-studio"
                          nếu không gửi — giữ nguyên hành vi cũ 100%). Khi có
                          product_code khác, kiểm license ở user_product_licenses thay
                          vì users.plan/expires_at.
  POST /api/auth/heartbeat, /logout    không đổi — phiên vẫn ở cấp tài khoản, không cần
                          biết đang dùng sản phẩm nào.

Danh mục sản phẩm (khách xem, MỚI hoàn toàn):
  GET  /api/products                        danh sách sản phẩm đang bán + gói giá
  GET  /api/products/{ma}                   chi tiết 1 sản phẩm

Đơn hàng (MỚI hoàn toàn):
  POST /api/orders                          tạo đơn (thủ công: chờ duyệt; tự động: trả
                                             về link/QR thanh toán cổng tương ứng)
  GET  /api/orders/{ma_don}                  khách tra cứu trạng thái đơn của mình
  POST /api/payments/webhook/{cong}          webhook callback VNPay/Momo/ZaloPay/PayOS,
                                             verify chữ ký riêng từng cổng

Tài khoản của tôi (MỚI, cần đăng nhập bằng session cookie hoặc token hiện có):
  GET  /api/account/licenses                 license của tôi, TỪNG sản phẩm kèm hạn dùng
  GET  /api/account/orders                   lịch sử đơn hàng của tôi

Quản trị mới (theo đúng khuôn Jinja2 server-render sẵn có, KHÔNG dựng JSON API SPA mới —
xem lý do ở mục 6):
  /quan-tri/san-pham          CRUD products (trang mới, thêm vào nav sidebar admin.css)
  /quan-tri/goi-gia           CRUD plans, mở rộng trang `/plans` sẵn có để lọc theo sản
                              phẩm thay vì thay thế
  /quan-tri/don-hang          danh sách + duyệt/huỷ đơn (trang mới)
  Trang `/accounts` sẵn có: thêm cột "license theo sản phẩm" đọc từ
  user_product_licenses, không đổi cách hiển thị license NGÂN STUDIO hiện tại (vẫn đọc
  users.plan/expires_at như cũ).
```

---

## 6. GIAO DIỆN — BA TẦNG, KHÔNG TRỘN MÀU

| Tầng | Trang | Design system |
|---|---|---|
| Storefront (khách chưa mua) | `web/index.html`, `web/san-pham/*.html` (đã có) | VietSoft AI — nền tối, vàng đồng/xanh lơ |
| Tài khoản của tôi (khách đã mua) | Mới: `/tai-khoan` | VietSoft AI — cùng bộ token |
| **Trang quản trị bán hàng mới** (`/quan-tri/san-pham`, `/quan-tri/don-hang`...) | Mới, nhưng **kế thừa đúng theme admin thật đang có**: `deploy_web/static/css/admin.css` (nền `#0f1117`, accent tím `#7c5cff` + xanh ngọc `#00d0a0`, sidebar). Lý do đổi so với kế hoạch trước: đây là admin THẬT đang chạy, thêm trang mới lệch theme sẽ tạo cảm giác chắp vá; theme này vốn đã tối giản, không phải kiểu "AI slop" cấm trong ke-hoach-vietsoft-ai.md, không cần thay | `deploy_web/static/css/admin.css` |
| Console vận hành NGÂN STUDIO (nếu/khi xác nhận có backend thật) | Không chạm tới cho tới khi rõ ràng | Ngoài phạm vi mục 3.1 |

Route `/quan-tri/*` là trang **mới thêm vào `app.py` của `deploy_web`** (thêm route, thêm
2 file Jinja2 template mới trong `templates/`, kế thừa `base.html` sẵn có để tự động có
sidebar/nav/theme đúng) — đây là "thêm", không phải "sửa" các route/trang hiện có.

---

## 7. LUỒNG MUA HÀNG

### 7.1 Thủ công

```
Khách chọn sản phẩm + gói trên storefront
  -> POST /api/orders (phuong_thuc=chuyen_khoan) -> order "cho_duyet"
  -> Khách chuyển khoản, nhắn Zalo kèm mã đơn
  -> Admin vào /quan-tri/don-hang duyệt đơn
  -> Nếu product_code = "ngan-studio": tạo/gia hạn user theo ĐÚNG logic cũ trong
     license_manager.py (users.plan/expires_at), không đi qua bảng mới.
  -> Nếu product_code khác: ghi/gia hạn user_product_licenses, tạo user mới nếu cần
     (dùng chung bảng `users`, chỉ không đụng cột plan/expires_at của user đó).
```

### 7.2 Tự động (VNPay / Momo / ZaloPay / PayOS)

```
Khách chọn cổng tự động -> POST /api/orders (phuong_thuc=<cong>) -> trả link/QR
  -> Khách thanh toán -> cổng gọi POST /api/payments/webhook/{cong}
  -> Verify chữ ký -> nếu hợp lệ: order.trang_thai = "tu_dong_thanh_cong", tự cấp/gia hạn
     license (cùng nhánh logic như duyệt thủ công ở trên, chỉ khác người kích hoạt là
     webhook thay vì admin)
```

Chưa tích hợp API thật của cổng nào — cần thông tin merchant khi tới bước này (đăng ký
tài khoản doanh nghiệp ở từng cổng, lấy API key/secret). Kiến trúc đã chừa sẵn chỗ cắm.

---

## 8. TÍCH HỢP THƯ KÝ AI

Thư Ký AI hiện không có kết nối web nào — desktop app chạy offline, đăng nhập cục bộ
`admin/admin`. Việc cần làm (đụng tới mã nguồn tại `D:\DEV\Ghi am V2`, phiên làm việc
riêng, ngoài phạm vi `D:\DEV\Thiet-ke-web`):

1. Viết module `license_client` cho Thư Ký AI, **gọi đúng nguyên văn** `/api/auth/login`
   (kèm `product_code=thu-ky-ai`), `/api/auth/heartbeat`, `/api/auth/logout` đã có —
   không cần route mới, chỉ cần backend chấp nhận tham số `product_code` (mục 5).
2. Bỏ đăng nhập cục bộ mặc định `admin/admin`.
3. Áp dụng đúng cơ chế "1 tài khoản = 1 nơi online" mô tả ở mục 2 — không viết logic
   phiên riêng cho Thư Ký AI, dùng chung phiên với NGÂN STUDIO ở cấp tài khoản.

---

## 9. GIAI ĐOẠN TRIỂN KHAI

| Giai đoạn | Nội dung | Rủi ro cần lưu ý |
|---|---|---|
| A | Xác nhận kế hoạch này | — |
| B | Backup `deploy_web/data/ngan_video.db` (hoặc DB MySQL thật) trước khi đổi bất kỳ gì. Thêm bảng mới (mục 4.1). Đổi khoá chính `plans` sang `UNIQUE(product_code, code)` — **thao tác rủi ro nhất, làm trên bản sao trước, đối chiếu `tools/self_test*.py` sẵn có (46 bài kiểm thử) chạy lại đủ sau khi đổi** | Vỡ khoá chính đang dùng thật |
| C | API danh mục sản phẩm + đơn hàng thủ công (mục 5) | B |
| D | Trang quản trị mới `/quan-tri/san-pham`, `/quan-tri/don-hang`, mở rộng `/accounts` (mục 6) | C |
| E | Trang "Tài khoản của tôi" `/tai-khoan` | C |
| F | Nối storefront tĩnh (`web/`) vào luồng đặt hàng thật | C, D |
| G | Thanh toán tự động — chờ thông tin merchant từng cổng | F |
| H | Tích hợp Thư Ký AI (mục 8) — phiên làm việc riêng trên `D:\DEV\Ghi am V2` | C |
| — | (Song song, không chặn A-H) Làm rõ trạng thái `dashboard.html`/`admin.html`/`js/*.js` ở thư mục gốc `Code web Ngan studio/` — hỏi lại chủ dự án khi cần dùng tới | — |

---

## 10. RỦI RO

- **Không có version control** — vẫn chưa `git init`. Sau sự cố mất thư mục `web/` vừa
  xảy ra, nên làm việc này trước Giai đoạn B, vì Giai đoạn B đụng tới database thật.
- **Đổi khoá chính bảng `plans`** (mục 4.2) là thay đổi cấu trúc, không phải "chỉ thêm
  cột" như các bảng khác — phải test kỹ, có backup, chạy lại bộ `self_test*.py` sẵn có.
- **`dashboard.html`/`admin.html`/`js/*.js` ở thư mục gốc chưa rõ trạng thái** (mục 3.1) —
  không dùng làm căn cứ thiết kế cho tới khi chủ dự án xác nhận nó chạy ở đâu.
