# 股票分析专业版 v2.0 升级设计文档

> **版本**: v2.0
> **创建时间**: 2026-03-21
> **升级目标**: 融合尾盘T+1超短操作策略，实现分析→决策→执行的闭环

---

## 一、升级概述

### 1.1 升级背景

现有股票分析专业版(v1.0)已实现：
- ✅ 统一数据采集引擎
- ✅ 智能分析引擎
- ✅ 统一报告系统
- ✅ 任务调度中心

**缺失的核心能力**：
- ❌ 实战交易策略支持
- ❌ 大盘环境智能判断
- ❌ 个股精准筛选与信号生成
- ❌ 持仓管理与止盈止损提醒
- ❌ 交易执行纪律约束

### 1.2 升级目标

将**尾盘T+1超短操作策略**完整融入股票分析专业版，实现：

```
市场分析 → 板块筛选 → 个股精选 → 信号生成 → 执行提醒 → 收益跟踪
```

**核心指标**：
- 目标胜率: ≥65%
- 目标盈亏比: ≥1.5:1
- 单笔最大亏损: ≤2%

### 1.3 升级原则

1. **向下兼容**: 保留v1.0所有功能，新增模块不影响原有逻辑
2. **模块化设计**: 新功能独立模块，可单独启用/禁用
3. **配置驱动**: 所有策略参数可配置，便于优化调整
4. **数据复用**: 充分利用现有数据采集引擎，避免重复开发

---

## 二、系统架构升级

### 2.1 原有架构(v1.0)

```
stock-analyzer-pro/
├── core/
│   ├── data_engine/        # 数据采集引擎
│   ├── analyzer/           # 分析引擎
│   ├── reporter/           # 报告系统
│   └── scheduler/          # 任务调度
├── data/
├── config/
└── scripts/
```

### 2.2 升级后架构(v2.0)

```
stock-analyzer-pro/
├── core/
│   ├── data_engine/               # 数据采集引擎 (v1.0)
│   │   ├── collectors/
│   │   │   ├── market_collector.py      # (v1.0已有)
│   │   │   ├── sector_collector.py      # (v1.0已有)
│   │   │   ├── stock_collector.py       # (v1.0已有)
│   │   │   ├── capital_flow_collector.py # (v1.0已有)
│   │   │   └── t1_data_adapter.py       # [新增] T+1数据适配器
│   │   ├── cache/
│   │   └── sources/
│   │
│   ├── analyzer/                  # 分析引擎 (v1.0 + v2.0)
│   │   ├── market/               # 市场分析 (v1.0)
│   │   │   └── environment_analyzer.py   # [新增] 大盘环境分析器
│   │   ├── sector/               # 板块分析 (v1.0)
│   │   │   └── hot_sector_filter.py      # [新增] 热点板块筛选器
│   │   ├── stock/                # 个股分析 (v1.0)
│   │   │   └── stock_selector.py         # [新增] 个股精准筛选器
│   │   ├── capital/              # 资金分析 (v1.0)
│   │   ├── risk/                 # 风险分析 (v1.0)
│   │   └── strategy/             # [新增] 策略模块
│   │       ├── t1_strategy.py           # T+1策略核心
│   │       ├── signal_monitor.py        # 尾盘信号监控
│   │       └── sell_reminder.py         # 次日卖出提醒
│   │
│   ├── reporter/                 # 报告系统 (v1.0 + v2.0)
│   │   ├── templates/
│   │   │   ├── 30min_report.py          # (v1.0)
│   │   │   ├── midday_report.py         # (v1.0)
│   │   │   ├── daily_report.py          # (v1.0)
│   │   │   ├── environment_report.py    # [新增] 环境评估报告
│   │   │   ├── sector_signal_report.py  # [新增] 板块信号报告
│   │   │   ├── stock_signal_report.py   # [新增] 个股信号报告
│   │   │   ├── buy_signal_report.py     # [新增] 买入信号报告
│   │   │   └── sell_signal_report.py    # [新增] 卖出信号报告
│   │   ├── generators/
│   │   └── notifier/
│   │
│   ├── executor/                 # [新增] 执行模块
│   │   ├── position_manager.py          # 持仓管理器
│   │   ├── trade_logger.py              # 交易日志
│   │   └── circuit_breaker.py           # 熔断器
│   │
│   └── scheduler/                # 任务调度 (v1.0 + v2.0)
│       ├── tasks/
│       │   ├── monitor_30min.py         # (v1.0)
│       │   ├── report_midday.py         # (v1.0)
│       │   ├── report_daily.py          # (v1.0)
│       │   ├── check_environment.py     # [新增] 大盘环境检查
│       │   ├── scan_sectors.py          # [新增] 板块扫描
│       │   ├── scan_stocks.py           # [新增] 个股扫描
│       │   ├── generate_signals.py      # [新增] 信号生成
│       │   └── check_positions.py       # [新增] 持仓检查
│       ├── executor/
│       └── monitor/
│
├── data/
│   ├── database/
│   │   ├── stock_analyzer.db            # (v1.0)
│   │   └── t1_strategy.db               # [新增] T+1策略数据库
│   ├── cache/
│   └── reports/
│       ├── 30min/                       # (v1.0)
│       ├── midday/                      # (v1.0)
│       ├── daily/                       # (v1.0)
│       ├── t1_signals/                  # [新增] T+1信号报告
│       └── trade_logs/                  # [新增] 交易日志
│
├── config/
│   ├── settings.py                      # 系统配置 (v1.0)
│   ├── sources.yaml                     # 数据源配置 (v1.0)
│   ├── tasks.yaml                       # 任务配置 (v1.0 + v2.0)
│   ├── t1_strategy.yaml                 # [新增] T+1策略配置
│   └── thresholds.yaml                  # [新增] 阈值配置
│
└── scripts/
    ├── install.py                       # (v1.0)
    ├── migrate.py                       # (v1.0)
    ├── test.py                          # (v1.0)
    ├── upgrade_v2.py                    # [新增] v2.0升级脚本
    └── backtest_t1.py                   # [新增] T+1策略回测
```

### 2.3 模块关系图

```
┌─────────────────────────────────────────────────────────────────┐
│                        数据采集引擎                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │大盘数据  │ │板块数据  │ │个股数据  │ │分时数据  │           │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘           │
└───────┼────────────┼────────────┼────────────┼─────────────────┘
        │            │            │            │
        ▼            ▼            ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                        分析引擎                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │大盘环境分析  │→ │热点板块筛选  │→ │个股精准筛选  │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│         │                                    │                  │
│         ▼                                    ▼                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │环境评分报告  │  │板块信号报告  │  │个股信号报告  │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
        │                    │                    │
        ▼                    ▼                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                      策略模块 (T+1)                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │尾盘信号监控  │  │买入信号生成  │  │次日卖出提醒  │          │
│  │  (14:50)     │  │  (14:50-57)  │  │  (09:25)     │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
        │                    │                    │
        ▼                    ▼                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                      执行模块                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │持仓管理器    │  │交易日志      │  │熔断器        │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
```

---

## 三、数据采集复用与增强

### 3.1 数据源复用策略

**核心原则**: 不新增数据采集器，基于现有数据采集引擎扩展功能

#### 3.1.1 大盘环境数据获取

```python
# core/data_engine/collectors/existing_collectors.py

# 复用现有数据采集器实现T+1所需数据

class DataCollectorFacade:
    """数据采集门面 - 基于现有采集器封装T+1所需功能"""
    
    def __init__(self):
        # 复用现有采集器
        self.market_collector = MarketCollector()      # v1.0已有
        self.sector_collector = SectorCollector()      # v1.0已有
        self.stock_collector = StockCollector()        # v1.0已有
        self.capital_collector = CapitalFlowCollector() # v1.0已有
    
    def get_index_data(self) -> dict:
        """
        获取指数数据 - 基于现有采集器
        
        Returns:
            {
                "sh": {"code": "000001", "name": "上证指数", "change": 0.82},
                "cy": {"code": "399006", "name": "创业板指", "change": 1.20}
            }
        """
        # 复用v1.0的实时行情采集
        indices = self.market_collector.get_realtime_quote(["000001", "399006"])
        return {
            "sh": indices.get("000001", {}),
            "cy": indices.get("399006", {})
        }
    
    def get_market_breadth(self) -> dict:
        """
        获取市场宽度数据 - 基于东方财富网站解析
        
        Returns:
            {
                "up_count": 2356,    # 上涨家数
                "down_count": 1892,  # 下跌家数
                "flat_count": 312,   # 平盘家数
                "limit_up": 45,      # 涨停家数
                "limit_down": 3      # 跌停家数
            }
        """
        # 复用v1.0的市场热度采集功能
        market_status = self.market_collector.get_market_status()
        
        # 从现有数据中提取所需字段
        return {
            "up_count": market_status.get("up_count", 0),
            "down_count": market_status.get("down_count", 0),
            "flat_count": market_status.get("flat_count", 0),
            "limit_up": market_status.get("limit_up_count", 0),
            "limit_down": market_status.get("limit_down_count", 0)
        }
    
    def get_north_flow(self) -> float:
        """
        获取北向资金净流入 - 基于东方财富API
        
        Returns:
            total_flow: 北向资金总净流入(亿元)
        """
        # 复用v1.0的资金流向采集
        north_flow = self.capital_collector.get_north_money_flow()
        return north_flow.get("total_flow", 0.0)
    
    def get_sector_ranking_detail(self) -> list:
        """
        获取板块排名详情 - 增强现有功能
        
        Returns:
            [
                {
                    "code": "BK0800",
                    "name": "人工智能",
                    "change": 3.5,
                    "rank": 2,
                    "capital_inflow": 12.8,
                    "stocks_count": 86,
                    "up_count": 71,
                    "up_ratio": 0.826,
                    "limit_up_count": 6
                }
            ]
        """
        # 复用v1.0的板块数据采集
        sectors = self.sector_collector.get_sector_ranking()
        
        # 增强：获取板块内个股详情
        enhanced_sectors = []
        for sector in sectors[:20]:  # 只处理前20个
            sector_detail = self._enhance_sector_data(sector)
            enhanced_sectors.append(sector_detail)
        
        return enhanced_sectors
    
    def get_stock_capital_detail(self, code: str) -> dict:
        """
        获取个股资金详情 - 增强现有功能
        
        Returns:
            {
                "code": "603019",
                "main_net": 8500,      # 主力净流入(万)
                "super_net": 5200,     # 超大单净流入
                "big_net": 3300,       # 大单净流入
                "medium_net": -2100,   # 中单净流入
                "small_net": -6400,    # 小单净流入
                "big_ratio": 0.72,     # 超大单+大单占比
                "inflow_ratio": 0.12,  # 净流入占成交额比
                "total_amount": 70800  # 总成交额(万)
            }
        """
        # 复用v1.0的个股资金流向采集
        capital_data = self.stock_collector.get_capital_flow(code)
        
        # 计算所需指标
        main_net = capital_data.get("main_net", 0)
        super_net = capital_data.get("super_net", 0)
        big_net = capital_data.get("big_net", 0)
        total_net = capital_data.get("total_net", 1)  # 防止除零
        
        big_ratio = (super_net + big_net) / total_net if total_net > 0 else 0
        inflow_ratio = main_net / capital_data.get("total_amount", 1) if capital_data.get("total_amount", 0) > 0 else 0
        
        return {
            "code": code,
            "main_net": main_net,
            "super_net": super_net,
            "big_net": big_net,
            "medium_net": capital_data.get("medium_net", 0),
            "small_net": capital_data.get("small_net", 0),
            "big_ratio": round(big_ratio, 3),
            "inflow_ratio": round(inflow_ratio, 3),
            "total_amount": capital_data.get("total_amount", 0)
        }
    
    def _enhance_sector_data(self, sector: dict) -> dict:
        """增强板块数据"""
        # 获取板块内个股列表
        sector_stocks = self.sector_collector.get_sector_stocks(sector["code"])
        
        # 计算上涨比例
        total_stocks = len(sector_stocks)
        up_stocks = sum(1 for stock in sector_stocks if stock.get("change", 0) > 0)
        up_ratio = up_stocks / total_stocks if total_stocks > 0 else 0
        
        # 获取涨停家数
        limit_up_stocks = [s for s in sector_stocks if s.get("change", 0) >= 9.9]
        
        return {
            **sector,
            "stocks_count": total_stocks,
            "up_count": up_stocks,
            "up_ratio": round(up_ratio, 3),
            "limit_up_count": len(limit_up_stocks)
        }
```

### 3.2 数据源配置（保持v1.0原样）

**数据源优先级保持不变**:

```
实时行情: 东方财富API > 同花顺 > akshare
资金流向: 东方财富API > 东方财富网站
板块数据: 东方财富网站 > akshare
财务数据: tushare > 东方财富网站
新闻资讯: 东方财富网站 > 新浪财经
```

**主要数据源**:
1. **东方财富API** - 实时行情、资金流向、龙虎榜
2. **东方财富网站** - 板块数据、新闻资讯、财务数据
3. **同花顺网站** - 自选股行情、技术分析
4. **akshare库** - 多种数据接口
5. **tushare库** - 专业金融数据（需token）

**备用数据源**:
1. **新浪财经** - 行情数据、新闻
2. **腾讯财经** - 市场数据
3. **网易财经** - 历史数据

### 3.3 数据采集增强方法

基于现有采集器，通过封装层实现T+1策略所需的数据格式：

```python
# core/data_engine/collectors/t1_data_adapter.py

class T1DataAdapter:
    """T+1数据适配器 - 基于现有数据源封装"""
    
    def __init__(self):
        self.facade = DataCollectorFacade()
    
    def get_environment_data(self) -> dict:
        """
        获取大盘环境数据
        
        复用数据源：
        - 东方财富API: 指数行情
        - 东方财富网站: 涨跌家数
        - 东方财富API: 北向资金
        """
        return {
            "indices": self.facade.get_index_data(),
            "breadth": self.facade.get_market_breadth(),
            "north_flow": self.facade.get_north_flow()
        }
    
    def get_sector_candidates(self, top_n: int = 20) -> list:
        """
        获取板块候选列表
        
        复用数据源：
        - 东方财富网站: 板块排名
        - 东方财富API: 板块资金流向
        """
        return self.facade.get_sector_ranking_detail()[:top_n]
    
    def get_stock_candidates(self, codes: list) -> list:
        """
        获取个股候选列表
        
        复用数据源：
        - 东方财富API: 实时行情
        - 东方财富API: 资金流向
        - 东方财富网站: 基本面数据
        """
        candidates = []
        for code in codes:
            quote = self.facade.stock_collector.get_realtime_quote([code]).get(code, {})
            capital = self.facade.get_stock_capital_detail(code)
            info = self.facade.stock_collector.get_stock_info(code)
            
            candidates.append({
                "code": code,
                "name": quote.get("name", ""),
                "price": quote.get("price", 0),
                "change": quote.get("change", 0),
                "volume": quote.get("volume", 0),
                "amount": quote.get("amount", 0),
                "capital": capital,
                "info": info
            })
        
        return candidates
```

---

## 四、分析引擎升级

### 4.1 大盘环境分析器(新增)

```python
# core/analyzer/market/environment_analyzer.py

class EnvironmentAnalyzer:
    """大盘环境分析器 - v2.0新增"""
    
    # 可操作条件阈值
    TRADABLE_THRESHOLDS = {
        "index_change_min": -1.5,        # 指数涨跌幅下限(%)
        "up_count_min": 1500,            # 上涨家数下限
        "limit_down_max": 10,            # 跌停家数上限
        "north_outflow_max": 50          # 北向流出上限(亿元)
    }
    
    # 空仓信号阈值
    STOP_SIGNALS = {
        "index_drop_max": -2.0,          # 指数跳水阈值(%)
        "down_count_max": 3000,          # 下跌家数阈值
        "consecutive_stop_loss": 2       # 连续止损次数
    }
    
    def __init__(self):
        self.market_collector = MarketCollector()
        self.circuit_breaker = CircuitBreaker()
    
    def analyze(self) -> EnvironmentResult:
        """
        分析大盘环境
        
        Returns:
            EnvironmentResult:
                - tradable: bool           # 是否可操作
                - score: int               # 环境评分(0-100)
                - level: str               # 环境等级(excellent/good/normal/poor/stop)
                - signals: list[str]       # 信号列表
                - warnings: list[str]      # 风险警告
                - data: dict               # 原始数据
        """
        result = EnvironmentResult()
        
        # 1. 采集大盘数据
        market_data = self._collect_market_data()
        result.data = market_data
        
        # 2. 检查空仓信号
        stop_signals = self._check_stop_signals(market_data)
        if stop_signals:
            result.tradable = False
            result.level = "stop"
            result.warnings = stop_signals
            result.score = 0
            return result
        
        # 3. 检查可操作条件
        tradable, signals = self._check_tradable_conditions(market_data)
        result.tradable = tradable
        result.signals = signals
        
        # 4. 计算环境评分
        result.score = self._calculate_score(market_data)
        result.level = self._get_level(result.score)
        
        # 5. 检查熔断状态
        if self.circuit_breaker.is_triggered():
            result.tradable = False
            result.warnings.append("⚠️ 触发熔断机制，暂停操作")
        
        return result
    
    def _collect_market_data(self) -> dict:
        """采集大盘数据"""
        return {
            "indices": {
                "sh": self.market_collector.get_index_change("000001"),
                "cy": self.market_collector.get_index_change("399006")
            },
            "breadth": self.market_collector.get_market_breadth(),
            "north_flow": self.market_collector.get_north_flow()
        }
    
    def _check_stop_signals(self, data: dict) -> list:
        """检查空仓信号"""
        warnings = []
        
        # 指数跳水
        sh_change = data["indices"]["sh"]["change_pct"]
        cy_change = data["indices"]["cy"]["change_pct"]
        if sh_change < self.STOP_SIGNALS["index_drop_max"] or \
           cy_change < self.STOP_SIGNALS["index_drop_max"]:
            warnings.append(f"❌ 指数跳水: 上证{sh_change}%, 创业板{cy_change}%")
        
        # 恐慌杀跌
        down_count = data["breadth"]["down_count"]
        if down_count > self.STOP_SIGNALS["down_count_max"]:
            warnings.append(f"❌ 恐慌杀跌: {down_count}只个股下跌")
        
        return warnings
    
    def _check_tradable_conditions(self, data: dict) -> tuple:
        """检查可操作条件"""
        signals = []
        tradable = True
        
        # 1. 指数涨跌幅
        sh_change = data["indices"]["sh"]["change_pct"]
        cy_change = data["indices"]["cy"]["change_pct"]
        if sh_change > self.TRADABLE_THRESHOLDS["index_change_min"] and \
           cy_change > self.TRADABLE_THRESHOLDS["index_change_min"]:
            signals.append(f"✅ 指数表现正常: 上证{sh_change}%, 创业板{cy_change}%")
        else:
            signals.append(f"⚠️ 指数偏弱: 上证{sh_change}%, 创业板{cy_change}%")
            tradable = False
        
        # 2. 市场宽度
        up_count = data["breadth"]["up_count"]
        if up_count >= self.TRADABLE_THRESHOLDS["up_count_min"]:
            signals.append(f"✅ 上涨家数{up_count}家，赚钱效应良好")
        else:
            signals.append(f"⚠️ 上涨家数仅{up_count}家，赚钱效应不足")
            tradable = False
        
        # 3. 跌停家数
        limit_down = data["breadth"]["limit_down_non_st"]
        if limit_down < self.TRADABLE_THRESHOLDS["limit_down_max"]:
            signals.append(f"✅ 跌停{limit_down}家，无恐慌情绪")
        else:
            signals.append(f"⚠️ 跌停{limit_down}家，需警惕风险")
        
        # 4. 北向资金
        north_flow = data["north_flow"]["total_flow"]
        if north_flow > -self.TRADABLE_THRESHOLDS["north_outflow_max"]:
            signals.append(f"✅ 北向资金净流入{north_flow}亿")
        else:
            signals.append(f"⚠️ 北向资金净流出{abs(north_flow)}亿")
        
        return tradable, signals
    
    def _calculate_score(self, data: dict) -> int:
        """计算环境评分"""
        score = 50  # 基础分
        
        # 指数表现 (+/-20分)
        sh_change = data["indices"]["sh"]["change_pct"]
        cy_change = data["indices"]["cy"]["change_pct"]
        avg_change = (sh_change + cy_change) / 2
        score += min(20, max(-20, avg_change * 10))
        
        # 市场宽度 (+/-15分)
        up_count = data["breadth"]["up_count"]
        total = up_count + data["breadth"]["down_count"]
        up_ratio = up_count / total if total > 0 else 0
        score += int((up_ratio - 0.5) * 30)
        
        # 北向资金 (+/-10分)
        north_flow = data["north_flow"]["total_flow"]
        score += min(10, max(-10, north_flow))
        
        # 跌停惩罚 (-5分)
        limit_down = data["breadth"]["limit_down_non_st"]
        score -= min(5, limit_down)
        
        return max(0, min(100, score))
    
    def _get_level(self, score: int) -> str:
        """获取环境等级"""
        if score >= 80:
            return "excellent"
        elif score >= 60:
            return "good"
        elif score >= 40:
            return "normal"
        elif score >= 20:
            return "poor"
        else:
            return "stop"
```

### 4.2 热点板块筛选器(新增)

```python
# core/analyzer/sector/hot_sector_filter.py

class HotSectorFilter:
    """热点板块筛选器 - v2.0新增"""
    
    # 筛选标准
    CRITERIA = {
        "rank_max": 10,                  # 涨幅排名上限
        "change_min": 2.0,               # 板块涨幅下限(%)
        "capital_inflow_min": 5,         # 主力净流入下限(亿元)
        "up_ratio_min": 0.7,             # 板块内上涨家数占比下限
        "limit_up_min": 3                # 涨停家数下限(换手板)
    }
    
    def __init__(self):
        self.sector_collector = SectorCollector()
    
    def filter(self, sector_type: str = "all") -> list:
        """
        筛选热点板块
        
        Args:
            sector_type: 板块类型 (industry/concept/all)
        
        Returns:
            list[SectorCandidate]:
                - code: str
                - name: str
                - score: int
                - change: float
                - capital_inflow: float
                - up_ratio: float
                - limit_up_count: int
                - matches: list[str]
                - catalysts: list[dict]
        """
        candidates = []
        
        # 1. 获取板块排名
        sectors = self._get_all_sectors(sector_type)
        
        # 2. 逐个筛选
        for sector in sectors:
            if self._check_criteria(sector):
                candidate = self._build_candidate(sector)
                candidates.append(candidate)
        
        # 3. 按得分排序
        candidates.sort(key=lambda x: x["score"], reverse=True)
        
        return candidates[:10]  # 返回前10个
    
    def _get_all_sectors(self, sector_type: str) -> list:
        """获取所有板块数据"""
        sectors = []
        
        if sector_type in ["industry", "all"]:
            industry = self.sector_collector.get_sector_ranking("industry")
            sectors.extend(industry)
        
        if sector_type in ["concept", "all"]:
            concept = self.sector_collector.get_sector_ranking("concept")
            sectors.extend(concept)
        
        return sectors
    
    def _check_criteria(self, sector: dict) -> bool:
        """检查筛选条件"""
        # 涨幅排名
        if sector["rank"] > self.CRITERIA["rank_max"]:
            return False
        
        # 板块涨幅
        if sector["change"] < self.CRITERIA["change_min"]:
            return False
        
        # 资金流入
        if sector["capital_inflow"] < self.CRITERIA["capital_inflow_min"]:
            return False
        
        # 板块内上涨比
        detail = self.sector_collector.get_sector_stocks_detail(sector["code"])
        if detail["up_ratio"] < self.CRITERIA["up_ratio_min"]:
            return False
        
        # 涨停家数
        if detail["limit_up_count"] < self.CRITERIA["limit_up_min"]:
            return False
        
        # 尾盘突袭检查
        stability = self.sector_collector.get_sector_intraday_stability(sector["code"])
        if stability["tail_pump"]:
            return False
        
        return True
    
    def _build_candidate(self, sector: dict) -> dict:
        """构建候选板块"""
        detail = self.sector_collector.get_sector_stocks_detail(sector["code"])
        catalysts = self.sector_collector.get_sector_catalyst(sector["code"])
        
        score = self._calculate_score(sector, detail, catalysts)
        matches = self._get_matches(sector, detail)
        
        return {
            "code": sector["code"],
            "name": sector["name"],
            "score": score,
            "change": sector["change"],
            "rank": sector["rank"],
            "capital_inflow": sector["capital_inflow"],
            "up_ratio": detail["up_ratio"],
            "limit_up_count": detail["limit_up_count"],
            "matches": matches,
            "catalysts": catalysts
        }
    
    def _calculate_score(self, sector: dict, detail: dict, catalysts: list) -> int:
        """计算板块得分"""
        score = 0
        
        # 涨幅排名 (最高30分)
        if sector["rank"] <= 3:
            score += 30
        elif sector["rank"] <= 5:
            score += 25
        elif sector["rank"] <= 10:
            score += 20
        
        # 资金流入 (最高30分)
        inflow = sector["capital_inflow"]
        if inflow >= 20:
            score += 30
        elif inflow >= 10:
            score += 25
        elif inflow >= 5:
            score += 20
        
        # 板块联动性 (最高20分)
        if detail["up_ratio"] >= 0.8:
            score += 20
        elif detail["up_ratio"] >= 0.7:
            score += 15
        
        # 涨停家数 (最高15分)
        if detail["limit_up_count"] >= 5:
            score += 15
        elif detail["limit_up_count"] >= 3:
            score += 10
        
        # 催化因素 (最高5分)
        if catalysts:
            score += min(5, len(catalysts) * 3)
        
        return score
    
    def _get_matches(self, sector: dict, detail: dict) -> list:
        """获取匹配条件"""
        matches = []
        
        matches.append(f"✅ 涨幅排名#{sector['rank']}")
        matches.append(f"✅ 涨幅{sector['change']}%")
        matches.append(f"✅ 主力净流入{sector['capital_inflow']}亿")
        matches.append(f"✅ 板块内{detail['up_ratio']*100:.0f}%个股上涨")
        matches.append(f"✅ {detail['limit_up_count']}只换手涨停")
        
        return matches
```

### 4.3 个股精准筛选器(新增)

```python
# core/analyzer/stock/stock_selector.py

class StockSelector:
    """个股精准筛选器 - v2.0新增"""
    
    # 资金筛选标准
    CAPITAL_CRITERIA = {
        "main_inflow_min": 3000,         # 主力净流入下限(万元)
        "big_ratio_min": 0.6,            # 超大单+大单占比下限
        "inflow_ratio_min": 0.08,        # 净流入占成交额比下限
        "intraday_stable": True          # 分时资金流入稳定
    }
    
    # 量价筛选标准
    PRICE_CRITERIA = {
        "change_min": 3.0,               # 涨幅下限(%)
        "change_max": 8.0,               # 涨幅上限(%)
        "above_avg_line": True,          # 在分时均线上方
        "volume_increase_min": 1.2       # 量能放大倍数
    }
    
    # 基本面筛选标准
    FUNDAMENTAL_CRITERIA = {
        "float_cap_min": 30,             # 流通市值下限(亿)
        "float_cap_max": 500,            # 流通市值上限(亿)
        "not_st": True,                  # 排除ST
        "no_unlock_30d": True,           # 30天内无大额解禁
        "no_risk_events": True,          # 无风险事件
        "no_high_board": True            # 非高位连板
    }
    
    def __init__(self):
        self.stock_collector = StockCollector()
        self.intraday_collector = IntradayCollector()
    
    def select(self, hot_sectors: list) -> list:
        """
        从热点板块中筛选个股
        
        Args:
            hot_sectors: 热点板块列表
        
        Returns:
            list[StockCandidate]:
                - code: str
                - name: str
                - sector: str
                - score: int
                - price: float
                - change: float
                - capital_inflow: float
                - buy_range: dict
                - signals: list[str]
        """
        candidates = []
        
        for sector in hot_sectors:
            stocks = self._get_sector_stocks(sector)
            for stock in stocks:
                if self._check_all_criteria(stock):
                    candidate = self._build_candidate(stock, sector)
                    candidates.append(candidate)
        
        # 按得分排序
        candidates.sort(key=lambda x: x["score"], reverse=True)
        
        return candidates[:10]
    
    def _check_all_criteria(self, stock: dict) -> bool:
        """检查所有筛选条件"""
        return (
            self._check_capital_criteria(stock) and
            self._check_price_criteria(stock) and
            self._check_fundamental_criteria(stock) and
            not self._check_tail_pump(stock)
        )
    
    def _check_capital_criteria(self, stock: dict) -> bool:
        """检查资金条件"""
        flow = self.stock_collector.get_capital_flow_detail(stock["code"])
        
        # 主力净流入
        if flow["main_net"] < self.CAPITAL_CRITERIA["main_inflow_min"]:
            return False
        
        # 超大单+大单占比
        if flow["big_ratio"] < self.CAPITAL_CRITERIA["big_ratio_min"]:
            return False
        
        # 净流入占成交额比
        if flow["inflow_ratio"] < self.CAPITAL_CRITERIA["inflow_ratio_min"]:
            return False
        
        # 分时资金稳定性
        intraday_flow = self.stock_collector.get_intraday_capital_flow(stock["code"])
        if self._is_tail_sudden_inflow(intraday_flow):
            return False
        
        return True
    
    def _check_price_criteria(self, stock: dict) -> bool:
        """检查量价条件"""
        # 涨幅区间
        change = stock["change"]
        if change < self.PRICE_CRITERIA["change_min"] or \
           change > self.PRICE_CRITERIA["change_max"]:
            return False
        
        # 分时均线位置
        position = self.intraday_collector.check_price_position(stock["code"])
        if not position["above_avg"]:
            return False
        
        # 量能放大
        if stock["volume_ratio"] < self.PRICE_CRITERIA["volume_increase_min"]:
            return False
        
        return True
    
    def _check_fundamental_criteria(self, stock: dict) -> bool:
        """检查基本面条件"""
        info = self.stock_collector.get_stock_info(stock["code"])
        
        # 流通市值
        if info["float_cap"] < self.FUNDAMENTAL_CRITERIA["float_cap_min"] or \
           info["float_cap"] > self.FUNDAMENTAL_CRITERIA["float_cap_max"]:
            return False
        
        # ST检查
        if info["is_st"]:
            return False
        
        # 风险事件检查
        risks = self.stock_collector.check_risk_events(stock["code"])
        if risks:
            return False
        
        # 高位连板检查
        if info["continuous_board"] >= 2:
            return False
        
        return True
    
    def _check_tail_pump(self, stock: dict) -> bool:
        """检查尾盘诱多"""
        result = self.stock_collector.check_tail_pump(stock["code"])
        return result["is_tail_pump"]
    
    def _build_candidate(self, stock: dict, sector: dict) -> dict:
        """构建候选个股"""
        flow = self.stock_collector.get_capital_flow_detail(stock["code"])
        position = self.intraday_collector.check_price_position(stock["code"])
        
        score = self._calculate_score(stock, flow, sector)
        signals = self._get_signals(stock, flow)
        
        return {
            "code": stock["code"],
            "name": stock["name"],
            "sector": sector["name"],
            "score": score,
            "price": stock["price"],
            "change": stock["change"],
            "capital_inflow": flow["main_net"],
            "inflow_ratio": flow["inflow_ratio"],
            "float_cap": stock["float_cap"],
            "avg_price": position["avg"],
            "buy_range": {
                "min": position["avg"],
                "max": position["buy_price_max"]
            },
            "signals": signals
        }
    
    def _calculate_score(self, stock: dict, flow: dict, sector: dict) -> int:
        """计算个股得分"""
        score = 0
        
        # 资金强度 (最高40分)
        if flow["main_net"] >= 10000:
            score += 40
        elif flow["main_net"] >= 5000:
            score += 30
        elif flow["main_net"] >= 3000:
            score += 20
        
        # 资金质量 (最高20分)
        if flow["big_ratio"] >= 0.8:
            score += 20
        elif flow["big_ratio"] >= 0.7:
            score += 15
        elif flow["big_ratio"] >= 0.6:
            score += 10
        
        # 涨幅位置 (最高20分)
        change = stock["change"]
        if 4 <= change <= 6:
            score += 20  # 最佳区间
        elif 3 <= change < 4 or 6 < change <= 8:
            score += 15
        
        # 板块加成 (最高20分)
        score += int(sector["score"] * 0.2)
        
        return score
    
    def _get_signals(self, stock: dict, flow: dict) -> list:
        """获取信号列表"""
        signals = []
        
        signals.append(f"✅ 主力净流入{flow['main_net']}万(占比{flow['inflow_ratio']*100:.1f}%)")
        signals.append(f"✅ 涨幅{stock['change']}%，在3%-8%区间")
        signals.append(f"✅ 全天在分时均线上方")
        signals.append(f"✅ 量能放大{stock['volume_ratio']*100:.0f}%")
        signals.append(f"✅ 流通市值{stock['float_cap']}亿")
        
        return signals
```

---

## 五、策略模块(新增)

### 5.1 T+1策略核心

```python
# core/analyzer/strategy/t1_strategy.py

class T1Strategy:
    """T+1策略核心 - v2.0新增"""
    
    def __init__(self):
        self.env_analyzer = EnvironmentAnalyzer()
        self.sector_filter = HotSectorFilter()
        self.stock_selector = StockSelector()
        self.signal_monitor = SignalMonitor()
        self.sell_reminder = SellReminder()
    
    def run_full_analysis(self) -> dict:
        """
        运行完整分析流程
        
        Returns:
            {
                "environment": EnvironmentResult,
                "hot_sectors": list[SectorCandidate],
                "stock_candidates": list[StockCandidate],
                "buy_signals": list[BuySignal],
                "timestamp": str
            }
        """
        result = {
            "environment": None,
            "hot_sectors": [],
            "stock_candidates": [],
            "buy_signals": [],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 1. 大盘环境分析
        env = self.env_analyzer.analyze()
        result["environment"] = env
        
        if not env.tradable:
            return result
        
        # 2. 热点板块筛选
        sectors = self.sector_filter.filter()
        result["hot_sectors"] = sectors
        
        if not sectors:
            return result
        
        # 3. 个股精准筛选
        stocks = self.stock_selector.select(sectors)
        result["stock_candidates"] = stocks
        
        # 4. 生成买入信号(仅在买入窗口)
        if self._is_in_buy_window():
            signals = self.signal_monitor.monitor(stocks)
            result["buy_signals"] = signals
        
        return result
    
    def check_positions(self) -> list:
        """检查持仓，生成卖出信号"""
        return self.sell_reminder.check_positions()
    
    def _is_in_buy_window(self) -> bool:
        """检查是否在买入窗口"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        return "14:50" <= current_time <= "14:57"
```

### 5.2 尾盘信号监控器

```python
# core/analyzer/strategy/signal_monitor.py

class SignalMonitor:
    """尾盘信号监控器 - v2.0新增"""
    
    # 时间窗口
    TIME_WINDOWS = {
        "observe_start": "14:30",
        "observe_end": "14:50",
        "buy_start": "14:50",
        "buy_end": "14:57"
    }
    
    # 价格规则
    PRICE_RULES = {
        "max_above_avg": 0.01,           # 最高买入价不超过均线上方1%
        "break_avg_timeout": 30          # 跌破均线后恢复超时(秒)
    }
    
    def __init__(self):
        self.intraday_collector = IntradayCollector()
    
    def monitor(self, candidates: list) -> list:
        """
        监控候选个股，生成买入信号
        
        Args:
            candidates: 候选个股列表
        
        Returns:
            list[BuySignal]
        """
        signals = []
        
        for candidate in candidates:
            signal = self._generate_signal(candidate)
            if signal:
                signals.append(signal)
        
        return signals
    
    def _generate_signal(self, candidate: dict) -> dict:
        """生成买入信号"""
        now = datetime.now()
        current_time = now.strftime("%H:%M:%S")
        
        # 检查时间窗口
        if not self._is_in_buy_window():
            return None
        
        # 获取实时价格
        position = self.intraday_collector.check_price_position(candidate["code"])
        
        # 检查价格位置
        if position["current"] > position["avg"] * (1 + self.PRICE_RULES["max_above_avg"]):
            return None  # 价格过高
        
        if position["current"] < position["avg"]:
            # 检查是否刚跌破均线
            if not self._check_recovery(candidate["code"]):
                return None  # 跌破均线未恢复
        
        return {
            "action": "BUY",
            "code": candidate["code"],
            "name": candidate["name"],
            "current_price": position["current"],
            "avg_price": position["avg"],
            "buy_price_max": round(position["avg"] * 1.01, 2),
            "sector": candidate["sector"],
            "confidence": candidate["score"],
            "time": current_time
        }
    
    def _is_in_buy_window(self) -> bool:
        """检查是否在买入窗口"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        return self.TIME_WINDOWS["buy_start"] <= current_time <= self.TIME_WINDOWS["buy_end"]
    
    def _check_recovery(self, code: str) -> bool:
        """检查是否恢复到均线上方"""
        # 30秒内是否恢复
        # 实现需要分时数据追踪
        pass
```

### 5.3 次日卖出提醒器

```python
# core/analyzer/strategy/sell_reminder.py

class SellReminder:
    """次日卖出提醒器 - v2.0新增"""
    
    # 止盈规则
    TAKE_PROFIT_RULES = {
        "high_open_3pct": {
            "threshold": 3.0,
            "first_sell": 0.5,
            "remaining_trigger": 5.0
        },
        "high_open_0_3pct": {
            "sell_trigger": 3.0
        },
        "low_open_flip": {
            "flip_time": 600,
            "sell_trigger": 2.0
        },
        "deadline": "10:30"
    }
    
    # 止损规则
    STOP_LOSS_RULES = {
        "absolute_stop": -2.0,
        "no_flip_time": 600,
        "break_prev_avg": True
    }
    
    def __init__(self):
        self.stock_collector = StockCollector()
        self.intraday_collector = IntradayCollector()
        self.position_manager = PositionManager()
    
    def check_positions(self) -> list:
        """
        检查所有持仓，生成卖出信号
        
        Returns:
            list[SellSignal]
        """
        positions = self.position_manager.get_holding_positions()
        signals = []
        
        for position in positions:
            signal = self._check_position(position)
            if signal:
                signals.append(signal)
        
        return signals
    
    def _check_position(self, position: dict) -> dict:
        """检查单个持仓"""
        code = position["code"]
        current_price = self.stock_collector.get_realtime_quote([code])[code]["price"]
        buy_price = position["buy_price"]
        change = (current_price - buy_price) / buy_price * 100
        
        # 检查止损
        if change <= self.STOP_LOSS_RULES["absolute_stop"]:
            return self._create_stop_loss_signal(position, current_price, "触发-2%止损线")
        
        # 检查低开无法翻红
        if self._check_no_flip(position):
            return self._create_stop_loss_signal(position, current_price, "低开10分钟未翻红")
        
        # 检查止盈
        open_change = self._get_open_change(code)
        
        if open_change >= 3.0:
            return self._create_take_profit_signal(position, current_price, "高开≥3%", 0.5)
        elif open_change > 0:
            if change >= 3.0:
                return self._create_take_profit_signal(position, current_price, "冲高≥3%", 1.0)
        elif open_change <= 0:
            if self._check_flip_and_rise(position):
                return self._create_take_profit_signal(position, current_price, "低开翻红冲高≥2%", 1.0)
        
        return None
    
    def _create_stop_loss_signal(self, position: dict, price: float, reason: str) -> dict:
        """创建止损信号"""
        return {
            "action": "SELL_ALL",
            "code": position["code"],
            "name": position["name"],
            "current_price": price,
            "buy_price": position["buy_price"],
            "loss_pct": round((price - position["buy_price"]) / position["buy_price"] * 100, 2),
            "reason": reason,
            "urgency": "HIGH"
        }
    
    def _create_take_profit_signal(self, position: dict, price: float, reason: str, ratio: float) -> dict:
        """创建止盈信号"""
        return {
            "action": "SELL",
            "code": position["code"],
            "name": position["name"],
            "current_price": price,
            "buy_price": position["buy_price"],
            "profit_pct": round((price - position["buy_price"]) / position["buy_price"] * 100, 2),
            "reason": reason,
            "sell_ratio": ratio,
            "urgency": "MEDIUM"
        }
```

---

## 六、执行模块(新增)

### 6.1 持仓管理器

```python
# core/executor/position_manager.py

class PositionManager:
    """持仓管理器 - v2.0新增"""
    
    def __init__(self, db_path: str):
        self.db = Database(db_path)
    
    def add_position(self, position: dict) -> int:
        """添加持仓"""
        sql = """
            INSERT INTO positions 
            (code, name, sector, buy_date, buy_time, buy_price, buy_amount, quantity)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        return self.db.execute(sql, (
            position["code"],
            position["name"],
            position["sector"],
            position["buy_date"],
            position["buy_time"],
            position["buy_price"],
            position["buy_amount"],
            position["quantity"]
        ))
    
    def get_holding_positions(self) -> list:
        """获取当前持仓"""
        sql = """
            SELECT * FROM positions 
            WHERE status = 'holding' 
            ORDER BY buy_date, buy_time
        """
        return self.db.query(sql)
    
    def close_position(self, position_id: int, sell_price: float) -> dict:
        """平仓"""
        position = self.get_position(position_id)
        
        sql = """
            UPDATE positions 
            SET status = 'sold', 
                sell_date = ?, 
                sell_time = ?, 
                sell_price = ?, 
                profit_pct = ?,
                updated_at = ?
            WHERE id = ?
        """
        profit_pct = (sell_price - position["buy_price"]) / position["buy_price"] * 100
        
        self.db.execute(sql, (
            datetime.now().strftime("%Y-%m-%d"),
            datetime.now().strftime("%H:%M:%S"),
            sell_price,
            round(profit_pct, 2),
            datetime.now(),
            position_id
        ))
        
        return {
            "position": position,
            "sell_price": sell_price,
            "profit_pct": profit_pct
        }
    
    def get_position_stats(self) -> dict:
        """获取持仓统计"""
        sql = """
            SELECT 
                COUNT(*) as total_trades,
                SUM(CASE WHEN profit_pct > 0 THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN profit_pct <= 0 THEN 1 ELSE 0 END) as losses,
                AVG(profit_pct) as avg_profit,
                MAX(profit_pct) as max_profit,
                MIN(profit_pct) as min_profit
            FROM positions 
            WHERE status = 'sold'
        """
        return self.db.query_one(sql)
```

### 6.2 交易日志

```python
# core/executor/trade_logger.py

class TradeLogger:
    """交易日志 - v2.0新增"""
    
    def __init__(self, db_path: str):
        self.db = Database(db_path)
    
    def log_trade(self, trade: dict) -> int:
        """记录交易"""
        sql = """
            INSERT INTO trade_log 
            (date, time, action, code, name, price, quantity, amount, profit_pct, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return self.db.execute(sql, (
            trade["date"],
            trade["time"],
            trade["action"],
            trade["code"],
            trade["name"],
            trade["price"],
            trade["quantity"],
            trade["amount"],
            trade.get("profit_pct"),
            trade.get("reason")
        ))
    
    def get_daily_trades(self, date: str) -> list:
        """获取当日交易记录"""
        sql = "SELECT * FROM trade_log WHERE date = ? ORDER BY time"
        return self.db.query(sql, (date,))
    
    def get_trade_stats(self, start_date: str, end_date: str) -> dict:
        """获取交易统计"""
        sql = """
            SELECT 
                COUNT(*) as total_trades,
                SUM(CASE WHEN action = 'buy' THEN 1 ELSE 0 END) as buys,
                SUM(CASE WHEN action = 'sell' THEN 1 ELSE 0 END) as sells,
                SUM(CASE WHEN profit_pct > 0 THEN 1 ELSE 0 END) as wins,
                AVG(CASE WHEN action = 'sell' THEN profit_pct END) as avg_profit
            FROM trade_log 
            WHERE date BETWEEN ? AND ?
        """
        return self.db.query_one(sql, (start_date, end_date))
```

### 6.3 熔断器

```python
# core/executor/circuit_breaker.py

class CircuitBreaker:
    """熔断器 - v2.0新增"""
    
    def __init__(self):
        self.consecutive_losses = 0
        self.daily_trades = 0
        self.daily_losses = 0
        self.last_reset = datetime.now().date()
    
    def check_tradable(self) -> tuple:
        """检查是否可交易"""
        self._check_reset()
        
        # 连续2笔止损 → 当日暂停
        if self.consecutive_losses >= 2:
            return False, "连续2笔止损，当日暂停操作"
        
        # 当日亏损超限 → 暂停
        if self.daily_losses >= 3:
            return False, "当日亏损超限，暂停操作"
        
        return True, "可交易"
    
    def record_trade(self, result: str):
        """记录交易结果"""
        self._check_reset()
        
        if result == "loss":
            self.consecutive_losses += 1
            self.daily_losses += 1
        else:
            self.consecutive_losses = 0
        
        self.daily_trades += 1
    
    def is_triggered(self) -> bool:
        """检查是否触发熔断"""
        tradable, _ = self.check_tradable()
        return not tradable
    
    def _check_reset(self):
        """检查是否需要重置"""
        today = datetime.now().date()
        if today != self.last_reset:
            self.consecutive_losses = 0
            self.daily_trades = 0
            self.daily_losses = 0
            self.last_reset = today
```

---

## 七、数据库升级

### 7.1 新增表结构

```sql
-- T+1策略数据库 (data/database/t1_strategy.db)

-- 持仓记录表
CREATE TABLE positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code VARCHAR(10) NOT NULL,
    name VARCHAR(50) NOT NULL,
    sector VARCHAR(50),
    buy_date DATE NOT NULL,
    buy_time TIME NOT NULL,
    buy_price DECIMAL(10, 2) NOT NULL,
    buy_amount DECIMAL(10, 2) NOT NULL,
    quantity INTEGER NOT NULL,
    status VARCHAR(20) DEFAULT 'holding',
    sell_date DATE,
    sell_time TIME,
    sell_price DECIMAL(10, 2),
    profit_pct DECIMAL(5, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 交易信号表
CREATE TABLE trade_signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL,
    time TIME NOT NULL,
    signal_type VARCHAR(20) NOT NULL,
    code VARCHAR(10) NOT NULL,
    name VARCHAR(50) NOT NULL,
    sector VARCHAR(50),
    price DECIMAL(10, 2),
    score INTEGER,
    reason TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 大盘环境记录表
CREATE TABLE market_environment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL,
    time TIME NOT NULL,
    sh_change DECIMAL(5, 2),
    cy_change DECIMAL(5, 2),
    up_count INTEGER,
    down_count INTEGER,
    limit_down INTEGER,
    north_flow DECIMAL(10, 2),
    tradable BOOLEAN,
    score INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 板块筛选记录表
CREATE TABLE sector_selection (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL,
    sector_code VARCHAR(20) NOT NULL,
    sector_name VARCHAR(50) NOT NULL,
    change_pct DECIMAL(5, 2),
    rank INTEGER,
    capital_inflow DECIMAL(12, 2),
    up_ratio DECIMAL(5, 2),
    limit_up_count INTEGER,
    score INTEGER,
    selected BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 个股筛选记录表
CREATE TABLE stock_selection (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL,
    code VARCHAR(10) NOT NULL,
    name VARCHAR(50) NOT NULL,
    sector VARCHAR(50),
    change_pct DECIMAL(5, 2),
    capital_inflow DECIMAL(12, 2),
    inflow_ratio DECIMAL(5, 4),
    float_cap DECIMAL(10, 2),
    score INTEGER,
    selected BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 交易日志表
CREATE TABLE trade_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL,
    time TIME NOT NULL,
    action VARCHAR(20) NOT NULL,
    code VARCHAR(10) NOT NULL,
    name VARCHAR(50) NOT NULL,
    price DECIMAL(10, 2),
    quantity INTEGER,
    amount DECIMAL(10, 2),
    profit_pct DECIMAL(5, 2),
    reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 熔断状态表
CREATE TABLE circuit_breaker_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL UNIQUE,
    consecutive_losses INTEGER DEFAULT 0,
    daily_trades INTEGER DEFAULT 0,
    daily_losses INTEGER DEFAULT 0,
    is_triggered BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX idx_positions_date ON positions(buy_date);
CREATE INDEX idx_positions_status ON positions(status);
CREATE INDEX idx_trade_signals_date ON trade_signals(date);
CREATE INDEX idx_market_environment_date ON market_environment(date);
CREATE INDEX idx_sector_selection_date ON sector_selection(date);
CREATE INDEX idx_stock_selection_date ON stock_selection(date);
CREATE INDEX idx_trade_log_date ON trade_log(date);
```

### 7.2 数据迁移脚本

```python
# scripts/upgrade_v2.py

def upgrade_v2():
    """升级到v2.0"""
    
    # 1. 创建新数据库
    create_t1_database()
    
    # 2. 迁移历史数据
    migrate_historical_data()
    
    # 3. 更新配置文件
    update_config_files()
    
    # 4. 验证升级
    verify_upgrade()
    
    print("✅ 升级到v2.0完成")

def create_t1_database():
    """创建T+1策略数据库"""
    db_path = "data/database/t1_strategy.db"
    
    # 执行建表SQL
    with open("scripts/sql/t1_schema.sql", "r") as f:
        sql = f.read()
    
    db = Database(db_path)
    db.execute_script(sql)
    
    print(f"✅ 创建数据库: {db_path}")

def migrate_historical_data():
    """迁移历史数据"""
    # 如果有旧版持仓数据，迁移到新表
    pass

def update_config_files():
    """更新配置文件"""
    # 添加v2.0配置项
    pass

def verify_upgrade():
    """验证升级"""
    # 检查数据库表
    # 检查配置文件
    # 运行测试
    pass
```

---

## 八、定时任务升级

### 8.1 完整任务列表

| 任务ID | 任务名称 | 执行时间 | 功能描述 | 版本 |
|--------|----------|----------|----------|------|
| task_1 | 30分钟资金热点监控 | 09:30,10:00...14:30 | 监控资金流向 | v1.0 |
| task_2 | 盘中深度报告 | 11:30, 14:30 | 深度分析报告 | v1.0 |
| task_3 | 每日市场总结 | 16:00 | 完整市场总结 | v1.0 |
| task_4 | 大盘环境预判 | 14:25 | 判断操作环境 | v2.0 |
| task_5 | 热点板块筛选 | 14:30 | 筛选热点板块 | v2.0 |
| task_6 | 个股精准筛选 | 14:35 | 筛选目标个股 | v2.0 |
| task_7 | 尾盘买入信号 | 14:50 | 生成买入信号 | v2.0 |
| task_8 | 次日卖出提醒 | 09:25 | 推送卖出信号 | v2.0 |
| task_9 | 数据维护 | 02:00 | 清理备份数据 | v1.0 |

### 8.2 OpenClaw Cron配置

```json
[
  {
    "name": "大盘环境预判",
    "schedule": {"kind": "cron", "expr": "25 14 * * 1-5", "tz": "Asia/Shanghai"},
    "payload": {
      "kind": "agentTurn",
      "message": "运行股票分析专业版v2.0的大盘环境预判任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode check_environment。完成后推送环境评估报告到飞书群。"
    },
    "sessionTarget": "isolated",
    "enabled": true,
    "delivery": {"mode": "announce"}
  },
  {
    "name": "热点板块筛选",
    "schedule": {"kind": "cron", "expr": "30 14 * * 1-5", "tz": "Asia/Shanghai"},
    "payload": {
      "kind": "agentTurn",
      "message": "运行股票分析专业版v2.0的热点板块筛选任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode scan_sectors。完成后推送热点板块列表到飞书群。"
    },
    "sessionTarget": "isolated",
    "enabled": true,
    "delivery": {"mode": "announce"}
  },
  {
    "name": "个股精准筛选",
    "schedule": {"kind": "cron", "expr": "35 14 * * 1-5", "tz": "Asia/Shanghai"},
    "payload": {
      "kind": "agentTurn",
      "message": "运行股票分析专业版v2.0的个股精准筛选任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode scan_stocks。完成后推送候选个股列表到飞书群。"
    },
    "sessionTarget": "isolated",
    "enabled": true,
    "delivery": {"mode": "announce"}
  },
  {
    "name": "尾盘买入信号",
    "schedule": {"kind": "cron", "expr": "50 14 * * 1-5", "tz": "Asia/Shanghai"},
    "payload": {
      "kind": "agentTurn",
      "message": "运行股票分析专业版v2.0的尾盘买入信号任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode generate_signals。完成后推送买入信号到飞书群。"
    },
    "sessionTarget": "isolated",
    "enabled": true,
    "delivery": {"mode": "announce"}
  },
  {
    "name": "次日卖出提醒",
    "schedule": {"kind": "cron", "expr": "25 9 * * 1-5", "tz": "Asia/Shanghai"},
    "payload": {
      "kind": "agentTurn",
      "message": "运行股票分析专业版v2.0的次日卖出提醒任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode check_positions。完成后推送卖出信号到飞书群。"
    },
    "sessionTarget": "isolated",
    "enabled": true,
    "delivery": {"mode": "announce"}
  }
]
```

---

## 九、报告模板升级

### 9.1 新增报告模板

#### 大盘环境评估报告

```
📊 大盘环境评估报告
⏰ 时间: {date} {time}

【环境评分】: {score}/100 ({level_text})
【操作建议】: {tradable_text}

📈 指数表现:
• 上证指数: {sh_change}%
• 创业板指: {cy_change}%

📊 市场宽度:
• 上涨家数: {up_count}
• 下跌家数: {down_count}
• 跌停家数: {limit_down}

💰 北向资金:
• 净流入: {north_flow}亿元

{signals}

{warnings}
```

#### 热点板块筛选报告

```
🔥 热点板块筛选报告
⏰ 时间: {date} {time}

【筛选结果】: 共{count}个板块符合条件

{#each sectors}
【{rank}】{name}
• 涨幅: {change}% | 排名: #{rank}
• 主力净流入: {capital_inflow}亿
• 板块内上涨比: {up_ratio}%
• 涨停家数: {limit_up_count}
• 综合得分: {score}
{matches}
{/each}
```

#### 个股候选池报告

```
🎯 个股候选池报告
⏰ 时间: {date} {time}

【筛选结果】: 共{count}只个股符合条件

{#each candidates}
【{rank}】{code} {name}
• 所属板块: {sector}
• 当前价格: {price} (涨幅{change}%)
• 主力净流入: {capital_inflow}万 (占比{inflow_ratio}%)
• 流通市值: {float_cap}亿
• 综合得分: {score}
• 买入区间: {buy_range.min} - {buy_range.max}
{signals}
{/each}

⚠️ 仓位提醒:
• 单只个股仓位≤20%
• 单日总仓位≤40%
```

#### 尾盘买入信号报告

```
🚨 尾盘买入信号
⏰ 时间: {date} {time}

{#each signals}
【买入】{code} {name}
• 所属板块: {sector}
• 当前价格: {current_price}
• 分时均价: {avg_price}
• 最高买入价: {buy_price_max}
• 置信度: {confidence}
• 信号时间: {time}
{/each}

⚠️ 执行提醒:
• 仅在14:50-14:57执行
• 价格不超过均线上方1%
• 跌破均线30秒未恢复则放弃
```

#### 次日卖出提醒报告

```
⚠️ 次日卖出提醒
⏰ 时间: {date} {time}

{#each signals}
【{action_text}】{code} {name}
• 当前价格: {current_price}
• 买入价格: {buy_price}
• 盈亏比例: {profit_pct}%
• 卖出原因: {reason}
• 紧急程度: {urgency}
{#if sell_ratio}
• 卖出比例: {sell_ratio}%
{/if}
{/each}

⚠️ 执行提醒:
• 所有卖出必须在10:30前完成
• 止损信号立即执行
• 止盈信号按规则分批执行
```

---

## 十、配置文件升级

### 10.1 T+1策略配置（新增）

```yaml
# config/t1_strategy.yaml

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

# 大盘环境阈值
market_thresholds:
  tradable:
    index_change_min: -1.5
    up_count_min: 1500
    limit_down_max: 10
    north_outflow_max: 50
  
  stop_signals:
    index_drop_max: -2.0
    down_count_max: 3000
    consecutive_stop_loss: 2

# 板块筛选标准
sector_criteria:
  rank_max: 10
  change_min: 2.0
  capital_inflow_min: 5
  up_ratio_min: 0.7
  limit_up_min: 3

# 个股筛选标准
stock_criteria:
  capital:
    main_inflow_min: 3000
    big_ratio_min: 0.6
    inflow_ratio_min: 0.08
  
  price:
    change_min: 3.0
    change_max: 8.0
    volume_increase_min: 1.2
  
  fundamental:
    float_cap_min: 30
    float_cap_max: 500

# 止盈止损规则
exit_rules:
  take_profit:
    high_open_3pct:
      first_sell: 0.5
      remaining_trigger: 5.0
    high_open_0_3pct:
      sell_trigger: 3.0
    low_open_flip:
      flip_time: 600
      sell_trigger: 2.0
  
  stop_loss:
    absolute_stop: -2.0
    no_flip_time: 600
    break_prev_avg: true

# 风控参数
risk_control:
  consecutive_loss_limit: 2
  daily_loss_limit: 3
  max_retry: 3
```

### 10.2 数据源配置（保持v1.0原样）

```yaml
# config/sources.yaml (保持不变)

sources:
  # 主要数据源
  eastmoney:
    api:
      base_url: "https://push2.eastmoney.com/api/qt"
      timeout: 10
      retry: 3
    
    web:
      base_url: "https://quote.eastmoney.com"
      timeout: 15
      retry: 2
  
  sina:
    api:
      base_url: "https://hq.sinajs.cn"
      timeout: 10
      retry: 2
  
  akshare:
    enabled: true
    timeout: 15
  
  tushare:
    enabled: true
    token: "${TUSHARE_TOKEN}"
    timeout: 15

# 数据缓存配置
cache:
  enabled: true
  ttl:
    realtime: 60
    daily: 3600
  max_size: 1000
```

### 10.3 阈值配置（新增）

```yaml
# config/thresholds.yaml

# 环境评分阈值
environment:
  excellent: 80
  good: 60
  normal: 40
  poor: 20

# 板块评分阈值
sector:
  high_quality: 70
  medium_quality: 50

# 个股评分阈值
stock:
  high_confidence: 80
  medium_confidence: 60
  low_confidence: 40

# 信号有效性阈值
signal:
  min_confidence: 60
  max_price_above_avg: 0.01
  recovery_timeout: 30

# 熔断阈值
circuit_breaker:
  consecutive_loss: 2
  daily_loss: 3
  daily_trade: 5
```

---

## 十一、数据源复用说明

### 11.1 数据采集架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    v1.0 数据采集引擎 (保持不变)                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │MarketCol │ │SectorCol │ │StockCol  │ │CapitalCol│           │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘           │
└───────┼────────────┼────────────┼────────────┼─────────────────┘
        │            │            │            │
        ▼            ▼            ▼            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    v2.0 数据适配层 (新增)                        │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              DataCollectorFacade                          │  │
│  │  • get_index_data()        → 复用MarketCollector          │  │
│  │  • get_market_breadth()    → 复用MarketCollector          │  │
│  │  • get_north_flow()        → 复用CapitalFlowCollector     │  │
│  │  • get_sector_ranking_detail() → 复用SectorCollector      │  │
│  │  • get_stock_capital_detail()  → 复用StockCollector       │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│                    T+1策略分析引擎                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │环境分析器│ │板块筛选器│ │个股筛选器│ │信号监控器│           │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │
└─────────────────────────────────────────────────────────────────┘
```

### 11.2 数据源映射表

| T+1策略需求 | 数据来源 | v1.0采集器 | 数据源 |
|-------------|----------|------------|--------|
| 指数涨跌幅 | 实时行情 | MarketCollector | 东方财富API |
| 涨跌家数 | 市场热度 | MarketCollector | 东方财富网站 |
| 北向资金 | 资金流向 | CapitalFlowCollector | 东方财富API |
| 板块涨幅排名 | 板块数据 | SectorCollector | 东方财富网站 |
| 板块资金流向 | 板块资金 | SectorCollector | 东方财富API |
| 板块内个股 | 板块成分 | SectorCollector | 东方财富网站 |
| 个股行情 | 实时行情 | StockCollector | 东方财富API |
| 个股资金流向 | 资金流向 | StockCollector | 东方财富API |
| 个股基本面 | 财务数据 | StockCollector | tushare/东方财富 |

### 11.3 数据采集频率

| 数据类型 | 采集频率 | 缓存时间 | 说明 |
|----------|----------|----------|------|
| 指数行情 | 实时 | 60秒 | 盘中持续更新 |
| 涨跌家数 | 5分钟 | 300秒 | 东方财富网站解析 |
| 北向资金 | 实时 | 60秒 | 盘中持续更新 |
| 板块排名 | 5分钟 | 300秒 | 盘中持续更新 |
| 个股行情 | 实时 | 60秒 | 按需采集 |
| 个股资金 | 实时 | 60秒 | 按需采集 |

---

## 十二、主入口升级

```python
# main.py (v2.0)

import argparse
from core.data_engine.collectors import *
from core.analyzer.market import EnvironmentAnalyzer
from core.analyzer.sector import HotSectorFilter
from core.analyzer.stock import StockSelector
from core.analyzer.strategy import T1Strategy
from core.reporter import ReportGenerator

def main():
    """主入口 - v2.0"""
    parser = argparse.ArgumentParser(description="股票分析专业版 v2.0")
    
    parser.add_argument("--mode", choices=[
        # v1.0 模式
        "collect", "analyze", "report", "full",
        "30min", "midday", "daily",
        # v2.0 新增模式
        "check_environment",    # 大盘环境检查
        "scan_sectors",         # 板块扫描
        "scan_stocks",          # 个股扫描
        "generate_signals",     # 信号生成
        "check_positions",      # 持仓检查
        "t1_full",             # T+1完整流程
        "maintenance"          # 数据维护
    ], required=True)
    
    parser.add_argument("--stock", help="指定股票代码")
    parser.add_argument("--sector", help="指定板块名称")
    parser.add_argument("--date", help="指定日期")
    
    args = parser.parse_args()
    
    # v1.0 模式
    if args.mode == "30min":
        run_30min_monitor()
    elif args.mode == "midday":
        run_midday_report()
    elif args.mode == "daily":
        run_daily_report()
    
    # v2.0 新增模式
    elif args.mode == "check_environment":
        run_environment_check()
    elif args.mode == "scan_sectors":
        run_sector_scan()
    elif args.mode == "scan_stocks":
        run_stock_scan()
    elif args.mode == "generate_signals":
        run_signal_generation()
    elif args.mode == "check_positions":
        run_position_check()
    elif args.mode == "t1_full":
        run_t1_full_analysis()

def run_environment_check():
    """大盘环境检查"""
    analyzer = EnvironmentAnalyzer()
    result = analyzer.analyze()
    
    report = ReportGenerator.generate_environment_report(result)
    send_report(report)

def run_sector_scan():
    """板块扫描"""
    env_analyzer = EnvironmentAnalyzer()
    env = env_analyzer.analyze()
    
    if not env.tradable:
        send_report("⚠️ 大盘环境不佳，暂停板块扫描")
        return
    
    sector_filter = HotSectorFilter()
    sectors = sector_filter.filter()
    
    report = ReportGenerator.generate_sector_report(sectors)
    send_report(report)

def run_stock_scan():
    """个股扫描"""
    sector_filter = HotSectorFilter()
    sectors = sector_filter.filter()
    
    if not sectors:
        send_report("⚠️ 无符合条件的热点板块")
        return
    
    stock_selector = StockSelector()
    stocks = stock_selector.select(sectors)
    
    report = ReportGenerator.generate_stock_report(stocks)
    send_report(report)

def run_signal_generation():
    """信号生成"""
    strategy = T1Strategy()
    result = strategy.run_full_analysis()
    
    if result["buy_signals"]:
        report = ReportGenerator.generate_buy_signal_report(result["buy_signals"])
        send_report(report)
    else:
        send_report("⚠️ 当前无买入信号")

def run_position_check():
    """持仓检查"""
    strategy = T1Strategy()
    signals = strategy.check_positions()
    
    if signals:
        report = ReportGenerator.generate_sell_signal_report(signals)
        send_report(report)
    else:
        send_report("✅ 当前无持仓或无需操作")

def run_t1_full_analysis():
    """T+1完整流程"""
    strategy = T1Strategy()
    result = strategy.run_full_analysis()
    
    # 生成完整报告
    report = ReportGenerator.generate_t1_full_report(result)
    send_report(report)

if __name__ == "__main__":
    main()
```

---

## 十三、开发计划

### 12.1 阶段划分

| 阶段 | 内容 | 预计时间 | 依赖 |
|------|------|----------|------|
| **阶段1** | 数据采集层升级 | 2天 | 无 |
| **阶段2** | 分析引擎升级 | 3天 | 阶段1 |
| **阶段3** | 策略模块开发 | 3天 | 阶段2 |
| **阶段4** | 执行模块开发 | 2天 | 阶段3 |
| **阶段5** | 数据库升级 | 1天 | 阶段4 |
| **阶段6** | 报告系统升级 | 1天 | 阶段5 |
| **阶段7** | 定时任务配置 | 1天 | 阶段6 |
| **阶段8** | 测试与优化 | 3天 | 阶段7 |

**总计**: 16天

### 12.2 依赖项

```txt
# requirements.txt (v2.0)

# v1.0 依赖
requests>=2.28.0
pandas>=1.5.0
numpy>=1.23.0
akshare>=1.10.0
tushare>=1.3.0
beautifulsoup4>=4.11.0
sqlalchemy>=2.0.0

# v2.0 新增依赖
lxml>=4.9.0
pyyaml>=6.0
schedule>=1.2.0
python-dateutil>=2.8.0
```

---

## 十四、注意事项

1. **向下兼容**: v1.0功能完全保留，v2.0为增量升级
2. **数据延迟**: 不同数据源有不同延迟，实时数据仅供参考
3. **API限制**: 遵守各数据源的调用频率限制
4. **投资风险**: 策略结果仅供参考，不构成投资建议
5. **系统资源**: 建议在交易时间外进行数据维护
6. **备份策略**: 升级前务必备份数据库和配置文件

---

*文档版本: v2.0*
*最后更新: 2026-03-21*
