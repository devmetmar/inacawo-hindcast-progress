// Theme button, age of the data, and a reload that keeps open sections open.
// Inlined by generate.py. Without it the page is dark, shows UTC times and does not reload.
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

  function reload() {
    loaded = Date.now();
    fetch(location.href, {cache: "no-store"}).then(function (r) {
      if (!r.ok) return;
      try {
        sessionStorage.setItem("open", JSON.stringify({page: location.pathname,
          open: all.filter(function (d) { return d.open; }).map(key)}));
      } catch (e) {}
      location.reload();
    }).catch(function () {});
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
    // Not while the tab is hidden or text is selected for copying.
    if (document.body.dataset.reload && !document.hidden && getSelection().isCollapsed
        && Date.now() - loaded > 300000) reload();
  }
  tick();
  setInterval(tick, 30000);
})();
