# THIRD-PARTY.md — 第三方内容清单

**交付题包（`task/`、`solution/reference/`、`verifier/`、`tools/`、`rubric.*`、文档）不包含任何第三方代码、素材、字体、图片或数据。**

| 类别 | 是否使用 | 说明 |
|---|---|---|
| 前端框架 / 图表库（React、Vue、D3、ECharts 等） | 否 | 纯原生 HTML/CSS/JS + SVG DOM API，零依赖、零构建步骤 |
| npm 包 / 构建工具 | 否 | 无 `package.json`、无 `node_modules`、无打包器 |
| 外部字体 | 否 | 使用系统字体栈（Segoe UI / Microsoft YaHei / system-ui / sans-serif） |
| 图片 / 图标 / 设计素材 | 否 | 页面图形全部由 SVG/DOM/CSS 绘制；无位图素材 |
| 外部 CDN / 网络请求 | 否 | 页面仅加载同源静态文件（判分 S02 验证：外部请求 0） |
| 第三方数据 / 真实招聘数据 | 否 | 全部为固定种子 11122 合成数据（`tools/gen_assets.py` 生成，无 PII） |
| 开源许可证文本 | MIT | 本项目自身采用 MIT + AI 训练/评测/改写授权（见 `LICENSE`） |

## 判分环境依赖（不随包分发、不进入交付站点）

| 组件 | 版本（本机实测） | 用途 | 许可 |
|---|---|---|---|
| Python | 3.12.10 | 判分器 / 工具脚本 | PSF License |
| Playwright（Python） | 1.66.1 | 无头驱动系统 Chrome 做黑盒/像素检查 | Apache-2.0 |
| Pillow | 13.0.0 | 截图统计与 PNG 证据 | MIT-CMU (HPND) |
| Node.js | v22.23.2 | 参考成品 `tests/engine.test.js` 与构建期交叉校验 | MIT |
| Google Chrome | 159.0.8154.113（系统已安装） | 判分用真实浏览器 | 专有（仅本机判分使用，不随包分发） |

结论：题包交付物可匿名取回、离线运行、无第三方授权负担。
