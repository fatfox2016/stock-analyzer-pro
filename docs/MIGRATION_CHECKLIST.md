# 代码迁移检查清单

## 文档信息

| 项目 | 内容 |
|------|------|
| **版本** | v2.0 |
| **创建日期** | 2026-03-18 |
| **源项目** | a-stock-analyzer |
| **目标项目** | stock-analyzer-pro |
| **维护者** | Clawdbot助手 |

---

## 一、迁移项目总览

### 1.1 迁移统计

| 分类 | 项目数 | 已完成 | 进行中 | 待迁移 | 完成率 |
|------|--------|--------|--------|--------|--------|
| 数据采集模块 | 12 | 0 | 0 | 12 | 0% |
| 分析引擎模块 | 8 | 0 | 0 | 8 | 0% |
| 报告系统模块 | 4 | 0 | 0 | 4 | 0% |
| **总计** | **24** | **0** | **0** | **24** | **0%** |

### 1.2 迁移进度可视化

```
┌─────────────────────────────────────────────────────────────────┐
│                        迁移进度追踪                              │
├─────────────────────────────────────────────────────────────────┤
│ 数据采集模块  [░░░░░░░░░░░░░░░░░░░░]  0% (0/12)               │
│ 分析引擎模块  [░░░░░░░░░░░░░░░░░░░░]  0% (0/8)                │
│ 报告系统模块  [░░░░░░░░░░░░░░░░░░░░]  0% (0/4)                │
├─────────────────────────────────────────────────────────────────┤
│ 总体进度      [░░░░░░░░░░░░░░░░░░░░]  0% (0/24)               │
└─────────────────────────────────────────────────────────────────┘
```

---

## 二、数据采集模块迁移清单

### 2.1 市场数据采集

#### 2.1.1 东方财富API市场数据

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_get_index_data_eastmoney` |
| **源代码行** | 第 200-280 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_collect_market_from_eastmoney_api` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _get_index_data_eastmoney(self, trade_date: str = None) -> Dict:
    """直接调用东方财富API获取指数数据"""
    try:
        import requests
        url = "https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=20&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426289&fltt=2&invt=2&fid=f3&fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23&fields=f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f10,f15,f16,f17,f18&_=1620221481987"
        response = requests.get(url, timeout=10)
        data = response.json()
        
        index_map = {
            '上证指数': {'code': '1.000001', 'prefix': 'sh'},
            '深证成指': {'code': '0.399001', 'prefix': 'sz'},
            '创业板指': {'code': '0.399006', 'prefix': 'cyb'}
        }
        
        result = {}
        for row in data.get('data', {}).get('diff', []):
            code = row.get('f12', '')
            name = row.get('f14', '')
            for index_name, info in index_map.items():
                if code == info['code']:
                    prefix = info['prefix']
                    result.update({
                        f'{prefix}_close': row.get('f2', np.nan),
                        f'{prefix}_change': row.get('f4', np.nan),
                        f'{prefix}_change_percent': row.get('f3', np.nan)
                    })
                    break
                    
        return result if result else None
    except Exception as e:
        logger.error(f"东方财富API获取指数数据失败: {e}")
        return None
```

**迁移要点**:
- [ ] 适配新项目数据结构
- [ ] 添加错误重试机制
- [ ] 集成缓存系统
- [ ] 添加数据验证

---

#### 2.1.2 新浪API市场数据

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_get_index_data_sina` |
| **源代码行** | 第 280-350 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_collect_market_from_sina` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _get_index_data_sina(self, trade_date: str = None) -> Dict:
    """使用新浪API获取指数数据"""
    try:
        import requests
        url = "https://hq.sinajs.cn/list=sh000001,sz399001,sz399006"
        response = requests.get(url, timeout=10)
        content = response.text
        
        index_map = {
            'sh000001': 'sh',
            'sz399001': 'sz',
            'sz399006': 'cyb'
        }
        
        result = {}
        for line in content.split('\n'):
            if 'var hq_str_' in line:
                parts = line.split('=')
                if len(parts) < 2:
                    continue
                code = parts[0].split('_')[-1]
                data_str = parts[1].strip().strip('"')
                data_parts = data_str.split(',')
                if code in index_map and len(data_parts) >= 4:
                    prefix = index_map[code]
                    result.update({
                        f'{prefix}_close': float(data_parts[3]),
                        f'{prefix}_change': float(data_parts[3]) - float(data_parts[2]),
                        f'{prefix}_change_percent': float(data_parts[3])/float(data_parts[2])*100 - 100
                    })
                    
        return result if result else None
    except Exception as e:
        logger.error(f"新浪API获取指数数据失败: {e}")
        return None
```

**迁移要点**:
- [ ] 作为备用数据源
- [ ] 添加响应格式验证
- [ ] 处理编码问题

---

### 2.2 板块数据采集

#### 2.2.1 东方财富API板块数据

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_get_sector_data_eastmoney` |
| **源代码行** | 第 500-600 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_collect_sector_from_eastmoney_api` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _collect_sector_from_eastmoney_api(self, date: str) -> pd.DataFrame:
    """从东方财富API采集板块数据"""
    try:
        import requests
        url = "https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=100&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426289&fltt=2&invt=2&fid=f3&fs=m:90+t:2,m:90+t:20,m:90+t:21,m:90+t:22,m:90+t:23,m:90+t:24,m:90+t:25,m:90+t:26,m:90+t:27,m:90+t:28&fields=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152&_=1620221481987"
        response = requests.get(url, timeout=10)
        data = response.json()
        
        items = []
        for row in data.get('data', {}).get('diff', []):
            item = {
                '板块名称': row.get('f14', ''),
                '最新价': row.get('f2', 0),
                '涨跌幅': row.get('f3', 0),
                '涨跌额': row.get('f4', 0),
                '成交量': row.get('f5', 0),
                '成交额': row.get('f6', 0),
                '换手率': row.get('f8', 0),
                '上涨家数': row.get('f15', 0),
                '下跌家数': row.get('f16', 0),
                '平盘家数': row.get('f17', 0)
            }
            items.append(item)
            
        return pd.DataFrame(items)
    except Exception as e:
        logger.error(f"东方财富API获取板块数据失败: {e}")
        return pd.DataFrame()
```

**迁移要点**:
- [ ] 添加板块类型区分（行业/概念）
- [ ] 数据去重处理
- [ ] 添加数据完整性检查

---

#### 2.2.2 板块数据标准化

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_standardize_sector_columns` |
| **源代码行** | 第 600-700 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_standardize_sector_columns` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _standardize_sector_columns(self, df: pd.DataFrame) -> pd.DataFrame:
    """标准化板块数据列名"""
    if df.empty:
        return df
    
    column_mapping = {
        '板块': '板块名称',
        '名称': '板块名称',
        'label': '板块名称',
        'sector_name': '板块名称',
        'sector': '板块名称',
        '行业': '板块名称',
        'industry': '板块名称',
        'name': '板块名称',
        '涨跌幅': 'change_percent',
        '涨幅': 'change_percent',
        '涨幅%': 'change_percent',
        'change_percent': 'change_percent',
        'pct_change': 'change_percent',
        'change': 'change_percent',
        'change_pct': 'change_percent',
        '资金流向': 'fund_flow',
        '主力净流入': 'main_fund_flow',
        '净流入': 'fund_flow',
        'fund_flow': 'fund_flow',
        'net_inflow': 'fund_flow',
        '主力资金': 'main_fund_flow',
        '总成交量': 'volume',
        '成交量': 'volume',
        'volume': 'volume',
        '总成交额': 'turnover',
        '成交额': 'turnover',
        'turnover': 'turnover',
        '换手率': 'turnover_rate',
        'turnover_rate': 'turnover_rate',
        '公司家数': 'company_count',
        '平均价格': 'avg_price',
        '涨跌额': 'change_amount',
        'change_amount': 'change_amount',
        '上涨家数': 'up_count',
        '下跌家数': 'down_count'
    }
    
    rename_dict = {}
    for col in df.columns:
        if col in column_mapping:
            rename_dict[col] = column_mapping[col]
        elif '板块' in col and '名称' not in col:
            rename_dict[col] = '板块名称'
        elif '涨跌' in col and '幅' in col:
            rename_dict[col] = 'change_percent'
        elif '资金' in col and '流' in col:
            rename_dict[col] = 'fund_flow'
    
    if rename_dict:
        df = df.rename(columns=rename_dict)
        logger.info(f"列名标准化: {rename_dict}")
    
    if df.columns.duplicated().any():
        duplicated_cols = df.columns[df.columns.duplicated()].unique()
        logger.warning(f"发现重复列名: {duplicated_cols}")
        df = df.loc[:, ~df.columns.duplicated()]
        logger.info("已去除重复列")
    
    return df
```

---

### 2.3 涨停个股采集

#### 2.3.1 涨停个股主采集方法

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `collect_limit_up_stocks` |
| **源代码行** | 第 800-900 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `collect_limit_up_stocks` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def collect_limit_up_stocks(self, trade_date: str = None) -> pd.DataFrame:
    """采集涨停个股数据"""
    try:
        limit_up_dfs = []
        
        sources = [
            ('custom_scan', self._scan_limit_up_stocks, [trade_date], {}),
            ('ak_em', self._get_limit_up_data_akshare, [], {}),
            ('eastmoney_api', self._get_limit_up_data_eastmoney, [], {})
        ]
        
        for source_name, func, args, kwargs in sources:
            try:
                logger.info(f"尝试{source_name}数据源...")
                data = func(*args, **kwargs)
                if not data.empty:
                    limit_up_dfs.append(data)
                    logger.info(f"{source_name}成功获取{len(data)}条涨停数据")
            except Exception as e:
                logger.error(f"{source_name}失败: {e}")
                continue
        
        if limit_up_dfs:
            merged_df = pd.concat(limit_up_dfs, ignore_index=True)
            merged_df = merged_df.drop_duplicates(subset=['代码'], keep='first')
        else:
            merged_df = pd.DataFrame()
        
        if not merged_df.empty:
            if not trade_date:
                trade_date = self._get_trading_date()
            merged_df['trade_date'] = trade_date
            merged_df = self._standardize_limit_up_data(merged_df)
            merged_df = self.analyze_limit_up_reasons(merged_df)
            
            required_columns = ['trade_date', '代码', '名称', '最新价', '涨跌幅', '涨停时间', 
                              '封单额', '换手率', '流通市值', '所属行业', '概念板块', '涨停原因']
            merged_df = merged_df[[col for col in required_columns if col in merged_df.columns]]
            
        return merged_df
        
    except Exception as e:
        logger.error(f"采集涨停个股数据失败: {e}")
        return pd.DataFrame()
```

**迁移要点**:
- [ ] 实现多数据源合并逻辑
- [ ] 添加数据去重机制
- [ ] 集成涨停原因分析

---

#### 2.3.2 Akshare涨停数据

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_get_limit_up_data_akshare` |
| **源代码行** | 第 900-1000 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_get_limit_up_data_akshare` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _get_limit_up_data_akshare(self) -> pd.DataFrame:
    """使用Akshare获取涨停数据"""
    try:
        import akshare as ak
        limit_up_data = None
        for func_name in ['stock_zt_pool_em', 'stock_zt_pool_zt_em', 'stock_zt_pool_zt_zt_em']:
            try:
                if hasattr(ak, func_name):
                    limit_up_data = getattr(ak, func_name)()
                    if limit_up_data is not None and not limit_up_data.empty:
                        break
            except Exception as e:
                logger.debug(f"{func_name}失败: {e}")
                continue
        
        if limit_up_data is not None and not limit_up_data.empty:
            column_mapping = {
                '代码': '代码',
                '股票代码': '代码',
                '名称': '名称',
                '股票名称': '名称',
                '最新价': '最新价',
                '现价': '最新价',
                '涨跌幅': '涨跌幅',
                '涨幅': '涨跌幅',
                '涨停时间': '涨停时间',
                '封板时间': '涨停时间',
                '涨停封单': '封单额',
                '封单金额': '封单额',
                '封单': '封单额',
                '换手率': '换手率',
                '流通市值': '流通市值',
                '流通值': '流通市值',
                '行业': '所属行业',
                '概念': '概念板块',
                '涨停原因': '涨停原因',
                '原因': '涨停原因'
            }
            
            rename_dict = {}
            for col in limit_up_data.columns:
                if col in column_mapping:
                    rename_dict[col] = column_mapping[col]
                elif '代码' in col:
                    rename_dict[col] = '代码'
                elif '名称' in col:
                    rename_dict[col] = '名称'
            
            if rename_dict:
                limit_up_data = limit_up_data.rename(columns=rename_dict)
            
            return limit_up_data
        
        return pd.DataFrame()
        
    except Exception as e:
        logger.error(f"Akshare涨停数据获取失败: {e}")
        return pd.DataFrame()
```

---

#### 2.3.3 市场扫描涨停股

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_scan_limit_up_stocks` |
| **源代码行** | 第 1000-1050 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_scan_limit_up_stocks` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _scan_limit_up_stocks(self, trade_date: str) -> pd.DataFrame:
    """扫描A股市场寻找涨停股票"""
    try:
        import akshare as ak
        logger.info("扫描A股市场寻找涨停股票...")
        stock_list = ak.stock_zh_a_spot()
        if not stock_list.empty:
            limit_up_stocks = stock_list[stock_list['涨跌幅'] >= 9.9]
            if not limit_up_stocks.empty:
                logger.info(f"扫描发现{len(limit_up_stocks)}只涨停股票")
                return limit_up_stocks
    except Exception as e:
        logger.error(f"市场扫描失败: {e}")
    return pd.DataFrame()
```

---

#### 2.3.4 涨停数据标准化

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/data_collector.py` |
| **源方法** | `_standardize_limit_up_data` |
| **源代码行** | 第 1050-1100 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/data_engine/__init__.py` |
| **目标方法** | `_standardize_limit_up_data` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _standardize_limit_up_data(self, df: pd.DataFrame) -> pd.DataFrame:
    """标准化涨停个股数据格式"""
    if df.empty:
        return df
    
    column_mapping = {
        '股票代码': '代码',
        '股票名称': '名称',
        '现价': '最新价',
        '价格': '最新价',
        '涨幅': '涨跌幅',
        '涨停封单': '封单额',
        '封单金额': '封单额',
        '封单': '封单额',
        '涨跌幅%': '涨跌幅',
        '流通值': '流通市值',
        '行业': '所属行业',
        '概念': '概念板块',
        '原因': '涨停原因',
        '涨停动因': '涨停原因',
        '封板时间': '涨停时间',
        '封板金额': '封单额'
    }
    
    df = df.rename(columns=column_mapping)
    
    numeric_columns = ['最新价', '涨跌幅', '封单额', '换手率', '流通市值']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', '').str.replace('%', ''), errors='coerce')
    
    return df
```

---

### 2.4 数据采集迁移汇总

| 序号 | 方法名 | 源文件 | 目标文件 | 优先级 | 状态 |
|------|--------|--------|----------|--------|------|
| 1 | `_collect_market_from_eastmoney_api` | data_collector.py:200-280 | core/data_engine/__init__.py | P0 | ❌ |
| 2 | `_collect_market_from_sina` | data_collector.py:280-350 | core/data_engine/__init__.py | P0 | ❌ |
| 3 | `_collect_sector_from_eastmoney_api` | data_collector.py:500-600 | core/data_engine/__init__.py | P0 | ❌ |
| 4 | `_collect_sector_from_eastmoney_web` | data_collector.py:600-700 | core/data_engine/__init__.py | P0 | ❌ |
| 5 | `_standardize_sector_columns` | data_collector.py:600-700 | core/data_engine/__init__.py | P0 | ❌ |
| 6 | `_merge_duplicate_columns` | data_collector.py:700-750 | core/data_engine/__init__.py | P1 | ❌ |
| 7 | `collect_limit_up_stocks` | data_collector.py:800-900 | core/data_engine/__init__.py | P0 | ❌ |
| 8 | `_get_limit_up_data_akshare` | data_collector.py:900-1000 | core/data_engine/__init__.py | P0 | ❌ |
| 9 | `_get_limit_up_data_eastmoney` | data_collector.py:1000-1050 | core/data_engine/__init__.py | P0 | ❌ |
| 10 | `_scan_limit_up_stocks` | data_collector.py:1000-1050 | core/data_engine/__init__.py | P0 | ❌ |
| 11 | `_standardize_limit_up_data` | data_collector.py:1050-1100 | core/data_engine/__init__.py | P0 | ❌ |
| 12 | `_get_healthy_source_order` | data_collector.py:350-400 | core/data_engine/__init__.py | P1 | ❌ |

---

## 三、分析引擎模块迁移清单

### 3.1 板块分析器

#### 3.1.1 热门板块识别

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/sector_analyzer.py` |
| **源方法** | `find_hot_sectors` |
| **源代码行** | 第 100-200 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/analyzer/sector/analyzer.py` |
| **目标方法** | `find_hot_sectors` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def find_hot_sectors(self, sector_data: pd.DataFrame, top_n: int = 5) -> List[Dict]:
    """找出热门板块（综合分析）"""
    if sector_data.empty:
        return []
    
    try:
        hot_sectors = []
        
        fund_cols = [col for col in sector_data.columns if '资金' in col or '净流入' in col]
        change_cols = [col for col in sector_data.columns if '涨跌幅' in col or '涨幅' in col]
        turnover_cols = [col for col in sector_data.columns if '换手率' in col]
        volume_cols = [col for col in sector_data.columns if '成交额' in col or '成交量' in col]
        
        for idx, row in sector_data.iterrows():
            score = 0
            sector_info = {
                '板块名称': row.get('板块名称', ''),
                '资金净流入': 0,
                '涨跌幅': 0,
                '换手率': 0,
                '成交额': 0,
                '综合评分': 0,
                '核心逻辑': '',
                '联动板块': []
            }
            
            if fund_cols:
                fund_value = pd.to_numeric(row[fund_cols[0]], errors='coerce')
                if pd.notna(fund_value):
                    sector_info['资金净流入'] = fund_value
                    score += min(fund_value / 1e8, 40)
            
            if change_cols:
                change_value = pd.to_numeric(row[change_cols[0]], errors='coerce')
                if pd.notna(change_value):
                    sector_info['涨跌幅'] = change_value
                    score += abs(change_value) * 2
            
            if turnover_cols:
                turnover_value = pd.to_numeric(str(row[turnover_cols[0]]).replace('%', ''), errors='coerce')
                if pd.notna(turnover_value):
                    sector_info['换手率'] = turnover_value
                    score += turnover_value * 0.5
            
            if volume_cols:
                volume_value = pd.to_numeric(str(row[volume_cols[0]]).replace(',', ''), errors='coerce')
                if pd.notna(volume_value):
                    sector_info['成交额'] = volume_value
                    score += min(volume_value / 1e9, 20)
            
            sector_info['综合评分'] = round(score, 2)
            hot_sectors.append(sector_info)
        
        hot_sectors = sorted(hot_sectors, key=lambda x: x['综合评分'], reverse=True)
        
        for i, sector in enumerate(hot_sectors[:top_n]):
            sector['核心逻辑'] = self._generate_sector_logic(sector)
            sector['联动板块'] = self._find_linked_sectors(sector['板块名称'], hot_sectors)
        
        return hot_sectors[:top_n]
        
    except Exception as e:
        logger.error(f"热门板块分析失败: {e}")
        return []
```

**迁移要点**:
- [ ] 适配新数据结构
- [ ] 优化评分算法
- [ ] 添加板块分类

---

#### 3.1.2 板块逻辑生成

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/sector_analyzer.py` |
| **源方法** | `_generate_sector_logic` |
| **源代码行** | 第 200-250 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/analyzer/sector/analyzer.py` |
| **目标方法** | `_generate_sector_logic` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _generate_sector_logic(self, sector: Dict) -> str:
    """生成板块分析核心逻辑"""
    logic_parts = []
    
    if sector.get('涨跌幅', 0) > 3:
        logic_parts.append("大幅上涨")
    elif sector.get('涨跌幅', 0) > 1:
        logic_parts.append("稳健上涨")
    elif sector.get('涨跌幅', 0) < -3:
        logic_parts.append("明显回调")
    
    if sector.get('资金净流入', 0) > 5e8:
        logic_parts.append("资金大幅流入")
    elif sector.get('资金净流入', 0) > 1e8:
        logic_parts.append("资金净流入")
    
    if sector.get('换手率', 0) > 10:
        logic_parts.append("交易活跃")
    elif sector.get('换手率', 0) > 5:
        logic_parts.append("交投温和")
    
    return "、".join(logic_parts) if logic_parts else "横盘整理"
```

---

#### 3.1.3 联动板块分析

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/sector_analyzer.py` |
| **源方法** | `_find_linked_sectors` |
| **源代码行** | 第 250-300 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/analyzer/sector/analyzer.py` |
| **目标方法** | `_find_linked_sectors` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _find_linked_sectors(self, sector_name: str, all_sectors: List[Dict]) -> List[str]:
    """找出联动板块"""
    linked_map = {
        '新能源汽车': ['锂电池', '光伏', '储能', '有色金属'],
        '锂电池': ['新能源汽车', '储能', '有色金属', '化工'],
        '光伏': ['储能', '电力', '新能源', '半导体'],
        '半导体': ['芯片', '人工智能', '软件', '电子'],
        '人工智能': ['软件', '大数据', '云计算', '机器人'],
        '医药': ['医疗器械', '中药', '生物疫苗', '医疗服务'],
        '白酒': ['食品饮料', '消费', '零售'],
        '银行': ['证券', '保险', '金融', '房地产'],
    }
    return linked_map.get(sector_name, [])
```

---

### 3.2 个股分析器

#### 3.2.1 涨停股分析

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/stock_analyzer.py` |
| **源方法** | `analyze_limit_up_stocks` |
| **源代码行** | 第 100-200 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/analyzer/stock/analyzer.py` |
| **目标方法** | `analyze_limit_up_stocks` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def analyze_limit_up_stocks(self, limit_up_data: pd.DataFrame) -> pd.DataFrame:
    """分析涨停个股"""
    if limit_up_data.empty:
        return limit_up_data
    
    try:
        for idx, row in limit_up_data.iterrows():
            stock_code = row.get('代码', '')
            stock_name = row.get('名称', '')
            
            limit_up_data.at[idx, '涨停原因'] = self._analyze_limit_up_reason(row)
            limit_up_data.at[idx, '风险等级'] = self._assess_risk_level(row)
            limit_up_data.at[idx, '操作建议'] = self._generate_insights(row)
            
        return limit_up_data
    except Exception as e:
        logger.error(f"涨停股分析失败: {e}")
        return limit_up_data
```

---

#### 3.2.2 涨停原因分析

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/stock_analyzer.py` |
| **源方法** | `_analyze_limit_up_reason` |
| **源代码行** | 第 200-300 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/analyzer/stock/analyzer.py` |
| **目标方法** | `_analyze_limit_up_reason` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _analyze_limit_up_reason(self, stock_data: pd.Series) -> str:
    """分析涨停原因"""
    reasons = []
    
    turnover = stock_data.get('换手率', 0)
    if turnover > 15:
        reasons.append("高换手")
    elif turnover < 5:
        reasons.append("低换手")
    
    fund_flow = stock_data.get('资金净流入', 0)
    if fund_flow > 1e8:
        reasons.append("资金大幅流入")
    
    limit_time = stock_data.get('涨停时间', '')
    if limit_time and limit_time < '10:00':
        reasons.append("早盘封板")
    elif limit_time and limit_time > '14:00':
        reasons.append("尾盘封板")
    
    return "、".join(reasons) if reasons else "技术性涨停"
```

---

#### 3.2.3 风险等级评估

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/stock_analyzer.py` |
| **源方法** | `_assess_risk_level` |
| **源代码行** | 第 300-400 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/analyzer/stock/analyzer.py` |
| **目标方法** | `_assess_risk_level` |
| **优先级** | P0 (最高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _assess_risk_level(self, stock_data: pd.Series) -> str:
    """评估风险等级"""
    risk_score = 0
    
    turnover = stock_data.get('换手率', 0)
    if turnover > 20:
        risk_score += 2
    elif turnover > 10:
        risk_score += 1
    
    limit_time = stock_data.get('涨停时间', '')
    if limit_time and limit_time > '14:30':
        risk_score += 2
    elif limit_time and limit_time > '13:00':
        risk_score += 1
    
    seal_amount = stock_data.get('封单额', 0)
    if seal_amount < 1e7:
        risk_score += 2
    elif seal_amount < 5e7:
        risk_score += 1
    
    if risk_score >= 4:
        return "高风险"
    elif risk_score >= 2:
        return "中风险"
    else:
        return "低风险"
```

---

### 3.3 分析引擎迁移汇总

| 序号 | 方法名 | 源文件 | 目标文件 | 优先级 | 状态 |
|------|--------|--------|----------|--------|------|
| 1 | `find_hot_sectors` | sector_analyzer.py:100-200 | core/analyzer/sector/analyzer.py | P0 | ❌ |
| 2 | `_generate_sector_logic` | sector_analyzer.py:200-250 | core/analyzer/sector/analyzer.py | P0 | ❌ |
| 3 | `_find_linked_sectors` | sector_analyzer.py:250-300 | core/analyzer/sector/analyzer.py | P0 | ❌ |
| 4 | `analyze_limit_up_stocks` | stock_analyzer.py:100-200 | core/analyzer/stock/analyzer.py | P0 | ❌ |
| 5 | `_analyze_limit_up_reason` | stock_analyzer.py:200-300 | core/analyzer/stock/analyzer.py | P0 | ❌ |
| 6 | `_assess_risk_level` | stock_analyzer.py:300-400 | core/analyzer/stock/analyzer.py | P0 | ❌ |
| 7 | `_generate_insights` | stock_analyzer.py:400-500 | core/analyzer/stock/analyzer.py | P1 | ❌ |
| 8 | `_calculate_hot_score` | sector_analyzer.py:300-400 | core/analyzer/sector/analyzer.py | P0 | ❌ |

---

## 四、报告系统模块迁移清单

### 4.1 报告生成器

#### 4.1.1 Markdown报告生成

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/report_generator.py` |
| **源方法** | `generate_markdown_report` |
| **源代码行** | 第 50-200 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/reporter/generators/generator.py` |
| **目标方法** | `generate_daily_report` |
| **优先级** | P1 (次高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def generate_markdown_report(self, analysis_data: Dict) -> str:
    """生成Markdown格式报告"""
    report_lines = []
    
    report_lines.append("# 📊 A股每日行情分析报告\n")
    report_lines.append(f"**日期**: {analysis_data.get('date', '')}\n")
    report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    report_lines.append("\n---\n")
    
    report_lines.append("## 一、市场概况\n")
    report_lines.append(self._generate_market_summary(analysis_data.get('market', {})))
    
    report_lines.append("## 二、热门板块\n")
    report_lines.append(self._generate_hot_sectors_section(analysis_data.get('hot_sectors', [])))
    
    report_lines.append("## 三、涨停分析\n")
    report_lines.append(self._generate_limit_up_section(analysis_data.get('limit_up', [])))
    
    report_lines.append("## 四、操作建议\n")
    report_lines.append(self._generate_investment_advice(analysis_data))
    
    report_lines.append("\n---\n")
    report_lines.append("*本报告由股票分析专业版自动生成，仅供参考，不构成投资建议。*\n")
    
    return "".join(report_lines)
```

**迁移要点**:
- [ ] 适配新模板系统
- [ ] 添加报告样式定制
- [ ] 支持多种输出格式

---

#### 4.1.2 市场概况生成

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/report_generator.py` |
| **源方法** | `generate_market_summary` |
| **源代码行** | 第 200-300 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/reporter/generators/generator.py` |
| **目标方法** | `_generate_market_summary` |
| **优先级** | P1 (次高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _generate_market_summary(self, market_data: Dict) -> str:
    """生成市场概况部分"""
    lines = []
    
    lines.append("\n### 1.1 指数表现\n")
    lines.append("| 指数 | 收盘价 | 涨跌幅 | 成交额 |\n")
    lines.append("|------|--------|--------|--------|\n")
    
    for index_name, data in market_data.items():
        lines.append(f"| {index_name} | {data.get('close', 0):.2f} | {data.get('change_pct', 0):.2f}% | {data.get('volume', 0):.2f}亿 |\n")
    
    lines.append("\n### 1.2 资金流向\n")
    lines.append(f"- 主力净流入: {market_data.get('main_flow', 0):.2f}亿\n")
    lines.append(f"- 超大单净流入: {market_data.get('super_flow', 0):.2f}亿\n")
    lines.append(f"- 散户净流入: {market_data.get('retail_flow', 0):.2f}亿\n")
    
    return "".join(lines)
```

---

#### 4.1.3 投资建议生成

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/report_generator.py` |
| **源方法** | `generate_investment_advice` |
| **源代码行** | 第 300-400 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/reporter/generators/generator.py` |
| **目标方法** | `_generate_investment_advice` |
| **优先级** | P1 (次高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def _generate_investment_advice(self, analysis_data: Dict) -> str:
    """生成投资建议"""
    lines = []
    
    hot_sectors = analysis_data.get('hot_sectors', [])
    limit_up = analysis_data.get('limit_up', [])
    
    lines.append("\n### 4.1 市场研判\n")
    if hot_sectors:
        top_sector = hot_sectors[0]
        if top_sector.get('涨跌幅', 0) > 2:
            lines.append("- 市场情绪偏暖，热点板块活跃\n")
        elif top_sector.get('涨跌幅', 0) < -2:
            lines.append("- 市场情绪谨慎，注意风险控制\n")
        else:
            lines.append("- 市场震荡整理，观望为主\n")
    
    lines.append("\n### 4.2 关注方向\n")
    if hot_sectors:
        for sector in hot_sectors[:3]:
            lines.append(f"- {sector.get('板块名称', '')}: {sector.get('核心逻辑', '')}\n")
    
    lines.append("\n### 4.3 风险提示\n")
    lines.append("- 本报告仅供参考，不构成投资建议\n")
    lines.append("- 股市有风险，投资需谨慎\n")
    
    return "".join(lines)
```

---

### 4.2 通知推送

#### 4.2.1 飞书推送

| 属性 | 内容 |
|------|------|
| **源文件** | `skills/a-stock-analyzer/report_generator.py` |
| **源方法** | `send_feishu_message` |
| **源代码行** | 第 400-500 行 |
| **目标文件** | `skills/stock-analyzer-pro/core/reporter/notifier/notifier.py` |
| **目标方法** | `send_feishu_message` |
| **优先级** | P1 (次高) |
| **状态** | ❌ 待迁移 |

**关键代码块**:

```python
def send_feishu_message(self, webhook_url: str, content: str, title: str = "A股行情分析") -> bool:
    """发送飞书消息"""
    try:
        import requests
        
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": title
                    },
                    "template": "blue"
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": content
                    }
                ]
            }
        }
        
        response = requests.post(webhook_url, json=payload, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('StatusCode') == 0:
                logger.info("飞书消息发送成功")
                return True
        
        logger.error(f"飞书消息发送失败: {response.text}")
        return False
        
    except Exception as e:
        logger.error(f"飞书消息发送异常: {e}")
        return False
```

**迁移要点**:
- [ ] 集成到FeishuNotifier类
- [ ] 添加重试机制
- [ ] 支持消息模板

---

### 4.3 报告系统迁移汇总

| 序号 | 方法名 | 源文件 | 目标文件 | 优先级 | 状态 |
|------|--------|--------|----------|--------|------|
| 1 | `generate_markdown_report` | report_generator.py:50-200 | core/reporter/generators/generator.py | P1 | ❌ |
| 2 | `generate_market_summary` | report_generator.py:200-300 | core/reporter/generators/generator.py | P1 | ❌ |
| 3 | `generate_investment_advice` | report_generator.py:300-400 | core/reporter/generators/generator.py | P1 | ❌ |
| 4 | `send_feishu_message` | report_generator.py:400-500 | core/reporter/notifier/notifier.py | P1 | ❌ |

---

## 五、验收测试方案

### 5.1 单元测试清单

#### 5.1.1 数据采集测试

| 测试项 | 测试方法 | 预期结果 | 状态 |
|--------|----------|----------|------|
| 东方财富API市场数据 | 调用`_collect_market_from_eastmoney_api` | 返回上证、深证、创业板数据 | ❌ |
| 新浪API市场数据 | 调用`_collect_market_from_sina` | 返回指数数据字典 | ❌ |
| 东方财富API板块数据 | 调用`_collect_sector_from_eastmoney_api` | 返回板块DataFrame | ❌ |
| 板块数据标准化 | 调用`_standardize_sector_columns` | 列名统一 | ❌ |
| 涨停个股采集 | 调用`collect_limit_up_stocks` | 返回涨停股DataFrame | ❌ |
| 涨停数据标准化 | 调用`_standardize_limit_up_data` | 数据格式正确 | ❌ |
| 数据源切换 | 模拟主数据源失败 | 自动切换备用源 | ❌ |
| 缓存机制 | 连续调用同一方法 | 第二次使用缓存 | ❌ |

**测试代码模板**:

```python
import pytest
from core.data_engine import DataEngine

class TestDataCollection:
    
    def test_eastmoney_market_data(self):
        """测试东方财富API市场数据采集"""
        engine = DataEngine()
        result = engine._collect_market_from_eastmoney_api()
        
        assert result is not None
        assert 'sh_close' in result
        assert 'sz_close' in result
        assert 'cyb_close' in result
    
    def test_limit_up_collection(self):
        """测试涨停个股采集"""
        engine = DataEngine()
        result = engine.collect_limit_up_stocks()
        
        assert not result.empty
        assert '代码' in result.columns
        assert '名称' in result.columns
        assert '涨跌幅' in result.columns
```

---

#### 5.1.2 分析引擎测试

| 测试项 | 测试方法 | 预期结果 | 状态 |
|--------|----------|----------|------|
| 热门板块识别 | 调用`find_hot_sectors` | 返回Top5板块列表 | ❌ |
| 板块评分算法 | 检查评分计算 | 评分在0-100之间 | ❌ |
| 板块逻辑生成 | 调用`_generate_sector_logic` | 返回逻辑描述字符串 | ❌ |
| 联动板块分析 | 调用`_find_linked_sectors` | 返回关联板块列表 | ❌ |
| 涨停原因分析 | 调用`_analyze_limit_up_reason` | 返回原因字符串 | ❌ |
| 风险等级评估 | 调用`_assess_risk_level` | 返回高中低风险 | ❌ |

**测试代码模板**:

```python
import pytest
import pandas as pd
from core.analyzer.sector import SectorAnalyzer

class TestSectorAnalyzer:
    
    def test_find_hot_sectors(self):
        """测试热门板块识别"""
        analyzer = SectorAnalyzer()
        
        test_data = pd.DataFrame({
            '板块名称': ['半导体', '新能源', '医药'],
            '涨跌幅': [3.5, 2.1, -1.2],
            '资金净流入': [5e8, 3e8, -1e8],
            '换手率': [8.5, 6.2, 4.1],
            '成交额': [50e8, 30e8, 15e8]
        })
        
        result = analyzer.find_hot_sectors(test_data, top_n=3)
        
        assert len(result) == 3
        assert result[0]['板块名称'] == '半导体'
        assert result[0]['综合评分'] > 0
```

---

#### 5.1.3 报告系统测试

| 测试项 | 测试方法 | 预期结果 | 状态 |
|--------|----------|----------|------|
| Markdown报告生成 | 调用`generate_daily_report` | 返回完整Markdown文本 | ❌ |
| 报告格式验证 | 检查报告结构 | 包含所有章节 | ❌ |
| 飞书推送 | 调用`send_feishu_message` | 返回True | ❌ |
| 推送失败重试 | 模拟网络错误 | 自动重试3次 | ❌ |

---

### 5.2 集成测试清单

#### 5.2.1 完整流程测试

| 测试场景 | 测试步骤 | 验证点 | 状态 |
|----------|----------|--------|------|
| 日报生成流程 | 1.采集数据→2.分析→3.生成报告→4.推送 | 全流程无错误 | ❌ |
| 数据源故障切换 | 1.禁用主数据源→2.运行采集 | 自动切换备用源 | ❌ |
| 大数据量处理 | 1.采集全市场数据→2.分析处理 | 内存不溢出 | ❌ |
| 并发采集 | 1.同时采集多个数据源 | 数据正确合并 | ❌ |

**集成测试脚本**:

```python
def test_full_workflow():
    """测试完整工作流程"""
    from core.data_engine import DataEngine
    from core.analyzer import AnalyzerEngine
    from core.reporter import ReportSystem
    
    data_engine = DataEngine()
    analyzer = AnalyzerEngine()
    reporter = ReportSystem()
    
    market_data = data_engine.collect_market_data()
    assert market_data is not None
    
    sector_data = data_engine.collect_sector_data()
    assert not sector_data.empty
    
    limit_up_data = data_engine.collect_limit_up_stocks()
    
    hot_sectors = analyzer.find_hot_sectors(sector_data)
    assert len(hot_sectors) > 0
    
    analysis_result = {
        'date': '2026-03-18',
        'market': market_data,
        'hot_sectors': hot_sectors,
        'limit_up': limit_up_data.to_dict('records') if not limit_up_data.empty else []
    }
    
    report = reporter.generate(analysis_result)
    assert len(report) > 100
    
    print("✅ 完整流程测试通过")
```

---

### 5.3 性能测试清单

| 测试项 | 目标值 | 测试方法 | 状态 |
|--------|--------|----------|------|
| 市场数据采集时间 | <10秒 | 计时测量 | ❌ |
| 板块数据采集时间 | <15秒 | 计时测量 | ❌ |
| 涨停个股采集时间 | <30秒 | 计时测量 | ❌ |
| 分析处理时间 | <30秒 | 计时测量 | ❌ |
| 报告生成时间 | <5秒 | 计时测量 | ❌ |
| 内存使用峰值 | <500MB | 内存监控 | ❌ |
| CPU使用峰值 | <80% | CPU监控 | ❌ |

---

### 5.4 验收标准

#### 5.4.1 功能验收标准

| 验收项 | 标准 | 验证方法 | 状态 |
|--------|------|----------|------|
| 数据采集完整性 | 所有方法返回有效数据 | 单元测试 | ❌ |
| 数据源切换 | 自动切换成功率>95% | 故障注入测试 | ❌ |
| 分析准确性 | 与a-stock-analyzer结果一致 | 对比测试 | ❌ |
| 报告生成 | 格式正确，内容完整 | 人工审核 | ❌ |
| 飞书推送 | 成功率>95% | 日志分析 | ❌ |

#### 5.4.2 质量验收标准

| 验收项 | 标准 | 验证方法 | 状态 |
|--------|------|----------|------|
| 代码覆盖率 | >80% | pytest-cov | ❌ |
| 代码规范 | 无Pylint警告 | pylint检查 | ❌ |
| 类型检查 | 无mypy错误 | mypy检查 | ❌ |
| 文档完整性 | 所有公开方法有文档 | 人工审核 | ❌ |

---

## 六、迁移执行计划

### 6.1 执行顺序

#### 第一阶段：数据采集迁移 (Day 1-2)

| 时间 | 任务 | 负责人 | 状态 |
|------|------|--------|------|
| Day 1 上午 | 东方财富API市场数据采集 | - | ❌ |
| Day 1 下午 | 东方财富API板块数据采集 | - | ❌ |
| Day 2 上午 | 涨停个股采集功能 | - | ❌ |
| Day 2 下午 | 新浪API + 资金流向采集 | - | ❌ |

#### 第二阶段：分析引擎迁移 (Day 3-4)

| 时间 | 任务 | 负责人 | 状态 |
|------|------|--------|------|
| Day 3 上午 | 热门板块评分算法 | - | ❌ |
| Day 3 下午 | 涨停原因分析功能 | - | ❌ |
| Day 4 上午 | 风险评估增强 | - | ❌ |

#### 第三阶段：报告系统迁移 (Day 5)

| 时间 | 任务 | 负责人 | 状态 |
|------|------|--------|------|
| Day 5 上午 | Markdown报告生成 | - | ❌ |
| Day 5 下午 | 飞书推送完善 | - | ❌ |

#### 第四阶段：集成测试 (Day 6)

| 时间 | 任务 | 负责人 | 状态 |
|------|------|--------|------|
| Day 6 上午 | 完整流程测试 | - | ❌ |
| Day 6 下午 | 性能测试 + 修复 | - | ❌ |

---

### 6.2 回滚方案

```bash
# 备份当前版本
cp -r skills/stock-analyzer-pro skills/stock-analyzer-pro-backup-$(date +%Y%m%d)

# 回滚到备份版本
rm -rf skills/stock-analyzer-pro
mv skills/stock-analyzer-pro-backup-YYYYMMDD skills/stock-analyzer-pro
```

---

## 七、核心发现与问题解决方案

### 7.1 已发现问题

| 问题编号 | 问题描述 | 发现日期 | 严重程度 | 解决方案 | 状态 |
|----------|----------|----------|----------|----------|------|
| ISS-001 | f-string嵌套引号语法错误 | 2026-03-18 | 高 | 分离变量赋值 | ✅ 已解决 |
| ISS-002 | RiskLevel未导出 | 2026-03-18 | 中 | 更新__init__.py | ✅ 已解决 |
| ISS-003 | TemplateSection未导出 | 2026-03-18 | 中 | 更新__init__.py | ✅ 已解决 |

### 7.2 潜在风险

| 风险编号 | 风险描述 | 概率 | 影响 | 缓解措施 |
|----------|----------|------|------|----------|
| RSK-001 | API接口变更 | 中 | 高 | 多数据源备份 |
| RSK-002 | 数据格式不一致 | 高 | 中 | 标准化处理函数 |
| RSK-003 | 性能瓶颈 | 中 | 中 | 并行采集优化 |
| RSK-004 | 内存泄漏 | 低 | 中 | 定期重启机制 |

### 7.3 最佳实践

#### 7.3.1 代码迁移规范

1. **保留原始注释**: 迁移代码时保留原有注释，便于追溯
2. **添加迁移标记**: 使用注释标记迁移来源
   ```python
   # MIGRATED FROM: a-stock-analyzer/data_collector.py:200-280
   ```
3. **适配新架构**: 迁移后适配新项目的类结构和命名规范
4. **补充单元测试**: 每个迁移方法必须有对应测试用例

#### 7.3.2 数据处理规范

1. **统一数据格式**: 使用标准化函数统一列名和数据类型
2. **异常处理**: 所有数据采集方法必须有try-except包裹
3. **日志记录**: 关键操作添加日志记录
4. **数据验证**: 返回数据前进行有效性检查

---

## 八、迁移完成确认

### 8.1 完成条件

- [ ] 所有24个迁移项目完成
- [ ] 所有单元测试通过
- [ ] 集成测试通过
- [ ] 性能测试达标
- [ ] 文档更新完成
- [ ] 代码审查通过

### 8.2 签署确认

| 角色 | 姓名 | 签署日期 | 签署状态 |
|------|------|----------|----------|
| 开发人员 | - | - | ❌ 待签署 |
| 测试人员 | - | - | ❌ 待签署 |
| 项目负责人 | - | - | ❌ 待签署 |

---

**文档版本**: v2.0  
**最后更新**: 2026-03-18  
**维护者**: Clawdbot助手
