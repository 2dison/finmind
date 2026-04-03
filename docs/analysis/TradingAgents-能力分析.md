# TradingAgents 能力分析

> **免责声明**：本项目仅供学术研究，不构成任何投资建议，不执行真实交易。

---

## 1. 项目定位

TradingAgents 是由 Tauric Research 开发的**多智能体 LLM 金融交易研究框架**。其核心理念是将真实交易团队的工作模式映射为 AI Agent 协作流程：分析师负责信息采集与报告，研究员进行多空辩论，交易员给出方向判断，风控与组合经理进行最终决策审核。

- **使用场景**：量化研究、策略回测前的定性分析、多 Agent 金融推理实验
- **目标用户**：金融 AI 研究者、量化工程师、LLM 应用开发者
- **交付形式**：Python 库 + CLI 工具（`tradingagents` 命令），可集成到现有系统

---

## 2. 整体架构

系统以 **LangGraph** 作为 Agent 编排引擎，构建一个有向状态图（`StateGraph`），节点为各角色 Agent，边定义信息流转与条件分支。

```
输入 (股票代码 + 日期)
        │
        ▼
┌─────────────────────────────────────────┐
│              四类分析师（并行可选）           │
│  市场分析师  新闻分析师  情绪分析师  基本面分析师 │
│  (技术指标)  (新闻汇总)  (社交舆情)  (财务报表) │
└──────────────┬──────────────────────────┘
               │ 四份专业报告
               ▼
┌──────────────────────────────┐
│  多空研究员辩论（Bull vs Bear）  │
│  研究管理者 → 投资计划          │
└──────────────┬───────────────┘
               │
               ▼
         ┌───────────┐
         │  交易员判断  │  → BUY / HOLD / SELL
         └─────┬─────┘
               │
               ▼
┌──────────────────────────────┐
│  风险三方辩论                   │
│  激进 / 中性 / 保守             │
│  组合经理 → 最终交易决策          │
└──────────────────────────────┘
               │
               ▼
        输出：评级 + 理由报告
```

图的初始化发生在 `TradingAgentsGraph.__init__` 中，节点注册在 `GraphSetup.setup_graph` 中完成，条件边逻辑在 `ConditionalLogic` 中定义。

---

## 3. 核心模块拆解

### 3.1 `tradingagents/agents/` — Agent 角色层

| 子目录 | 文件 | 职责 |
|--------|------|------|
| `analysts/` | `market_analyst.py` | 技术面分析，选取最多 8 个互补技术指标，输出市场报告 |
| `analysts/` | `news_analyst.py` | 汇总宏观与个股相关新闻，输出综合新闻报告 |
| `analysts/` | `social_media_analyst.py` | 聚合社交媒体与情绪数据，输出情绪报告 |
| `analysts/` | `fundamentals_analyst.py` | 读取财务报表（资产负债表/现金流/利润表），输出基本面报告 |
| `researchers/` | `bull_researcher.py` | 汇总四类报告 + 记忆，生成看多论点 |
| `researchers/` | `bear_researcher.py` | 对称地生成看空论点 |
| `managers/` | `research_manager.py` | 辩论裁判，综合多空输出投资计划 (`investment_plan`) |
| `managers/` | `portfolio_manager.py` | 风险辩论后综合输出最终决策 (`final_trade_decision`) |
| `trader/` | `trader.py` | 基于投资计划给出 BUY/HOLD/SELL 明确判断 |
| `risk_mgmt/` | `aggressive_debator.py` | 激进视角风险分析 |
| `risk_mgmt/` | `conservative_debator.py` | 保守视角风险分析 |
| `risk_mgmt/` | `neutral_debator.py` | 中性平衡视角风险分析 |

**通用工具层**（`agents/utils/`）：

| 文件 | 功能 |
|------|------|
| `agent_states.py` | 定义 `AgentState`、`InvestDebateState`、`RiskDebateState` 数据结构 |
| `memory.py` | 基于 **BM25** 的金融情景记忆（`FinancialSituationMemory`），支持按语义相似度检索历史情景 |
| `agent_utils.py` | 语言指令生成、工具导出聚合、消息链管理 |
| `core_stock_tools.py` | `get_stock_data`，路由到数据供应商 |
| `technical_indicators_tools.py` | `get_indicators`，支持多指标批量获取 |
| `fundamental_data_tools.py` | `get_fundamentals`/`get_balance_sheet`/`get_cashflow`/`get_income_statement` |
| `news_data_tools.py` | `get_news`/`get_global_news`/`get_insider_transactions` |

### 3.2 `tradingagents/graph/` — 图编排层

| 文件 | 职责 |
|------|------|
| `trading_graph.py` | 主类 `TradingAgentsGraph`，初始化所有组件，提供 `propagate()` 接口 |
| `setup.py` | `GraphSetup.setup_graph()`，注册所有节点和边，支持动态选择分析师 |
| `conditional_logic.py` | 条件边函数：`should_continue_debate`（多空辩论轮次控制）、`should_continue_risk_analysis`（风险辩论轮次控制）|
| `reflection.py` | `Reflector`，基于交易结果更新四类 BM25 记忆（牛/熊/交易员/研究管理者）|
| `signal_processing.py` | `SignalProcessor.process_signal()`，从原始状态中提取结构化决策信号 |
| `propagator.py` | `Propagator`，构建图的初始状态，调用 `graph.stream` 或 `graph.invoke` |

### 3.3 `tradingagents/dataflows/` — 数据层

| 文件 | 数据来源 | 提供内容 |
|------|----------|----------|
| `y_finance.py` | **yfinance** | OHLCV 价格、技术指标（配合 stockstats）、基本面、财报、内部人交易 |
| `yfinance_news.py` | **yfinance** | 个股新闻、全球新闻 |
| `alpha_vantage_stock.py` | **Alpha Vantage** | 日 K 价格（TIME_SERIES_DAILY_ADJUSTED）|
| `alpha_vantage_indicator.py` | **Alpha Vantage** | 技术指标（映射到 AV API）|
| `alpha_vantage_fundamentals.py` | **Alpha Vantage** | 财务报表（含防前瞻日期过滤）|
| `alpha_vantage_news.py` | **Alpha Vantage** | 新闻情绪、内部人交易 |
| `interface.py` | — | 供应商路由中心，定义 `route_to_vendor()`，支持 Alpha Vantage 限速回退 |
| `stockstats_utils.py` | — | `stockstats` 技术指标计算工具，带缓存和日期截断 |

### 3.4 `tradingagents/llm_clients/` — 模型客户端层

统一 LLM 客户端抽象，`factory.py` 中 `create_llm_client()` 根据配置实例化对应 Provider 客户端。

支持的模型 Provider 与代表模型：

| Provider | Quick（快速推理） | Deep（深度推理） |
|----------|------------------|-----------------|
| OpenAI | gpt-5.4-mini / gpt-4.1 | gpt-5.4 / gpt-5.2 |
| Anthropic | claude-sonnet-4-6 / claude-haiku-4-5 | claude-opus-4-6 |
| Google | gemini-3-flash-preview / gemini-2.5-flash | gemini-3.1-pro-preview |
| xAI | grok-4-1-fast-non-reasoning | grok-4-0709 |
| OpenRouter | nvidia/nemotron-3-nano-30b-a3b:free | z-ai/glm-4.5-air:free |
| Ollama（本地）| qwen3:latest / gpt-oss:latest | glm-4.7-flash:latest |

框架对 Deep 模型额外传递思维增强参数：Google 传 `thinking_level`，OpenAI 传 `reasoning_effort`，Anthropic 传 `effort`。

---

## 4. 核心数据流

```
propagate("NVDA", "2024-05-10")
        │
        ├─ Propagator 构建初始 AgentState
        │    └─ 填入 ticker / trade_date / 空报告字段
        │
        ├─ graph.stream / graph.invoke
        │    │
        │    ├─ [分析师节点] 调用 ToolNode → dataflows 层 → 外部 API
        │    │    └─ 写入 market/news/social/fundamentals report 字段
        │    │
        │    ├─ [研究员节点] 读取报告 + BM25 记忆 → 多空辩论
        │    │    └─ 更新 investment_debate_state（辩论记录）
        │    │
        │    ├─ [Research Manager] 综合辩论 → investment_plan
        │    │
        │    ├─ [Trader] investment_plan → trader_investment_plan（含方向）
        │    │
        │    ├─ [风险辩论] 三方读取 trader_investment_plan → risk_debate_state
        │    │
        │    └─ [Portfolio Manager] 最终 → final_trade_decision（Buy/Hold/Sell 评级）
        │
        ├─ _log_state() → eval_results/{ticker}/full_states_log_{date}.json
        │
        └─ SignalProcessor.process_signal() → 结构化输出
```

状态在整个图流转中共享（`AgentState` 是 `MessagesState` 扩展），每个节点读取并写入特定字段，确保报告与辩论记录的完整性。

---

## 5. 技术栈一览

| 类别 | 技术 |
|------|------|
| **语言** | Python ≥ 3.10 |
| **Agent 编排** | LangGraph ≥ 0.4.8、LangChain 生态 |
| **LLM 接入** | langchain-openai / anthropic / google-genai（含 Ollama 本地）|
| **数据处理** | pandas ≥ 2.3.0、yfinance ≥ 0.2.63、stockstats ≥ 0.6.5 |
| **向量检索** | rank-bm25（BM25 记忆检索）|
| **缓存/状态** | redis ≥ 6.2.0（可选），本地文件缓存 |
| **CLI** | typer ≥ 0.21.0 + rich ≥ 14.0.0 |
| **回测** | backtrader ≥ 1.9.78 |
| **外部 API** | Alpha Vantage、yfinance（Yahoo Finance）|

---

## 6. 扩展点与集成建议

### 新增数据供应商

在 `dataflows/interface.py` 的 `VENDOR_METHODS` 字典中注册新供应商，并在对应工具函数中实现 `route_to_vendor()` 的分支逻辑。`default_config.py` 中的 `data_vendors` 按类别切换供应商无需修改 Agent 代码。

### 切换/新增 LLM

在 `llm_clients/model_catalog.py` 的 `MODEL_OPTIONS` 中添加条目，在 `factory.py` 中实现对应客户端类（继承 `base_client.py` 的基类），配置 `default_config.py` 中的 `llm_provider` / `deep_think_llm` / `quick_think_llm`。

### 新增 Agent 角色

1. 在 `agents/` 对应子目录下创建新 Agent 文件，实现 `create_*_agent(llm)` 工厂函数
2. 在 `graph/setup.py` 的 `setup_graph()` 中注册节点与边
3. 在 `agents/utils/agent_states.py` 的 `AgentState` 中添加输出字段

### 动态选择分析师

`TradingAgentsGraph(selected_analysts=["market", "fundamentals"])` 可指定启用哪些分析师，图节点动态注册，未选中的分析师不会参与流程。

### 记忆反思机制

`graph.reflect_and_remember(returns_losses)` 接收历史收益损失，更新 BM25 记忆库，使后续分析能参考历史相似情景的决策结果。

---

## 7. 适用场景与局限

### 适用场景

- **多 Agent 框架实验**：研究 LLM 在金融推理、辩论和决策中的表现
- **定性分析辅助**：在量化策略开发前进行基本面与情绪预研
- **模型评测**：通过 `_log_state()` 留存完整决策链，便于对比不同 LLM 的分析质量
- **二次开发基础**：清晰的模块边界适合集成到更大的量化研究平台

### 当前局限

- **数据覆盖**：默认仅支持 yfinance 和 Alpha Vantage，国内 A 股数据需自行扩展数据供应商
- **成本较高**：多轮辩论链路较长，每次 `propagate()` 调用会产生大量 LLM token 消耗
- **不执行实盘**：输出为文本决策，无交易执行接口
- **并发受限**：批量股票分析需在外层实现并发，框架本身为单次单标的调用
- **辩论轮次**：`max_debate_rounds` 和 `max_risk_discuss_rounds` 默认为 1，增加轮次会显著提高 token 消耗
