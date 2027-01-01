# FUNNEL_SPEC.md — 「TideHR 招聘漏斗数据看板」可判定规格 v1.0

> 题号 #02310（ClawHunt 订单 #11122）· B1 Visual Coding 数据看板 · 场景：招聘漏斗 · 难度：专家
> 本文件是**判分唯一依据**。所有数量、公式、格式、接口语义以本文件为准；
> `verifier/oracle.py` 是按本规格从零独立实现的 Python 判定器，`verifier/goldens.json` 由其生成。

## 0. 术语与常量

| 常量 | 值 |
|---|---|
| 阶段 `STAGES` | `["投递","简历筛选","一面","二面","Offer","入职"]`（索引 0..5） |
| 部门 `DEPTS`（固定顺序） | `["研发","产品","设计","市场","职能"]` |
| 渠道 `CHANNELS`（固定顺序） | `["官网","内推","猎头","校园","招聘平台"]` |
| 月份 | 整数 `1..12`（2025-01..2025-12，合成） |
| 候选人数 | 4000 条（`task/data/funnel-data.json`，无 PII，ID 为 `C-000001..C-004000`） |
| 数值舍入 `r3` | 所有进入快照的**数值型**字段一律 `floor(v*1000+0.5)/1000`（3 位小数） |
| 展示舍入 `r1` | 百分比**展示字符串**一律 `(r3(v)).toFixed(1) + "%"`；分母为 0 时显示 `"—"` |
| 种子 | 数据生成与渲染相位 PRNG 均为 `mulberry32(11122)`；聚合计算**不使用任何随机数** |

## 1. 数据记录（`task/data/funnel-data.json`）

`{"records": [ {id, dept, channel, month, stage, rejected}, ... ]}`，字段语义：

- `id`：字符串 `C-000001..C-004000`（文件内按此升序排列，无缺口）。
- `dept` / `channel`：分别 ∈ `DEPTS` / `CHANNELS`。
- `month`：投递月份 ∈ `1..12`。
- `stage`：该候选人**达到过的最高阶段**索引 ∈ `0..5`。
- `rejected`：布尔。`stage<5` 且 `rejected=true` 表示在该阶段结束（未进入下一阶段）；
  `stage=5` 时必为 `rejected=false`（入职）。其余组合（`stage<5` 且 `rejected=false`）表示仍在该阶段进行中（活跃）。

同一数据集的 JS 注入版 `solution/reference/js/data.js` 必须与其逐字节等价（`window.__FUNNEL_DATA__ = <同一 JSON 对象>`），由 `tools/gen_assets.py --check` 校验。

## 2. 聚合口径（唯一、确定）

先按筛选条件过滤，再用过滤后的集合计算（全部无随机）：

1. **过滤**：`applied` 集合 = `records` 中满足
   `dept ∈ filters.departments` 且（`filters.channel == "all"` 或 `channel == filters.channel`）且
   `filters.months[0] ≤ month ≤ filters.months[1]` 的记录。
2. **阶段人数** `stageCount[i]` = applied 中 `stage ≥ i` 的记录数（含在该阶段被拒者）。
3. **阶段转化率** `conv[i]` = `stageCount[i+1] / stageCount[i] * 100`（i=0..4；i=5 无下一阶段 → `null`）。
   分母为 0 → `null`。快照中数值型 `conv[i]` 为 r3 后的值，`null` 保持 `null`。
4. **KPI**（全部 r3）：
   - `applied` = applied 集合大小；
   - `hired` = applied 中 `stage==5` 的数量；
   - `overallConv` = `hired / applied * 100`（applied=0 → `null`）；
   - `active` = applied 中 `rejected==false 且 stage<5` 的数量。
5. **趋势** `trends[m]`（m=1..12，含空月）：`applied` = applied 中 `month==m` 的数量；
   `conv` = 同月 `stage==5` 数量 / 同月 applied 数量 * 100（分母 0 → `null`；r3）。
6. **渠道对比** `channels[c]`（c ∈ CHANNELS 固定顺序；channel 筛选为具体渠道时其他渠道仍按全量口径计算——渠道对比始终基于"仅部门+月份过滤"的集合）：
   `applied` / `hired` / `conv`（`conv = hired/applied*100`，分母 0 → `null`，r3）。
7. **明细表**：`selectedStage`（`null` 视同 0）时，行 = applied 中 `stage ≥ selectedStage` 的记录，
   按当前排序键排列；排序键 ∈ {`id`,`month`,`stage`}，方向 ∈ {`asc`,`desc`}；同键值时按 `id` 升序打破平局。
   快照 `table.rows` 只含**前 50 行**（每行全字段 r3 无涉），`table.total` 为行集合总条数。

## 3. 展示格式（视觉检查依据）

- 漏斗：SVG 元素 `#funnel-svg`，恰好 6 个阶段条（类 `.funnel-bar`，自上而下 S0→S5）；
  每条宽度 ∝ 该阶段人数（相对最大值的百分比映射到 40%–100% 宽度区间），
  条内或条旁可见阶段名、人数、阶段转化率字符串（r1 格式或 `"—"`）。
- KPI 卡：恰好 4 张（`#kpi-applied`、`#kpi-hired`、`#kpi-overall`、`#kpi-active`），
  可见文本分别含 总投递人数、入职人数、整体转化率字符串（r1）、活跃人数。
- 趋势：SVG `#trend-svg`，12 个月各有一个数据点（折线 path 或 circle，`data-month` 属性 1..12 齐全）。
- 渠道对比：SVG `#channel-svg`，5 个渠道各一条形（类 `.channel-bar`，`data-channel` 属性 ∈ CHANNELS）。
- 明细表：`#detail-table`，表头 4 列（ID / 部门 / 渠道 / 投递月份 / 阶段 / 结果），
  结果列文本 ∈ {`进行中`,`已淘汰`,`已入职`}（`stage<5&&!rejected` → 进行中；`rejected` → 已淘汰；`stage==5` → 已入职）。
- 标题/标签文字对比度 ≥ 4.5:1（白底黑字或等价）。
- 布局：桌面（≥1200px）三栏网格（KPI 行 + 左漏斗/中趋势+渠道/右明细）；窄屏（≤800px）单列纵向排列，
  页面在任何宽度下**无横向滚动条**。

## 4. 交互语义（功能检查依据）

- 部门筛选：5 个 chips（类 `.dept-chip`，`data-dept` 属性）；点击切换选中态（类 `.selected`）；
  初始全选中；可多选、可全不选（全不选 → 全部数字为 0/空态）。
- 渠道筛选：`<select id="channel-select">`，选项 `all/官网/内推/猎头/校园/招聘平台`（value 用英文键）。
- 月份区间：两个 `<input type="number" id="month-from" / id="month-to">`（1..12），
  越界自动钳制（min→1，max→12）；`from > to` 时自动交换。
- 漏斗下钻：点击某个漏斗条 → `selectedStage` 设为该条索引；明细表标题变为「<阶段名> 明细」，
  行集合随之更新；再次点击同一条 → 取消下钻（`selectedStage=null`）。
- 表头排序：点击表头（ID/投递月份/阶段）在 `asc`/`desc` 间切换。
- 悬停：漏斗条 hover 时出现 tooltip（`#tooltip` 可见，文本含阶段名与人数）。
- 持久化：筛选状态（departments/channel/months/selectedStage/sort）写 `localStorage` 键 `tidehr_filters_v1`，
  页面重新加载后自动恢复；无该键时用默认值。
- 键盘：部门 chips 可 Tab 聚焦，`Enter`/`Space` 触发切换；`Escape` 清除全部筛选（恢复默认）。
- 动画：以 `tick` 驱动（`1/60` 秒步长），只影响装饰（漏斗条进入动画相位、KPI 数字计数动画）；
  聚合数字在任何 `tick` 下不变。`tick` 只在 `reset()` 或 `step(n)` 时变化，不随真实时间自行前进。

## 5. 确定性（专家难度硬约束）

- 聚合、渲染布局、动画相位、快照内容**完全确定**：同一 `(filters, tick, 输入序列)` 必得逐字段一致的快照。
- 引擎与渲染代码**禁止**使用 `Math.random`、`Date.now`、`new Date(`、`performance.now`、`crypto.*`
  （静态扫描目标目录全部 `.js` 文件，命中即判失败；`mulberry32` 型自实现 PRNG 除外，允许 `crypto` 仅在注释中出现）。
- 所有随机性只允许来自 `mulberry32(11122)`（或等价实现）。
- 资源全部同源静态文件，**零外部网络请求**；`file://` 双击与任意静态服务器均可运行。

## 6. 测试接口 `window.__funnel`（自动化验收接口）

| 方法 | 语义 |
|---|---|
| `reset()` | 筛选恢复默认（departments=全部、channel=all、months=[1,12]、selectedStage=null、sort=id asc），`tick=0`，重新聚合。 |
| `setFilters(partial)` | 合并更新筛选并立即重聚合（幂等、确定性、同步）。非法值防御：未知渠道 → `all`；未知部门忽略；月份钳制/交换；`selectedStage` 非 0..5 或 null → null。 |
| `step(n)` | `tick += n`（n 为正整数；非正整数忽略）。 |
| `snapshot()` | 见 §7。 |

## 7. 快照 schema（`snapshot()`，零容差比较对象）

```json
{
  "filters": {"departments": ["研发",...], "channel": "all", "months": [1,12], "selectedStage": null,
              "sort": {"key": "id", "dir": "asc"}},
  "kpis": {"applied": 4000, "hired": 123, "overallConv": 3.075, "active": 2000},
  "stages": [{"name": "投递", "count": 4000, "conv": 72.1, "convText": "72.1%"}, ...6],
  "trends": [{"month": 1, "applied": 300, "conv": 3.0}, ...12],
  "channels": [{"name": "官网", "applied": 1200, "hired": 40, "conv": 3.333}, ...5],
  "table": {"stage": 0, "total": 4000, "rows": [{...前50行}]},
  "tick": 0
}
```

- 所有数值字段 r3；`conv/overallConv` 可为 `null`；`convText` 为 r1 展示串（分母 0 → `"—"`）。
- `table.rows` 行对象键：`id, dept, channel, month, stage, rejected, result`（`result` ∈ `进行中/已淘汰/已入职`）。
- 键集合与类型必须逐字节符合上表（多键/少键/类型不符均判失败）。

## 8. 禁止事项（解题者）

- 禁止：`Math.random`/时间驱动、外部依赖/CDN/网络请求、修改 `verifier/` 或 `task/data/`、
  把 `snapshot()` 写成常量/按调用次数伪造、内联判分期望值、硬编码金标准、修改 `localStorage` 后不聚合、
  直接复制 `solution/reference/`（本题包自带参考解，解题者提交的是从 `task/starter/` 出发的独立实现）。
- 允许：任意原生 HTML/CSS/JS 组织方式、任意配色/动画细节（满足 §3–§5）、等价 PRNG 实现、额外功能。
