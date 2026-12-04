(function () {
  var LABEL = {
    "codifier-flagged-error": "Drafting error flagged by the Code's editors",
    "dead-reference": "Cites law that is gone",
    "defunct-agency": "Names a defunct agency",
    "defunct-country": "Names a defunct country",
    "expired-authorization": "Funding authorization expired",
    "spent-deadline": "One-time deadline long past",
    "stale-dollar-amount": "Small fine never updated",
    "obsolete-technology": "Obsolete technology"
  };
  var PAGE = 40;
  var all = [], shown = PAGE, defect = "";
  var $ = function (id) { return document.getElementById(id); };
  var fmt = function (n) { return n.toLocaleString("en-US"); };
  var esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  };
  var titleCase = function (s) {
    return s.toLowerCase().replace(/\b[a-z]/g, function (c) { return c.toUpperCase(); })
      .replace(/\b(Of|The|And|For|In|On)\b/g, function (w) { return w.toLowerCase(); });
  };

  function route(f) {
    if (f.corpus === "cfr") {
      return "Petition " + (f.agency ? "the " + titleCase(f.agency) : "the issuing agency") + " for rulemaking, a right under 5 U.S.C. 553(e)";
    }
    return f.positive_law
      ? "Congress amends this section directly, usually through a technical-correction bill"
      : "Congress amends the underlying Act; this title of the Code only restates it";
  }

  function letter(f) {
    var quote = "The text now reads:\n\n\"" + f.evidence + "\"\n\n";
    if (f.corpus === "cfr") {
      return "To: " + (f.agency ? titleCase(f.agency) : "[issuing agency]") + "\n\n" +
        "Petition for rulemaking under 5 U.S.C. 553(e)\n\n" +
        "I petition the agency to amend " + f.cite + ". " + f.explanation + "\n\n" + quote +
        "Please correct this provision so the regulation matches current law.\n\n" +
        "[Your name]\n[Your address]";
    }
    return "Dear [Representative or Senator],\n\n" +
      "I am your constituent, and I am writing about a defect in " + f.cite + " (" + f.heading + "). " +
      f.explanation + "\n\n" + quote +
      "Please support a technical correction to fix this provision.\n\n" +
      "Sincerely,\n[Your name]\n[Your address]";
  }

  function filtered() {
    var q = $("q").value.trim().toLowerCase(), corpus = $("corpus").value, conf = $("conf").value;
    return all.filter(function (f) {
      if (defect && f.defect !== defect) return false;
      if (corpus && f.corpus !== corpus) return false;
      if (conf && f.confidence !== conf) return false;
      if (q) {
        if (!f._s) f._s = (f.cite + " " + f.heading + " " + (f.agency || "") + " " + f.explanation + " " + f.evidence).toLowerCase();
        if (f._s.indexOf(q) < 0) return false;
      }
      return true;
    });
  }

  function renderBars() {
    var by = {};
    all.forEach(function (f) {
      var b = by[f.defect] || (by[f.defect] = { usc: 0, cfr: 0 });
      b[f.corpus]++;
    });
    var keys = Object.keys(by).sort(function (a, b) { return by[b].usc + by[b].cfr - by[a].usc - by[a].cfr; });
    var max = Math.max.apply(null, keys.map(function (k) { return by[k].usc + by[k].cfr; }));
    $("bars").innerHTML = keys.map(function (k) {
      var b = by[k], total = b.usc + b.cfr;
      return '<button type="button" class="bar-row" data-defect="' + k + '" aria-pressed="' + (k === defect) + '"' +
        ' title="' + fmt(b.usc) + " in the US Code, " + fmt(b.cfr) + ' in regulations">' +
        '<span class="name">' + esc(LABEL[k] || k) + "</span>" +
        '<span class="track"><span class="u" style="width:' + (100 * b.usc / max) + '%"></span>' +
        '<span class="c" style="width:' + (100 * b.cfr / max) + '%"></span></span>' +
        '<span class="n">' + fmt(total) + "</span></button>";
    }).join("");
  }

  function renderList() {
    var rows = filtered();
    $("count").textContent = fmt(rows.length) + " of " + fmt(all.length) + " findings" +
      (defect ? " · " + (LABEL[defect] || defect) : "");
    if (!rows.length) {
      $("list").innerHTML = '<p class="empty">No findings match. Try another confidence level or clear the search.</p>';
      return;
    }
    var html = rows.slice(0, shown).map(function (f) {
      return '<article class="finding ' + f.confidence + '">' +
        '<div class="top"><span class="cite">' + esc(f.cite) + "</span>" +
        '<span class="head">' + esc(f.heading) + "</span></div>" +
        '<div class="top"><span class="pill">' + esc(LABEL[f.defect] || f.defect) + "</span>" +
        '<span class="pill conf ' + f.confidence + '">' + f.confidence + " confidence</span></div>" +
        '<p class="why">' + esc(f.explanation) + "</p>" +
        "<blockquote>" + esc(f.evidence) + "</blockquote>" +
        '<div class="route"><span><b>Fix route:</b> ' + esc(route(f)) + "</span>" +
        '<button type="button" class="copy" data-letter="' + f.id + '">Write to get this fixed</button></div>' +
        "</article>";
    }).join("");
    if (rows.length > shown) {
      html += '<button type="button" class="more" id="more">Show ' + Math.min(PAGE, rows.length - shown) + " more</button>";
    }
    $("list").innerHTML = html;
  }

  function setDefect(d) {
    defect = LABEL[d] ? d : "";
    shown = PAGE;
    Array.prototype.forEach.call(document.querySelectorAll(".bar-row"), function (b) {
      b.setAttribute("aria-pressed", String(b.dataset.defect === defect));
    });
    renderList();
  }

  $("bars").addEventListener("click", function (e) {
    var b = e.target.closest(".bar-row");
    if (!b) return;
    var d = b.dataset.defect === defect ? "" : b.dataset.defect;
    try { history.replaceState(null, "", d ? "#" + d : location.pathname); } catch (err) { /* hash is optional */ }
    setDefect(d);
  });
  $("list").addEventListener("click", function (e) {
    if (e.target.id === "more") { shown += PAGE; renderList(); return; }
    var c = e.target.closest(".copy");
    if (!c) return;
    if (c.dataset.letter) {
      var card = c.closest(".finding"), open = card.querySelector(".letter");
      if (open) { open.remove(); return; }
      var f = all.filter(function (x) { return x.id === c.dataset.letter; })[0];
      var box = document.createElement("div");
      box.className = "letter";
      var ta = document.createElement("textarea");
      ta.readOnly = true;
      ta.id = "letter-" + f.id;
      ta.setAttribute("aria-label", "Letter about " + f.cite);
      ta.value = letter(f);
      var btn = document.createElement("button");
      btn.type = "button"; btn.className = "copy"; btn.dataset.copy = "1"; btn.textContent = "Copy letter";
      box.appendChild(ta); box.appendChild(btn);
      card.appendChild(box);
      return;
    }
    var text = c.parentNode.querySelector("textarea");
    var done = function (t) { c.textContent = t; setTimeout(function () { c.textContent = "Copy letter"; }, 1800); };
    var manual = function () { text.focus(); text.select(); done("Selected. Press Ctrl+C to copy"); };
    try { navigator.clipboard.writeText(text.value).then(function () { done("Copied"); }, manual); }
    catch (err) { manual(); }
  });
  ["q", "corpus", "conf"].forEach(function (id) {
    $(id).addEventListener("input", function () { shown = PAGE; renderList(); });
  });
  window.addEventListener("hashchange", function () { setDefect(location.hash.slice(1)); });

  Promise.all([
    fetch("findings.json").then(function (r) { return r.json(); }),
    fetch("meta.json").then(function (r) { return r.json(); })
  ]).then(function (res) {
    all = res[0];
    var m = res[1];
    $("lede").innerHTML = "A scan of <b>" + fmt(m.usc) + "</b> US Code sections and <b>" + fmt(m.cfr) +
      "</b> federal regulation provisions on " + esc(m.scanned) + " found <b>" + fmt(all.length) +
      "</b> defects that can be checked against the text: citations to repealed law, agencies that no longer exist, lapsed funding and similar.";
    var words = m.usc_words + m.cfr_words, hours = words / 250 / 60;
    var facts = [
      [(words / 1e6).toFixed(1) + " million", "words of operative text in the US Code and federal regulations"],
      [fmt(Math.round(hours)) + " hours", "to read it once, or " + (hours / 2000).toFixed(1) + " years of full-time work"],
      [fmt(m.long_sentences), "sentences of 200 words or more in the US Code"],
      [fmt(m.longest_sentence.words) + " words", "in the longest sentence found, in " + m.longest_sentence.cite]
    ];
    $("facts").innerHTML = facts.map(function (x) {
      return '<div class="fact"><strong>' + esc(x[0]) + "</strong><span>" + esc(x[1]) + "</span></div>";
    }).join("");
    Array.prototype.forEach.call(document.querySelectorAll("#rules .n[data-n]"), function (el) {
      el.textContent = fmt(m.defects[el.dataset.n] || 0) + " findings";
    });
    $("rule-long").textContent = (words / 1e6).toFixed(0) + " million words";
    renderBars();
    setDefect(location.hash.slice(1));
  }).catch(function () {
    $("lede").textContent = "The findings file did not load. Reload the page to try again.";
  });
})();
