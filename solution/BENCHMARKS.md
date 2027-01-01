# BENCHMARKS.md — 实测基准（全部来自本机真实运行，原始输出见 `logs/` 与 `verifier/*.json`）

环境：Windows 11 x64 · Python **3.12.10**（venv312：Playwright 1.66.1、Pillow 13.0.0）·
Node **v22.23.2** · 系统 Google Chrome 159.0.8154.113（Playwright `executable_path` 无头驱动）· 无 Docker/make（本题不需要）。

## 1. 判分结果总表

| 对象 | 命令 | 结果（真实输出） | 原始日志 |
|---|---|---|---|
| 参考成品 `solution/reference` | `python verifier/run_verifier.py --target solution/reference --out verifier/report.json` | **60/60 PASS**（Q 28/28、V 14/14、F 12/12、S 6/6；约 7.4 s） | `logs/verifier-reference.log`、`verifier/report.json` |
| 起始骨架 `task/starter` | `python verifier/run_verifier.py --target task/starter --out verifier/starter-report.json` | **5/60 FAIL**（仅 V05、V10、V13、S02、S03 通过；Q 0/28、V 3/14、F 0/12、S 2/6） | `logs/verifier-starter.log`、`verifier/starter-report.json` |
| 判别套件（10 变体） | `python verifier/check_discrimination.py` | **ALL OK**（10 变体，72.2 s） | `logs/discrimination.log`、`verifier/discrimination-report.json` |
| 变异测试（14 变异体） | `python tools/mutate_tests.py` | **14/14 killed**（103.0 s） | `logs/mutation.log`、`verifier/mutation-report.json` |
| Node 自测 | `node tests/engine.test.js`（参考成品目录） | **22 条断言全部 ok**（`all engine tests passed`，约 0.1 s） | `logs/node-test.log` |
| JS↔Python 交叉校验 | `python tmp/xcheck.py`（构建期脚本，不入包） | 20 个场景 **0 diff** | `logs/crosscheck.log` |
| 素材再生成 | `python tools/gen_assets.py --check` | **OK**（funnel-data.json 4000 records / js/data.js in sync） | `logs/gen-assets-check.log` |
| 题包自检 | `python tools/check_package.py --no-write` | **4/4 parts present** + `manifest: ok (N files, 0 missing, 0 extra, 0 mismatched)` | `logs/check_package.log` |
| clean-repro | 全新临时拷贝复跑（`tmp/clean_repro.py`，构建期脚本） | `logs/clean-repro.log`（`# clean-repro: OK`） | `logs/clean-repro.log` |

## 2. 判别套件（`verifier/discrimination-report.json`，真实结果）

| 变体 | 说明 | 期望 | 实测总体 | 通过数 | 失败数 | 命中 must_fail |
|---|---|---|---|---|---|---|
| ALT | 闭包/状态对象式第二套正确实现（替换 `js/engine.js`） | PASS | **PASS** | **60/60** | 0 | — |
| S1 | 忽略部门筛选（永远全量 4000） | FAIL | FAIL | 53/60 | 7 | Q02, Q03, Q08, Q12, Q28, F01 |
| S2 | 阶段人数算成精确分布（非累计口径） | FAIL | FAIL | 39/60 | 21 | Q01, Q21, V02 |
| S3 | r3 舍入精度降为 2 位小数 | FAIL | FAIL | 43/60 | 17 | Q01, Q02, Q04, Q15 |
| S4 | 漏斗条点击下钻失效 | FAIL | FAIL | 59/60 | 1 | F05 |
| S5 | 渠道对比口径跟随渠道筛选 | FAIL | FAIL | 55/60 | 5 | Q04, Q06, Q12, F03 |
| S6 | 渲染使用 Math.random | FAIL | FAIL | 59/60 | 1 | S03 |
| S7 | 筛选不写入 localStorage | FAIL | FAIL | 59/60 | 1 | F08 |
| S8 | tick 装饰相位高亮类被移除 | FAIL | FAIL | 59/60 | 1 | F12 |
| S9 | 800px 断点强制 KPI 面板 min-width:1200px | FAIL | FAIL | 59/60 | 1 | V11 |

## 3. 变异测试（`verifier/mutation-report.json`，真实结果）

| 变异体 | 类型 | 注入故障 | 期望失败检查 | 实测 |
|---|---|---|---|---|
| M01 | ref | r3 降为 2 位小数 | Q01, Q02, Q15 | KILLED（43/60） |
| M02 | ref | 阶段人数用精确分布 | Q01, Q21, V02 | KILLED（39/60） |
| M03 | ref | 忽略部门筛选 | Q02, Q08, F01 | KILLED（53/60） |
| M04 | ref | 渠道对比跟随渠道筛选 | Q04, Q06, F03 | KILLED（55/60） |
| M05 | ref | 明细表上限 50→100 | Q01, Q20 | KILLED（39/60） |
| M06 | ref | 空转化率展示写 0.0% 而非 — | Q01, Q23, Q28 | KILLED（40/60） |
| M07 | ref | step(n) 不推进 tick | Q15, F12 | KILLED（58/60） |
| M08 | ref | 筛选不写 localStorage | F08 | KILLED（59/60） |
| M09 | ref | 漏斗下钻失效 | F05 | KILLED（59/60） |
| M10 | ref | tick 相位高亮类移除 | F12 | KILLED（59/60） |
| M11 | ref | 窄屏 KPI 面板 1200px 溢出 | V11 | KILLED（59/60） |
| M12 | ref | 渲染使用 Math.random | S03 | KILLED（59/60） |
| M13 | oracle | 篡改 oracle.py r3 精度 | Q01, Q02 | KILLED（43/60） |
| M14 | goldens | 篡改 goldens.json applied 4000→3999 | Q01 | KILLED（59/60） |

## 4. 参考成品规模与数据

- 参考成品：**9 个文件 / 411,037 B**（其中 `js/data.js` 363,860 B）；站点代码 995 行：
  `index.html` 97、`css/style.css` 166、`js/engine.js` 298、`js/render.js` 235、`js/input.js` 150、`js/main.js` 49；
  另 `tests/engine.test.js` 223 行、`README.md` 36 行。零第三方依赖、零构建步骤。
- 数据规模：4000 条记录；默认 KPI `applied=4000, hired=201, overallConv=5.025, active=604`；
  阶段人数 `[4000, 2870, 1569, 726, 250, 201]`；月度投递合计 4000；明细表 rows=50 / total=4000。
- `goldens.json`：16 个场景（Q01–Q16），189,918 B；`run_verifier.py` 额外执行 12 个 Q 检查（Q17–Q28：排序、上限、KPI 恒等、
  单调、展示格式、r1 舍入、schema、非法输入、filters 反映、空态），合计 Q 28 项。
- 跨语言一致性：参考 JS 与独立 Python oracle 在 16 个 goldens 场景 + 12 个附加检查 + 20 个交叉场景上全部零差异。

## 5. 判分耗时（真实）

- 单次 `run_verifier.py`（Q 28 + V 14 + F 12 + S 6，含 Chrome 启动、多轮 evaluate/点击与 2 张截图）：**约 7.4 s**（参考成品）。
- `check_discrimination.py`（10 变体 × 60 项）：**72.2 s**；`mutate_tests.py`（14 变异体）：**103.0 s**。
- `gen_assets.py --check` / `check_package.py`：< 1 s。

## 6. 边界与如实披露

- 判分环境为无头 Chrome；未做人眼视觉审美评估，视觉项使用 DOM/SVG 几何、对比度公式与 Pillow 截图统计判定。
- 截图证据 `verifier/evidence/`：`v05-kpi-1440.png`（1440×900 整页）、`v11-narrow-800.png`（800px 窄屏）。
- 本机无 Docker/make，题包不依赖它们；`environment/Dockerfile` 为可选静态站容器描述，未在本机执行。
