# TideHR 招聘漏斗数据看板 — 参考成品

> 题号 #02310（ClawHunt 订单 #11122）· B1 Visual Coding 数据看板 · 招聘漏斗 · 专家
> 本目录是**参考成品**：从 `task/starter/` 出发、满足 `task/docs/FUNNEL_SPEC.md` v1.0 全部规格的完整实现。

## 运行方式（零依赖，离线）

任选其一：

1. 直接双击 `index.html`（`file://` 协议，全部资源同源、无网络请求）；
2. 任意静态服务器：
   ```powershell
   python -m http.server 8000
   # 浏览器打开 http://127.0.0.1:8000/solution/reference/
   ```

不安装任何第三方库，不联网。

## 目录结构

```
index.html          页面骨架（KPI/筛选/漏斗/趋势/渠道/明细）
css/style.css       布局、对比度、响应式断点、入场动画
js/data.js          合成数据注入（tools/gen_assets.py 生成，与 task/data/funnel-data.json 逐字节一致）
js/engine.js        确定性引擎：mulberry32、筛选清洗、聚合、快照（UMD，可被 Node 测试）
js/render.js        SVG 漏斗/趋势/渠道 + KPI + 明细表渲染（纯 DOM API）
js/input.js         筛选/下钻/排序/键盘/持久化事件
js/main.js          启动：注入 window.__funnel 并首屏渲染
tests/engine.test.js Node 22 原生单测（无框架、无依赖）
```

## 测试

```powershell
node tests/engine.test.js
```

断言覆盖：数据完整性（4000 条、ID 连续、字段取值）、默认聚合（漏斗单调、KPI、趋势 12 个月、渠道 5 项、明细 50 行/总数）、筛选（部门/月份/渠道/空态）、下钻、排序（含平局规则）、幂等与确定性（同筛选两次快照逐字节一致）、tick 步进、非法输入清洗、PRNG 确定性、快照 schema 键集合。

## 判分

独立判分器（不 import 本目录任何代码）见 `verifier/`：

```powershell
python verifier/run_verifier.py --target solution/reference --out verifier/report.json
# 期望：60/60 PASS（Q28/V14/F12/S6）
```

## 授权

MIT + 中英双语 AI 训练/评测/改写授权，见包根 `LICENSE`；数据为固定种子合成，无真实个人信息（`SOURCES.md`）。
