# 股票分析专业版 v2.0 - 快速参考

> **版本**: v2.0
> **创建时间**: 2026-03-21
> **核心升级**: 融合尾盘T+1超短操作策略

---

## 🎯 核心目标

将**尾盘T+1超短操作策略**完整融入股票分析专业版，实现：

```
市场分析 → 板块筛选 → 个股精选 → 信号生成 → 执行提醒 → 收益跟踪
```

**核心指标**:
- 目标胜率: ≥65%
- 目标盈亏比: ≥1.5:1
- 单笔最大亏损: ≤2%

---

## 📊 定时任务一览表

| 时间 | 任务名称 | 功能描述 | 版本 |
|------|----------|----------|------|
| **09:25** | 次日卖出提醒 | 检查持仓，推送卖出信号 | v2.0 |
| **09:30-14:30** | 30分钟资金热点监控 | 每30分钟监控资金流向 | v1.0 |
| **11:30, 14:30** | 盘中深度报告 | 生成深度分析报告 | v1.0 |
| **14:25** | 大盘环境预判 | 判断操作环境 | v2.0 |
| **14:30** | 热点板块筛选 | 筛选热点板块 | v2.0 |
| **14:35** | 个股精准筛选 | 筛选目标个股 | v2.0 |
| **14:50** | 尾盘买入信号 | 生成买入信号 | v2.0 |
| **16:00** | 每日市场总结 | 生成完整市场总结 | v1.0 |
| **02:00** | 数据维护 | 清理备份数据 | v1.0 |

---

## 🔧 v2.0新增功能

### 1. 大盘环境分析器

**功能**: 判断大盘是否适合操作

**输出**:
- 环境评分（0-100）
- 环境等级（excellent/good/normal/poor/stop）
- 操作建议（tradable/不可操作）
- 风险警告

**关键阈值**:
- 指数涨跌幅下限: -1.5%
- 上涨家数下限: 1500
- 跌停家数上限: 10
- 北向流出上限: 50亿

---

### 2. 热点板块筛选器

**功能**: 从行业板块和概念板块中筛选热点板块

**筛选标准**:
- 涨幅排名: 前10名
- 板块涨幅: ≥2%
- 主力净流入: ≥5亿
- 板块内上涨比: ≥70%
- 涨停家数: ≥3只

**输出**: 前10个高质量板块

---

### 3. 个股精准筛选器

**功能**: 从热点板块中筛选符合条件的个股

**筛选标准**:

**资金条件**:
- 主力净流入: ≥3000万
- 超大单+大单占比: ≥60%
- 净流入占成交额比: ≥8%

**量价条件**:
- 涨幅区间: 3%-8%
- 在分时均线上方
- 量能放大: ≥1.2倍

**基本面条件**:
- 流通市值: 30-500亿
- 非ST股
- 无风险事件
- 非高位连板

**输出**: 前10个候选个股

---

### 4. 尾盘信号监控器

**功能**: 在买入窗口（14:50-14:57）监控候选个股，生成买入信号

**买入规则**:
- 时间窗口: 14:50-14:57
- 价格限制: 不超过均线上方1%
- 跌破均线恢复: 30秒内恢复

**输出**: 买入信号（包含买入价格区间）

---

### 5. 次日卖出提醒器

**功能**: 检查持仓，生成卖出信号

**止盈规则**:
- 高开≥3%: 先卖50%，剩余部分冲高≥5%再卖
- 高开0-3%: 冲高≥3%全部卖出
- 低开翻红: 翻红后冲高≥2%全部卖出
- 截止时间: 10:30前完成

**止损规则**:
- 绝对止损: -2%
- 低开无法翻红: 低开10分钟未翻红
- 跌破前日均价

**输出**: 卖出信号（包含卖出原因、卖出比例、紧急程度）

---

### 6. 持仓管理器

**功能**: 管理持仓记录

**核心方法**:
- `add_position()` - 添加持仓
- `get_holding_positions()` - 获取持仓列表
- `close_position()` - 平仓操作
- `get_position_stats()` - 持仓统计

---

### 7. 熔断器

**功能**: 风险控制，防止连续亏损

**熔断条件**:
- 连续2笔止损 → 当日暂停
- 当日亏损≥3笔 → 当日暂停

**重置**: 每日自动重置

---

## 📁 新增文件结构

```
stock-analyzer-pro/
├── core/
│   ├── analyzer/
│   │   ├── market/
│   │   │   └── environment_analyzer.py      # 大盘环境分析器
│   │   ├── sector/
│   │   │   └── hot_sector_filter.py         # 热点板块筛选器
│   │   ├── stock/
│   │   │   └── stock_selector.py            # 个股精准筛选器
│   │   └── strategy/                        # 策略模块
│   │       ├── t1_strategy.py               # T+1策略核心
│   │       ├── signal_monitor.py            # 尾盘信号监控
│   │       └── sell_reminder.py             # 次日卖出提醒
│   ├── executor/                            # 执行模块
│   │   ├── position_manager.py              # 持仓管理器
│   │   ├── trade_logger.py                  # 交易日志
│   │   └── circuit_breaker.py               # 熔断器
│   └── data_engine/
│       └── collectors/
│           └── t1_data_adapter.py           # T+1数据适配器
├── config/
│   ├── t1_strategy.yaml                     # T+1策略配置
│   └── thresholds.yaml                      # 阈值配置
├── data/
│   └── database/
│       └── t1_strategy.db                   # T+1策略数据库
└── scripts/
    ├── upgrade_v2.py                        # v2.0升级脚本
    └── backtest_t1.py                       # T+1策略回测
```

---

## 🗄️ 新增数据库表

| 表名 | 功能描述 |
|------|----------|
| `positions` | 持仓记录表 |
| `trade_signals` | 交易信号表 |
| `market_environment` | 大盘环境记录表 |
| `sector_selection` | 板块筛选记录表 |
| `stock_selection` | 个股筛选记录表 |
| `trade_log` | 交易日志表 |
| `circuit_breaker_state` | 熔断状态表 |

---

## 🚀 快速开始

### 1. 升级到v2.0

```bash
cd C:\Users\Administrator\clawd\skills\stock-analyzer-pro
python scripts/upgrade_v2.py
```

### 2. 配置定时任务

```bash
# 使用OpenClaw cron工具配置
# 参考 CRON_PLAN_V2.md 中的详细配置
```

### 3. 测试v2.0功能

```bash
# 大盘环境检查
python main.py --mode check_environment

# 热点板块筛选
python main.py --mode scan_sectors

# 个股精准筛选
python main.py --mode scan_stocks

# 尾盘买入信号
python main.py --mode generate_signals

# 次日卖出提醒
python main.py --mode check_positions

# T+1完整流程
python main.py --mode t1_full
```

---

## 📝 配置文件示例

### t1_strategy.yaml

```yaml
strategy:
  name: "尾盘T+1超短操作策略"
  version: "2.0.0"
  enabled: true
  
  # 核心参数
  target_win_rate: 0.65
  target_profit_ratio: 1.5
  
  # 时间窗口
  time_windows:
    observe_start: "14:30"
    observe_end: "14:50"
    buy_start: "14:50"
    buy_end: "14:57"
    sell_deadline: "10:30"
  
  # 仓位管理
  position:
    single_max: 0.20
    daily_max: 0.40
    max_stocks: 2
```

---

## ⚠️ 重要提醒

### 1. 向下兼容

v1.0功能完全保留，v2.0为增量升级：
- ✅ 30分钟资金热点监控（v1.0）
- ✅ 盘中深度报告（v1.0）
- ✅ 每日市场总结（v1.0）
- ✅ 数据维护（v1.0）

### 2. 数据源复用

v2.0不新增数据采集器，基于现有数据采集引擎扩展功能：
- 复用东方财富API
- 复用东方财富网站
- 复用新浪财经
- 复用akshare
- 复用tushare

### 3. 投资风险

**策略结果仅供参考，不构成投资建议**

- 股市有风险，投资需谨慎
- 请根据自身风险承受能力理性投资
- 严格遵守止损纪律

---

## 📚 相关文档

| 文档名称 | 路径 | 说明 |
|---------|------|------|
| UPGRADE_DESIGN.md | 根目录 | 升级设计文档 |
| CRON_PLAN_V2.md | 根目录 | 定时任务规划与测试计划 |
| TEST_CHECKLIST.md | 根目录 | 测试工作执行清单 |
| SKILL.md | 根目录 | 技能说明文档 |

---

## 🔗 快速链接

- **OpenClaw文档**: `C:\Users\Administrator\AppData\Roaming\npm\node_modules\openclaw\docs`
- **OpenClaw镜像**: https://docs.openclaw.ai
- **OpenClaw源码**: https://github.com/openclaw/openclaw
- **社区**: https://discord.com/invite/clawd
- **技能市场**: https://clawhub.com

---

**文档版本**: v2.0
**最后更新**: 2026-03-21
**负责人**: Clawdbot助手
