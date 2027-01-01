# UNIQUENESS.md — 指定场景与题型专属声明

## 1. 归属

- **订单**：ClawHunt #11122（`[客户代发] B1 Visual Coding 数据看板·招聘漏斗·专家·#02310`）
- **题型**：B1 Visual Coding 数据看板（给定自然语言需求、文档与数据，用代码交付可运行、可交互、可渲染的网页作品；含原始需求 / 输入素材 / 参考成品 / rubric 四部分）
- **场景**：招聘漏斗（TideHR 招聘漏斗数据看板：投递 → 简历筛选 → 一面 → 二面 → Offer → 入职 的转化分析）
- **难度**：专家（三轮需求演进；确定性聚合引擎 + 独立 oracle 零容差；SVG 漏斗/趋势/渠道；筛选/下钻/排序/键盘/持久化/tooltip；tick 驱动装饰相位；响应式与对比度约束；非法输入防御）

## 2. 专属设计（与队列内其他单不重复）

1. **专属命名与世界观**：虚构招聘 SaaS「TideHR」；页面标题 `TideHR 招聘漏斗数据看板`；数据文件 `task/data/funnel-data.json`。
2. **专属数据模型与种子**：`mulberry32(11122)` 生成 4000 条记录（ID `C-000001..C-004000`）；
   固定枚举 `STAGES=["投递","简历筛选","一面","二面","Offer","入职"]`、`DEPTS=["研发","产品","设计","市场","职能"]`、
   `CHANNELS=["官网","内推","猎头","校园","招聘平台"]`。任何其他订单都不使用该数据分布与种子。
3. **专属规格与契约**：`task/docs/FUNNEL_SPEC.md` v1.0；测试接口 `window.__funnel`（reset/setFilters/step/snapshot）；
   快照 schema（filters/kpis/stages/trends/channels/table/tick）；DOM 契约（`#funnel-svg`/`.funnel-bar[data-stage]`、
   `#kpi-applied-v` 等 4 个 KPI、`#trend-svg`、`#channel-svg`、`#detail-table`、`#tooltip`、`.dept-chip[data-dept]`、
   `#channel-select`、`#month-from/#month-to`）；持久化键 `tidehr_filters_v1`；装饰相位公式 `(tick+i)%6==0`。
4. **专属判分体系**：`verifier/oracle.py`（独立 Python 实现）+ `goldens.json`（16 场景）+ `run_verifier.py`（60 项：
   Q28/V14/F12/S6）+ 判别变体 ALT/S1–S9 + 14 个变异体，全部为本订单原创。
5. **专属数值**：默认 KPI `applied=4000, hired=201, overallConv=5.025, active=604`；阶段人数 `[4000,2870,1569,726,250,201]`。

## 3. 不重复核查

- 队列内其他 Visual Coding 订单若存在，其题材（如网页游戏/太空射击/其他数据看板）、命名、数据表、PRNG 参数、
  快照 schema、DOM id、持久化键与配色均与本题不同；本题不引用、不复用任何其他订单的题面、数据或代码。
- 本题所有文件为本次订单从零创建（`solution/reference/`、`verifier/`、`task/`、`tools/`、rubric、日志）；
  `task/data/funnel-data.json` 与 `solution/reference/js/data.js` 由 `tools/gen_assets.py` 程序化生成，生成参数（种子 11122、
  权重表、通过概率表）为本题专属。

## 4. 结论

本题（招聘漏斗 · Visual Coding 数据看板 · 专家 · #02310）为 ClawHunt 订单 #11122 专属原创题目，属指定场景与题型，不与其他单重复。
