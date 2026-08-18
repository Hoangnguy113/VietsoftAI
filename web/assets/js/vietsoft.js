(function(){
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function fmt(n){ return n.toLocaleString("vi-VN"); }

  function countTo(el, target, dur){
    if (reduce){ el.textContent = fmt(target); return; }
    var t0 = null;
    function step(t){
      if (t0 === null) t0 = t;
      var p = Math.min((t - t0) / dur, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(Math.round(target * eased));
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  // Scroll reveal
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(e){
      if (!e.isIntersecting) return;
      e.target.classList.add("in");
      io.unobserve(e.target);
    });
  }, { rootMargin: "0px 0px -6% 0px", threshold: .06 });

  function observeReveals() {
    document.querySelectorAll(".rv:not(.in)").forEach(function(el){ io.observe(el); });
  }
  observeReveals();

  // Number Counter
  var counted = false;
  var stripIO = new IntersectionObserver(function(entries){
    entries.forEach(function(e){
      if (!e.isIntersecting || counted) return;
      counted = true;
      document.querySelectorAll("[data-count]").forEach(function(el){
        countTo(el, +el.dataset.count, 1400);
      });
      stripIO.disconnect();
    });
  }, { threshold: .25 });
  var strip = document.querySelector(".strip");
  if (strip) stripIO.observe(strip);

  // Testimonial / Review Rail
  var rail = document.getElementById("rail");
  var prev = document.getElementById("railPrev");
  var next = document.getElementById("railNext");
  if (rail && prev && next){
    var scrollBy = function(dir){
      var card = rail.querySelector(".quote");
      var w = card ? card.getBoundingClientRect().width + 16 : 340;
      rail.scrollBy({ left: dir * w, behavior: reduce ? "auto" : "smooth" });
    };
    prev.addEventListener("click", function(){ scrollBy(-1); });
    next.addEventListener("click", function(){ scrollBy(1); });
  }

  // Mobile navigation burger & drawer
  var burger = document.querySelector(".burger");
  var navLinks = document.querySelector(".nav-links");
  if (burger && navLinks) {
    burger.addEventListener("click", function(e) {
      e.stopPropagation();
      var open = navLinks.classList.contains("nav-open");
      if (open) {
        navLinks.classList.remove("nav-open");
        burger.setAttribute("aria-expanded", "false");
        document.body.classList.remove("menu-locked");
      } else {
        navLinks.classList.add("nav-open");
        burger.setAttribute("aria-expanded", "true");
        document.body.classList.add("menu-locked");
      }
    });

    // Close mobile menu when clicking any nav link
    navLinks.querySelectorAll("a").forEach(function(a) {
      a.addEventListener("click", function() {
        navLinks.classList.remove("nav-open");
        burger.setAttribute("aria-expanded", "false");
        document.body.classList.remove("menu-locked");
      });
    });

    // Close when clicking outside
    document.addEventListener("click", function(e) {
      if (!navLinks.contains(e.target) && !burger.contains(e.target)) {
        navLinks.classList.remove("nav-open");
        burger.setAttribute("aria-expanded", "false");
        document.body.classList.remove("menu-locked");
      }
    });
  }


  // Copy to clipboard helper
  document.addEventListener("click", function(e){
    var copyBtn = e.target.closest("[data-copy]");
    if (copyBtn) {
      var textToCopy = copyBtn.getAttribute("data-copy");
      if (textToCopy && navigator.clipboard) {
        navigator.clipboard.writeText(textToCopy).then(function(){
          var originalText = copyBtn.innerHTML;
          copyBtn.innerHTML = '<span style="color:var(--good)">✓ Đã sao chép</span>';
          setTimeout(function(){
            copyBtn.innerHTML = originalText;
          }, 2000);
        });
      }
    }
  });

  // Re-observe when language changes
  window.addEventListener("vietsoft_lang_change", function(){
    setTimeout(observeReveals, 50);
  });
})();
