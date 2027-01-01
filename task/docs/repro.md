# repro.md — 复现步骤（#11122 TideHR 招聘漏斗数据看板）

> 所有命令在包根（本文件所在目录的 `../..`）执行。需要 Python 3.12（带 Playwright + Pillow）、Node 22、系统 Chrome/Edge；
> **不需要 Docker / make / 数据库**（本机未执行 Docker 构建，见 `environment/Dockerfile` 说明）。
> 下文 `python` 指带 Playwright/Pillow 的 Python 3.12（本机实测为 Python 3.12.10 虚拟环境，命令用 `python` 表示）。

## 1. 目录速览

```
task/       TASK.md（三轮委托）· docs/FUNNEL_SPEC.md（判分唯一依据）· docs/baseline.md · docs/repro.md
            data/funnel-data.json（4000 条合成记录）· starter/index.html（空提交骨架）
solution/   reference/（参考成品：index.html + css/style.css + js/{data,engine,render,input,main}.js + README + tests）
            reference-solution.patch · DESIGN.md · BENCHMARKS.md · solve.sh
tools/      gen_assets.py · check_package.py · make_manifest.py · mutate_tests.py
verifier/   oracle.py · goldens.json · run_verifier.py · check_discrimination.py · variants/（ALT + S1..S9）
            report.json · starter-report.json · discrimination-report.json · mutation-report.json · evidence/
rubric.md / rubric.json（60 条是/否）· logs/ · audit/ · records/ · trial/ · tests/test.sh
```

## 2. 运行参考成品

```powershell
cd solution\reference
python -m http.server 8080
# 浏览器打开 http://127.0.0.1:8080/ ；或直接双击 index.html（file:// 离线）
```

浏览器控制台核对：`__funnel.reset(); __funnel.snapshot()` → `kpis = {applied:4000, hired:201, overallConv:5.025, active:604}`。

## 3. 独立判分（verifier，60 项）

```powershell
python verifier\run_verifier.py --target solution\reference --out verifier\report.json
#   -> report.json: 60/60 passed -> PASS  (Q 28/28, V 14/14, F 12/12, S 6/6；约 7.4 s)

python verifier\run_verifier.py --target task\starter --out verifier\starter-report.json --evidence verifier\.work\starter-evidence
#   -> starter-report.json: 5/60 passed -> FAIL (仅 V05, V10, V13, S02, S03 通过；缺失元素导致 F 组等待超时，全量约 5 分钟)
```

判分方式：`run_verifier.py` 用 `ThreadingHTTPServer` 静态服务目标目录，Playwright 驱动系统 Chrome 无头黑盒执行；
Q 组先复核 `goldens.json` 与独立 `oracle.py` 一致，再通过 `window.__funnel` 注入操作并逐字段 deep-equal（零容差）；
V/F 组真实读取 DOM/SVG/计算样式、点击、键盘、下拉、输入、悬停并截图（Pillow 统计）；S 组监听 console/pageerror/request、
静态扫描禁用 API、验证 `file://` 离线运行。

## 4. 判别套件（第二套正确实现 vs 9 个偷懒变体）

```powershell
python verifier\check_discrimination.py          # ALT 必须 60/60 PASS；S1–S9 必须 FAIL 且命中 must_fail
python verifier\check_discrimination.py --only ALT,S6
```

流程：把 `solution/reference` 拷到 `verifier/.work/disc/<id>/ws`，按 `verifier/variants/<id>/variant.json`
应用 `files`（整文件替换，ALT 用 `engine_alt.js`）/ `patches`（`find → replace` 精确单点修改）/ `delete`，
再跑 `run_verifier.py`，断言 `expected_overall / must_fail / must_pass`，结果写 `verifier/discrimination-report.json`。
收尾可删除 `verifier/.work/`（不入 MANIFEST）。

## 5. 变异测试（14 个变异体）

```powershell
python tools\mutate_tests.py                    # 12 个参考实现故障 + 2 个 oracle/goldens 元变异，必须全部 KILLED
```

变异体清单与结果见 `verifier/mutation-report.json` 与 `logs/mutation.log`（M01–M14，14/14 killed，约 103 s）。

## 6. 素材再生成与自检

```powershell
python tools\gen_assets.py --check        # 固定种子 11122 数据 + js/data.js 逐字节一致
python tools\check_package.py --no-write  # -> 4/4 parts present + manifest: ok (N files, 0 missing, 0 extra, 0 mismatched)
python tools\make_manifest.py             # 生成 MANIFEST.sha256
cd solution\reference; node tests\engine.test.js   # -> 22 条断言全部 ok / all engine tests passed
```

## 7. clean-repro（全新临时拷贝复跑）

`logs/clean-repro.log` 记录在全新临时拷贝上依次执行 `gen_assets --check`、Node 自测、参考判分、`check_package --no-write` 的真实输出。

## 8. 环境与边界

- 实测环境：Windows 11 · Python 3.12.10（Playwright 1.66.1、Pillow 13.0.0）· Node v22.23.2 · Google Chrome 159（无头）。
- 本机无 Docker / make；`environment/Dockerfile` 仅提供可选的静态站容器描述（`python:3.12-slim` + `http.server`），**未在本机执行**。
- 判分器不 import 目标代码；oracle 为纯标准库独立实现，不引用参考 JS。
