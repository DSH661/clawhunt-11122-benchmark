# SOURCES.md — 来源与授权说明

> 题包 #11122「TideHR 招聘漏斗数据看板」的每一项素材与代码均为**原创或固定种子合成**，
> 授权覆盖 AI 模型训练与评测并允许改写加工（见 `LICENSE`）。

## 1. 逐项来源

| 内容 | 路径 | 来源 | 授权 |
|---|---|---|---|
| 三轮原始需求（委托口吻） | `task/TASK.md` | 本 agent 原创撰写（委托方「TideHR」为虚构合成，非真实公司） | MIT + AI 训练/评测/改写授权 |
| 聚合口径 / 展示 / 交互 / 接口规格 | `task/docs/FUNNEL_SPEC.md` | 原创 v1.0（由 `verifier/oracle.py` 与 `solution/reference/js/engine.js` 两套独立实现交叉校验） | 同上 |
| 合成招聘数据 `funnel-data.json` | `task/data/funnel-data.json` | 由 `tools/gen_assets.py` 以 `mulberry32(11122)` 程序化生成：4000 条记录，字段 dept/channel/month/stage/rejected；无 PII、无真实业务数据 | 同上 |
| 参考成品代码（HTML/CSS/JS，9 文件） | `solution/reference/` | 本 agent 原创；`js/data.js` 由 `tools/gen_assets.py` 生成，与 `task/data/funnel-data.json` 同 JSON 文本；无第三方代码、无 npm 依赖、无外部素材 | MIT + AI 训练/评测/改写授权 |
| 起始骨架 | `task/starter/index.html` | 本 agent 原创占位页（空提交基线 5/60） | 同上 |
| 参考成品补丁 | `solution/reference-solution.patch` | git 统一 diff（starter → reference），在 starter 副本上 `git apply` 实测可打且 9 文件逐字节一致 | 同上 |
| 独立判分器 oracle（Python） | `verifier/oracle.py` | 本 agent 原创（按 FUNNEL_SPEC 独立重写，纯标准库，不共享参考 JS 代码） | MIT |
| 浏览器判分器 / 判别套件 / 变体 / 变异 | `verifier/run_verifier.py`、`check_discrimination.py`、`variants/*`、`tools/mutate_tests.py` | 本 agent 原创；变体为对参考实现的定点修改/重写（ALT 为闭包状态对象式第二套正确实现） | MIT |
| 判分器依赖（不随包分发） | Playwright 1.66.1（驱动系统 Chrome）、Pillow 13.0.0 | 仅判分环境使用，不进入交付站点 | Apache-2.0 / HPND |
| 日志与报告 | `logs/*`、`verifier/*.json`、`verifier/evidence/*` | 本机真实运行的原始输出 | MIT |

## 2. 合成数据声明

- `task/data/funnel-data.json` 为程序生成的合成数据：唯一随机源 `mulberry32(11122)`；记录 ID `C-000001..C-004000` 连续无缺口；
  部门/渠道/阶段枚举固定；`stage=5` 时 `rejected` 恒为 false；不含姓名、邮箱、电话、公司、证件号等任何 PII。
- `tools/gen_assets.py --check` 可在任意机器重新生成并与磁盘文件逐字节比对（固定种子、固定 JSON 分隔符、无时间戳）。
- 参考成品、起始骨架、规格、判分器均为本次订单从零原创，不引用、不复用其他订单的题面、数据或代码。

## 3. 可复现性

- `python tools/gen_assets.py --check` → `funnel-data.json`（4000 records，363,766 B）与 `js/data.js` 同步 OK。
- `solution/reference/js/engine.js` 与 `verifier/oracle.py` 在 16 个 goldens 场景 + 12 个附加 Q 检查 + 20 个交叉场景上零容差一致
  （`logs/crosscheck.log`、`verifier/goldens.json`）。
- 全部实测数字来自 `logs/` 与 `verifier/*.json`（原始输出，非「预期输出」）。

## 4. 授权覆盖

`LICENSE`（MIT + 中英双语声明）明确允许：用于训练、微调、评测、基准测试任何 AI 模型；复制、修改、改编、翻译、
重写与再分发（含商业用途），只需保留版权与许可声明。无任何限制性第三方条款。
