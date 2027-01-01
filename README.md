# #11122 TideHR 招聘漏斗数据看板 — B1 Visual Coding 数据看板 · 招聘漏斗 · 专家（基准题包）

ClawHunt 订单 **#11122** 的交付题包：题号 **#02310**（`[客户代发] B1 Visual Coding 数据看板·招聘漏斗·专家·#02310`）。
一单交一题：一道完整的「招聘漏斗 · Visual Coding 数据看板 · 专家」题，含**原始需求、输入素材、参考成品、验收 rubric** 四部分，
外加独立判分器（Python oracle 零容差 + 真实无头 Chrome 黑盒）与判别/变异套件。

**选题**：《TideHR 招聘漏斗数据看板》—— 纯 HTML/CSS/原生 JS + SVG 的招聘漏斗分析看板：三轮委托演进
（v1 基础看板 KPI/漏斗/明细 → v2 渠道对比/月度趋势/筛选/下钻/排序/悬停/键盘/持久化 → v3 固定种子确定性、`window.__funnel` 测试接口、
零容差快照、tick 装饰相位、响应式与对比度、离线可运行）。零第三方依赖、零构建步骤、离线可运行。

## 1. 包结构与四部分

```
task/                         ① 原始需求 + 输入素材
  TASK.md                       三轮委托原文（v1 基础看板 / v2 对比与交互 / v3 确定性与自动化验收）+ 非目标 + 交付物 + 5 条验收映射
  docs/FUNNEL_SPEC.md           聚合口径/展示格式/交互语义/确定性/接口规格 v1.0（判分唯一依据）
  docs/baseline.md              基线与真实实测数字（starter 5/60、reference 60/60、关键统计）
  docs/repro.md                 环境/运行/判分/判别/变异/clean-repro 复现步骤
  data/funnel-data.json         4000 条合成招聘记录（种子 11122，C-000001..C-004000，无 PII；363,766 B）
  starter/index.html            起始骨架占位页（空提交基线 5/60）
solution/                     ② 参考成品
  reference/                    完整可运行静态站点（9 文件 / 411,037 B；站点代码 995 行）
    index.html  css/style.css  js/{data,engine,render,input,main}.js  README.md  tests/engine.test.js
  reference-solution.patch      starter → reference 统一 diff（git apply 实测可打，9 文件逐字节一致；413,952 B）
  DESIGN.md                     设计说明（引擎/渲染/DOM 契约/输入/持久化/判分器/防作弊）
  BENCHMARKS.md                 实测基准（判分结果、判别表、变异表、规模、数据统计，均来自真实日志）
  solve.sh                      参考解落地脚本（把 reference 复制到目标工作区）
verifier/                     ③ 独立验收
  oracle.py                     按 FUNNEL_SPEC 从零实现的 Python oracle（纯标准库，不共享参考 JS 代码）
  goldens.json                  16 个 Q 场景的 action + oracle 期望快照（189,918 B）
  run_verifier.py               独立判分器：Q01–Q28 零容差 + V01–V14 视觉/布局 + F01–F12 功能 + S01–S06 冒烟/确定性 = 60 项
  check_discrimination.py       判别套件（ALT 必过；S1–S9 必失败且命中 must_fail）
  variants/                     ALT（闭包/状态对象式第二套正确实现 engine_alt.js）+ S1–S9（定点偷懒变体 variant.json）
  report.json                   reference 60/60 PASS
  starter-report.json           starter 5/60 FAIL
  discrimination-report.json    10 变体判别结果（ALL OK，72.2 s）
  mutation-report.json          14 变异体结果（14/14 KILLED，103.0 s）
  evidence/                     真实截图：v05-kpi-1440.png / v11-narrow-800.png
tools/                        自检与生成
  gen_assets.py                 固定种子生成 funnel-data.json + js/data.js；--check 逐字节校验
  mutate_tests.py               变异测试（12 参考故障 + 2 oracle/goldens 元变异）
  check_package.py              四部分自检（4/4 parts present + MANIFEST 校验 + package-report.json）
  make_manifest.py              MANIFEST.sha256 生成/校验
logs/                         真实原始输出（verifier×2、discrimination、mutation、node-test、crosscheck、gen-assets-check、clean-repro、check_package）
rubric.md / rubric.json       验收 rubric：60 条是/否判定（视觉 14 / 功能 12 / 定量 28 / 冒烟 6），逐条对应 verifier check id
audit/ANTI_CHEAT.md           反作弊审计（判分独立性、冻结数据、判别/变异、确定性扫描、合成来源）
records/                      时间线/时间戳/规模记录（tokens.* 如实记录本机无 LLM token 计量）
trial/                        试做记录（空提交基线 + 参考成品满分实测；TRIAL.md + trial.json）
tests/test.sh                 判分入口脚本（调用 verifier/run_verifier.py）
environment/Dockerfile        可选静态站容器描述（本机无 Docker，未执行，如实披露）
LICENSE                       MIT + 中英双语 AI 训练/评测/改写授权
SOURCES.md / THIRD-PARTY.md / UNIQUENESS.md   来源授权、零第三方清单、不重复声明
MANIFEST.sha256 / package-report.json         全包文件清单与自检报告
```

## 2. 一分钟验证（真实命令，均在包根执行）

```powershell
$py = 'python'   # 任意带 playwright + pillow 的 Python 3.12 均可（本机实测为 venv312 中的 Python 3.12.10）

# ① 题包自检
& $py -X utf8 tools\check_package.py --no-write        # -> 4/4 parts present + manifest: ok (N files, 0 missing, 0 extra, 0 mismatched)
& $py -X utf8 tools\gen_assets.py --check              # -> GEN_ASSETS_CHECK OK: funnel-data.json (4000 records, 363766 bytes) and js/data.js in sync

# ② 参考成品自测（Node 22）
cd solution\reference; node tests\engine.test.js; cd ..\..     # -> 22 条断言全部 ok / all engine tests passed

# ③ 独立判分
& $py -X utf8 verifier\run_verifier.py --target solution\reference --out verifier\report.json   # -> 60/60 PASS（约 7.4 s）
& $py -X utf8 verifier\run_verifier.py --target task\starter --out verifier\starter-report.json --evidence verifier\.work\starter-evidence
                                                                                               # -> 5/60 FAIL

# ④ 判别套件（ALT 必过 / S1–S9 必失败）与变异测试
& $py -X utf8 verifier\check_discrimination.py         # -> discrimination: ALL OK (10 variants, 72.2 s)
& $py -X utf8 tools\mutate_tests.py                    # -> mutation: ALL KILLED (14/14 killed, 103.0 s)
```

运行参考成品：

```powershell
cd solution\reference
& $py -m http.server 8080      # 浏览器打开 http://127.0.0.1:8080/ ；或直接双击 index.html
```

控制台核对：`__funnel.reset(); __funnel.snapshot()` → `kpis = {applied:4000, hired:201, overallConv:5.025, active:604}`。

## 3. 关键实测数字（全部来自 `logs/` 与 `verifier/*.json`）

| 项 | 数字 |
|---|---|
| reference verifier | **60/60 PASS**（Q 28/28、V 14/14、F 12/12、S 6/6；约 7.4 s） |
| starter（空提交）verifier | **5/60 FAIL**（仅 V05、V10、V13、S02、S03 通过） |
| 判别套件 | ALT **60/60 PASS**；S1 53、S2 39、S3 43、S4 59、S5 55、S6 59、S7 59、S8 59、S9 59（全部 FAIL 且命中 must_fail；72.2 s） |
| 变异测试 | **14/14 KILLED**（12 参考实现故障 + 2 oracle/goldens 元变异；103.0 s） |
| Node 自测 | 22 条断言全部 ok |
| 跨语言交叉校验 | 20 个场景 0 diff（16 goldens + 排序/交换/钳制/空态等） |
| 默认数据 | 4000 条记录：hired 201 / rejected 3195 / active 604；阶段人数 [4000,2870,1569,726,250,201] |
| 参考成品规模 | 9 文件 / 411,037 B；站点代码 995 行；零第三方依赖 |
| 题包文件数 | 见 `MANIFEST.sha256`（`package-report.json` 内含四部分检查明细） |

## 4. 如实披露的边界

- 实测环境为 Windows 11 + Python 3.12.10（Playwright 1.66.1、Pillow 13.0.0）+ Node v22.23.2 + 系统 Google Chrome 159（无头）；
  本题不需要 Docker/make/数据库，未使用亦未声称；`environment/Dockerfile` 仅为可选静态站容器描述，**未在本机执行 Docker 构建**。
- 未做人工视觉审美评审；视觉项以 DOM/SVG 几何、WCAG 对比度计算与 Pillow 截图统计判定；截图证据为 `v05-kpi-1440.png`、`v11-narrow-800.png`。
- 试做记录见 `trial/TRIAL.md`：空提交 5/60 FAIL 与参考成品 60/60 PASS 为真实运行；本 v1 未运行独立 LLM 模型试做（如买家要求可在 rework 补充）。
- 完整规格以 `task/docs/FUNNEL_SPEC.md` 为准；本 README 的数字均可在 `logs/` 与 `verifier/*.json` 中复核。
