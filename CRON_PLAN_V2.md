# 股票分析专业版 v2.0 - 定时任务规划与测试计划

> **创建时间**: 2026-03-21
> **依据文档**: UPGRADE_DESIGN.md
> **版本**: v2.0

---

## 一、定时任务规划

### 1.1 完整任务列表

根据设计文档第8章，需要配置9个定时任务：

| 任务ID | 任务名称 | 执行时间 | 功能描述 | 版本 | 状态 |
|--------|----------|----------|----------|------|------|
| task_1 | 30分钟资金热点监控 | `0,30 9,10,11,13,14 * * 1-5` | 监控资金流向 | v1.0 | ✅ 已配置 |
| task_2 | 盘中深度报告 | `30 11,14 * * 1-5` | 深度分析报告 | v1.0 | ✅ 已配置 |
| task_3 | 每日市场总结 | `0 16 * * 1-5` | 完整市场总结 | v1.0 | ✅ 已配置 |
| task_4 | 大盘环境预判 | `25 14 * * 1-5` | 判断操作环境 | v2.0 | ❌ 待开发 |
| task_5 | 热点板块筛选 | `30 14 * * 1-5` | 筛选热点板块 | v2.0 | ❌ 待开发 |
| task_6 | 个股精准筛选 | `35 14 * * 1-5` | 筛选目标个股 | v2.0 | ❌ 待开发 |
| task_7 | 尾盘买入信号 | `50 14 * * 1-5` | 生成买入信号 | v2.0 | ❌ 待开发 |
| task_8 | 次日卖出提醒 | `25 9 * * 1-5` | 推送卖出信号 | v2.0 | ❌ 待开发 |
| task_9 | 数据维护 | `0 2 * * *` | 清理备份数据 | v1.0 | ✅ 已配置 |

### 1.2 任务依赖关系

```
时间轴（交易日）:

09:25 ── task_8 次日卖出提醒
         │
09:30 ── task_1 30分钟监控 ──┐
         │                    │
10:00 ── task_1 30分钟监控 ──┤
         │                    │
10:30 ── task_1 30分钟监控 ──┤
         │                    │
11:00 ── task_1 30分钟监控 ──┤
         │                    │
11:30 ── task_2 盘中报告 ────┤
         │                    │
13:00 ── task_1 30分钟监控 ──┤
         │                    │
13:30 ── task_1 30分钟监控 ──┤
         │                    │
14:00 ── task_1 30分钟监控 ──┤
         │                    │
14:25 ── task_4 大盘环境预判 ─┤──→ T+1策略流程开始
         │                    │
14:30 ── task_5 热点板块筛选 ─┤
         │                    │
14:35 ── task_6 个股精准筛选 ─┤
         │                    │
14:50 ── task_7 尾盘买入信号 ─┘──→ T+1策略流程结束
         │
16:00 ── task_3 每日市场总结
         │
02:00 ── task_9 数据维护（每日）
```

### 1.3 v2.0新增任务详细配置

#### Task 4: 大盘环境预判

```json
{
  "name": "大盘环境预判",
  "schedule": {
    "kind": "cron",
    "expr": "25 14 * * 1-5",
    "tz": "Asia/Shanghai"
  },
  "payload": {
    "kind": "agentTurn",
    "message": "运行股票分析专业版v2.0的大盘环境预判任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode check_environment。完成后推送环境评估报告到飞书群。"
  },
  "sessionTarget": "isolated",
  "enabled": true,
  "delivery": {
    "mode": "announce"
  }
}
```

**功能说明**:
- 检查大盘环境是否适合操作
- 计算环境评分（0-100）
- 判断是否触发空仓信号
- 生成环境评估报告

**输出报告**: 环境评估报告（包含环境评分、操作建议、指数表现、市场宽度、北向资金等）

---

#### Task 5: 热点板块筛选

```json
{
  "name": "热点板块筛选",
  "schedule": {
    "kind": "cron",
    "expr": "30 14 * * 1-5",
    "tz": "Asia/Shanghai"
  },
  "payload": {
    "kind": "agentTurn",
    "message": "运行股票分析专业版v2.0的热点板块筛选任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode scan_sectors。完成后推送热点板块列表到飞书群。"
  },
  "sessionTarget": "isolated",
  "enabled": true,
  "delivery": {
    "mode": "announce"
  }
}
```

**功能说明**:
- 从行业板块和概念板块中筛选热点板块
- 按涨幅排名、资金流入、板块联动性等指标评分
- 过滤尾盘突袭板块
- 返回前10个高质量板块

**输出报告**: 热点板块筛选报告（包含板块名称、涨幅、资金流入、涨停家数、综合得分等）

---

#### Task 6: 个股精准筛选

```json
{
  "name": "个股精准筛选",
  "schedule": {
    "kind": "cron",
    "expr": "35 14 * * 1-5",
    "tz": "Asia/Shanghai"
  },
  "payload": {
    "kind": "agentTurn",
    "message": "运行股票分析专业版v2.0的个股精准筛选任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode scan_stocks。完成后推送候选个股列表到飞书群。"
  },
  "sessionTarget": "isolated",
  "enabled": true,
  "delivery": {
    "mode": "announce"
  }
}
```

**功能说明**:
- 从热点板块中筛选符合条件的个股
- 检查资金条件（主力净流入、大单占比、净流入占比）
- 检查量价条件（涨幅区间、分时均线、量能放大）
- 检查基本面条件（流通市值、ST、风险事件）
- 过滤尾盘诱多个股
- 返回前10个候选个股

**输出报告**: 个股候选池报告（包含个股代码、名称、所属板块、价格、资金流入、买入区间等）

---

#### Task 7: 尾盘买入信号

```json
{
  "name": "尾盘买入信号",
  "schedule": {
    "kind": "cron",
    "expr": "50 14 * * 1-5",
    "tz": "Asia/Shanghai"
  },
  "payload": {
    "kind": "agentTurn",
    "message": "运行股票分析专业版v2.0的尾盘买入信号任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode generate_signals。完成后推送买入信号到飞书群。"
  },
  "sessionTarget": "isolated",
  "enabled": true,
  "delivery": {
    "mode": "announce"
  }
}
```

**功能说明**:
- 在买入窗口（14:50-14:57）监控候选个股
- 检查价格位置（不超过均线上方1%）
- 检查跌破均线恢复情况
- 生成买入信号（包含买入价格区间）

**输出报告**: 尾盘买入信号报告（包含个股代码、当前价格、分时均价、最高买入价、置信度等）

---

#### Task 8: 次日卖出提醒

```json
{
  "name": "次日卖出提醒",
  "schedule": {
    "kind": "cron",
    "expr": "25 9 * * 1-5",
    "tz": "Asia/Shanghai"
  },
  "payload": {
    "kind": "agentTurn",
    "message": "运行股票分析专业版v2.0的次日卖出提醒任务。执行命令：cd C:\\Users\\Administrator\\clawd\\skills\\stock-analyzer-pro && python main.py --mode check_positions。完成后推送卖出信号到飞书群。"
  },
  "sessionTarget": "isolated",
  "enabled": true,
  "delivery": {
    "mode": "announce"
  }
}
```

**功能说明**:
- 检查所有持仓个股
- 判断止盈条件（高开、冲高、低开翻红等）
- 判断止损条件（-2%止损、低开无法翻红、跌破前日均价等）
- 生成卖出信号（包含卖出原因、卖出比例、紧急程度）

**输出报告**: 次日卖出提醒报告（包含个股代码、当前价格、买入价格、盈亏比例、卖出原因、紧急程度等）

---

## 二、测试工作子任务

### 2.1 测试阶段划分

根据设计文档第13章开发计划，测试工作分为8个阶段：

| 阶段 | 测试内容 | 预计时间 | 依赖 | 状态 |
|------|----------|----------|------|------|
| **阶段1** | 数据采集层测试 | 2天 | 无 | ❌ 待开始 |
| **阶段2** | 分析引擎测试 | 3天 | 阶段1 | ❌ 待开始 |
| **阶段3** | 策略模块测试 | 3天 | 阶段2 | ❌ 待开始 |
| **阶段4** | 执行模块测试 | 2天 | 阶段3 | ❌ 待开始 |
| **阶段5** | 数据库测试 | 1天 | 阶段4 | ❌ 待开始 |
| **阶段6** | 报告系统测试 | 1天 | 阶段5 | ❌ 待开始 |
| **阶段7** | 定时任务测试 | 1天 | 阶段6 | ❌ 待开始 |
| **阶段8** | 集成测试与优化 | 3天 | 阶段7 | ❌ 待开始 |

**总计**: 16天

---

### 2.2 阶段1: 数据采集层测试

**测试目标**: 验证数据采集层升级后的功能

#### 子任务1.1: T1DataAdapter测试

**测试内容**:
- [ ] 测试 `get_environment_data()` - 大盘环境数据获取
- [ ] 测试 `get_sector_candidates()` - 板块候选列表获取
- [ ] 测试 `get_stock_candidates()` - 个股候选列表获取

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_t1_data_adapter.py

def test_get_environment_data():
    """测试大盘环境数据获取"""
    adapter = T1DataAdapter()
    data = adapter.get_environment_data()
    
    # 验证指数数据
    assert "indices" in data
    assert "sh" in data["indices"]
    assert "cy" in data["indices"]
    
    # 验证市场宽度
    assert "breadth" in data
    assert "up_count" in data["breadth"]
    assert "down_count" in data["breadth"]
    
    # 验证北向资金
    assert "north_flow" in data

def test_get_sector_candidates():
    """测试板块候选列表获取"""
    adapter = T1DataAdapter()
    sectors = adapter.get_sector_candidates(top_n=20)
    
    # 验证数量
    assert len(sectors) <= 20
    
    # 验证字段
    for sector in sectors:
        assert "code" in sector
        assert "name" in sector
        assert "change" in sector
        assert "capital_inflow" in sector

def test_get_stock_candidates():
    """测试个股候选列表获取"""
    adapter = T1DataAdapter()
    # 使用测试股票代码
    test_codes = ["600000", "000001"]
    stocks = adapter.get_stock_candidates(test_codes)
    
    # 验证数量
    assert len(stocks) == len(test_codes)
    
    # 验证字段
    for stock in stocks:
        assert "code" in stock
        assert "name" in stock
        assert "price" in stock
        assert "capital" in stock
```

**预期结果**:
- 所有测试用例通过
- 数据格式符合设计文档要求
- 数据源降级机制正常工作

---

#### 子任务1.2: DataCollectorFacade测试

**测试内容**:
- [ ] 测试 `get_index_data()` - 指数数据获取
- [ ] 测试 `get_market_breadth()` - 市场宽度数据获取
- [ ] 测试 `get_north_flow()` - 北向资金获取
- [ ] 测试 `get_sector_ranking_detail()` - 板块排名详情获取
- [ ] 测试 `get_stock_capital_detail()` - 个股资金详情获取

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_data_collector_facade.py

def test_get_index_data():
    """测试指数数据获取"""
    facade = DataCollectorFacade()
    indices = facade.get_index_data()
    
    assert "sh" in indices
    assert "cy" in indices
    assert "code" in indices["sh"]
    assert "change" in indices["sh"]

def test_get_market_breadth():
    """测试市场宽度数据获取"""
    facade = DataCollectorFacade()
    breadth = facade.get_market_breadth()
    
    assert "up_count" in breadth
    assert "down_count" in breadth
    assert "flat_count" in breadth
    assert "limit_up" in breadth
    assert "limit_down" in breadth

def test_get_north_flow():
    """测试北向资金获取"""
    facade = DataCollectorFacade()
    north_flow = facade.get_north_flow()
    
    assert isinstance(north_flow, (int, float))

def test_get_sector_ranking_detail():
    """测试板块排名详情获取"""
    facade = DataCollectorFacade()
    sectors = facade.get_sector_ranking_detail()
    
    assert len(sectors) > 0
    for sector in sectors:
        assert "code" in sector
        assert "name" in sector
        assert "change" in sector
        assert "up_ratio" in sector
        assert "limit_up_count" in sector

def test_get_stock_capital_detail():
    """测试个股资金详情获取"""
    facade = DataCollectorFacade()
    capital = facade.get_stock_capital_detail("600000")
    
    assert "code" in capital
    assert "main_net" in capital
    assert "big_ratio" in capital
    assert "inflow_ratio" in capital
```

**预期结果**:
- 所有测试用例通过
- 数据采集成功率 ≥ 95%
- 数据源降级机制正常工作

---

### 2.3 阶段2: 分析引擎测试

**测试目标**: 验证分析引擎升级后的功能

#### 子任务2.1: EnvironmentAnalyzer测试

**测试内容**:
- [ ] 测试 `analyze()` - 大盘环境分析
- [ ] 测试 `_check_stop_signals()` - 空仓信号检查
- [ ] 测试 `_check_tradable_conditions()` - 可操作条件检查
- [ ] 测试 `_calculate_score()` - 环境评分计算

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_environment_analyzer.py

def test_analyze_normal_market():
    """测试正常市场环境"""
    analyzer = EnvironmentAnalyzer()
    result = analyzer.analyze()
    
    # 验证返回结构
    assert hasattr(result, "tradable")
    assert hasattr(result, "score")
    assert hasattr(result, "level")
    assert hasattr(result, "signals")
    assert hasattr(result, "warnings")
    
    # 验证评分范围
    assert 0 <= result.score <= 100
    
    # 验证等级
    assert result.level in ["excellent", "good", "normal", "poor", "stop"]

def test_check_stop_signals():
    """测试空仓信号检查"""
    analyzer = EnvironmentAnalyzer()
    
    # 模拟跳水数据
    test_data = {
        "indices": {
            "sh": {"change_pct": -2.5},
            "cy": {"change_pct": -3.0}
        },
        "breadth": {"down_count": 3500}
    }
    
    warnings = analyzer._check_stop_signals(test_data)
    assert len(warnings) > 0

def test_calculate_score():
    """测试环境评分计算"""
    analyzer = EnvironmentAnalyzer()
    
    # 模拟良好市场数据
    test_data = {
        "indices": {
            "sh": {"change_pct": 1.5},
            "cy": {"change_pct": 2.0}
        },
        "breadth": {
            "up_count": 2500,
            "down_count": 1500,
            "limit_down_non_st": 3
        },
        "north_flow": {"total_flow": 30}
    }
    
    score = analyzer._calculate_score(test_data)
    assert score >= 60  # 应该是良好或优秀
```

**预期结果**:
- 所有测试用例通过
- 环境评分准确
- 空仓信号识别正确

---

#### 子任务2.2: HotSectorFilter测试

**测试内容**:
- [ ] 测试 `filter()` - 热点板块筛选
- [ ] 测试 `_check_criteria()` - 筛选条件检查
- [ ] 测试 `_calculate_score()` - 板块评分计算

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_hot_sector_filter.py

def test_filter_hot_sectors():
    """测试热点板块筛选"""
    filter = HotSectorFilter()
    sectors = filter.filter()
    
    # 验证数量
    assert len(sectors) <= 10
    
    # 验证字段
    for sector in sectors:
        assert "code" in sector
        assert "name" in sector
        assert "score" in sector
        assert "change" in sector
        assert "capital_inflow" in sector
        assert "up_ratio" in sector
        assert "limit_up_count" in sector
        assert "matches" in sector

def test_check_criteria():
    """测试筛选条件检查"""
    filter = HotSectorFilter()
    
    # 模拟符合条件的板块
    test_sector = {
        "rank": 5,
        "change": 3.5,
        "capital_inflow": 8,
        "code": "BK0001"
    }
    
    # Mock get_sector_stocks_detail
    # ... (需要mock数据)
    
    result = filter._check_criteria(test_sector)
    assert result == True

def test_calculate_score():
    """测试板块评分计算"""
    filter = HotSectorFilter()
    
    test_sector = {
        "rank": 2,
        "capital_inflow": 15
    }
    
    test_detail = {
        "up_ratio": 0.85,
        "limit_up_count": 6
    }
    
    score = filter._calculate_score(test_sector, test_detail, [])
    assert score >= 70  # 应该是高质量板块
```

**预期结果**:
- 所有测试用例通过
- 板块筛选准确
- 评分机制合理

---

#### 子任务2.3: StockSelector测试

**测试内容**:
- [ ] 测试 `select()` - 个股精准筛选
- [ ] 测试 `_check_capital_criteria()` - 资金条件检查
- [ ] 测试 `_check_price_criteria()` - 量价条件检查
- [ ] 测试 `_check_fundamental_criteria()` - 基本面条件检查
- [ ] 测试 `_check_tail_pump()` - 尾盘诱多检查

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_stock_selector.py

def test_select_stocks():
    """测试个股精准筛选"""
    selector = StockSelector()
    
    # 模拟热点板块
    test_sectors = [
        {"code": "BK0001", "name": "人工智能", "score": 80}
    ]
    
    stocks = selector.select(test_sectors)
    
    # 验证数量
    assert len(stocks) <= 10
    
    # 验证字段
    for stock in stocks:
        assert "code" in stock
        assert "name" in stock
        assert "sector" in stock
        assert "score" in stock
        assert "buy_range" in stock
        assert "signals" in stock

def test_check_capital_criteria():
    """测试资金条件检查"""
    selector = StockSelector()
    
    # 模拟符合条件的个股
    # ... (需要mock数据)
    
    result = selector._check_capital_criteria(test_stock)
    assert result == True

def test_check_tail_pump():
    """测试尾盘诱多检查"""
    selector = StockSelector()
    
    # 模拟尾盘诱多个股
    # ... (需要mock数据)
    
    result = selector._check_tail_pump(test_stock)
    assert result == True  # 应该被过滤
```

**预期结果**:
- 所有测试用例通过
- 个股筛选准确
- 过滤机制有效

---

### 2.4 阶段3: 策略模块测试

**测试目标**: 验证T+1策略模块功能

#### 子任务3.1: T1Strategy测试

**测试内容**:
- [ ] 测试 `run_full_analysis()` - 完整分析流程
- [ ] 测试 `_is_in_buy_window()` - 买入窗口判断

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_t1_strategy.py

def test_run_full_analysis():
    """测试完整分析流程"""
    strategy = T1Strategy()
    result = strategy.run_full_analysis()
    
    # 验证返回结构
    assert "environment" in result
    assert "hot_sectors" in result
    assert "stock_candidates" in result
    assert "buy_signals" in result
    assert "timestamp" in result

def test_is_in_buy_window():
    """测试买入窗口判断"""
    strategy = T1Strategy()
    
    # 模拟不同时间点
    # ... (需要mock datetime)
    
    result = strategy._is_in_buy_window()
    # 根据时间验证结果
```

**预期结果**:
- 所有测试用例通过
- 分析流程完整
- 时间窗口判断准确

---

#### 子任务3.2: SignalMonitor测试

**测试内容**:
- [ ] 测试 `monitor()` - 尾盘信号监控
- [ ] 测试 `_generate_signal()` - 买入信号生成
- [ ] 测试 `_check_recovery()` - 均线恢复检查

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_signal_monitor.py

def test_monitor():
    """测试尾盘信号监控"""
    monitor = SignalMonitor()
    
    # 模拟候选个股
    test_candidates = [
        {
            "code": "600000",
            "name": "浦发银行",
            "score": 80,
            "sector": "银行"
        }
    ]
    
    signals = monitor.monitor(test_candidates)
    
    # 验证信号格式
    for signal in signals:
        assert "action" in signal
        assert signal["action"] == "BUY"
        assert "code" in signal
        assert "current_price" in signal
        assert "buy_price_max" in signal

def test_generate_signal():
    """测试买入信号生成"""
    monitor = SignalMonitor()
    
    # 模拟买入窗口时间
    # ... (需要mock datetime)
    
    signal = monitor._generate_signal(test_candidate)
    assert signal is not None
    assert signal["action"] == "BUY"
```

**预期结果**:
- 所有测试用例通过
- 信号生成准确
- 价格区间合理

---

#### 子任务3.3: SellReminder测试

**测试内容**:
- [ ] 测试 `check_positions()` - 持仓检查
- [ ] 测试 `_check_position()` - 单个持仓检查
- [ ] 测试止盈规则
- [ ] 测试止损规则

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_sell_reminder.py

def test_check_positions():
    """测试持仓检查"""
    reminder = SellReminder()
    signals = reminder.check_positions()
    
    # 验证信号格式
    for signal in signals:
        assert "action" in signal
        assert signal["action"] in ["SELL", "SELL_ALL"]
        assert "code" in signal
        assert "reason" in signal
        assert "urgency" in signal

def test_stop_loss():
    """测试止损规则"""
    reminder = SellReminder()
    
    # 模拟触发止损的持仓
    test_position = {
        "code": "600000",
        "name": "浦发银行",
        "buy_price": 10.0,
        "buy_date": "2026-03-20"
    }
    
    # Mock current_price = 9.8 (跌幅-2%)
    # ... (需要mock数据)
    
    signal = reminder._check_position(test_position)
    assert signal is not None
    assert signal["action"] == "SELL_ALL"
    assert "止损" in signal["reason"]

def test_take_profit():
    """测试止盈规则"""
    reminder = SellReminder()
    
    # 模拟触发止盈的持仓
    test_position = {
        "code": "600000",
        "name": "浦发银行",
        "buy_price": 10.0,
        "buy_date": "2026-03-20"
    }
    
    # Mock current_price = 10.3 (涨幅+3%)
    # ... (需要mock数据)
    
    signal = reminder._check_position(test_position)
    assert signal is not None
    assert signal["action"] == "SELL"
    assert "止盈" in signal["reason"]
```

**预期结果**:
- 所有测试用例通过
- 止盈止损准确
- 信号推送及时

---

### 2.5 阶段4: 执行模块测试

**测试目标**: 验证执行模块功能

#### 子任务4.1: PositionManager测试

**测试内容**:
- [ ] 测试 `add_position()` - 添加持仓
- [ ] 测试 `get_holding_positions()` - 获取持仓列表
- [ ] 测试 `close_position()` - 平仓操作
- [ ] 测试 `get_position_stats()` - 持仓统计

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_position_manager.py

def test_add_position():
    """测试添加持仓"""
    manager = PositionManager("data/database/t1_strategy.db")
    
    test_position = {
        "code": "600000",
        "name": "浦发银行",
        "sector": "银行",
        "buy_date": "2026-03-20",
        "buy_time": "14:55",
        "buy_price": 10.0,
        "buy_amount": 10000,
        "quantity": 1000
    }
    
    position_id = manager.add_position(test_position)
    assert position_id > 0

def test_get_holding_positions():
    """测试获取持仓列表"""
    manager = PositionManager("data/database/t1_strategy.db")
    positions = manager.get_holding_positions()
    
    assert isinstance(positions, list)
    for position in positions:
        assert position["status"] == "holding"

def test_close_position():
    """测试平仓操作"""
    manager = PositionManager("data/database/t1_strategy.db")
    
    # 先添加持仓
    # ... 
    
    # 平仓
    result = manager.close_position(position_id, 10.5)
    assert "profit_pct" in result
```

**预期结果**:
- 所有测试用例通过
- 数据库操作正常
- 统计数据准确

---

#### 子任务4.2: TradeLogger测试

**测试内容**:
- [ ] 测试 `log_trade()` - 记录交易
- [ ] 测试 `get_daily_trades()` - 获取当日交易记录
- [ ] 测试 `get_trade_stats()` - 获取交易统计

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_trade_logger.py

def test_log_trade():
    """测试记录交易"""
    logger = TradeLogger("data/database/t1_strategy.db")
    
    test_trade = {
        "date": "2026-03-20",
        "time": "14:55",
        "action": "buy",
        "code": "600000",
        "name": "浦发银行",
        "price": 10.0,
        "quantity": 1000,
        "amount": 10000
    }
    
    trade_id = logger.log_trade(test_trade)
    assert trade_id > 0
```

**预期结果**:
- 所有测试用例通过
- 交易记录完整
- 统计数据准确

---

#### 子任务4.3: CircuitBreaker测试

**测试内容**:
- [ ] 测试 `check_tradable()` - 检查是否可交易
- [ ] 测试 `record_trade()` - 记录交易结果
- [ ] 测试 `is_triggered()` - 检查是否触发熔断

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_circuit_breaker.py

def test_check_tradable():
    """测试检查是否可交易"""
    breaker = CircuitBreaker()
    
    tradable, reason = breaker.check_tradable()
    assert isinstance(tradable, bool)
    assert isinstance(reason, str)

def test_consecutive_losses():
    """测试连续止损熔断"""
    breaker = CircuitBreaker()
    
    # 模拟连续2笔止损
    breaker.record_trade("loss")
    breaker.record_trade("loss")
    
    tradable, _ = breaker.check_tradable()
    assert tradable == False  # 应该触发熔断

def test_daily_losses():
    """测试当日亏损熔断"""
    breaker = CircuitBreaker()
    
    # 模拟当日3笔亏损
    breaker.record_trade("loss")
    breaker.record_trade("loss")
    breaker.record_trade("loss")
    
    tradable, _ = breaker.check_tradable()
    assert tradable == False  # 应该触发熔断
```

**预期结果**:
- 所有测试用例通过
- 熔断机制有效
- 重置逻辑正确

---

### 2.6 阶段5: 数据库测试

**测试目标**: 验证数据库升级后的功能

#### 子任务5.1: 数据库表结构测试

**测试内容**:
- [ ] 测试 positions 表
- [ ] 测试 trade_signals 表
- [ ] 测试 market_environment 表
- [ ] 测试 sector_selection 表
- [ ] 测试 stock_selection 表
- [ ] 测试 trade_log 表
- [ ] 测试 circuit_breaker_state 表

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_database.py

def test_positions_table():
    """测试positions表"""
    db = Database("data/database/t1_strategy.db")
    
    # 测试插入
    sql = """
        INSERT INTO positions 
        (code, name, sector, buy_date, buy_time, buy_price, buy_amount, quantity)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    db.execute(sql, ("600000", "浦发银行", "银行", "2026-03-20", "14:55", 10.0, 10000, 1000))
    
    # 测试查询
    result = db.query("SELECT * FROM positions WHERE code = ?", ("600000",))
    assert len(result) == 1

def test_trade_signals_table():
    """测试trade_signals表"""
    # ... 类似测试
```

**预期结果**:
- 所有测试用例通过
- 表结构正确
- 索引有效

---

### 2.7 阶段6: 报告系统测试

**测试目标**: 验证报告系统升级后的功能

#### 子任务6.1: 新增报告模板测试

**测试内容**:
- [ ] 测试大盘环境评估报告
- [ ] 测试热点板块筛选报告
- [ ] 测试个股候选池报告
- [ ] 测试尾盘买入信号报告
- [ ] 测试次日卖出提醒报告

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_reports.py

def test_environment_report():
    """测试大盘环境评估报告"""
    generator = ReportGenerator()
    
    test_result = EnvironmentResult(
        tradable=True,
        score=75,
        level="good",
        signals=["✅ 指数表现正常"],
        warnings=[],
        data={}
    )
    
    report = generator.generate_environment_report(test_result)
    
    assert "大盘环境评估报告" in report
    assert "环境评分" in report
    assert "75" in report

def test_sector_report():
    """测试热点板块筛选报告"""
    generator = ReportGenerator()
    
    test_sectors = [
        {
            "name": "人工智能",
            "change": 3.5,
            "rank": 2,
            "capital_inflow": 15,
            "up_ratio": 0.85,
            "limit_up_count": 6,
            "score": 85
        }
    ]
    
    report = generator.generate_sector_report(test_sectors)
    
    assert "热点板块筛选报告" in report
    assert "人工智能" in report

def test_buy_signal_report():
    """测试尾盘买入信号报告"""
    generator = ReportGenerator()
    
    test_signals = [
        {
            "action": "BUY",
            "code": "600000",
            "name": "浦发银行",
            "current_price": 10.0,
            "avg_price": 9.95,
            "buy_price_max": 10.05,
            "sector": "银行",
            "confidence": 80,
            "time": "14:52"
        }
    ]
    
    report = generator.generate_buy_signal_report(test_signals)
    
    assert "尾盘买入信号" in report
    assert "600000" in report
    assert "浦发银行" in report
```

**预期结果**:
- 所有测试用例通过
- 报告格式正确
- 内容完整准确

---

### 2.8 阶段7: 定时任务测试

**测试目标**: 验证定时任务配置和执行

#### 子任务7.1: 定时任务配置测试

**测试内容**:
- [ ] 测试所有9个定时任务配置
- [ ] 测试任务执行时间
- [ ] 测试任务执行顺序

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_cron_tasks.py

def test_cron_configuration():
    """测试定时任务配置"""
    # 使用OpenClaw cron工具验证配置
    # ...

def test_task_execution_order():
    """测试任务执行顺序"""
    # 验证14:25-14:50的任务链
    # ...
```

**预期结果**:
- 所有测试用例通过
- 任务配置正确
- 执行顺序正确

---

### 2.9 阶段8: 集成测试与优化

**测试目标**: 验证整个系统的集成功能

#### 子任务8.1: 端到端测试

**测试内容**:
- [ ] 测试完整的T+1策略流程
- [ ] 测试数据采集→分析→信号生成→推送全流程
- [ ] 测试异常情况处理

**测试用例**:

```python
# 测试代码位置: scripts/test_v2/test_integration.py

def test_full_t1_workflow():
    """测试完整T+1策略流程"""
    # 1. 大盘环境检查
    # 2. 热点板块筛选
    # 3. 个股精准筛选
    # 4. 买入信号生成
    # 5. 报告推送
    # ...

def test_error_handling():
    """测试异常情况处理"""
    # 测试数据源失败
    # 测试网络异常
    # 测试数据库异常
    # ...
```

**预期结果**:
- 所有测试用例通过
- 系统稳定可靠
- 异常处理正确

---

## 三、测试执行计划

### 3.1 测试环境准备

**硬件要求**:
- CPU: 4核及以上
- 内存: 8GB及以上
- 硬盘: 50GB可用空间

**软件要求**:
- 操作系统: Windows Server 2019 / Windows 10
- Python: 3.9+
- 数据库: SQLite 3

**依赖安装**:
```bash
pip install -r requirements.txt
```

### 3.2 测试数据准备

**测试数据**:
- 历史行情数据（最近3个月）
- 板块数据（行业板块、概念板块）
- 个股资金流向数据
- 北向资金数据

**数据获取**:
```bash
python scripts/prepare_test_data.py
```

### 3.3 测试执行顺序

**第1-2天**: 数据采集层测试
- 执行子任务1.1、1.2
- 验证数据采集功能

**第3-5天**: 分析引擎测试
- 执行子任务2.1、2.2、2.3
- 验证分析功能

**第6-8天**: 策略模块测试
- 执行子任务3.1、3.2、3.3
- 验证策略功能

**第9-10天**: 执行模块测试
- 执行子任务4.1、4.2、4.3
- 验证执行功能

**第11天**: 数据库测试
- 执行子任务5.1
- 验证数据库功能

**第12天**: 报告系统测试
- 执行子任务6.1
- 验证报告功能

**第13天**: 定时任务测试
- 执行子任务7.1
- 验证定时任务

**第14-16天**: 集成测试与优化
- 执行子任务8.1
- 验证整体功能
- 性能优化

### 3.4 测试报告

**每日测试报告**:
- 测试执行情况
- 发现的问题
- 解决方案

**最终测试报告**:
- 测试覆盖率
- 功能完成度
- 性能指标
- 遗留问题

---

## 四、风险与应对

### 4.1 数据源风险

**风险**: 数据源不稳定或API变更

**应对**:
- 多数据源备用机制
- 数据缓存机制
- 降级策略

### 4.2 时间窗口风险

**风险**: 定时任务执行时间冲突或延迟

**应对**:
- 合理设置任务间隔
- 任务依赖检查
- 失败重试机制

### 4.3 数据库风险

**风险**: 数据库损坏或性能下降

**应对**:
- 定期备份
- 数据库优化
- 监控告警

---

## 五、验收标准

### 5.1 功能验收

- [ ] 所有测试用例通过率 ≥ 95%
- [ ] 数据采集成功率 ≥ 95%
- [ ] 信号生成准确率 ≥ 80%
- [ ] 报告推送成功率 100%

### 5.2 性能验收

- [ ] 单次数据采集时间 ≤ 30秒
- [ ] 完整分析流程时间 ≤ 2分钟
- [ ] 报告生成时间 ≤ 5秒

### 5.3 稳定性验收

- [ ] 连续运行7天无崩溃
- [ ] 异常情况自动恢复
- [ ] 错误日志完整记录

---

**文档版本**: v2.0
**最后更新**: 2026-03-21
**负责人**: Clawdbot助手
