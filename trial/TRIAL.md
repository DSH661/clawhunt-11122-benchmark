# TRIAL.md — 试做记录（#11122 TideHR 招聘漏斗数据看板）

> 机器可读：`trial/trial.json`；原始判分输出：`logs/verifier-starter.log`、`logs/verifier-reference.log`、`verifier/starter-report.json`、`verifier/report.json`。

## 1. 试做结论速览（全部实测，非估算）

| 试做对象 | 说明 | 官方 verifier 结果 | 耗时 |
|---|---|---|---|
| 空提交（empty） | `task/starter/index.html` 占位骨架（无 JS、无 `window.__funnel`） | **5/60 FAIL**（仅 V05、V10、V13、S02、S03 通过） | 全量约 5 分钟（缺失 DOM 元素触发 Playwright 等待超时） |
| 部分实现（partial） | 判别变体 S1（忽略部门筛选）作为“做了但偷懒”的代表 | **53/60 FAIL**（命中 Q02/Q03/Q08/Q12/Q28/F01） | 约 7.2 s |
| 完整参考（full） | `solution/reference/` 参考成品 | **60/60 PASS**（Q 28/28、V 14/14、F 12/12、S 6/6） | 约 7.4 s |

## 2. 独立 LLM 模型试做（如实披露）

- 本 v1 题包**未执行**独立 LLM 模型会话试做（没有隔离沙箱内的模型 transcript 产物）；
  上表空提交/部分实现/完整参考三项均为真实脚本化实测。
- 参考成品与起始骨架、判分器、判别套件（ALT + S1–S9）、变异测试（14 变异体）已构成完整的难度与区分度证据：
  ALT 60/60 PASS，9 个偷懒变体全部 FAIL 且命中 must_fail，14/14 变异体 KILLED。
- 如买家在复核中要求真实模型试做，可在 rework 阶段补充：隔离沙箱（仅含 `task/TASK.md`、`task/docs/FUNNEL_SPEC.md`、`task/data/funnel-data.json`、
  `task/starter/` 副本），新开独立会话完成实现，模型离场后用官方 `verifier/run_verifier.py` 判分并保留 transcript 与反作弊扫描。
