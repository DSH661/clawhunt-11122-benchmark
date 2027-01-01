#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark package self-check (#11122 TideHR 招聘漏斗数据看板 · B1 Visual Coding · 招聘漏斗 · 专家).

Usage (from anywhere):
    python tools/check_package.py                # check + write package-report.json
    python tools/check_package.py --no-write     # check only, do not touch package-report.json

Four parts (逐条对应客户「四部分齐全」):
    1. task          原始需求 TASK.md（三轮委托 + 非目标 + 交付物 + 5 条验收映射）+ FUNNEL_SPEC.md 规格
                     + baseline/repro + 输入素材 data/funnel-data.json（4000 条合成记录）+ starter 骨架
    2. solution      参考成品 solution/reference/（零依赖静态站点：index.html/css/js/README/tests）
                     + reference-solution.patch（starter → reference，可 git apply）+ DESIGN.md + BENCHMARKS.md
    3. verification  rubric.md/json（60 条是/否）+ 独立 verifier（oracle.py / run_verifier.py / goldens.json 16 场景）
                     + 判别套件（ALT 第二套正确实现 + S1–S9 偷懒变体）+ 变异测试（14 变异体）
                     + report/starter-report/discrimination-report/mutation-report + evidence
    4. provenance    README / SOURCES / LICENSE（MIT + AI 训练/评测/改写授权）/ THIRD-PARTY / UNIQUENESS
                     + tools（gen_assets/check_package/make_manifest/mutate_tests）+ logs 原始输出
                     + audit / records / trial / environment / solve.sh / test.sh + MANIFEST.sha256

Exit code 0 iff all checks pass (and the MANIFEST verifies, if present).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_NAME = "package-report.json"
MANIFEST_NAME = "MANIFEST.sha256"
EXCLUDED_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".git", ".venv", "venv", ".work", ".tmp"}
EXCLUDED_FILES = {MANIFEST_NAME, ".DS_Store", "Thumbs.db"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}

REF_FILES = [
    "index.html", "css/style.css", "js/data.js", "js/engine.js", "js/render.js", "js/input.js", "js/main.js",
    "README.md", "tests/engine.test.js",
]
STARTER_FILES = ["task/starter/index.html"]
RUBRIC_IDS = (
    ["V%02d" % i for i in range(1, 15)]
    + ["F%02d" % i for i in range(1, 13)]
    + ["Q%02d" % i for i in range(1, 29)]
    + ["S%02d" % i for i in range(1, 7)]
)
VARIANTS = ["ALT"] + ["S%d" % i for i in range(1, 10)]
LOGS_REQUIRED = [
    "verifier-reference.log", "verifier-starter.log", "discrimination.log", "mutation.log", "node-test.log",
    "clean-repro.log", "check_package.log", "gen-assets-check.log", "crosscheck.log",
]
EVIDENCE_REQUIRED = ["v05-kpi-1440.png", "v11-narrow-800.png"]
STAGES = ["投递", "简历筛选", "一面", "二面", "Offer", "入职"]
DEPTS = ["研发", "产品", "设计", "市场", "职能"]
CHANNELS = ["官网", "内推", "猎头", "校园", "招聘平台"]
FORBIDDEN_TOKENS = ["Math.random", "Date.now", "new Date(", "performance.now", "crypto.getRandomValues", "crypto.randomUUID"]


class Check:
    def __init__(self, item, ok, detail=""):
        self.item, self.ok, self.detail = item, bool(ok), str(detail)[:240]

    def as_dict(self):
        return {"item": self.item, "ok": self.ok, "detail": self.detail}


def is_excluded(rel: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in rel.parts[:-1]):
        return True
    if rel.name in EXCLUDED_FILES or rel.suffix in EXCLUDED_SUFFIXES:
        return True
    return False


def package_files():
    out = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if is_excluded(rel):
            continue
        out.append(rel)
    out.sort(key=lambda r: r.as_posix())
    return out


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(rel):
    p = ROOT / rel
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def exists(rel):
    return (ROOT / rel).exists()


def load_json(rel):
    try:
        return json.loads(read_text(rel))
    except Exception:
        return None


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


# ------------------------------------------------------------------ part 1
def check_task():
    c = []
    t = read_text("task/TASK.md")
    keys = ["第 1 轮", "第 2 轮", "第 3 轮", "非目标", "验收标准", "window.__funnel", "FUNNEL_SPEC.md"]
    c.append(Check("task/TASK.md: 三轮委托 + 非目标 + 验收标准 + 接口", bool(t) and all(k in t for k in keys),
                   "missing: " + ", ".join(k for k in keys if k not in t)))
    spec = read_text("task/docs/FUNNEL_SPEC.md")
    skeys = ["STAGES", "投递", "简历筛选", "一面", "二面", "Offer", "入职", "mulberry32", "r3", "r1",
             "window.__funnel", "tidehr_filters_v1", "snapshot()", "零外部网络请求", "判分唯一依据"]
    c.append(Check("task/docs/FUNNEL_SPEC.md: 聚合/格式/交互/确定性/接口规格齐全", all(k in spec for k in skeys),
                   "missing: " + ", ".join(k for k in skeys if k not in spec)))
    c.append(Check("task/docs/baseline.md + repro.md", exists("task/docs/baseline.md") and exists("task/docs/repro.md")))
    data = load_json("task/data/funnel-data.json") or {}
    recs = data.get("records") or []
    ok_data = (data.get("seed") == 11122 and data.get("count") == 4000 and data.get("stages") == STAGES
               and data.get("departments") == DEPTS and data.get("channels") == CHANNELS and len(recs) == 4000)
    if ok_data:
        allowed_keys = {"id", "dept", "channel", "month", "stage", "rejected"}
        for i, r in enumerate(recs):
            if (set(r.keys()) != allowed_keys or r["id"] != "C-%06d" % (i + 1) or r["dept"] not in DEPTS
                    or r["channel"] not in CHANNELS or not (1 <= r["month"] <= 12) or not (0 <= r["stage"] <= 5)
                    or not isinstance(r["rejected"], bool) or (r["stage"] == 5 and r["rejected"])):
                ok_data = False
                break
    c.append(Check("task/data/funnel-data.json: 种子 11122 / 4000 条 / ID 连续 / 字段与取值合法（无 PII 字段）", ok_data,
                   "records=%d" % len(recs)))
    mirror_ok = False
    js = read_text("solution/reference/js/data.js")
    marker = "window.__FUNNEL_DATA__ = "
    try:
        if marker in js:
            payload = js.split(marker, 1)[1].strip()
            if payload.endswith(";"):
                payload = payload[:-1]
            mirror_ok = json.loads(payload) == data and len(recs) == 4000
    except Exception:
        mirror_ok = False
    c.append(Check("js/data.js 与 task/data/funnel-data.json 为同一 JSON 对象（gen_assets.py 生成）", mirror_ok))
    miss_st = [f for f in STARTER_FILES if not exists(f) or (ROOT / f).stat().st_size < 150]
    c.append(Check("task/starter 起始骨架存在（>150 B 占位页）", not miss_st, "missing: " + ", ".join(miss_st)))
    gen = read_text("tools/gen_assets.py")
    c.append(Check("tools/gen_assets.py: 固定种子 11122 + mulberry32 + --check 逐字节校验",
                   all(k in gen for k in ["11122", "mulberry32", "--check", "funnel-data.json", "data.js"])))
    return c


# ------------------------------------------------------------------ part 2
def check_solution():
    c = []
    miss = [f for f in REF_FILES if not exists("solution/reference/" + f)]
    c.append(Check("solution/reference: 9 个参考成品文件齐全", not miss, "missing: " + ", ".join(miss)))
    html = read_text("solution/reference/index.html")
    need = ['id="kpi-applied-v"', 'id="kpi-hired-v"', 'id="kpi-overall-v"', 'id="kpi-active-v"',
            'id="channel-select"', 'id="month-from"', 'id="month-to"', 'id="funnel-svg"', 'id="trend-svg"',
            'id="channel-svg"', 'id="detail-table"', 'id="detail-tbody"', 'id="tooltip"', 'id="page-title"',
            'js/data.js', 'js/engine.js', 'js/render.js', 'js/input.js', 'js/main.js']
    c.append(Check("index.html: KPI/筛选/漏斗/趋势/渠道/明细/tooltip DOM 契约 + 脚本引入", all(k in html for k in need),
                   "missing: " + ", ".join(k for k in need if k not in html)))
    eng = read_text("solution/reference/js/engine.js")
    ekeys = ["mulberry32", "0x6D2B79F5", "Engine.prototype.reset", "Engine.prototype.setFilters",
             "Engine.prototype.step", "Engine.prototype.snapshot", "computeSnapshot", "r3", "convText", "sanitize"]
    mainj = read_text("solution/reference/js/main.js")
    mkeys = ["window.__funnel", "reset:", "setFilters:", "step:", "snapshot:"]
    c.append(Check("js/engine.js: PRNG + Engine API + computeSnapshot/r3/convText/sanitize；js/main.js 暴露 __funnel",
                   all(k in eng for k in ekeys) and all(k in mainj for k in mkeys),
                   "missing: " + ", ".join([k for k in ekeys if k not in eng] + [k for k in mkeys if k not in mainj])))
    inp = read_text("solution/reference/js/input.js")
    ikeys = ["tidehr_filters_v1", "localStorage", "applyPartial", "Escape", "keydown", "closest(\".funnel-bar\")"]
    c.append(Check("js/input.js: localStorage 持久化 tidehr_filters_v1 + 下钻 + 键盘 + 排序事件",
                   all(k in inp for k in ikeys), "missing: " + ", ".join(k for k in ikeys if k not in inp)))
    nondet = []
    for rel in ["js/engine.js", "js/render.js", "js/input.js", "js/main.js"]:
        code = strip_js_comments(read_text("solution/reference/" + rel))
        for tok in FORBIDDEN_TOKENS:
            if tok in code:
                nondet.append(rel + ":" + tok)
    c.append(Check("参考成品 4 个逻辑 JS 无 Math.random/Date.now/new Date/performance.now/crypto 随机（去注释后扫描）",
                   not nondet, "found: " + ", ".join(nondet)))
    ext = []
    for rel in ["index.html", "css/style.css", "js/engine.js", "js/render.js", "js/input.js", "js/main.js"]:
        s = read_text("solution/reference/" + rel).replace("http://www.w3.org/2000/svg", "")
        for bad in ("http://", "https://", "//cdn", "@import url"):
            if bad in s:
                ext.append(rel + ":" + bad)
    c.append(Check("参考成品零外部链接/网络请求（离线可运行；SVG 命名空间除外）", not ext, "found: " + ", ".join(ext)))
    patch = ROOT / "solution" / "reference-solution.patch"
    ptxt = patch.read_text(encoding="utf-8", errors="replace") if patch.is_file() else ""
    ok_patch = patch.is_file() and patch.stat().st_size > 2000 and "diff --git" in ptxt and all(
        ("b/" + f) in ptxt for f in ["index.html", "js/engine.js", "js/data.js", "tests/engine.test.js"])
    c.append(Check("solution/reference-solution.patch: starter → reference 统一 diff 存在且覆盖 9 文件",
                   ok_patch, "bytes=%d" % (patch.stat().st_size if patch.is_file() else 0)))
    c.append(Check("solution/DESIGN.md + BENCHMARKS.md", exists("solution/DESIGN.md") and exists("solution/BENCHMARKS.md")))
    return c


# ------------------------------------------------------------------ part 3
def check_verification():
    c = []
    rub = load_json("rubric.json") or {}
    items = rub.get("items") or []
    ids = [i.get("id") for i in items]
    c.append(Check("rubric.md + rubric.json: 60 条是/否条目（V14/F12/Q28/S6）",
                   ids == RUBRIC_IDS and "60" in read_text("rubric.md") and exists("rubric.md"),
                   "ids=%d" % len(ids)))
    files = ["verifier/oracle.py", "verifier/run_verifier.py", "verifier/check_discrimination.py", "verifier/goldens.json",
             "verifier/report.json", "verifier/starter-report.json", "verifier/discrimination-report.json",
             "verifier/mutation-report.json"]
    miss = [f for f in files if not exists(f)]
    c.append(Check("verifier 文件齐全（oracle/run_verifier/check_discrimination/goldens + 4 份报告）", not miss,
                   "missing: " + ", ".join(miss)))
    gold = load_json("verifier/goldens.json") or {}
    gchecks = gold.get("checks", [])
    gids = [x.get("id") for x in gchecks]
    c.append(Check("verifier/goldens.json: 16 个 Q 场景（Q01–Q16）含 oracle 期望快照",
                   gold.get("format") == "tidehr-goldens-v1" and gids == ["Q%02d" % i for i in range(1, 17)]
                   and all(x.get("expected") is not None and x.get("action") is not None for x in gchecks),
                   "count=%d" % len(gids)))
    ora = read_text("verifier/oracle.py")
    c.append(Check("verifier/oracle.py: 独立 Python oracle（不引用参考 JS、无 subprocess、纯标准库、含 Oracle/r3/conv_text/build_goldens）",
                   all(k in ora for k in ["class Oracle", "def r3", "def conv_text", "def build_goldens", "FUNNEL_SPEC.md"])
                   and "subprocess" not in ora and "engine.js" not in ora and "require(" not in ora))
    var_missing = [v for v in VARIANTS if not exists("verifier/variants/%s/variant.json" % v)]
    c.append(Check("verifier/variants: ALT + S1–S9 共 10 个变体配置", not var_missing,
                   "missing: " + ", ".join(var_missing)))
    c.append(Check("verifier/variants/ALT/engine_alt.js 存在（第二套正确实现，>4000 B）",
                   exists("verifier/variants/ALT/engine_alt.js") and (ROOT / "verifier/variants/ALT/engine_alt.js").stat().st_size > 4000))
    rep = load_json("verifier/report.json") or {}
    s = rep.get("summary") or {}
    rids = [x.get("id") for x in rep.get("checks", [])]
    c.append(Check("verifier/report.json: reference 60/60 PASS（60 个 check id 齐全）",
                   s.get("overall") == "PASS" and s.get("passed") == 60 and s.get("total") == 60
                   and sorted(rids) == sorted(RUBRIC_IDS), json.dumps(s.get("groups"), ensure_ascii=False)))
    st = load_json("verifier/starter-report.json") or {}
    ss = st.get("summary") or {}
    c.append(Check("verifier/starter-report.json: 空提交骨架 FAIL 且通过 ≤ 8/60",
                   ss.get("overall") == "FAIL" and isinstance(ss.get("passed"), int) and ss.get("passed") <= 8,
                   "passed=%s/60" % ss.get("passed")))
    disc = load_json("verifier/discrimination-report.json") or {}
    vs = {v.get("id"): v for v in disc.get("variants", [])}
    ok_disc = (disc.get("ok") is True and len(vs) == 10 and vs.get("ALT", {}).get("actual_overall") == "PASS"
               and vs.get("ALT", {}).get("passed") == 60)
    bad_s = [vid for vid in VARIANTS[1:] if vs.get(vid, {}).get("actual_overall") != "FAIL"
             or vs.get(vid, {}).get("missed_must_fail") or vs.get(vid, {}).get("ok") is not True]
    c.append(Check("verifier/discrimination-report.json: ALT 60/60 PASS；S1–S9 全部 FAIL 且命中 must_fail",
                   ok_disc and not bad_s, "bad: " + ", ".join(bad_s)))
    mut = load_json("verifier/mutation-report.json") or {}
    ms = mut.get("summary") or {}
    muts = mut.get("mutants", [])
    ok_mut = (mut.get("ok") is True and ms.get("mutants", 0) >= 12 and ms.get("killed") == ms.get("mutants")
              and ms.get("survived") == 0 and all(m.get("killed") and not m.get("missed_expected_fail") for m in muts))
    c.append(Check("verifier/mutation-report.json: ≥12 个变异体全部 KILLED（含 oracle/goldens 元变异）",
                   ok_mut, "mutants=%s killed=%s" % (ms.get("mutants"), ms.get("killed"))))
    ev_missing = [f for f in EVIDENCE_REQUIRED if not exists("verifier/evidence/" + f)
                  or (ROOT / "verifier/evidence" / f).stat().st_size < 4000]
    c.append(Check("verifier/evidence: 2 张真实截图（v05-kpi-1440 / v11-narrow-800，>4 KB）", not ev_missing,
                   "missing: " + ", ".join(ev_missing)))
    return c


# ------------------------------------------------------------------ part 4
def check_provenance():
    c = []
    rd = read_text("README.md")
    c.append(Check("README.md 存在且描述包结构/验证/实测数字（>1500 字）",
                   len(rd) > 1500 and all(k in rd for k in ["四部分", "check_package", "60/60", "招聘漏斗"])))
    lic = read_text("LICENSE")
    c.append(Check("LICENSE: MIT + 中文/英文 AI 训练/评测/改写授权",
                   all(k in lic for k in ["MIT License", "AI 训练", "改写",
                                          "training, fine-tuning, evaluating or benchmarking", "redistributing"])))
    uni = read_text("UNIQUENESS.md")
    c.append(Check("SOURCES.md / THIRD-PARTY.md / UNIQUENESS.md（11122 / 招聘漏斗 / #02310）",
                   all(exists(f) for f in ["SOURCES.md", "THIRD-PARTY.md", "UNIQUENESS.md"])
                   and all(k in uni for k in ["11122", "招聘漏斗", "#02310"])))
    c.append(Check("tools/: gen_assets.py + check_package.py + make_manifest.py + mutate_tests.py",
                   all(exists("tools/" + f) for f in ["gen_assets.py", "check_package.py", "make_manifest.py", "mutate_tests.py"])))
    miss = [f for f in LOGS_REQUIRED if not exists("logs/" + f) or (ROOT / "logs" / f).stat().st_size < 20]
    c.append(Check("logs/: 9 份原始输出（verifier×2、discrimination、mutation、node-test、clean-repro、check_package、gen-assets-check、crosscheck）",
                   not miss, "missing: " + ", ".join(miss)))
    base = read_text("task/docs/baseline.md")
    repro = read_text("task/docs/repro.md")
    ver = read_text("verifier/run_verifier.py")
    c.append(Check("repro/verifier 如实记录环境（Windows/Node v22.23.2/Chrome/Playwright；无 Docker 未执行声明）",
                   "Node v22.23.2" in base and "Playwright" in repro and "Chrome" in repro
                   and "Playwright" in ver and "Chrome" in ver and "Docker" in repro and "未在本机执行" in repro))
    audit_ok = (exists("audit/ANTI_CHEAT.md") and len(read_text("audit/ANTI_CHEAT.md")) > 500
                and exists("trial/TRIAL.md") and exists("trial/trial.json")
                and exists("records/timeline.json") and exists("records/timestamps.md")
                and exists("records/tokens.json") and exists("records/tokens.md"))
    c.append(Check("audit/ANTI_CHEAT.md + trial/（TRIAL.md, trial.json）+ records/（timeline/timestamps/tokens）",
                   audit_ok))
    # no absolute Windows user paths in shipped text files (logs are allowed to contain historical paths)
    bad_paths = []
    for rel in package_files():
        r = rel.as_posix()
        if r.startswith("logs/") or r in ("package-report.json", "tools/check_package.py"):
            continue
        if rel.suffix.lower() in {".md", ".json", ".py", ".sh", ".html", ".css", ".js", ".toml", ".txt", ".yml", ".yaml"}:
            if "C:\\Users" in read_text(r) or "C:/Users" in read_text(r):
                bad_paths.append(r)
    harbor_ok = (exists("environment/Dockerfile") and exists("solution/solve.sh") and exists("tests/test.sh") and not bad_paths)
    c.append(Check("environment/Dockerfile + solution/solve.sh + tests/test.sh；包内非日志文本不含 C:\\Users 绝对路径",
                   harbor_ok, "bad_paths: " + ", ".join(bad_paths[:6])))
    return c


def verify_manifest():
    mp = ROOT / MANIFEST_NAME
    if not mp.is_file():
        return None
    entries = {}
    for line in mp.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            return {"ok": False, "text": "manifest: malformed line: %s" % line[:80]}
        entries[parts[1]] = parts[0]
    files = [r.as_posix() for r in package_files()]
    missing = sorted(set(entries) - set(files))
    extra = sorted(set(files) - set(entries))
    mismatched = []
    for rel in sorted(set(entries) & set(files)):
        if sha256_file(ROOT / rel) != entries[rel]:
            mismatched.append(rel)
    ok = not missing and not extra and not mismatched
    text = "manifest: %s (%d files, %d missing, %d extra, %d mismatched)" % (
        "ok" if ok else "MISMATCH", len(entries), len(missing), len(extra), len(mismatched))
    return {"ok": ok, "text": text, "files": len(entries), "missing": missing[:5], "extra": extra[:5], "mismatched": mismatched[:5]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

    parts = [("1. task", check_task()), ("2. solution", check_solution()),
             ("3. verification", check_verification()), ("4. provenance", check_provenance())]
    all_checks = []
    present = 0
    for name, checks in parts:
        goods = sum(1 for c in checks if c.ok)
        if goods == len(checks) and checks:
            present += 1
        print("[%s] %d/%d checks passed" % (name, goods, len(checks)))
        for c in checks:
            all_checks.append({"part": name, "item": c.item, "ok": c.ok, "detail": c.detail if not c.ok else ""})
            if not c.ok:
                print("  FAIL:", c.item, ("| " + c.detail) if c.detail else "")
    print("%d/%d parts present" % (present, len(parts)))
    man = verify_manifest()
    if man is not None:
        print(man["text"])
    total = len(all_checks)
    passed = sum(1 for c in all_checks if c["ok"])
    ok = present == len(parts) and (man is None or man["ok"])
    if not args.no_write:
        report = {
            "format": "tidehr-package-report-v1",
            "package": "11122 TideHR 招聘漏斗数据看板 · B1 Visual Coding 数据看板 · 招聘漏斗 · 专家（#02310）",
            "summary": {"parts_present": "%d/%d" % (present, len(parts)), "checks_total": total,
                        "checks_passed": passed, "ok": ok},
            "parts": [{"part": name, "checks": len(checks), "passed": sum(1 for c in checks if c.ok)}
                      for name, checks in parts],
            "checks": all_checks,
        }
        (ROOT / REPORT_NAME).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
