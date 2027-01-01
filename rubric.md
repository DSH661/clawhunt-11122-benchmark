# rubric.md — 验收 rubric（#11122 TideHR 招聘漏斗数据看板 · 招聘漏斗 · 专家 · #02310）

> 每条为**是/否**判定：全部为「是」= 通过；任一「否」= 不通过。「自动检查」列对应 `verifier/report.json` 的 check id（`verifier/run_verifier.py` 实测）。
- 条目总数：**60**（视觉 V 14、功能 F 12、定量 Q 28、冒烟/确定性 S 6）
- 基线：`task/starter/` **5/60 FAIL**（仅 V05、V10、V13、S02、S03 通过）；`solution/reference/` **60/60 PASS**；ALT 第二套正确实现 **60/60 PASS**；偷懒变体 S1–S9 全部 FAIL 且命中 must_fail（见 `verifier/discrimination-report.json`）；变异测试 14/14 KILLED（见 `verifier/mutation-report.json`）
- 题包自检：`python tools/check_package.py --no-write` → `4/4 parts present` + `manifest: ok`

## 视觉（V01–V14）

| ID | 判定条件（是/否） | 判定方法 | 阈值 | 证据 | 自动检查 |
|---|---|---|---|---|---|
| V01 | #funnel-svg 存在且恰好 6 个 .funnel-bar（data-stage=0..5），每个条含 w>0、h>0 的 rect，文字含对应阶段名 | 读取 SVG DOM 结构、rect 几何与 textContent | bars=6；stages=[0,1,2,3,4,5]；6 个 rect 均有正宽高；6 个标签含阶段名 | verifier/report.json V01 | V01 |
| V02 | 漏斗条宽度随人数单调不增，人数严格下降时宽度也严格下降（相等时允许相等） | 读取每条的 人数N 文本与 rect.width 并逐对比较 | ∀i: widths[i] ≥ widths[i+1]；counts 严格下降 ⇔ widths 严格下降 | verifier/report.json V02 | V02 |
| V03 | 漏斗条宽度按 40%–100% 比例映射：最宽条 ratio=1，最后一条 ratio=0.4+0.6*(count_last/max) | 取 rect.width 最大值归一后与公式比较 | \|ratio0−1.0\|<0.02 且 \|ratioLast−expected\|<0.03 | verifier/report.json V03 | V03 |
| V04 | 4 张 KPI 卡的值节点（#kpi-applied-v / #kpi-hired-v / #kpi-overall-v / #kpi-active-v）可见且文本非空 | evaluate getBoundingClientRect + 父级 computedStyle + textContent | 4/4：w>0、h>0、txt.strip() 非空、display/visibility 可见 | verifier/report.json V04 | V04 |
| V05 | 1440×900 整页截图非纯色（内容已渲染） | Playwright screenshot + Pillow 灰度标准差与缩小后颜色数统计 | std>5 且 colors>15（另要求 colors 统计自 160×100 缩略图） | verifier/evidence/v05-kpi-1440.png；verifier/report.json V05 | V05 |
| V06 | 标题/面板标题/KPI 数值/KPI 标签文字对比度 ≥ 4.5:1 | 读取 computedStyle 前景色与逐级背景色，按 WCAG 相对亮度公式计算对比度 | #page-title、.panel-title、.kpi-value、.kpi-label 全部 ≥4.5 | verifier/report.json V06 | V06 |
| V07 | 趋势图 #trend-svg 含 12 个月数据点（data-month=1..12）与折线 .trend-line | 读取 SVG 内 .trend-dot/.trend-zero 的 data-month 与 path 存在性 | dots=12；months 排序后==1..12；hasPath=true | verifier/report.json V07 | V07 |
| V08 | 渠道对比 #channel-svg 含 5 个 .channel-bar，data-channel 按固定顺序=官网/内推/猎头/校园/招聘平台 | 读取每条的 data-channel 列表 | n=5 且 names==CHANNELS | verifier/report.json V08 | V08 |
| V09 | 明细表 #detail-table 恰好 6 列且 tbody 至少 1 行数据 | 统计 thead th 数量与 tbody tr 数量 | cols=6 且 rows≥1 | verifier/report.json V09 | V09 |
| V10 | 1440×900 视口下页面无横向溢出 | evaluate documentElement.scrollWidth 与 innerWidth | scrollWidth ≤ innerWidth+1 | verifier/report.json V10 | V10 |
| V11 | 800×800 窄屏（单列布局）无横向溢出 | evaluate scrollWidth/innerWidth 与 #kpi-panel/.grid 宽度 + 截图 v11-narrow-800.png | scrollWidth ≤ innerWidth+1 且 grid.width ≤ innerWidth+1 | verifier/evidence/v11-narrow-800.png；verifier/report.json V11 | V11 |
| V12 | tooltip 容器 #tooltip 存在（初始 hidden） | evaluate getElementById('tooltip') 与其 hidden 属性 | 元素存在 | verifier/report.json V12 | V12 |
| V13 | 明细表结果标签文案与样式类一致：已入职→hired、已淘汰→rejected、进行中→active | 遍历 #detail-tbody tr 内 .tag 的 textContent 与 classList | bad=0 | verifier/report.json V13 | V13 |
| V14 | #page-title 文本含「招聘漏斗」且页脚 .page-foot 存在 | 读取 #page-title 与 .page-foot 的 textContent | title 含「招聘漏斗」且 foot 非空 | verifier/report.json V14 | V14 |

## 功能（F01–F12）

| ID | 判定条件（是/否） | 判定方法 | 阈值 | 证据 | 自动检查 |
|---|---|---|---|---|---|
| F01 | 点击部门 chip「研发」→ 该部门取消选中，KPI 与聚合更新 | 真实点击 .dept-chip[data-dept=研发]，读取 snapshot 与 KPI DOM | departments==[产品,设计,市场,职能]、applied<4000、DOM 文本==applied | verifier/report.json F01 | F01 |
| F02 | 再次点击「研发」→ 恢复全选，applied=4000 | 再次真实点击同一 chip 并读取快照 | departments==DEPTS 且 applied==4000 | verifier/report.json F02 | F02 |
| F03 | 渠道下拉选「内推」（referral）→ 完整快照与独立 oracle 一致 | select_option #channel-select=referral，与 ORACLE.snapshot 逐字段 deep-equal | 字段差异=0（含渠道对比仍为全量口径） | verifier/report.json F03 | F03 |
| F04 | 月份输入 3–6 → 在 referral 基础上聚合与独立 oracle 一致 | fill #month-from=3、#month-to=6 并触发 change，逐字段比对 oracle | 字段差异=0 | verifier/report.json F04 | F04 |
| F05 | 点击「一面」漏斗条 → selectedStage=2、table.stage=2、明细标题含「一面」 | 真实点击 .funnel-bar[data-stage=2]，读取 snapshot 与 #detail-title | 三条件同时成立 | verifier/report.json F05 | F05 |
| F06 | 再次点击同一漏斗条 → 取消下钻 | 再次点击同一 bar，读取 snapshot | selectedStage is null 且 table.stage==0 | verifier/report.json F06 | F06 |
| F07 | 点击「投递月份」表头 → 排序在 asc/desc 间切换 | 两次点击 #detail-table th[data-sort=month] 并读取 filters.sort | s1={month,asc} 且 s2={month,desc} | verifier/report.json F07 | F07 |
| F08 | 筛选状态写入 localStorage 并在刷新后自动恢复 | 调用 FunnelInput.applyPartial({设计,campus,[4,8]}) → reload → 比对刷新前后快照 | 快照差异=0 且恢复后 departments==[设计] | verifier/report.json F08 | F08 |
| F09 | 部门 chip 支持键盘：聚焦「产品」后 Enter 切换取消/恢复 | focus + keyboard.press('Enter') 两次并读取快照 | 第一次不含「产品」，第二次含「产品」 | verifier/report.json F09 | F09 |
| F10 | 按 Escape 清除全部筛选恢复默认 | setFilters 市场/2–3 后按 Escape 并读取快照 | departments==DEPTS 且 months==[1,12] | verifier/report.json F10 | F10 |
| F11 | 鼠标悬停漏斗条（投递）显示 tooltip，文本含阶段名与人数 | hover .funnel-bar[data-stage=0]，读取 #tooltip hidden 与 textContent | hidden=false 且文本含「投递」与「人数」 | verifier/report.json F11 | F11 |
| F12 | tick 驱动装饰相位：step(1) 高亮第 6 条、step(2) 高亮第 4 条、step(3) 高亮第 1 条 | 依次 __funnel.step(1)/step(2)/step(3)，读取 .bar-shape 的 phase-active 布尔数组 | d1[5]=true & d1[1]=false；d2[3]=true & d2[5]=false；d3[0]=true & d3[3]=false | verifier/report.json F12 | F12 |

## 定量 — 独立 Python oracle 零容差（Q01–Q28）

| ID | 判定条件（是/否） | 判定方法 | 阈值 | 证据 | 自动检查 |
|---|---|---|---|---|---|
| Q01 | goldens 场景 Q01：reset 默认状态（全部门/全渠道/1-12月/无下钻） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q01 | Q01 |
| Q02 | goldens 场景 Q02：只看「研发」部门 —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q02 | Q02 |
| Q03 | goldens 场景 Q03：「研发」+「产品」 —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q03 | Q03 |
| Q04 | goldens 场景 Q04：渠道=内推（referral） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q04 | Q04 |
| Q05 | goldens 场景 Q05：月份 3..6 —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q05 | Q05 |
| Q06 | goldens 场景 Q06：渠道=校园 + 月份 9..10（秋招） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q06 | Q06 |
| Q07 | goldens 场景 Q07：单月 7 —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q07 | Q07 |
| Q08 | goldens 场景 Q08：空态：部门=[]  —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q08 | Q08 |
| Q09 | goldens 场景 Q09：下钻「一面」（stage=2） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q09 | Q09 |
| Q10 | goldens 场景 Q10：下钻「入职」（stage=5） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q10 | Q10 |
| Q11 | goldens 场景 Q11：reset 幂等（与 Q01 相同） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q11 | Q11 |
| Q12 | goldens 场景 Q12：组合：研发+市场、招聘平台、4..9 月 —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q12 | Q12 |
| Q13 | goldens 场景 Q13：渠道对比全量（部门=产品） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q13 | Q13 |
| Q14 | goldens 场景 Q14：趋势 12 个月（默认） —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q14 | Q14 |
| Q15 | goldens 场景 Q15：tick 步进：step(7) 后 snapshot —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q15 | Q15 |
| Q16 | goldens 场景 Q16：非法筛选防御：未知渠道/越界月份/非法阶段 —— 通过 window.__funnel 执行 reset/setFilters/step 后快照与独立 Python oracle 逐字段零容差一致（先复核 goldens 与 oracle 一致） | run_verifier 先用 verifier/oracle.py 重算期望并核对 goldens.json，再在浏览器单次 evaluate 内同步执行 OPS_JS，逐字段 deep-equal | 字段差异数=0（数值 float 精确相等；int/float 按数值比较；bool 严格；null 对应 null） | verifier/report.json Q16 | Q16 |
| Q17 | 排序 id 升序与独立 oracle 一致（仅比较 table） | setFilters 后与 ORACLE.snapshot 的 table 子对象逐字段 deep-equal（含 50 行上限、平局按 id 升序） | table 字段差异数=0 | verifier/report.json Q17 | Q17 |
| Q18 | 排序 month 降序与独立 oracle 一致（仅比较 table） | setFilters 后与 ORACLE.snapshot 的 table 子对象逐字段 deep-equal（含 50 行上限、平局按 id 升序） | table 字段差异数=0 | verifier/report.json Q18 | Q18 |
| Q19 | 排序 stage 升序与独立 oracle 一致（仅比较 table） | setFilters 后与 ORACLE.snapshot 的 table 子对象逐字段 deep-equal（含 50 行上限、平局按 id 升序） | table 字段差异数=0 | verifier/report.json Q19 | Q19 |
| Q20 | 明细表上限 50 行且 total=4000 | 默认筛选下读取 snapshot.table | total==4000 且 len(rows)==50 | verifier/report.json Q20 | Q20 |
| Q21 | KPI 与阶段人数恒等：applied=stages[0].count、hired=stages[5].count 且 applied=4000 | 默认快照读取 kpis 与 stages | 三等式同时成立 | verifier/report.json Q21 | Q21 |
| Q22 | 漏斗 6 阶段人数单调不增 | 默认快照读取 stages[].count | len(stages)==6 且 ∀i stages[i].count ≥ stages[i+1].count | verifier/report.json Q22 | Q22 |
| Q23 | 转化率展示格式：前 5 段匹配 ^\d+\.\d%$，末阶段为「—」 | 默认快照读取 stages[].convText | 正则全部匹配且 stages[5].convText=='—' | verifier/report.json Q23 | Q23 |
| Q24 | convText 与 r3 数值的 r1 展示一致（JS toFixed 语义） | 对每个 stage 用 oracle.conv_text(conv) 复算并比较（null→—） | 6 段全部相等（len(stages)==6 且逐段相等） | verifier/report.json Q24 | Q24 |
| Q25 | 快照 schema 键集合与类型符合规格 §7 | 默认快照逐层取 Object.keys 排序比较 | 顶层 7 键、kpis 4 键、filters 5 键、stages 4 键、trends 3 键、channels 4 键、rows 7 键全部精确匹配 | verifier/report.json Q25 | Q25 |
| Q26 | 非法筛选输入按规格防御：未知渠道→all、月份[0,99]→[1,12]、selectedStage=42→null、非法 sort→id asc | setFilters 非法值后读取 snapshot.filters | channel=='all'、months==[1,12]、selectedStage is None、sort=={id,asc} | verifier/report.json Q26 | Q26 |
| Q27 | snapshot().filters 反映 setFilters 变更（设计 / 月份 2–5） | setFilters({departments:['设计'],months:[2,5]}) 后读取 filters | departments==['设计'] 且 months==[2,5] | verifier/report.json Q27 | Q27 |
| Q28 | 空部门集合的空态：所有计数 0、转化率 null、展示 —、明细 0 行 | setFilters({departments:[]}) 后读取 kpis/stages/table | applied=0,hired=0,overallConv=null,active=0,stages[0].conv=null,convText='—',table.total=0,rows=[] | verifier/report.json Q28 | Q28 |

## 冒烟 / 确定性（S01–S06）

| ID | 判定条件（是/否） | 判定方法 | 阈值 | 证据 | 自动检查 |
|---|---|---|---|---|---|
| S01 | 全流程 0 控制台错误 / 页面异常 / 请求失败 | 监听 console(error)/pageerror/requestfailed，执行 setFilters 与真实点击漏斗条 | errors 列表长度=0 | verifier/report.json S01 | S01 |
| S02 | 零外部网络请求（全部同源） | 监听 request，重载页面后过滤非本源 URL | external=[] | verifier/report.json S02 | S02 |
| S03 | 源码不含确定性禁用 API：Math.random / Date.now / new Date( / performance.now / crypto 随机 | 静态扫描目标目录全部 .js（去注释后逐 token 匹配） | hits=[] | verifier/report.json S03 | S03 |
| S04 | window.__funnel 接口完整：reset/setFilters/step/snapshot 均为 function | evaluate typeof 四个方法 | present=true 且 4 个均为 function | verifier/report.json S04 | S04 |
| S05 | 页面级确定性：同一操作序列（reset → setFilters 研发+职能/jobboard/3–11 → step 4）刷新前后两次快照逐字节一致 | 执行序列两次（中间 reload），JSON.stringify(sort_keys) 比较 | a==b（记录长度） | verifier/report.json S05 | S05 |
| S06 | file:// 协议双击 index.html 离线可运行 | page.goto(file://.../index.html) 后读取 snapshot | kpis.applied==4000 | verifier/report.json S06 | S06 |

