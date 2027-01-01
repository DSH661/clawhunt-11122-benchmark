/* TideHR 招聘漏斗数据看板 — deterministic engine (FUNNEL_SPEC.md v1.0).
 * UMD: works in the browser (window.FunnelEngine) and in Node (module.exports) for tests.
 * No Math.random / Date.now / performance.now anywhere in this file.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.FunnelEngine = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var STAGES = ["投递", "简历筛选", "一面", "二面", "Offer", "入职"];
  var DEPTS = ["研发", "产品", "设计", "市场", "职能"];
  var CHANNELS = ["官网", "内推", "猎头", "校园", "招聘平台"];
  var CHANNEL_KEYS = ["official", "referral", "headhunter", "campus", "jobboard"];
  var CHANNEL_KEY = {}; // key -> name
  var CHANNEL_NAME = {}; // name -> key
  CHANNEL_KEYS.forEach(function (k, i) { CHANNEL_KEY[k] = CHANNELS[i]; CHANNEL_NAME[CHANNELS[i]] = k; });
  var SORT_KEYS = ["id", "month", "stage"];
  var SEED = 11122;
  var MAX_TABLE_ROWS = 50;

  /* mulberry32-type PRNG (seed 11122). Used only for decoration phases. */
  function mulberry32(seed) {
    var s = seed >>> 0;
    return function () {
      s = (s + 0x6D2B79F5) >>> 0;
      var t = s;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function r3(v) {
    return Math.floor(v * 1000 + 0.5) / 1000;
  }

  function convText(conv) {
    if (conv === null || conv === undefined) return "—";
    return r3(conv).toFixed(1) + "%";
  }

  function clampMonth(m) {
    m = Math.floor(Number(m));
    if (!isFinite(m)) return 1;
    return Math.max(1, Math.min(12, m));
  }

  function defaultFilters() {
    return {
      departments: DEPTS.slice(),
      channel: "all",
      months: [1, 12],
      selectedStage: null,
      sort: { key: "id", dir: "asc" }
    };
  }

  /* Sanitise a partial filter update (spec §6). Returns a full filters object. */
  function sanitize(partial) {
    var f = defaultFilters();
    if (!partial) return f;
    if (Array.isArray(partial.departments)) {
      f.departments = DEPTS.filter(function (d) { return partial.departments.indexOf(d) >= 0; });
    }
    if (typeof partial.channel === "string" && CHANNEL_KEY[partial.channel]) {
      f.channel = partial.channel;
    }
    if (Array.isArray(partial.months)) {
      f.months = [clampMonth(partial.months[0]), clampMonth(partial.months[1])];
      if (f.months[0] > f.months[1]) {
        f.months = [f.months[1], f.months[0]];
      }
    }
    if (partial.selectedStage === null || (Number.isInteger(partial.selectedStage) && partial.selectedStage >= 0 && partial.selectedStage <= 5)) {
      f.selectedStage = partial.selectedStage;
    }
    if (partial.sort && SORT_KEYS.indexOf(partial.sort.key) >= 0 &&
        (partial.sort.dir === "asc" || partial.sort.dir === "desc")) {
      f.sort = { key: partial.sort.key, dir: partial.sort.dir };
    }
    return f;
  }

  function resultOf(r) {
    if (r.stage === 5) return "已入职";
    if (r.rejected) return "已淘汰";
    return "进行中";
  }

  function Engine(records, seed) {
    this.records = records || [];
    this.prng = mulberry32(seed || SEED);
    this.tick = 0;
    this.reset();
  }

  Engine.prototype.reset = function () {
    this.filters = defaultFilters();
    this.tick = 0;
    this.snap = computeSnapshot(this.records, this.filters, this.tick);
    return undefined;
  };

  Engine.prototype.setFilters = function (partial) {
    var merged = {};
    var i, k;
    var cur = this.filters;
    for (k in cur) if (Object.prototype.hasOwnProperty.call(cur, k)) merged[k] = cur[k];
    if (partial) {
      if (Array.isArray(partial.departments)) merged.departments = partial.departments;
      if (partial.channel !== undefined) merged.channel = partial.channel;
      if (partial.months !== undefined) merged.months = partial.months;
      if (partial.selectedStage !== undefined) merged.selectedStage = partial.selectedStage;
      if (partial.sort !== undefined) merged.sort = partial.sort;
    }
    this.filters = sanitize(merged);
    this.snap = computeSnapshot(this.records, this.filters, this.tick);
    return undefined;
  };

  Engine.prototype.step = function (n) {
    if (Number.isInteger(n) && n > 0) {
      this.tick += n;
      this.snap = computeSnapshot(this.records, this.filters, this.tick);
    }
    return undefined;
  };

  Engine.prototype.snapshot = function () {
    /* Return a deep copy so callers can never mutate engine state. */
    return JSON.parse(JSON.stringify(this.snap));
  };

  /* ---------------- deterministic aggregation (FUNNEL_SPEC.md §2) ---------------- */

  function appliedSet(records, filters) {
    var depts = filters.departments;
    var ch = filters.channel;
    var m0 = filters.months[0];
    var m1 = filters.months[1];
    var out = [];
    for (var i = 0; i < records.length; i++) {
      var r = records[i];
      if (depts.indexOf(r.dept) < 0) continue;
      if (ch !== "all" && CHANNEL_KEY[ch] !== r.channel) continue;
      if (r.month < m0 || r.month > m1) continue;
      out.push(r);
    }
    return out;
  }

  function stageCounts(applied) {
    var counts = [0, 0, 0, 0, 0, 0];
    for (var i = 0; i < applied.length; i++) {
      var s = applied[i].stage;
      for (var j = 0; j <= s; j++) counts[j]++;
    }
    return counts;
  }

  function stageConvs(counts) {
    var out = [];
    for (var i = 0; i < 6; i++) {
      if (i === 5) out.push(null);
      else if (counts[i] === 0) out.push(null);
      else out.push(r3(counts[i + 1] / counts[i] * 100));
    }
    return out;
  }

  function kpis(applied) {
    var hired = 0, active = 0;
    for (var i = 0; i < applied.length; i++) {
      var r = applied[i];
      if (r.stage === 5) hired++;
      else if (!r.rejected) active++;
    }
    return {
      applied: applied.length,
      hired: hired,
      overallConv: applied.length ? r3(hired / applied.length * 100) : null,
      active: active
    };
  }

  function trends(applied) {
    var out = [];
    for (var m = 1; m <= 12; m++) {
      var n = 0, hired = 0;
      for (var i = 0; i < applied.length; i++) {
        if (applied[i].month === m) {
          n++;
          if (applied[i].stage === 5) hired++;
        }
      }
      out.push({ month: m, applied: n, conv: n ? r3(hired / n * 100) : null });
    }
    return out;
  }

  function channels(baseApplied) {
    var out = [];
    for (var c = 0; c < CHANNELS.length; c++) {
      var name = CHANNELS[c];
      var n = 0, hired = 0;
      for (var i = 0; i < baseApplied.length; i++) {
        if (baseApplied[i].channel === name) {
          n++;
          if (baseApplied[i].stage === 5) hired++;
        }
      }
      out.push({ name: name, applied: n, hired: hired, conv: n ? r3(hired / n * 100) : null });
    }
    return out;
  }

  function tableRows(applied, selectedStage, sortKey, sortDir) {
    var stage = (selectedStage === null || selectedStage === undefined) ? 0 : selectedStage;
    var rows = [];
    for (var i = 0; i < applied.length; i++) {
      if (applied[i].stage >= stage) rows.push(applied[i]);
    }
    rows.sort(function (a, b) {
      var va, vb;
      if (sortKey === "id") { va = a.id; vb = b.id; }
      else { va = a[sortKey]; vb = b[sortKey]; }
      if (va < vb) return sortDir === "asc" ? -1 : 1;
      if (va > vb) return sortDir === "asc" ? 1 : -1;
      if (a.id < b.id) return -1;
      if (a.id > b.id) return 1;
      return 0;
    });
    var out = [];
    var limit = Math.min(rows.length, MAX_TABLE_ROWS);
    for (var i = 0; i < limit; i++) {
      var r = rows[i];
      out.push({
        id: r.id, dept: r.dept, channel: r.channel, month: r.month,
        stage: r.stage, rejected: r.rejected, result: resultOf(r)
      });
    }
    return { stage: stage, total: rows.length, rows: out };
  }

  function computeSnapshot(records, filters, tick) {
    var applied = appliedSet(records, filters);
    var counts = stageCounts(applied);
    var convs = stageConvs(counts);
    var base = appliedSet(records, {
      departments: filters.departments,
      channel: "all",
      months: filters.months,
      selectedStage: null,
      sort: { key: "id", dir: "asc" }
    });
    var stages = [];
    for (var i = 0; i < 6; i++) {
      stages.push({ name: STAGES[i], count: counts[i], conv: convs[i], convText: convText(convs[i]) });
    }
    return {
      filters: {
        departments: filters.departments.slice(),
        channel: filters.channel,
        months: filters.months.slice(),
        selectedStage: filters.selectedStage,
        sort: { key: filters.sort.key, dir: filters.sort.dir }
      },
      kpis: kpis(applied),
      stages: stages,
      trends: trends(applied),
      channels: channels(base),
      table: tableRows(applied, filters.selectedStage, filters.sort.key, filters.sort.dir),
      tick: tick
    };
  }

  return {
    Engine: Engine,
    STAGES: STAGES,
    DEPTS: DEPTS,
    CHANNELS: CHANNELS,
    CHANNEL_KEYS: CHANNEL_KEYS,
    CHANNEL_KEY: CHANNEL_KEY,
    CHANNEL_NAME: CHANNEL_NAME,
    SORT_KEYS: SORT_KEYS,
    SEED: SEED,
    r3: r3,
    convText: convText,
    mulberry32: mulberry32,
    computeSnapshot: computeSnapshot,
    defaultFilters: defaultFilters,
    sanitize: sanitize
  };
});
