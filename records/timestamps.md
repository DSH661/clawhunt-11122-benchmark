# 时间戳记录（timestamps）— #11122 / 题号 #02310

> 时间为本机 UTC（`generated_at_utc` / 日志文件 mtime）。构建期无独立 LLM 试做，故无模型 token 计时。

| 阶段 | 开始（UTC） | 完成（UTC） | 耗时 | 说明 |
|---|---|---|---|---|
| 前序构建（上一任 worker） | 2027-01-01T06:50Z（记录） | 2027-01-01T14:39Z | — | 参考成品、FUNNEL_SPEC、oracle、run_verifier、goldens、evidence 骨架；因配额中断 |
| 接手续建（W4-11122-b） | 2027-01-01T15:00Z（约） | 进行中 | — | 确认 reference 60/60；修复 Q24 空数组空过与 S03 `.work` 跳过两个 verifier 缺陷 |
| 参考成品判分（重跑） | — | 2027-01-01T16:05:27Z | 7.4 s | `verifier/report.json` 60/60 PASS |
| 起始骨架判分（后台） | 约 16:02Z | 2027-01-01T16:07:15Z | 304.7 s | `verifier/starter-report.json` 5/60 FAIL（仅 V05,V10,V13,S02,S03） |
| 判别套件（10 变体） | 约 16:05:20Z | 2027-01-01T16:06:39Z | 72.2 s | `verifier/discrimination-report.json` ALL OK（ALT 60/60；S1–S9 FAIL） |
| 变异测试（14 变异体） | 约 16:07:05Z | 2027-01-01T16:08:52Z | 103.0 s | `verifier/mutation-report.json` 14/14 KILLED |
| Node 自测 / gen_assets 校验 / 交叉校验 | — | 2027-01-01T16:09:00–21Z | < 1 s each | `logs/node-test.log`（22 断言全过）、`logs/gen-assets-check.log`、`logs/crosscheck.log`（20 场景 0 diff） |
| 文档 / rubric / 打包冻结 | 约 16:09Z | 见 `package-report.json` 生成时间 | — | rubric 60 条、README/SOURCES/LICENSE/UNIQUENESS、audit、trial、MANIFEST |

## 备注

- `generated_at_utc` 字段来自 `verifier/report.json` 与 `verifier/starter-report.json` 原文；
- 其余阶段时间取日志文件 UTC mtime 或记录时间（约数已标注“约”）。
