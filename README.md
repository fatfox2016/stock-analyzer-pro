# 股票分析专业版 (Stock Analyzer Pro)

专业的A股市场分析系统，支持多数据源采集、智能分析、报告生成和通知推送。

## 功能特性

### 数据采集模块
- **多数据源支持**: 问财(首选)、东方财富、新浪、Akshare
- **自动降级机制**: 主数据源故障时自动切换备用源
- **熔断保护**: 连续失败自动触发熔断
- **数据缓存**: 内存+文件双层缓存架构

### 分析引擎模块
- **板块分析**: 热门板块识别、评分算法、联动分析
- **个股分析**: 涨停原因分析、风险评估、操作建议
- **风险分析**: 8维度风险评估模型

### 报告生成模块
- **多格式输出**: Markdown、HTML、JSON
- **报告模板**: 每日报告、盘中快报、专题分析
- **自动推送**: 飞书、邮件、Webhook多渠道推送

### 任务调度模块
- **Cron表达式**: 支持标准Cron定时
- **任务依赖**: 支持任务间依赖关系
- **失败重试**: 自动重试机制
- **状态监控**: 实时任务状态追踪

### 数据存储模块
- **SQLite数据库**: 轻量级数据持久化
- **历史查询**: 支持趋势分析查询
- **推送频率控制**: 防止过度推送

### 数据缓冲模块
- **优先级队列**: 5级优先级排序
- **过期清理**: 自动清理过期数据
- **完整性校验**: MD5校验和验证
- **持久化**: 防止数据丢失

## 目录结构

```
stock-analyzer-pro/
├── config/                 # 配置文件
│   └── settings.py        # 系统配置
├── core/                   # 核心模块
│   ├── analyzer/          # 分析引擎
│   │   ├── sector/        # 板块分析
│   │   ├── stock/         # 个股分析
│   │   ├── capital/       # 资金分析
│   │   └── risk/          # 风险分析
│   ├── data_engine/       # 数据采集
│   │   ├── wencai.py      # 问财数据源
│   │   └── source_manager.py  # 数据源管理
│   ├── reporter/          # 报告系统
│   │   ├── generators/    # 报告生成器
│   │   ├── notifier/      # 通知推送
│   │   └── templates/     # 报告模板
│   ├── storage/           # 数据存储
│   ├── scheduler/         # 任务调度
│   └── buffer/            # 数据缓冲
├── docs/                   # 文档
│   ├── DEVELOPMENT_ROADMAP.md
│   └── MIGRATION_CHECKLIST.md
├── tests/                  # 测试文件
└── main.py                # 主入口
```

## 快速开始

```python
from core.data_engine import DataCollector
from core.analyzer.sector import SectorAnalyzer
from core.reporter import ReportSystem

# 数据采集
collector = DataCollector()
market_data = collector.collect_market_data()
sector_data = collector.collect_sector_data()

# 板块分析
analyzer = SectorAnalyzer()
hot_sectors = analyzer.find_hot_sectors(sector_data, top_n=5)

# 生成报告
reporter = ReportSystem()
report = reporter.generate({
    'date': '2026-03-18',
    'market': market_data,
    'hot_sectors': hot_sectors
})
```

## 配置说明

编辑 `config/settings.py` 配置数据源和推送渠道：

```python
DATA_SOURCES = {
    "wencai": {"enabled": True, "priority": 0},
    "eastmoney_api": {"enabled": True, "priority": 1},
    "akshare": {"enabled": True, "priority": 2}
}

REPORT_CONFIG = {
    "push_channels": ["feishu"],
    "feishu_chat_id": "your_chat_id"
}
```

## 依赖安装

```bash
pip install requests pandas akshare
```

## 版本信息

- **版本**: v2.0
- **更新日期**: 2026-03-18
- **作者**: Clawdbot助手

## 许可证

MIT License
