#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mutation test for the #11122 package.

Injects real faults into copies of the reference implementation (and, as meta-mutants,
into copies of the verifier's own oracle.py / goldens.json) and asserts that the official
verifier KILLS every mutant (overall FAIL and every expected check id fails).

Writes verifier/mutation-report.json. Exit code 0 iff all mutants are killed.

Usage: python tools/mutate_tests.py [--only M01,M05] [--keep]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
VERIFIER = PKG / "verifier"
REF = PKG / "solution" / "reference"
WORK = VERIFIER / ".work" / "mutation"
REPORT = VERIFIER / "mutation-report.json"
EXCLUDE = {"__pycache__", ".pytest_cache", "node_modules", ".git", ".work", "evidence"}

MUTANTS = [
    {
        "id": "M01", "kind": "ref", "file": "js/engine.js",
        "description": "r3 舍入精度降为 2 位小数（违反 §0 的 3 位小数零容差）",
        "find": "    return Math.floor(v * 1000 + 0.5) / 1000;",
        "replace": "    return Math.floor(v * 100 + 0.5) / 100;",
        "expect_fail": ["Q01", "Q02", "Q15"],
    },
    {
        "id": "M02", "kind": "ref", "file": "js/engine.js",
        "description": "阶段人数用精确分布而非累计口径 stage>=i",
        "find": "      for (var j = 0; j <= s; j++) counts[j]++;",
        "replace": "      counts[s]++;",
        "expect_fail": ["Q01", "Q21", "V02"],
    },
    {
        "id": "M03", "kind": "ref", "file": "js/engine.js",
        "description": "忽略部门筛选（永远返回全量 4000 条）",
        "find": "      if (depts.indexOf(r.dept) < 0) continue;",
        "replace": "      if (false && depts.indexOf(r.dept) < 0) continue;",
        "expect_fail": ["Q02", "Q08", "F01"],
    },
    {
        "id": "M04", "kind": "ref", "file": "js/engine.js",
        "description": "渠道对比口径跟随渠道筛选（违反 §2.6）",
        "find": "    var base = appliedSet(records, {\n      departments: filters.departments,\n      channel: \"all\",",
        "replace": "    var base = appliedSet(records, {\n      departments: filters.departments,\n      channel: filters.channel,",
        "expect_fail": ["Q04", "Q06", "F03"],
    },
    {
        "id": "M05", "kind": "ref", "file": "js/engine.js",
        "description": "明细表上限从 50 行放宽到 100 行",
        "find": "  var MAX_TABLE_ROWS = 50;",
        "replace": "  var MAX_TABLE_ROWS = 100;",
        "expect_fail": ["Q01", "Q20"],
    },
    {
        "id": "M06", "kind": "ref", "file": "js/engine.js",
        "description": "空转化率展示串不用破折号「—」而写 0.0%",
        "find": "    if (conv === null || conv === undefined) return \"—\";",
        "replace": "    if (conv === null || conv === undefined) return \"0.0%\";",
        "expect_fail": ["Q01", "Q23", "Q28"],
    },
    {
        "id": "M07", "kind": "ref", "file": "js/engine.js",
        "description": "step(n) 不推进 tick",
        "find": "      this.tick += n;",
        "replace": "      this.tick += 0;",
        "expect_fail": ["Q15", "F12"],
    },
    {
        "id": "M08", "kind": "ref", "file": "js/input.js",
        "description": "筛选状态不写入 localStorage",
        "find": "      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({",
        "replace": "      return;\n      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({",
        "expect_fail": ["F08"],
    },
    {
        "id": "M09", "kind": "ref", "file": "js/input.js",
        "description": "漏斗条点击下钻失效",
        "find": "      var next = (snap.filters.selectedStage === stage) ? null : stage;\n      applyPartial({ selectedStage: next });",
        "replace": "      applyPartial({ selectedStage: snap.filters.selectedStage });",
        "expect_fail": ["F05"],
    },
    {
        "id": "M10", "kind": "ref", "file": "js/render.js",
        "description": "tick 相位高亮样式类被移除",
        "find": "        \"class\": \"bar-shape\" + (((tick + i) % 6 === 0) ? \" phase-active\" : \"\"),",
        "replace": "        \"class\": \"bar-shape\",",
        "expect_fail": ["F12"],
    },
    {
        "id": "M11", "kind": "ref", "file": "css/style.css",
        "description": "800px 断点强制 KPI 面板最小宽度 1200px（窄屏溢出）",
        "find": "  #kpi-panel { grid-template-columns: repeat(2, 1fr); }",
        "replace": "  #kpi-panel { grid-template-columns: repeat(2, 1fr); min-width: 1200px; }",
        "expect_fail": ["V11"],
    },
    {
        "id": "M12", "kind": "ref", "file": "js/render.js",
        "description": "渲染层引入 Math.random（违反确定性硬约束）",
        "find": "      var bw = Math.round(left + frac * (barMax - left)); // 40%..100% of barMax",
        "replace": "      var bw = Math.round(left + frac * (barMax - left) + Math.random() * 0.01);",
        "expect_fail": ["S03"],
    },
    {
        "id": "M13", "kind": "oracle", "file": "verifier/oracle.py",
        "description": "元变异：篡改独立 oracle 的 r3 精度，goldens 完整性复核应判失败",
        "find": "    return math.floor(v * 1000.0 + 0.5) / 1000.0",
        "replace": "    return math.floor(v * 100.0 + 0.5) / 100.0",
        "expect_fail": ["Q01", "Q02"],
    },
    {
        "id": "M14", "kind": "goldens", "file": "verifier/goldens.json",
        "description": "元变异：篡改 goldens.json 的期望 applied（4000→3999），oracle 复核应判失败",
        "find": "\"applied\": 4000",
        "replace": "\"applied\": 3999",
        "expect_fail": ["Q01"],
    },
]


def run_verifier_on(target: Path, out: Path, evidence: Path, verifier_dir: Path):
    cmd = [sys.executable, "-X", "utf8", str(verifier_dir / "run_verifier.py"),
           "--target", str(target), "--out", str(out), "--evidence", str(evidence), "--quiet"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    rep = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else None
    if not rep:
        raise RuntimeError("verifier produced no report: %s" % (proc.stdout + proc.stderr)[-400:])
    return rep


def run_mutant(m: dict, keep: bool):
    t0 = time.time()
    mid = m["id"]
    wdir = WORK / mid
    if wdir.exists():
        shutil.rmtree(wdir)
    wdir.mkdir(parents=True, exist_ok=True)
    if m["kind"] == "ref":
        ws = wdir / "ws"
        shutil.copytree(REF, ws, ignore=shutil.ignore_patterns(*EXCLUDE))
        target = ws
        verifier_dir = VERIFIER
        file_to_patch = ws / m["file"]
    else:
        # meta-mutant: isolated mini-package with copied verifier + data + reference
        mini = wdir / "pkg"
        shutil.copytree(VERIFIER, mini / "verifier", ignore=shutil.ignore_patterns(*EXCLUDE))
        shutil.copytree(PKG / "task" / "data", mini / "task" / "data")
        shutil.copytree(REF, mini / "solution" / "reference", ignore=shutil.ignore_patterns(*EXCLUDE))
        target = mini / "solution" / "reference"
        verifier_dir = mini / "verifier"
        file_to_patch = mini / m["file"]
    txt = file_to_patch.read_text(encoding="utf-8")
    if m["kind"] == "goldens":
        if m["find"] not in txt:
            raise RuntimeError("%s: find string missing" % mid)
        txt2 = txt.replace(m["find"], m["replace"], 1)
    else:
        cnt = txt.count(m["find"])
        if cnt != 1:
            raise RuntimeError("%s: find string occurs %d times in %s" % (mid, cnt, m["file"]))
        txt2 = txt.replace(m["find"], m["replace"])
    file_to_patch.write_text(txt2, encoding="utf-8", newline="\n")

    rep = run_verifier_on(target, wdir / "report.json", wdir / "evidence", verifier_dir)
    failed = [c["id"] for c in rep["checks"] if not c["ok"]]
    missed = [x for x in m["expect_fail"] if x not in failed]
    killed = rep["summary"]["overall"] == "FAIL" and not missed
    entry = {
        "id": mid, "kind": m["kind"], "file": m["file"], "description": m["description"],
        "expected_fail": m["expect_fail"], "actual_overall": rep["summary"]["overall"],
        "passed": rep["summary"]["passed"], "total": rep["summary"]["total"],
        "failed_count": len(failed), "failed_ids": failed,
        "missed_expected_fail": missed, "killed": killed,
        "elapsed_seconds": round(time.time() - t0, 1),
    }
    if not keep:
        shutil.rmtree(wdir, ignore_errors=True)
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    mutants = MUTANTS
    if args.only:
        keep_ids = {x.strip() for x in args.only.split(",") if x.strip()}
        mutants = [m for m in mutants if m["id"] in keep_ids]
    WORK.mkdir(parents=True, exist_ok=True)
    entries = []
    t0 = time.time()
    for m in mutants:
        e = run_mutant(m, args.keep)
        entries.append(e)
        print("%s %s [%s] %s: actual=%s passed=%d/%d failed=%d missed=%s (%.1fs)" % (
            "KILLED  " if e["killed"] else "SURVIVED", e["id"], e["kind"], e["description"],
            e["actual_overall"], e["passed"], e["total"], e["failed_count"], e["missed_expected_fail"],
            e["elapsed_seconds"]))
    ok_all = all(e["killed"] for e in entries)
    doc = {
        "format": "tidehr-mutation-report-v1",
        "task": "11122 TideHR 招聘漏斗数据看板 (B1 Visual Coding · 招聘漏斗 · 专家)",
        "ok": ok_all,
        "summary": {
            "mutants": len(entries),
            "killed": sum(1 for e in entries if e["killed"]),
            "survived": sum(1 for e in entries if not e["killed"]),
            "ref_mutants": sum(1 for e in entries if e["kind"] == "ref"),
            "meta_mutants": sum(1 for e in entries if e["kind"] != "ref"),
            "elapsed_seconds": round(time.time() - t0, 1),
        },
        "mutants": entries,
    }
    REPORT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("mutation: %s (%d/%d killed, %.1fs)" % ("ALL KILLED" if ok_all else "SURVIVORS PRESENT",
                                                   doc["summary"]["killed"], len(entries), time.time() - t0))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
