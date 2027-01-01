# -*- coding: utf-8 -*-
"""Independent Python oracle for #11122「TideHR 招聘漏斗数据看板」.

Implements FUNNEL_SPEC.md v1.0 from scratch (no code shared with the JS reference):
  - loads task/data/funnel-data.json
  - deterministic aggregation: filtering, stage counts, conversion rates (r3),
    KPIs, monthly trends, channel comparison, drill-down table with sorting
  - builds the goldens scenarios used by verifier/run_verifier.py (Q01-Q16)

Pure standard library. Deterministic: no wall clock, no random module usage in aggregation.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DATA_PATH = PKG / "task" / "data" / "funnel-data.json"

STAGES = ["投递", "简历筛选", "一面", "二面", "Offer", "入职"]
DEPTS = ["研发", "产品", "设计", "市场", "职能"]
CHANNELS = ["官网", "内推", "猎头", "校园", "招聘平台"]
CHANNEL_KEYS = ["official", "referral", "headhunter", "campus", "jobboard"]
CHANNEL_KEY = {k: n for k, n in zip(CHANNEL_KEYS, CHANNELS)}
CHANNEL_NAME = {n: k for k, n in zip(CHANNEL_KEYS, CHANNELS)}
SORT_KEYS = ("id", "month", "stage")
DEFAULT_FILTERS = {
    "departments": list(DEPTS),
    "channel": "all",
    "months": [1, 12],
    "selectedStage": None,
    "sort": {"key": "id", "dir": "asc"},
}


def r3(v):
    """Round to 3 decimals via floor(x*1000+0.5)/1000 (matches JS reference)."""
    return math.floor(v * 1000.0 + 0.5) / 1000.0


def to_fixed_js(v, digits=1):
    """Exact replication of Number.prototype.toFixed(digits) for non-negative v.

    JS rounds the EXACT binary value half-away-from-zero at the digits+1'th decimal.
    Python's "%.1f" uses banker's rounding on the binary value -> different results
    (e.g. 31.255 -> JS "31.3", Python "31.2"). We use the exact decimal expansion
    of the double with ROUND_HALF_UP to match JS.
    """
    from decimal import Decimal, ROUND_HALF_UP
    q = Decimal(1).scaleb(-digits)
    return str(Decimal(float(v)).quantize(q, rounding=ROUND_HALF_UP))


def conv_text(conv):
    """r1 display string (JS toFixed semantics); None -> em dash."""
    if conv is None:
        return "—"
    return to_fixed_js(r3(conv), 1) + "%"


def clamp_month(m):
    if m is None:
        return m
    m = int(m)
    return max(1, min(12, m))


def sanitize_filters(f):
    """Apply the same input sanitisation rules as the JS reference (spec §6)."""
    out = {
        "departments": [d for d in DEPTS if d in (f.get("departments") or [])],
        "channel": f.get("channel") if f.get("channel") in CHANNEL_KEYS else "all",
        "months": [clamp_month((f.get("months") or [1, 12])[0]), clamp_month((f.get("months") or [1, 12])[1])],
        "selectedStage": f.get("selectedStage") if f.get("selectedStage") in (0, 1, 2, 3, 4, 5) else None,
        "sort": {"key": f.get("sort", {}).get("key") if f.get("sort", {}).get("key") in SORT_KEYS else "id",
                 "dir": f.get("sort", {}).get("dir") if f.get("sort", {}).get("dir") in ("asc", "desc") else "asc"},
    }
    if out["months"][0] > out["months"][1]:
        out["months"] = [out["months"][1], out["months"][0]]
    return out


class Oracle:
    def __init__(self, data_path=DATA_PATH):
        doc = json.loads(data_path.read_text(encoding="utf-8"))
        self.records = doc["records"]
        self._by = {}
        for r in self.records:
            self._by[r["id"]] = r

    # ---------------------------------------------------------------- filtering
    def applied(self, filters):
        depts = set(filters["departments"])
        ch = filters["channel"]
        m0, m1 = filters["months"]
        return [r for r in self.records
                if r["dept"] in depts and (ch == "all" or CHANNEL_KEY[ch] == r["channel"])
                and m0 <= r["month"] <= m1]

    # ---------------------------------------------------------------- aggregation
    def stage_counts(self, applied):
        return [sum(1 for r in applied if r["stage"] >= i) for i in range(6)]

    def stage_convs(self, counts):
        out = []
        for i in range(6):
            if i == 5:
                out.append(None)
            else:
                out.append(r3(counts[i + 1] / counts[i] * 100.0) if counts[i] else None)
        return out

    def kpis(self, applied):
        hired = sum(1 for r in applied if r["stage"] == 5)
        active = sum(1 for r in applied if not r["rejected"] and r["stage"] < 5)
        overall = r3(hired / len(applied) * 100.0) if applied else None
        return {
            "applied": len(applied),
            "hired": hired,
            "overallConv": overall,
            "active": active,
        }

    def trends(self, applied):
        out = []
        for m in range(1, 13):
            row = [r for r in applied if r["month"] == m]
            hired = sum(1 for r in row if r["stage"] == 5)
            conv = r3(hired / len(row) * 100.0) if row else None
            out.append({"month": m, "applied": len(row), "conv": conv})
        return out

    def channels(self, base_applied):
        """Channel comparison is always over the department+month filtered set (spec §2.6)."""
        out = []
        for name in CHANNELS:
            row = [r for r in base_applied if r["channel"] == name]
            hired = sum(1 for r in row if r["stage"] == 5)
            conv = r3(hired / len(row) * 100.0) if row else None
            out.append({"name": name, "applied": len(row), "hired": hired, "conv": conv})
        return out

    def table(self, applied, selected_stage, sort_key, sort_dir):
        stage = selected_stage if selected_stage is not None else 0
        rows = [r for r in applied if r["stage"] >= stage]
        # stable two-pass: ids ascending first, then the sort key; ties keep id ascending
        rows = sorted(rows, key=lambda r: r["id"])
        if sort_key != "id":
            rows = sorted(rows, key=lambda r: r[sort_key], reverse=(sort_dir == "desc"))
        else:
            rows = sorted(rows, key=lambda r: r["id"], reverse=(sort_dir == "desc"))
        out = []
        for r in rows[:50]:
            if r["stage"] == 5:
                result = "已入职"
            elif r["rejected"]:
                result = "已淘汰"
            else:
                result = "进行中"
            out.append({
                "id": r["id"], "dept": r["dept"], "channel": r["channel"],
                "month": r["month"], "stage": r["stage"], "rejected": r["rejected"],
                "result": result,
            })
        return {"stage": stage, "total": len(rows), "rows": out}

    def snapshot(self, filters, tick=0):
        f = sanitize_filters(filters)
        applied = self.applied(f)
        counts = self.stage_counts(applied)
        convs = self.stage_convs(counts)
        # channel comparison uses the department+month set (channel filter ignored)
        base = self.applied({**f, "channel": "all"})
        kpis = self.kpis(applied)
        return {
            "filters": {
                "departments": f["departments"],
                "channel": f["channel"],
                "months": f["months"],
                "selectedStage": f["selectedStage"],
                "sort": f["sort"],
            },
            "kpis": kpis,
            "stages": [{"name": STAGES[i], "count": counts[i], "conv": convs[i],
                        "convText": conv_text(convs[i])} for i in range(6)],
            "trends": self.trends(applied),
            "channels": self.channels(base),
            "table": self.table(applied, f["selectedStage"], f["sort"]["key"], f["sort"]["dir"]),
            "tick": tick,
        }


ORACLE = Oracle(DATA_PATH)


def build_goldens():
    """Generate the 16 goldens scenarios (Q01-Q16)."""
    scenarios = [
        ("Q01", "reset 默认状态（全部门/全渠道/1-12月/无下钻）", {"reset": True}, 0),
        ("Q02", "只看「研发」部门", {"f": {"departments": ["研发"]}}, 0),
        ("Q03", "「研发」+「产品」", {"f": {"departments": ["研发", "产品"]}}, 0),
        ("Q04", "渠道=内推（referral）", {"f": {"channel": "referral"}}, 0),
        ("Q05", "月份 3..6", {"f": {"months": [3, 6]}}, 0),
        ("Q06", "渠道=校园 + 月份 9..10（秋招）", {"f": {"channel": "campus", "months": [9, 10]}}, 0),
        ("Q07", "单月 7", {"f": {"months": [7, 7]}}, 0),
        ("Q08", "空态：部门=[] ", {"f": {"departments": []}}, 0),
        ("Q09", "下钻「一面」（stage=2）", {"f": {"selectedStage": 2}}, 0),
        ("Q10", "下钻「入职」（stage=5）", {"f": {"selectedStage": 5}}, 0),
        ("Q11", "reset 幂等（与 Q01 相同）", {"reset": True}, 0),
        ("Q12", "组合：研发+市场、招聘平台、4..9 月", {"f": {"departments": ["研发", "市场"], "channel": "jobboard", "months": [4, 9]}}, 0),
        ("Q13", "渠道对比全量（部门=产品）", {"f": {"departments": ["产品"]}}, 0),
        ("Q14", "趋势 12 个月（默认）", {"f": {}}, 0),
        ("Q15", "tick 步进：step(7) 后 snapshot", {"step": 7}, 7),
        ("Q16", "非法筛选防御：未知渠道/越界月份/非法阶段", {"f": {"channel": "nonsense", "months": [0, 99], "selectedStage": 42}}, 0),
    ]
    checks = []
    for cid, title, action, tick in scenarios:
        if action.get("reset"):
            f = dict(DEFAULT_FILTERS)
        else:
            f = {**DEFAULT_FILTERS, **action.get("f", {})}
            f["sort"] = dict(DEFAULT_FILTERS["sort"])
        expected = ORACLE.snapshot(f, tick=tick)
        checks.append({
            "id": cid,
            "title": title,
            "action": action,
            "tick": tick,
            "filters": f,
            "expected": expected,
        })
    return {
        "format": "tidehr-goldens-v1",
        "task": "11122 TideHR 招聘漏斗数据看板",
        "generator": "verifier/oracle.py (independent Python implementation of FUNNEL_SPEC.md v1.0)",
        "note": "All numbers r3-rounded; comparison is exact (zero tolerance). tick from step() only.",
        "count": len(checks),
        "checks": checks,
    }


if __name__ == "__main__":
    g = build_goldens()
    out = PKG / "verifier" / "goldens.json"
    out.write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote verifier/goldens.json (%d scenarios, %d bytes)" % (g["count"], out.stat().st_size))
    s = ORACLE.snapshot(dict(DEFAULT_FILTERS))
    print("default: applied=%d hired=%d overallConv=%s active=%d" % (
        s["kpis"]["applied"], s["kpis"]["hired"], s["kpis"]["overallConv"], s["kpis"]["active"]))
    print("stages:", [(x["name"], x["count"], x["convText"]) for x in s["stages"]])
