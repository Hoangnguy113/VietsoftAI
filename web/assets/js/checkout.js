/**
 * VietSoft AI — Checkout & Automated Payment Engine (v3.1)
 * Hỗ trợ:
 *   1. Chuyển khoản VietQR MBBank / Vietcombank
 *   2. Cổng thanh toán tự động VNPay (ATM / Visa / Mastercard)
 *   3. Tự động thăm dò trạng thái đơn (Polling) và cấp tài khoản/mã kích hoạt tức thì trên màn hình.
 */
(function() {
  "use strict";

  var API_BASE = "";
  var pollTimer = null;

  function initCheckoutModal() {
    if (document.getElementById("vs-checkout-modal")) return;

    var modalHtml = `
    <div id="vs-checkout-modal" class="vs-modal-backdrop" style="display:none;" role="dialog" aria-modal="true">
      <div class="vs-modal-dialog">
        <button class="vs-modal-close" aria-label="Đóng">&times;</button>

        <!-- BƯỚC 1: NHẬP THÔNG TIN -->
        <div id="vs-step-form">
          <div class="vs-modal-head">
            <span class="vs-modal-badge" id="vs-order-prod-badge">SẢN PHẨM</span>
            <h3 id="vs-order-title" data-vi="Đặt mua bản quyền phần mềm" data-en="Order Software License">Đặt mua bản quyền phần mềm</h3>
            <p id="vs-order-sub" data-vi="Điền thông tin nhận mã bản quyền và kích hoạt tài khoản ngay." data-en="Fill in your details to receive license credentials immediately.">Điền thông tin nhận mã bản quyền và kích hoạt tài khoản ngay.</p>
          </div>

          <form id="vs-order-form">
            <input type="hidden" id="vs-input-product" value="ngan-studio">
            <input type="hidden" id="vs-input-plan" value="1month">
            <input type="hidden" id="vs-input-price" value="399000">

            <div class="vs-field">
              <label for="vs-cust-name" data-vi="Họ và tên của bạn" data-en="Your Full Name">Họ và tên của bạn</label>
              <input type="text" id="vs-cust-name" required placeholder="Nguyễn Văn A" data-vi-placeholder="Nguyễn Văn A" data-en-placeholder="John Doe">
            </div>

            <div class="vs-field-row">
              <div class="vs-field">
                <label for="vs-cust-phone" data-vi="Số điện thoại / Zalo" data-en="Phone / Zalo">Số điện thoại / Zalo</label>
                <input type="tel" id="vs-cust-phone" required placeholder="0866129355" data-vi-placeholder="0866129355" data-en-placeholder="+84 866 129 355">
              </div>
              <div class="vs-field">
                <label for="vs-cust-email" data-vi="Email nhận bản quyền" data-en="Email for License">Email nhận bản quyền</label>
                <input type="email" id="vs-cust-email" required placeholder="email@gmail.com" data-vi-placeholder="email@gmail.com" data-en-placeholder="email@gmail.com">
              </div>
            </div>

            <div class="vs-field">
              <label for="vs-cust-user" data-vi="Tên tài khoản mong muốn (hoặc bỏ trống)" data-en="Desired Username (Optional)">Tên tài khoản mong muốn (hoặc bỏ trống)</label>
              <input type="text" id="vs-cust-user" placeholder="username" data-vi-placeholder="Tên tài khoản" data-en-placeholder="username">
            </div>

            <div class="vs-field">
              <label data-vi="Phương thức thanh toán" data-en="Payment Method">Phương thức thanh toán</label>
              <div class="vs-methods-grid">
                <label class="vs-method-opt active">
                  <input type="radio" name="vs_payment_method" value="chuyen_khoan" checked>
                  <span class="vs-mo-icon">🏦</span>
                  <span class="vs-mo-text">
                    <b data-vi="Chuyển khoản VietQR" data-en="VietQR Transfer">Chuyển khoản VietQR</b>
                    <small data-vi="Quét mã mọi App ngân hàng" data-en="Scan with any banking app">Quét mã mọi App ngân hàng</small>
                  </span>
                </label>
                <label class="vs-method-opt">
                  <input type="radio" name="vs_payment_method" value="vnpay">
                  <span class="vs-mo-icon">💳</span>
                  <span class="vs-mo-text">
                    <b data-vi="Cổng VNPAY / Thẻ ATM" data-en="VNPAY / ATM Card">Cổng VNPAY / Thẻ ATM</b>
                    <small data-vi="Visa / Master / Napas" data-en="Visa / Master / Napas">Visa / Master / Napas</small>
                  </span>
                </label>
              </div>
            </div>

            <div class="vs-order-summary">
              <div class="vs-sum-row">
                <span id="vs-sum-prod-name">Gói bản quyền</span>
                <b id="vs-sum-price" class="tnum">399.000đ</b>
              </div>
              <div class="vs-sum-note" data-vi="✓ Bảo hành 1-đổi-1 · Kích hoạt trong 5 phút · Hoàn tiền 100% trong 7 ngày" data-en="✓ 1-on-1 Support · 5-Min Activation · 7-Day 100% Guarantee">
                ✓ Bảo hành 1-đổi-1 · Kích hoạt trong 5 phút · Hoàn tiền 100% trong 7 ngày
              </div>
            </div>

            <button type="submit" class="btn btn-gold vs-btn-submit" style="width:100%" data-vi="Tiến hành thanh toán →" data-en="Proceed to Payment →">
              Tiến hành thanh toán →
            </button>
          </form>
        </div>

        <!-- BƯỚC 2: THANH TOÁN CHUYỂN KHOẢN VIETQR -->
        <div id="vs-step-pay" style="display:none;">
          <div class="vs-modal-head">
            <span class="vs-modal-badge" style="background:#059669;color:#fff;">ĐƠN HÀNG ĐÃ TẠO</span>
            <h3 data-vi="Thanh toán chuyển khoản VietQR" data-en="VietQR Bank Transfer">Thanh toán chuyển khoản VietQR</h3>
            <p data-vi="Quét mã QR hoặc chuyển khoản theo đúng nội dung để hệ thống tự động kích hoạt." data-en="Scan QR code or transfer with the exact memo for automated activation.">Quét mã QR hoặc chuyển khoản theo đúng nội dung.</p>
          </div>

          <div class="vs-pay-box">
            <div class="vs-qr-img-box">
              <img id="vs-qr-image" src="" alt="Mã VietQR BIDV thanh toán" width="160" height="160" style="background:#fff;border-radius:8px;padding:4px;box-shadow:0 4px 12px rgba(0,0,0,.3)">
              <span style="font-size:11px;color:#94a3b8;margin-top:6px;display:block;" data-vi="Mở App Ngân hàng bất kỳ để quét VietQR" data-en="Open any Banking App to scan">Mở App Ngân hàng bất kỳ để quét</span>
              <button type="button" id="vs-toggle-qr-btn" style="background:transparent;border:none;color:var(--gold,#E8B54B);font-size:11px;cursor:pointer;text-decoration:underline;margin-top:4px;" data-vi="🔍 Xem thẻ QR gốc BIDV" data-en="🔍 View original BIDV QR Card">🔍 Xem thẻ QR gốc BIDV</button>
            </div>
            <div class="vs-bank-details">
              <div class="vs-bd-row">
                <span data-vi="Ngân hàng" data-en="Bank">Ngân hàng</span>
                <b id="vs-pay-bank">BIDV — PGD Đông Gia Lai</b>
              </div>
              <div class="vs-bd-row">
                <span data-vi="Số tài khoản" data-en="Account No.">Số tài khoản</span>
                <b><span id="vs-pay-acc">6222555368</span> <button type="button" class="vs-copy-btn" id="vs-copy-acc-btn" title="Sao chép">📋</button></b>
              </div>
              <div class="vs-bd-row">
                <span data-vi="Chủ tài khoản" data-en="Account Name">Chủ tài khoản</span>
                <b id="vs-pay-owner">HOANG CHI NGUY</b>
              </div>
              <div class="vs-bd-row">
                <span data-vi="Số tiền" data-en="Amount">Số tiền</span>
                <b id="vs-pay-amount" style="color:var(--gold,#E8B54B);font-size:16px;" class="tnum">399.000đ</b>
              </div>
              <div class="vs-bd-row" style="background:rgba(232,181,75,.1);padding:8px 10px;border-radius:6px;border:1px dashed var(--gold,#E8B54B);">
                <span data-vi="Nội dung CK" data-en="Memo">Nội dung CK</span>
                <b id="vs-pay-memo" style="color:var(--gold,#E8B54B);letter-spacing:1px;font-family:monospace;">VS-8921</b>
                <button type="button" class="vs-copy-btn" id="vs-copy-memo-btn" title="Sao chép">📋</button>
              </div>
            </div>
          </div>

          <div class="vs-live-status">
            <span class="vs-status-pulse"></span>
            <span id="vs-poll-status-text" data-vi="Đang chờ nhận tiền... Hệ thống tự kích hoạt sau khi nhận." data-en="Waiting for payment... System will auto-activate upon receipt.">Đang chờ nhận tiền... Hệ thống tự kích hoạt sau khi nhận.</span>
          </div>

          <div style="margin-top:18px;display:flex;gap:10px;">
            <a id="vs-zalo-link" class="btn btn-gold" style="flex:1;" target="_blank" rel="noopener" data-vi="Xác nhận qua Zalo (0866.129.355)" data-en="Confirm via Zalo (0866.129.355)">
              Xác nhận qua Zalo (0866.129.355)
            </a>
            <button type="button" class="btn btn-line" id="vs-btn-done" style="flex:none;" data-vi="Đã chuyển tiền" data-en="I have transferred">
              Đã chuyển tiền
            </button>
          </div>
        </div>

        <!-- BƯỚC 3: THÀNH CÔNG & HIỂN THỊ TÀI KHOẢN -->
        <div id="vs-step-success" style="display:none;text-align:center;padding:10px 0;">
          <div style="font-size:48px;margin-bottom:12px;">🎉</div>
          <h3 style="color:#57C98A;font-size:22px;margin:0 0 6px;" data-vi="Thanh Toán Thành Công!" data-en="Payment Successful!">Thanh Toán Thành Công!</h3>
          <p style="color:#98A2B2;font-size:14px;" data-vi="Bản quyền phần mềm của bạn đã được kích hoạt thành công." data-en="Your software license has been successfully activated.">Bản quyền phần mềm của bạn đã được kích hoạt thành công.</p>

          <div class="vs-success-box">
            <div class="vs-s-row">
              <span data-vi="Tài khoản" data-en="Username">Tài khoản</span>
              <b id="vs-suc-username" style="color:#F1F3F7;">-</b>
            </div>
            <div class="vs-s-row">
              <span data-vi="Mã bản quyền / Gói" data-en="Plan">Mã bản quyền / Gói</span>
              <b id="vs-suc-plan" style="color:var(--gold,#E8B54B);">-</b>
            </div>
            <div class="vs-s-row">
              <span data-vi="Hạn sử dụng" data-en="Expires At">Hạn sử dụng</span>
              <b id="vs-suc-expires" style="color:#57C98A;">-</b>
            </div>
          </div>

          <div style="margin-top:20px;display:flex;gap:10px;justify-content:center;">
            <a href="tai-khoan.html" class="btn btn-gold" data-vi="Xem tài khoản của tôi" data-en="View My Account">Xem tài khoản của tôi</a>
            <a href="dang-nhap.html" class="btn btn-line" data-vi="Mở màn hình đăng nhập" data-en="Open Login">Mở màn hình đăng nhập</a>
          </div>
        </div>

      </div>
    </div>
    `;

    var css = `
    .vs-modal-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.82);backdrop-filter:blur(10px);z-index:9999;display:flex;align-items:center;justify-content:center;padding:16px;animation:vsFadeIn .2s ease;}
    .vs-modal-dialog{background:#101319;border:1px solid #242A34;border-radius:18px;width:100%;max-width:540px;padding:30px 26px;position:relative;box-shadow:0 30px 80px rgba(0,0,0,.7);color:#F1F3F7;font-family:inherit;}
    .vs-modal-close{position:absolute;top:16px;right:18px;background:none;border:none;color:#98A2B2;font-size:24px;cursor:pointer;line-height:1;}
    .vs-modal-close:hover{color:#fff;}
    .vs-modal-head{margin-bottom:18px;}
    .vs-modal-badge{font-family:monospace;font-size:10px;letter-spacing:.14em;text-transform:uppercase;font-weight:700;background:var(--gold,#E8B54B);color:#14100A;padding:3px 9px;border-radius:999px;display:inline-block;margin-bottom:8px;}
    .vs-modal-head h3{font-size:20px;margin:0 0 4px;letter-spacing:-.02em;}
    .vs-modal-head p{font-size:13px;color:#98A2B2;margin:0;}
    .vs-field{display:flex;flex-direction:column;gap:5px;margin-bottom:12px;}
    .vs-field-row{display:grid;grid-template-columns:1fr 1fr;gap:12px;}
    .vs-field label{font-size:12px;font-weight:600;color:#F1F3F7;}
    .vs-field input{height:42px;background:#171B23;border:1px solid #242A34;border-radius:6px;padding:0 12px;color:#F1F3F7;font-size:13.5px;font-family:inherit;}
    .vs-field input:focus{border-color:var(--gold,#E8B54B);outline:none;}
    .vs-methods-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;}
    .vs-method-opt{display:flex;align-items:center;gap:8px;padding:10px 12px;background:#171B23;border:1px solid #242A34;border-radius:8px;cursor:pointer;transition:all .18s ease;}
    .vs-method-opt:hover{border-color:#4F5969;}
    .vs-method-opt.active{border-color:var(--gold,#E8B54B);background:rgba(232,181,75,.08);}
    .vs-method-opt input{display:none;}
    .vs-mo-icon{font-size:18px;}
    .vs-mo-text{display:flex;flex-direction:column;font-size:12px;line-height:1.3;}
    .vs-mo-text b{color:#F1F3F7;}
    .vs-mo-text small{color:#98A2B2;font-size:10.5px;}
    .vs-order-summary{background:#171B23;border:1px solid #242A34;border-radius:10px;padding:12px 16px;margin:14px 0 16px;}
    .vs-sum-row{display:flex;justify-content:space-between;align-items:center;font-size:14.5px;}
    .vs-sum-row b{font-size:18px;color:var(--gold,#E8B54B);}
    .vs-sum-note{font-size:11.5px;color:#57C98A;margin-top:6px;}
    .vs-pay-box{display:grid;grid-template-columns:160px 1fr;gap:16px;background:#171B23;border:1px solid #242A34;border-radius:12px;padding:16px;align-items:center;}
    .vs-qr-img-box{text-align:center;}
    .vs-qr-img-box img{width:100%;height:auto;border-radius:6px;background:#fff;padding:4px;}
    .vs-bank-details{display:flex;flex-direction:column;gap:7px;font-size:12.5px;}
    .vs-bd-row{display:flex;justify-content:space-between;align-items:center;}
    .vs-bd-row span{color:#98A2B2;}
    .vs-copy-btn{background:none;border:none;cursor:pointer;font-size:13px;padding:2px 4px;}
    .vs-live-status{display:flex;align-items:center;gap:8px;background:rgba(79,209,217,.08);border:1px solid rgba(79,209,217,.2);padding:8px 12px;border-radius:8px;margin-top:14px;font-size:12px;color:#4FD1D9;}
    .vs-status-pulse{width:8px;height:8px;border-radius:50%;background:#4FD1D9;animation:vsPulse 1.4s infinite;}
    .vs-success-box{background:#171B23;border:1px solid #242A34;border-radius:12px;padding:16px;margin:18px 0;text-align:left;display:flex;flex-direction:column;gap:10px;}
    .vs-s-row{display:flex;justify-content:space-between;font-size:13.5px;}
    .vs-s-row span{color:#98A2B2;}
    @keyframes vsPulse{0%{transform:scale(0.85);opacity:.6}50%{transform:scale(1.2);opacity:1}100%{transform:scale(0.85);opacity:.6}}
    @keyframes vsFadeIn{from{opacity:0;transform:scale(.97)}to{opacity:1;transform:scale(1)}}
    @media(max-width:540px){
      .vs-field-row,.vs-methods-grid,.vs-pay-box{grid-template-columns:1fr;}
      .vs-qr-img-box img{max-width:160px;margin:0 auto;}
    }
    `;

    var styleEl = document.createElement("style");
    styleEl.textContent = css;
    document.head.appendChild(styleEl);

    var div = document.createElement("div");
    div.innerHTML = modalHtml;
    document.body.appendChild(div.firstElementChild);

    // Xử lý chuyển đổi phương thức thanh toán
    var methodOpts = document.querySelectorAll(".vs-method-opt");
    methodOpts.forEach(function(opt) {
      opt.addEventListener("click", function() {
        methodOpts.forEach(function(o) { o.classList.remove("active"); });
        opt.classList.add("active");
      });
    });

    var modal = document.getElementById("vs-checkout-modal");
    modal.querySelector(".vs-modal-close").addEventListener("click", function() {
      if (pollTimer) clearInterval(pollTimer);
      modal.style.display = "none";
    });

    document.getElementById("vs-order-form").addEventListener("submit", handleOrderSubmit);
    document.getElementById("vs-btn-done").addEventListener("click", function() {
      alert("Cảm ơn bạn! Hệ thống đang xác nhận thanh toán và sẽ kích hoạt trong 1-3 phút.");
    });
  }

  window.openCheckout = function(productCode, planCode, price, prodName, planName) {
    initCheckoutModal();
    if (pollTimer) clearInterval(pollTimer);

    var modal = document.getElementById("vs-checkout-modal");
    document.getElementById("vs-step-form").style.display = "block";
    document.getElementById("vs-step-pay").style.display = "none";
    document.getElementById("vs-step-success").style.display = "none";

    document.getElementById("vs-input-product").value = productCode || "ngan-studio";
    document.getElementById("vs-input-plan").value = planCode || "1month";
    document.getElementById("vs-input-price").value = price || 399000;

    var formattedPrice = Number(price || 399000).toLocaleString("vi-VN") + "đ";
    document.getElementById("vs-order-prod-badge").textContent = (productCode === "thu-ky-ai" ? "THƯ KÝ AI" : (productCode === "combo" ? "COMBO VIETSOFT AI" : "NGÂN STUDIO"));
    document.getElementById("vs-sum-prod-name").textContent = (prodName || "Bản quyền") + " · " + (planName || "Gói tiêu chuẩn");
    document.getElementById("vs-sum-price").textContent = formattedPrice;

    modal.style.display = "flex";
  };

  function handleOrderSubmit(e) {
    e.preventDefault();
    var prod = document.getElementById("vs-input-product").value;
    var plan = document.getElementById("vs-input-plan").value;
    var price = Number(document.getElementById("vs-input-price").value) || 0;
    var name = document.getElementById("vs-cust-name").value;
    var phone = document.getElementById("vs-cust-phone").value;
    var email = document.getElementById("vs-cust-email").value;
    var username = document.getElementById("vs-cust-user").value || phone;

    var selectedMethod = "chuyen_khoan";
    var methodRadio = document.querySelector('input[name="vs_payment_method"]:checked');
    if (methodRadio) selectedMethod = methodRadio.value;

    var orderCode = "VS-" + Math.floor(1000 + Math.random() * 9000);
    var formattedPrice = price.toLocaleString("vi-VN") + "đ";

    // Mặc định VietQR BIDV
    var bankAccount = "6222555368";
    var qrUrl = "https://img.vietqr.io/image/BIDV-" + bankAccount + "-compact2.png?amount=" + price + "&addInfo=" + orderCode + "&accountName=HOANG%20CHI%20NGUY";

    document.getElementById("vs-qr-image").src = qrUrl;
    document.getElementById("vs-pay-amount").textContent = formattedPrice;
    document.getElementById("vs-pay-memo").textContent = orderCode;

    var isOriginalQR = false;
    var toggleBtn = document.getElementById("vs-toggle-qr-btn");
    if (toggleBtn) {
      toggleBtn.onclick = function() {
        isOriginalQR = !isOriginalQR;
        if (isOriginalQR) {
          document.getElementById("vs-qr-image").src = (window.VIETSOFT_BASE_PATH || "") + "assets/anh/thanh-toan/bidv-qr-hoangchinguy.png";
          toggleBtn.textContent = "🔄 Xem mã VietQR tự điền tiền";
        } else {
          document.getElementById("vs-qr-image").src = qrUrl;
          toggleBtn.textContent = "🔍 Xem thẻ QR gốc BIDV";
        }
      };
    }

    document.getElementById("vs-copy-acc-btn").onclick = function() {
      navigator.clipboard.writeText(bankAccount);
      alert("Đã sao chép số tài khoản: " + bankAccount);
    };

    document.getElementById("vs-copy-memo-btn").onclick = function() {
      navigator.clipboard.writeText(orderCode);
      alert("Đã sao chép nội dung chuyển khoản: " + orderCode);
    };

    var msg = encodeURIComponent("Chào VietSoft AI, tôi vừa đặt đơn " + orderCode + " mua gói " + plan + " (" + formattedPrice + ") cho SĐT " + phone + ". Nhờ kích hoạt giúp tôi.");
    document.getElementById("vs-zalo-link").href = "https://zalo.me/0866129355?text=" + msg;

    // Gửi đơn hàng lên Backend
    fetch(API_BASE + "/api/orders", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        product_code: prod,
        ma_goi: plan,
        customer_name: name,
        customer_phone: phone,
        customer_email: email,
        username: username,
        phuong_thuc: selectedMethod
      })
    }).then(function(r) { return r.json(); }).then(function(d) {
      if (d && d.ma_don) {
        orderCode = d.ma_don;
        document.getElementById("vs-pay-memo").textContent = orderCode;
        if (d.bank_info && d.bank_info.qr_image) {
          document.getElementById("vs-qr-image").src = d.bank_info.qr_image;
        }
        if (d.payment_url && selectedMethod === "vnpay") {
          window.location.href = d.payment_url;
          return;
        }
      }
      startPollingOrderStatus(orderCode, username);
    }).catch(function() {
      startPollingOrderStatus(orderCode, username);
    });

    document.getElementById("vs-step-form").style.display = "none";
    document.getElementById("vs-step-pay").style.display = "block";
  }

  function startPollingOrderStatus(orderCode, username) {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(function() {
      fetch(API_BASE + "/api/orders/" + orderCode)
        .then(function(r) { return r.json(); })
        .then(function(res) {
          if (res && res.ok && res.order && res.order.trang_thai === "da_duyet") {
            clearInterval(pollTimer);
            showSuccessScreen(res.order);
          }
        }).catch(function() {});
    }, 3000);
  }

  function showSuccessScreen(order) {
    document.getElementById("vs-step-pay").style.display = "none";
    document.getElementById("vs-step-form").style.display = "none";
    document.getElementById("vs-step-success").style.display = "block";

    document.getElementById("vs-suc-username").textContent = order.username || order.customer_phone || "-";
    document.getElementById("vs-suc-plan").textContent = order.product_code + " (" + order.ma_goi + ")";
    document.getElementById("vs-suc-expires").textContent = "Đã kích hoạt bản quyền đầy đủ";

    // Clear cart if successful
    if (window.VietSoftCart && window.VietSoftCart.clearCart) {
      window.VietSoftCart.clearCart();
    }
  }

  function openCartCheckout(cart) {
    if (!cart || cart.length === 0) return;
    initCheckoutModal();

    var totals = window.VietSoftCart ? window.VietSoftCart.getTotals() : { total: 0, subtotal: 0 };
    var isMultiple = cart.length > 1;
    var prodCode = isMultiple ? "combo" : cart[0].productCode;
    var planCode = isMultiple ? "combo_cart" : cart[0].planCode;
    var prodName = isMultiple ? "GIỎ HÀNG (" + cart.length + " PHẦN MỀM)" : cart[0].prodName;
    var planName = isMultiple ? (totals.isCombo ? "Gói Combo Giảm 20%" : "Đơn hàng tổng hợp") : cart[0].planName;
    var finalPrice = totals.total || (parseInt(cart[0].price, 10) || 399000);

    openModal(prodCode, planCode, finalPrice, prodName, planName);

    // Customise summary text to show all cart items
    var sumRow = document.getElementById("vs-sum-prod-name");
    if (sumRow && isMultiple) {
      var itemNames = cart.map(function(i) { return i.prodName + " (" + i.planName + ")"; }).join(" + ");
      sumRow.innerHTML = `<div>${prodName}</div><div style="font-size:12px;color:var(--ink-3);font-weight:normal">${itemNames}</div>`;
    }
  }

  window.openCheckout = openModal;
  window.VietSoftCheckout = {
    openModal: openModal,
    openCartCheckout: openCartCheckout
  };

  document.addEventListener("DOMContentLoaded", function() {
    initCheckoutModal();
    document.addEventListener("click", function(e) {
      var btn = e.target.closest("[data-buy-product]");
      if (btn) {
        e.preventDefault();
        var prod = btn.getAttribute("data-buy-product");
        var plan = btn.getAttribute("data-buy-plan");
        var price = btn.getAttribute("data-buy-price");
        var pName = btn.getAttribute("data-buy-prodname") || (prod === "thu-ky-ai" ? "THƯ KÝ AI" : (prod === "combo" ? "COMBO VIETSOFT AI" : "NGÂN STUDIO"));
        var plName = btn.getAttribute("data-buy-planname") || plan;
        openModal(prod, plan, price, pName, plName);
      }
    });
  });
})();
