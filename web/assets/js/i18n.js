/**
 * VietSoft AI - Internationalization (i18n) Engine
 * Hỗ trợ chuyển đổi ngôn ngữ Tiếng Việt (VI) & Tiếng Anh (EN)
 */
(function() {
  "use strict";

  var currentLang = localStorage.getItem("vietsoft_lang") || "vi";

  // Common dictionary for shared components (Nav, Footer, Buttons, etc.)
  var dict = {
    vi: {
      "nav.products": "Sản phẩm",
      "nav.pricing": "Bảng giá",
      "nav.why": "Vì sao chọn",
      "nav.buy": "Cách mua",
      "nav.faq": "Hỏi đáp",
      "nav.account": "Tài khoản",
      "nav.login": "Đăng nhập",
      "nav.try_free": "Dùng thử miễn phí",
      "nav.try_3days": "Dùng thử 3 ngày",
      "nav.home": "Trang chủ",
      "btn.buy_now": "Mua ngay",
      "btn.try_now": "Dùng thử ngay",
      "btn.contact_zalo": "Nhắn tin Zalo tư vấn",
      "btn.view_features": "Xem tính năng",
      "btn.view_pricing": "Xem bảng giá",
      "btn.view_details": "Xem chi tiết",
      "btn.back_home": "Về trang chủ",
      "footer.tagline": "Nền tảng phần mềm AI cho người Việt. Một tài khoản, nhiều phần mềm, bản quyền vĩnh viễn hoặc theo tháng.",
      "footer.prod_title": "Sản phẩm",
      "footer.res_title": "Tài nguyên",
      "footer.guide": "Hướng dẫn kích hoạt",
      "footer.acc": "Tài khoản của tôi",
      "footer.legal_title": "Chính sách",
      "footer.terms": "Điều khoản dịch vụ",
      "footer.privacy": "Chính sách bảo mật",
      "footer.refund": "Chính sách hoàn tiền",
      "footer.support_title": "Hỗ trợ",
      "footer.support_desc": "Hỗ trợ kỹ thuật qua Zalo & UltraView từ 8:00 - 22:00 hàng ngày.",
      "footer.copyright": "© 2026 VietSoft AI. Phát triển bởi ThS. Hoàng Chí Ngụy. Toàn quyền bảo lưu.",
      "dock.try": "Dùng thử 3 ngày",
      "dock.buy": "Mua ngay"
    },
    en: {
      "nav.products": "Products",
      "nav.pricing": "Pricing",
      "nav.why": "Why Us",
      "nav.buy": "How to Buy",
      "nav.faq": "FAQ",
      "nav.account": "My Account",
      "nav.login": "Log In",
      "nav.try_free": "Try Free",
      "nav.try_3days": "Try 3 Days Free",
      "nav.home": "Home",
      "btn.buy_now": "Buy Now",
      "btn.try_now": "Start Free Trial",
      "btn.contact_zalo": "Contact via Zalo / Telegram",
      "btn.view_features": "Explore Features",
      "btn.view_pricing": "View Pricing",
      "btn.view_details": "Learn More",
      "btn.back_home": "Back to Home",
      "footer.tagline": "VietSoft AI - Premium AI software suite. One account, multiple tools, lifetime or flexible subscriptions.",
      "footer.prod_title": "Products",
      "footer.res_title": "Resources",
      "footer.guide": "Activation Guide",
      "footer.acc": "My Account",
      "footer.legal_title": "Legal",
      "footer.terms": "Terms of Service",
      "footer.privacy": "Privacy Policy",
      "footer.refund": "Refund Policy",
      "footer.support_title": "Support",
      "footer.support_desc": "Technical support via Zalo, Telegram & UltraViewer daily from 8:00 - 22:00 (UTC+7).",
      "footer.copyright": "© 2026 VietSoft AI. Developed by MSc. Hoang Chi Nguy. All rights reserved.",
      "dock.try": "3-Day Free Trial",
      "dock.buy": "Buy License"
    }
  };

  function setLanguage(lang) {
    if (lang !== "vi" && lang !== "en") lang = "vi";
    currentLang = lang;
    localStorage.setItem("vietsoft_lang", lang);
    document.documentElement.lang = lang;

    // 1. Update elements with data-vi and data-en
    document.querySelectorAll("[data-vi][data-en]").forEach(function(el) {
      var text = el.getAttribute("data-" + lang);
      if (text !== null) {
        if (el.getAttribute("data-i18n-html") === "true") {
          el.innerHTML = text;
        } else {
          el.textContent = text;
        }
      }
    });

    // 2. Update placeholders
    document.querySelectorAll("[data-vi-placeholder][data-en-placeholder]").forEach(function(el) {
      var ph = el.getAttribute("data-" + lang + "-placeholder");
      if (ph) el.setAttribute("placeholder", ph);
    });

    // 3. Update dictionary keys
    document.querySelectorAll("[data-i18n]").forEach(function(el) {
      var key = el.getAttribute("data-i18n");
      if (dict[lang] && dict[lang][key]) {
        el.textContent = dict[lang][key];
      }
    });

    // 4. Update titles if data-vi-title exists
    var titleEl = document.querySelector("title[data-vi][data-en]");
    if (titleEl) {
      var pageTitle = titleEl.getAttribute("data-" + lang);
      if (pageTitle) document.title = pageTitle;
    }

    // 5. Update Language Switcher UI buttons
    document.querySelectorAll(".lang-btn").forEach(function(btn) {
      var btnLang = btn.getAttribute("data-lang");
      if (btnLang === lang) {
        btn.classList.add("active");
        btn.setAttribute("aria-pressed", "true");
      } else {
        btn.classList.remove("active");
        btn.setAttribute("aria-pressed", "false");
      }
    });

    // Dispatch event for components that need custom rerendering
    window.dispatchEvent(new CustomEvent("vietsoft_lang_change", { detail: { lang: lang } }));
  }

  function registerTranslations(customDict) {
    if (!customDict) return;
    if (customDict.vi) Object.assign(dict.vi, customDict.vi);
    if (customDict.en) Object.assign(dict.en, customDict.en);
    setLanguage(currentLang);
  }

  function init() {
    // Bind click events on any language switcher buttons
    document.addEventListener("click", function(e) {
      var btn = e.target.closest(".lang-btn");
      if (btn) {
        e.preventDefault();
        var lang = btn.getAttribute("data-lang");
        if (lang) setLanguage(lang);
      }
    });

    setLanguage(currentLang);
  }

  // Auto init when DOM ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.VietSoftI18n = {
    getLang: function() { return currentLang; },
    setLang: setLanguage,
    register: registerTranslations
  };
})();
