#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Discrimination suite for #11122「TideHR 招聘漏斗数据看板」.

For each variant in verifier/variants/<id>/variant.json:
  copy solution/reference -> verifier/.work/disc/<id>/ws
  apply "files" (replace whole files), "patches" (exact find -> replace), "delete"
  run verifier/run_verifier.py --target <ws> --out <work>/report.json --evidence <work>/evidence
  assert:
    ALT : overall PASS (every one of the 60 checks passes)
    S*  : overall FAIL, every must_fail id is FAIL, every must_pass id is PASS

Writes verifier/discrimination-report.json. Exit code 0 iff all variants behave as expected.

Usage: python verifier/check_discrimination.py [--only ALT,S1] [--keep]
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
REF = PKG / "solution" / "reference"
VARIANTS = HERE / "variants"
WORK = HERE / ".work" / "disc"
REPORT = HERE / "discrimination-report.json"
EXCLUDE = {"__pycache__", ".pytest_cache", "node_modules", ".git"}


def load_variants(only=None):
    out = []
    for d in sorted(VARIANTS.iterdir()):
        if not d.is_dir():
            continue
        p = d / "variant.json"
        if not p.is_file():
            continue
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["_dir"] = str(d)
        out.append(doc)
    out.sort(key=lambda v: (0 if v["id"] == "ALT" else 1, v["id"]))
    if only:
        keep = set(x.strip() for x in only.split(",") if x.strip())
        out = [v for v in out if v["id"] in keep]
    return out


def copy_ref(dst: Path):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(REF, dst, ignore=shutil.ignore_patterns(*EXCLUDE))


def apply_variant(v: dict, ws: Path):
    vdir = Path(v["_dir"])
    for rel, src in (v.get("files") or {}).items():
        target = ws / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(vdir / src, target)
    for rel in (v.get("delete") or []):
        p = ws / rel
        if p.is_file():
            p.unlink()
    for patch in (v.get("patches") or []):
        p = ws / patch["file"]
        txt = p.read_text(encoding="utf-8")
        cnt = txt.count(patch["find"])
        if cnt != 1:
            raise RuntimeError("patch find string occurs %d times in %s" % (cnt, patch["file"]))
        p.write_text(txt.replace(patch["find"], patch["replace"]), encoding="utf-8", newline="\n")


def run_one(v: dict, keep: bool):
    vid = v["id"]
    t0 = time.time()
    wdir = WORK / vid
    ws = wdir / "ws"
    copy_ref(ws)
    apply_variant(v, ws)
    rep_path = wdir / "report.json"
    ev_dir = wdir / "evidence"
    cmd = [sys.executable, "-X", "utf8", str(HERE / "run_verifier.py"),
           "--target", str(ws), "--out", str(rep_path), "--evidence", str(ev_dir), "--quiet"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    report = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.is_file() else None
    if not report:
        raise RuntimeError("no report for %s: %s" % (vid, (proc.stdout + proc.stderr)[-400:]))
    failed = [c["id"] for c in report["checks"] if not c["ok"]]
    passed = [c["id"] for c in report["checks"] if c["ok"]]
    exp = v.get("expected_overall", "FAIL")
    actual = report["summary"]["overall"]
    missed = [x for x in v.get("must_fail", []) if x not in failed]
    broken = [x for x in v.get("must_pass", []) if x not in passed]
    ok = (actual == exp) and not missed and not broken
    entry = {
        "id": vid, "name": v.get("name", vid), "expected_overall": exp, "actual_overall": actual,
        "passed": report["summary"]["passed"], "total": report["summary"]["total"],
        "must_fail": v.get("must_fail", []), "missed_must_fail": missed,
        "must_pass": v.get("must_pass", []), "broken_must_pass": broken,
        "failed_ids": failed, "ok": ok, "elapsed_seconds": round(time.time() - t0, 1),
    }
    if not keep:
        shutil.rmtree(ws, ignore_errors=True)
        shutil.rmtree(ev_dir, ignore_errors=True)
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    variants = load_variants(args.only or None)
    if not variants:
        print("no variants found")
        sys.exit(2)
    WORK.mkdir(parents=True, exist_ok=True)
    entries = []
    t0 = time.time()
    for v in variants:
        e = run_one(v, args.keep)
        entries.append(e)
        flag = "OK " if e["ok"] else "BAD"
        print("%s %-3s expected=%s actual=%s passed=%d/%d failed=%d missed_must_fail=%s broken_must_pass=%s (%.1fs)" % (
            flag, e["id"], e["expected_overall"], e["actual_overall"], e["passed"], e["total"], len(e["failed_ids"]),
            e["missed_must_fail"], e["broken_must_pass"], e["elapsed_seconds"]))
    ok_all = all(e["ok"] for e in entries)
    doc = {
        "format": "tidehr-discrimination-report-v1",
        "task": "11122 TideHR 招聘漏斗数据看板 (B1 Visual Coding · 招聘漏斗 · 专家)",
        "ok": ok_all,
        "summary": {
            "variants": len(entries),
            "alt_passed": [e["id"] for e in entries if e["id"] == "ALT" and e["actual_overall"] == "PASS"],
            "shortcut_variants_failed": sum(1 for e in entries if e["expected_overall"] == "FAIL" and e["actual_overall"] == "FAIL" and not e["missed_must_fail"] and not e["broken_must_pass"]),
            "elapsed_seconds": round(time.time() - t0, 1),
        },
        "variants": entries,
    }
    REPORT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("discrimination: %s (%d variants, %.1fs)" % ("ALL OK" if ok_all else "FAILED", len(entries), time.time() - t0))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
