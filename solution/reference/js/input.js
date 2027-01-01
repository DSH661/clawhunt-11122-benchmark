/* TideHR 招聘漏斗数据看板 — input handling (filters, drill-down, sort, keyboard, persistence).
 * No Math.random / Date.now / performance.now. localStorage only for filter persistence.
 */
(function () {
  "use strict";

  var STORAGE_KEY = "tidehr_filters_v1";

  function engine() {
    return window.__funnel;
  }

  function persist(filters) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({
        departments: filters.departments,
        channel: filters.channel,
        months: filters.months,
        selectedStage: filters.selectedStage,
        sort: filters.sort
      }));
    } catch (e) {
      /* storage unavailable (e.g. file:// privacy mode) — non-fatal */
    }
  }

  function restore() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return null;
      return JSON.parse(raw);
    } catch (e) {
      return null;
    }
  }

  function applyPartial(partial) {
    var eng = engine();
    if (!eng) return;
    eng.setFilters(partial);
    window.FunnelRender.render(eng.snapshot());
    persist(eng.snapshot().filters);
  }

  function bindChips() {
    var chips = document.querySelectorAll(".dept-chip");
    for (var i = 0; i < chips.length; i++) {
      (function (chip) {
        var toggle = function () {
          var snap = engine().snapshot();
          var depts = snap.filters.departments.slice();
          var d = chip.getAttribute("data-dept");
          var idx = depts.indexOf(d);
          if (idx >= 0) depts.splice(idx, 1);
          else depts.push(d);
          applyPartial({ departments: depts });
        };
        chip.addEventListener("click", toggle);
        chip.addEventListener("keydown", function (ev) {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            toggle();
          }
        });
      })(chips[i]);
    }
  }

  function bindSelect() {
    document.getElementById("channel-select").addEventListener("change", function () {
      applyPartial({ channel: this.value });
    });
  }

  function bindMonths() {
    var commit = function () {
      var from = parseInt(document.getElementById("month-from").value, 10);
      var to = parseInt(document.getElementById("month-to").value, 10);
      if (!isFinite(from)) from = 1;
      if (!isFinite(to)) to = 12;
      applyPartial({ months: [from, to] });
    };
    document.getElementById("month-from").addEventListener("change", commit);
    document.getElementById("month-to").addEventListener("change", commit);
    document.getElementById("btn-reset").addEventListener("click", function () {
      var eng = engine();
      eng.reset();
      window.FunnelRender.render(eng.snapshot());
      try { window.localStorage.removeItem(STORAGE_KEY); } catch (e) { /* non-fatal */ }
    });
  }

  function bindFunnelDrill() {
    document.getElementById("funnel-box").addEventListener("click", function (ev) {
      var bar = ev.target && ev.target.closest ? ev.target.closest(".funnel-bar") : null;
      if (!bar) return;
      var stage = parseInt(bar.getAttribute("data-stage"), 10);
      var snap = engine().snapshot();
      var next = (snap.filters.selectedStage === stage) ? null : stage;
      applyPartial({ selectedStage: next });
    });
  }

  function bindSort() {
    var headers = document.querySelectorAll("#detail-table th.sortable");
    for (var i = 0; i < headers.length; i++) {
      (function (th) {
        th.addEventListener("click", function () {
          var key = th.getAttribute("data-sort");
          var snap = engine().snapshot();
          var cur = snap.filters.sort;
          var dir = (cur.key === key && cur.dir === "asc") ? "desc" : "asc";
          applyPartial({ sort: { key: key, dir: dir } });
        });
      })(headers[i]);
    }
  }

  function bindEscape() {
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        var eng = engine();
        eng.reset();
        window.FunnelRender.render(eng.snapshot());
        try { window.localStorage.removeItem(STORAGE_KEY); } catch (e) { /* non-fatal */ }
      }
    });
  }

  function init(initialPartial) {
    bindChips();
    bindSelect();
    bindMonths();
    bindFunnelDrill();
    bindSort();
    bindEscape();
    window.FunnelRender.bindTooltip();
    if (initialPartial) {
      var eng = engine();
      eng.setFilters(initialPartial);
    }
  }

  window.FunnelInput = {
    init: init,
    restore: restore,
    applyPartial: applyPartial,
    STORAGE_KEY: STORAGE_KEY
  };
})();
