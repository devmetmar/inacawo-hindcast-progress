// Runtime history on the Status page. generate.py publishes this file as runtime.js.
// The numbers are fetched when the section is first opened.
(function () {
  var box = document.getElementById("runtime-history");
  if (!box) return;
  var $ = function (id) { return document.getElementById(id); };
  var picks = $("rt-picks"), note = $("rt-note"), tiles = $("rt-tiles"), cards = $("rt-cards"), table = $("rt-table"),
    pop = $("rt-day"), from = $("rt-from"), to = $("rt-to"), days = null,
    pick = {process: "all", mode: "month", month: "", year: "", from: "", to: ""},
    current = null; // what is on screen, for the day popup

  var PREP = [["ungrib", "Ungrib"], ["metgrid", "Metgrid"], ["real", "Real"], ["swan", "Wave boundary"], ["forcing", "Ocean forcing"]],
    POST = [["ocean2d", "ocean2d"], ["ocean3d", "ocean3d"], ["wrf2d", "wrf2d"], ["wrf3d", "wrf3d"]],
    DOWN = [["download", "Download"]], MODEL = [["model", "Model run"]];
  function column(name, steps) {
    return {name: name, get: function (r) {
      // A sum with a step missing would look faster than it was.
      var found = steps.filter(function (s) { return s[0] in r; });
      return found.length === steps.length ? found.reduce(function (n, s) { return n + r[s[0]]; }, 0) : null;
    }};
  }
  function each(steps) { return steps.map(function (s) { return column(s[1], [s]); }); }
  var ALL = column("All steps", DOWN.concat(PREP, MODEL, POST));
  var GROUPS = [["Download", DOWN], ["Prep", PREP], ["Model run", MODEL], ["Post", POST]];
  var VIEWS = {
    all: {head: column("Model run", MODEL), parts: GROUPS.map(function (g) { return column(g[0], g[1]); }), total: ALL},
    download: {head: column("Download", DOWN), parts: each(DOWN)},
    model: {head: column("Model run", MODEL), parts: each(MODEL)},
    prep: {head: column("Prep", PREP), parts: each(PREP), total: column("Total", PREP)},
    post: {head: column("Post", POST), parts: each(POST), total: column("Total", POST)}
  };
  var NAMES = [["all", "All processes"], ["download", "Download"], ["prep", "Prep"], ["model", "Model run"], ["post", "Post-processing"]];
  var MODES = [["month", "By month"], ["year", "By year"], ["range", "Date range"]];
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  function text(s) {
    if (s === null) return "-";
    s = Math.round(s);
    if (s < 60) return s + "s";
    if (s < 3600) return Math.floor(s / 60) + "m " + String(s % 60).padStart(2, "0") + "s";
    var m = Math.round(s / 60);
    return Math.floor(m / 60) + "h " + String(m % 60).padStart(2, "0") + "m";
  }
  // Dates are plain YYYY-MM-DD strings; arithmetic is in UTC so no clock change shifts a day.
  function number(day) { return Date.UTC(+day.slice(0, 4), +day.slice(5, 7) - 1, +day.slice(8)) / 864e5; }
  function iso(n) { return new Date(n * 864e5).toISOString().slice(0, 10); }
  function nice(day) { return +day.slice(8) + " " + MONTHS[+day.slice(5, 7) - 1] + " " + day.slice(0, 4); }

  // Recorded days with a value between two dates, oldest first.
  function series(col, period) {
    return current.keys.filter(function (d) { return d >= period.from && d <= period.to; })
      .map(function (d) { return [d, col.get(days[d])]; }).filter(function (p) { return p[1] !== null; });
  }
  function stats(points) {
    if (!points.length) return null;
    var v = points.map(function (p) { return p[1]; }).sort(function (a, b) { return a - b; });
    var at = function (q) {
      var i = (v.length - 1) * q, low = Math.floor(i);
      return v[low] + (v[Math.ceil(i)] - v[low]) * (i - low);
    };
    return {n: v.length, min: v[0], median: at(.5), p90: at(.9), max: v[v.length - 1],
      sum: v.reduce(function (a, b) { return a + b; }, 0),
      slowest: points.reduce(function (a, b) { return b[1] > a[1] ? b : a; })};
  }
  function add(parent, tag, content, cls) {
    var el = document.createElement(tag);
    if (content !== undefined) el.textContent = content;
    if (cls) el.className = cls;
    return parent.appendChild(el);
  }
  function svg(parent, tag, attrs) {
    var el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs).forEach(function (k) { el.setAttribute(k, attrs[k]); });
    return parent.appendChild(el);
  }

  // The dates on screen, their name, and the stretch they are compared with.
  function period(months) {
    if (pick.mode === "month") {
      var before = months[months.indexOf(pick.month) + 1], end = function (m) {
        return iso(Date.UTC(+m.slice(0, 4), +m.slice(5), 0) / 864e5);
      };
      return {from: pick.month + "-01", to: end(pick.month), name: MONTHS[+pick.month.slice(5) - 1] + " " + pick.month.slice(0, 4),
        before: before && {from: before + "-01", to: end(before), name: MONTHS[+before.slice(5) - 1] + " " + before.slice(0, 4)}};
    }
    if (pick.mode === "year") {
      var y = +pick.year;
      return {from: y + "-01-01", to: y + "-12-31", name: String(y),
        before: {from: (y - 1) + "-01-01", to: (y - 1) + "-12-31", name: String(y - 1)}};
    }
    var a = number(pick.from), b = number(pick.to);
    return {from: pick.from, to: pick.to, name: nice(pick.from) + " to " + nice(pick.to),
      before: {from: iso(a - (b - a) - 1), to: iso(a - 1), name: "the " + (b - a + 1) + " days before"}};
  }

  // Options are replaced only when they change, so an open list is not reset under the reader.
  function options(id, pairs, value) {
    var list = $(id), key = JSON.stringify(pairs);
    if (list.dataset.key !== key) {
      list.textContent = "";
      list.dataset.key = key;
      pairs.forEach(function (p) { list.add(new Option(p[1], p[0])); });
    }
    list.value = value;
  }
  // Keep the choices on dates that have a record, so no view starts empty.
  function settle(months) {
    var latest = current.latest.slice(0, 7), years = months.map(function (m) { return m.slice(0, 4); });
    if (months.indexOf(pick.month) < 0) pick.month = latest;
    if (years.indexOf(pick.year) < 0) pick.year = pick.month.slice(0, 4);
    var last = current.keys[current.keys.length - 1], first = current.keys[0];
    if (!pick.to || pick.to > last || pick.to < first) pick.to = current.latest;
    if (!pick.from || pick.from < first || pick.from > last) pick.from = iso(Math.max(number(first), number(pick.to) - 29));
    if (pick.from > pick.to) { var swap = pick.from; pick.from = pick.to; pick.to = swap; }
    from.min = to.min = first;
    from.max = to.max = last;
    from.value = pick.from;
    to.value = pick.to;
  }
  function choose(months) {
    options("rt-process", NAMES, pick.process);
    options("rt-mode", MODES, pick.mode);
    var byMonth = pick.mode === "month";
    // Newest first, as in the list; the arrows walk it.
    var list = byMonth ? months : Array.from(new Set(months.map(function (m) { return m.slice(0, 4); })));
    var now = byMonth ? pick.month : pick.year, at = list.indexOf(now);
    options("rt-when", list.map(function (v) {
      return [v, byMonth ? MONTHS[+v.slice(5) - 1] + " " + v.slice(0, 4) : v];
    }), now);
    var go = function (i) {
      return function () {
        pick[byMonth ? "month" : "year"] = list[i];
        if (!byMonth) pick.month = months.filter(function (m) { return m.slice(0, 4) === list[i]; })[0];
        draw();
      };
    };
    [["rt-back", at + 1], ["rt-on", at - 1]].forEach(function (b) {
      $(b[0]).disabled = b[1] < 0 || b[1] >= list.length;
      $(b[0]).onclick = go(b[1]);
    });
    var latest = current.latest, starts = [7, 30, 90].map(function (n) {
      return [iso(Math.max(number(current.keys[0]), number(latest) - n + 1)), "Last " + n + " days"];
    });
    var match = starts.filter(function (p) { return pick.to === latest && p[0] === pick.from; })[0];
    options("rt-last", [["", "Recent\u2026"]].concat(starts), match ? match[0] : "");
    $("rt-step").hidden = pick.mode === "range";
    $("rt-range").hidden = pick.mode !== "range";
    picks.hidden = false;
  }

  // One bar per calendar day; a day without a record stays empty. Click for the day's detail.
  function chart(parent, col, points, s, span) {
    var first = number(span.from), length = number(span.to) - first + 1, gap = length > 62 ? 0 : 1;
    var root = svg(parent, "svg", {viewBox: "0 0 " + length * 10 + " 60", preserveAspectRatio: "none", role: "img",
      "aria-label": col.name + " per day, median " + text(s.median) + ", longest " + text(s.max) + " on " + nice(s.slowest[0])});
    points.forEach(function (p) {
      var x = (number(p[0]) - first) * 10, h = s.max ? Math.max(2, 58 * p[1] / s.max) : 2;
      var g = svg(root, "g", {class: p[1] > 1.25 * s.median ? "slow" : ""});
      svg(g, "title", {}).textContent = nice(p[0]) + ": " + text(p[1]) + ". Click for detail.";
      svg(g, "rect", {class: "hit", x: x, y: 0, width: 10, height: 60});
      svg(g, "rect", {class: "bar", x: x + gap, y: 60 - h, width: 10 - 2 * gap, height: h});
    });
    var y = 60 - (s.max ? 58 * s.median / s.max : 0);
    svg(root, "line", {x1: 0, x2: length * 10, y1: y, y2: y});
    // Bars can be thinner than a finger, so a click takes the nearest recorded day.
    root.addEventListener("click", function (e) {
      var edge = root.getBoundingClientRect(), at = first + (e.clientX - edge.left) / edge.width * length - .5;
      open(points.reduce(function (a, b) { return Math.abs(number(b[0]) - at) < Math.abs(number(a[0]) - at) ? b : a; })[0]);
    });
    var axis = add(parent, "div", undefined, "axis");
    add(axis, "span", nice(span.from));
    add(axis, "span", nice(span.to));
  }

  // The popup: every step of one day, each against the median of the period on screen.
  function open(day) {
    var record = days[day], i = current.shown.indexOf(day);
    $("rt-day-title").textContent = nice(day);
    var body = $("rt-day-body");
    body.textContent = "";
    var line = function (name, col, cls) {
      var value = col.get(record), s = stats(series(col, current.span)), tr = add(body, "tr", undefined, cls);
      add(tr, "th", name).scope = "row";
      add(tr, "td", text(value));
      add(tr, "td", s ? text(s.median) : "-");
      var change = value !== null && s && s.median ? 100 * (value / s.median - 1) : null;
      add(tr, "td", change === null ? "-" : Math.abs(change) < .5 ? "same" : (change > 0 ? "+" : "\u2212") + Math.abs(change).toFixed(0) + "%",
        change > 25 ? "slow" : "");
    };
    GROUPS.forEach(function (g) {
      line(g[0], column(g[0], g[1]), "group");
      if (g[1].length > 1) each(g[1]).forEach(function (c) { line(c.name, c, "step"); });
    });
    line("All steps", ALL, "group");
    $("rt-prev").disabled = i <= 0;
    $("rt-next").disabled = i < 0 || i >= current.shown.length - 1;
    $("rt-prev").onclick = function () { open(current.shown[i - 1]); };
    $("rt-next").onclick = function () { open(current.shown[i + 1]); };
    if (!pop.open) pop.showModal();
  }

  function tile(label, value, sub, slow) {
    var li = add(tiles, "li", undefined, slow ? "alert" : "");
    add(li, "span", label, "muted");
    add(li, "strong", value);
    add(li, "span", sub, "muted");
  }

  function draw() {
    var view = VIEWS[pick.process];
    current = {keys: Object.keys(days).filter(function (d) {
      return view.parts.some(function (c) { return c.get(days[d]) !== null; });
    }).sort()};
    // "Recent" ends at the newest day of the main step, not at a stray later download.
    current.latest = current.keys.filter(function (d) { return view.head.get(days[d]) !== null; }).pop()
      || current.keys[current.keys.length - 1];
    tiles.textContent = cards.textContent = table.textContent = "";
    note.textContent = "";
    if (!current.keys.length) { note.textContent = "No record for this process yet."; return; }
    var months = Array.from(new Set(current.keys.map(function (d) { return d.slice(0, 7); }))).reverse();
    settle(months);
    choose(months);
    try { sessionStorage.setItem("runtime", JSON.stringify(pick)); } catch (e) {}

    var span = current.span = period(months);
    var shown = current.shown = current.keys.filter(function (d) { return d >= span.from && d <= span.to; });
    if (!shown.length) { note.textContent = "No record between these dates."; return; }
    var columns = view.total ? view.parts.concat([view.total]) : view.parts;
    var head = view.head, mine = stats(series(head, span)), total = view.total && stats(series(view.total, span));
    var past = span.before && stats(series(head, span.before));
    tile("Days recorded", String(shown.length), total ? total.n + " with every step" : span.name);
    if (mine) {
      var change = past ? 100 * (mine.median / past.median - 1) : null;
      tile(head.name + ", median", text(mine.median), change === null ? "nothing earlier to compare"
        : Math.abs(change) < .5 ? "same as " + span.before.name
        : Math.abs(change).toFixed(0) + "% " + (change > 0 ? "slower" : "faster") + " than " + span.before.name, change > 10);
      tile("Longest " + head.name.toLowerCase(), text(mine.max), "on " + nice(mine.slowest[0]));
      tile(head.name + ", total", text(mine.sum), "job time over " + mine.n + " days");
    }

    // Long periods need the full width to keep one bar per day readable.
    cards.classList.toggle("wide", number(span.to) - number(span.from) > 61);
    view.parts.forEach(function (col) {
      var points = series(col, span), s = stats(points), card = add(cards, "li");
      add(card, "h3", col.name);
      if (!s) { add(card, "p", "No record in this period.", "muted"); return; }
      add(card, "strong", text(s.median));
      add(card, "span", " median of " + s.n + (s.n === 1 ? " day" : " days"), "muted");
      chart(card, col, points, s, span);
      var list = add(card, "dl");
      [["Min", s.min], ["90th pct", s.p90], ["Max", s.max]].forEach(function (pair) {
        var item = add(list, "div");
        add(item, "dt", pair[0], "muted");
        add(item, "dd", text(pair[1]));
      });
    });

    var top = table.createTHead().insertRow();
    ["Day"].concat(columns.map(function (c) { return c.name; })).forEach(function (n) { add(top, "th", n).scope = "col"; });
    var body = table.createTBody();
    shown.forEach(function (d) {
      var tr = body.insertRow(), first = add(tr, "th");
      first.scope = "row";
      var b = add(first, "button", d);
      b.type = "button";
      b.onclick = function () { open(d); };
      columns.forEach(function (c) { add(tr, "td", text(c.get(days[d]))); });
    });
  }

  function load() {
    if (!box.open || days) return;
    note.textContent = "Loading.";
    fetch("runtime.json", {cache: "no-cache"})
      .then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
      .then(function (data) {
        days = data.days;
        // Open on the month being simulated; without it, the newest month the model has reached.
        var run = Object.keys(days).filter(function (d) { return "model" in days[d]; }).sort().pop();
        pick.month = box.dataset.month || (run ? run.slice(0, 7) : "");
        pick.year = pick.month.slice(0, 4);
        try {
          // Choices are kept only across the page's own reload for new data, not a fresh visit.
          var kept = sessionStorage.getItem("runtime-keep");
          sessionStorage.removeItem("runtime-keep");
          var saved = kept && JSON.parse(sessionStorage.getItem("runtime"));
          if (saved && VIEWS[saved.process]) Object.keys(pick).forEach(function (k) { if (saved[k]) pick[k] = saved[k]; });
        } catch (e) {}
        draw();
      })
      .catch(function () { days = null; note.textContent = "Could not load the run times. Close and open to try again."; });
  }
  box.addEventListener("toggle", load);
  $("rt-process").addEventListener("change", function () { pick.process = this.value; draw(); });
  $("rt-mode").addEventListener("change", function () { pick.mode = this.value; draw(); });
  $("rt-when").addEventListener("change", function () {
    var value = this.value;
    if (pick.mode === "month") pick.month = value, pick.year = value.slice(0, 4);
    else {
      pick.year = value;
      if (pick.month.slice(0, 4) !== value) pick.month = value + pick.month.slice(4);
    }
    draw();
  });
  $("rt-last").addEventListener("change", function () {
    if (!this.value) return;
    pick.from = this.value;
    pick.to = current.latest;
    draw();
  });
  [from, to].forEach(function (input) {
    // A date typed by hand arrives piece by piece; wait until it is a whole one.
    input.addEventListener("change", function () {
      if (!days || input.value < input.min || input.value > input.max) return;
      pick[input === from ? "from" : "to"] = input.value;
      draw();
    });
  });
  $("rt-close").addEventListener("click", function () { pop.close(); });
  pop.addEventListener("click", function (e) { if (e.target === pop) pop.close(); });
  load();
})();
