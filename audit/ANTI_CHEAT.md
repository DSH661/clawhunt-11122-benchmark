# 反作弊审计（ANTI_CHEAT）— #11122 / 题号 #02310

## 1. 判分独立性

- `verifier/` 不 import 被测站点代码：`run_verifier.py` 以 `ThreadingHTTPServer` 静态服务目标目录，用 Playwright 驱动系统 Chrome 无头黑盒加载页面，
  仅通过公开测试接口 `window.__funnel`（规格 §6）、DOM/SVG 结构、真实事件与截图取证。
- 期望值来自**另一门语言从零实现**的 `verifier/oracle.py`（纯标准库，不引用 `solution/reference/js/engine.js`，无 `subprocess`、无参考 JS 代码）；
  `goldens.json` 只是 oracle 的序列化缓存，`run_verifier.py` 每个 Q 场景运行前都先用实时 oracle 复算并核对 goldens，篡改 goldens 会被当场判失败（变异体 M14）。
- 所有数值比较零容差（`snap_diff` 逐字段 deep-equal，int/float 精确相等，bool/null 严格对应）；`r3`/`toFixed(1)` 语义由 oracle 独立复刻。

## 2. 冻结文件与素材

- `task/data/funnel-data.json` 与 `task/docs/FUNNEL_SPEC.md` 为冻结输入：参考成品 `js/data.js` 必须与其同 JSON 文本
  （`tools/gen_assets.py --check` 逐字节校验）；解题者被禁止修改 `task/data/` 或 `verifier/`（`TASK.md §8`）。
- 全部数据为固定种子 `mulberry32(11122)` 合成的 4000 条记录，无真实生产数据、无 PII、无凭证、无第三方素材（`SOURCES.md`、`THIRD-PARTY.md`）。

## 3. 确定性硬约束扫描（S03）

- `run_verifier.py` 的 `scan_forbidden()` 对目标目录全部 `.js` 文件去注释后静态扫描
  `Math.random`、`Date.now`、`new Date(`、`performance.now`、`crypto.getRandomValues`、`crypto.randomUUID`，命中即判 S03 失败；
- 运行时另有 S05 页面级确定性（同一操作序列刷新前后两次快照逐字节一致）与 S06 `file://` 离线运行检查；
- 变异体 M12（渲染层引入 `Math.random`）被 S03 杀死；判别变体 S6 同样被 S03 杀死。

## 4. 判别套件（偷懒/错误实现必须失败）

`verifier/check_discrimination.py` 在 `solution/reference` 副本上应用 `verifier/variants/<id>/variant.json`，跑完整 60 项并断言：
- **ALT**（闭包/状态对象式第二套正确实现，替换 `js/engine.js`）：**60/60 PASS**；
- **S1–S9** 全部 **FAIL** 且命中各自 `must_fail`、不破坏 `must_pass`（真实结果见 `verifier/discrimination-report.json`、`logs/discrimination.log`）：
  S1 忽略部门筛选 53/60；S2 阶段人数非累计 39/60；S3 r3 精度 2 位 43/60；S4 下钻失效 59/60；S5 渠道对比口径错 55/60；
  S6 渲染用 Math.random 59/60；S7 不持久化 59/60；S8 无 tick 相位 59/60；S9 窄屏溢出 59/60。

## 5. 变异测试（判分器自身的有效性）

`tools/mutate_tests.py` 注入 14 个变异体（M01–M12 修改参考实现；M13 篡改 oracle.py 的 r3；M14 篡改 goldens.json 的期望值），
逐个运行官方 `verifier/run_verifier.py` 并断言全部 KILLED：**14/14 killed**（`verifier/mutation-report.json`、`logs/mutation.log`）。

## 6. 偷懒/伪造手法的针对性拦截

| 作弊/偷懒手法 | 被哪些检查拦截 |
|---|---|
| 把 `snapshot()` 写成常量或只硬编码默认态 | Q02–Q16、Q17–Q19、Q26–Q28（16 goldens + 12 附加场景零容差）；F01–F04、F08 |
| 只做默认数据、忽略筛选 | S1 变体（Q02/Q03/Q08/Q12/Q28/F01 失败） |
| 阶段人数用精确分布/错误口径 | S2 变体（Q01/Q21/V02 失败）；M02 |
| 舍入精度不符（2 位小数或四舍五入差异） | S3 变体（Q01/Q02/Q04/Q15 失败）；M01 |
| 渠道对比跟随渠道筛选 | S5 变体（Q04/Q06/Q12/F03 失败）；M04 |
| 无下钻 / 无排序 / 无持久化 / 无键盘 | S4、S7、F05–F10；M08、M09 |
| 用 `Math.random`/系统时间伪造随机性 | S03 静态扫描 + S05 页面确定性；S6 变体、M12 |
| 修改判分器/期望/数据 | M13/M14 元变异被 oracle 复核杀死；`task/data` 由 `gen_assets.py --check` 冻结 |
| 窄屏溢出 / 对比度不足 | V06、V10、V11；S9 变体、M11 |

## 7. 试做与基线（如实记录）

- 空提交基线：`task/starter/` **5/60 FAIL**（仅 V05、V10、V13、S02、S03 通过；`verifier/starter-report.json`、`logs/verifier-starter.log`）；
- 参考成品：`solution/reference/` **60/60 PASS**（`verifier/report.json`、`logs/verifier-reference.log`）；
- 本 v1 未运行独立 LLM 模型试做（详见 `trial/TRIAL.md` 与 `trial/trial.json`，如实披露；如买家在 rework 要求可补充隔离沙箱真实试做与 transcript 扫描）。
