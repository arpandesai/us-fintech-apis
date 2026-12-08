// US Fintech APIs website: hamburger menu and search. Built by scripts/build_site.py.
(function () {
  var menu = document.getElementById("menu");
  var button = document.querySelector(".menu-btn");
  var scrim = document.querySelector(".scrim");

  function setOpen(open) {
    menu.classList.toggle("open", open);
    scrim.classList.toggle("open", open);
    button.setAttribute("aria-expanded", String(open));
    button.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    document.documentElement.classList.toggle("no-scroll", open);
    if (open) {
      var first = menu.querySelector("a");
      if (first) first.focus();
    } else {
      button.focus();
    }
  }

  if (menu && button && scrim) {
    button.addEventListener("click", function () {
      setOpen(!menu.classList.contains("open"));
    });
    document.querySelectorAll("[data-menu-close]").forEach(function (el) {
      el.addEventListener("click", function () { setOpen(false); });
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && menu.classList.contains("open")) setOpen(false);
    });
  }

  // Search (home page only)
  var input = document.getElementById("q");
  var data = document.getElementById("search-index");
  if (!input || !data) return;

  var items = JSON.parse(data.textContent);
  var results = document.getElementById("results");
  var count = document.getElementById("result-count");
  var categories = document.getElementById("categories");

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function render() {
    var terms = input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    if (!terms.length) {
      results.hidden = true;
      results.innerHTML = "";
      count.textContent = "";
      categories.hidden = false;
      return;
    }
    var found = [];
    items.forEach(function (it) {
      if (!terms.every(function (t) { return it.t.indexOf(t) !== -1; })) return;
      var name = it.n.toLowerCase();
      var provider = it.p.toLowerCase();
      var score = 0;
      terms.forEach(function (t) {
        if (name.indexOf(t) === 0) score += 4;
        else if (name.indexOf(t) !== -1) score += 3;
        else if (provider.indexOf(t) !== -1) score += 2;
        else if (it.c.toLowerCase().indexOf(t) !== -1) score += 1;
      });
      found.push([score, it]);
    });
    found.sort(function (a, b) { return b[0] - a[0] || a[1].n.localeCompare(b[1].n); });
    results.innerHTML = found.map(function (pair) {
      var it = pair[1];
      return '<li class="api"><div class="api-head"><a class="api-name" href="' + esc(it.u) + '">' + esc(it.n) +
        '</a><span class="api-provider">' + esc(it.p) + " · " + esc(it.c) + '</span></div><p class="api-summary">' +
        esc(it.s) + '</p><p class="chips"><span class="chip' + (it.k ? " ok" : "") + '">' + esc(it.b) +
        '</span><span class="chip">' + esc(it.g) + "</span></p></li>";
    }).join("");
    results.hidden = !found.length;
    categories.hidden = true;
    count.textContent = found.length
      ? found.length + (found.length === 1 ? " API matches" : " APIs match")
      : "No APIs match. Try a provider name, or a word like ACH, KYC or options.";
  }

  input.addEventListener("input", render);
  var preset = new URLSearchParams(window.location.search).get("q");
  if (preset) {
    input.value = preset;
    render();
  }
})();
