/* NovaMart motion engine - reveal on scroll, parallax, tilt, magnetic buttons,
   scroll progress, back-to-top. No dependencies; every effect is optional. */
(function () {
  "use strict";

  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  window.NM = window.NM || {};
  const NM = window.NM;
  NM.motion = {};

  const rafThrottle = (fn) => {
    let queued = false;
    return function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; fn(); });
    };
  };

  /* ---- reveal on scroll ------------------------------------------------- */
  const AUTO_REVEAL = [
    ".section-head", ".product-card", ".benefit", ".cat-tile", ".panel", ".metric",
    ".order-card", ".address-card", ".page-head", ".empty-state", ".auth-card",
    ".buy-box", ".summary", ".cart-list", ".filters", ".table-wrap",
    ".detail > *", ".deal-band > *", ".confirm",
  ].join(", ");

  function initReveal() {
    if (reduced || !("IntersectionObserver" in window)) return;
    const seen = new Set();
    const items = [];
    $$(AUTO_REVEAL).forEach((el) => {
      if (seen.has(el) || el.closest(".hero") || el.closest(".auth-art")) return;
      seen.add(el);
      items.push(el);
    });
    if (!items.length) return;

    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-in");
        io.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });

    items.forEach((el) => {
      // Only hide content that is below the fold: no flash for what is on screen.
      if (el.getBoundingClientRect().top < window.innerHeight * 0.92) return;
      const variant = el.dataset.reveal;
      if (variant) el.classList.add("reveal-" + variant);
      const siblings = el.parentElement ? Array.from(el.parentElement.children) : [];
      el.style.setProperty("--i", Math.min(siblings.indexOf(el), 6));
      el.classList.add("will-reveal");
      io.observe(el);
    });
  }

  /* ---- parallax --------------------------------------------------------- */
  function initParallax() {
    const els = $$("[data-parallax]");
    if (reduced || !els.length) return;
    const update = rafThrottle(() => {
      const vh = window.innerHeight;
      els.forEach((el) => {
        const speed = parseFloat(el.dataset.parallax) || 0.15;
        const r = el.getBoundingClientRect();
        const offset = r.top + r.height / 2 - vh / 2;
        el.style.transform = "translate3d(0," + (-offset * speed).toFixed(2) + "px,0)";
      });
    });
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  /* ---- 3D tilt ---------------------------------------------------------- */
  function initTilt() {
    if (reduced || !finePointer) return;
    $$("[data-tilt]").forEach((el) => {
      const max = parseFloat(el.dataset.tilt) || 6;
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        el.classList.add("is-tilting");
        el.style.setProperty("--ry", (px * max).toFixed(2) + "deg");
        el.style.setProperty("--rx", (-py * max).toFixed(2) + "deg");
      });
      el.addEventListener("pointerleave", () => {
        el.classList.remove("is-tilting");
        el.style.setProperty("--rx", "0deg");
        el.style.setProperty("--ry", "0deg");
      });
    });
  }

  /* ---- magnetic buttons -------------------------------------------------- */
  function initMagnetic() {
    if (reduced || !finePointer) return;
    $$("[data-magnetic]").forEach((el) => {
      const strength = parseFloat(el.dataset.magnetic) || 0.22;
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left - r.width / 2) * strength;
        const y = (e.clientY - r.top - r.height / 2) * strength;
        el.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px)";
      });
      el.addEventListener("pointerleave", () => { el.style.transform = ""; });
    });
  }

  /* ---- hero pointer depth ------------------------------------------------ */
  function initHeroDepth() {
    const hero = $(".hero");
    if (!hero || reduced || !finePointer) return;
    let px = 0, py = 0, queued = false;
    hero.addEventListener("pointermove", (e) => {
      const r = hero.getBoundingClientRect();
      px = (e.clientX - r.left) / r.width - 0.5;
      py = (e.clientY - r.top) / r.height - 0.5;
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => {
        queued = false;
        hero.style.setProperty("--mx", px.toFixed(3));
        hero.style.setProperty("--my", py.toFixed(3));
      });
    });
  }

  /* ---- sticky header state ----------------------------------------------- */
  function initHeader() {
    const header = $(".site-header");
    if (!header) return;
    const update = () => header.classList.toggle("is-scrolled", window.scrollY > 8);
    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  /* ---- scroll progress + back to top -------------------------------------- */
  function initChrome() {
    const bar = document.createElement("div");
    bar.className = "scroll-progress";
    bar.setAttribute("aria-hidden", "true");
    document.body.appendChild(bar);

    const top = document.createElement("button");
    top.type = "button";
    top.className = "to-top";
    top.setAttribute("aria-label", "Back to top");
    top.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-chevron"/></svg>';
    document.body.appendChild(top);
    top.addEventListener("click", () => window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" }));

    const update = rafThrottle(() => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const progress = max > 0 ? window.scrollY / max : 0;
      bar.style.transform = "scaleX(" + progress.toFixed(4) + ")";
      top.classList.toggle("show", window.scrollY > 600);
    });
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  /* ---- count up ----------------------------------------------------------- */
  function initCountUp() {
    const els = $$("[data-count]");
    if (!els.length || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        io.unobserve(el);
        const target = parseFloat(el.dataset.count);
        if (isNaN(target)) return;
        const prefix = el.dataset.countPrefix || "";
        const suffix = el.dataset.countSuffix || "";
        if (reduced) { el.textContent = prefix + target.toLocaleString() + suffix; return; }
        const start = performance.now();
        const step = (now) => {
          const t = Math.min(1, (now - start) / 900);
          const eased = 1 - Math.pow(1 - t, 3);
          el.textContent = prefix + Math.round(target * eased).toLocaleString() + suffix;
          if (t < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      });
    }, { threshold: 0.4 });
    els.forEach((el) => io.observe(el));
  }

  function boot() {
    initReveal();
    initParallax();
    initTilt();
    initMagnetic();
    initHeroDepth();
    initHeader();
    initChrome();
    initCountUp();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
