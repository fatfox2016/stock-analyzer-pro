# T+1策略v2.0 - 代码开发需求文档

> **文档版本**: v1.0
> **生成时间**: 2026-03-21 10:35
> **开发周期**: 预计6天
> **优先级**: 高优先级5项 + 中优先级3项

---

## 📋 开发需求总览

### 高优先级（核心功能缺失）

| 序号 | 功能模块 | 文件 | 预计工时 | 优先级 |
|------|---------|------|---------|--------|
| 1 | 资金流入持续性检查 | `stock_selector.py` | 4小时 | 高 |
| 2 | 分时走势健康度检查 | `stock_selector.py` | 4小时 | 高 |
| 3 | 量能放大检查 | `stock_selector.py` | 2小时 | 高 |
| 4 | 雷区过滤 | `stock_selector.py` | 4小时 | 高 |
| 5 | 高位连板过滤 | `stock_selector.py` | 2小时 | 高 |

### 中优先级（功能增强）

| 序号 | 功能模块 | 文件 | 预计工时 | 优先级 |
|------|---------|------|---------|--------|
| 6 | 走势稳定性检查 | `hot_sector_filter.py` | 3小时 | 中 |
| 7 | 消息催化加分 | `hot_sector_filter.py` | 4小时 | 中 |
| 8 | 一字板涨停排除 | `hot_sector_filter.py` | 2小时 | 中 |

### 数据源适配

| 序号 | 功能模块 | 文件 | 预计工时 | 优先级 |
|------|---------|------|---------|--------|
| 9 | 北向资金接口修复 | `miaoxiang.py` | 2小时 | 高 |
| 10 | 分时资金流向数据源 | `t1_data_adapter.py` | 3小时 | 高 |
| 11 | 公告数据源 | `collectors.py` | 3小时 | 中 |
| 12 | 解禁数据源 | `collectors.py` | 2小时 | 中 |

**总预计工时**: 约33小时（4个工作日）

---

## 🔧 详细开发需求

---

### 需求1: 资金流入持续性检查

**文件**: `core/analyzer/stock/stock_selector.py`

**功能描述**:
检查个股资金流入是否为全天持续流入，避免尾盘做线陷阱。

**业务规则**:
1. 资金流入为全天持续净流入
2. 非尾盘最后10分钟突然流入
3. 分时资金曲线平稳向上，无大幅流出跳水

**输入参数**:
```python
stock_code: str  # 股票代码
```

**输出结果**:
```python
bool  # True: 资金流入持续健康, False: 存在异常
```

**实现逻辑**:
```python
def _check_capital_continuity(self, stock_code: str) -> bool:
    """
    检查资金流入是否为全天持续
    
    要求：
    - 资金流入为全天持续净流入
    - 非尾盘最后10分钟突然流入
    - 分时资金曲线平稳向上
    """
    # 1. 获取分时资金流向数据
    intraday_flow = self.adapter.get_intraday_capital_flow(stock_code)
    
    if not intraday_flow or len(intraday_flow) < 10:
        return False
    
    # 2. 检查最后10分钟是否有异常流入
    last_10min_flow = intraday_flow[-10:]
    before_flow = intraday_flow[:-10]
    
    total_flow = sum(intraday_flow)
    last_10min_total = sum(last_10min_flow)
    
    # 如果最后10分钟流入占比超过30%，视为尾盘做线
    if abs(last_10min_total) / abs(total_flow) > 0.3:
        logger.warning(f"股票 {stock_code} 尾盘资金异常流入，可能为做线")
        return False
    
    # 3. 检查是否有大幅流出跳水
    for i, flow in enumerate(intraday_flow):
        if flow < -500:  # 单分钟流出超过500万
            logger.warning(f"股票 {stock_code} 第{i}分钟资金大幅流出")
            return False
    
    return True
```

**依赖数据源**:
- 分时资金流向数据（需要新增）

**测试用例**:
```python
# 测试1: 正常持续流入
assert _check_capital_continuity("600000") == True  # 全天平稳流入

# 测试2: 尾盘做线
assert _check_capital_continuity("600001") == False  # 最后10分钟流入占比>30%

# 测试3: 大幅流出
assert _check_capital_continuity("600002") == False  # 中途有单分钟流出>500万
```

---

### 需求2: 分时走势健康度检查

**文件**: `core/analyzer/stock/stock_selector.py`

**功能描述**:
检查个股分时走势是否健康，确保走势稳健。

**业务规则**:
1. 全天在分时均线上方运行
2. 回调从未有效跌破分时均线
3. 尾盘无放量跳水

**输入参数**:
```python
stock_code: str  # 股票代码
```

**输出结果**:
```python
bool  # True: 分时走势健康, False: 走势异常
```

**实现逻辑**:
```python
def _check_intraday_trend(self, stock_code: str) -> bool:
    """
    检查分时走势是否健康
    
    要求：
    - 全天在分时均线上方运行
    - 回调从未有效跌破分时均线
    - 尾盘无放量跳水
    """
    # 1. 获取分时数据
    intraday = self.adapter.get_intraday_data(stock_code)
    
    if not intraday or len(intraday) < 10:
        return False
    
    prices = [d['price'] for d in intraday]
    volumes = [d['volume'] for d in intraday]
    
    # 2. 计算分时均线
    avg_price = sum(prices) / len(prices)
    
    # 3. 检查是否全天在均线上方
    below_avg_count = sum(1 for p in prices if p < avg_price)
    
    if below_avg_count / len(prices) > 0.3:  # 超过30%时间在均线下方
        return False
    
    # 4. 检查尾盘是否有放量跳水
    last_10min_volumes = volumes[-10:]
    avg_volume = sum(volumes) / len(volumes)
    
    for i, (price, volume) in enumerate(zip(prices[-10:], last_10min_volumes)):
        if price < avg_price and volume > avg_volume * 2:
            logger.warning(f"股票 {stock_code} 尾盘放量跳水")
            return False
    
    return True
```

**依赖数据源**:
- 分时行情数据（已有）

**测试用例**:
```python
# 测试1: 健康走势
assert _check_intraday_trend("600000") == True  # 全天在均线上方

# 测试2: 走势偏弱
assert _check_intraday_trend("600001") == False  # 超过30%时间在均线下方

# 测试3: 尾盘跳水
assert _check_intraday_trend("600002") == False  # 尾盘放量跌破均线
```

---

### 需求3: 量能放大检查

**文件**: `core/analyzer/stock/stock_selector.py`

**功能描述**:
检查个股量能是否配合，确保量价配合。

**业务规则**:
1. 当日成交量较前5日日均放大≥20%

**输入参数**:
```python
stock_code: str  # 股票代码
```

**输出结果**:
```python
bool  # True: 量能放大, False: 量能不足
```

**实现逻辑**:
```python
def _check_volume_expansion(self, stock_code: str) -> bool:
    """
    检查量能是否配合
    
    要求：
    - 当日成交量较前5日日均放大≥20%
    """
    # 1. 获取当日成交量
    today_volume = self.adapter.get_today_volume(stock_code)
    
    # 2. 获取前5日平均成交量
    avg_5d_volume = self.adapter.get_avg_volume(stock_code, days=5)
    
    if avg_5d_volume == 0:
        return False
    
    expansion_ratio = (today_volume - avg_5d_volume) / avg_5d_volume
    
    return expansion_ratio >= 0.2
```

**依赖数据源**:
- 历史成交量数据（已有）

**测试用例**:
```python
# 测试1: 量能放大
assert _check_volume_expansion("600000") == True  # 放大30%

# 测试2: 量能不足
assert _check_volume_expansion("600001") == False  # 放大10%

# 测试3: 缩量
assert _check_volume_expansion("600002") == False  # 缩量20%
```

---

### 需求4: 雷区过滤

**文件**: `core/analyzer/stock/stock_selector.py`

**功能描述**:
过滤处于雷区的股票，规避风险。

**业务规则**:
1. 排除ST/*ST股票
2. 排除近1个月有大额解禁的股票
3. 排除近3天有业绩暴雷/监管问询/大股东减持公告的股票

**输入参数**:
```python
stock_code: str  # 股票代码
```

**输出结果**:
```python
Tuple[bool, List[str]]  # (是否安全, 风险列表)
```

**实现逻辑**:
```python
def _check_risk_zone(self, stock_code: str) -> Tuple[bool, List[str]]:
    """
    检查是否处于雷区
    
    排除：
    - ST/*ST股票
    - 近1个月有大额解禁
    - 近3天有业绩暴雷/监管问询/大股东减持公告
    """
    risks = []
    
    # 1. 检查是否ST
    stock_info = self.adapter.get_stock_info(stock_code)
    if stock_info.get("is_st", False):
        risks.append("ST股票")
    
    # 2. 检查解禁（近1个月）
    unlock_info = self.adapter.get_unlock_info(stock_code, days=30)
    if unlock_info and unlock_info.get("amount", 0) > 1e8:  # 超过1亿
        risks.append(f"近30天有{unlock_info['amount']/1e8:.2f}亿解禁")
    
    # 3. 检查公告（近3天）
    announcements = self.adapter.get_announcements(stock_code, days=3)
    for ann in announcements:
        if "业绩暴雷" in ann['title'] or "亏损" in ann['title']:
            risks.append("近3天有业绩暴雷公告")
        if "问询" in ann['title'] or "监管" in ann['title']:
            risks.append("近3天有监管问询")
        if "减持" in ann['title']:
            risks.append("近3天有大股东减持公告")
    
    return len(risks) == 0, risks
```

**依赖数据源**:
- 股票基本信息（已有）
- 解禁数据（需要新增）
- 公告数据（需要新增）

**测试用例**:
```python
# 测试1: 正常股票
is_safe, risks = _check_risk_zone("600000")
assert is_safe == True and len(risks) == 0

# 测试2: ST股票
is_safe, risks = _check_risk_zone("600001")
assert is_safe == False and "ST股票" in risks

# 测试3: 有解禁
is_safe, risks = _check_risk_zone("600002")
assert is_safe == False and "解禁" in str(risks)
```

---

### 需求5: 高位连板过滤

**文件**: `core/analyzer/stock/stock_selector.py`

**功能描述**:
过滤高位连板股，避免追高。

**业务规则**:
1. 排除近3天有2个及以上涨停的股票

**输入参数**:
```python
stock_code: str  # 股票代码
```

**输出结果**:
```python
bool  # True: 非高位连板, False: 高位连板股
```

**实现逻辑**:
```python
def _check_high_position(self, stock_code: str) -> bool:
    """
    检查是否为高位连板股
    
    排除：
    - 近3天有2个及以上涨停
    """
    # 获取近3天涨停情况
    limit_up_days = self.adapter.get_limit_up_days(stock_code, days=3)
    
    return limit_up_days < 2
```

**依赖数据源**:
- 历史涨停数据（已有）

**测试用例**:
```python
# 测试1: 正常股票
assert _check_high_position("600000") == True  # 近3天0个涨停

# 测试2: 连板股
assert _check_high_position("600001") == False  # 近3天2个涨停

# 测试3: 高位股
assert _check_high_position("600002") == False  # 近3天3个涨停
```

---

### 需求6: 走势稳定性检查

**文件**: `core/analyzer/sector/hot_sector_filter.py`

**功能描述**:
检查板块走势是否稳定，识别骗线板块。

**业务规则**:
1. 板块涨幅全天稳定在前20名
2. 非尾盘10分钟突然拉升

**输入参数**:
```python
sector_data: Dict  # 板块数据
```

**输出结果**:
```python
bool  # True: 走势稳定, False: 骗线板块
```

**实现逻辑**:
```python
def _check_stability(self, sector_data: Dict) -> bool:
    """
    检查板块走势稳定性
    
    要求：
    - 板块涨幅全天稳定在前20名
    - 非尾盘10分钟突然拉升
    """
    # 1. 获取板块全天排名变化
    rank_history = sector_data.get("rank_history", [])
    
    if len(rank_history) < 10:
        return False
    
    # 2. 检查最后10分钟排名是否突然提升超过10名
    last_10min_ranks = rank_history[-10:]
    before_ranks = rank_history[:-10]
    
    avg_last_10 = sum(last_10min_ranks) / len(last_10min_ranks)
    avg_before = sum(before_ranks) / len(before_ranks)
    
    # 如果尾盘突然拉升超过10名，视为"骗线板块"
    if avg_before - avg_last_10 > 10:
        logger.warning(f"板块 {sector_data['name']} 尾盘突然拉升，可能为骗线")
        return False
    
    return True
```

**依赖数据源**:
- 板块排名历史数据（需要新增）

**测试用例**:
```python
# 测试1: 稳定板块
assert _check_stability(sector_data) == True  # 全天排名稳定

# 测试2: 骗线板块
assert _check_stability(sector_data) == False  # 尾盘突然拉升

# 测试3: 数据不足
assert _check_stability({}) == False  # 无历史数据
```

---

### 需求7: 消息催化加分

**文件**: `core/analyzer/sector/hot_sector_filter.py`

**功能描述**:
检查板块是否有明确的消息催化，提升胜率。

**业务规则**:
1. 政策利好
2. 行业利好
3. 事件驱动
4. 业绩超预期

**输入参数**:
```python
sector_name: str  # 板块名称
```

**输出结果**:
```python
List[Dict]  # 催化列表
```

**实现逻辑**:
```python
def _check_catalyst(self, sector_name: str) -> List[Dict]:
    """
    检查板块是否有明确的消息催化
    
    催化类型：
    - 政策利好
    - 行业利好
    - 事件驱动
    - 业绩超预期
    """
    catalysts = []
    
    # 1. 从新闻数据中提取催化信息
    news = self.adapter.get_sector_news(sector_name, days=1)
    
    for item in news:
        # 政策利好
        if any(kw in item['title'] for kw in ["政策", "利好", "支持", "扶持"]):
            catalysts.append({
                "type": "政策利好",
                "title": item['title'],
                "score": 10
            })
        
        # 行业利好
        elif any(kw in item['title'] for kw in ["行业", "景气", "增长", "爆发"]):
            catalysts.append({
                "type": "行业利好",
                "title": item['title'],
                "score": 8
            })
        
        # 事件驱动
        elif any(kw in item['title'] for kw in ["突破", "创新", "首发", "签约"]):
            catalysts.append({
                "type": "事件驱动",
                "title": item['title'],
                "score": 6
            })
        
        # 业绩超预期
        elif any(kw in item['title'] for kw in ["业绩", "超预期", "大增", "翻倍"]):
            catalysts.append({
                "type": "业绩超预期",
                "title": item['title'],
                "score": 12
            })
    
    return catalysts
```

**依赖数据源**:
- 板块新闻数据（需要新增）

**测试用例**:
```python
# 测试1: 有政策利好
catalysts = _check_catalyst("人工智能")
assert len(catalysts) > 0 and catalysts[0]['type'] == "政策利好"

# 测试2: 无催化
catalysts = _check_catalyst("冷门板块")
assert len(catalysts) == 0

# 测试3: 多重催化
catalysts = _check_catalyst("新能源汽车")
assert len(catalysts) >= 2
```

---

### 需求8: 一字板涨停排除

**文件**: `core/analyzer/sector/hot_sector_filter.py`

**功能描述**:
统计涨停家数时排除一字板，确保板块联动性。

**业务规则**:
1. 只统计换手涨停板
2. 排除一字涨停板

**输入参数**:
```python
sector_data: Dict  # 板块数据
```

**输出结果**:
```python
int  # 换手涨停家数
```

**实现逻辑**:
```python
def _count_non_one_board_limit_up(self, sector_data: Dict) -> int:
    """
    统计换手涨停家数（排除一字板）
    
    要求：
    - 只统计换手涨停板
    - 排除一字涨停板
    """
    limit_up_stocks = sector_data.get("limit_up_stocks", [])
    count = 0
    
    for stock in limit_up_stocks:
        # 检查是否为一字板
        open_price = stock.get("open_price", 0)
        close_price = stock.get("close_price", 0)
        high_price = stock.get("high_price", 0)
        low_price = stock.get("low_price", 0)
        
        # 一字板特征：开盘价=收盘价=最高价=最低价
        if open_price == close_price == high_price == low_price:
            continue  # 排除一字板
        
        count += 1
    
    return count
```

**依赖数据源**:
- 涨停股明细数据（已有）

**测试用例**:
```python
# 测试1: 全部换手板
sector_data = {
    "limit_up_stocks": [
        {"open_price": 10, "close_price": 11, "high_price": 11.5, "low_price": 9.8},
        {"open_price": 20, "close_price": 22, "high_price": 22.5, "low_price": 19.5}
    ]
}
assert _count_non_one_board_limit_up(sector_data) == 2

# 测试2: 包含一字板
sector_data = {
    "limit_up_stocks": [
        {"open_price": 10, "close_price": 10, "high_price": 10, "low_price": 10},
        {"open_price": 20, "close_price": 22, "high_price": 22.5, "low_price": 19.5}
    ]
}
assert _count_non_one_board_limit_up(sector_data) == 1

# 测试3: 全部一字板
sector_data = {
    "limit_up_stocks": [
        {"open_price": 10, "close_price": 10, "high_price": 10, "low_price": 10}
    ]
}
assert _count_non_one_board_limit_up(sector_data) == 0
```

---

## 🔌 数据源适配需求

---

### 需求9: 北向资金接口修复

**文件**: `core/data_engine/miaoxiang.py`

**问题描述**:
```
'MiaoxiangCollector' object has no attribute 'get_north_flow'
```

**解决方案**:
在MiaoxiangCollector类中添加 `get_north_flow()` 方法。

**实现逻辑**:
```python
def get_north_flow(self) -> Dict[str, Any]:
    """
    获取北向资金流向数据
    
    Returns:
        Dict: {
            "total_flow": float,  # 总净流入（亿元）
            "sh_flow": float,     # 沪股通净流入
            "sz_flow": float,     # 深股通净流入
            "timestamp": str      # 时间戳
        }
    """
    try:
        # 方案1: 使用妙想API
        # TODO: 查询妙想API文档，找到北向资金接口
        
        # 方案2: 使用akshare备用
        import akshare as ak
        df = ak.stock_em_hsgt_north_net_flow_in(symbol="北上")
        
        if df is not None and len(df) > 0:
            latest = df.iloc[-1]
            return {
                "total_flow": float(latest['当日净流入']),
                "sh_flow": float(latest.get('沪股通净流入', 0)),
                "sz_flow": float(latest.get('深股通净流入', 0)),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        
        return {"total_flow": 0.0, "sh_flow": 0.0, "sz_flow": 0.0}
        
    except Exception as e:
        logger.error(f"获取北向资金失败: {e}")
        return {"total_flow": 0.0, "sh_flow": 0.0, "sz_flow": 0.0}
```

**测试用例**:
```python
# 测试: 获取北向资金
collector = MiaoxiangCollector()
flow = collector.get_north_flow()
assert "total_flow" in flow
assert isinstance(flow["total_flow"], (int, float))
```

---

### 需求10: 分时资金流向数据源

**文件**: `core/data_engine/t1_data_adapter.py`

**功能描述**:
获取个股分时资金流向数据。

**接口定义**:
```python
def get_intraday_capital_flow(self, stock_code: str) -> List[float]:
    """
    获取分时资金流向数据
    
    Args:
        stock_code: 股票代码
    
    Returns:
        List[float]: 每分钟资金流向（万元）
    """
    # TODO: 实现数据获取逻辑
    # 数据源选项：
    # 1. 东方财富分时资金流向API
    # 2. 同花顺分时资金流向
    # 3. akshare分时资金流向
    pass
```

**数据格式**:
```python
[
    100.5,   # 第1分钟净流入100.5万
    -50.2,   # 第2分钟净流出50.2万
    200.3,   # 第3分钟净流入200.3万
    ...
]
```

---

### 需求11: 公告数据源

**文件**: `core/data_engine/collectors.py`

**功能描述**:
获取股票公告数据。

**接口定义**:
```python
def get_announcements(self, stock_code: str, days: int = 3) -> List[Dict]:
    """
    获取股票公告
    
    Args:
        stock_code: 股票代码
        days: 查询天数
    
    Returns:
        List[Dict]: 公告列表
    """
    # TODO: 实现数据获取逻辑
    # 数据源选项：
    # 1. 东方财富公告API
    # 2. 巨潮资讯网
    # 3. 上交所/深交所公告
    pass
```

**数据格式**:
```python
[
    {
        "code": "600000",
        "title": "关于股东减持股份的公告",
        "type": "减持",
        "date": "2026-03-20",
        "url": "http://..."
    },
    ...
]
```

---

### 需求12: 解禁数据源

**文件**: `core/data_engine/collectors.py`

**功能描述**:
获取股票解禁数据。

**接口定义**:
```python
def get_unlock_info(self, stock_code: str, days: int = 30) -> Optional[Dict]:
    """
    获取解禁信息
    
    Args:
        stock_code: 股票代码
        days: 查询天数
    
    Returns:
        Optional[Dict]: 解禁信息
    """
    # TODO: 实现数据获取逻辑
    # 数据源选项：
    # 1. 东方财富解禁数据API
    # 2. 同花顺解禁数据
    # 3. akshare解禁数据
    pass
```

**数据格式**:
```python
{
    "code": "600000",
    "date": "2026-03-25",
    "amount": 500000000,  # 解禁金额（元）
    "ratio": 5.5,         # 解禁比例（%）
    "type": "首发原股东限售股份"
}
```

---

## 📊 开发优先级建议

### 第一批（高优先级，预计2天）

1. **北向资金接口修复** - 阻塞大盘环境判断
2. **资金流入持续性检查** - 核心风控功能
3. **分时走势健康度检查** - 核心风控功能
4. **量能放大检查** - 核心风控功能
5. **高位连板过滤** - 核心风控功能

### 第二批（中优先级，预计1天）

6. **雷区过滤** - 需要公告数据源
7. **走势稳定性检查** - 需要板块排名历史
8. **一字板涨停排除** - 优化板块筛选

### 第三批（增强功能，预计1天）

9. **消息催化加分** - 需要新闻数据源
10. **公告数据源** - 支持雷区过滤
11. **解禁数据源** - 支持雷区过滤
12. **分时资金流向数据源** - 支持资金持续性检查

---

## 🧪 测试要求

### 单元测试

每个功能模块都需要编写单元测试，测试覆盖率≥80%。

**测试文件结构**:
```
tests/
├── test_stock_selector.py      # 个股筛选器测试
├── test_sector_filter.py       # 板块筛选器测试
├── test_data_adapter.py        # 数据适配器测试
└── test_collectors.py          # 数据采集器测试
```

### 集成测试

测试完整的T+1策略流程，确保各模块协同工作正常。

**测试场景**:
1. 正常交易日的完整流程
2. 环境不佳时的空仓逻辑
3. 熔断机制的触发
4. 数据源失败的降级处理

---

## 📝 开发规范

### 代码规范

1. 使用Python 3.9+语法
2. 遵循PEP 8编码规范
3. 所有函数必须有docstring
4. 关键逻辑必须有注释

### 日志规范

```python
import logging

logger = logging.getLogger(__name__)

# 信息日志
logger.info(f"开始检查股票 {stock_code}")

# 警告日志
logger.warning(f"股票 {stock_code} 尾盘资金异常流入")

# 错误日志
logger.error(f"获取数据失败: {e}")

# 调试日志
logger.debug(f"资金流入数据: {intraday_flow}")
```

### 异常处理

```python
try:
    # 业务逻辑
    result = self._check_capital_continuity(stock_code)
except Exception as e:
    logger.error(f"检查资金持续性失败: {e}")
    return False  # 失败时返回False，避免误判
```

---

## 📦 交付清单

### 代码文件

- [ ] `core/analyzer/stock/stock_selector.py` - 新增5个方法
- [ ] `core/analyzer/sector/hot_sector_filter.py` - 新增3个方法
- [ ] `core/data_engine/t1_data_adapter.py` - 新增数据接口
- [ ] `core/data_engine/miaoxiang.py` - 修复北向资金接口
- [ ] `core/data_engine/collectors.py` - 新增公告和解禁数据源

### 测试文件

- [ ] `tests/test_stock_selector.py` - 单元测试
- [ ] `tests/test_sector_filter.py` - 单元测试
- [ ] `tests/test_integration.py` - 集成测试

### 文档

- [ ] API文档更新
- [ ] 测试报告
- [ ] 部署文档

---

## 🚀 开发流程建议

### Step 1: 环境准备（0.5天）
- 搭建开发环境
- 配置数据源
- 准备测试数据

### Step 2: 核心功能开发（2天）
- 开发高优先级5项功能
- 编写单元测试
- 本地测试验证

### Step 3: 数据源适配（1天）
- 修复北向资金接口
- 新增公告和解禁数据源
- 新增分时资金流向数据源

### Step 4: 增强功能开发（1天）
- 开发中优先级3项功能
- 编写单元测试
- 本地测试验证

### Step 5: 集成测试（0.5天）
- 编写集成测试
- 执行完整流程测试
- 修复发现的问题

### Step 6: 部署上线（0.5天）
- 代码审查
- 部署到生产环境
- 监控运行状态

---

**总预计工时**: 约33小时（4个工作日）
**建议开发周期**: 6天（包含测试和部署）

---

**文档生成时间**: 2026-03-21 10:35:00
**文档版本**: v1.0
