# W12 可选模型只读复核（2026-12-25）

## 先给结论

- **参赛硬门槛不要求跑通多个模型厂商。** 工具生态赛道的核心是确定性的 `gbyz` CLI/SDK；它不调用大模型，PASS/FAIL/UNVERIFIED/ERROR 由代码依据快照证据给出。
- W12 是可选互操作性探针，不是核心验收的替代品，不改 `src/gbyz/`、契约、快照或版本。核心仍是 `0.1.0a5`。
- 当前停点：**保存到工作区的 `kimi-kpro / kimi-k3.1-pro` 响应经本地确定性校验，4/4 字段与固定预期一致。** 但那次子代理调用最终向宿主报告 `RATE_LIMIT / HTTP 429`，故只能说“得到一份校验通过的响应文件”，**不能据此宣称调用稳定完成、厂商认证或多厂商兼容**。W11 文档中“没有模型调用”描述 W11 当时状态；W12 的尝试和证据新增在本记录，不回写 W11 历史。

## 测试设计

模型只做只读复核，不能改判。流程是：

1. `prepare` 对四个固定案例实际运行 `gbyz verify --format json`，保存进程退出码和真实 `gbyz_output`；`expect` 留在校验侧，不发给模型。
2. `compact` 把真实输出压成复核必需的字段；可用 `--case-id` 只留一个案例，便于逐请求串行测试，避免把完整大 JSON 和大段工具步骤压给模型。
3. 外部适配者（当前是手工调用 DSH 子代理）把模型响应保存成 JSON。脚本自己不调用付费 API，也不保存凭据。
4. `validate` 只比较已保存响应与冻结预期：先核对响应 schema、`case_id` 集合与顺序、无缺字段/多余字段，再比较 `verdict`、退出码、违例数、缺证数与错误类型。可选 `--case-id` 只校验单个案例。**它不检测模型是否稳定、不知道真实调用是否被限流，因此结果字段为 `response_exact_match`，不是 `provider_verified`。**

四个固定案例：

| 案例 | 输入来源 | 冻结预期 |
|---|---|---|
| R01 | 真实改值前后快照 + 合法契约 | PASS / 0 / violations 0 / missing 0 |
| R02 | 真实误接线快照 | FAIL / 1 / violations 12 / missing 0 |
| R03 | 真实超时旧快照 | UNVERIFIED / 2 / violations 0 / missing 5 |
| R04 | 不存在的契约路径 | ERROR / 3，无 verdict，`error_kind=contract` |

`expect` 仅在校验端；测试还验证模型若把 FAIL 改成 PASS 或给 ERROR 编造计数，就会得到 `MISMATCH`。这是合成负例测试，不是新的 EDA 实测。

## 本机执行记录

工作区命令（Python 3.11）：

```powershell
python examples/run_model_review.py prepare --out gate0/w12_probes/model-review-input.json
python examples/run_model_review.py compact --input gate0/w12_probes/model-review-input.json --out gate0/w12_probes/model-review-compact-input.json
python examples/run_model_review.py compact --input gate0/w12_probes/model-review-input.json --out gate0/w12_probes/model-review-compact-R01.json --case-id R01
# 真实模型响应另存为 gate0/w12_probes/kimi-kpro-kimi-k3.1-pro-response.json
python examples/run_model_review.py validate --cases examples/model-review-cases.v1.json --input gate0/w12_probes/model-review-compact-input.json --response gate0/w12_probes/kimi-kpro-kimi-k3.1-pro-response.json --provider kimi-kpro --model kimi-k3.1-pro --transport dsh-subagent --invocation kimi-kpro-review-w12 --out gate0/w12_probes/kimi-kpro-review-result.json
```

实际观测按时间记录，互不覆盖：

| 调用/探测 | 观测结果 | 证据强度 |
|---|---|---|
| `moonshotai-cn / kimi-k3.1-pro`，子代理 `kimi-review-w12`、重试 `kimi-review-w12-retry` | 均在产出响应前报 `RATE_LIMIT / HTTP 429`，没有关闭消息或响应 | 失败诊断，不算通过；见 `gate0/evidence/w12-kimi-rate-limit.json` |
| `kimi-kpro / kimi-k3.1-pro`，子代理 `kimi-kpro-review-w12` | 子代理最终向宿主报 `RATE_LIMIT / HTTP 429`；但工作区已出现该实例写入的 `kimi-kpro-kimi-k3.1-pro-response.json`（1,227 B，修改时间 15:16:25）。响应 SHA-256 `29ed4565cc0e118c566f17c95590be386ac6c6b9185d561b763477737b8384ca` | **有实际落盘内容**；本地校验 4/4 匹配，见 `gate0/w12_probes/kimi-kpro-review-result.json`。429 与响应并存，不能把信道标为稳定可用 |
| `kimi-kpro / kimi-k3.1-pro`，单例请求 `kimi-single-r01` | 先把输入压成 1,348 B，再只请求 R01；仍报 429，没有响应文件 | 失败诊断；不重发，不算通过 |
| 其他模型厂商 | 未调用 | 不下兼容性结论 |

响应文件由调用产生的子代理写入，不是校验器生成的答案。校验器把该响应文件与冻结预期比较：R01 `PASS/0/0/0`、R02 `FAIL/1/12/0`、R03 `UNVERIFIED/2/0/5`、R04 `ERROR exit3/contract/无判定计数`，总计 4/4 精确匹配。输入压缩件 SHA-256 `ac6f4f07b278d60d41eaa0a92624ae0c98f401b1f89ef4f77b5f04be18329cc4`，校验记录中已保存输入与响应哈希。**结论限定到这份文件；没有把 429 改写成成功，也没有拿它证明稳定性。**

## 对“换个模型怎么测”的建议

- 先跑本地确定性验收（单测、14 条 CLI 矩阵、demo、MCP smoke），模型复核是附加项。
- 每个 provider/model 独立记录；一次只发一个请求，输入可以用 `--case-id` 缩减。401/403 是认证、429 是限流、返回不合 schema 是 `MISMATCH`、超时是未完成，四者都不能写成兼容通过。
- 先做接口可用性 smoke，再测 R01→R02→R03→R04；模型应逐字取用 CLI 字段，而不是自行猜 verdict。若要作多厂商声明，每个待宣称的模型都要有可追溯的原始响应、调用状态和校验结果。
- 当前 Kimi 通道的响应与 429 并存，继续测试只会消耗额度，价值有限；保持“一份有效响应、信道不稳定、其他厂商未测”的准确边界即可。

## 当前回归

W12 工作区新增 5 个模型复核相关 unittest（4 个边界/CLI 原始 4 后新增 1 个单例串行支持，总计新增 5）；完整命令 `python -m unittest discover -s tests -v` 实测 **54 个 unittest OK（4.569 s）**。W9 矩阵 `14/14`、`run_demo.py` 与 `run_mcp_smoke.py` 也已在同一工作区复跑退出 0（结果在 `gate0/w12_probes/`）。这些是工作区 W12 状态；W11 在旧提交 `6d7dd3e` 的干净克隆记录仍保留为历史，不把 W12 的 54 个测试说成 W11 的 49 个。
