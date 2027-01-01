/* TideHR 招聘漏斗数据看板 — deterministic SVG/DOM renderer.
 * Pure DOM API. No Math.random / Date.now / performance.now.
 * All layout numbers derive from the engine snapshot (deterministic).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.FunnelRender = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var NS = "http://www.w3.org/2000/svg";
  var STAGES = ["投递", "简历筛选", "一面", "二面", "Offer", "入职"];

  function el(name, attrs, parent, text) {
    var node = document.createElementNS ? document.createElementNS(NS, name) : null;
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k)) node.setAttribute(k, attrs[k]);
      }
    }
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (parent) parent.appendChild(node);
    return node;
  }

  function svgSet(w, h) {
    var svg = document.getElementById("funnel-svg");
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    svg.setAttribute("viewBox", "0 0 " + w + " " + h);
    return svg;
  }

  function clear(id) {
    var node = document.getElementById(id);
    if (node) {
      while (node.firstChild) node.removeChild(node.firstChild);
    }
    return node;
  }

  /* ---------------------------------------------------------------- funnel */
  function renderFunnel(snap) {
    var W = 460, H = 372;
    var left = 128, barMax = 300, top = 18, barH = 44, gap = 13;
    var counts = snap.stages.map(function (s) { return s.count; });
    var maxCount = 0;
    counts.forEach(function (c) { if (c > maxCount) maxCount = c; });
    var svg = svgSet(W, H);
    var tick = snap.tick;
    for (var i = 0; i < 6; i++) {
      var s = snap.stages[i];
      var frac = maxCount > 0 ? (s.count > 0 ? 0.4 + 0.6 * (s.count / maxCount) : 0) : 0;
      var bw = Math.round(left + frac * (barMax - left)); // 40%..100% of barMax
      var y = top + i * (barH + gap);
      var g = el("g", { "class": "funnel-bar", "data-stage": String(i), tabindex: "0", role: "button" });
      svg.appendChild(g);
      var shape = el("rect", {
        "class": "bar-shape" + (((tick + i) % 6 === 0) ? " phase-active" : ""),
        x: String(left), y: String(y), width: String(bw - left), height: String(barH),
        rx: "6", fill: "#2456c4", "fill-opacity": String(0.28 + 0.14 * i), stroke: "#2456c4", "stroke-width": "1"
      }, g);
      el("text", { x: String(left + 8), y: String(y + 25), "font-weight": "700" }, g, s.name);
      el("text", { x: String(left + 8), y: String(y + 42), fill: "#1a2332" }, g, "人数 " + s.count);
      el("text", { x: String(bw + 10), y: String(y + 25), fill: "#5b6779" }, g, "转化 " + s.convText);
      if (i < 5) {
        el("path", {
          d: "M" + (left + 20) + " " + (y + barH + 4) +
             " l" + (bw - left - 40) + " 0 l-8 " + (gap - 8) + " l-8 -" + (gap - 8) + " z",
          fill: "#c3cbd9"
        }, svg);
      }
    }
  }

  /* ---------------------------------------------------------------- trends */
  function renderTrends(snap) {
    var W = 520, H = 220;
    var svg = clear("trend-svg");
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var padL = 40, padR = 12, padT = 14, padB = 28;
    var trends = snap.trends;
    var maxApplied = 0;
    trends.forEach(function (t) { if (t.applied > maxApplied) maxApplied = t.applied; });
    maxApplied = Math.max(1, maxApplied);
    var x = function (m) { return padL + (m - 1) * (W - padL - padR) / 11; };
    var y = function (v) { return padT + (1 - v / maxApplied) * (H - padT - padB); };
    var pts = [];
    for (var m = 1; m <= 12; m++) {
      var t = trends[m - 1];
      pts.push(x(m).toFixed(1) + "," + y(t.applied).toFixed(1));
    }
    el("path", { "class": "trend-line", d: "M" + pts.join(" L") }, svg);
    for (var m2 = 1; m2 <= 12; m2++) {
      var t2 = trends[m2 - 1];
      el("circle", {
        "class": t2.applied > 0 ? "trend-dot" : "trend-zero",
        "data-month": String(m2),
        cx: x(m2).toFixed(1), cy: y(t2.applied).toFixed(1), r: t2.applied > 0 ? "3.5" : "2"
      }, svg);
      if (m2 % 2 === 1 || m2 === 12) {
        el("text", { x: x(m2).toFixed(1), y: String(H - 8), "text-anchor": "middle" }, svg, m2 + "月");
      }
    }
  }

  /* ---------------------------------------------------------------- channels */
  function renderChannels(snap) {
    var W = 520, H = 190;
    var svg = clear("channel-svg");
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var left = 96, barMax = 360, top = 12, barH = 26, gap = 8;
    var maxApplied = 0;
    snap.channels.forEach(function (c) { if (c.applied > maxApplied) maxApplied = c.applied; });
    maxApplied = Math.max(1, maxApplied);
    for (var i = 0; i < snap.channels.length; i++) {
      var c = snap.channels[i];
      var y = top + i * (barH + gap);
      var bw = Math.round(left + (c.applied / maxApplied) * (barMax - left));
      var g = el("g", { "class": "channel-bar", "data-channel": c.name });
      svg.appendChild(g);
      el("text", { x: String(left - 8), y: String(y + barH / 2 + 4), "text-anchor": "end" }, g, c.name);
      el("rect", {
        "class": "bar-shape",
        x: String(left), y: String(y), width: String(bw - left), height: String(barH), rx: "4"
      }, g);
      el("text", { x: String(bw + 8), y: String(y + barH / 2 + 4) }, g, c.applied + " · 入职" + c.hired);
    }
  }

  /* ---------------------------------------------------------------- KPI */
  function renderKpis(snap) {
    document.getElementById("kpi-applied-v").textContent = String(snap.kpis.applied);
    document.getElementById("kpi-hired-v").textContent = String(snap.kpis.hired);
    document.getElementById("kpi-overall-v").textContent =
      snap.kpis.overallConv === null ? "—" : (snap.kpis.overallConv).toFixed(1) + "%";
    document.getElementById("kpi-active-v").textContent = String(snap.kpis.active);
  }

  /* ---------------------------------------------------------------- table */
  function renderTable(snap) {
    var title = document.getElementById("detail-title");
    var stageName = STAGES[snap.table.stage];
    title.textContent = (snap.filters.selectedStage === null ? "投递" : stageName) + " 明细";
    var tbody = clear("detail-tbody");
    var rows = snap.table.rows;
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var tr = document.createElement("tr");
      var cells = [r.id, r.dept, r.channel, String(r.month), STAGES[r.stage]];
      for (var c = 0; c < cells.length; c++) {
        var td = document.createElement("td");
        td.textContent = cells[c];
        tr.appendChild(td);
      }
      var tdRes = document.createElement("td");
      var tag = document.createElement("span");
      tag.className = "tag " + (r.result === "已入职" ? "hired" : (r.result === "已淘汰" ? "rejected" : "active"));
      tag.textContent = r.result;
      tdRes.appendChild(tag);
      tr.appendChild(tdRes);
      tbody.appendChild(tr);
    }
    var note = document.getElementById("detail-note");
    note.textContent = "共 " + snap.table.total + " 条" +
      (snap.table.total > 50 ? "，仅显示前 50 条" : "") +
      " · 点击表头排序";
  }

  function renderSortIndicators(snap) {
    var headers = document.querySelectorAll("#detail-table th.sortable");
    for (var i = 0; i < headers.length; i++) {
      var key = headers[i].getAttribute("data-sort");
      var existing = headers[i].querySelector(".sort-ind");
      if (existing) headers[i].removeChild(existing);
      if (key === snap.filters.sort.key) {
        var sp = document.createElement("span");
        sp.className = "sort-ind";
        sp.textContent = snap.filters.sort.dir === "asc" ? "▲" : "▼";
        headers[i].appendChild(sp);
      }
    }
  }

  function renderFilters(snap) {
    var chips = document.querySelectorAll(".dept-chip");
    for (var i = 0; i < chips.length; i++) {
      var d = chips[i].getAttribute("data-dept");
      var on = snap.filters.departments.indexOf(d) >= 0;
      if (on) chips[i].classList.add("selected");
      else chips[i].classList.remove("selected");
    }
    var sel = document.getElementById("channel-select");
    if (sel && sel.value !== snap.filters.channel) sel.value = snap.filters.channel;
    document.getElementById("month-from").value = String(snap.filters.months[0]);
    document.getElementById("month-to").value = String(snap.filters.months[1]);
  }

  /* ---------------------------------------------------------------- tooltip */
  function bindTooltip() {
    var tooltip = document.getElementById("tooltip");
    var box = document.getElementById("funnel-box");
    box.addEventListener("mouseover", function (ev) {
      var bar = ev.target && ev.target.closest ? ev.target.closest(".funnel-bar") : null;
      if (!bar) return;
      var stage = parseInt(bar.getAttribute("data-stage"), 10);
      var engine = window.__funnel;
      if (!engine) return;
      var snap = engine.snapshot();
      tooltip.textContent = STAGES[stage] + " · 人数 " + snap.stages[stage].count + " · 转化 " + snap.stages[stage].convText;
      tooltip.hidden = false;
      var r = bar.getBoundingClientRect();
      var br = box.getBoundingClientRect();
      tooltip.style.left = (r.right - br.left) + "px";
      tooltip.style.top = (r.top + r.height / 2 - br.top) + "px";
    });
    box.addEventListener("mouseout", function () {
      tooltip.hidden = true;
    });
  }

  function render(snap) {
    renderFunnel(snap);
    renderTrends(snap);
    renderChannels(snap);
    renderKpis(snap);
    renderTable(snap);
    renderFilters(snap);
    renderSortIndicators(snap);
  }

  return { render: render, bindTooltip: bindTooltip };
});
