# VIETSOFT AI — Đặc tả thiết kế & kế hoạch triển khai giao diện

> Tài liệu này tự chứa. Một AI/lập trình viên khác đọc xong là code được ngay,
> không cần hỏi lại ngữ cảnh. Mọi con số, mã màu, tên class, tên file đều đã chốt.
>
> Phiên bản: 1.0 · Ngày: 18/08/2026 · Chủ dự án: VietSoft AI

---

## 0. TÓM TẮT MỘT PHÚT

Xây **trang bán hàng tổng VietSoft AI**: một cửa hàng phần mềm AI của người Việt,
bán nhiều sản phẩm, mỗi sản phẩm có trang riêng.

- Trang tổng `/` giới thiệu thương hiệu và liệt kê toàn bộ sản phẩm.
- Bấm vào một sản phẩm sẽ mở trang bán riêng của sản phẩm đó (`/san-pham/<ma>`).
- Hiện có 2 sản phẩm: **NGÂN STUDIO** (dựng video AI) và **THƯ KÝ AI** (trợ lý văn phòng).
- Hệ thống phải cho phép thêm sản phẩm thứ 3, 4, 5 mà không sửa lại giao diện cũ.

Ràng buộc kỹ thuật bắt buộc: chạy trên **shared hosting cPanel, Flask qua Passenger WSGI**.
Vì vậy giao diện là **HTML + CSS + JavaScript thuần**, không build step, không Node,
không React. Trang tĩnh phải chuyển được sang Jinja2 template của Flask bằng cách
đổi phần lặp thành vòng `{% for %}`.

---

## 1. NGƯỜI DÙNG VÀ MỤC TIÊU CHUYỂN ĐỔI

### 1.1 Ba nhóm khách

| Nhóm | Họ là ai | Họ lo gì | Trang phải trả lời |
|---|---|---|---|
| Người làm nội dung | Bán hàng online, TikTok, YouTube, làm review | Tốn thời gian dựng video, sợ phần mềm khó dùng | Xem được sản phẩm chạy thật, dùng thử ngay, không cần thẻ |
| Khối văn phòng, hành chính | Thư ký, hành chính, cơ quan nhà nước | Sợ dữ liệu họp bị đưa lên mạng | Phần mềm chạy trên máy, dữ liệu không rời máy |
| Người mua đi bán lại, đại lý | Mua nhiều license | Giá sỉ, quản lý license | Có gói đội nhóm, có liên hệ báo giá |

### 1.2 Mục tiêu chuyển đổi, xếp theo độ ưu tiên

1. **Tải bản dùng thử 3 ngày** (rào cản thấp nhất, là CTA chính toàn trang).
2. **Mua gói 1 năm** (gói lợi nhuận tốt nhất, được đánh dấu "Chọn nhiều nhất").
3. **Nhắn Zalo** (khách Việt thích hỏi trước khi trả tiền, đừng giấu kênh này).

Mọi màn hình phải luôn nhìn thấy ít nhất một trong ba hành động trên.

### 1.3 Rào cản tâm lý cần gỡ, và gỡ ở đâu

| Rào cản | Gỡ bằng | Đặt ở section |
|---|---|---|
| "Không biết nó chạy thế nào" | Ảnh chụp màn hình thật + video demo 30 giây | Hero, thẻ sản phẩm |
| "Sợ mua xong không dùng được" | Dùng thử 3 ngày, hoàn tiền 7 ngày | Hero, bảng giá, CTA cuối |
| "Sợ lừa đảo" | Số license đã cấp, đánh giá thật có tên và nghề, thông tin pháp lý ở chân trang | Dải số liệu, đánh giá, footer |
| "Sợ trả tiền hàng tháng mãi" | Có gói vĩnh viễn mua đứt | Bảng giá |
| "Đổi máy thì mất tiền à" | Đổi mã máy miễn phí | Lý do chọn, Hỏi đáp |
| "Không biết chuyển khoản xong bao lâu có tài khoản" | Cam kết cấp trong 5 phút | Cách mua |

---

## 2. KIẾN TRÚC TRANG (SITEMAP)

```
/                              Trang tổng VietSoft AI (cửa hàng)
/san-pham/ngan-studio          Trang bán NGÂN STUDIO
/san-pham/thu-ky-ai            Trang bán THƯ KÝ AI
/san-pham/<ma-san-pham-moi>    Sản phẩm thêm sau, cùng khuôn
/bang-gia                      (tuỳ chọn, giai đoạn 2) So sánh giá mọi sản phẩm
/tai-khoan                     Khu vực khách hàng: license của tôi, đơn hàng
/dang-nhap                     Đăng nhập
/huong-dan/kich-hoat           Hướng dẫn kích hoạt license
/dieu-khoan  /bao-mat  /hoan-tien   Trang pháp lý
```

### 2.1 Cây thư mục mã nguồn

```
web/
  index.html                       Trang tổng
  san-pham/
    ngan-studio.html
    thu-ky-ai.html
    _khuon-san-pham.html           Khuôn mẫu để nhân bản sản phẩm mới
  assets/
    css/
      vietsoft.css                 Design system dùng chung (tokens + component)
      trang-tong.css                CSS riêng của trang tổng
      trang-san-pham.css            CSS riêng của trang sản phẩm
    js/
      vietsoft.js                   Hiệu ứng chung: reveal, đếm số, menu, dock
      bang-gia.js                   Dựng bảng giá từ dữ liệu
    du-lieu/
      san-pham.js                   DANH SÁCH SẢN PHẨM (nguồn sự thật duy nhất)
    anh/
      ngan-studio/hero.webp, man-hinh-1.webp ...
      thu-ky-ai/hero.webp ...
      thuong-hieu/logo.svg, og-image.jpg
    font/
      BeVietnamPro-400.woff2, BeVietnamPro-600.woff2, BeVietnamPro-800.woff2
      JetBrainsMono-500.woff2
    icon/
      sprite.svg                    Bộ icon dùng chung dạng symbol
```

**Nguyên tắc thêm sản phẩm mới (bắt buộc tuân thủ):**
1. Thêm một object vào `assets/du-lieu/san-pham.js`.
2. Nhân bản `_khuon-san-pham.html` thành `san-pham/<ma>.html`, thay nội dung.
3. Thêm thư mục ảnh `assets/anh/<ma>/`.
4. Không sửa `vietsoft.css`, không sửa `index.html`.

Nếu bước nào bắt buộc phải sửa file dùng chung thì thiết kế sai, phải làm lại cho đúng.

---

## 3. NGÔN NGỮ THỊ GIÁC (DESIGN SYSTEM)

### 3.1 Định hướng

Nền tối, kim loại, chính xác, không loè loẹt. Cảm giác **xưởng máy đang chạy**,
không phải cảm giác **poster công nghệ**. Vàng đồng là màu của tiền và của hành động,
xanh lơ chỉ dùng cho số liệu và trạng thái kỹ thuật. Toàn bộ nền tảng dùng một
bảng màu duy nhất để trang tổng và trang sản phẩm trông cùng một nhà.

**Cấm tuyệt đối** (đây là dấu hiệu giao diện do AI làm ẩu, khách nhìn ra ngay):
tím gradient kiểu "AI", quầng sáng neon, ba thẻ tính năng bằng nhau xếp ngang,
ảnh chụp màn hình giả vẽ bằng thẻ div, chữ gradient cỡ lớn, con trỏ chuột tự chế.

### 3.2 Bảng màu (mã hex chốt cứng)

```css
:root{
  /* nền */
  --void:#08090B;        /* nền trang */
  --surface:#101319;     /* thẻ, khối */
  --surface-2:#171B23;   /* thẻ khi rê chuột */
  --surface-3:#1E232C;   /* thanh trượt, nền phụ */
  --line:#242A34;        /* viền rõ */
  --line-soft:#1A1F27;   /* viền mờ, đường chia */

  /* chữ */
  --ink:#F1F3F7;         /* chữ chính */
  --ink-2:#98A2B2;       /* chữ phụ */
  --ink-3:#6B7686;       /* chú thích */

  /* thương hiệu */
  --gold:#E8B54B;        /* MÀU HÀNH ĐỘNG. Nút chính, nhấn mạnh */
  --gold-deep:#C9922F;
  --gold-soft:#2A2213;   /* nền vàng rất tối, dùng cho khối nổi bật */
  --cyan:#4FD1D9;        /* SỐ LIỆU, trạng thái kỹ thuật. Không dùng cho nút */
  --cyan-soft:#12262A;

  /* trạng thái */
  --good:#57C98A;
  --bad:#F26B62;
}
```

**Màu nhận diện riêng của từng sản phẩm** chỉ dùng ở đúng hai chỗ: viền trái của
thẻ sản phẩm trên trang tổng, và huy hiệu danh mục trên trang sản phẩm. Không dùng
làm màu nút, không đổi màu nền trang.

```
NGÂN STUDIO   --sp-accent:#E8B54B   (vàng đồng)
THƯ KÝ AI     --sp-accent:#4FD1D9   (xanh lơ)
Sản phẩm sau  chọn trong: #7BD389 (lục), #F0925B (cam đất), #8FA6E8 (chàm nhạt)
```

Quy tắc tương phản: mọi chữ trên nền phải đạt WCAG AA (4.5:1 với chữ thường,
3:1 với chữ từ 18px trở lên). Nút vàng dùng chữ #14100A, không dùng chữ trắng.

### 3.3 Chữ

```
Chữ hiển thị và nội dung: "Be Vietnam Pro" (400 / 600 / 800)
  Lý do: font Việt, dấu tiếng Việt dựng chuẩn, không phải Inter.
  Bắt buộc self-host bằng @font-face + font-display:swap, KHÔNG dùng link Google Fonts.
Chữ số và mã kỹ thuật: "JetBrains Mono" 500
Dự phòng: -apple-system, "Segoe UI", system-ui, sans-serif
```

Thang cỡ chữ (dùng clamp để tự co theo màn hình):

| Vai trò | CSS |
|---|---|
| H1 hero | clamp(38px, 6vw, 66px); letter-spacing:-.045em; line-height:1.06; tối đa 2 dòng |
| H2 tiêu đề section | clamp(30px, 4.6vw, 50px); -.035em |
| H3 tên sản phẩm | clamp(21px, 2.6vw, 28px) |
| H4 tiêu đề thẻ | 16-17px; 600 |
| Đoạn dẫn | 17-18px; line-height:1.7; max-width:56ch |
| Nội dung | 14.5-16px; line-height:1.65 |
| Chú thích | 12.5-13px; màu --ink-3 |
| Nhãn mono | 10.5-11px; letter-spacing:.14em; viết hoa |

Quy tắc: nhấn mạnh trong tiêu đề dùng **đậm hoặc nghiêng cùng font**, không chèn
font serif lạ vào giữa câu.

### 3.4 Khoảng cách, bo góc, bóng

```
Bo góc:  --r-s:6px (nút, ô nhập)  --r-m:10px  --r-l:16px (thẻ)  --r-xl:24px (khối lớn)
         Dùng đúng thang này, không xuất hiện giá trị lạ.
Bề rộng nội dung: max-width 1180px, padding ngang 24px (mobile 16px)
Đệm section: 92px trên dưới (desktop), 64px (dưới 640px)
Bóng: chỉ dùng cho thẻ nổi, luôn ám màu nền, không dùng đen tuyền
      Ví dụ: 0 24px 60px rgba(0,0,0,.5)
Chuyển động: cubic-bezier(.22,.61,.36,1), thời lượng 180-260ms
```

### 3.5 Nút

| Loại | Dùng khi | Kiểu |
|---|---|---|
| .btn-gold | Hành động chính, mỗi màn hình chỉ một | Nền --gold, chữ #14100A |
| .btn-line | Hành động phụ | Viền --line, nền --surface |
| .btn-lg | Trong hero và CTA cuối | Cao 54px |

Quy tắc bắt buộc:
- Nhãn nút tối đa **3 từ**, không bao giờ được xuống dòng ở desktop.
- Mỗi ý định chỉ một nhãn duy nhất trên toàn trang. Đã dùng "Dùng thử 3 ngày" thì
  không được có chỗ khác ghi "Tải bản thử" hay "Bắt đầu miễn phí".
- :active lún xuống translateY(1px). :focus-visible viền --cyan dày 2px.

### 3.6 Icon

Một bộ duy nhất, dạng SVG sprite assets/icon/sprite.svg, gọi bằng
`<svg><use href="/assets/icon/sprite.svg#i-check"/></svg>`.
Độ dày nét thống nhất 1.8. Nguồn: Phosphor Icons hoặc Tabler Icons.
**Không tự vẽ path SVG bằng tay.**

Danh sách icon tối thiểu:
i-check, i-x, i-plus, i-shield, i-bolt, i-clock, i-key, i-cpu, i-layers, i-chat,
i-refresh, i-star, i-bank, i-play, i-download, i-arrow-right

### 3.7 Chuyển động

Mức độ: vừa phải. Có chuyển động thì phải chạy thật, không nửa vời.

| Hiệu ứng | Áp dụng | Cách làm |
|---|---|---|
| Hiện dần khi cuộn | Mọi khối nội dung chính | IntersectionObserver thêm class .in, dịch lên 14px, mờ sang rõ 600ms |
| Đếm số | Dải số liệu, phần trăm tiến trình | Chạy một lần khi khối lọt vào màn hình |
| Rê chuột thẻ | Thẻ sản phẩm, thẻ gói giá | Nâng 3px, sáng viền |
| Thanh tiến trình | Hàng đợi render ở hero trang NGÂN STUDIO | Chạy sau khi vẽ xong trang 260ms |

**Cấm** window.addEventListener('scroll'). Chỉ dùng IntersectionObserver hoặc
CSS scroll-driven animation.

**Bắt buộc** hỗ trợ prefers-reduced-motion: reduce: tắt toàn bộ animation và
transition, các khối .rv hiện sẵn.

### 3.8 Chế độ màu

Nền tảng chạy **chỉ nền tối**. Đây là quyết định thương hiệu đã chốt, không làm
chế độ sáng. Không có section nào được lật sang nền sáng giữa trang.

---

## 4. ĐẶC TẢ TRANG TỔNG / (index.html)

Thứ tự section từ trên xuống. Mỗi section dùng một kiểu bố cục khác nhau,
không lặp lại kiểu bố cục.

### 4.1 Thanh điều hướng (sticky)

- Cao 64px desktop, dính đỉnh, nền rgba(8,9,11,.78) + backdrop-filter:blur(14px).
- Trái: logo VietSoft AI (ô vuông bo 7px, nền gradient vàng, chữ "V") + tên thương hiệu.
- Giữa: Sản phẩm · Vì sao chọn · Cách mua · Hỏi đáp.
- Phải: nút viền Đăng nhập + nút vàng Dùng thử miễn phí.
- Dưới 1000px: ẩn menu giữa, hiện nút hamburger mở panel trượt từ phải.
- **Bắt buộc nằm trên một dòng ở desktop.**

### 4.2 Hero (bố cục chia đôi lệch, KHÔNG căn giữa)

Lưới minmax(0,1.02fr) minmax(0,.98fr), khoảng cách 56px.

Cột trái, đúng 4 thành phần chữ, không hơn:
1. Nhãn nhỏ: NỀN TẢNG PHẦN MỀM AI CỦA NGƯỜI VIỆT
2. H1 (tối đa 2 dòng): "Phần mềm AI chạy trên máy của bạn, bản quyền là của bạn."
3. Đoạn dẫn (tối đa 20 từ): "Một tài khoản dùng cho mọi phần mềm. Kích hoạt bằng mã máy, không tính phí theo phút."
4. Hai nút: Dùng thử miễn phí (vàng) + Xem sản phẩm (viền)

Cột phải: **ảnh thật** ghép hai màn hình phần mềm xếp chồng lệch nhau, bo 16px,
bóng đổ sâu. Đường dẫn assets/anh/thuong-hieu/hero.webp, tỉ lệ 4:3, kèm width/height
để không nhảy layout. Đây là ảnh LCP nên phải fetchpriority="high", không lazy.

Nền hero: hai vệt sáng radial rất mờ (vàng 13%, xanh lơ 7.5%) + lưới ô vuông 64px
mờ dần theo mask. Không dùng ảnh nền nặng.

**Cấm trong hero:** nhãn phiên bản (BETA, V2.0), dòng chữ nhỏ dưới nút, dải logo
đối tác, mũi tên "cuộn xuống", dải chữ trang trí kiểu SÁNG TẠO · NHANH · CHÍNH XÁC.

### 4.3 Dải số liệu (ngay dưới hero)

Bốn ô chia đều, cách nhau bằng đường 1px, nền --surface, số dùng font mono,
chạy đếm khi lọt màn hình.

```
1.284   license đã cấp
2        phần mềm đang bán
5 phút   thời gian cấp tài khoản
7 ngày   hoàn tiền nếu không dùng được
```

Số phải là số thật từ cơ sở dữ liệu khi ghép vào Flask. Trong bản tĩnh ghi chú
số mẫu, thay bằng dữ liệu thật.

### 4.4 CỬA HÀNG SẢN PHẨM (phần quan trọng nhất trang)

Đây là trái tim của trang tổng. Bố cục **lưới bento không đều**, số ô đúng bằng
số sản phẩm, không có ô trống.

Với 2 sản phẩm hiện tại + 1 ô báo sắp ra mắt:

```
+-----------------------------+---------------+
|  NGÂN STUDIO (ô lớn 2 cột)  |  THƯ KÝ AI    |
|  ảnh 16:9 + nội dung        |  ảnh 4:3      |
|                             +---------------+
|                             |  SẮP RA MẮT   |
+-----------------------------+---------------+
```

Khi có 4 sản phẩm trở lên, chuyển thành lưới 2 cột đều, ô đầu tiên vẫn chiếm 2 cột.

**Cấu trúc một thẻ sản phẩm** (toàn bộ thẻ là một thẻ a bấm được, không phải
nút "Xem chi tiết" nhỏ bên trong):

```
[ ảnh chụp màn hình thật, không phải ảnh vẽ bằng div ]
[ huy hiệu danh mục, màu --sp-accent ]   ví dụ: SẢN XUẤT VIDEO AI
[ H3 tên sản phẩm ]                      NGÂN STUDIO
[ một câu mô tả, tối đa 22 từ ]
[ 3 gạch đầu dòng lợi ích, mỗi dòng tối đa 12 từ ]
[ giá từ: 399.000đ / tháng, hoặc 5.990.000đ mua đứt ]
[ dòng cuối: "Xem chi tiết và bảng giá" với mũi tên ]
```

Tương tác: rê chuột nâng thẻ 3px, viền chuyển sang --sp-accent, ảnh phóng nhẹ 1.03.
Toàn thẻ bấm được, có :focus-visible rõ ràng để đi bằng bàn phím.

Ô "Sắp ra mắt": nền --surface viền đứt, icon dấu cộng, chữ
"Đang phát triển sản phẩm mới. Để lại Zalo để nhận tin trước." kèm một ô nhập
số điện thoại và nút gửi. Đây là công cụ gom lead, đừng bỏ.

### 4.5 Vì sao mua ở VietSoft AI

Bố cục **2 cột lệch**: cột trái là tiêu đề dính (position:sticky), cột phải là
danh sách 5 lý do xếp dọc, mỗi lý do có icon + tiêu đề + 2 dòng giải thích,
ngăn cách bằng đường 1px. Không dùng lưới thẻ đều nhau.

Năm lý do, viết đúng theo thứ tự này:

1. **Một tài khoản cho mọi phần mềm.** Mua thêm sản phẩm khác thì dùng chung tài khoản, mỗi phần mềm có hạn dùng riêng.
2. **Xử lý ngay trên máy bạn.** Video và tài liệu gốc không tải lên máy chủ nào cả.
3. **License theo mã máy.** Kích hoạt một lần, không phải đăng nhập lại mỗi lần mở. Đổi máy báo một câu là chuyển.
4. **Không tính phí theo phút.** Trả tiền cho thời hạn dùng, làm càng nhiều càng lợi.
5. **Hỗ trợ bằng tiếng Việt.** Nhắn Zalo có người thật trả lời trong giờ hành chính.

### 4.6 Cách mua, ba bước

Bố cục ngang, ba khối nối nhau bằng một đường kẻ mảnh có mũi tên. Mỗi khối:
số thứ tự bằng font mono màu vàng, tiêu đề, hai dòng mô tả, và một nhãn thời gian
màu xanh lơ.

```
01  Chọn sản phẩm và gói         nhãn: 1 phút
02  Chuyển khoản hoặc trả online  nhãn: 2 phút
03  Nhận tài khoản qua Zalo       nhãn: 5 phút
```

Dưới ba bước: một dòng nhỏ "Cần hoá đơn VAT thì báo trước khi chuyển khoản."

**Cấm** đặt tên bước là "Bước 1 / Bước 2 / Bước 3" thay cho nội dung thật.

### 4.7 Khách hàng nói gì

Bố cục **cuộn ngang có bám điểm** (scroll-snap-type:x mandatory), mỗi thẻ rộng
360px, hiện 2.5 thẻ ở desktop, 1.1 thẻ ở điện thoại. Có hai nút mũi tên trái phải.

Mỗi lời chứng thực:
- Tối đa **3 dòng** nội dung, cắt bớt nếu dài hơn.
- Năm ngôi sao vàng.
- Người nói: tên thật kiểu Việt Nam + nghề + tỉnh thành. Ví dụ: Trần Mỹ Hạnh,
  chủ shop mỹ phẩm, Cần Thơ. Không dùng tên chung chung, không dùng avatar hình trứng.
- Ảnh đại diện: chữ cái đầu trong vòng tròn nền --surface-3 chữ vàng.

Cần tối thiểu 5 lời chứng thực. Nội dung phải là câu nói thật của khách, nếu chưa
có thì để trống section này chứ không bịa.

### 4.8 Hỏi đáp

Accordion details/summary gốc, không dùng JavaScript. Dấu cộng xoay 45 độ
khi mở. Sáu câu, đúng thứ tự này:

1. Mua rồi có dùng được trên hai máy không?
2. Đổi máy mới thì có mất tiền không?
3. Chưa biết dùng thì có được hướng dẫn không?
4. Có xuất hoá đơn VAT không?
5. Không hài lòng thì hoàn tiền thế nào?
6. Mua một phần mềm rồi, sau mua thêm cái nữa có phải tạo tài khoản mới không?

### 4.9 CTA cuối

Khối lớn bo 24px, nền gradient từ --gold-soft sang --surface, viền vàng 30%.
Chia hai cột: trái là tiêu đề + một câu, phải là hai nút xếp dọc + một dòng chú thích.

```
Thử ba ngày trước đã.
Không cần thẻ, không cần cam kết. Cài xong dùng thử bằng chính công việc của bạn.

[ Dùng thử miễn phí ]  (vàng, lớn)
[ Nhắn Zalo ]          (viền, lớn)
Hỗ trợ cài đặt lần đầu miễn phí
```

### 4.10 Chân trang

Bốn cột: giới thiệu thương hiệu / Sản phẩm / Hỗ trợ / Tài khoản.
Hàng dưới cùng: bản quyền, điều khoản, bảo mật, hoàn tiền, và **thông tin pháp lý
thật** (tên đơn vị, mã số thuế, địa chỉ, số điện thoại). Khách Việt tra thông tin này
trước khi chuyển khoản, thiếu là mất đơn.

### 4.11 Thanh hành động dính đáy (chỉ điện thoại)

Dưới 640px hiện thanh cố định đáy màn hình gồm hai nút: Nhắn Zalo (viền) và
Dùng thử (vàng). Thân trang thêm padding-bottom:74px để không che nội dung.
Tôn trọng env(safe-area-inset-bottom).

---

## 5. ĐẶC TẢ TRANG SẢN PHẨM /san-pham/<ma>

Mọi trang sản phẩm dùng chung khuôn này. Khác nhau ở nội dung, ảnh, bảng giá.

### 5.1 Thứ tự section

| # | Section | Ghi chú |
|---|---|---|
| 1 | Nav (giống trang tổng) | Thêm đường dẫn phụ: VietSoft AI / NGÂN STUDIO |
| 2 | Hero sản phẩm | Chia đôi. Trái: tên, một câu chốt, giá từ, 2 nút. Phải: **video demo 30 giây** tự chạy, tắt tiếng, lặp, có nút bật tiếng. Nếu chưa có video thì dùng ảnh chụp màn hình thật. |
| 3 | Vấn đề rồi giải pháp | Hai cột so sánh: "Làm tay" và "Làm với phần mềm". Cột phải viền vàng. |
| 4 | Phần mềm làm được gì | 4 đến 6 khối, mỗi khối một ảnh chụp màn hình thật + tiêu đề + 2 dòng. Xen kẽ trái phải **tối đa 2 lần liên tiếp**, khối thứ 3 phải đổi sang bố cục khác (ví dụ full width). |
| 5 | Bảng giá của riêng sản phẩm này | 4 gói: Dùng thử / 1 tháng / 1 năm / Vĩnh viễn. Gói 1 năm gắn nhãn "Chọn nhiều nhất", viền vàng, nền gradient. Ghi rõ giá gạch ngang và phần trăm tiết kiệm. |
| 6 | Yêu cầu máy tính | Bảng gọn: hệ điều hành, RAM, ổ cứng, card đồ hoạ. Khách kỹ thuật luôn tìm mục này. |
| 7 | Cách mua ba bước | Giống trang tổng, tái dùng component |
| 8 | Đánh giá của người dùng sản phẩm này | Riêng cho sản phẩm, không dùng chung |
| 9 | Hỏi đáp riêng sản phẩm | 5 đến 6 câu đặc thù |
| 10 | Sản phẩm khác của VietSoft AI | Dải ngang các sản phẩm còn lại, dẫn về trang của chúng. **Bắt buộc có**, đây là chỗ bán chéo. |
| 11 | CTA cuối + chân trang | Giống trang tổng |

### 5.2 Dữ liệu bảng giá (chốt cứng, dùng đúng con số này)

**NGÂN STUDIO**

| Gói | Giá | Giá gốc | Ghi chú |
|---|---|---|---|
| Dùng thử | 0đ | | 3 ngày, đủ tính năng, có dấu chìm, tối đa 10 video |
| 1 tháng | 399.000đ / tháng | | Đủ tính năng, không dấu chìm, xuất không giới hạn |
| 1 năm (chọn nhiều nhất) | 2.990.000đ / năm | 4.788.000đ | Tiết kiệm 38% |
| Vĩnh viễn | 5.990.000đ | | Trả một lần, cập nhật trọn đời |

**THƯ KÝ AI**

| Gói | Giá | Giá gốc | Ghi chú |
|---|---|---|---|
| Dùng thử | 0đ | | 3 ngày, tối đa 3 cuộc họp |
| 1 tháng | 199.000đ / tháng | | Không giới hạn cuộc họp, có kho tài liệu nội bộ |
| 1 năm (chọn nhiều nhất) | 1.490.000đ / năm | 2.388.000đ | Tiết kiệm 38% |
| Vĩnh viễn | 2.990.000đ | | Trả một lần, cập nhật trọn đời |

**TRỌN BỘ 2 PHẦN MỀM** (hiển thị ở trang tổng, mục cửa hàng)

| Gói | Giá | Giá gốc |
|---|---|---|
| Trọn bộ 1 năm | 3.990.000đ | 4.480.000đ |
| Trọn bộ vĩnh viễn | 7.790.000đ | 8.980.000đ |
| Đội nhóm từ 3 máy | Liên hệ báo giá | |

Định dạng số: dấu chấm ngăn nghìn theo chuẩn Việt Nam (toLocaleString('vi-VN')),
đơn vị đ viết liền sau số, dùng font-variant-numeric: tabular-nums.

### 5.3 Nội dung sản phẩm

**NGÂN STUDIO** danh mục: Sản xuất video AI, màu nhận diện #E8B54B

Câu chốt: "Từ kịch bản chữ ra video hoàn chỉnh có giọng đọc, phụ đề, nhạc nền và thumbnail."

Bốn lợi ích:
- Xuất hàng loạt, một kịch bản ra nhiều tỉ lệ khung hình cùng lúc
- Giọng đọc tiếng Việt ba miền, chỉnh được tốc độ và ngắt nghỉ
- Phụ đề tự động, tự canh dòng theo nhịp nói
- Thư viện mẫu theo ngành: review, bán hàng, khoá học, tin tức

**THƯ KÝ AI** danh mục: Trợ lý văn phòng, màu nhận diện #4FD1D9

Câu chốt: "Ngồi họp thì ghi biên bản, hết họp có ngay bản tóm tắt và danh sách việc cần làm."

Bốn lợi ích:
- Ghi âm cuộc họp và tách lời từng người nói
- Xuất biên bản đúng thể thức Word, điền sẵn phần đầu văn bản
- Hỏi đáp trên kho tài liệu của riêng cơ quan bạn
- Chạy được cả khi mất mạng, dữ liệu nằm trong máy

---

## 6. NGUỒN DỮ LIỆU SẢN PHẨM

File assets/du-lieu/san-pham.js là nguồn sự thật duy nhất. Trang tổng đọc file này
để dựng dải "Sản phẩm khác", và trang sản phẩm đọc để dựng bảng giá.

```js
window.VIETSOFT_SAN_PHAM = [
  {
    ma: "ngan-studio",
    ten: "NGAN STUDIO",
    danhMuc: "San xuat video AI",
    mauNhanDien: "#E8B54B",
    cauChot: "Tu kich ban chu ra video hoan chinh co giong doc, phu de, nhac nen va thumbnail.",
    loiIch: ["...", "...", "..."],
    anhBia: "/assets/anh/ngan-studio/bia.webp",
    duongDan: "/san-pham/ngan-studio",
    giaTu: 399000,
    giaMuaDut: 5990000,
    dangBan: true,
    goi: [ /* xem muc 5.2 */ ]
  }
  // them san pham moi o day
];
```

Khi ghép vào Flask, mảng này được thay bằng truy vấn bảng products và
product_plans, render qua Jinja2. Cấu trúc trường phải khớp tên cột trong CSDL
để không phải viết lớp chuyển đổi.

---

## 7. RESPONSIVE

| Điểm ngắt | Thay đổi |
|---|---|
| > 1000px | Bố cục đầy đủ như mô tả |
| <= 1000px | Hero về một cột. Bento sản phẩm về một cột. Bảng giá 2 cột. Menu giữa ẩn, hiện hamburger. |
| <= 640px | Đệm section còn 64px. Bảng giá 1 cột. Dải số liệu 2x2. Chân trang 1 cột. Hiện thanh dính đáy. |

Quy tắc bắt buộc:
- Chiều cao toàn màn hình dùng min-height:100dvh, **không dùng** 100vh.
- Bố cục nhiều cột dùng CSS Grid, **không dùng** phép tính phần trăm với flex.
- Mọi bố cục lệch phải khai báo rõ cách xếp lại ở dưới 768px ngay trong cùng file CSS.
- Vùng bấm tối thiểu 44x44px trên điện thoại.

---

## 8. HIỆU NĂNG, SEO, TIẾP CẬN

### 8.1 Hiệu năng (mục tiêu đo bằng Lighthouse mobile)

| Chỉ số | Mục tiêu |
|---|---|
| LCP | dưới 2.5 giây |
| CLS | dưới 0.1 |
| INP | dưới 200ms |
| Tổng dung lượng trang tổng | dưới 900KB |

Cách đạt:
- Ảnh dùng .webp, khai báo width và height, mọi ảnh dưới màn hình đầu đặt loading="lazy".
- Ảnh hero fetchpriority="high", không lazy, preload trong head.
- Font .woff2 self-host, font-display:swap, preload đúng 2 file cần cho màn hình đầu.
- CSS gộp thành một file, đặt trong head. JS đặt cuối body, có defer.
- Không thư viện ngoài. Không jQuery, không Bootstrap, không CDN.

### 8.2 SEO

Mỗi trang cần đủ: title mô tả rõ sản phẩm và thương hiệu, meta description 150-160
ký tự, link canonical, thẻ Open Graph (title/image/type=product).

Dữ liệu có cấu trúc JSON-LD: Organization ở trang tổng, SoftwareApplication + Offer
ở mỗi trang sản phẩm (có price, priceCurrency: VND, aggregateRating nếu có đánh giá thật).

Một trang chỉ một thẻ h1. Thứ bậc tiêu đề không được nhảy cấp.

### 8.3 Tiếp cận

- Mọi ảnh có alt mô tả đúng nội dung, ảnh trang trí để alt rỗng và aria-hidden="true".
- Đi hết trang bằng phím Tab được, thứ tự hợp lý, :focus-visible luôn nhìn thấy.
- Accordion dùng thẻ gốc details, không tự chế bằng div.
- Có link "Bỏ qua điều hướng" ở đầu trang.
- Tương phản đạt AA. Kiểm bằng công cụ trước khi bàn giao.

---

## 9. KẾ HOẠCH TRIỂN KHAI

### Giai đoạn 1. Nền móng (khoảng 1 ngày công)

| # | Việc | Sản phẩm giao | Nghiệm thu |
|---|---|---|---|
| 1.1 | Dựng cây thư mục theo mục 2.1 | Thư mục rỗng đúng cấu trúc | Đúng từng tên file |
| 1.2 | Tải font Be Vietnam Pro và JetBrains Mono về assets/font/ | 4 file .woff2 | Mở trang thấy đúng font, không nháy |
| 1.3 | Dựng bộ icon sprite | assets/icon/sprite.svg | 16 icon gọi được bằng use |
| 1.4 | Viết vietsoft.css: tokens + nút + nav + chân trang + tiện ích | 1 file CSS | Mở trang trắng, các biến CSS có giá trị đúng |
| 1.5 | Viết vietsoft.js: reveal, đếm số, hamburger, dock | 1 file JS | Tắt JS trang vẫn đọc được toàn bộ nội dung |

### Giai đoạn 2. Trang tổng (khoảng 1.5 ngày công)

| # | Việc | Nghiệm thu |
|---|---|---|
| 2.1 | Nav + hero | Hero vừa đúng một màn hình 1440x900, H1 không quá 2 dòng |
| 2.2 | Dải số liệu | Số chạy đếm một lần khi cuộn tới |
| 2.3 | Bento cửa hàng sản phẩm | Bấm bất kỳ đâu trong thẻ đều mở trang sản phẩm |
| 2.4 | Vì sao chọn (2 cột, tiêu đề dính) | Cột trái dính đúng, không đè nav |
| 2.5 | Cách mua + đánh giá cuộn ngang + hỏi đáp | Cuộn ngang bám điểm mượt trên điện thoại |
| 2.6 | CTA cuối + chân trang + dock điện thoại | Dock chỉ hiện dưới 640px |

### Giai đoạn 3. Trang sản phẩm (khoảng 1.5 ngày công)

| # | Việc | Nghiệm thu |
|---|---|---|
| 3.1 | Dựng _khuon-san-pham.html đủ 11 section | Khuôn chạy được độc lập |
| 3.2 | Nhân bản thành ngan-studio.html, đổ nội dung mục 5.3 | Giá khớp bảng 5.2 tuyệt đối |
| 3.3 | Nhân bản thành thu-ky-ai.html | Như trên |
| 3.4 | Dải bán chéo "Sản phẩm khác" | Trang NGÂN STUDIO dẫn sang THƯ KÝ AI và ngược lại |

### Giai đoạn 4. Ảnh và nội dung thật (phụ thuộc chủ dự án)

Cần chủ dự án cung cấp, đây là việc chặn:
- Ảnh chụp màn hình thật của cả 2 phần mềm, tối thiểu 4 ảnh mỗi sản phẩm, 1600px chiều rộng.
- Video demo 30 giây mỗi sản phẩm (.mp4 H.264, dưới 3MB, không tiếng).
- Logo VietSoft AI dạng .svg.
- Tối thiểu 5 lời chứng thực thật kèm tên, nghề, tỉnh thành.
- Thông tin pháp lý: tên đơn vị, mã số thuế, địa chỉ, số điện thoại.
- Số license đã cấp thật tính đến ngày lên trang.

Trước khi có các thứ này, dùng ảnh tạm https://picsum.photos/seed/<mo-ta>/1600/1200
và đánh dấu rõ "TẠM: thay bằng ảnh thật" ở từng chỗ. Không được vẽ ảnh chụp
màn hình giả bằng thẻ div.

### Giai đoạn 5. Kiểm tra và bàn giao (0.5 ngày công)

- Chạy Lighthouse mobile cả 3 trang, đạt ngưỡng mục 8.1.
- Kiểm trên Chrome, Safari, Firefox, và điện thoại thật (Android + iPhone).
- Đi hết trang bằng bàn phím.
- Bật prefers-reduced-motion kiểm tra không còn animation nào chạy.
- Chạy đối chiếu toàn bộ checklist mục 10.

### Giai đoạn 6. Ghép vào Flask (làm sau, ngoài phạm vi giao diện)

- Chuyển .html thành Jinja2 template, tách base.html chứa nav và chân trang.
- Danh sách sản phẩm và bảng giá đọc từ bảng products, product_plans trong MySQL.
- Nút mua trỏ tới luồng đặt hàng đã có.
- Giữ nguyên đường dẫn /san-pham/<ma> để không hỏng SEO về sau.

---

## 10. CHECKLIST NGHIỆM THU (bắt buộc chạy hết trước khi báo xong)

Bố cục và thị giác
- [ ] Hero vừa trong một màn hình, H1 tối đa 2 dòng, đoạn dẫn tối đa 20 từ
- [ ] Nav nằm trên một dòng ở desktop, cao không quá 80px
- [ ] Không có hai section nào dùng cùng một kiểu bố cục
- [ ] Không quá 3 nhãn nhỏ viết hoa (eyebrow) trên toàn trang
- [ ] Lưới bento có số ô đúng bằng số nội dung, không ô trống
- [ ] Một hệ bo góc duy nhất, một màu nhấn duy nhất trên toàn trang
- [ ] Toàn trang nền tối, không section nào lật sang nền sáng

Nội dung
- [ ] Không có ký tự gạch ngang dài (em dash) ở bất kỳ đâu người dùng nhìn thấy
- [ ] Nhãn nút tối đa 3 từ, không xuống dòng ở desktop
- [ ] Mỗi ý định chỉ một nhãn nút duy nhất trên toàn trang
- [ ] Lời chứng thực tối đa 3 dòng, có tên thật, nghề, tỉnh thành
- [ ] Không có con số bịa kiểu 99.99%, mọi số liệu đều tra được nguồn
- [ ] Đọc lại từng chữ hiển thị, không còn câu tối nghĩa hay sai ngữ pháp

Kỹ thuật
- [ ] Không dùng window.addEventListener('scroll')
- [ ] Không có ảnh chụp màn hình giả vẽ bằng div
- [ ] Không tự vẽ path SVG icon bằng tay
- [ ] Dùng min-height:100dvh, không dùng 100vh
- [ ] prefers-reduced-motion tắt sạch animation
- [ ] Tắt JavaScript vẫn đọc và mua được (form vẫn submit được)
- [ ] Lighthouse mobile: LCP dưới 2.5s, CLS dưới 0.1

Thương mại
- [ ] Mỗi màn hình cuộn qua đều nhìn thấy ít nhất một CTA
- [ ] Giá trên trang tổng khớp tuyệt đối với giá trong trang sản phẩm
- [ ] Có thông tin pháp lý thật ở chân trang
- [ ] Có kênh Zalo ở ít nhất 3 chỗ: nav, cách mua, CTA cuối
- [ ] Trang sản phẩm nào cũng có dải bán chéo sang sản phẩm khác

---

## 11. VỀ FIGMA

Trạng thái hiện tại: **kết nối Figma chưa được cấp quyền** trong phiên làm việc này,
nên chưa dựng được file thiết kế nguồn qua công cụ tự động.

Cần biết trước khi kỳ vọng: Figma MCP chính thức hoạt động theo chiều **đọc file
Figma có sẵn để sinh code**, nó không tự vẽ ra bản thiết kế từ mô tả chữ. Vậy có
ba đường đi, chọn một:

**Đường A. Không cần Figma.** Code thẳng HTML/CSS theo tài liệu này, xem trên
trình duyệt, sửa qua trao đổi. Nhanh nhất, và vì đích đến vẫn là HTML cho Flask
nên không mất bước trung gian nào. Khuyến nghị dùng đường này.

**Đường B. Có Figma làm tài sản thiết kế.** Chủ dự án dựng khung trong Figma
(hoặc thuê dựng) theo đúng tokens mục 3, sau đó cấp quyền Figma MCP để đọc frame
và sinh code khớp 1:1. Hợp lý nếu về sau còn thuê designer bên ngoài sửa giao diện.

**Đường C. Code trước, dựng Figma sau.** Làm xong HTML, dùng plugin html.to.design
nhập ngược vào Figma để có file thiết kế lưu trữ. Được cả hai, tốn thêm ít công.

Để bật Figma: mở phần Connectors trên claude.ai và cấp quyền cho Figma, hoặc chạy
/mcp trong một phiên claude tương tác trên máy.

---

## 12. NHỮNG THỨ CHỦ DỰ ÁN CẦN QUYẾT TRƯỚC

1. Cổng thanh toán online muốn dùng (VNPay, MoMo, ZaloPay, PayOS). Chưa chốt thì
   giai đoạn đầu chỉ làm luồng chuyển khoản thủ công.
2. Tên pháp lý và mã số thuế để đặt ở chân trang.
3. Danh sách sản phẩm dự kiến bán thêm, để cân bố cục bento cho đúng số lượng.
4. Có làm video demo không, hay chỉ dùng ảnh chụp màn hình.
