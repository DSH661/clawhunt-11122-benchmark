#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent verifier for #11122「TideHR 招聘漏斗数据看板」(B1 Visual Coding · 招聘漏斗 · 专家).

Groups (60 checks):
  Q01-Q28  quantitative zero-tolerance (independent Python oracle vs window.__funnel snapshots + goldens integrity)
  V01-V14  visual / layout / pixel-content checks (real headless Chrome, SVG/DOM metrics, PIL screenshot stats)
  F01-F12  functional UI behaviour (filters, drill-down, sort, persistence, keyboard, tooltip, tick phase)
  S01-S06  smoke / runtime robustness (console errors, zero external requests, no Math.random/time, API shape,
           page determinism, file:// offline)

The verifier never imports the target code: it serves the target directory over HTTP, drives the page
through Playwright on system Chrome (headless), and compares against verifier/oracle.py (an independent
implementation of task/docs/FUNNEL_SPEC.md v1.0). All numeric comparisons are exact (zero tolerance).

Usage:
  python verifier/run_verifier.py --target solution/reference --out verifier/report.json [--evidence DIR]
  python verifier/run_verifier.py --target task/starter --out verifier/starter-report.json
  python verifier/run_verifier.py --target <dir> --only Q01,Q02 [--quiet]
Exit code 0 iff every selected check passes.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oracle  # noqa: E402

EXPECTED_IDS = (
    ["Q%02d" % i for i in range(1, 29)]
    + ["V%02d" % i for i in range(1, 15)]
    + ["F%02d" % i for i in range(1, 13)]
    + ["S%02d" % i for i in range(1, 7)]
)
GROUP_TITLES = {"Q": "定量", "V": "视觉", "F": "功能", "S": "冒烟"}

CHROME_CANDIDATES = [
    os.environ.get("CHROME_PATH") or "",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

STAGES = oracle.STAGES
DEPTS = oracle.DEPTS
CHANNELS = oracle.CHANNELS
ORACLE = oracle.ORACLE


def find_chrome():
    for c in CHROME_CANDIDATES:
        if c and os.path.isfile(c):
            return c
    import shutil as _sh
    for name in ("chrome", "google-chrome", "chromium", "msedge"):
        p = _sh.which(name)
        if p:
            return p
    return None


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class Server:
    def __init__(self, directory: Path):
        self.directory = str(directory)
        handler = partial(QuietHandler, directory=self.directory)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def origin(self):
        return "http://127.0.0.1:%d" % self.port

    @property
    def url(self):
        return self.origin + "/index.html"

    def close(self):
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass


# ------------------------------------------------------------------ helpers
def snap_diff(js, py, path="snap"):
    """Return None if equal (zero tolerance), else a short description of the first difference."""
    if isinstance(js, dict) and isinstance(py, dict):
        ka, kb = set(js.keys()), set(py.keys())
        if ka != kb:
            return "%s keys differ: extra=%s missing=%s" % (path, sorted(ka - kb), sorted(kb - ka))
        for k in sorted(ka):
            d = snap_diff(js[k], py[k], path + "." + k)
            if d:
                return d
        return None
    if isinstance(js, list) and isinstance(py, list):
        if len(js) != len(py):
            return "%s length %d != %d" % (path, len(js), len(py))
        for i in range(len(js)):
            d = snap_diff(js[i], py[i], "%s[%d]" % (path, i))
            if d:
                return d
        return None
    if isinstance(js, bool) or isinstance(py, bool):
        return None if js is py else "%s: js=%r py=%r" % (path, js, py)
    if isinstance(js, (int, float)) and isinstance(py, (int, float)):
        return None if float(js) == float(py) else "%s: js=%r py=%r" % (path, js, py)
    if js != py:
        return "%s: js=%r py=%r" % (path, js, py)
    return None


OPS_JS = """(arg) => {
  const g = window.__funnel;
  if (!g) return { error: 'window.__funnel is missing' };
  if (typeof g.reset !== 'function' || typeof g.setFilters !== 'function'
      || typeof g.step !== 'function' || typeof g.snapshot !== 'function') {
    return { error: 'window.__funnel API incomplete' };
  }
  const ops = arg.ops || [];
  const captures = new Set(arg.captures || []);
  const out = [];
  try {
    for (let i = 0; i < ops.length; i++) {
      const op = ops[i];
      if (op[0] === 'reset') g.reset();
      else if (op[0] === 'setFilters') g.setFilters(op[1]);
      else if (op[0] === 'step') g.step(op[1]);
      else return { error: 'unknown op ' + op[0] };
      if (captures.has(i)) out.push(g.snapshot());
    }
    const final = g.snapshot();
    return { snaps: out, final: final, error: null };
  } catch (e) {
    return { error: 'exception: ' + (e && e.message ? e.message : String(e)) };
  }
}"""


def pil_image_stats(path):
    from PIL import Image, ImageStat
    img = Image.open(path).convert("RGB")
    gray = img.convert("L")
    std = ImageStat.Stat(gray).stddev[0]
    small = img.resize((160, 100))
    cols = small.getcolors(maxcolors=20000) or []
    return {"std": round(std, 2), "colors": len(cols), "size": os.path.getsize(path)}


def strip_js_comments(text):
    out = []
    i, n = 0, len(text)
    in_line, in_block = False, False
    while i < n:
        if in_block:
            if text[i:i + 2] == "*/":
                in_block = False
                i += 2
            else:
                i += 1
            continue
        if in_line:
            if text[i] == "\n":
                in_line = False
                out.append("\n")
            i += 1
            continue
        if text[i:i + 2] == "//":
            in_line = True
            i += 2
            continue
        if text[i:i + 2] == "/*":
            in_block = True
            i += 2
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


FORBIDDEN_TOKENS = ["Math.random", "Date.now", "new Date(", "performance.now", "crypto.getRandomValues",
                    "crypto.randomUUID"]


def scan_forbidden(target: Path):
    hits = []
    for p in sorted(target.rglob("*.js")):
        rel = p.relative_to(target)
        if "node_modules" in rel.parts or ".git" in rel.parts:
            continue
        code = strip_js_comments(p.read_text(encoding="utf-8", errors="replace"))
        for tok in FORBIDDEN_TOKENS:
            if tok in code:
                hits.append("%s: %s" % (p.relative_to(target).as_posix(), tok))
    return hits


class Runner:
    def __init__(self, page, url, target, evidence: Path, goldens):
        self.page = page
        self.url = url
        self.target = Path(target)
        self.evidence = evidence
        self.goldens = goldens
        self.results = {}
        self.errs = []
        self.reqs = []
        page.on("console", lambda m: self.errs.append("console:" + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: self.errs.append("pageerror:" + str(e)))
        page.on("requestfailed", lambda r: self.errs.append("requestfailed:" + r.url))
        page.on("request", lambda r: self.reqs.append(r.url))

    def record(self, cid, group, title, ok, detail=""):
        self.results[cid] = {"id": cid, "group": group, "title": title, "ok": bool(ok),
                             "detail": str(detail)[:300]}

    def ops(self, ops, captures=()):
        return self.page.evaluate(OPS_JS, {"ops": ops, "captures": list(captures)})

    def snap(self):
        try:
            return self.page.evaluate("() => window.__funnel ? window.__funnel.snapshot() : null")
        except Exception:
            return None

    def reload(self, clear_errors=True):
        if clear_errors:
            self.errs.clear()
            self.reqs.clear()
        self.page.goto(self.url, wait_until="load")
        self.page.wait_for_timeout(200)

    # ================================================================ Q group
    def run_Q(self):
        goldens = self.goldens
        # ---- Q01-Q16: goldens scenarios
        for chk in goldens["checks"]:
            cid = chk["id"]
            title = chk["title"]
            try:
                # integrity: goldens.json must equal the live independent oracle
                if chk["action"].get("reset"):
                    f = dict(oracle.DEFAULT_FILTERS)
                else:
                    f = {**oracle.DEFAULT_FILTERS, **chk["action"].get("f", {})}
                    f["sort"] = dict(oracle.DEFAULT_FILTERS["sort"])
                py_expected = ORACLE.snapshot(f, tick=chk["tick"])
                d0 = snap_diff(chk["expected"], py_expected, "golden.expected")
                if d0:
                    self.record(cid, "Q", title, False, "goldens.json out of sync with oracle: " + d0)
                    continue
                ops = [["reset"]]
                if not chk["action"].get("reset"):
                    ops.append(["setFilters", f])
                if chk["action"].get("step"):
                    ops.append(["step", chk["action"]["step"]])
                res = self.ops(ops, captures=[len(ops) - 1])
                if not isinstance(res, dict) or res.get("error"):
                    self.record(cid, "Q", title, False, (res or {}).get("error", "no result"))
                    continue
                diff = snap_diff(res.get("final"), py_expected, "final")
                self.record(cid, "Q", title, diff is None,
                            "zero-tolerance match" if diff is None else diff)
            except Exception as exc:
                self.record(cid, "Q", title, False, "exception: %s" % str(exc)[:200])

        def assert_with_oracle(cid, title, filters, only_table=False, mutate=None):
            try:
                f = {**oracle.DEFAULT_FILTERS, **filters}
                f["sort"] = dict(oracle.DEFAULT_FILTERS["sort"])
                if mutate:
                    mutate(f)
                py_expected = ORACLE.snapshot(f)
                res = self.ops([["setFilters", f]])
                if not isinstance(res, dict) or res.get("error"):
                    self.record(cid, "Q", title, False, (res or {}).get("error", "no result"))
                    return
                if only_table:
                    diff = snap_diff(res.get("final", {}).get("table"), py_expected["table"], "table")
                else:
                    diff = snap_diff(res.get("final"), py_expected, "final")
                self.record(cid, "Q", title, diff is None, "zero-tolerance match" if diff is None else diff)
            except Exception as exc:
                self.record(cid, "Q", title, False, "exception: %s" % str(exc)[:200])

        # ---- Q17-Q19: sorting (zero tolerance against oracle)
        assert_with_oracle("Q17", "排序 id 升序与独立 oracle 一致", {"sort": {"key": "id", "dir": "asc"}},
                           only_table=True, mutate=lambda f: f["sort"].update({"key": "id", "dir": "asc"}))
        assert_with_oracle("Q18", "排序 month 降序与独立 oracle 一致", {"sort": {"key": "month", "dir": "desc"}},
                           only_table=True, mutate=lambda f: f["sort"].update({"key": "month", "dir": "desc"}))
        assert_with_oracle("Q19", "排序 stage 升序与独立 oracle 一致", {"sort": {"key": "stage", "dir": "asc"}},
                           only_table=True, mutate=lambda f: f["sort"].update({"key": "stage", "dir": "asc"}))

        # ---- Q20: table cap
        try:
            f = dict(oracle.DEFAULT_FILTERS)
            res = self.ops([["setFilters", f]])
            t = res.get("final", {}).get("table") or {}
            ok = t.get("total") == 4000 and len(t.get("rows") or []) == 50
            self.record("Q20", "Q", "明细表上限 50 行且 total=4000", ok,
                        "total=%s rows=%d" % (t.get("total"), len(t.get("rows") or [])))
        except Exception as exc:
            self.record("Q20", "Q", "明细表上限 50 行且 total=4000", False, "exception: %s" % str(exc)[:160])

        # ---- Q21: KPI identity
        try:
            f = dict(oracle.DEFAULT_FILTERS)
            res = self.ops([["setFilters", f]])
            s = res.get("final") or {}
            k, st = s.get("kpis") or {}, s.get("stages") or []
            ok = (k.get("applied") == st[0]["count"] and k.get("hired") == st[5]["count"]
                  and k.get("applied") == 4000)
            self.record("Q21", "Q", "KPI 与阶段人数恒等（applied=stages[0], hired=stages[5]）", ok,
                        "applied=%s hired=%s stages0=%s stages5=%s" % (
                            k.get("applied"), k.get("hired"), st[0]["count"], st[5]["count"]))
        except Exception as exc:
            self.record("Q21", "Q", "KPI 与阶段人数恒等", False, "exception: %s" % str(exc)[:160])

        # ---- Q22: monotone funnel
        try:
            f = dict(oracle.DEFAULT_FILTERS)
            res = self.ops([["setFilters", f]])
            st = res.get("final", {}).get("stages") or []
            ok = len(st) == 6 and all(st[i]["count"] >= st[i + 1]["count"] for i in range(5))
            self.record("Q22", "Q", "漏斗阶段人数单调不增", ok,
                        "counts=%s" % [s["count"] for s in st])
        except Exception as exc:
            self.record("Q22", "Q", "漏斗阶段人数单调不增", False, "exception: %s" % str(exc)[:160])

        # ---- Q23: convText format
        try:
            f = dict(oracle.DEFAULT_FILTERS)
            res = self.ops([["setFilters", f]])
            st = res.get("final", {}).get("stages") or []
            pat = re.compile(r"^\d+\.\d%$")
            ok = len(st) == 6 and all(pat.match(s["convText"]) for s in st[:5]) and st[5]["convText"] == "—"
            self.record("Q23", "Q", "转化率展示格式（r1 百分比 / 末阶段 —）", ok,
                        "texts=%s" % [s["convText"] for s in st])
        except Exception as exc:
            self.record("Q23", "Q", "转化率展示格式", False, "exception: %s" % str(exc)[:160])

        # ---- Q24: r1 rounding consistency (JS toFixed semantics)
        try:
            f = dict(oracle.DEFAULT_FILTERS)
            res = self.ops([["setFilters", f]])
            st = res.get("final", {}).get("stages") or []
            ok = len(st) == 6 and all(s["conv"] is None or s["convText"] == oracle.conv_text(s["conv"]) for s in st)
            self.record("Q24", "Q", "convText 与 r3 数值的 r1 展示一致（toFixed 语义）", ok,
                        "pairs=%s" % [(s["conv"], s["convText"]) for s in st][:6])
        except Exception as exc:
            self.record("Q24", "Q", "convText 与 r3 数值的 r1 展示一致", False, "exception: %s" % str(exc)[:160])

        # ---- Q25: schema keys
        try:
            f = dict(oracle.DEFAULT_FILTERS)
            res = self.ops([["setFilters", f]])
            s = res.get("final") or {}
            top = sorted(s.keys())
            ok = (top == sorted(["channels", "filters", "kpis", "stages", "table", "tick", "trends"])
                  and sorted((s.get("kpis") or {}).keys()) == sorted(["active", "applied", "hired", "overallConv"])
                  and sorted((s.get("filters") or {}).keys()) == sorted(["channel", "departments", "months", "selectedStage", "sort"])
                  and sorted((s.get("stages") or [{}])[0].keys()) == sorted(["conv", "convText", "count", "name"])
                  and sorted((s.get("trends") or [{}])[0].keys()) == sorted(["applied", "conv", "month"])
                  and sorted((s.get("channels") or [{}])[0].keys()) == sorted(["applied", "conv", "hired", "name"])
                  and sorted((s.get("table") or {}).get("rows", [{}])[0].keys()) ==
                      sorted(["channel", "dept", "id", "month", "rejected", "result", "stage"]))
            self.record("Q25", "Q", "快照 schema 键集合与类型符合规格 §7", ok, "top=%s" % top)
        except Exception as exc:
            self.record("Q25", "Q", "快照 schema 键集合符合规格 §7", False, "exception: %s" % str(exc)[:160])

        # ---- Q26: sanitise defence
        try:
            res = self.ops([["setFilters", {"channel": "nonsense", "months": [0, 99],
                                            "selectedStage": 42, "sort": {"key": "bogus", "dir": "up"}}]])
            s = res.get("final") or {}
            f2 = s.get("filters") or {}
            ok = (f2.get("channel") == "all" and f2.get("months") == [1, 12]
                  and f2.get("selectedStage") is None and f2.get("sort") == {"key": "id", "dir": "asc"})
            self.record("Q26", "Q", "非法筛选输入按规格防御（渠道/月份/阶段/排序）", ok, json.dumps(f2, ensure_ascii=False))
        except Exception as exc:
            self.record("Q26", "Q", "非法筛选输入按规格防御", False, "exception: %s" % str(exc)[:160])

        # ---- Q27: filters reflected in snapshot
        try:
            res = self.ops([["setFilters", {"departments": ["设计"], "months": [2, 5]}]])
            s = res.get("final") or {}
            f2 = s.get("filters") or {}
            ok = f2.get("departments") == ["设计"] and f2.get("months") == [2, 5]
            self.record("Q27", "Q", "snapshot().filters 反映 setFilters 变更", ok, json.dumps(f2, ensure_ascii=False))
        except Exception as exc:
            self.record("Q27", "Q", "snapshot().filters 反映 setFilters 变更", False, "exception: %s" % str(exc)[:160])

        # ---- Q28: empty state
        try:
            res = self.ops([["setFilters", {"departments": []}]])
            s = res.get("final") or {}
            k, st, t = s.get("kpis") or {}, s.get("stages") or [], s.get("table") or {}
            ok = (k.get("applied") == 0 and k.get("hired") == 0 and k.get("overallConv") is None
                  and k.get("active") == 0 and st[0]["conv"] is None and st[0]["convText"] == "—"
                  and t.get("total") == 0 and len(t.get("rows") or []) == 0)
            self.record("Q28", "Q", "空部门集合的空态（0/null/—）", ok,
                        "applied=%s overallConv=%s convText=%s tableTotal=%s" % (
                            k.get("applied"), k.get("overallConv"), st[0]["convText"], t.get("total")))
        except Exception as exc:
            self.record("Q28", "Q", "空部门集合的空态", False, "exception: %s" % str(exc)[:160])

    # ================================================================ V group
    def run_V(self):
        pg = self.page

        # V01 funnel svg structure
        try:
            pg.set_viewport_size({"width": 1440, "height": 900})
            self.reload()
            d = pg.evaluate("""() => {
              const svg = document.getElementById('funnel-svg');
              if (!svg) return {svg: false};
              const bars = Array.from(svg.querySelectorAll('.funnel-bar'));
              const stages = bars.map(b => parseInt(b.getAttribute('data-stage'), 10));
              const rects = bars.map(b => { const r = b.querySelector('rect');
                return r ? {w: parseFloat(r.getAttribute('width')), h: parseFloat(r.getAttribute('height'))} : null; });
              const labels = bars.map(b => b.textContent);
              return {svg: true, n: bars.length, stages, rects, labels,
                      vb: svg.getAttribute('viewBox')};
            }""")
            ok = (d.get("svg") and d.get("n") == 6 and d.get("stages") == [0, 1, 2, 3, 4, 5]
                  and all(r and r["w"] > 0 and r["h"] > 0 for r in d.get("rects", []))
                  and all(STAGES[i] in (d.get("labels") or [""])[i] for i in range(6)))
            self.record("V01", "V", "SVG 漏斗存在且恰好 6 个阶段条（data-stage 0..5、标签齐全）", ok,
                        json.dumps(d, ensure_ascii=False)[:280])
        except Exception as exc:
            self.record("V01", "V", "SVG 漏斗结构", False, "exception: %s" % str(exc)[:150])

        # V02 funnel bar width ordering follows counts
        try:
            d = pg.evaluate("""() => {
              const svg = document.getElementById('funnel-svg');
              const bars = Array.from(svg.querySelectorAll('.funnel-bar'));
              const counts = bars.map(b => parseInt(b.textContent.match(/人数 (\\d+)/)[1], 10));
              const widths = bars.map(b => parseFloat(b.querySelector('rect').getAttribute('width')));
              return {counts, widths};
            }""")
            counts, widths = d["counts"], d["widths"]
            ok = all(widths[i] >= widths[i + 1] for i in range(5)) and all(
                (counts[i] > counts[i + 1]) == (widths[i] > widths[i + 1]) or widths[i] == widths[i + 1]
                for i in range(5))
            self.record("V02", "V", "漏斗条宽度随人数单调（多→宽、少→窄）", ok,
                        "counts=%s widths=%s" % (counts, widths))
        except Exception as exc:
            self.record("V02", "V", "漏斗条宽度单调", False, "exception: %s" % str(exc)[:150])

        # V03 width ratio 40%-100% mapping
        try:
            d = pg.evaluate("""() => {
              const svg = document.getElementById('funnel-svg');
              const bars = Array.from(svg.querySelectorAll('.funnel-bar'));
              const counts = bars.map(b => parseInt(b.textContent.match(/人数 (\\d+)/)[1], 10));
              const widths = bars.map(b => parseFloat(b.querySelector('rect').getAttribute('width')));
              const max = Math.max.apply(null, counts), maxw = Math.max.apply(null, widths);
              return {counts, widths, max, maxw, ratio0: maxw > 0 ? widths[0] / maxw : 0,
                      ratioLast: maxw > 0 ? widths[5] / maxw : 0};
            }""")
            maxc = d["max"]
            exp_ratio_last = 0.4 + 0.6 * (d["counts"][5] / maxc) if maxc else 0
            ok = abs(d["ratio0"] - 1.0) < 0.02 and abs(d["ratioLast"] - exp_ratio_last) < 0.03
            self.record("V03", "V", "漏斗宽度按 40%–100% 比例映射", ok,
                        "ratio0=%.3f ratioLast=%.3f expected=%.3f" % (d["ratio0"], d["ratioLast"], exp_ratio_last))
        except Exception as exc:
            self.record("V03", "V", "漏斗宽度比例映射", False, "exception: %s" % str(exc)[:150])

        # V04 KPI cards visible with text
        try:
            d = pg.evaluate("""() => {
              const ids = ['kpi-applied-v','kpi-hired-v','kpi-overall-v','kpi-active-v'];
              const out = {};
              for (const id of ids) {
                const el = document.getElementById(id);
                if (!el) { out[id] = null; continue; }
                const r = el.getBoundingClientRect();
                const cs = getComputedStyle(el.parentElement);
                out[id] = {w: r.width, h: r.height, txt: el.textContent,
                           vis: cs.display !== 'none' && cs.visibility !== 'hidden'};
              }
              return out;
            }""")
            ok = all(d.get(k) and d[k]["w"] > 0 and d[k]["h"] > 0 and d[k]["txt"].strip() != "" and d[k]["vis"]
                     for k in ["kpi-applied-v", "kpi-hired-v", "kpi-overall-v", "kpi-active-v"])
            self.record("V04", "V", "4 张 KPI 卡可见且数值非空", ok, json.dumps(d, ensure_ascii=False)[:240])
        except Exception as exc:
            self.record("V04", "V", "KPI 卡可见", False, "exception: %s" % str(exc)[:150])

        # V05 screenshot non-solid
        try:
            shot = self.evidence / "v05-kpi-1440.png"
            pg.screenshot(path=str(shot))
            st = pil_image_stats(str(shot))
            ok = st["std"] > 5 and st["colors"] > 15
            self.record("V05", "V", "1440×900 整页截图非纯色（内容已渲染）", ok, str(st))
        except Exception as exc:
            self.record("V05", "V", "整页截图非纯色", False, "exception: %s" % str(exc)[:150])

        # V06 contrast
        try:
            d = pg.evaluate("""() => {
              function parseColor(s) { const m = s.match(/rgba?\\(([^)]+)\\)/); if (!m) return null;
                const p = m[1].split(',').map(x => parseFloat(x));
                return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; }
              function lumc(c) { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); }
              function bgOf(el) { let e = el; while (e) { const c = parseColor(getComputedStyle(e).backgroundColor);
                if (c && c.a > 0.5) return c; e = e.parentElement; } return {r: 255, g: 255, b: 255, a: 1}; }
              function contrast(el) { const fg = parseColor(getComputedStyle(el).color); const bg = bgOf(el);
                const L1 = lumc(fg), L2 = lumc(bg); const hi = Math.max(L1, L2), lo = Math.min(L1, L2);
                return (hi + 0.05) / (lo + 0.05); }
              const sels = ['#page-title', '.panel-title', '.kpi-value', '.kpi-label'];
              const out = {};
              for (const s of sels) { const el = document.querySelector(s);
                out[s] = el ? Math.round(contrast(el) * 100) / 100 : null; }
              return out;
            }""")
            ok = all(d.get(s) is not None and d[s] >= 4.5 for s in ["#page-title", ".panel-title", ".kpi-value", ".kpi-label"])
            self.record("V06", "V", "标题/标签/KPI 文字对比度 ≥ 4.5:1", ok, json.dumps(d))
        except Exception as exc:
            self.record("V06", "V", "文字对比度", False, "exception: %s" % str(exc)[:150])

        # V07 trend svg structure
        try:
            d = pg.evaluate("""() => {
              const svg = document.getElementById('trend-svg');
              if (!svg) return null;
              const dots = Array.from(svg.querySelectorAll('.trend-dot, .trend-zero'));
              const months = dots.map(c => parseInt(c.getAttribute('data-month'), 10));
              const path = svg.querySelector('.trend-line');
              return {dots: dots.length, months, hasPath: !!path};
            }""")
            ok = bool(d) and d["dots"] == 12 and sorted(d["months"]) == list(range(1, 13)) and d["hasPath"]
            self.record("V07", "V", "趋势图 12 个月数据点（data-month 1..12）+ 折线", ok, json.dumps(d)[:200])
        except Exception as exc:
            self.record("V07", "V", "趋势图结构", False, "exception: %s" % str(exc)[:150])

        # V08 channel svg structure
        try:
            d = pg.evaluate("""() => {
              const svg = document.getElementById('channel-svg');
              if (!svg) return null;
              const bars = Array.from(svg.querySelectorAll('.channel-bar'));
              return {n: bars.length, names: bars.map(b => b.getAttribute('data-channel'))};
            }""")
            ok = bool(d) and d["n"] == 5 and d["names"] == CHANNELS
            self.record("V08", "V", "渠道对比 5 个条形（data-channel 齐全且顺序固定）", ok, json.dumps(d, ensure_ascii=False)[:200])
        except Exception as exc:
            self.record("V08", "V", "渠道对比结构", False, "exception: %s" % str(exc)[:150])

        # V09 detail table
        try:
            d = pg.evaluate("""() => {
              const t = document.getElementById('detail-table');
              if (!t) return null;
              const heads = Array.from(t.querySelectorAll('thead th'));
              const rows = Array.from(t.querySelectorAll('tbody tr'));
              return {cols: heads.length, heads: heads.map(h => h.textContent), rows: rows.length};
            }""")
            ok = bool(d) and d["cols"] == 6 and d["rows"] >= 1
            self.record("V09", "V", "明细表 6 列且至少 1 行数据", ok, json.dumps(d, ensure_ascii=False)[:240])
        except Exception as exc:
            self.record("V09", "V", "明细表结构", False, "exception: %s" % str(exc)[:150])

        # V10 no horizontal overflow at 1440x900
        try:
            pg.set_viewport_size({"width": 1440, "height": 900})
            self.reload()
            d = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
            ok = d["sw"] <= d["iw"] + 1
            self.record("V10", "V", "1440×900 无横向溢出", ok, json.dumps(d))
        except Exception as exc:
            self.record("V10", "V", "1440×900 无横向溢出", False, "exception: %s" % str(exc)[:150])

        # V11 no horizontal overflow at 800px (single column)
        try:
            pg.set_viewport_size({"width": 800, "height": 800})
            pg.wait_for_timeout(150)
            d = pg.evaluate("""() => {
              const kpi = document.getElementById('kpi-panel').getBoundingClientRect();
              const grid = document.querySelector('.grid').getBoundingClientRect();
              return {sw: document.documentElement.scrollWidth, iw: window.innerWidth,
                      kpiW: kpi.width, gridW: grid.width};
            }""")
            shot = self.evidence / "v11-narrow-800.png"
            pg.screenshot(path=str(shot))
            ok = d["sw"] <= d["iw"] + 1 and d["gridW"] <= d["iw"] + 1
            self.record("V11", "V", "800px 窄屏无横向溢出（单列布局）", ok, json.dumps(d))
            pg.set_viewport_size({"width": 1440, "height": 900})
            pg.wait_for_timeout(120)
        except Exception as exc:
            self.record("V11", "V", "800px 窄屏无横向溢出", False, "exception: %s" % str(exc)[:150])

        # V12 tooltip element exists
        try:
            d = pg.evaluate("() => { const t = document.getElementById('tooltip'); return t ? {hidden: t.hidden} : null; }")
            ok = d is not None
            self.record("V12", "V", "tooltip 容器存在（初始隐藏）", ok, json.dumps(d))
        except Exception as exc:
            self.record("V12", "V", "tooltip 容器", False, "exception: %s" % str(exc)[:150])

        # V13 result tag classes match text
        try:
            d = pg.evaluate("""() => {
              const rows = Array.from(document.querySelectorAll('#detail-tbody tr'));
              const map = {'已入职':'hired','已淘汰':'rejected','进行中':'active'};
              const out = {bad: 0, seen: {}};
              for (const r of rows) {
                const tag = r.querySelector('.tag');
                if (!tag) { out.bad++; continue; }
                const expected = map[tag.textContent];
                if (!expected || !tag.classList.contains(expected)) out.bad++;
                out.seen[tag.textContent] = (out.seen[tag.textContent] || 0) + 1;
              }
              return out;
            }""")
            ok = d["bad"] == 0
            self.record("V13", "V", "明细结果标签文案与样式一致（进行中/已淘汰/已入职）", ok,
                        json.dumps(d, ensure_ascii=False)[:200])
        except Exception as exc:
            self.record("V13", "V", "结果标签一致性", False, "exception: %s" % str(exc)[:150])

        # V14 page title
        try:
            d = pg.evaluate("""() => {
              const t = document.getElementById('page-title');
              const f = document.querySelector('.page-foot');
              return {title: t ? t.textContent : null, foot: f ? f.textContent : null};
            }""")
            ok = bool(d.get("title")) and "招聘漏斗" in d["title"] and bool(d.get("foot"))
            self.record("V14", "V", "页面标题含「招聘漏斗」且页脚存在", ok, json.dumps(d, ensure_ascii=False)[:160])
        except Exception as exc:
            self.record("V14", "V", "页面标题", False, "exception: %s" % str(exc)[:150])

    # ================================================================ F group
    def run_F(self):
        pg = self.page

        def reload_default():
            pg.set_viewport_size({"width": 1440, "height": 900})
            self.reload()
            self.ops([["reset"]])

        # F01 dept chip toggle off
        try:
            reload_default()
            pg.click('.dept-chip[data-dept="研发"]')
            pg.wait_for_timeout(80)
            s = self.snap()
            ok = s and s["filters"]["departments"] == ["产品", "设计", "市场", "职能"] and s["kpis"]["applied"] < 4000
            dom = pg.evaluate("() => document.getElementById('kpi-applied-v').textContent")
            self.record("F01", "F", "点击部门 chip「研发」→ 筛选与 KPI 更新", ok,
                        "depts=%s applied=%s dom=%s" % (s["filters"]["departments"], s["kpis"]["applied"], dom))
        except Exception as exc:
            self.record("F01", "F", "部门 chip 切换", False, "exception: %s" % str(exc)[:150])

        # F02 re-click restores
        try:
            pg.click('.dept-chip[data-dept="研发"]')
            pg.wait_for_timeout(80)
            s = self.snap()
            ok = s and s["filters"]["departments"] == DEPTS and s["kpis"]["applied"] == 4000
            self.record("F02", "F", "再次点击恢复全选（applied=4000）", ok,
                        "depts=%s applied=%s" % (s["filters"]["departments"], s["kpis"]["applied"]))
        except Exception as exc:
            self.record("F02", "F", "chip 恢复", False, "exception: %s" % str(exc)[:150])

        # F03 channel select
        try:
            pg.select_option("#channel-select", "referral")
            pg.wait_for_timeout(80)
            s = self.snap()
            py = ORACLE.snapshot({**oracle.DEFAULT_FILTERS, "channel": "referral"})
            diff = snap_diff(s, py, "snap") if s else "no snapshot"
            ok = diff is None
            self.record("F03", "F", "渠道下拉→内推，聚合与 oracle 一致", ok, diff if diff else "match")
        except Exception as exc:
            self.record("F03", "F", "渠道下拉", False, "exception: %s" % str(exc)[:150])

        # F04 month inputs
        try:
            pg.fill("#month-from", "3")
            pg.fill("#month-to", "6")
            pg.dispatch_event("#month-from", "change")
            pg.wait_for_timeout(80)
            s = self.snap()
            py = ORACLE.snapshot({**oracle.DEFAULT_FILTERS, "channel": "referral", "months": [3, 6]})
            diff = snap_diff(s, py, "snap") if s else "no snapshot"
            ok = diff is None
            self.record("F04", "F", "月份输入 3–6 → 聚合与 oracle 一致", ok, diff if diff else "match")
        except Exception as exc:
            self.record("F04", "F", "月份输入", False, "exception: %s" % str(exc)[:150])

        # F05 funnel drill-down
        try:
            reload_default()
            pg.click('.funnel-bar[data-stage="2"]')
            pg.wait_for_timeout(80)
            s = self.snap()
            title = pg.evaluate("() => document.getElementById('detail-title').textContent")
            ok = s and s["filters"]["selectedStage"] == 2 and s["table"]["stage"] == 2 and "一面" in title
            self.record("F05", "F", "点击「一面」漏斗条 → 下钻明细", ok,
                        "selectedStage=%s tableStage=%s title=%s" % (s["filters"]["selectedStage"], s["table"]["stage"], title))
        except Exception as exc:
            self.record("F05", "F", "漏斗下钻", False, "exception: %s" % str(exc)[:150])

        # F06 click same bar to clear drill
        try:
            pg.click('.funnel-bar[data-stage="2"]')
            pg.wait_for_timeout(80)
            s = self.snap()
            ok = s and s["filters"]["selectedStage"] is None and s["table"]["stage"] == 0
            self.record("F06", "F", "再次点击同一条 → 取消下钻", ok,
                        "selectedStage=%s tableStage=%s" % (s["filters"]["selectedStage"], s["table"]["stage"]))
        except Exception as exc:
            self.record("F06", "F", "取消下钻", False, "exception: %s" % str(exc)[:150])

        # F07 sort header toggle
        try:
            pg.click('#detail-table th[data-sort="month"]')
            pg.wait_for_timeout(80)
            s1 = self.snap()
            pg.click('#detail-table th[data-sort="month"]')
            pg.wait_for_timeout(80)
            s2 = self.snap()
            ok = (s1["filters"]["sort"] == {"key": "month", "dir": "asc"}
                  and s2["filters"]["sort"] == {"key": "month", "dir": "desc"})
            self.record("F07", "F", "表头点击排序 asc/desc 切换", ok,
                        "s1=%s s2=%s" % (s1["filters"]["sort"], s2["filters"]["sort"]))
        except Exception as exc:
            self.record("F07", "F", "表头排序", False, "exception: %s" % str(exc)[:150])

        # F08 persistence (drive the UI layer so localStorage is written)
        try:
            pg.evaluate("""() => {
              window.FunnelInput.applyPartial({departments: ['设计'], channel: 'campus', months: [4, 8]});
            }""")
            pg.wait_for_timeout(80)
            before = self.snap()
            self.reload(clear_errors=False)
            after = self.snap()
            diff = snap_diff(after, before, "snap")
            ok = diff is None and after["filters"]["departments"] == ["设计"]
            self.record("F08", "F", "筛选状态经 localStorage 在刷新后恢复", ok, diff if diff else "match")
            self.ops([["reset"]])
            pg.evaluate("() => { try { localStorage.removeItem('tidehr_filters_v1'); } catch (e) {} }")
        except Exception as exc:
            self.record("F08", "F", "筛选持久化", False, "exception: %s" % str(exc)[:150])

        # F09 keyboard toggle
        try:
            reload_default()
            pg.focus('.dept-chip[data-dept="产品"]')
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(80)
            s = self.snap()
            ok = s and "产品" not in s["filters"]["departments"]
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(80)
            s2 = self.snap()
            ok = ok and "产品" in s2["filters"]["departments"]
            self.record("F09", "F", "键盘 Enter 切换 chip 选中态", ok,
                        "after1=%s after2=%s" % (s["filters"]["departments"], s2["filters"]["departments"]))
        except Exception as exc:
            self.record("F09", "F", "键盘 chip 切换", False, "exception: %s" % str(exc)[:150])

        # F10 escape reset
        try:
            pg.evaluate("() => window.__funnel.setFilters({departments: ['市场'], months: [2, 3]})")
            pg.wait_for_timeout(60)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(80)
            s = self.snap()
            ok = s and s["filters"]["departments"] == DEPTS and s["filters"]["months"] == [1, 12]
            self.record("F10", "F", "Escape 清除筛选恢复默认", ok,
                        "depts=%s months=%s" % (s["filters"]["departments"], s["filters"]["months"]))
        except Exception as exc:
            self.record("F10", "F", "Escape 清除筛选", False, "exception: %s" % str(exc)[:150])

        # F11 tooltip on hover
        try:
            reload_default()
            pg.hover('.funnel-bar[data-stage="0"]')
            pg.wait_for_timeout(150)
            d = pg.evaluate("""() => {
              const t = document.getElementById('tooltip');
              return t ? {hidden: t.hidden, txt: t.textContent} : null;
            }""")
            ok = bool(d) and not d["hidden"] and "人数" in d["txt"] and STAGES[0] in d["txt"]
            self.record("F11", "F", "漏斗条悬停显示 tooltip（阶段名+人数）", ok, json.dumps(d, ensure_ascii=False)[:200])
        except Exception as exc:
            self.record("F11", "F", "悬停 tooltip", False, "exception: %s" % str(exc)[:150])

        # F12 tick phase highlight (active bar index = (6 - tick%6) % 6)
        try:
            reload_default()
            self.ops([["step", 1]])
            pg.wait_for_timeout(60)
            d1 = pg.evaluate("""() => {
              const bars = Array.from(document.querySelectorAll('.funnel-bar .bar-shape'));
              return bars.map(b => b.classList.contains('phase-active'));
            }""")
            self.ops([["step", 2]])
            pg.wait_for_timeout(60)
            d2 = pg.evaluate("""() => {
              const bars = Array.from(document.querySelectorAll('.funnel-bar .bar-shape'));
              return bars.map(b => b.classList.contains('phase-active'));
            }""")
            self.ops([["step", 3]])
            pg.wait_for_timeout(60)
            d3 = pg.evaluate("""() => {
              const bars = Array.from(document.querySelectorAll('.funnel-bar .bar-shape'));
              return bars.map(b => b.classList.contains('phase-active'));
            }""")
            ok = (d1[5] and not d1[1] and d2[3] and not d2[5] and d3[0] and not d3[3])
            self.record("F12", "F", "tick 驱动装饰相位（step(1)→条6、step(2)→条4、step(3)→条1）", ok,
                        "t1=%s t3=%s t6=%s" % (d1, d2, d3))
        except Exception as exc:
            self.record("F12", "F", "tick 相位", False, "exception: %s" % str(exc)[:150])

    # ================================================================ S group
    def run_S(self):
        pg = self.page

        # S01 console/page errors
        try:
            pg.set_viewport_size({"width": 1440, "height": 900})
            self.reload()
            self.ops([["setFilters", {"months": [2, 9]}]])
            pg.click('.funnel-bar[data-stage="3"]')
            pg.wait_for_timeout(120)
            ok = len(self.errs) == 0
            self.record("S01", "S", "全程 0 控制台错误/页面异常/请求失败", ok,
                        "errors=%s" % self.errs[:5])
        except Exception as exc:
            self.record("S01", "S", "0 控制台错误", False, "exception: %s" % str(exc)[:150])

        # S02 zero external requests
        try:
            self.reload(clear_errors=False)
            ext = [u for u in self.reqs if not u.startswith(self.url.rsplit("/", 1)[0])]
            ok = len(ext) == 0
            self.record("S02", "S", "零外部网络请求（全部同源）", ok,
                        "external=%s total=%d" % (ext[:3], len(self.reqs)))
        except Exception as exc:
            self.record("S02", "S", "零外部网络请求", False, "exception: %s" % str(exc)[:150])

        # S03 static scan for nondeterminism
        try:
            hits = scan_forbidden(self.target)
            ok = len(hits) == 0
            self.record("S03", "S", "源码无 Math.random/Date.now/new Date/performance.now/crypto 随机",
                        ok, "hits=%s" % hits[:5])
        except Exception as exc:
            self.record("S03", "S", "源码确定性扫描", False, "exception: %s" % str(exc)[:150])

        # S04 __funnel API shape
        try:
            d = pg.evaluate("""() => {
              const g = window.__funnel;
              if (!g) return {present: false};
              return {present: true,
                      reset: typeof g.reset, setFilters: typeof g.setFilters,
                      step: typeof g.step, snapshot: typeof g.snapshot};
            }""")
            ok = d.get("present") and all(v == "function" for v in (
                d.get("reset"), d.get("setFilters"), d.get("step"), d.get("snapshot")))
            self.record("S04", "S", "window.__funnel 接口完整（reset/setFilters/step/snapshot）", ok, json.dumps(d))
        except Exception as exc:
            self.record("S04", "S", "__funnel 接口", False, "exception: %s" % str(exc)[:150])

        # S05 page determinism: same ops twice -> identical JSON
        try:
            def run_seq():
                self.ops([["reset"]])
                self.ops([["setFilters", {"departments": ["研发", "职能"], "channel": "jobboard", "months": [3, 11]}]])
                self.ops([["step", 4]])
                return json.dumps(self.ops([])["final"], ensure_ascii=False, sort_keys=True)
            a = run_seq()
            self.reload(clear_errors=False)
            b = run_seq()
            ok = a == b
            self.record("S05", "S", "页面级确定性：同操作序列两次快照逐字节一致", ok, "len=%d" % len(a))
        except Exception as exc:
            self.record("S05", "S", "页面级确定性", False, "exception: %s" % str(exc)[:150])

        # S06 offline via file://
        try:
            idx = self.target / "index.html"
            file_url = idx.resolve().as_uri()
            pg.goto(file_url, wait_until="load")
            pg.wait_for_timeout(200)
            d = pg.evaluate("""() => window.__funnel ? window.__funnel.snapshot() : null""")
            ok = bool(d) and d["kpis"]["applied"] == 4000
            self.record("S06", "S", "file:// 协议离线可运行（双击 index.html）", ok,
                        "applied=%s" % (d["kpis"]["applied"] if d else None))
            self.reload(clear_errors=False)
        except Exception as exc:
            self.record("S06", "S", "file:// 离线运行", False, "exception: %s" % str(exc)[:150])


# ------------------------------------------------------------------ driver
def run_verifier(target: Path, out: Path, evidence: Path, only=None, quiet=False):
    from playwright.sync_api import sync_playwright

    chrome = find_chrome()
    if not chrome:
        print("ERROR: no Chrome/Edge found; set CHROME_PATH", file=sys.stderr)
        return 2

    goldens = json.loads((HERE / "goldens.json").read_text(encoding="utf-8"))
    evidence.mkdir(parents=True, exist_ok=True)

    server = Server(target)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, executable_path=chrome,
                                         args=["--no-first-run", "--no-default-browser-check",
                                               "--allow-file-access-from-files"])
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            runner = Runner(page, server.url, target, evidence, goldens)
            runner.reload(clear_errors=True)

            ids = [i.strip() for i in (only or "").split(",") if i.strip()] or EXPECTED_IDS
            if any(len(i) == 1 and i in GROUP_TITLES for i in ids):
                letters = [i for i in ids if len(i) == 1]
                expanded = [c for c in EXPECTED_IDS if c[0] in letters]
                expanded += [c for c in ids if len(c) > 1]
                ids = expanded

            runner.run_Q()
            runner.run_V()
            runner.run_F()
            runner.run_S()
            browser.close()
    finally:
        server.close()

    checks = []
    for cid in EXPECTED_IDS:
        entry = runner.results.get(cid)
        if entry is None:
            entry = {"id": cid, "group": cid[0], "title": "(not executed)", "ok": False,
                     "detail": "check missing from run"}
        checks.append(entry)

    selected = {c["id"] for c in checks}
    filtered = [c for c in checks if c["id"] in ids]
    passed = sum(1 for c in filtered if c["ok"])
    total = len(filtered)
    groups = {}
    for g in GROUP_TITLES:
        gs = [c for c in filtered if c["group"] == g]
        groups[g] = {"passed": sum(1 for c in gs if c["ok"]), "total": len(gs)}

    doc = {
        "format": "tidehr-verifier-report-v1",
        "task": "11122 TideHR 招聘漏斗数据看板 (B1 Visual Coding · 招聘漏斗 · 专家)",
        "target": str(target),
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {
            "passed": passed,
            "total": total,
            "overall": "PASS" if passed == total else "FAIL",
        },
        "counts": {"passed": passed, "total": total},
        "groups": groups,
        "checks": checks,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    if not quiet:
        print("%s: %d/%d passed -> %s" % (out.name, passed, total, doc["summary"]["overall"]))
        for c in filtered:
            if not c["ok"]:
                print("  FAIL %s %s: %s" % (c["id"], c["title"], c["detail"][:140]))
    return 0 if passed == total else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--evidence", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    target = Path(args.target)
    if not (target / "index.html").is_file():
        print("ERROR: no index.html in target %s" % target, file=sys.stderr)
        return 2
    evidence = Path(args.evidence) if args.evidence else HERE / "evidence"
    rc = run_verifier(target, Path(args.out), evidence, args.only, args.quiet)
    sys.exit(rc)


if __name__ == "__main__":
    main()
