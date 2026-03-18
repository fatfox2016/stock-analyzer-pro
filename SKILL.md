---
name: 股票分析专业版
description: 整合重构的A股分析系统 - 统一数据采集、智能分析、多频次报告生成
metadata: {"clawdbot":{"emoji":"📊","requires":{"python":["requests","pandas","numpy","akshare","tushare","beautifulsoup4"]},"install":[{"id":"pip","kind":"pip","packages":["requests","pandas","numpy","akshare","tushare","beautifulsoup4","sqlalchemy"]}]}}
---

# 股票分析专业版 Skill

整合重构的A股分析系统，统一了原有4个股票相关skill的功能，提供完整的数据采集、分析、报告生成能力。

## 🎯 整合目标

1. **统一数据采集** - 整合东方财富、同花顺、akshare、tushare等多数据源
2. **消除功能重复** - 合并板块分析、个股分析、资金流向等重复功能
3. **优化数据存储** - 标准化SQLite数据库 + 文件缓存
4. **统一报告系统** - 标准化报告格式和推送
5. **智能任务调度** - 优化定时任务配置

## 📋 功能模块

### 1. 统一数据采集引擎
- **多数据源支持**: 东方财富API/网站、同花顺、akshare、tushare、新浪财经
- **智能切换**: 主数据源失败时自动切换到备用源
- **数据缓存**: 内存缓存 + 磁盘缓存，减少API调用
- **增量采集**: 仅采集变化数据，提高效率

### 2. 智能分析引擎
- **市场概览分析**: 指数行情、涨跌家数、市场热度
- **板块轮动分析**: 行业板块、概念板块、资金流向
- **个股深度分析**: 基本面、技术面、资金面、消息面
- **资金流向分析**: 主力资金、散户资金、大单动向
- **热点识别**: 30分钟热点、盘中热点、持续热点
- **风险分析**: 8维风险评估、预警系统
- **投资组合管理**: 自选股管理、盈亏计算、仓位建议

### 3. 统一报告系统
- **实时快报**: 30分钟资金热点快报
- **盘中报告**: 11:30和14:30深度盘中分析
- **每日总结**: 16:00完整市场总结
- **预警通知**: 实时异动预警
- **自定义报告**: 按需生成特定分析报告

### 4. 任务调度中心
- **智能调度**: 根据交易时间自动调整任务
- **任务依赖**: 确保数据采集完成后再分析
- **错误重试**: 自动重试失败任务
- **性能监控**: 监控任务执行时间和资源使用

## 🏗️ 系统架构

```
stock-analyzer-pro/
├── core/                    # 核心模块
│   ├── data_engine/        # 数据采集引擎
│   │   ├── collectors/     # 数据采集器
│   │   ├── cache/         # 缓存管理
│   │   └── sources/       # 数据源管理
│   ├── analyzer/          # 分析引擎
│   │   ├── market/        # 市场分析
│   │   ├── sector/        # 板块分析
│   │   ├── stock/         # 个股分析
│   │   ├── capital/       # 资金分析
│   │   └── risk/          # 风险分析
│   ├── reporter/          # 报告系统
│   │   ├── templates/     # 报告模板
│   │   ├── generators/    # 报告生成器
│   │   └── notifier/      # 通知推送
│   └── scheduler/         # 任务调度
│       ├── tasks/         # 任务定义
│       ├── executor/      # 任务执行
│       └── monitor/       # 任务监控
├── data/                   # 数据存储
│   ├── database/          # SQLite数据库
│   ├── cache/             # 文件缓存
│   └── reports/           # 报告文件
├── config/                # 配置文件
│   ├── settings.py       # 系统配置
│   ├── sources.yaml      # 数据源配置
│   └── tasks.yaml        # 任务配置
└── scripts/              # 脚本工具
    ├── install.py       # 安装脚本
    ├── migrate.py       # 数据迁移
    └── test.py          # 测试脚本
```

## 📊 数据源整合

### 主要数据源
1. **东方财富API** - 实时行情、资金流向、龙虎榜
2. **东方财富网站** - 板块数据、新闻资讯、财务数据
3. **同花顺网站** - 自选股行情、技术分析
4. **akshare库** - 多种数据接口
5. **tushare库** - 专业金融数据（需token）

### 备用数据源
1. **新浪财经** - 行情数据、新闻
2. **腾讯财经** - 市场数据
3. **网易财经** - 历史数据

### 数据源优先级
```
实时行情: 东方财富API > 同花顺 > akshare
资金流向: 东方财富API > 东方财富网站
板块数据: 东方财富网站 > akshare
财务数据: tushare > 东方财富网站
新闻资讯: 东方财富网站 > 新浪财经
```

## ⚙️ 安装配置

### 1. 安装依赖
```bash
pip install requests pandas numpy akshare tushare beautifulsoup4 sqlalchemy
```

### 2. 初始化系统
```bash
python scripts/install.py
```

### 3. 配置数据源（可选）
编辑 `config/sources.yaml` 配置数据源参数。

### 4. 配置任务调度
编辑 `config/tasks.yaml` 配置定时任务。

## 🚀 快速开始

### 1. 运行完整分析流程
```bash
python main.py --mode full
```

### 2. 分模块执行
```bash
# 数据采集
python main.py --mode collect

# 数据分析
python main.py --mode analyze

# 报告生成
python main.py --mode report

# 特定报告
python main.py --mode 30min    # 30分钟快报
python main.py --mode midday   # 盘中报告
python main.py --mode daily    # 每日总结
```

### 3. 自定义分析
```bash
# 分析特定股票
python main.py --stock 600000 --mode analyze

# 分析特定板块
python main.py --sector 银行 --mode analyze

# 自定义时间范围
python main.py --start 20260318-0930 --end 20260318-1500
```

## 📅 定时任务配置

### 默认任务配置
```yaml
tasks:
  # 30分钟资金热点监控
  monitor_30min:
    schedule: "0,30 10,13,14 * * 1-5"
    command: "python main.py --mode 30min"
    enabled: true
    
  # 盘中报告
  report_midday:
    schedule: "30 11,14 * * 1-5"
    command: "python main.py --mode midday"
    enabled: true
    
  # 每日总结
  report_daily:
    schedule: "0 16 * * 1-5"
    command: "python main.py --mode daily"
    enabled: true
    
  # 数据维护
  maintenance:
    schedule: "0 2 * * *"
    command: "python scripts/maintenance.py"
    enabled: true
```

### 自动安装定时任务
```bash
python scripts/setup_cron.py
```

## 📈 报告示例

### 30分钟资金热点快报
```
📊 30分钟资金热点快报
⏰ 时间: 2026-03-18 10:30-11:00
📈 市场状态: 资金小幅净流入 (+2.3亿元)

🔥 热点板块:
1. 【人工智能】 +1.8亿 (占比28%)
2. 【半导体】 +1.2亿 (占比19%)
3. 【新能源汽车】 +0.9亿 (占比14%)

📈 龙头股表现:
• 中科曙光 +0.8亿 (人工智能)
• 北方华创 +0.5亿 (半导体)
• 比亚迪 +0.4亿 (新能源汽车)

💰 资金分布:
• 主力资金: +1.5亿 (65%)
• 超大单: +0.8亿 (35%)
• 大单: +0.4亿 (17%)
• 散户: +0.6亿 (26%)

💡 操作建议:
• 关注人工智能板块持续性
• 注意半导体板块轮动机会
• 控制仓位，避免追高
```

### 盘中深度报告
```
📊 盘中深度分析报告
⏰ 时间: 2026-03-18 11:30
📈 市场概况:
• 上证指数: +0.8% (资金净流入+15.2亿)
• 深证成指: +1.2% (资金净流入+12.8亿)
• 创业板指: +1.5% (资金净流入+8.3亿)

🔍 板块轮动分析:
【人工智能】持续强势，资金流入加速
【半导体】技术突破，关注补涨机会
【医药】资金流出，注意回调风险

🎯 投资建议:
1. 重点关注人工智能龙头
2. 半导体板块可逢低布局
3. 医药板块暂时观望
4. 控制整体仓位在70%以下
```

## 🔧 高级功能

### 1. 智能数据源切换
- 实时监控数据源可用性
- 自动故障转移
- 负载均衡

### 2. 增量数据采集
- 仅采集变化数据
- 减少API调用次数
- 提高采集效率

### 3. 数据质量监控
- 数据完整性检查
- 数据一致性验证
- 异常数据检测

### 4. 性能优化
- 并行数据采集
- 内存缓存优化
- 数据库索引优化

## 📚 数据存储

### 数据库设计
```sql
-- 市场数据表
CREATE TABLE market_data (
    id INTEGER PRIMARY KEY,
    date DATE NOT NULL,
    index_code VARCHAR(10),
    index_name VARCHAR(50),
    close_price DECIMAL(10,2),
    change_percent DECIMAL(5,2),
    volume BIGINT,
    amount BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 板块数据表
CREATE TABLE sector_data (
    id INTEGER PRIMARY KEY,
    date DATE NOT NULL,
    sector_code VARCHAR(20),
    sector_name VARCHAR(100),
    change_percent DECIMAL(5,2),
    capital_inflow BIGINT,
    capital_outflow BIGINT,
    capital_net BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 个股数据表
CREATE TABLE stock_data (
    id INTEGER PRIMARY KEY,
    date DATE NOT NULL,
    stock_code VARCHAR(10),
    stock_name VARCHAR(50),
    close_price DECIMAL(10,2),
    change_percent DECIMAL(5,2),
    volume BIGINT,
    amount BIGINT,
    pe_ratio DECIMAL(10,2),
    pb_ratio DECIMAL(10,2),
    capital_main_net BIGINT,
    capital_super_net BIGINT,
    capital_retail_net BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 资金流向表
CREATE TABLE capital_flow (
    id INTEGER PRIMARY KEY,
    date DATE NOT NULL,
    time TIME NOT NULL,
    market_type VARCHAR(20),
    capital_total BIGINT,
    capital_main BIGINT,
    capital_super BIGINT,
    capital_large BIGINT,
    capital_medium BIGINT,
    capital_small BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 文件缓存结构
```
~/clawd-data/stock-analyzer-pro/
├── cache/
│   ├── market/        # 市场数据缓存
│   ├── sector/        # 板块数据缓存
│   ├── stock/         # 个股数据缓存
│   └── news/          # 新闻数据缓存
├── reports/
│   ├── 30min/         # 30分钟快报
│   ├── midday/        # 盘中报告
│   ├── daily/         # 每日总结
│   └── alerts/        # 预警通知
└── logs/              # 系统日志
    ├── collector/     # 数据采集日志
    ├── analyzer/      # 分析日志
    └── reporter/      # 报告日志
```

## 🛡️ 错误处理与监控

### 错误处理策略
1. **数据采集错误**: 自动重试3次，切换数据源
2. **分析错误**: 记录错误，跳过当前分析，继续后续任务
3. **报告错误**: 生成错误报告，通知管理员
4. **系统错误**: 自动重启，恢复现场

### 监控指标
- 数据采集成功率
- 分析任务执行时间
- 报告生成质量
- 系统资源使用率
- API调用频率

## 🔄 迁移指南

### 从原有skill迁移
1. **数据迁移**: 使用 `scripts/migrate.py` 迁移历史数据
2. **配置迁移**: 自动迁移定时任务配置
3. **功能验证**: 运行测试脚本验证功能完整性

### 迁移步骤
```bash
# 1. 备份原有数据
python scripts/backup.py --source old_skills

# 2. 安装新系统
python scripts/install.py

# 3. 迁移数据
python scripts/migrate.py --source a-stock-analyzer
python scripts/migrate.py --source eastmoney-30min-fundflow
python scripts/migrate.py --source eastmoney-analyzer
python scripts/migrate.py --source stock-watcher

# 4. 验证迁移
python scripts/test.py --mode all

# 5. 切换定时任务
python scripts/setup_cron.py --replace
```

## 📝 更新日志

### v1.0.0 (计划中)
- 整合原有4个股票相关skill
- 实现统一数据采集引擎
- 实现智能分析引擎
- 实现统一报告系统
- 实现任务调度中心

## ⚠️ 注意事项

1. **数据延迟**: 不同数据源有不同延迟，实时数据仅供参考
2. **API限制**: 遵守各数据源的调用频率限制
3. **投资风险**: 分析结果仅供参考，不构成投资建议
4. **系统资源**: 建议在交易时间外进行数据维护
5. **备份策略**: 定期备份数据库和重要数据

---

*本skill整合了原有a-stock-analyzer、eastmoney-30min-fundflow、eastmoney-analyzer、stock-watcher的功能，提供统一的A股分析解决方案。*