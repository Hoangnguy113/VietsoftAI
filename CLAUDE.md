# CLAUDE.md — Ghi chú kiến trúc dự án VietSoft AI

> File này ghi lại các quyết định kiến trúc quan trọng để các phiên làm việc sau không
> phải hỏi lại hoặc đoán lại từ đầu. Cập nhật file này mỗi khi có quyết định mới.

## Dự án này là gì

VietSoft AI: nền tảng bán hàng & quản lý tài khoản/license đa sản phẩm, bao trùm bên
ngoài hệ thống `plasformngan.site` hiện có (module xác thực cho NGÂN STUDIO). Kế hoạch
đầy đủ: `tai-lieu/ke-hoach-nen-tang-ban-hang-da-san-pham.md` (kiến trúc backend/DB/admin)
và `tai-lieu/ke-hoach-vietsoft-ai.md` + `tai-lieu/ke-hoach-nang-cap-giao-dien-v2.md`
(đặc tả giao diện storefront tĩnh).

## Ràng buộc cứng, không được vi phạm

1. **Hosting: shared hosting cPanel của Tenten** (`id.tenten.vn`), chạy qua Passenger
   WSGI. Không có quyền root, không cài Docker/Node ở tầng server. Công nghệ backend
   phải chạy được trong ràng buộc này.
2. **`plasformngan.site` / thư mục `Code web Ngan studio` GIỮ NGUYÊN, không viết lại.**
   Đây là hệ thống đang chạy thật cho NGÂN STUDIO (đăng nhập, dashboard công cụ xử lý
   video, admin quản trị, trang giới thiệu/bán hàng, API `/api/auth/*`, `/api/tasks/*`,
   `/api/admin/*`, WebSocket `/ws/progress`). Việc cần làm là **bao trùm và tổng quát
   hoá** hệ thống này thành nhiều sản phẩm, không phải xây lại.
3. **Công nghệ nền: Python/Flask + Jinja2, deploy qua `passenger_wsgi.py`.** Đã xác nhận
   qua đọc mã nguồn thật (`public_base.html` dùng `{% block %}`, `url_for()`; JS gọi
   `/api/...`). **Quyết định: tiếp tục dùng Flask cho toàn bộ nền tảng mới, không chuyển
   sang PHP/MySQL thuần dù đây là gợi ý ban đầu của chủ dự án.** Lý do: Flask đã chạy ổn
   định trên đúng hosting này; tài khoản/license/phiên đăng nhập phải dùng chung một cơ
   chế xác thực xuyên suốt mọi sản phẩm (yêu cầu "1 tài khoản = 1 phiên ở cấp tài khoản")
   — tách làm hai ngôn ngữ backend sẽ phải đồng bộ session giữa hai hệ thống, rủi ro cao
   hơn nhiều so với lợi ích. MySQL (không phải SQLite) vẫn dùng đúng như hiện tại, tương
   thích cPanel bình thường.
4. **Giao diện tách hai tầng, không trộn màu:**
   - Tầng bán hàng/storefront/tài khoản khách hàng (trang tổng, trang sản phẩm, khu vực
     "tài khoản của tôi", trang quản trị bán hàng mới) dùng **design system VietSoft AI**:
     nền tối, vàng đồng `#E8B54B` + xanh lơ `#4FD1D9`, font Be Vietnam Pro — xem đặc tả
     đầy đủ ở `tai-lieu/ke-hoach-vietsoft-ai.md` mục 3.
   - Tầng công cụ vận hành của riêng NGÂN STUDIO (`dashboard.html`, `admin.html` trong
     `Code web Ngan studio`) **giữ nguyên bảng màu tím/hồng hiện tại của nó**, không đổi
     theo design system mới. Đây là hai lớp giao diện khác mục đích (bán hàng vs vận
     hành phần mềm), không cần đồng bộ màu.
5. **Không tự chọn cổng thanh toán cụ thể.** Chủ dự án muốn hỗ trợ cả thủ công (chuyển
   khoản, admin duyệt) và tự động (VNPay, Momo, ZaloPay, PayOS) — thiết kế lớp trừu tượng
   `payment_gateway` cho phép bật/tắt từng cổng theo từng sản phẩm, chưa tích hợp API
   thật của cổng nào cho tới khi có thông tin merchant.
6. **Danh sách sản phẩm không hardcode.** Sản phẩm quản lý qua bảng `products` + trang
   quản trị, không sửa code khi thêm sản phẩm mới (đúng nguyên tắc đã đặt ra từ
   `ke-hoach-vietsoft-ai.md` mục 2.1: "Không sửa vietsoft.css, không sửa index.html").

## Cơ chế phiên đăng nhập (đã đọc trực tiếp mã nguồn thật `deploy_web/`, đây là sự thật)

> **Sửa lại so với bản ghi trước đó (v1)**: bản ghi cũ mô tả cơ chế "cảnh báo 30 giây rồi
> tự khoá máy vào trước", lấy từ `prompt-nen-tang-ban-hang-da-san-pham.md` mục 6B.d — đó
> chỉ là một **đề xuất viết trong tài liệu prompt**, KHÔNG phải hành vi thật đang chạy.
> Đọc thẳng `deploy_web/config.py` và `deploy_web/core/sessions.py` (nguồn thật, có ghi
> chú "CHỐT ngày 01/08/2026") cho kết quả khác hẳn — chép lại đúng dưới đây.

- **Phạm vi "1 phiên" áp dụng ở CẤP TÀI KHOẢN** (đúng như mục tiêu ban đầu) — một tài
  khoản dù dùng sản phẩm nào, trên máy nào, hệ thống chỉ coi là "đang online" ở một nơi.
- **`SINGLE_SESSION_STRICT = True` là mặc định và ĐÃ CHỐT (01/08/2026): máy thứ 2 bị TỪ
  CHỐI THẲNG, không có đường nào khác.** Không cảnh báo, không đếm ngược, không tự động
  đẩy máy vào trước ra, không có tham số `force` (bị cố tình bỏ qua). `POST
  /api/auth/login` từ máy thứ 2 trả về `409 {reason:"IN_USE", holder:{...}}` ngay lập
  tức. Chỉ khi máy đang giữ phiên (máy A) tự thoát phần mềm, hoặc phiên của nó hết hạn vì
  không gửi heartbeat quá `SESSION_TIMEOUT` giây (mặc định 60s = 3 nhịp heartbeat 20s bị
  lỡ), thì máy khác mới đăng nhập được.
  - Ngoại lệ duy nhất: đúng máy đó (trùng HWID) mở lại phần mềm sau khi treo/crash thì
    được "reclaim" phiên ngay, không phải chờ.
  - Có cờ `SINGLE_SESSION_STRICT=False` (không khuyến khích, tắt qua biến môi trường) để
    quay về hành vi cũ hơn nữa — không phải hành vi 30 giây, mà là kiểu cũ "hỏi rồi đẩy
    máy 1 ra". **Không dùng cờ này trừ khi chủ dự án yêu cầu rõ ràng.**
- Khi thiết kế nền tảng đa sản phẩm: **tái dùng nguyên xi cơ chế này**, chỉ tổng quát hoá
  để một tài khoản có thể có `expires_at` riêng cho từng sản phẩm — KHÔNG được sửa lại
  logic phiên/heartbeat/single-session đã chốt ở trên dưới bất kỳ hình thức nào.
- File dùng chung giữa client và server cho cơ chế này (đã xác nhận đường dẫn thật):
  `deploy_web/core/sessions.py`, `deploy_web/core/license_manager.py`,
  `deploy_web/core/security_core.py`, `deploy_web/templates/public_*.html`. Thay đổi các
  file này phải đồng bộ cả hai phía (client license_client.py và server).

## Vị trí mã nguồn thật &amp; một phát hiện quan trọng cần chủ dự án xác nhận

- **Backend thật đang chạy** (license + admin server): `Code web Ngan studio/deploy_web/`
  — Flask, deploy qua `passenger_wsgi.py`, DB SQLite cục bộ (`data/ngan_video.db`) hoặc
  MySQL qua `NGAN_DB_NAME`. Route thật (đọc từ `app.py`): `/api/health`,
  `/api/auth/login|heartbeat|logout|redeem`, `/api/license/plans`, `/api/branding`,
  `/api/site/content`, cùng cụm trang quản trị server-render Jinja2: `/setup`, `/login`,
  `/overview`, `/accounts` (+`/accounts/create`), `/sessions`, `/history`, `/phan-quyen`,
  `/plans`, `/branding`, `/security`, `/gioi-thieu`, `/dieu-khoan`. Theme admin thật:
  `deploy_web/static/css/admin.css` — nền tối trung tính, accent tím `#7c5cff` + xanh
  ngọc `#00d0a0`, bố cục sidebar, KHÔNG phải giao diện tím/hồng của `admin.html` ở thư
  mục gốc (xem dưới).
- **CHƯA RÕ / CẦN HỎI LẠI**: các file ở thư mục gốc `Code web Ngan studio/index.html`,
  `dashboard.html`, `admin.html`, `js/api.js`, `js/app.js`, `js/admin.js`,
  `js/websocket.js` gọi một loạt endpoint **không tồn tại ở đâu trong mã nguồn được cung
  cấp**: `/api/tasks/*`, `/api/execution-mode`, `/ws/progress`, `/api/admin/*` (REST đầy
  đủ CRUD accounts/plans/devices/revenue), `/api/auth/telegram-link`. Đã tìm toàn bộ cây
  thư mục `Code web Ngan studio/`, không thấy file Python nào định nghĩa các route này.
  `js/api.js` còn kỳ vọng `/api/auth/login` trả về trường `token` (JWT) để làm Bearer
  header, trong khi `deploy_web/app.py` thật chỉ trả `session_token`, không có `token`.
  → Nhóm file này (đặc biệt `dashboard.html` — giao diện công cụ xử lý video thật của
  NGÂN STUDIO) **có vẻ là một bản dựng UI riêng, chưa nối với `deploy_web` đang chạy
  thật**, hoặc phần backend xử lý video nằm ở một dự án khác chưa được cung cấp. Đã hỏi
  lại chủ dự án — câu trả lời là "`https://plasformngan.site/` để nguyên không sửa"
  (2026-08-18), tức xác nhận lại KHÔNG đụng `deploy_web/`, nhưng CHƯA xác nhận riêng
  nhóm file `dashboard.html`/`admin.html`/`js/*.js` này chạy ở đâu. **Coi nhóm file này
  là ngoài phạm vi cho tới khi có xác nhận riêng** — không dùng làm căn cứ thiết kế,
  không giả định nó "chạy được sẵn, chỉ việc nhúng vào".

## Trạng thái tích hợp từng sản phẩm

| Sản phẩm | Auth qua web chung? | Việc còn thiếu |
|---|---|---|
| NGÂN STUDIO | Có, đầy đủ (`license_client`, `login_gate`, `session_guard`) | Tổng quát hoá license sang đa sản phẩm (`product_code`) |
| THƯ KÝ AI | **Chưa** — desktop app chạy offline, đăng nhập cục bộ `admin/admin` | Viết module `license_client` mới cho Thư Ký AI (mã nguồn app tại `D:\DEV\Ghi am V2`), bỏ đăng nhập cục bộ mặc định |

## Sự cố đã xảy ra trong quá trình làm việc (để tránh lặp lại)

- 2026-08-18: thư mục `web/` (toàn bộ storefront tĩnh v1.0) bị xoá nhầm khỏi đĩa giữa
  phiên làm việc, đã được chủ dự án khôi phục từ Recycle Bin/backup. Bài học: dự án này
  **không phải git repository** — không có lưới an toàn version control. Cân nhắc đề
  xuất `git init` sớm để có thể hoàn tác khi cần.
