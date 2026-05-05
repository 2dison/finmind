# 回测功能增强设计

> 日期：2026-05-05  
> 状态：已确认设计，待实施计划  
> 目标：把现有简化回测升级为可验证 FinMind 历史 AI 信号表现的轻量回测系统。

## 1. 背景

FinMind 当前已经具备基础回测入口：

- `backtest/engine.py` 提供 `BacktestEngine.run_from_records()` 和 `run_from_db()`。
- `main.py` 提供 `python main.py backtest` CLI。
- `storage.models.BacktestResult` 和 `BacktestRepository` 提供结果存储基础。
- `tests/test_backtest/test_engine.py` 覆盖了基础指标字段和空记录场景。

现有能力更像“基于历史分析记录的简化模拟”：默认价格不足时会使用假设价格，交易规则固定，输出以核心指标为主，缺少真实价格加载、交易明细、收益曲线、报告导出、CSV 输入和清晰的扩展边界。

本次增强不做完整量化平台，而是先服务 FinMind 的核心问题：历史 AI 分析信号是否具备可回测、可解释、可复盘的表现。

## 2. 目标与非目标

### 2.1 目标

- 默认基于本地数据库中的历史 AI 分析记录回测。
- 支持 CSV 输入，方便没有本地历史数据库的用户试用。
- 使用真实历史价格生成交易，而不是依赖默认假设价格。
- 支持简单可配置的交易规则：固定持有期、信号反转、止盈止损。
- 输出 CLI 指标表、Markdown 报告、交易明细和收益曲线导出。
- 支持可选的买入持有基准对比。
- 保持现有 `BacktestEngine` 和 CLI 基本用法兼容。

### 2.2 非目标

- 不在第一阶段实现完整策略 DSL。
- 不实现复杂撮合系统、盘口级成交、融资融券和真实交易执行。
- 不引入 Web UI。
- 不强制数据库迁移；第一阶段优先使用 `metrics_json` 承载扩展结果。
- 不把 `SELL` 默认处理为空头交易；第一阶段默认跳过空头，可作为参数扩展。

## 3. 推荐方案

采用“分层回测核心，先服务 AI 信号”的方案。

保留当前 `BacktestEngine` 作为对外编排入口，但把内部职责拆分为更小的模块：

| 模块 | 职责 |
| --- | --- |
| `signal_loader` | 读取历史信号。默认从 `analysis_records` 读取，也支持 CSV 导入。 |
| `price_loader` | 读取历史价格。复用现有 `DataFetcherManager` 和 fetcher，后续可接缓存。 |
| `rules` | 将 `BUY/HOLD/SELL` 信号转换为交易计划，并处理持有期、信号反转、止盈止损。 |
| `portfolio` | 管理资金、仓位、交易、现金和权益曲线。 |
| `metrics` | 计算总收益、年化收益、最大回撤、夏普、胜率、平均持有天数等指标。 |
| `reporter` | 输出 CLI 表格、Markdown 报告、交易明细 CSV、收益曲线 CSV/JSON。 |
| `engine` | 编排上述模块，对外提供兼容入口。 |

核心数据流：

```text
DB / CSV 信号
    ↓
SignalLoader
    ↓
PriceLoader 补齐历史价格
    ↓
TradeRule 生成交易计划
    ↓
PortfolioSimulator 生成交易明细 + 权益曲线
    ↓
MetricsCalculator
    ↓
CLI / Markdown / CSV / JSON 输出
```

## 4. 用户使用方式

现有命令继续可用：

```bash
python main.py backtest --ticker 600519 --start 2024-01-01 --end 2024-12-31
```

新增或增强的典型用法：

```bash
# 多股票组合回测
python main.py backtest --tickers 600519,000858,300750 --start 2024-01-01 --end 2024-12-31

# CSV 输入
python main.py backtest --signals-file ./examples/signals.csv --prices-file ./examples/prices.csv

# 输出 Markdown 报告和数据文件
python main.py backtest --ticker 600519 --output markdown --output-dir ./results/backtests

# 使用交易规则参数
python main.py backtest --ticker 600519 --hold-days 10 --exit-rule signal_flip --take-profit 0.15 --stop-loss 0.08

# 开启基准对比
python main.py backtest --ticker 600519 --benchmark buy_hold
```

CLI 参数设计：

| 参数 | 含义 |
| --- | --- |
| `--ticker` / `--tickers` | 单只或多只股票。保留 `--ticker` 兼容现有命令，新增 `--tickers` 做组合回测。 |
| `--start` / `--end` | 回测区间。 |
| `--capital` | 初始资金，默认 `100000`。 |
| `--hold-days` | 固定持有天数，默认沿用当前 `5`。 |
| `--exit-rule` | 平仓规则：`fixed_days` / `signal_flip` / `mixed`。 |
| `--take-profit` / `--stop-loss` | 可选止盈止损比例。 |
| `--fee-rate` / `--slippage-rate` | 可选交易成本，默认 `0`。 |
| `--signals-file` | CSV 信号输入。 |
| `--prices-file` | CSV 价格输入。 |
| `--output` | `console` / `markdown` / `json`。 |
| `--output-dir` | 输出目录。 |
| `--export-trades` | 导出交易明细 CSV。 |
| `--export-equity` | 导出权益曲线 CSV/JSON。 |
| `--benchmark` | 可选：`none` / `buy_hold`。 |

默认体验保持简单：用户只提供 `--ticker --start --end` 即可跑通。高级参数不填时使用保守默认值。

## 5. 交易规则

第一阶段交易规则保持透明、可解释。

| 规则 | 设计 |
| --- | --- |
| 入场 | `BUY` 生成做多交易；`HOLD` 不交易；`SELL` 默认作为看空信号跳过，不模拟空头。 |
| 仓位 | 优先使用 `decision_json.position_size`；缺失时使用默认仓位 `5%`。 |
| 仓位上限 | 单笔仓位上限默认 `20%`，避免异常信号导致满仓。 |
| 固定持有 | `fixed_days` 按 `--hold-days` 到期平仓。 |
| 信号反转 | `signal_flip` 下，持仓遇到反向信号时提前平仓。 |
| 混合退出 | `mixed` 同时考虑固定持有期、信号反转、止盈止损，以最早触发者为准。 |
| 止盈止损 | 若配置 `--take-profit` / `--stop-loss`，在持有区间内按价格序列触发提前退出。 |
| 费用滑点 | 支持 `--fee-rate` 和 `--slippage-rate`，默认 `0`。 |
| 多股票组合 | 使用同一资金池。同一天多个信号时，按日期、ticker 排序并受可用现金和仓位上限约束。 |

交易明细需记录退出原因，例如 `fixed_days`、`signal_flip`、`take_profit`、`stop_loss`、`no_price`。

## 6. 输出设计

### 6.1 CLI 指标表

CLI 结果显示：

| 指标 | 示例 |
| --- | --- |
| 回测区间 | `2024-01-01 ~ 2024-12-31` |
| 初始/最终资金 | `100,000 -> 118,300` |
| 总收益 / 年化收益 | `+18.30% / +17.20%` |
| 最大回撤 | `-8.40%` |
| 夏普比率 | `1.21` |
| 胜率 | `56.25%` |
| 交易次数 | `32` |
| 平均持有天数 | `7.4` |
| 基准收益 | 开启 `--benchmark buy_hold` 时显示。 |

### 6.2 Markdown 报告

Markdown 报告包含：

1. 回测摘要。
2. 参数配置。
3. 核心指标表。
4. 基准对比。
5. 交易明细摘要。
6. 风险说明与数据限制。
7. 导出文件路径。

### 6.3 导出文件

| 文件 | 内容 |
| --- | --- |
| `backtest_summary.json` | 参数、指标、基准结果、导出文件路径。 |
| `trades.csv` | 每笔交易：ticker、入场/出场日期、价格、仓位、盈亏、退出原因。 |
| `equity_curve.csv` | 日期、总资产、现金、持仓市值、回撤。 |

## 7. 数据输入格式

### 7.1 信号 CSV

最低要求列：

| 列 | 说明 |
| --- | --- |
| `ticker` | 股票代码。 |
| `trade_date` | 信号日期，格式 `YYYY-MM-DD`。 |
| `action` | `BUY` / `HOLD` / `SELL`。 |
| `position_size` | 可选，仓位比例。 |
| `confidence` | 可选，信号置信度。 |

### 7.2 价格 CSV

最低要求列：

| 列 | 说明 |
| --- | --- |
| `ticker` | 股票代码。 |
| `date` | 交易日期，格式 `YYYY-MM-DD`。 |
| `close` | 收盘价。 |
| `open` / `high` / `low` / `volume` | 可选，后续用于更精细的止盈止损和分析。 |

如果 `prices-file` 缺失，系统默认通过现有 fetcher 拉取历史价格。

## 8. 错误处理

| 场景 | 处理方式 |
| --- | --- |
| 数据库没有历史信号 | CLI 提示先运行 `analyze` 生成历史记录，或使用 `--signals-file`。 |
| 找不到价格数据 | 跳过对应 ticker/date，并在报告中记录缺失数量；如果全部缺失则失败退出。 |
| 信号日期非交易日 | 使用下一个可用交易日作为入场日，并记录实际入场日。 |
| 参数冲突 | 例如同时指定 `--ticker` 和 `--tickers`，报错并提示只使用其中一个。 |
| CSV 格式错误 | 输出缺失列名和示例格式。 |
| 可选导出失败 | 主回测成功，但提示导出失败原因。 |

## 9. 兼容性

- 保留 `python main.py backtest --ticker 600519 --start ... --end ...`。
- 保留 `BacktestEngine.run_from_records()` 和 `run_from_db()`，内部逐步委托给新模块。
- 保留 `BacktestMetrics` 基础字段，通过 `details` 承载新增指标和导出信息。
- 暂不强制修改 `BacktestResult` 表结构；完整指标继续写入 `metrics_json`。
- README 中现有回测命令保持有效，并补充高级示例。

## 10. 测试计划

| 测试层级 | 覆盖内容 |
| --- | --- |
| 单元测试 | 信号加载、CSV 校验、交易规则、止盈止损、回撤和夏普计算。 |
| 引擎测试 | 用固定 mock 信号和价格跑完整回测，断言交易数、最终资金、退出原因。 |
| CLI 测试 | 默认 DB 入口、CSV 入口、Markdown 输出、参数冲突。 |
| 回归测试 | 保证现有 `test_backtest_from_records_*` 继续通过。 |
| 边界测试 | 空信号、空价格、非交易日、全部 HOLD、仓位超上限、价格为 0。 |

## 11. 分阶段交付

### 阶段 1：可用的 AI 信号回测

- 拆分核心模块。
- 数据库信号 + fetcher 价格。
- 基础 CSV 输入：支持 `signals-file` 和 `prices-file` 的最低字段集。
- 固定持有期、信号反转、止盈止损。
- CLI 指标表。
- Markdown 报告。
- `trades.csv` 和 `equity_curve.csv` 导出。
- 基础测试与现有测试兼容。

### 阶段 2：基准和报告增强

- `buy_hold` 基准对比。
- 更完整的 summary JSON。
- README 示例和样例 CSV。
- 回测结果保存到 `BacktestResult`。
- 报告中补充数据缺失统计和参数摘要。

### 阶段 3：规则策略扩展

- 新增规则策略入口，例如均线、RSI、突破等。
- 策略注册接口。
- 多策略对比报告。
- 更细粒度的费用、滑点和组合约束。

## 12. 风险与约束

- 历史 AI 信号数量不足时，回测结论不具备统计意义，报告需要明确提示。
- 不同数据源的复权、停牌、缺失交易日处理可能导致结果差异。
- 第一阶段默认不做空，`SELL` 只作为退出或看空信号处理。
- 本项目仅供学习和研究，不构成投资建议；回测结果不代表未来收益。

## 13. 验收标准

- 现有 `python main.py backtest --ticker 600519 --start ... --end ...` 仍可运行。
- 有真实价格数据时，不再依赖默认假设价格完成主要计算。
- CLI 能展示核心绩效指标。
- Markdown 报告和交易明细、权益曲线导出可生成。
- CSV 信号输入和数据库信号输入路径均有测试覆盖。
- 现有回测测试继续通过，并新增关键边界测试。
