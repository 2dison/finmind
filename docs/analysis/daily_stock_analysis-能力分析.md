# daily_stock_analysis 能力分析

> **说明**：本项目面向生产环境，提供完整的自选股 AI 分析与推送系统，含 Web 工作台与定时调度。

---

## 1. 项目定位

daily_stock_analysis 是一个面向**生产环境**的股票 AI 分析与推送平台，覆盖 A股、港股、美股三大市场。不同于纯研究框架，它提供了完整的产品形态：定时自动分析、多渠道消息推送、Web 操作工作台、组合管理、回测引擎、多 Agent 对话等，适合个人投资者或小型量化团队长期运营使用。

- **使用场景**：每日自选股 AI 分析报告生成与推送、投资组合跟踪、策略回测、AI 问股对话
- **目标用户**：个人投资者、量化研究员、需要定制化股票分析推送的开发者
- **交付形式**：CLI 主程序 + FastAPI Web 服务 + Docker 部署 + 多 Bot 客户端

---

## 2. 整体架构

系统以**自研调度层**为核心，FastAPI 提供 Web 和 API 接口，`StockAnalysisPipeline` 驱动核心分析流程，多数据源适配层统一接入行情数据，通知渠道层负责多平台推送。

```
┌─────────────────────────────────────────────────────────────┐
│                     运行入口层                               │
│   main.py（CLI）         webui.py（Web 服务）                │
│   ├─ 单次分析              └─ uvicorn → api/app.py           │
│   ├─ 定时调度（schedule）                                    │
│   ├─ 大盘复盘                                               │
│   └─ 回测                                                   │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                   核心业务层（src/core/）                     │
│  StockAnalysisPipeline → pipeline.run()                     │
│  ├─ 交易日过滤（trading_calendar.py）                        │
│  ├─ 个股 AI 分析（→ src/analyzer.py）                        │
│  ├─ 大盘复盘（market_review.py / market_strategy.py）        │
│  └─ 自动回测（backtest_engine.py）                           │
└────────────┬───────────────────────┬────────────────────────┘
             │                       │
┌────────────▼──────┐    ┌───────────▼────────────────────────┐
│   数据提供层       │    │           Agent 层（src/agent/）    │
│ data_provider/    │    │  LLM 对话 / 研究 / 多 Agent 编排    │
│ ├─ efinance       │    │  ├─ 技术面 / 风险 / 组合 / 决策 等  │
│ ├─ akshare        │    │  └─ 工具：行情/分析/回测/搜索       │
│ ├─ tushare        │    └────────────────────────────────────┘
│ ├─ baostock       │
│ ├─ pytdx          │    ┌───────────────────────────────────┐
│ ├─ yfinance       │    │       通知推送层                   │
│ ├─ longbridge     │    │  src/notification_sender/         │
│ └─ tickflow       │    │  企业微信 / 飞书 / Telegram /      │
└───────────────────┘    │  Slack / Discord / 邮件 / Webhook  │
                         └───────────────────────────────────┘
```

---

## 3. 核心模块拆解

### 3.1 `src/core/` — 核心业务层

| 文件 | 职责 |
|------|------|
| `pipeline.py` | `StockAnalysisPipeline`：驱动完整分析流程（个股 + 大盘），是系统的核心协调器 |
| `trading_calendar.py` | 交易日历判断，过滤非交易日，支持 A/港/美股不同日历 |
| `market_review.py` | 大盘复盘：生成每日市场整体分析报告 |
| `market_strategy.py` | 大盘策略：基于宏观环境生成操作策略建议 |
| `market_profile.py` | 市场画像：分类市场风格（成长/价值/震荡等）|
| `backtest_engine.py` | 回测引擎：对历史分析结果进行绩效验证 |
| `config_registry.py` | 配置注册中心：统一管理各模块配置项 |
| `config_manager.py` | 配置管理：动态加载、热更新、导入导出 |

### 3.2 `src/agent/` — AI Agent 层

**编排层**：

| 文件 | 职责 |
|------|------|
| `orchestrator.py` | Agent 编排器，协调多 Agent 的执行顺序与上下文传递 |
| `executor.py` | Agent 执行器，处理单次 Agent 调用与异常隔离 |
| `runner.py` | Agent 运行器，管理 Agent 生命周期 |
| `conversation.py` | 对话会话管理（含 session 历史）|
| `memory.py` | Agent 记忆管理 |
| `llm_adapter.py` | LLM 适配器，通过 **LiteLLM** 统一路由到各 Provider |

**专业 Agent（`src/agent/agents/`）**：

| Agent | 职责 |
|-------|------|
| 技术面 Agent | 技术指标分析（趋势、形态、量能）|
| 风险 Agent | 风险评估与仓位建议 |
| 组合 Agent | 组合整体分析与再平衡建议 |
| 情报 Agent | 新闻与舆情信息聚合 |
| 决策 Agent | 综合多方输入输出最终操作建议 |

**工具集（`src/agent/tools/`）**：

| 工具类别 | 功能 |
|---------|------|
| 数据工具 | 行情数据获取（接入 data_provider 层）|
| 分析工具 | 技术指标计算、财务指标分析 |
| 回测工具 | 历史策略验证 |
| 搜索工具 | Tavily / SerpAPI 网络搜索 |

**策略与技能（`src/agent/strategies/` 和 `src/agent/skills/`）**：策略路由器、聚合器，将 YAML 策略配置转换为 Agent 执行计划。

### 3.3 `data_provider/` — 多数据源适配层

| 数据源 | 覆盖市场 | 特点 |
|--------|---------|------|
| **efinance** | A 股 | 轻量、无 Key 限制，适合快速拉取 A 股数据 |
| **akshare** | A/港/美股 | 数据品类丰富，覆盖指数/行业/宏观等多维度 |
| **tushare** | A 股 | 数据质量高，需 Token，适合专业用户 |
| **pytdx（通达信）** | A 股 | 实时行情，适合日内数据场景 |
| **baostock** | A 股 | 历史数据完整，免费无限制 |
| **yfinance** | 美股/港股 | 全球市场行情，API 免费 |
| **longbridge（长桥）** | 美股/港股 | 专业级行情，美股/港股兜底数据源 |
| **tickflow** | 指数/市场统计 | 特定市场统计数据路径 |

`base.py` 中的 `DataFetcherManager` 负责按配置优先级懒加载各数据源，`fundamental_adapter.py` 提供 AkShare 基本面数据统一适配。

### 3.4 `src/notification_sender/` — 多渠道推送层

| 渠道 | 实现文件 |
|------|---------|
| 企业微信 | 支持群机器人 Webhook |
| 飞书 | lark-oapi，支持富文本与图片卡片 |
| Telegram | Bot API 推送 |
| Slack | Webhook 推送 |
| Discord | discord.py Bot 推送 |
| 邮件 | SMTP 推送 |
| ServerChan | 微信服务号通知 |
| PushPlus | 微信公众号通知 |
| Pushover | 跨平台手机推送 |
| AstrBot | 自定义 Bot 平台集成 |
| 自定义 Webhook | 通用 HTTP Webhook |

### 3.5 `api/v1/` — REST API 层

FastAPI 路由按功能分模块，前缀 `/api/v1`：

| 路径前缀 | 核心功能 |
|---------|---------|
| `/auth` | 认证状态、登录、密码修改、登出 |
| `/agent` | 模型列表、技能、策略、AI 对话（普通/流式/研究）|
| `/analysis` | 触发分析任务、任务列表、任务流式进度、状态查询 |
| `/history` | 历史分析记录 CRUD、新闻附件、Markdown 导出 |
| `/stocks` | 图片智能提取股票代码、行情查询、历史 K 线 |
| `/backtest` | 触发回测、结果查询、绩效分析 |
| `/system/config` | 系统配置 GET/PUT、导入导出、LLM 渠道测试、配置 Schema |
| `/usage` | 使用量汇总统计 |
| `/portfolio` | 账户、交易记录、现金台账、企业行动、快照、CSV 导入、汇率刷新、风险分析 |

### 3.6 `strategies/` — YAML 声明式策略

项目根目录下的 `strategies/` 提供 YAML 格式的声明式策略配置（共 11 个）：

| 策略文件 | 策略类型 |
|---------|---------|
| `bull_trend.yaml` | 趋势追踪（牛市趋势）|
| `ma_golden_cross.yaml` | 均线金叉 |
| `volume_breakout.yaml` | 量价突破 |
| `dragon_head.yaml` | 龙头股策略 |
| `bottom_volume.yaml` | 底部放量 |
| `box_oscillation.yaml` | 箱体震荡 |
| `shrink_pullback.yaml` | 缩量回调 |
| `one_yang_three_yin.yaml` | 一阳三阴 |
| `chan_theory.yaml` | 缠论 |
| `wave_theory.yaml` | 波浪理论 |
| `emotion_cycle.yaml` | 情绪周期 |

### 3.7 `src/services/` — 服务层

| 服务 | 职责 |
|------|------|
| 分析服务 | 协调分析任务的创建、执行与状态追踪 |
| 股票服务 | 股票基础信息、代码转换（名称转代码）|
| 任务队列服务 | 异步任务调度与状态管理 |
| 系统配置服务 | 运行时配置读写，挂载于 FastAPI 生命周期 |
| 组合风险服务 | 组合整体风险计算与报告 |
| 历史对比服务 | 历史分析记录对比 |
| 回测服务 | 调用回测引擎，格式化结果 |
| 报告渲染服务 | Markdown → 图片/HTML（imgkit + jinja2）|
| 社交媒体情绪服务 | 聚合社交媒体情绪数据 |
| 导入解析服务 | CSV / 图片解析导入 |

---

## 4. 核心数据流

### 4.1 定时分析推送流

```
schedule 触发（或 main() 直接调用）
        │
        ├─ _reload_runtime_config()  → 热加载 .env 配置
        │
        ├─ 交易日判断 → 非交易日跳过
        │
        ├─ StockAnalysisPipeline.run()
        │    ├─ 遍历自选股列表
        │    │    ├─ data_provider 拉取行情数据（按优先级选数据源）
        │    │    ├─ LiteLLM → LLM Provider 生成分析报告
        │    │    └─ 写入数据库（analysis_repo）
        │    │
        │    └─ 可选延迟后 → run_market_review()（大盘复盘）
        │
        ├─ 合并推送 → notification_sender（各渠道）
        ├─ 可选飞书文档更新
        └─ 可选自动回测
```

### 4.2 Web API 分析流

```
POST /api/v1/analysis/analyze
        │
        ├─ 创建异步任务（任务队列服务）
        │
        ├─ GET /api/v1/analysis/tasks/stream  （SSE 流式进度）
        │    └─ 实时推送分析进度
        │
        └─ 结果存入数据库 → GET /api/v1/history 查询
```

### 4.3 AI 对话流

```
POST /api/v1/agent/chat/send  （或 /agent/chat/stream）
        │
        ├─ orchestrator 路由到对应 Agent
        │    ├─ llm_adapter → LiteLLM → 目标 LLM Provider
        │    ├─ 工具调用（行情/搜索/分析/回测等）
        │    └─ memory 读写（会话历史）
        │
        └─ 返回 Agent 回复（含工具调用结果）
```

---

## 5. 技术栈一览

| 类别 | 技术 |
|------|------|
| **语言** | Python 3.10+ |
| **LLM 统一接入** | **LiteLLM**（支持 OpenAI 兼容接口、Gemini、Claude、DeepSeek、通义、Ollama 等）|
| **Web 框架** | FastAPI + uvicorn（标准）|
| **数据库** | SQLAlchemy + SQLite（可升级至 PostgreSQL）|
| **定时调度** | schedule 库 + 自研线程池隔离 |
| **A 股数据** | efinance、akshare、tushare、pytdx（通达信）、baostock |
| **港美股数据** | yfinance、longbridge（长桥）|
| **搜索** | tavily-python、google-search-results（SerpAPI）|
| **推送 SDK** | lark-oapi（飞书）、discord.py、dingtalk-stream（钉钉）|
| **报告渲染** | Markdown2、imgkit、jinja2 |
| **数据处理** | pandas、numpy |
| **NLP** | tiktoken、pypinyin |
| **内容抽取** | newspaper3k、lxml_html_clean |
| **部署** | Docker + Dockerfile |

**LiteLLM 支持的模型 Provider**：AIHubMix、Gemini、OpenAI 及兼容接口、DeepSeek、通义千问、Claude、Ollama，支持 Vision 多模态、多 Key 负载均衡、YAML 高级路由配置。

---

## 6. 扩展点与集成建议

### 新增数据源

在 `data_provider/` 下新建 `{name}_fetcher.py`，实现与 `base.py` 中 `DataFetcherManager` 兼容的接口；在 `__init__.py` 中导出并注册到优先级配置中。

### 新增推送渠道

在 `src/notification_sender/` 下新建渠道实现文件，继承统一推送接口，在 `src/notification.py` 中注册渠道名称与配置项。

### 新增 YAML 策略

在 `strategies/` 目录下新建 YAML 文件，按现有格式声明策略名称、指标条件、仓位逻辑，系统自动识别并加载到策略路由器中。

### 切换/扩展 LLM

通过 `src/system/config`（Web 端）或 `.env` 配置 LiteLLM 路由规则，无需修改业务代码。支持 YAML 高级路由（模型负载均衡、fallback、多 Key 轮询）。可通过 `/system/config/llm/test-channel` 接口在线测试渠道连通性。

### 组合管理扩展

`/portfolio` 路由提供完整账户体系（账户/交易记录/现金台账/企业行动/快照），支持 CSV 批量导入，适合构建个人量化投资记录系统。

### 飞书文档集成

`src/feishu_doc.py` 提供飞书文档自动更新能力，可将每日分析报告自动写入团队飞书文档，适合团队协作场景。

---

## 7. 适用场景与局限

### 适用场景

- **长期运营的个人投资助手**：定时分析 + 多渠道推送，开箱即用的生产级工具
- **A 股研究为主的场景**：数据源覆盖最完整的 A 股生态（efinance/akshare/tushare/baostock/pytdx 五合一）
- **多渠道推送需求**：支持 10+ 推送渠道，适合不同团队的沟通工具偏好
- **策略快速验证**：YAML 声明式策略 + 回测引擎，适合快速测试交易想法
- **AI 问股对话**：内置多 Agent 对话框架，支持自然语言问询个股分析

### 当前局限

- **部署复杂度较高**：功能丰富导致配置项多，初次配置需参考详细文档（`docs/full-guide.md`）
- **无实盘交易接口**：虽有长桥（Longbridge）数据接入，但无交易下单执行功能
- **多数据源一致性**：不同数据源的数据格式和时效性存在差异，需在 `data_provider` 层自行处理
- **LiteLLM 版本依赖**：`requirements.txt` 对 litellm 版本约束较宽泛，升级时需注意兼容性
- **单机调度**：schedule 库为单进程调度，大规模并发分析场景建议替换为 Celery 等分布式任务队列
