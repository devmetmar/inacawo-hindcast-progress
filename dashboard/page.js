// Theme button, age of the data, and a reload on new data that keeps open sections open.
// Inlined by generate.py. Without it the page is light, shows UTC times and does not reload.
(function () {
  var root = document.documentElement, button = document.getElementById("theme"), loaded = Date.now();
  function label() {
    var name = "Switch to " + (root.dataset.theme === "light" ? "dark" : "light") + " theme";
    button.setAttribute("aria-label", name);
    button.title = name;
  }
  button.hidden = false;
  label();
  button.addEventListener("click", function () {
    var next = root.dataset.theme === "light" ? "dark" : "light";
    root.dataset.theme = next;
    try { localStorage.setItem("theme", next); } catch (e) {}
    label();
  });

  // Phones: the section links move behind a three-bar button beside the page menu.
  var jump = document.querySelector(".jump"), menu = document.querySelector(".menu");
  if (jump && menu) {
    var burger = document.createElement("button"), sheet = jump.cloneNode(true);
    burger.type = "button";
    burger.className = "burger";
    burger.setAttribute("aria-label", "Sections");
    burger.setAttribute("aria-controls", "sections-sheet");
    burger.innerHTML = "<span></span>";
    sheet.className = "sheet";
    sheet.id = "sections-sheet";
    var show = function (open) {
      sheet.hidden = !open;
      burger.setAttribute("aria-expanded", String(open));
    };
    show(false);
    menu.after(burger, sheet);
    document.body.classList.add("has-burger");
    burger.addEventListener("click", function () { show(sheet.hidden); });
    // Any click elsewhere, a chosen link or Escape closes it.
    document.addEventListener("click", function (e) { if (!burger.contains(e.target)) show(false); });
    addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !sheet.hidden) { show(false); burger.focus(); }
    });
  }

  function key(d) { return d.id || d.querySelector("summary").textContent; }
  var all = Array.from(document.querySelectorAll("details"));
  try {
    var saved = JSON.parse(sessionStorage.getItem("open"));
    sessionStorage.removeItem("open");
    if (saved && saved.page === location.pathname)
      all.forEach(function (d) { d.open = saved.open.indexOf(key(d)) >= 0; });
  } catch (e) {}

  function reveal() {
    var el = location.hash && document.getElementById(location.hash.slice(1));
    if (!el) return;
    for (var d = el; d; d = d.parentElement) if (d.tagName === "DETAILS") d.open = true;
    el.scrollIntoView();
  }
  if (!saved) reveal();
  addEventListener("hashchange", reveal);

  // Bars and rings fill up when they first come into view (style.css).
  if (window.IntersectionObserver) {
    var filling = ".strip, .tasks .bar, .ring, table.heat td, .rt-cards svg";
    // After our own reload, what is already on screen is shown as it was, not filled again.
    var quiet = saved ? Date.now() + 3000 : 0;
    var viewer = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add(Date.now() < quiet ? "full" : "seen");
        viewer.unobserve(e.target);
      });
    }, {threshold: .5});
    var watch = function (within) {
      within.querySelectorAll(filling).forEach(function (el) {
        if (!el.matches(".seen, .full")) viewer.observe(el);
      });
    };
    root.classList.add("fills");
    watch(document);
    // The runtime charts are drawn later, and redrawn when a filter changes.
    new MutationObserver(function () { watch(document); }).observe(document.body, {childList: true, subtree: true});
  }

  // Reload only when the published page holds newer data than the one on screen.
  var checked = loaded, checking = false;
  function newest(doc) {
    return Array.from(doc.querySelectorAll("time[data-live]"), function (t) {
      return t.getAttribute("datetime");
    }).sort().pop() || "";
  }
  // Not while the tab is hidden or text is selected for copying.
  function busy() { return document.hidden || !getSelection().isCollapsed || !!document.querySelector("dialog[open]"); }
  function check() {
    if (!document.body.dataset.reload || checking || busy()) return;
    checking = true;
    checked = Date.now();
    fetch(location.href, {cache: "no-store"})
      .then(function (r) { return r.ok ? r.text() : ""; })
      .then(function (html) {
        if (busy() || newest(new DOMParser().parseFromString(html, "text/html")) <= newest(document)) return;
        try {
          sessionStorage.setItem("open", JSON.stringify({page: location.pathname,
            open: all.filter(function (d) { return d.open; }).map(key)}));
        } catch (e) {}
        try { sessionStorage.setItem("runtime-keep", "1"); } catch (e) {}
        location.reload();
      })
      .catch(function () {})
      .then(function () { checking = false; });
  }
  function tick() {
    document.querySelectorAll("time[data-live]").forEach(function (t) {
      if (!t.dataset.at) t.dataset.at = t.textContent;
      var m = Math.max(0, Math.round((Date.now() - new Date(t.dateTime)) / 60000));
      var age = m < 1 ? "just now" : m < 60 ? m + " min ago"
        : m < 2880 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " days ago";
      var stale = m > 90;
      t.textContent = age + " (" + t.dataset.at + ")" + (stale ? " - auto-update may have stopped" : "");
      t.classList.toggle("warn", stale);
    });
    document.querySelectorAll("[data-since]").forEach(function (b) {
      b.hidden = Date.now() - new Date(b.dataset.since) > 90 * 60000;
    });
    if (Date.now() - checked >= 60000) check();
  }
  tick();
  setInterval(tick, 30000);
  // Background tabs get slow timers, so look again as soon as the tab is back.
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) { tick(); check(); }
  });
})();
