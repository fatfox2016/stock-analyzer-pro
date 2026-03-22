toolName: view_folder
            
status: success
          
C:\Users\Administrator\clawd\skills\stock-analyzer-pro
          

        
            
toolName: view_folder
            
status: success
          
C:\Users\Administrator\clawd\skills\stock-analyzer-pro\core
          

        
            
toolName: view_files
            
status: success
          
            
filePath: C:\Users\Administrator\clawd\skills\stock-analyzer-pro\SKILL.md
          

        
            
toolName: view_files
            
status: success
          
            
filePath: C:\Users\Administrator\clawd\skills\stock-analyzer-pro\README.md
          
## 股票分析专业版 - 功能与架构详解

---

### 📊 系统概述

**股票分析专业版** 是一个专业的A股市场分析系统，整合了原有的4个股票相关skill（a-stock-analyzer、eastmoney-30min-fundflow、eastmoney-analyzer、stock-watcher），提供统一的数据采集、智能分析、报告生成和任务调度能力。

**当前版本**: v2.0  
**更新日期**: 2026-03-21

---

### 🏗️ 软件架构

```
stock-analyzer-pro/
├── main.py                     # 主入口程序
├── config/                     # 配置模块
│   ├── settings.py            # 系统配置
│   ├── t1_strategy.yaml       # T+1策略配置
│   └── thresholds.yaml        # 阈值配置
│
├── core/                       # 核心模块
│   ├── data_engine/           # 数据采集引擎
│   │   ├── collectors.py      # 主采集器
│   │   ├── t1_data_adapter.py # T+1数据适配器
│   │   ├── miaoxiang.py       # 妙想AI数据源
│   │   ├── wencai.py          # 问财数据源
│   │   ├── http_client.py     # HTTP客户端
│   │   └── source_manager.py  # 数据源管理
│   │
│   ├── analyzer/              # 分析引擎
│   │   ├── market/            # 市场分析
│   │   │   └── environment_analyzer.py  # 大盘环境分析器
│   │   ├── sector/            # 板块分析
│   │   │   └── hot_sector_filter.py     # 热点板块筛选器
│   │   ├── stock/             # 个股分析
│   │   │   └── stock_selector.py        # 个股精准筛选器
│   │   ├── capital/           # 资金分析
│   │   ├── risk/              # 风险分析
│   │   └── strategy/          # 策略模块
│   │       ├── t1_strategy.py           # T+1策略核心
│   │       ├── signal_monitor.py        # 尾盘信号监控器
│   │       └── sell_reminder.py         # 次日卖出提醒器
│   │
│   ├── executor/              # 执行模块
│   │   ├── position_manager.py   # 持仓管理器
│   │   ├── trade_logger.py       # 交易日志
│   │   └── circuit_breaker.py    # 熔断器
│   │
│   ├── reporter/              # 报告系统
│   │   ├── generators/        # 报告生成器
│   │   ├── notifier/          # 通知推送
│   │   └── templates/         # 报告模板
│   │       └── t1_reports.py  # T+1策略报告
│   │
│   ├── storage/               # 数据存储
│   ├── scheduler/             # 任务调度
│   └── buffer/                # 数据缓冲
│
├── data/                       # 数据目录
│   ├── database/              # SQLite数据库
│   ├── reports/               # 报告文件
│   │   ├── daily/             # 每日报告
│   │   ├── midday/            # 盘中报告
│   │   ├── 30min/             # 30分钟快报
│   │   └── test/              # 测试报告
│   └── cache/                 # 缓存文件
│
├── scripts/                    # 脚本工具
│   ├── install.py             # 安装脚本
│   ├── maintenance.py         # 维护脚本
│   └── test_v2_upgrade.py     # v2升级测试
│
└── docs/                       # 文档目录
    ├── DEVELOPMENT_ROADMAP.md
    ├── UPGRADE_DESIGN.md
    └── DEVELOPMENT_REQUIREMENTS.md
```

---

### 🎯 核心功能模块

#### 1. 数据采集引擎 (`core/data_engine/`)

| 数据源 | 状态 | 优先级 | 功能 |
|--------|------|--------|------|
| **pytdx** | ✅ 启用 | 0 (主) | 通达信TCP直连，零反爬，全市场行情 |
| **sina** | ✅ 启用 | 1 (备) | 新浪财经，市场指数备用 |
| **miaoxiang** | ✅ 启用 | 2 (辅) | 东方财富妙想AI，板块/资金流向 |
| wencai | ❌ 禁用 | - | 问财数据源 |
| eastmoney_api | ❌ 禁用 | - | 东方财富API |
| akshare | ❌ 禁用 | - | Akshare库 |

**核心功能**:
- 批量股票行情查询（单次最多100只）
- K线数据获取（1min/5min/15min/30min/60min/day/week/month）
- 涨停股扫描（严格遵循A股涨跌停规则）
- 北向资金流向监控
- 分时资金流向数据
- 公告/解禁数据获取

#### 2. 分析引擎 (`core/analyzer/`)

**大盘环境分析器** (`environment_analyzer.py`):
- 指数涨跌幅监控（上证/深证/创业板）
- 市场宽度分析（上涨/下跌家数、涨跌停家数）
- 北向资金流向
- 环境评分（0-100分）
- 环境等级判断

**热点板块筛选器** (`hot_sector_filter.py`):
- 涨幅排名筛选
- 主力净流入筛选
- 板块内上涨比筛选
- 涨停家数筛选（排除一字板）
- 走势稳定性检查
- 消息催化加分

**个股精准筛选器** (`stock_selector.py`):
- 资金条件筛选（主力净流入≥3000万）
- 量价条件筛选（涨幅3%-8%，在均线上方）
- 基本面筛选（流通市值30-500亿，非ST）
- 资金流入持续性检查
- 分时走势健康度检查
- 量能放大检查
- 高位连板过滤
- 雷区过滤（解禁/公告风险）

#### 3. 策略模块 (`core/analyzer/strategy/`)

**T+1策略核心** (`t1_strategy.py`):
```
分析流程：
大盘环境分析 → 热点板块筛选 → 个股精准筛选 → 买入信号生成 → 持仓检查
```

**尾盘信号监控器** (`signal_monitor.py`):
- 观察窗口：14:30-14:50
- 买入窗口：14:50-14:57
- 价格限制：不超过均线上方1%

**次日卖出提醒器** (`sell_reminder.py`):
- 止盈规则：高开≥3%分批卖、冲高≥3%卖出
- 止损规则：-2%止损、低开10分钟未翻红止损
- 截止时间：10:30

#### 4. 执行模块 (`core/executor/`)

**持仓管理器** (`position_manager.py`):
- 持仓增删改查
- 持仓统计（胜率、盈亏）
- 今日持仓查询

**交易日志** (`trade_logger.py`):
- 交易记录
- 日交易查询
- 交易统计

**熔断器** (`circuit_breaker.py`):
- 连续2笔止损触发熔断
- 当日亏损3笔暂停操作
- 每日自动重置

#### 5. 报告系统 (`core/reporter/`)

**报告类型**:
| 类型 | 时间 | 内容 |
|------|------|------|
| 30分钟快报 | 交易时段每30分钟 | 资金热点、板块轮动 |
| 盘中报告 | 11:30/14:30 | 深度分析、操作建议 |
| 每日报告 | 16:00 | 完整市场总结 |
| 专题分析 | 按需 | 特定主题深度分析 |
| T+1信号报告 | 14:50-14:57 | 买入信号、卖出提醒 |

---

### 🚀 运行模式

```bash
# v1.0 模式
python main.py --mode collect       # 数据采集
python main.py --mode analyze       # 数据分析
python main.py --mode report        # 报告生成
python main.py --mode 30min         # 30分钟快报
python main.py --mode midday        # 盘中报告
python main.py --mode daily         # 每日报告
python main.py --mode full          # 完整流程
python main.py --mode test          # 系统测试

# v2.0 新增模式
python main.py --mode check_environment  # 大盘环境检查
python main.py --mode scan_sectors       # 板块扫描
python main.py --mode scan_stocks        # 个股扫描
python main.py --mode generate_signals   # 信号生成
python main.py --mode check_positions    # 持仓检查
python main.py --mode t1_full            # T+1完整流程
```

---

### 📈 T+1策略核心逻辑

```
┌─────────────────────────────────────────────────────────────┐
│                    T+1策略分析流程                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Step 1: 大盘环境分析                                        │
│  ├── 指数涨跌幅检查（上证、创业板）                           │
│  ├── 市场宽度检查（上涨家数≥1500）                           │
│  ├── 跌停家数检查（≤10家）                                   │
│  └── 北向资金检查（净流出≤50亿）                             │
│           ↓                                                 │
│  Step 2: 热点板块筛选                                        │
│  ├── 涨幅排名前10                                            │
│  ├── 板块涨幅≥2%                                             │
│  ├── 主力净流入≥5亿                                          │
│  ├── 板块内上涨比≥70%                                        │
│  └── 涨停家数≥3（换手板）                                    │
│           ↓                                                 │
│  Step 3: 个股精准筛选                                        │
│  ├── 资金条件：主力净流入≥3000万，大单占比≥60%               │
│  ├── 量价条件：涨幅3%-8%，在均线上方                          │
│  ├── 基本面：流通市值30-500亿，非ST                          │
│  ├── 资金持续性：全天持续流入，非尾盘突袭                     │
│  ├── 走势健康度：全天在均线上方>70%                          │
│  ├── 量能放大：较5日均量≥20%                                 │
│  ├── 高位过滤：近3天涨停<2个                                  │
│  └── 雷区过滤：无解禁/公告风险                               │
│           ↓                                                 │
│  Step 4: 尾盘信号生成（14:50-14:57）                         │
│  ├── 价格不超过均线上方1%                                    │
│  └── 生成买入信号                                            │
│           ↓                                                 │
│  Step 5: 次日卖出提醒                                        │
│  ├── 止盈：高开≥3%分批卖、冲高≥3%卖出                        │
│  ├── 止损：-2%止损、低开10分钟未翻红                         │
│  └── 截止时间：10:30                                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

### 📊 数据库设计

| 表名 | 功能 | 主要字段 |
|------|------|----------|
| positions | 持仓记录 | code, name, buy_price, buy_date, status |
| trade_log | 交易日志 | date, action, code, price, profit_pct |
| circuit_breaker_state | 熔断状态 | date, consecutive_losses, is_triggered |

---

### 🔧 技术特性

1. **数据采集**:
   - TCP直连通达信服务器（端口7709）
   - 零反爬机制，稳定性极高
   - 批量查询优化（单次最多100只）

2. **智能分析**:
   - 多维度评分系统
   - 严格遵循A股交易规则
   - 实时风控熔断机制

3. **报告系统**:
   - Markdown格式输出
   - 多频次报告生成
   - 自动推送通知

4. **任务调度**:
   - 根据交易时间自动调整
   - 失败自动重试
   - 性能监控

---

### 📝 测试状态

```
测试结果: 47/47 通过 (100%)
├── 模块导入测试: 11/11 通过
├── T1数据适配器测试: 4/4 通过
├── 大盘环境分析器测试: 4/4 通过
├── 热点板块筛选器测试: 2/2 通过
├── 个股筛选器测试: 2/2 通过
├── T+1策略核心测试: 3/3 通过
├── 信号监控器测试: 2/2 通过
├── 卖出提醒器测试: 2/2 通过
├── 持仓管理器测试: 3/3 通过
├── 交易日志测试: 3/3 通过
├── 熔断器测试: 3/3 通过
├── 报告生成器测试: 3/3 通过
├── 集成测试: 3/3 通过
└── 性能测试: 2/2 通过
```