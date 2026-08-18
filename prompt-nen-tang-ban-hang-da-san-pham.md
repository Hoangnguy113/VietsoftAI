# PROMPT: Nền tảng bán hàng & xác thực đa sản phẩm (dựa trên plasformngan.site)

## 1. NHIỆM VỤ
Tôi cần xây dựng một hệ thống "mẹ" (nền tảng bán hàng & quản lý tài khoản đa sản phẩm),
bao trùm bên ngoài trang plasformngan.site hiện có (module xác thực/quản lý cho sản phẩm
NGÂN STUDIO). Mục tiêu: cho phép tôi bán và quản lý nhiều phần mềm/dự án khác nhau
(không chỉ NGÂN STUDIO) trên cùng một nền tảng, dùng chung cơ chế xác thực và quản trị
tập trung. Người dùng cuối là khách mua phần mềm; người quản trị là tôi/đội của tôi.

Gồm 2 phần:
- Frontend cho người dùng: xem sản phẩm, chọn gói, mua hàng, quản lý tài khoản/license
  của mình.
- Backend quản trị: quản lý sản phẩm, gói giá, đơn hàng, tài khoản/license đã cấp, và
  xác thực (cấp phép sử dụng) cho từng phần mềm.

## 2. BỐI CẢNH
- Trang hiện tại: https://plasformngan.site/ — module xác thực/quản lý tài khoản cho
  sản phẩm NGÂN STUDIO (phần mềm sản xuất video AI), xác thực license theo mã máy (HWID),
  gói giá theo thời hạn (3 ngày dùng thử, 1 tháng, 3 tháng, 1 năm, vĩnh viễn), bán hàng
  thủ công qua chuyển khoản + Zalo, admin xác nhận và cấp tài khoản trong 5 phút.
- Trang này SẼ ĐƯỢC GIỮ NGUYÊN, không viết lại — hệ thống mới xây dựng bên ngoài, bao
  trùm nó như một trong nhiều sản phẩm được quản lý.
- Nơi triển khai (deploy): https://id.tenten.vn/ — hosting Tenten, chạy trên cPanel qua
  Passenger WSGI (Flask). Công nghệ cần TƯƠNG THÍCH shared hosting cPanel (không đề xuất
  Node.js/Docker/stack cần quyền root trừ khi xác nhận đang dùng gói VPS/Cloud).
- Danh sách sản phẩm hiện có: [CẦN BỔ SUNG thêm nếu có sản phẩm khác ngoài 2 sản phẩm
  dưới đây]

### 2B. BỐI CẢNH KỸ THUẬT HIỆN CÓ (theo báo cáo tối ưu hệ thống 01–02/08/2026)
- Máy chủ web + bản quyền: `deploy_web/app.py` (Flask), chạy trên cPanel qua
  `passenger_wsgi.py`, đã deploy tại hosting Tenten. CSDL MySQL với cơ chế tự thêm cột
  khi khởi động (`core/mysql_compat.py` → `_them_cot_thieu()`, đọc từ `core/schema_mysql.sql`
  — CHỈ THÊM cột, KHÔNG BAO GIỜ tự xoá/sửa cột sẵn có).
- Cơ chế phiên đăng nhập ĐÃ CÓ: 1 tài khoản = 1 phiên sống (`session_token`, heartbeat,
  `SESSION_TIMEOUT`, `SINGLE_SESSION_STRICT` trong `config.py`). Máy thứ 2 hiện đang bị
  CHẶN CỨNG, trả về lỗi 409 IN_USE — kể cả khi gửi `force=true`. **Hành vi này sẽ được
  thay đổi, xem mục 6B.**
- Phân quyền ĐÃ CÓ: vai "Quản lý" (không có quyền mặc định, admin tích từng việc trong
  12 chức năng), phạm vi kiểu đại lý (chỉ thấy khách do chính mình tạo), chặn 3 lớp
  (giao diện / đường dẫn / biểu mẫu).
- Sản phẩm hiện có 2:
  a) **NGÂN STUDIO** — đã tích hợp đầy đủ với hệ thống xác thực web này (`license_client`,
     `login_gate`, `session_guard`).
  b) **Thư ký AI (ThuKyAI)** — HIỆN CHƯA XÁC THỰC QUA WEB. App desktop chạy hoàn toàn
     offline, đăng nhập cục bộ mặc định `admin/admin`, không gọi bất kỳ API nào của
     plasformngan.site. Cần bổ sung `license_client` tương tự NganStudio để sản phẩm
     này xác thực qua web.
- Trang quản trị đã cho phép thêm sản phẩm mới, nhưng cơ chế hiện tại thiết kế quanh
  MỘT sản phẩm — cần tổng quát hoá thành N sản phẩm.

## 3. KỸ NĂNG
- TRƯỚC KHI BẮT ĐẦU CODE: đọc file `CLAUDE.md` (nếu có trong dự án) để lấy ngữ cảnh, quy
  ước code, các quyết định đã có từ trước — không giả định lại từ đầu nếu file này đã có
  thông tin. Nếu chưa có `CLAUDE.md`, tạo một file để ghi lại các quyết định kiến trúc
  quan trọng của dự án này cho các phiên làm việc sau.
- Dùng skill "frontend-design" cho toàn bộ phần giao diện (cả trang người dùng và trang
  quản trị): xây dựng bảng màu, typography, layout riêng cho dự án này — tránh giao diện
  mẫu rập khuôn kiểu AI. Bản sắc thiết kế phù hợp ngành phần mềm sáng tạo nội dung AI,
  hướng tới người dùng Việt Nam, cảm giác chuyên nghiệp, đáng tin cậy (vì liên quan tới
  thanh toán và tài khoản).
- Nếu cần xuất tài liệu đặc tả kỹ thuật đi kèm, dùng skill docx/xlsx tương ứng.

## 4. MỨC ĐỘ NỖ LỰC
Đây là dự án khó, nhiều bước, quan trọng — hãy làm hết khả năng, ưu tiên kiến trúc rõ
ràng, dễ mở rộng thêm sản phẩm mới sau này mà không phải sửa lại toàn bộ hệ thống.

## 5. HÀNH ĐỘNG
- Claude tự quyết định: cấu trúc database, cách tổ chức code, chi tiết thiết kế giao diện.
- Claude PHẢI hỏi lại tôi trước khi: chọn cổng thanh toán online cụ thể, hoặc trước khi
  giả định cơ chế bán hàng/gói giá cho các sản phẩm tôi chưa mô tả rõ.

## 6. PHẠM VI
- Giai đoạn đầu ưu tiên xây khung hệ thống: danh mục sản phẩm, quản lý gói giá, quản lý
  đơn hàng, quản lý tài khoản/license đa sản phẩm, đăng nhập khách hàng — chưa cần tính
  năng nâng cao (đại lý, OEM, chiết khấu...) ngay.
- Cơ chế bán hàng: hỗ trợ CẢ HAI hình thức — thủ công (chuyển khoản, admin xác nhận) VÀ
  tự động (thanh toán online, tự cấp tài khoản) — chọn theo TỪNG sản phẩm.
- Không tự thêm tính năng ngoài phạm vi trên nếu tôi chưa yêu cầu.

### 6B. THAY ĐỔI CẦN LÀM: XÁC THỰC ĐA SẢN PHẨM

**a) Bảng "products" (mới)** — mỗi sản phẩm (NganStudio, ThuKyAI, sản phẩm sau này...)
có mã riêng (`product_code`), tên, trạng thái bật/tắt bán.

**b) Bảng "account_product_licenses" (mới hoặc mở rộng bảng license hiện có)** — một tài
khoản có thể sở hữu license cho NHIỀU sản phẩm cùng lúc, MỖI sản phẩm có hạn dùng riêng
(gói/giá bán theo từng sản phẩm là độc lập). Không gộp hạn dùng của các sản phẩm vào một
mốc chung.

**c) PHẠM VI "1 PHIÊN": áp dụng Ở CẤP TÀI KHOẢN**, không phải cấp sản phẩm — một tài
khoản dù đang dùng sản phẩm nào, trên máy nào, hệ thống chỉ coi là "đang online" ở MỘT
nơi. Mọi sản phẩm đều gọi chung một API xác thực/heartbeat của web này (giống cách
NganStudio đang làm). Cơ chế session hiện có (`deploy_web/core/sessions.py`) vốn đã theo
dõi theo tài khoản nên tái dùng được, không cần xây lại từ đầu — chỉ cần sửa HÀNH VI khi
phát hiện trùng phiên (xem mục d).

**d) HÀNH VI KHI PHÁT HIỆN TRÙNG PHIÊN (đã chốt — thay thế cơ chế chặn cứng cũ):**

Luồng xử lý:
1. Máy thứ nhất (A) đang có phiên sống (đã đăng nhập, đang gửi heartbeat đều).
2. Máy thứ hai (B) đăng nhập cùng tài khoản trong khi A vẫn còn sống.
   → KHÔNG chặn B ngay. Đồng thời:
   - Ghi log sự kiện "trùng phiên" (account, thời điểm, thông tin máy A và B).
   - Gửi cảnh báo tới người dùng (hiển thị trên giao diện của A: "tài khoản đang được
     dùng nơi khác") và tới admin (mục `/sessions`).
   - Bắt đầu đếm ngược **30 GIÂY** kể từ lúc phát hiện trùng phiên.
3. Trong 30 giây ân hạn:
   - Nếu máy A tự dừng (đóng app / hết heartbeat) → B trở thành phiên chính thức duy
     nhất, không cần khoá gì thêm.
   - Nếu cả A và B vẫn còn gửi heartbeat sau khi hết 30 giây (cả hai vẫn đang thực sự
     dùng song song) → **HỆ THỐNG TỰ ĐỘNG KHOÁ PHIÊN CỦA MÁY A** (máy đăng nhập trước):
     huỷ `session_token` của A, lần gọi API/heartbeat tiếp theo từ A nhận lỗi buộc đăng
     xuất (ép logout). B tiếp tục hoạt động bình thường.
   - Đây là khoá PHIÊN của máy A (ép đăng xuất), KHÔNG PHẢI khoá toàn bộ tài khoản — tài
     khoản vẫn dùng được, chỉ máy A bị đẩy ra.
4. Ghi log đầy đủ sự kiện (máy nào bị đẩy ra, lúc nào) để admin xem lại ở `/history` hoặc
   mục cảnh báo riêng — phục vụ phát hiện chia sẻ tài khoản lặp lại nhiều lần (dữ liệu để
   sau này quyết định khoá hẳn tài khoản nếu tái diễn nhiều lần).
5. Ngưỡng 30 giây và hành vi (đẩy máy vào trước) đưa thành CẤU HÌNH trong `config.py`
   (kiểu `SINGLE_SESSION_STRICT` hiện có), không hard-code.

Lưu ý kỹ thuật: cơ chế đếm 30 giây cần chạy độc lập với heartbeat interval hiện tại — nên
kiểm tra `HEARTBEAT_SECONDS` hiện có có nhỏ hơn 30 giây không, để đảm bảo phát hiện kịp
trong cửa sổ ân hạn (nếu đang là 30s hoặc hơn, cần giảm xuống, ví dụ 10s).

**e) TÍCH HỢP ThuKyAI:** viết module `license_client` cho ThuKyAI (tham khảo cách
NganStudio đã làm — `license_manager.py`, `login_gate`, `session_guard` là bản chép
nguyên văn giữa client và server để tránh lệch). Bỏ đăng nhập cục bộ `admin/admin` mặc
định, chuyển sang xác thực qua API chung của web này.

## 7. PHÂN CÔNG
a) Đọc `CLAUDE.md` (nếu có) + xác nhận công nghệ nền, môi trường hosting
b) Thiết kế database & kiến trúc tổng thể (sản phẩm, gói giá, đơn hàng, tài khoản/license
   đa sản phẩm, người dùng quản trị)
c) Thiết kế giao diện (skill frontend-design) — bảng màu, type, layout riêng cho dự án
d) Trang quản trị (admin): CRUD sản phẩm, gói giá, duyệt đơn hàng thủ công, xem/khoá tài
   khoản, thống kê doanh thu, mục cảnh báo trùng phiên
e) Trang người dùng: danh sách sản phẩm, trang chi tiết/mua hàng, khu vực quản lý tài
   khoản cá nhân (xem license của từng sản phẩm)
f) Cơ chế xác thực/license dùng chung cho nhiều sản phẩm, tích hợp được với
   plasformngan.site hiện tại và với ThuKyAI
g) Cơ chế phát hiện & xử lý trùng phiên (mục 6B.d): log, cảnh báo, đếm 30 giây, tự khoá
   phiên máy A
h) Thanh toán: luồng thủ công trước, luồng tự động sau (khi đã chọn được cổng thanh toán)

### 7B. MỞ RỘNG PHÂN QUYỀN CHO ĐA SẢN PHẨM
- Vai "Quản lý" hiện chỉ có phạm vi theo khách hàng tự tạo. Khi có nhiều sản phẩm, cân
  nhắc thêm phạm vi theo SẢN PHẨM (một người quản lý chỉ được giao bán/quản lý một số
  sản phẩm nhất định) — áp dụng đúng nguyên tắc 3 lớp chặn đã có (giao diện / đường dẫn /
  biểu mẫu).
- Bảng "products" cần có cột phụ trách hoặc bảng liên kết `account_manager–product` để
  biết ai được giao sản phẩm nào.

## 8. BẰNG CHỨNG
Trước khi báo hoàn thành mỗi phần, xác minh: code chạy được trên môi trường hosting mục
tiêu (tương thích shared hosting cPanel), không lỗi, và các luồng chính hoạt động đúng:
mua hàng thủ công, mua hàng tự động, admin duyệt đơn, khách xem license của từng sản
phẩm, phát hiện trùng phiên → cảnh báo → tự khoá máy A sau 30 giây nếu cả hai vẫn hoạt
động, ThuKyAI xác thực được qua web.

## 9. KÝ ỨC
Ghi lại vào `CLAUDE.md`:
- Các quyết định kiến trúc quan trọng (vì sao chọn công nghệ/cấu trúc database này, ràng
  buộc từ hosting Tenten...).
- Hệ thống đã đổi từ "chặn cứng máy thứ 2" sang "cảnh báo 30 giây rồi tự khoá máy vào
  trước" — để các lần code sau không vô tình khôi phục lại hành vi cũ.
- Danh sách các file dùng chung giữa client và server (đã biết: `sessions.py`,
  `license_manager.py`, `security_core.py`, các template `public_*.html`) — bất kỳ thay
  đổi nào ở các file này PHẢI đồng bộ cả hai bên, dùng lại công cụ
  `tools_chay_thu_dong_bo_web_va_server.py` đã có để kiểm tra khớp.

## 10. ĐIỂM KIỂM TRA
Dừng lại hỏi tôi khi: cần chọn cổng thanh toán cụ thể, khi công nghệ nền/gói hosting
không rõ để tích hợp, khi danh sách sản phẩm/gói giá của ThuKyAI chưa đủ để thiết kế
bảng `account_product_licenses`, hoặc khi phát hiện xung đột giữa cơ chế phiên hiện có
và yêu cầu mới (mục 6B.d) mà không thể tái dùng code cũ một cách an toàn.

## 11. BÁO CÁO
Báo cáo ngắn gọn (đã làm gì, phần nào chạy được) trước, chi tiết kỹ thuật sau nếu tôi hỏi.

## 12. THÔNG TIN CẦN TÔI BỔ SUNG TRƯỚC KHI BẮT ĐẦU
- ThuKyAI hiện bán như thế nào (thủ công hay tự động), gói giá ra sao, để thiết kế bảng
  `account_product_licenses` đúng với thực tế bán hàng.
- Loại hosting Tenten đang dùng: shared hosting (cPanel) hay VPS/Cloud? (đã biết đang
  chạy Flask qua Passenger WSGI trên cPanel — xác nhận lại nếu có thay đổi)
- Danh sách các sản phẩm khác dự kiến bán thêm sau này (tên + mô tả ngắn), nếu có.
- Cổng thanh toán online muốn dùng (VD: VNPay, Momo, ZaloPay, PayOS...) — nếu chưa chốt,
  Claude sẽ đề xuất khi tới bước đó.
