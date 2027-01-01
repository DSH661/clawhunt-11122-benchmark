/* TideHR engine unit tests (Node 22, no external deps, no test framework).
 * Run: node tests/engine.test.js
 * Loads js/data.js through a window shim, then exercises the deterministic engine.
 */
"use strict";
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const REF = path.join(__dirname, "..");

// --- load js/data.js through a window shim
global.window = {};
const dataJs = fs.readFileSync(path.join(REF, "js", "data.js"), "utf8");
(0, eval)(dataJs);
const records = global.window.__FUNNEL_DATA__.records;

const engineMod = require(path.join(REF, "js", "engine.js"));
const { Engine, STAGES, DEPTS, CHANNELS, convText, r3 } = engineMod;

const eng = new Engine(records, 11122);
const snap = () => eng.snapshot();

let failures = 0;
function ok(name, fn) {
  try {
    fn();
    console.log("ok   - " + name);
  } catch (e) {
    failures++;
    console.log("FAIL - " + name + ": " + (e && e.message));
  }
}

// ------------------------------------------------------------------ basic invariants
ok("data: 4000 records", () => {
  assert.strictEqual(records.length, 4000);
});
ok("data: ids sequential C-000001..C-004000", () => {
  assert.strictEqual(records[0].id, "C-000001");
  assert.strictEqual(records[3999].id, "C-004000");
  for (let i = 1; i < records.length; i++) {
    assert.strictEqual(records[i].id, "C-" + String(i + 1).padStart(6, "0"));
  }
});
ok("data: hired + rejected + active = 4000, stage<5 => rejected xor active", () => {
  let hired = 0, rejected = 0, active = 0;
  for (const r of records) {
    assert.ok(r.stage >= 0 && r.stage <= 5);
    assert.ok(DEPTS.includes(r.dept) && CHANNELS.includes(r.channel));
    assert.ok(r.month >= 1 && r.month <= 12);
    if (r.stage === 5) { assert.strictEqual(r.rejected, false); hired++; }
    else if (r.rejected) rejected++;
    else active++;
  }
  assert.strictEqual(hired + rejected + active, 4000);
});

// ------------------------------------------------------------------ default snapshot
ok("default snapshot: 6 stages, monotone non-increasing counts", () => {
  const s = snap();
  assert.strictEqual(s.stages.length, 6);
  assert.strictEqual(s.stages[0].count, 4000);
  for (let i = 1; i < 6; i++) assert.ok(s.stages[i].count <= s.stages[i - 1].count);
  assert.strictEqual(s.stages[5].name, "入职");
});
ok("default snapshot: KPI hired equals stages[5].count", () => {
  const s = snap();
  assert.strictEqual(s.kpis.hired, s.stages[5].count);
  assert.strictEqual(s.kpis.applied, s.stages[0].count);
  assert.ok(Math.abs(s.kpis.overallConv - r3(s.kpis.hired / s.kpis.applied * 100)) < 1e-9);
});
ok("default snapshot: convText format", () => {
  const s = snap();
  assert.strictEqual(s.stages[0].convText, convText(s.stages[0].conv));
  assert.match(s.stages[0].convText, /^\d+\.\d%$/);
  assert.strictEqual(s.stages[5].convText, "—");
  assert.strictEqual(s.stages[5].conv, null);
});
ok("default snapshot: trends 12 months, sum = applied", () => {
  const s = snap();
  assert.strictEqual(s.trends.length, 12);
  const sum = s.trends.reduce((a, t) => a + t.applied, 0);
  assert.strictEqual(sum, s.kpis.applied);
});
ok("default snapshot: channels 5, fixed order, sum over channels = applied", () => {
  const s = snap();
  assert.strictEqual(s.channels.length, 5);
  assert.deepStrictEqual(s.channels.map((c) => c.name), CHANNELS);
  const sum = s.channels.reduce((a, c) => a + c.applied, 0);
  assert.strictEqual(sum, s.kpis.applied);
});
ok("default snapshot: table sorted by id asc, 50 rows, total 4000", () => {
  const s = snap();
  assert.strictEqual(s.table.rows.length, 50);
  assert.strictEqual(s.table.total, 4000);
  assert.strictEqual(s.table.rows[0].id, "C-000001");
  assert.strictEqual(s.table.rows[49].id, "C-000050");
});
ok("snapshot is a fresh object each call (no aliasing)", () => {
  const a = snap();
  a.kpis.applied = -1;
  assert.strictEqual(snap().kpis.applied, 4000);
});

// ------------------------------------------------------------------ filters
ok("department filter: 研发 only, applied < 4000 and > 0", () => {
  eng.setFilters({ departments: ["研发"] });
  const s = snap();
  assert.ok(s.kpis.applied > 0 && s.kpis.applied < 4000);
  assert.deepStrictEqual(s.filters.departments, ["研发"]);
  const expected = records.filter((r) => r.dept === "研发").length;
  assert.strictEqual(s.kpis.applied, expected);
});
ok("month filter [3,6] sums trends[2..5] to applied", () => {
  eng.setFilters({ months: [3, 6] });
  const s = snap();
  const sum = s.trends.slice(2, 6).reduce((a, t) => a + t.applied, 0);
  assert.strictEqual(sum, s.kpis.applied);
  assert.strictEqual(s.trends[0].applied, 0);
});
ok("channel filter referral: applied > 0", () => {
  eng.setFilters({ channel: "referral" });
  const s = snap();
  assert.ok(s.kpis.applied > 0);
  assert.strictEqual(s.filters.channel, "referral");
});
ok("empty departments: applied 0, conv null, kpis null-safe", () => {
  eng.setFilters({ departments: [] });
  const s = snap();
  assert.strictEqual(s.kpis.applied, 0);
  assert.strictEqual(s.kpis.overallConv, null);
  assert.strictEqual(s.stages[0].conv, null);
  assert.strictEqual(s.stages[0].convText, "—");
  assert.strictEqual(s.table.total, 0);
  assert.strictEqual(s.table.rows.length, 0);
});
ok("drill-down stage 5: table total = hired of current filter", () => {
  eng.setFilters({ departments: DEPTS.slice(), selectedStage: 5 });
  const s = snap();
  assert.strictEqual(s.table.stage, 5);
  assert.strictEqual(s.table.total, s.kpis.hired);
});
ok("sort month desc + stage asc work and ties broken by id", () => {
  eng.setFilters({ months: [1, 12], selectedStage: null, sort: { key: "month", dir: "desc" } });
  let s = snap();
  assert.strictEqual(s.table.rows[0].month, 12);
  eng.setFilters({ sort: { key: "stage", dir: "asc" } });
  s = snap();
  for (let i = 1; i < s.table.rows.length; i++) {
    const a = s.table.rows[i - 1], b = s.table.rows[i];
    assert.ok(a.stage < b.stage || (a.stage === b.stage && a.id < b.id));
  }
});

// ------------------------------------------------------------------ determinism & API
ok("reset restores defaults and tick 0", () => {
  eng.reset();
  const s = snap();
  assert.strictEqual(s.tick, 0);
  assert.deepStrictEqual(s.filters.departments, DEPTS);
  assert.strictEqual(s.filters.channel, "all");
  assert.deepStrictEqual(s.filters.months, [1, 12]);
  assert.strictEqual(s.filters.selectedStage, null);
});
ok("same filters twice -> identical snapshots (idempotent)", () => {
  const f = { departments: ["研发", "市场"], channel: "jobboard", months: [4, 9] };
  eng.setFilters(f);
  const a = JSON.stringify(snap());
  eng.setFilters(f);
  const b = JSON.stringify(snap());
  assert.strictEqual(a, b);
});
ok("step() advances tick deterministically; invalid step ignored", () => {
  eng.reset();
  eng.step(7);
  assert.strictEqual(snap().tick, 7);
  eng.step(3);
  assert.strictEqual(snap().tick, 10);
  eng.step(-5);
  assert.strictEqual(snap().tick, 10);
  eng.step(1.5);
  assert.strictEqual(snap().tick, 10);
});
ok("invalid filter values are sanitised", () => {
  eng.setFilters({ channel: "nonsense", months: [0, 99], selectedStage: 42, sort: { key: "bogus", dir: "up" } });
  const s = snap();
  assert.strictEqual(s.filters.channel, "all");
  assert.deepStrictEqual(s.filters.months, [1, 12]);
  assert.strictEqual(s.filters.selectedStage, null);
  assert.deepStrictEqual(s.filters.sort, { key: "id", dir: "asc" });
});
ok("PRNG deterministic across runs", () => {
  const a = engineMod.mulberry32(11122), b = engineMod.mulberry32(11122);
  const seq = () => [a(), b(), a(), b(), a(), b()];
  const s1 = seq();
  const c = engineMod.mulberry32(11122), d = engineMod.mulberry32(11122);
  const s2 = [c(), d(), c(), d(), c(), d()];
  assert.deepStrictEqual(s1, s2);
});

// ------------------------------------------------------------------ snapshot schema keys
ok("snapshot schema keys exactly match spec §7", () => {
  const s = snap();
  const topKeys = Object.keys(s).sort();
  assert.deepStrictEqual(topKeys, ["channels", "filters", "kpis", "stages", "table", "tick", "trends"].sort());
  const kpiKeys = Object.keys(s.kpis).sort();
  assert.deepStrictEqual(kpiKeys, ["active", "applied", "hired", "overallConv"].sort());
  const stageKeys = Object.keys(s.stages[0]).sort();
  assert.deepStrictEqual(stageKeys, ["conv", "convText", "count", "name"].sort());
  const filterKeys = Object.keys(s.filters).sort();
  assert.deepStrictEqual(filterKeys, ["channel", "departments", "months", "selectedStage", "sort"].sort());
  const rowKeys = s.table.rows.length ? Object.keys(s.table.rows[0]).sort() : [];
  assert.deepStrictEqual(rowKeys, ["channel", "dept", "id", "month", "rejected", "result", "stage"].sort());
});

if (failures) {
  console.log("\n" + failures + " test(s) FAILED");
  process.exit(1);
} else {
  console.log("\nall engine tests passed");
  process.exit(0);
}
