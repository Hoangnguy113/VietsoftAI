/**
 * cart.js — GIỎ HÀNG ĐA SẢN PHẨM & TÍNH TOÁN CHIẾT KHẤU COMBO (v3.1)
 * VietSoft AI Platform
 */
(function() {
  "use strict";

  var CART_KEY = "vietsoft_cart";
  var COMBO_DISCOUNT_PERCENT = 20; // Giảm 20% khi mua từ 2 sản phẩm trở lên

  function getCart() {
    try {
      var raw = localStorage.getItem(CART_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch (e) {
      return [];
    }
  }

  function saveCart(cart) {
    try {
      localStorage.setItem(CART_KEY, JSON.stringify(cart));
    } catch (e) {}
    updateCartUI();
    window.dispatchEvent(new CustomEvent("vietsoft_cart_updated", { detail: { cart: cart } }));
  }

  function addToCart(item) {
    var cart = getCart();
    // Check if already in cart
    var existingIndex = cart.findIndex(function(i) {
      return i.productCode === item.productCode && i.planCode === item.planCode;
    });

    if (existingIndex > -1) {
      // Already in cart -> bump quantity or notify
      cart[existingIndex].qty = (cart[existingIndex].qty || 1) + 1;
    } else {
      item.qty = item.qty || 1;
      cart.push(item);
    }

    saveCart(cart);
    showCartToast(item.prodName + " (" + item.planName + ")", "✓ Đã thêm vào giỏ hàng thành công!");
    openCartDrawer();
  }

  function removeFromCart(index) {
    var cart = getCart();
    if (index >= 0 && index < cart.length) {
      cart.splice(index, 1);
      saveCart(cart);
    }
  }

  function clearCart() {
    saveCart([]);
  }

  function calculateCartTotals(cart) {
    var subtotal = 0;
    var productCodes = {};
    cart.forEach(function(item) {
      var itemPrice = parseInt(item.price, 10) || 0;
      var itemQty = item.qty || 1;
      subtotal += itemPrice * itemQty;
      productCodes[item.productCode] = true;
    });

    var distinctProducts = Object.keys(productCodes).length;
    var isCombo = distinctProducts >= 2;
    var discount = isCombo ? Math.round(subtotal * (COMBO_DISCOUNT_PERCENT / 100)) : 0;
    var total = Math.max(0, subtotal - discount);

    return {
      subtotal: subtotal,
      isCombo: isCombo,
      distinctCount: distinctProducts,
      discount: discount,
      discountPercent: COMBO_DISCOUNT_PERCENT,
      total: total,
      itemCount: cart.reduce(function(acc, i) { return acc + (i.qty || 1); }, 0)
    };
  }

  function formatMoney(num) {
    return (num || 0).toLocaleString("vi-VN") + "đ";
  }

  function updateCartUI() {
    var cart = getCart();
    var totals = calculateCartTotals(cart);

    // Update cart badges
    var badges = document.querySelectorAll(".cart-count");
    badges.forEach(function(badge) {
      badge.textContent = totals.itemCount;
      badge.style.display = totals.itemCount > 0 ? "inline-flex" : "none";
    });

    // Render drawer content if open
    renderDrawerItems(cart, totals);
  }

  function showCartToast(title, msg) {
    var existing = document.getElementById("vs-cart-toast");
    if (existing) existing.remove();

    var toast = document.createElement("div");
    toast.id = "vs-cart-toast";
    toast.style.cssText = "position:fixed;top:80px;right:24px;z-index:9999;background:var(--surface);border:1px solid var(--gold);padding:14px 20px;border-radius:var(--r-m);box-shadow:0 10px 30px rgba(0,0,0,0.5);display:flex;align-items:center;gap:12px;animation:slideInRight 0.3s var(--ease);max-width:340px;color:var(--ink)";
    toast.innerHTML = `
      <div style="font-size:20px;color:var(--good)">✓</div>
      <div>
        <div style="font-weight:700;font-size:14px;color:var(--gold)">${title}</div>
        <div style="font-size:12.5px;color:var(--ink-2)">${msg}</div>
      </div>
    `;
    document.body.appendChild(toast);
    setTimeout(function() {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.4s ease";
      setTimeout(function() { toast.remove(); }, 400);
    }, 3000);
  }

  function initCartDrawer() {
    if (document.getElementById("vs-cart-drawer")) return;

    var drawerHtml = `
      <div id="vs-cart-drawer" class="vs-drawer-backdrop" style="display:none;" role="dialog" aria-modal="true">
        <div class="vs-drawer-panel">
          <div class="vs-drawer-head">
            <div style="display:flex;align-items:center;gap:10px">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color:var(--gold)"><circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/></svg>
              <h3 style="margin:0;font-size:18px">Giỏ hàng của bạn</h3>
            </div>
            <button class="vs-drawer-close" aria-label="Đóng" style="font-size:24px;cursor:pointer;color:var(--ink-3);background:none;border:none">&times;</button>
          </div>

          <div id="vs-drawer-body" class="vs-drawer-body">
            <!-- Danh sách sản phẩm render tại đây -->
          </div>

          <div class="vs-drawer-foot">
            <div id="vs-drawer-summary">
              <!-- Tổng tiền render tại đây -->
            </div>
            <div style="display:flex;gap:10px;margin-top:14px">
              <button id="vs-btn-cart-checkout" class="btn btn-gold" style="flex:1;min-height:48px;font-size:15px">Tiến hành thanh toán →</button>
            </div>
          </div>
        </div>
      </div>
    `;

    document.body.insertAdjacentHTML("beforeend", drawerHtml);

    // Bind close events
    var drawer = document.getElementById("vs-cart-drawer");
    drawer.querySelector(".vs-drawer-close").addEventListener("click", closeCartDrawer);
    drawer.addEventListener("click", function(e) {
      if (e.target === drawer) closeCartDrawer();
    });

    // Bind Checkout button
    document.getElementById("vs-btn-cart-checkout").addEventListener("click", function() {
      closeCartDrawer();
      var cart = getCart();
      if (cart.length === 0) return;
      if (window.VietSoftCheckout && window.VietSoftCheckout.openCartCheckout) {
        window.VietSoftCheckout.openCartCheckout(cart);
      }
    });
  }

  function renderDrawerItems(cart, totals) {
    var body = document.getElementById("vs-drawer-body");
    var sum = document.getElementById("vs-drawer-summary");
    var checkoutBtn = document.getElementById("vs-btn-cart-checkout");
    if (!body || !sum) return;

    if (cart.length === 0) {
      body.innerHTML = `
        <div style="text-align:center;padding:48px 16px;color:var(--ink-3)">
          <div style="font-size:48px;margin-bottom:12px">🛒</div>
          <div style="font-size:16px;font-weight:600;color:var(--ink-2);margin-bottom:6px">Giỏ hàng đang trống</div>
          <div style="font-size:13.5px">Hãy chọn một phần mềm và bấm "Thêm vào giỏ" để bắt đầu đặt mua.</div>
        </div>
      `;
      sum.innerHTML = "";
      if (checkoutBtn) checkoutBtn.disabled = true;
      return;
    }

    if (checkoutBtn) checkoutBtn.disabled = false;

    var itemsHtml = cart.map(function(item, idx) {
      var itemTotal = (parseInt(item.price, 10) || 0) * (item.qty || 1);
      return `
        <div class="vs-cart-item" style="display:flex;gap:14px;padding:14px;border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);margin-bottom:10px;align-items:center">
          <div style="width:40px;height:40px;border-radius:var(--r-s);background:var(--surface-2);display:grid;place-items:center;font-size:18px;flex:none">
            ${item.icon || "📦"}
          </div>
          <div style="flex:1;min-width:0">
            <div style="font-weight:700;font-size:14px;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${item.prodName}</div>
            <div style="font-size:12.5px;color:var(--gold);font-weight:600">${item.planName} · <span class="tnum">${formatMoney(item.price)}</span></div>
          </div>
          <button class="vs-cart-del-btn" data-cart-index="${idx}" title="Xóa khỏi giỏ" style="color:var(--bad);background:none;border:none;cursor:pointer;padding:6px;font-size:16px">
            🗑️
          </button>
        </div>
      `;
    }).join("");

    body.innerHTML = itemsHtml;

    // Summary block with Combo Discount notice
    var discountHtml = "";
    if (totals.isCombo) {
      discountHtml = `
        <div style="background:var(--good-soft);border:1px solid var(--good);border-radius:var(--r-s);padding:10px 14px;margin-bottom:12px;font-size:13px;color:var(--good)">
          🎉 <b>Chiết khấu Combo 20%:</b> Bạn được giảm <b class="tnum">-${formatMoney(totals.discount)}</b> khi mua đồng thời ${totals.distinctCount} phần mềm!
        </div>
      `;
    }

    sum.innerHTML = `
      ${discountHtml}
      <div style="display:flex;justify-content:space-between;font-size:14px;color:var(--ink-2);margin-bottom:6px">
        <span>Tạm tính (${totals.itemCount} sản phẩm):</span>
        <span class="tnum">${formatMoney(totals.subtotal)}</span>
      </div>
      ${totals.isCombo ? `
      <div style="display:flex;justify-content:space-between;font-size:14px;color:var(--good);margin-bottom:6px">
        <span>Giảm giá Combo (${totals.discountPercent}%):</span>
        <span class="tnum">-${formatMoney(totals.discount)}</span>
      </div>` : ""}
      <div style="display:flex;justify-content:space-between;font-size:17px;font-weight:800;color:var(--ink);padding-top:8px;border-top:1px solid var(--line-soft)">
        <span>Tổng thanh toán:</span>
        <span class="tnum" style="color:var(--gold)">${formatMoney(totals.total)}</span>
      </div>
    `;

    // Bind delete buttons
    body.querySelectorAll(".vs-cart-del-btn").forEach(function(btn) {
      btn.addEventListener("click", function() {
        var idx = parseInt(btn.getAttribute("data-cart-index"), 10);
        removeFromCart(idx);
      });
    });
  }

  function openCartDrawer() {
    initCartDrawer();
    var drawer = document.getElementById("vs-cart-drawer");
    if (drawer) {
      drawer.style.display = "flex";
      renderDrawerItems(getCart(), calculateCartTotals(getCart()));
      document.body.classList.add("menu-locked");
    }
  }

  function closeCartDrawer() {
    var drawer = document.getElementById("vs-cart-drawer");
    if (drawer) {
      drawer.style.display = "none";
      document.body.classList.remove("menu-locked");
    }
  }

  // Bind delegated click events on buttons with data-cart-add / data-buy-plan
  document.addEventListener("DOMContentLoaded", function() {
    initCartDrawer();
    updateCartUI();

    document.addEventListener("click", function(e) {
      var cartToggleBtn = e.target.closest(".cart-btn, [data-open-cart]");
      if (cartToggleBtn) {
        e.preventDefault();
        openCartDrawer();
        return;
      }

      var addBtn = e.target.closest("[data-cart-add]");
      if (addBtn) {
        e.preventDefault();
        var prodCode = addBtn.getAttribute("data-buy-product") || "ngan-studio";
        var planCode = addBtn.getAttribute("data-buy-plan") || "1month";
        var price = parseInt(addBtn.getAttribute("data-buy-price"), 10) || 399000;
        var prodName = addBtn.getAttribute("data-buy-prodname") || (prodCode === "thu-ky-ai" ? "THƯ KÝ AI" : "NGÂN STUDIO");
        var planName = addBtn.getAttribute("data-buy-planname") || "Gói bản quyền";
        var icon = prodCode === "thu-ky-ai" ? "🎙️" : "🎬";

        addToCart({
          productCode: prodCode,
          planCode: planCode,
          price: price,
          prodName: prodName,
          planName: planName,
          icon: icon
        });
      }
    });
  });

  // Export Cart API
  window.VietSoftCart = {
    getCart: getCart,
    addToCart: addToCart,
    removeFromCart: removeFromCart,
    clearCart: clearCart,
    getTotals: function() { return calculateCartTotals(getCart()); },
    open: openCartDrawer,
    close: closeCartDrawer
  };
})();
