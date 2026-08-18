/**
 * theme.js — QUẢN LÝ CHẾ ĐỘ GIAO DIỆN TỐI / SÁNG (DARK / LIGHT THEME)
 * VietSoft AI Platform
 */
(function() {
  "use strict";

  var THEME_KEY = "vietsoft_theme";

  function getSavedTheme() {
    var saved = localStorage.getItem(THEME_KEY);
    if (saved === "light" || saved === "dark") return saved;
    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
      return "light";
    }
    return "dark";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);

    // Update all theme toggle buttons
    var toggles = document.querySelectorAll(".theme-toggle");
    toggles.forEach(function(btn) {
      btn.setAttribute("data-current-theme", theme);
      btn.setAttribute("title", theme === "dark" ? "Chuyển sang giao diện Sáng" : "Chuyển sang giao diện Tối");
      btn.setAttribute("aria-label", theme === "dark" ? "Chuyển sang giao diện Sáng" : "Chuyển sang giao diện Tối");
    });

    window.dispatchEvent(new CustomEvent("vietsoft_theme_change", { detail: { theme: theme } }));
  }

  function toggleTheme() {
    var current = document.documentElement.getAttribute("data-theme") || getSavedTheme();
    var next = current === "light" ? "dark" : "light";
    applyTheme(next);
  }

  // Initialize theme immediately
  var initTheme = getSavedTheme();
  applyTheme(initTheme);

  // Bind click event delegation for any .theme-toggle button
  document.addEventListener("DOMContentLoaded", function() {
    applyTheme(getSavedTheme());

    document.addEventListener("click", function(e) {
      var btn = e.target.closest(".theme-toggle");
      if (btn) {
        e.preventDefault();
        toggleTheme();
      }
    });
  });

  // Listen to system OS preference changes
  if (window.matchMedia) {
    window.matchMedia("(prefers-color-scheme: light)").addEventListener("change", function(e) {
      if (!localStorage.getItem(THEME_KEY)) {
        applyTheme(e.matches ? "light" : "dark");
      }
    });
  }

  // Export helper
  window.VietSoftTheme = {
    getTheme: function() { return document.documentElement.getAttribute("data-theme") || "dark"; },
    setTheme: applyTheme,
    toggle: toggleTheme
  };
})();
