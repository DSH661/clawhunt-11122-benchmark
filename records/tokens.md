# tokens.md — 规模与耗时记录（#11122）

> 本机构建/判分脚本不产生 LLM token 计量；本文件不做字符数估算，只记录可复核的真实字节数与耗时。
> 机器可读：`records/tokens.json`。

## LLM token

- 独立 LLM 模型试做：**未执行**（v1 如实披露，无 token 数据）。
- 参考成品/判分器/工具脚本均为本地生成与本地运行，无 API token 消耗记录。

## 真实产物规模

| 项 | 实测值 |
|---|---|
| 合成数据记录数 | 4000 |
| `task/data/funnel-data.json` | 363,766 B |
| 参考成品 | 9 文件 / 411,037 B |
| 参考成品站点代码 | 995 行（index 97 + css 166 + engine 298 + render 235 + input 150 + main 49） |
| `verifier/goldens.json` | 189,918 B（16 个场景） |
| `solution/reference-solution.patch` | 413,952 B（9 文件 diff，git apply 逐字节一致） |
| `rubric.json` / `rubric.md` | 60 条；30,462 B / 20,061 B |

## 真实耗时（秒）

| 任务 | 耗时 |
|---|---|
| `run_verifier.py --target solution/reference` | 7.4 s |
| `run_verifier.py --target task/starter`（缺元素等待超时） | 304.7 s |
| `check_discrimination.py`（10 变体） | 72.2 s |
| `mutate_tests.py`（14 变异体） | 103.0 s |
