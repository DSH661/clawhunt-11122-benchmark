/* TideHR 招聘漏斗数据看板 — ALT second correct implementation (closure/state-object style).
 * Independent rewrite of FUNNEL_SPEC.md v1.0: no prototypes, no `class`, no shared code with
 * solution/reference/js/engine.js. Must produce byte-identical snapshots (60/60 PASS).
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

  var NAMES = {
    stages: ["投递", "简历筛选", "一面", "二面", "Offer", "入职"],
    depts: ["研发", "产品", "设计", "市场", "职能"],
    channels: ["官网", "内推", "猎头", "校园", "招聘平台"],
    keys: ["official", "referral", "headhunter", "campus", "jobboard"]
  };
  var KEY2NAME = {};
  var NAME2KEY = {};
  NAMES.keys.forEach(function (k, i) { KEY2NAME[k] = NAMES.channels[i]; NAME2KEY[NAMES.channels[i]] = k; });
  var SORTS = ["id", "month", "stage"];
  var TOP_N = 50;

  function round3(v) { return Math.floor(v * 1000 + 0.5) / 1000; }

  function pctText(v) { return (v === null || v === undefined) ? "—" : round3(v).toFixed(1) + "%"; }

  function prng(seed) {
    var state = seed >>> 0;
    function next() {
      state = (state + 0x6D2B79F5) >>> 0;
      var t = Math.imul(state ^ (state >>> 15), state | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    }
    return next;
  }

  function monthOf(v) {
    var n = Math.floor(Number(v));
    if (!isFinite(n)) return 1;
    if (n < 1) return 1;
    if (n > 12) return 12;
    return n;
  }

  function baseFilters() {
    return {
      departments: NAMES.depts.slice(),
      channel: "all",
      months: [1, 12],
      selectedStage: null,
      sort: { key: "id", dir: "asc" }
    };
  }

  function cleanFilters(src) {
    var f = baseFilters();
    if (!src) return f;
    var i;
    if (Object.prototype.toString.call(src.departments) === "[object Array]") {
      var picked = [];
      for (i = 0; i < NAMES.depts.length; i++) {
        if (src.departments.indexOf(NAMES.depts[i]) !== -1) picked.push(NAMES.depts[i]);
      }
      f.departments = picked;
    }
    if (typeof src.channel === "string" && Object.prototype.hasOwnProperty.call(KEY2NAME, src.channel)) {
      f.channel = src.channel;
    }
    if (Object.prototype.toString.call(src.months) === "[object Array]") {
      var a = monthOf(src.months[0]), b = monthOf(src.months[1]);
      f.months = a <= b ? [a, b] : [b, a];
    }
    var st = src.selectedStage;
    if (st === null || (typeof st === "number" && Number.isInteger(st) && st >= 0 && st <= 5)) {
      f.selectedStage = st;
    }
    if (src.sort && typeof src.sort === "object") {
      var k = src.sort.key, d = src.sort.dir;
      if (SORTS.indexOf(k) !== -1 && (d === "asc" || d === "desc")) f.sort = { key: k, dir: d };
    }
    return f;
  }

  function outcome(r) {
    return r.stage === 5 ? "已入职" : (r.rejected ? "已淘汰" : "进行中");
  }

  function select(records, f) {
    var deptSet = {};
    f.departments.forEach(function (d) { deptSet[d] = true; });
    var wantChannel = f.channel === "all" ? null : KEY2NAME[f.channel];
    var lo = f.months[0], hi = f.months[1];
    return records.filter(function (r) {
      if (!deptSet[r.dept]) return false;
      if (wantChannel !== null && r.channel !== wantChannel) return false;
      return r.month >= lo && r.month <= hi;
    });
  }

  function aggregate(records, f, tick) {
    var rows = select(records, f);
    var countByStage = [0, 0, 0, 0, 0, 0];
    var hired = 0, active = 0;
    var monthApplied = [], monthHired = [];
    var m;
    for (m = 0; m < 12; m++) { monthApplied.push(0); monthHired.push(0); }
    rows.forEach(function (r) {
      var i;
      for (i = 0; i <= r.stage; i++) countByStage[i]++;
      if (r.stage === 5) hired++;
      else if (!r.rejected) active++;
      monthApplied[r.month - 1]++;
      if (r.stage === 5) monthHired[r.month - 1]++;
    });
    var stages = [];
    for (var i = 0; i < 6; i++) {
      var conv = null;
      if (i < 5 && countByStage[i] > 0) conv = round3(countByStage[i + 1] / countByStage[i] * 100);
      stages.push({ name: NAMES.stages[i], count: countByStage[i], conv: conv, convText: pctText(conv) });
    }
    var trends = [];
    for (m = 0; m < 12; m++) {
      var tconv = monthApplied[m] > 0 ? round3(monthHired[m] / monthApplied[m] * 100) : null;
      trends.push({ month: m + 1, applied: monthApplied[m], conv: tconv });
    }
    // channel comparison ignores the channel filter (only departments + months)
    var baseSet = f.channel === "all" ? rows : select(records, {
      departments: f.departments, channel: "all", months: f.months, selectedStage: null,
      sort: { key: "id", dir: "asc" }
    });
    var channels = NAMES.channels.map(function (name) {
      var n = 0, h = 0;
      for (var j = 0; j < baseSet.length; j++) {
        if (baseSet[j].channel === name) { n++; if (baseSet[j].stage === 5) h++; }
      }
      return { name: name, applied: n, hired: h, conv: n > 0 ? round3(h / n * 100) : null };
    });
    var floorStage = f.selectedStage === null ? 0 : f.selectedStage;
    var picked = rows.filter(function (r) { return r.stage >= floorStage; });
    var key = f.sort.key, dir = f.sort.dir;
    picked.sort(function (a, b) {
      var va = a[key], vb = b[key];
      var cmp = va < vb ? -1 : (va > vb ? 1 : 0);
      if (cmp !== 0) return dir === "asc" ? cmp : -cmp;
      return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
    });
    var tableRowsOut = [];
    for (var j = 0; j < picked.length && j < TOP_N; j++) {
      var r = picked[j];
      tableRowsOut.push({
        id: r.id, dept: r.dept, channel: r.channel, month: r.month,
        stage: r.stage, rejected: r.rejected, result: outcome(r)
      });
    }
    return {
      filters: {
        departments: f.departments.slice(),
        channel: f.channel,
        months: f.months.slice(),
        selectedStage: f.selectedStage,
        sort: { key: key, dir: dir }
      },
      kpis: {
        applied: rows.length,
        hired: hired,
        overallConv: rows.length > 0 ? round3(hired / rows.length * 100) : null,
        active: active
      },
      stages: stages,
      trends: trends,
      channels: channels,
      table: { stage: floorStage, total: picked.length, rows: tableRowsOut },
      tick: tick
    };
  }

  function Engine(records, seed) {
    var self = this;
    var state = {
      records: records || [],
      filters: baseFilters(),
      tick: 0,
      snap: null
    };
    state.snap = aggregate(state.records, state.filters, state.tick);
    self.reset = function () {
      state.filters = baseFilters();
      state.tick = 0;
      state.snap = aggregate(state.records, state.filters, state.tick);
    };
    self.setFilters = function (partial) {
      var merged = {}, k;
      for (k in state.filters) if (Object.prototype.hasOwnProperty.call(state.filters, k)) merged[k] = state.filters[k];
      if (partial) {
        if (partial.departments !== undefined) merged.departments = partial.departments;
        if (partial.channel !== undefined) merged.channel = partial.channel;
        if (partial.months !== undefined) merged.months = partial.months;
        if (partial.selectedStage !== undefined) merged.selectedStage = partial.selectedStage;
        if (partial.sort !== undefined) merged.sort = partial.sort;
      }
      state.filters = cleanFilters(merged);
      state.snap = aggregate(state.records, state.filters, state.tick);
    };
    self.step = function (n) {
      if (typeof n === "number" && Number.isInteger(n) && n > 0) {
        state.tick += n;
        state.snap = aggregate(state.records, state.filters, state.tick);
      }
    };
    self.snapshot = function () { return JSON.parse(JSON.stringify(state.snap)); };
    // keep the PRNG alive for parity with the reference module exports
    self.prng = prng(seed || 11122);
  }

  return {
    Engine: Engine,
    STAGES: NAMES.stages,
    DEPTS: NAMES.depts,
    CHANNELS: NAMES.channels,
    CHANNEL_KEYS: NAMES.keys,
    CHANNEL_KEY: KEY2NAME,
    CHANNEL_NAME: NAME2KEY,
    SORT_KEYS: SORTS,
    SEED: 11122,
    r3: round3,
    convText: pctText,
    mulberry32: prng,
    computeSnapshot: function (records, filters, tick) { return aggregate(records, cleanFilters(filters), tick); },
    defaultFilters: baseFilters,
    sanitize: cleanFilters
  };
});
