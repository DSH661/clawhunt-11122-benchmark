# DESIGN.md — 参考成品设计说明（TideHR 招聘漏斗数据看板）

## 1. 目标与取舍

- **纯静态、零依赖、离线可跑**：经典 `<script>` 标签（非 ES Module），`file://` 双击与任意静态服务器均可运行；
  每个 JS 文件 UMD 包装（浏览器挂到 `window.Funnel*`，Node 可直接 `require`）。无 npm、无构建、无 CDN、无外部字体/图片。
- **确定性内核与渲染/输入解耦**：`js/engine.js` 不碰 DOM、不读时钟、不调用 `Math.random`；聚合只在
  `setFilters()` 内同步重算；渲染只读快照；`js/input.js` 只做事件 → `window.__funnel` 映射与 localStorage 持久化；
  `js/main.js` 注入 `window.__funnel` 并首屏渲染。
- **与独立 Python oracle 逐字段对齐**：数值用 `+ - * / floor` 与 `Math.floor(v*1000+0.5)/1000`，避免跨语言差异；
  百分比展示精确复现 JS `toFixed(1)`（Python 侧用 `decimal.Decimal` + `ROUND_HALF_UP` 复刻 `Number.prototype.toFixed`）。
  `js/engine.js` 与 `verifier/oracle.py` 是两套从 `FUNNEL_SPEC.md` 独立写出的实现，16 个 goldens + 12 个附加检查零容差一致。

## 2. 引擎（js/engine.js，原型式 `Engine`）

- 常量：`STAGES`（投递/简历筛选/一面/二面/Offer/入职）、`DEPTS`（研发/产品/设计/市场/职能）、
  `CHANNELS`（官网/内推/猎头/校园/招聘平台）与英文键 `official/referral/headhunter/campus/jobboard`、`SEED=11122`、`MAX_TABLE_ROWS=50`。
- `mulberry32(11122)`：32 位整数 PRNG（`Math.imul` 语义），仅用于装饰相位；聚合不使用任何随机数。
- `sanitize(partial)`（规格 §6）：未知渠道 → `all`；未知部门忽略并保持固定顺序；月份钳制 1..12 并 `from>to` 自动交换；
  `selectedStage` 仅 `null` 或 0..5 整数；`sort.key ∈ {id,month,stage}`、`sort.dir ∈ {asc,desc}`，否则默认 `id asc`。
- 聚合（规格 §2）：
  - `applied` 集合按部门集合 + 渠道（`all` 或映射名）+ 月份区间过滤；
  - `stageCount[i] = count(stage >= i)`，漏斗单调不增；
  - `conv[i] = r3(stageCount[i+1]/stageCount[i]*100)`（i=0..4，分母 0 → `null`，i=5 → `null`）；
  - KPI：`applied/hired/overallConv/active`（全部 r3，`overallConv` 分母 0 → `null`）；
  - 趋势：1..12 月（空月保留 `applied=0, conv=null`）；
  - 渠道对比：固定 5 渠道，**始终按“部门+月份”口径**（忽略渠道筛选，规格 §2.6）；
  - 明细表：`stage >= selectedStage`（null 视同 0），排序键 + 方向，同键按 `id` 升序打破平局，只输出前 50 行，`total` 为全量行数；
    行对象固定键 `id, dept, channel, month, stage, rejected, result`。
- `snapshot()` 返回深拷贝（`JSON.parse(JSON.stringify(...))`），调用者无法篡改内部状态；`step(n)` 仅接受正整数。
- 公开导出：`Engine, STAGES, DEPTS, CHANNELS, CHANNEL_KEYS, CHANNEL_KEY, CHANNEL_NAME, SORT_KEYS, SEED, r3, convText, mulberry32, computeSnapshot, defaultFilters, sanitize`。

## 3. 渲染（js/render.js）

- 漏斗 `#funnel-svg`：`viewBox 0 0 460 372`，6 个 `.funnel-bar[data-stage=0..5]`（`<g>` 含 `<rect class="bar-shape">` 与 2 段文字：
  阶段名 + `人数 N` + `转化 X%`）；条宽 = `left + frac*(barMax-left)`，其中 `frac = 0.4 + 0.6*count/max`（最大 100%，最小 40%）；
  相邻阶段间绘制箭头 path；`(tick+i)%6==0` 的条附加 `phase-active` 类（装饰相位，不影响数值）。
- 趋势 `#trend-svg`：`viewBox 0 0 520 220`，折线 `.trend-line` + 每月一个 `circle.trend-dot/.trend-zero[data-month=1..12]`。
- 渠道对比 `#channel-svg`：`viewBox 0 0 520 190`，5 个 `.channel-bar[data-channel=<中文渠道名>]`（固定顺序）。
- KPI `#kpi-applied-v / #kpi-hired-v / #kpi-overall-v / #kpi-active-v`；整体转化率展示 `toFixed(1)+"%"` 或 `—`。
- 明细 `#detail-table` 6 列（ID / 部门 / 渠道 / 投递月份 / 阶段 / 结果），结果用 `<span class="tag hired|rejected|active">` 文案
  `已入职/已淘汰/进行中`；标题 `#detail-title` 为「<阶段名> 明细」；`#detail-note` 显示 `共 N 条，仅显示前 50 条 · 点击表头排序`。
- 筛选 UI 同步：部门 chip `.selected`、渠道下拉、月份输入、表头 `.sort-ind` 指示。

## 4. 页面与样式（index.html + css/style.css）

- 结构：`header.page-head`（`h1#page-title` + 副标题）→ `main.layout`（`#kpi-panel` → `#filter-panel` → `.grid`：
  `#funnel-panel` / `#trend-panel` / `#channel-panel` / `#detail-panel`）→ `footer.page-foot`。
- 桌面 ≥1200px 三栏网格（`grid-template-columns: minmax(340px,5fr) minmax(340px,6fr) minmax(300px,5fr)`，明细跨两行）；
  ≤1100px 两栏；≤800px 单列、KPI 两列；所有面板 `box-sizing: border-box`，实测 1440×900 与 800×800 均无横向溢出。
- 对比度：正文 `#1a2332`、次级 `#5b6779` 位于白底卡片，实测 `#page-title` 14.59:1、`.panel-title` 15.78:1、
  `.kpi-value` 15.78:1、`.kpi-label` 5.74:1（均 ≥ 4.5:1）。
- tooltip `#tooltip` 初始 `hidden`，悬停漏斗条时显示「阶段 · 人数 N · 转化 X%」并跟随条形定位。

## 5. 输入与持久化（js/input.js + js/main.js）

- 事件：chip 点击切换（可为空集）、chip `keydown` Enter/Space 切换、`#channel-select` change、月份 input change（钳制/交换）、
  `#btn-reset` 与全局 Escape 清除筛选、漏斗条点击下钻/取消、`#detail-table th.sortable` 点击切换 asc/desc。
- 持久化：`localStorage["tidehr_filters_v1"]` 保存 `{departments, channel, months, selectedStage, sort}`，异常（file:// 隐私模式）静默降级；
  启动时 `restore()` 恢复并 `setFilters`，随后渲染。
- `window.__funnel = { reset, setFilters, step, snapshot }`：每个修改操作后同步 `FunnelRender.render(engine.snapshot())`，
  因此脚本化场景与真实 UI 操作共享同一实例与渲染结果。实时循环不存在（tick 只由 `step(n)` 或 `reset()` 改变），页面级确定性可复现。
- 另暴露 `window.FunnelInput.applyPartial` 供持久化层测试。

## 6. 判分器（verifier/）设计

- `oracle.py`：纯标准库独立实现（`Oracle` 类 + `r3` + `to_fixed_js`/`conv_text` + `sanitize_filters` + `build_goldens`），
  数据直接读 `task/data/funnel-data.json`，不引用参考 JS；`goldens.json` 由其生成（16 个场景 Q01–Q16）。
- `run_verifier.py`：`ThreadingHTTPServer` 服务 `<target>`；Playwright 驱动系统 Chrome 无头；
  所有脚本化场景用同一 `OPS_JS` 通过 `window.__funnel` 同步执行（reset/setFilters/step + snapshot），逐字段 deep-equal；
  V 组用真实 DOM/SVG 几何、`getComputedStyle` 对比度、`page.screenshot` + Pillow 统计（证据 `v05-kpi-1440.png`、`v11-narrow-800.png`）；
  F 组真实点击/键盘/下拉/输入/悬停/刷新 localStorage；S 组监听 console/pageerror/request、静态扫描禁用 API、验证 `file://`。
  报告 `report.json`：`summary.{passed,total,overall}`、`groups`、`checks[60]`（id/group/title/ok/detail）。
- `check_discrimination.py`：拷 reference → `.work/disc/<id>/ws` → 应用 `variants/<id>/variant.json` → 跑 verifier
  → 断言 ALT=60/60 PASS、S1–S9 FAIL 且命中各自 `must_fail`/`must_pass`。
- `tools/mutate_tests.py`：12 个参考实现故障变异 + 2 个 oracle/goldens 元变异，逐个跑 verifier 并断言全部 KILLED。
- 防作弊思路：Q 组期望来自独立语言实现；场景覆盖默认/单部门/组合/渠道/月份/空态/下钻/tick/非法输入/排序/50 行上限/空态；
  V/F/S 组覆盖真实渲染、真实交互与确定性硬约束，任何硬编码/伪造/偷懒都会被判别变体与变异体抓住；参考解数据/规格冻结。

## 7. 已知边界

- 参考实现面向现代浏览器（Chrome/Edge/Firefox/Safari 近年版），使用 SVG + DOM API 与 `Element.closest`；
- 判分器依赖系统 Chrome（`CHROME_PATH` 可覆盖）；`alt` 变体替换 `js/engine.js` 为闭包/状态对象式实现，复用同一渲染器/输入层/入口，
  证明“内部结构不同但规格等价的正确实现”同样 60/60 通过。
