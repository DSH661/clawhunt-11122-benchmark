# baseline.md — 基线与真实实测数字（#11122 TideHR 招聘漏斗数据看板）

环境（本机实测）：Windows 11 x64 · Python 3.12.10（venv312：Playwright 1.66.1、Pillow 13.0.0）·
Node v22.23.2 · 系统 Google Chrome 159.0.8154.113（Playwright `executable_path` 无头驱动）·
无 Docker / make（本静态站题包不需要）。所有数字均来自 `logs/` 原始输出与 `verifier/*.json`。

## 1. 数据集基线（`task/data/funnel-data.json`，种子 11122）

| 指标 | 值 |
|---|---|
| 记录数 | 4000（`C-000001..C-004000`，无缺口） |
| 入职（stage=5） | 201 |
| 已淘汰（rejected=true） | 3195 |
| 活跃（stage<5 且 rejected=false） | 604 |
| 部门分布 | 研发 1189 / 产品 717 / 设计 573 / 市场 633 / 职能 888 |
| 渠道分布 | 官网 1193 / 内推 621 / 猎头 375 / 校园 791 / 招聘平台 1020 |
| 文件大小 | `funnel-data.json` 363,766 B；`js/data.js`（同 JSON 注入版）与之一致（`tools/gen_assets.py --check` OK） |

默认全量快照（`filters` = 全部门 / 全渠道 / 1–12 月 / 无下钻 / id asc，`tick=0`）：

| 字段 | 值 |
|---|---|
| KPI | applied **4000** · hired **201** · overallConv **5.025**（展示 5.0%） · active **604** |
| 阶段（人数 / conv / convText） | 投递 4000 / 71.75 / 71.8%；简历筛选 2870 / 54.669 / 54.7%；一面 1569 / 46.272 / 46.3%；二面 726 / 34.435 / 34.4%；Offer 250 / 80.4 / 80.4%；入职 201 / null / — |
| 渠道（applied / hired / conv） | 官网 1193/67/5.616 · 内推 621/26/4.187 · 猎头 375/18/4.8 · 校园 791/39/4.93 · 招聘平台 1020/51/5.0 |
| 月度投递（1..12 月） | 190, 294, 336, 397, 503, 464, 501, 363, 346, 250, 188, 168（合计 4000） |
| 明细表 | total 4000，rows 50（前 50 行） |

## 2. 判分基线（真实运行）

| 对象 | 命令 | 结果 |
|---|---|---|
| 参考成品 `solution/reference/` | `python verifier/run_verifier.py --target solution/reference --out verifier/report.json` | **60/60 PASS**（Q 28/28、V 14/14、F 12/12、S 6/6；约 7.4 s） |
| 起始骨架 `task/starter/`（空提交） | `python verifier/run_verifier.py --target task/starter --out verifier/starter-report.json --evidence verifier/.work/starter-evidence` | **5/60 FAIL**（仅 V05、V10、V13、S02、S03 通过；Q 0/28、V 3/14、F 0/12、S 2/6） |
| 判别套件（10 变体） | `python verifier/check_discrimination.py` | **ALL OK**（ALT 60/60 PASS；S1–S9 全部 FAIL 且命中 must_fail；72.2 s） |
| 变异测试（14 变异体） | `python tools/mutate_tests.py` | **14/14 killed**（12 个参考实现故障 + 2 个 oracle/goldens 元变异；103.0 s） |
| Node 自测 | `cd solution/reference && node tests/engine.test.js` | **22 条断言全部 ok**（`all engine tests passed`） |
| JS↔Python 交叉校验 | `python tmp/xcheck.py`（不入包） | 20 个场景 **0 diff** |
| 素材再生成校验 | `python tools/gen_assets.py --check` | **OK**（funnel-data.json 4000 records / js/data.js in sync） |

## 3. 参考成品规模

- 9 个文件，合计 **411,037 B**（其中 `js/data.js` 363,860 B 为合成数据注入）；
- 站点代码（不含数据与测试）：`index.html` 97 行、`css/style.css` 166 行、`js/engine.js` 298 行、
  `js/render.js` 235 行、`js/input.js` 150 行、`js/main.js` 49 行；另 `tests/engine.test.js` 223 行、`README.md` 36 行；
- 零第三方依赖、零构建步骤、零外部请求（S02 实测 total=14 个同源请求，external=[]）。

## 4. 如实披露的边界

- 本机没有 Docker / make，题包附带 `environment/Dockerfile` 与 `solve.sh` / `test.sh` 仅作 Harbor 形式参考，
  **未在本机执行 Docker 构建**；所有实测均用原生 Python + Node + 系统 Chrome 完成。
- 参考成品为原创合成作品，数据由 `tools/gen_assets.py` 以固定种子 11122 程序化生成，无真实招聘数据、无 PII、无凭证。
- 试做记录见 `trial/TRIAL.md` 与 `trial/trial.json`（空提交基线 + 参考成品满分为实测；独立 LLM 模型试做未在 v1 执行）。
