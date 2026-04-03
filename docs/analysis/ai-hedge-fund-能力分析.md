# ai-hedge-fund 能力分析

> **免责声明**：本项目为教育向概念验证，仅用于学习，不执行真实交易，不构成投资建议。

---

## 1. 项目定位

ai-hedge-fund 是一个以**拟人化名投顾风格**为核心的 AI 对冲基金概念验证项目。与纯技术框架不同，它将巴菲特、芒格、林奇等知名投资人的决策哲学编码为独立 Agent，通过 LangGraph 编排多位"名家"协同分析同一股票，最终由组合经理输出交易决策。

- **使用场景**：多角色投资逻辑对比学习、LLM 金融推理教学、全栈 AI 应用开发参考
- **目标用户**：金融 AI 开发者、量化研究学习者、对全栈实现有兴趣的工程师
- **交付形式**：Python CLI + 完整全栈 Web（FastAPI 后端 + React 前端）+ Docker 部署支持

---

## 2. 整体架构

系统分为两个运行入口：

**CLI 模式**（`src/main.py`）：使用 LangGraph `StateGraph` 编排分析师 Agent 流程

**全栈 Web 模式**（`app/`）：FastAPI 后端 + Vite/React 前端，提供可视化操作界面与流程持久化

```
┌────────────────────────────────────────────────────┐
│                    全栈 Web 层                       │
│   React 前端 ←→ FastAPI 后端 ←→ SQLite（Alembic）    │
│   /hedge-fund/run → 触发下方 LangGraph 图            │
└──────────────────────┬─────────────────────────────┘
                       │
┌──────────────────────▼─────────────────────────────┐
│               LangGraph 编排层（core）               │
│                                                    │
│  start_node                                        │
│      │                                             │
│      ├── [分析师1] warren_buffett_agent             │
│      ├── [分析师2] charlie_munger_agent             │
│      ├── [分析师3] fundamentals_analyst_agent       │
│      ├── [分析师4] technical_analyst_agent          │
│      ├── [分析师N] ... (并行扇出，可按需选择)         │
│      │                                             │
│      ▼                                             │
│  risk_management_agent                             │
│      │                                             │
│      ▼                                             │
│  portfolio_manager → END                           │
└──────────────────────┬─────────────────────────────┘
                       │
┌──────────────────────▼─────────────────────────────┐
│               数据层（Financial Datasets API）       │
│  价格 / 财务指标 / 财报行项目 / 内部人交易 / 新闻     │
└────────────────────────────────────────────────────┘
```

---

## 3. 核心模块拆解

### 3.1 `src/agents/` — Agent 角色层

**拟人化投资人 Agent（共 13 位）**：

| 文件 | 投资人原型 | 核心分析视角 |
|------|-----------|-------------|
| `warren_buffett.py` | 沃伦·巴菲特 | 护城河、一致性盈利、定价权、内在价值 |
| `charlie_munger.py` | 查理·芒格 | 多元思维模型、竞争优势、管理层诚信、可预测性 |
| `ben_graham.py` | 本杰明·格雷厄姆 | 盈利稳定性、财务强度、安全边际、价值折扣 |
| `peter_lynch.py` | 彼得·林奇 | 买你懂的、GARP/PEG 估值、内部人参考 |
| `phil_fisher.py` | 菲利普·费雪 | 长期增长潜力、管理层品质、R&D、深度调研 |
| `bill_ackman.py` | 比尔·阿克曼 | 多期数据分析、品牌壁垒、激进主义潜力 |
| `cathie_wood.py` | 凯茜·伍德 | 颠覆性创新、高采纳曲线、大 TAM、愿承受短期波动 |
| `michael_burry.py` | 迈克尔·伯里 | 深度价值、逆向框架 |
| `mohnish_pabrai.py` | 莫尼什·帕布莱 | 清单式检验、正面赢反面损失有限 |
| `nassim_taleb.py` | 纳西姆·塔勒布 | 反脆弱、尾部风险、凸性原则 |
| `stanley_druckenmiller.py` | 斯坦利·德鲁肯米勒 | 宏观视角、不对称风险回报、进攻性但控回撤 |
| `aswath_damodaran.py` | 阿斯瓦斯·达摩达兰 | CAPM、FCFF DCF、相对估值、内在价值 |
| `rakesh_jhunjhunwala.py` | 拉克什·郑贡瓦拉 | 增长与盈利、资产负债表、现金流、印度价值投资 |

**通用功能 Agent（3 个）**：

| 文件 | 职责 |
|------|------|
| `fundamentals.py` | 基于财务报表指标（ROE、利润率等）做结构化基本面分析 |
| `sentiment.py` | 内部人交易 + 新闻情感加权聚合，生成情绪信号 |
| `news_sentiment.py` | 拉取公司新闻，用 LLM 补全缺失情感，聚合多空信号与置信度 |
| `technicals.py` | 趋势、均值回归、动量、波动率、统计套利类信号 |
| `valuation.py` | 多种估值方法按权重汇总综合估值信号 |
| `growth_agent.py` | 成长导向估值：拉取财务指标与内部人交易做成长分析 |

**决策 Agent（2 个）**：

| 文件 | 职责 |
|------|------|
| `risk_manager.py` | 基于价格序列计算波动率与相关性，进行波动率调整的头寸规模建议 |
| `portfolio_manager.py` | 综合所有分析师与风控输出，生成最终交易决策（买/卖/做空/平仓/持有）|

### 3.2 `src/graph/` — 图编排层

| 文件 | 职责 |
|------|------|
| `state.py` | 定义 `AgentState`，包含各分析师信号、风控建议、投资组合等字段 |

主工作流在 `src/main.py` 的 `create_workflow()` 中定义：

- **固定节点**：`start_node` → 多位分析师（并行）→ `risk_management_agent` → `portfolio_manager` → `END`
- **动态分析师**：由 `src/utils/analysts.py` 的 `get_analyst_nodes()` 提供映射，按配置键选择启用哪些分析师
- **并行设计**：`start_node` 向所有选中的分析师节点发出多条边，天然并行

### 3.3 `src/tools/api.py` — 数据工具层

所有数据请求统一通过 `Financial Datasets API`（`api.financialdatasets.ai`），支持自动缓存（`src/data/cache.py`）与 429 限速重试。

| 函数 | 提供数据 |
|------|---------|
| `get_prices` | 按日 K 价格（支持日期范围）|
| `get_financial_metrics` | 财务指标（可设 period / limit）|
| `search_line_items` | POST 查询多期财报行项目（任意科目）|
| `get_insider_trades` | 内部人交易记录（支持分页合并）|
| `get_company_news` | 公司新闻（支持日期范围分页）|
| `get_market_cap` | 市值（实时或历史）|
| `get_price_data` | 价格列表 → pandas DataFrame |

> **注意**：AAPL/GOOGL/MSFT/NVDA/TSLA 可无 Key 免费使用，其他标的需 `FINANCIAL_DATASETS_API_KEY`，A 股数据暂不支持。

### 3.4 `app/backend/` — 全栈 Web 后端

基于 **FastAPI + SQLAlchemy + Alembic**，支持数据库持久化（flow 与 run 记录）。

主要 API 路由：

| 路径前缀 | 核心功能 |
|---------|---------|
| `/hedge-fund/run` | 触发对冲基金分析（POST，流式进度）|
| `/hedge-fund/backtest` | 触发回测（POST）|
| `/hedge-fund/agents` | 返回可用分析师列表（GET）|
| `/flows` | Flow 的 CRUD（创建/查询/更新/删除/复制）|
| `/flows/{id}/runs` | Run 的 CRUD + 活跃/最新/计数查询 |
| `/ollama` | Ollama 服务管理（启停/模型下载/进度）|
| `/language-models` | 云端 + Ollama 模型列表（按厂商分组）|
| `/api-keys` | API Key 的按 Provider 管理（CRUD + 停用）|
| `/storage/save-json` | 保存分析结果 JSON 到 `outputs/` 目录 |

### 3.5 `src/backtesting/` — 回测模块

提供独立 CLI 脚本（`backtester = "src.backtesting.cli:main"`），支持对 Agent 决策进行历史数据回测验证。

---

## 4. 核心数据流

```
run_hedge_fund(tickers, start_date, end_date, portfolio, model_name, model_provider)
        │
        ├─ create_workflow() 构建 StateGraph
        │
        ├─ agent.invoke(initial_state)
        │    │
        │    ├─ start_node → 并行触发各分析师
        │    │    ├─ warren_buffett_agent
        │    │    │    └─ get_financial_metrics / get_prices / get_company_news
        │    │    │         → LLM 推理 → 写入 analyst_signals[warren_buffett]
        │    │    ├─ technical_analyst_agent
        │    │    │    └─ get_price_data → 计算技术信号 → 写入 analyst_signals[technicals]
        │    │    └─ [其他分析师并行执行...]
        │    │
        │    ├─ risk_management_agent
        │    │    └─ get_price_data → 波动率计算 → 头寸规模建议 → 写入 risk_assessment
        │    │
        │    └─ portfolio_management_agent
        │         └─ 综合 analyst_signals + risk_assessment
        │              → 输出 final_trade_decision（含每个标的的操作）
        │
        └─ print_trading_output(result) / Web SSE 流式返回
```

---

## 5. 技术栈一览

| 类别 | 技术 |
|------|------|
| **语言** | Python ^3.11 |
| **Agent 编排** | LangGraph + LangChain 生态 |
| **LLM 支持** | OpenAI、Anthropic、Groq、DeepSeek、Ollama、Google GenAI、GigaChat、xAI、Azure OpenAI、OpenRouter |
| **代表模型** | gpt-5.4、gpt-4.1、claude-sonnet-4-6、deepseek-reasoner、grok-4-0709、gemini-3-pro-preview |
| **数据处理** | pandas、numpy |
| **数据源** | Financial Datasets API（`api.financialdatasets.ai`）|
| **后端** | FastAPI + uvicorn、SQLAlchemy + Alembic（SQLite）、Pydantic |
| **前端** | Vite + TypeScript + React + Tailwind CSS |
| **部署** | Docker + docker-compose |
| **CLI 工具** | questionary、colorama、rich |
| **回测** | 独立 backtesting 模块 |

---

## 6. 扩展点与集成建议

### 新增投资人 Agent

1. 在 `src/agents/` 下新建文件，实现 `{name}_agent(state: AgentState) -> dict` 函数
2. 在 `src/utils/analysts.py` 的 `ANALYST_ORDER` 和 `get_analyst_nodes()` 中注册键名与函数
3. 前端通过 `/hedge-fund/agents` 接口自动获取更新后的列表

### 切换数据源

当前所有数据均走 Financial Datasets API。若需替换或扩展（如接入国内数据），需在 `src/tools/api.py` 中新增数据函数，并在对应 Agent 的工具调用中引用。

### 切换 LLM

在 CLI 中通过 `--llm-provider` 和 `--llm-model` 参数切换；在 Web 端通过 `/api-keys` 配置各 Provider 的密钥，通过 `/language-models` 获取可用模型列表。新增 Provider 需在 `src/llm/` 中添加对应 langchain 包并在 `api_models.json` 中注册。

### Web 流程持久化

Flow（工作流配置）和 Run（执行记录）均持久化到 SQLite，支持历史回溯。通过 `/flows` 和 `/flows/{id}/runs` REST API 进行管理，适合构建分析任务队列。

### 本地 Ollama 集成

后端提供完整 Ollama 管理 API（`/ollama`），支持启停服务、下载模型（带 SSE 进度）、获取推荐模型列表，前端可直接可视化管理本地模型。

---

## 7. 适用场景与局限

### 适用场景

- **全栈 AI 应用参考实现**：提供从 Agent 到 API 到前端的完整链路，适合参考学习
- **多投资哲学对比研究**：同一股票由不同名家 Agent 分析，可对比不同价值观的决策差异
- **教学演示**：清晰的分层架构和拟人化设计，适合 AI 金融课程演示
- **快速原型验证**：Docker 一键部署，便于快速搭建演示环境

### 当前局限

- **数据源单一**：仅支持 Financial Datasets API，主要覆盖美股，A 股/港股无法直接使用
- **无真实交易执行**：输出为交易建议，无券商接口
- **分析师并发但无辩论**：与 TradingAgents 不同，各分析师之间不进行互相辩论，直接汇总给风控
- **数据缓存为内存缓存**：重启后缓存失效，频繁调用需注意 API 限速
- **SQLite 单节点限制**：全栈 Web 使用 SQLite，高并发场景需替换为 PostgreSQL 等
