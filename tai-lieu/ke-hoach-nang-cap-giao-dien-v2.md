# VIETSOFT AI — Kế hoạch nâng cấp giao diện theo template tham khảo + bổ sung tính năng

> Tài liệu này là bản kế hoạch (chưa code). Sau khi chốt, mới bắt đầu sửa
> `web/index.html`, `web/san-pham/ngan-studio.html`, `web/san-pham/thu-ky-ai.html`.
>
> Phiên bản: 2.0 · Ngày: 18/08/2026 · Nối tiếp: `tai-lieu/ke-hoach-vietsoft-ai.md` (v1.0, đã triển khai)

---

## 0. TÓM TẮT MỘT PHÚT

Trang web VietSoft AI hiện đã có bản v1.0 hoàn chỉnh (3 trang HTML tĩnh, đúng design
system đã chốt: nền tối, vàng đồng + xanh lơ, font Be Vietnam Pro). Yêu cầu lần này gồm
hai việc tách bạch:

1. **Học bố cục từ 3 template TemplateMonster** để trang trông "đủ chất lượng thương mại"
   hơn — thêm chiều sâu bố cục, thêm section còn thiếu — nhưng **không đổi bảng màu,
   không đổi font, không chép nội dung mẫu (lorem ipsum)** của các template đó. Lý do:
   design system hiện tại đã được đặc tả rất kỹ và đúng bản sắc Việt, đổi màu lúc này
   sẽ phá vỡ tính nhất quán đã build.
2. **Bổ sung tính năng thật** của NGÂN STUDIO và THƯ KÝ AI vào đúng trang sản phẩm,
   lấy nguồn từ hai file mô tả sản phẩm đầy đủ:
   - `D:\DEV\Ngan PLAFFOM\Ngan PLAFFOM\TAI_LIEU_QUANG_BA_SAN_PHAM.md` (Ngan Platform / NGÂN STUDIO)
   - `D:\DEV\Ghi am V2\QUANG_BA_SAN_PHAM.md` (Thư Ký AI)

   Hai trang sản phẩm hiện tại chỉ có 3-4 tính năng mỗi trang (bản rút gọn lúc build
   nền móng). Hai file MD trên mô tả 8-9 nhóm tính năng lớn mỗi sản phẩm — phần lớn
   **chưa có trên web**. Đây là phần việc chính, không phải việc trang trí.

---

## 1. PHẠM VI — GIỮ NGUYÊN GÌ, ĐỔI GÌ

### 1.1 Giữ nguyên (không đàm phán, đã chốt ở v1.0)

- Bảng màu, font, bo góc, khoảng cách, quy tắc chuyển động ở `ke-hoach-vietsoft-ai.md`
  mục 3. Nền tối duy nhất, vàng đồng = hành động, xanh lơ = số liệu kỹ thuật.
- Toàn bộ danh sách "Cấm tuyệt đối" (mục 3.1): không tím gradient AI, không quầng neon,
  không 3 thẻ đều hàng ngang, không chữ gradient lớn, không mũi tên cuộn tự chế...
- Cấu trúc thư mục, ràng buộc **HTML/CSS/JS thuần, không build step, không Node**
  (chạy trên cPanel/Passenger WSGI, sau này ghép Jinja2).
- Giá bán 4 gói của từng sản phẩm (mục 5.2 tài liệu v1.0) — **không đổi số**, kể cả khi
  nội dung MD nguồn nói phần mềm gốc "miễn phí license" (xem mục 8 — điểm cần xác nhận).
- Component dùng chung: `.btn`, `.plan`, `.feat-row`, `.rail` testimonial, `.faq`
  accordion, `.steps`, `.cross` bán chéo, `.dock` mobile — tái dùng, không viết lại từ đầu.

### 1.2 Sẽ đổi / bổ sung

- **Nội dung**: mở rộng phần "Phần mềm làm được gì" của cả hai trang sản phẩm từ 3 khối
  lên 10-14 khối, phản ánh đúng và đủ tính năng thật trong hai file MD.
- **Section mới**: một số khối bố cục chưa tồn tại trên web hiện tại nhưng có ích và
  hợp bản sắc (ví dụ: quy trình nhiều bước dạng timeline, bảng so sánh công nghệ AI,
  dải "kết quả" số liệu, khối dành riêng cho đại lý) — lấy cảm hứng bố cục từ 3 template,
  dựng lại bằng đúng token màu/spacing hiện có.
- **Trang tổng**: bổ sung 1-2 khối tăng độ tin cậy (ảnh chụp màn hình thật dạng thư viện,
  khối giới thiệu tác giả/đơn vị) lấy cảm hứng từ phần "portfolio" và "trust" của template
  Techvio, KHÔNG đổi thứ tự 11 section đã chốt ở mục 4 tài liệu v1.0.

---

## 2. KẾT QUẢ KHẢO SÁT 3 TEMPLATE THAM KHẢO

Đã mở thực tế cả 3 link demo (qua iframe nguồn thật, không phải trang bọc của
TemplateMonster) để lấy đúng cấu trúc section, không đoán.

### 2.1 Template #187467 — "Techvio" (áp cho `index.html` — trang tổng)

Multipurpose IT/Business, bố cục cổ điển kiểu agency, nền sáng. Thứ tự section thật:
nav → hero → **lưới 6 dịch vụ có icon** → about + **thanh tiến trình phần trăm** +
badge "24 năm kinh nghiệm" → **2 khối "vì sao chọn / vì sao tin"** dạng 2 cột (ảnh + danh
sách gạch đầu dòng) → **portfolio lọc theo danh mục** + dải 4 số liệu lớn → **carousel
đánh giá khách hàng** → **đội ngũ** → **blog 3 bài** → dải logo "khách hàng tin dùng" →
CTA lớn → **form liên hệ + đăng ký newsletter** → footer 4 cột.

Phần dùng được cho VietSoft AI: mô hình "2 khối vì sao chọn/tin" (đã có ở mục 4.5 v1.0,
giữ nguyên), mô hình portfolio ảnh thật + số liệu lớn (áp dụng cho khối ảnh chụp màn hình
thật, không phải bộ lọc danh mục vì chỉ có 2 sản phẩm), mô hình carousel đánh giá (đã có).
Phần KHÔNG dùng: lưới 6 dịch vụ (không áp dụng, VietSoft bán sản phẩm chứ không bán dịch
vụ theo giờ), đội ngũ nhiều người, blog, dải logo đối tác (chưa có đối tác thật).

### 2.2 Template #62222 — "Monstroid2" (áp cho `thu-ky-ai.html`)

Theme WordPress đa năng dòng "Business Consulting & IT Technology", có hơn 300 trang mẫu;
đã xem bản "Home Corporate" đại diện phong cách chung của dòng theme này: nền sáng, bố cục
**modular sạch**: hero → **bộ 3 khối tính năng có icon** → **khối nổi bật xen kẽ trái/phải**
(ảnh lớn + mô tả, đúng kiểu `.feat-row` đang có) → **thanh tiến trình dạng vòng tròn**
(circle progress) cho số liệu → **bảng giá 3 mức** → **carousel đánh giá** dày đặc.

Điểm mượn: mô hình "khối nổi bật xen kẽ" khớp 100% với `.feat-row` đã có — chỉ cần nhân
số lượng lên và thêm biến thể "khối bảng so sánh công nghệ" (ASR/LLM) thay vì luôn là
ảnh + chữ. Phong cách tổng thể "sạch, chuyên nghiệp, văn phòng" đúng tinh thần Thư Ký AI
(khách hàng là hành chính, tòa án, doanh nghiệp — cần cảm giác đáng tin hơn là bay bổng).

### 2.3 Template #559384 — "Techarin" (áp cho `ngan-studio.html`)

SaaS/AI startup, Tailwind, phong cách kính mờ (glass), nền tối — **gần với bản sắc
VietSoft AI nhất trong 3 template**. Thứ tự section thật: nav → hero (badge trạng thái +
headline lớn + 2 CTA) + **2 thẻ kính nổi lơ lửng cạnh hero** (một thẻ chỉ số, một thẻ
"dashboard trực tiếp") → dải 3 số liệu đếm chạy → dải logo khách hàng → **lưới tính năng
đánh số 01-06** (tiêu đề + mô tả + 3 gạch đầu dòng + "Tìm hiểu thêm") → **portfolio dạng
case study** (ảnh, tag danh mục, mô tả, một số liệu kết quả nổi bật, link) → dải chữ chạy
ngang (marquee) → **timeline quy trình 4 giai đoạn** → khối giới thiệu + số liệu + tag kỹ
năng dạng pill → carousel đánh giá 3 cột → form liên hệ → **dải 3 "kết quả"** có icon +
số phần trăm lớn → blog 3 bài → FAQ → CTA cuối.

Điểm mượn (nhiều nhất trong 3 cái, vì đúng chất AI/SaaS): thẻ kính nổi lơ lửng cạnh hero
(khớp với ý đã ghi sẵn nhưng chưa làm ở mục 3.7 v1.0: "Thanh tiến trình hàng đợi render ở
hero NGAN STUDIO"), lưới tính năng đánh số 01-06 (rất hợp để trình bày "Bộ Video AI" 5
công cụ), timeline nhiều giai đoạn (hợp để trình bày quy trình 7 bước), dải "kết quả"
số liệu lớn, tag pill kỹ năng (hợp để liệt kê nhà cung cấp AI: Gemini · OpenAI · Claude).

---

## 3. TÍNH NĂNG CẦN BỔ SUNG — ĐỐI CHIẾU "ĐÃ CÓ TRÊN WEB" VÀ "CÓ TRONG FILE MD"

### 3.1 NGÂN STUDIO — nguồn: `TAI_LIEU_QUANG_BA_SAN_PHAM.md` (Ngan Platform)

| # | Nhóm tính năng trong MD | Đã có trên `ngan-studio.html`? | Việc cần làm |
|---|---|---|---|
| 1 | Quy trình 7 bước khép kín (Tìm kiếm → Video báo → Thêm Sub → Thuyết minh → Xoá Logo/WM → Phim Studio → Ghép hoàn thiện), tiết kiệm 80% thời gian | **Chưa có** | Section mới: timeline 7 bước |
| 2 | Xử lý hàng loạt 5 luồng song song | **Chưa có** (hiện chỉ nói "xuất nhiều tỉ lệ khung hình", khác ý) | Thêm 1 khối riêng, tách rõ khỏi ý "đa tỉ lệ khung hình" |
| 3 | Bộ "Video AI": Kịch bản AI, Đạo diễn AI (Character Bible, Shot List, Storyboard), Thumbnail AI, Studio Video AI, Hậu kỳ AI | **Chưa có** | Section mới: lưới 5 công cụ đánh số 01-05 |
| 4 | Né gắn cờ bản quyền: Khử dấu vết AI (Humanizer), xoá logo/watermark, Smart Cutter, Recap tóm tắt | Có xoá logo được nhắc thoáng qua trong so sánh trước/sau | Section mới: 4 công nghệ, nhấn mạnh gỡ rào cản "sợ bị đánh bản quyền" |
| 5 | Đăng bài tự động: đa nền tảng, Rule Engine, điều khiển qua Telegram Bot, quản lý tác vụ real-time | **Chưa có** | Section mới |
| 6 | AI đa nhà cung cấp (Gemini, OpenAI, Claude) | **Chưa có** | Dải pill nhỏ, đặt gần feature AI |
| 7 | Hệ thống bản quyền chống chia sẻ (1 tài khoản = 1 phiên, heartbeat, không khoá phần cứng) | **Chưa có** | Đưa vào khối riêng "Dành cho đại lý" |
| 8 | Ngan Admin: quản trị, phân quyền đại lý 12 quyền, đối soát doanh thu | **Chưa có** | Cùng khối "Dành cho đại lý", CTA "Liên hệ báo giá" (khớp gói "Đội nhóm từ 3 máy" đã có ở bảng giá) |
| 9 | Website bán hàng & cấp phép đi kèm | Không cần nói (chính là site đang xây) | Bỏ qua |

Giọng nội dung giữ nguyên theo `ke-hoach-vietsoft-ai.md`: câu ngắn, không dấu gạch em
dash, không số liệu bịa. Số liệu trong MD gốc (vd "hơn 250 tình huống thực tế") chỉ dùng
nếu xác minh được, nếu không thì bỏ, không đưa nguyên vào web.

### 3.2 THƯ KÝ AI — nguồn: `QUANG_BA_SAN_PHAM.md`

| # | Nhóm tính năng trong MD | Đã có trên `thu-ky-ai.html`? | Việc cần làm |
|---|---|---|---|
| 1 | Ghi âm trong trình duyệt: mic + âm thanh hệ thống, phụ đề trực tiếp (live caption), tự phát hiện giọng nói (VAD) | **Chưa có** | Section mới |
| 2 | Nhận nhiều định dạng đầu vào (7 định dạng audio, 6 định dạng video, link YouTube/Drive/Zoom, tối đa 8 giờ ghi âm) | **Chưa có** | Section mới, dạng dải icon định dạng |
| 3 | 4 công nghệ ASR lựa chọn (Gemini, Whisper, Whisper.cpp, PhoWhisper) kèm bảng chi phí | **Chưa có** | Bảng so sánh 4 dòng, có nhãn "Khuyên dùng" |
| 4 | Nhận diện người nói (diarization), đổi tên thật | Có nhắc 1 câu ngắn | Viết thành khối riêng, đủ ý |
| 5 | AI soạn biên bản — 4 lựa chọn LLM (Claude, Gemini, GPT-4, Claude Agent) kèm chi phí | **Chưa có** | Bảng so sánh 4 dòng |
| 6 | 4 mẫu biên bản chuẩn thể thức + tải mẫu riêng + trình soạn thảo Ribbon | Chỉ nói chung "đúng thể thức Word" | Lưới 4 mẫu + mô tả Ribbon editor |
| 7 | Xuất đa định dạng: Word, Markdown, SRT, JSON | Chỉ nói Word | Dải 4 định dạng |
| 8 | Bảo mật: dữ liệu local, chỉ gửi đi khi chủ động bật API, có chế độ offline tuyệt đối, có màn hình đăng nhập bảo vệ ứng dụng | Có 1 câu ngắn | Section riêng, đây là lý do mua hàng đầu bảng cho khách cơ quan/tòa án |
| — | Quy trình tự động 8 bước | **Chưa có** | Section timeline 8 bước |
| — | Đa nền tảng: Web EXE, PWA di động, đồng bộ QR qua LAN | **Chưa có** | Section mới |
| — | Bảng chi phí vận hành minh bạch (3 phương án: 0đ hoàn toàn offline, 0đ cân bằng, ~35.000đ chất lượng cao) | **Chưa có** | Bảng, đặt trước bảng giá gói VietSoft |
| — | Bảng so sánh Thư Ký AI vs thư ký người vs dịch vụ thuê ngoài | **Chưa có** | Bảng so sánh 6 tiêu chí |
| — | Đối tượng phù hợp (cơ quan hành chính, tòa án, DN, công đoàn, luật sư, freelancer) | Ẩn trong testimonial, không tường minh | Cân nhắc gộp vào phần mở đầu "vấn đề" thay vì tách section riêng (tránh dư thừa) |

---

## 4. ĐẶC TẢ SECTION MỚI — TỪNG TRANG

Nguyên tắc bố cục (thừa hưởng mục 3 tài liệu v1.0): không quá 3 nhãn eyebrow viết hoa
trên toàn trang, không hai section liền kề dùng cùng kiểu bố cục, khối xen trái/phải tối
đa 2 lần liên tiếp rồi phải đổi kiểu. Toàn bộ token màu/spacing/nút dùng nguyên bộ đã có
trong `<style>` của từng trang — không thêm biến CSS mới ngoài mục 4.4 (glass card).

### 4.1 `web/san-pham/ngan-studio.html` — thứ tự section sau khi sửa

| # | Section | Trạng thái | Kiểu bố cục (nguồn cảm hứng) |
|---|---|---|---|
| 1 | Nav | Giữ nguyên | — |
| 2 | Hero + **thẻ kính nổi "Hàng đợi render"** cạnh video/ảnh demo | **Mở rộng** | Techarin — thẻ kính lơ lửng, dùng đúng token `--surface`, `--gold`, thêm `backdrop-filter: blur()` mờ nhẹ, viền 1px `--line`, KHÔNG dùng màu tím/neon |
| 3 | Dải 4 số liệu ngắn (7 bước, 5 luồng song song, tiết kiệm 80% thời gian, 3 nhà cung cấp AI) | **Mới** | Techarin "Results" — mono số lớn, đặt ngay dưới hero, cùng mẫu `.strip` đã dùng ở trang tổng |
| 4 | So sánh "Dựng tay / Dùng NGAN STUDIO" | Giữ nguyên | `.ba` hiện có |
| 5 | Quy trình 7 bước khép kín | **Mới** | Timeline ngang có connector, mở rộng từ `.steps` (đang 3 bước) lên 7, xuống 2 hàng ở desktop, 1 cột ở mobile |
| 6 | Xử lý hàng loạt — 5 luồng song song | **Mới** (tách khỏi ý đa tỉ lệ khung hình) | `.feat-row` đơn, full width, minh hoạ bằng 5 thanh tiến trình song song kiểu mono giống khối "shot" ở hero trang tổng |
| 7 | Bộ Video AI — 5 công cụ (Kịch bản, Đạo diễn, Thumbnail, Studio Video, Hậu kỳ) | **Mới** | Lưới đánh số 01-05 kiểu Techarin, mỗi ô: số mono vàng mờ, tiêu đề, mô tả, 2-3 gạch đầu dòng |
| 8 | Xuất hàng loạt nhiều tỉ lệ khung hình | Giữ (`.feat-row`) | — |
| 9 | Giọng đọc tiếng Việt ba miền | Giữ (`.feat-row flip`) | — |
| 10 | Công nghệ né gắn cờ bản quyền (Humanizer, xoá logo, Smart Cutter, Recap) | **Mới** | 4 thẻ icon dạng `.spec-cell` (đã có style bảng 4 ô), đổi nội dung |
| 11 | Đăng bài tự động (đa nền tảng, Rule Engine, Telegram Bot, quản lý tác vụ) | **Mới** | `.feat-row full`, 4 gạch đầu dòng thay vì 1 đoạn văn |
| 12 | Thư viện mẫu theo ngành | Giữ (`.feat-row full`) | — |
| 13 | Bảng giá 4 gói | Giữ nguyên số liệu | — |
| 14 | Yêu cầu máy tính | Giữ | — |
| 15 | **Dành cho đại lý / mua sỉ** — bản quyền chống chia sẻ + Ngan Admin | **Mới** | Khối nổi bật viền vàng giống `.final`, nhắm nhóm khách #3 (mục 1.1 v1.0), CTA "Liên hệ báo giá đại lý" nối sang Zalo, không có giá cụ thể (khớp "Liên hệ báo giá" đã ghi ở bảng giá trọn bộ) |
| 16 | Cách mua 3 bước | Giữ | — |
| 17 | Đánh giá khách hàng | Giữ | — |
| 18 | Hỏi đáp (mở rộng 3 → 6 câu, thêm câu về AI đa nhà cung cấp, về đăng bài tự động, về đại lý) | **Mở rộng** | — |
| 19 | Sản phẩm khác (bán chéo) | Giữ | — |
| 20 | CTA cuối + footer | Giữ | — |

### 4.2 `web/san-pham/thu-ky-ai.html` — thứ tự section sau khi sửa

| # | Section | Trạng thái | Kiểu bố cục (nguồn cảm hứng) |
|---|---|---|---|
| 1 | Nav | Giữ | — |
| 2 | Hero (video demo) | Giữ | — |
| 3 | So sánh "Ghi tay / Dùng Thư Ký AI" | Giữ | `.ba` |
| 4 | Quy trình tự động 8 bước | **Mới** | Timeline 8 mốc, cùng mẫu component với mục 4.1 hàng #5 (dùng chung 1 style `.timeline` cho cả hai trang) |
| 5 | Ghi âm chuyên nghiệp trong trình duyệt (mic+hệ thống, live caption, VAD) | **Mới** (`.feat-row`) | Monstroid2 — khối nổi bật xen ảnh |
| 6 | Nhận diện người nói, đổi tên thật | Mở rộng từ ý đã có (`.feat-row flip`) | — |
| 7 | Nhận nhiều định dạng đầu vào | **Mới** | Dải icon định dạng, kiểu `.specs` 4 ô nhưng 2 hàng (audio/video) |
| 8 | 4 công nghệ ASR (bảng so sánh) | **Mới** | Bảng 4 dòng x 3 cột (Engine / Điểm mạnh / Chi phí), nhãn "Khuyên dùng" viền vàng cho Gemini — dùng lại style `.plan` thu nhỏ hoặc bảng `<table>` thuần với style riêng nhẹ |
| 9 | 4 lựa chọn AI soạn biên bản (bảng so sánh) | **Mới** | Cùng mẫu bảng như #8 |
| 10 | Xuất bản đúng thể thức Word + 4 mẫu biên bản + Ribbon editor | Mở rộng mạnh từ ý đã có | `.feat-row` + lưới 4 mẫu nhỏ bên dưới |
| 11 | Hỏi đáp trên kho tài liệu nội bộ | Giữ (`.feat-row full`) | — |
| 12 | Xuất đa định dạng (Word/Markdown/SRT/JSON) | **Mới** | Dải 4 icon chip nhỏ |
| 13 | Bảo mật tuyệt đối | **Mới, quan trọng** | Khối nổi bật riêng, icon khiên lớn, viền `--cyan` (màu nhận diện sản phẩm), đặt ngay trước bảng giá để giải toả rào cản trước khi khách xem giá |
| 14 | Đa nền tảng (Web EXE, PWA di động, đồng bộ QR LAN) | **Mới** | 3 thẻ ngang |
| 15 | Bảng chi phí vận hành minh bạch (3 phương án) | **Mới** | Bảng 3 dòng, đặt ngay trước bảng giá gói — xem mục 8 (điểm cần xác nhận về thông điệp giá) |
| 16 | Bảng giá 4 gói VietSoft AI | Giữ nguyên số | — |
| 17 | Yêu cầu máy tính (bổ sung dòng "Trình duyệt") | Mở rộng nhẹ | — |
| 18 | So sánh Thư Ký AI vs thư ký người vs dịch vụ thuê ngoài | **Mới** | Bảng 3 cột x 6 dòng |
| 19 | Cách mua 3 bước | Giữ | — |
| 20 | Đánh giá khách hàng | Giữ, có thể thêm 1-2 câu theo nhóm tòa án/công đoàn nếu có thật | — |
| 21 | Hỏi đáp (mở rộng 3 → 6 câu) | Mở rộng | — |
| 22 | Sản phẩm khác (bán chéo) | Giữ | — |
| 23 | CTA cuối + footer | Giữ | — |

Ghi chú: 23 mục nghe nhiều nhưng nhiều mục là dải nhỏ (dải icon, bảng) chứ không phải
section đầy đủ 84px padding — khi code sẽ gộp các dải nhỏ liền kề cùng chủ đề vào chung
một `<section>` để tránh trang bị vụn (ví dụ mục 7+8+9 gộp thành một section "Công nghệ
đứng sau" có 3 khối con).

### 4.3 `web/index.html` — thay đổi (giữ nguyên 11 section đã chốt, chỉ bổ sung 2 điểm)

| Vị trí chèn | Việc | Nguồn cảm hứng |
|---|---|---|
| Sau mục 4.4 "Cửa hàng sản phẩm", trước mục 4.5 "Vì sao chọn" | **Mới**: dải ảnh chụp màn hình thật của cả 2 phần mềm (bento ảnh, không phải thẻ sản phẩm) — chứng minh "phần mềm chạy thật" (gỡ rào cản #1 mục 1.3 v1.0) | Techvio — khối portfolio ảnh + số liệu lớn |
| Trong hoặc ngay sau footer, trước dock mobile | **Cân nhắc, không bắt buộc**: 1 dòng "Phát triển bởi ThS. Hoàng Chí Ngụy" (tên tác giả có thật, lấy từ `QUANG_BA_SAN_PHAM.md`) tăng độ tin cậy cá nhân, gỡ rào cản "sợ lừa đảo" | Techvio — khối trust/author, thu gọn còn 1 dòng thay vì cả team section |

Không thêm blog, không thêm dải logo đối tác (chưa có đối tác thật), không thêm form
liên hệ/newsletter riêng (trang đã có kênh Zalo ở 3 chỗ theo checklist v1.0, thêm form
nữa là dư và cần backend không có ở giai đoạn tĩnh).

### 4.4 CSS mới cần thêm (tối thiểu, không phá vỡ design system)

Chỉ 1 component thật sự mới: **thẻ kính nổi** dùng cho hero NGAN STUDIO và (tuỳ chọn)
khối ảnh chụp màn hình ở trang tổng.

```css
.glass-card{
  position:absolute; padding:14px 16px; border-radius:var(--r-m);
  background:rgba(16,19,25,.62); backdrop-filter:blur(16px) saturate(140%);
  border:1px solid rgba(255,255,255,.08);
  box-shadow:0 20px 50px rgba(0,0,0,.45);
}
```

Mọi thứ khác (bảng so sánh, dải icon, lưới đánh số, timeline nhiều bước) dựng từ tổ hợp
class đã có (`.spec-cell`, `.feat-row`, `.plan`, `.step`) + biến thể nhỏ, không cần token
màu mới, không cần thư viện ngoài.

---

## 5. ASSET CẦN BỔ SUNG

Giữ nguyên quy tắc mục Giai đoạn 4 tài liệu v1.0: dùng `picsum.photos` tạm và đánh dấu
rõ chỗ cần ảnh thật, không tự vẽ ảnh chụp màn hình giả bằng div.

| Loại | Số lượng cần thêm | Ưu tiên |
|---|---|---|
| Ảnh chụp màn hình NGAN STUDIO: Đạo diễn AI (Character Bible/Shot List), Xuất hàng loạt, Rule Engine đăng bài, Telegram Bot | 4 ảnh | Cao — phần "Bộ Video AI" là điểm bán mạnh nhất, không thể chỉ có chữ |
| Ảnh chụp màn hình Thư Ký AI: ghi âm live caption, chọn ASR, chọn LLM, Ribbon editor, PWA mobile | 5 ảnh | Cao |
| Icon mới (thêm vào sprite, cùng bộ Phosphor/Tabler nét 1.8 đã dùng) | i-mic, i-file-text, i-globe, i-send, i-sparkle, i-lock, i-phone, i-scissors | Trung bình |
| Tên thật + số liệu cho khối "Dành cho đại lý" (nếu muốn đưa số liệu thật thay vì chỉ mô tả tính năng) | Tuỳ chủ dự án cung cấp | Thấp, có thể để dạng mô tả tính năng thuần không cần số |

---

## 6. KẾ HOẠCH TRIỂN KHAI THEO GIAI ĐOẠN

| Giai đoạn | Nội dung | Ước lượng |
|---|---|---|
| A. Chốt kế hoạch | Duyệt tài liệu này, trả lời mục 8 | — |
| B. Component dùng chung | Thêm `.timeline` (nhiều bước), `.glass-card`, biến thể bảng so sánh 3 cột, mở rộng sprite icon | 0.5 ngày |
| C. `ngan-studio.html` | Dựng 9 section mới/mở rộng theo mục 4.1, giữ nguyên section cũ còn lại | 1 ngày |
| D. `thu-ky-ai.html` | Dựng 11 section mới/mở rộng theo mục 4.2 | 1 ngày |
| E. `index.html` | Thêm dải ảnh chụp màn hình thật + dòng tác giả (mục 4.3) | 0.25 ngày |
| F. Kiểm tra | Chạy lại checklist mục 10 tài liệu v1.0 + đối chiếu riêng: mọi tính năng liệt kê ở mục 3 tài liệu này đã xuất hiện đúng 1 lần trên trang tương ứng, không lặp, không thiếu | 0.5 ngày |

Tổng ước lượng thêm: khoảng 3.25 ngày công, cộng vào tiến độ đã có của v1.0.

---

## 7. RỦI RO

- **Nội dung dài hơn nhiều so với v1.0**: hai trang sản phẩm từ 447 dòng có thể tăng lên
  700-900 dòng mỗi trang. Vẫn nằm trong giới hạn "CSS gộp 1 file, không build step" nhưng
  cần theo dõi tổng dung lượng trang so với mục tiêu Lighthouse (dưới 900KB, mục 8.1 v1.0)
  — vì nội dung là chữ/SVG nên ảnh hưởng dung lượng không đáng kể, ảnh chụp màn hình mới
  mới là phần nặng, cần nén `.webp` đúng chuẩn khi có ảnh thật.
- **Nhồi nhét tính năng thành trang lan man**: mục 4.1/4.2 đã cố tình gộp các dải nhỏ vào
  chung section để tránh việc này, nhưng khi code cần rà lại quy tắc "không hai section
  liền kề cùng kiểu bố cục" — nếu vi phạm phải đổi kiểu trình bày, không thêm nội dung mới.
- **Tính năng B2B (đại lý/Ngan Admin) lẫn vào trang bán lẻ**: đã tách riêng thành 1 khối
  CTA có viền phân biệt (mục 4.1 #15), không rải rác, để không làm loãng thông điệp chính
  cho khách mua lẻ.

---

## 8. ĐIỂM CẦN XÁC NHẬN TRƯỚC KHI CODE

1. **Thông điệp giá của Thư Ký AI**: file `QUANG_BA_SAN_PHAM.md` viết phần mềm gốc
   "không thu phí license", chỉ tốn chi phí AI ngoài theo nhu cầu (có thể 0đ nếu dùng
   offline). Nhưng `ke-hoach-vietsoft-ai.md` đã chốt giá bán VietSoft AI cho Thư Ký AI là
   199.000đ/tháng hoặc 2.990.000đ vĩnh viễn. Đề xuất: **giữ nguyên giá đã chốt** (đây là
   giá gói phần mềm + hỗ trợ + cập nhật + tài khoản do VietSoft AI đóng gói và phân phối),
   thêm bảng "chi phí AI tuỳ chọn" (mục 4.2 #15) để minh bạch chứ không thay giá bán.
   → Xác nhận cách diễn giải này có đúng ý muốn không, hay có ý khác.
2. **Khối "Dành cho đại lý" ở NGAN STUDIO** (mục 4.1 #15): có nên hiển thị công khai trên
   trang bán lẻ, hay tách riêng ra một trang `/dai-ly` sau này? Đề xuất tạm thời: 1 khối
   ngắn dẫn qua Zalo, không lộ chi tiết vận hành nội bộ (12 quyền, cơ chế heartbeat...).
3. **Ảnh chụp màn hình thật**: mục 5 liệt kê 9 ảnh mới cần có để các section mới không phải
   dùng placeholder mãi. Chủ dự án có ảnh sẵn không, hay tiếp tục dùng `picsum.photos` tạm
   như v1.0 đang làm?
4. **Trang tổng có cần dòng "Phát triển bởi ThS. Hoàng Chí Ngụy"** (mục 4.3) hay bỏ qua vì
   muốn giữ thương hiệu VietSoft AI thuần tổ chức, không gắn tên cá nhân?

---

## 9. NGUỒN THAM CHIẾU ĐÃ XEM (để đối chiếu lại khi code)

- Template #187467 Techvio — nội dung demo thật tại `https://cutesolution.com/html/techvio/`
- Template #62222 Monstroid2 — bản "Home Corporate" tại
  `https://ld-wp73.template-help.com/monstroid2/v3/default/home-corporate/`
  (theme có 300+ trang mẫu, đây là bản đại diện phong cách "clean business/IT")
- Template #559384 Techarin — demo thật tại `https://demo.themeshawk.com/html/techarin/index.html`
- File tính năng nguồn: `TAI_LIEU_QUANG_BA_SAN_PHAM.md` (Ngan Platform), `QUANG_BA_SAN_PHAM.md` (Thư Ký AI)
- Đặc tả nền v1.0: `tai-lieu/ke-hoach-vietsoft-ai.md`
