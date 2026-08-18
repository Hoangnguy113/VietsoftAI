# 🚀 VietSoft AI — Nền Tảng Phần Mềm AI Chuyên Sâu Cho Người Việt

> **Hệ sinh thái phần mềm AI bản quyền trên máy tính (Windows Desktop):**
> 1. 🎬 **NGÂN STUDIO (Video AI):** Dây chuyền sản xuất video AI tự động 7 bước, Character Bible đồng nhất 97%, 5 luồng render song song.
> 2. 🎙️ **THƯ KÝ AI (Biên Bản Họp AI):** Thu âm kép Micro/Zoom, tách người nói Diarization 98%, soạn thảo Ribbon Word và xuất file `.docx` chuẩn Nghị định 30.

---

## 📁 Cấu Trúc Dự Án

```text
├── index.html                   # File điều hướng gốc cho GitHub Pages
├── web/                         # Giao diện Website Storefront & Quản lý (HTML5/CSS3/JS Vanilla)
│   ├── index.html               # Trang chủ Storefront (Chuẩn Techvio Glassmorphism)
│   ├── bang-gia.html            # Bảng giá chi tiết & Gói Combo trọn bộ
│   ├── tai-khoan.html           # Quản lý tài khoản cá nhân, xem máy online & giải phóng máy
│   ├── dang-nhap.html           # Đăng nhập nhanh (<50ms) & cảnh báo bảo mật
│   ├── quan-tri-noi-dung.html   # Trung tâm quản trị CMS & Đối soát doanh thu (Admin/Manager)
│   ├── dieu-khoan.html          # Điều khoản dịch vụ
│   ├── bao-mat.html             # Chính sách bảo mật Local First
│   ├── hoan-tien.html           # Chính sách hoàn tiền trong 7 ngày
│   ├── san-pham/                # Trang landing chi tiết từng sản phẩm
│   │   ├── ngan-studio.html     # Giới thiệu chi tiết Ngân Studio
│   │   └── thu-ky-ai.html       # Giới thiệu chi tiết Thư Ký AI
│   ├── huong-dan/               # Hướng dẫn sử dụng
│   │   └── kich-hoat.html       # Hướng dẫn 3 bước kích hoạt bản quyền
│   └── assets/                  # CSS tokens, JS engines, và hình ảnh thật
│       ├── css/vietsoft.css     # Design System chuẩn UI Pro Max
│       ├── js/checkout.js       # Bộ sinh mã VietQR Napas BIDV & giỏ hàng
│       ├── js/account.js        # Engine xác thực tài khoản & chống chạy song song
│       └── anh/                 # Hình ảnh sản phẩm, banner, ảnh chụp thật
│
├── Code web Ngan studio/        # Backend API, CSDL & Xác thực bản quyền
│   └── deploy_web/
│       ├── app.py               # Flask REST API Server
│       ├── core/                # Các module lõi
│       │   ├── license_manager.py  # Quản lý bản quyền, CMS & RBAC
│       │   ├── multi_product.py    # Quản lý đa sản phẩm, gói cước & đơn hàng
│       │   ├── sessions.py         # Chống chạy song song, Heartbeat (15s), Auto-Kick máy 1
│       │   ├── payment_gateways.py # Cổng thanh toán VietQR BIDV, PayOS, VNPay
│       │   └── email_notification.py # Worker gửi email đơn hàng về nguyhoangchi@gmail.com
│       └── test_all_features.py # Bộ kiểm thử tự động toàn diện (8/8 test suites)
```

---

## 🛠️ Hướng Dẫn Triển Khai Lên GitHub Pages & Tenten.vn

### Bước 1: Chuẩn Bị
- Đảm bảo đã có tài khoản GitHub ([github.com](https://github.com)).
- Đã cài đặt Git trên máy tính.

### Bước 2: Tạo Repository Trên GitHub
1. Đăng nhập vào [GitHub](https://github.com) → Chọn **New repository** (`+`).
2. Đặt tên repository (ví dụ: `vietsoft-ai` hoặc tên miền của bạn).
3. Chọn chế độ **Public**.
4. **Không** tích chọn *"Add a README file"* (vì dự án đã có sẵn README).
5. Bấm **Create repository**.

### Bước 3: Đẩy Mã Nguồn Lên GitHub (Terminal / PowerShell)
Mở cửa sổ Terminal tại thư mục dự án và chạy các lệnh sau:
```bash
git init
git add .
git commit -m "feat: VietSoft AI Platform - Storefront & Multi-Product License Engine"
git branch -M main
git remote add origin https://github.com/TÊN-USER-GITHUB/TÊN-REPO.git
git push -u origin main
```
*(Thay `TÊN-USER-GITHUB` và `TÊN-REPO` bằng thông tin thật của bạn trên GitHub).*

### Bước 4: Bật GitHub Pages
1. Truy cập vào Repository trên GitHub → Chọn tab **Settings**.
2. Ở thanh bên trái, chọn **Pages**.
3. Tại mục **Build and deployment** → **Source**: Chọn **Deploy from a branch**.
4. Chọn **Branch: `main`**, thư mục **`/ (root)`** → Bấm **Save**.
5. Đợi 1–2 phút, website sẽ hoạt động tại địa chỉ: `https://TÊN-USER.github.io/TÊN-REPO/`.

### Bước 5: Cấu Hình Tên Miền Riêng Từ Tenten.vn
#### 5.1. Cấu hình trên GitHub:
- Tại mục **Custom domain** trong **Settings → Pages**, nhập tên miền của bạn (ví dụ: `tenmien.com` hoặc `www.tenmien.com`) → Bấm **Save**.
- Tích chọn **Enforce HTTPS** (sau khi DNS hoàn tất xác thực).

#### 5.2. Cấu hình bản ghi DNS tại Tenten.vn:
Đăng nhập trang quản lý tên miền `id.tenten.vn` và cấu hình các bản ghi:

**1. Cho tên miền gốc (@):**
| Loại (Type) | Host / Tên | Giá trị (IP Address) |
| :---: | :---: | :---: |
| **A** | `@` | `185.199.108.153` |
| **A** | `@` | `185.199.109.153` |
| **A** | `@` | `185.199.110.153` |
| **A** | `@` | `185.199.111.153` |

**2. Cho tên miền con www:**
| Loại (Type) | Host / Tên | Giá trị (CNAME) |
| :---: | :---: | :---: |
| **CNAME** | `www` | `TÊN-USER.github.io` |

---

## 📞 Hỗ Trợ & Liên Hệ Quản Trị
- 👨‍💻 **Tác giả & Quản lý:** ThS. Hoàng Chí Ngụy
- 📞 **Hotline / Zalo:** `0866.129.355`
- ✉️ **Email:** `nguyhoangchi@gmail.com`
- 🏦 **Tài khoản thanh toán:** BIDV — STK: `6222555368` — Chủ TK: `HOANG CHI NGUY`
