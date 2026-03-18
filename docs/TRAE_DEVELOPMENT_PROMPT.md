# Trae 开发任务提示词

## 项目背景

你正在开发 **股票分析专业版 (stock-analyzer-pro)** 的核心模块。这是一个A股市场分析系统，整合了数据采集、智能分析、报告生成和推送功能。

## 项目路径

```
C:\Users\Administrator\clawd\skills\stock-analyzer-pro\
```

## 现有架构

```
stock-analyzer-pro/
├── core/
│   ├── analyzer/              # 分析引擎
│   │   ├── market/           # ✅ 市场分析器（已完成）
│   │   ├── sector/           # ✅ 板块分析器（已完成）
│   │   ├── stock/            # ✅ 个股分析器（已完成）
│   │   ├── capital/          # ⏳ 资金分析器（待开发）
│   │   └── risk/             # ⏳ 风险分析器（待开发）
│   ├── reporter/             # 报告系统
│   │   ├── templates/        # ⏳ 报告模板（待开发）
│   │   ├── generators/       # ⏳ 报告生成器（待开发）
│   │   └── notifier/         # ⏳ 通知推送（待开发）
│   └── data_engine/          # 数据采集引擎（已有基础）
├── config/
│   └── settings.py           # 配置文件
└── main.py                   # 主入口
```

---

## 任务清单

### 1.4 资金分析模块 (优先级: 高) ⏳ 下一步

**路径**: `core/analyzer/capital/`

**文件结构**:
```
core/analyzer/capital/
├── __init__.py
└── analyzer.py
```

**功能需求**:

1. **资金流向分析**
   - 主力资金净流入/流出
   - 超大单、大单、中单、小单分类统计
   - 资金流向趋势（连续流入/流出天数）

2. **板块资金分析**
   - 板块资金净流入排名
   - 板块资金占比分析
   - 板块资金轮动识别

3. **个股资金分析**
   - 个股主力资金动向
   - 资金流入/流出强度评分
   - 异动资金识别

4. **30分钟资金热点**
   - 30分钟级别资金流向
   - 热点板块资金追踪
   - 资金异动预警

**输入数据格式** (来自数据采集引擎):
```python
capital_data = pd.DataFrame({
    '时间': ['10:00', '10:30', '11:00', ...],
    '市场类型': ['沪市', '深市', '创业板', ...],
    '总净流入': [-1234567, 2345678, ...],
    '主力净流入': [-987654, 1876543, ...],
    '超大单净流入': [-765432, 1543210, ...],
    '大单净流入': [-222222, 333333, ...],
    '中单净流入': [-111111, 222222, ...],
    '小单净流入': [-123456, 245678, ...]
})
```

**输出格式**:
```python
{
    "timestamp": "2026-03-18 10:30:00",
    "flow_summary": {
        "total_net": 123456789,
        "main_net": 98765432,
        "super_net": 76543210,
        "large_net": 22222222,
        "medium_net": 11111111,
        "small_net": 12345678,
        "direction": "流入",  # 或 "流出"
        "strength": "强"  # 强/中/弱
    },
    "sector_flow": [
        {"name": "人工智能", "net_inflow": 123456789, "ratio": 0.28},
        {"name": "半导体", "net_inflow": 98765432, "ratio": 0.22},
        ...
    ],
    "stock_flow_leaders": [
        {"code": "600519", "name": "贵州茅台", "net_inflow": 12345678},
        ...
    ],
    "30min_hotspots": [
        {"time": "10:00-10:30", "sector": "人工智能", "flow": 12345678},
        ...
    ],
    "alerts": [
        {"type": "资金异动", "message": "人工智能板块资金大幅流入", "level": "高"},
        ...
    ],
    "summary": "主力资金净流入9.88亿，人工智能板块资金流入居首"
}
```

**接口规范**:
```python
class CapitalAnalyzer:
    """资金分析器"""
    
    def __init__(self, top_n: int = 10):
        """初始化"""
        self.top_n = top_n
    
    def analyze(self, capital_data: pd.DataFrame) -> Dict[str, Any]:
        """
        分析资金数据
        
        Args:
            capital_data: 资金流向数据DataFrame
            
        Returns:
            分析结果字典
        """
        pass
    
    def analyze_30min_flow(self, capital_data: pd.DataFrame) -> Dict[str, Any]:
        """30分钟资金热点分析"""
        pass
    
    def detect_anomalies(self, capital_data: pd.DataFrame) -> List[Dict]:
        """检测资金异动"""
        pass
```

**参考现有代码风格**:
- 参考 `core/analyzer/market/analyzer.py` 的代码风格
- 使用相同的错误处理模式
- 使用相同的列名查找方法 `_find_column()`
- 使用相同的金额格式化方法 `_format_amount()`

---

### 1.5 风险分析模块 (优先级: 高) ⏳ 待开始

**路径**: `core/analyzer/risk/`

**文件结构**:
```
core/analyzer/risk/
├── __init__.py
└── analyzer.py
```

**功能需求**:

1. **8维风险评估** (借鉴GitHub stock-analysis技能)
   - 市场风险：大盘走势、市场情绪
   - 板块风险：板块轮动、热点持续性
   - 个股风险：涨跌幅、换手率、资金流向
   - 技术风险：技术指标、支撑压力位
   - 资金风险：主力资金动向、资金集中度
   - 消息风险：新闻公告、政策影响
   - 流动性风险：成交量、换手率
   - 情绪风险：涨跌停家数、市场热度

2. **风险评分系统**
   - 各维度0-100分评分
   - 综合风险评分
   - 风险等级划分（低/中/高/极高）

3. **风险预警**
   - 风险阈值触发
   - 风险趋势预警
   - 风险组合分析

**输出格式**:
```python
{
    "timestamp": "2026-03-18 10:30:00",
    "risk_scores": {
        "market_risk": {"score": 35, "level": "低", "description": "市场情绪稳定"},
        "sector_risk": {"score": 45, "level": "中", "description": "板块轮动较快"},
        "stock_risk": {"score": 60, "level": "中", "description": "个股分化明显"},
        "technical_risk": {"score": 40, "level": "中", "description": "技术面中性"},
        "capital_risk": {"score": 30, "level": "低", "description": "资金流入稳定"},
        "news_risk": {"score": 25, "level": "低", "description": "无重大消息"},
        "liquidity_risk": {"score": 20, "level": "低", "description": "流动性充足"},
        "sentiment_risk": {"score": 50, "level": "中", "description": "情绪偏乐观"}
    },
    "overall_risk": {
        "score": 38,
        "level": "中",
        "trend": "上升"  # 上升/下降/稳定
    },
    "alerts": [
        {"dimension": "板块风险", "message": "板块轮动加速，注意追高风险", "level": "中"},
        ...
    ],
    "recommendations": [
        "控制仓位在70%以下",
        "避免追高热点板块",
        "关注资金持续流入板块"
    ],
    "summary": "整体风险中等，建议谨慎操作"
}
```

**接口规范**:
```python
class RiskAnalyzer:
    """风险分析器"""
    
    def __init__(self):
        """初始化"""
        pass
    
    def analyze(self, market_data: pd.DataFrame, 
                sector_data: pd.DataFrame, 
                stock_data: pd.DataFrame,
                capital_data: pd.DataFrame) -> Dict[str, Any]:
        """
        8维风险分析
        
        Args:
            market_data: 市场数据
            sector_data: 板块数据
            stock_data: 个股数据
            capital_data: 资金数据
            
        Returns:
            风险分析结果
        """
        pass
    
    def calculate_risk_score(self, dimension: str, data: pd.DataFrame) -> Dict:
        """计算单维度风险评分"""
        pass
    
    def generate_risk_alerts(self, risk_scores: Dict) -> List[Dict]:
        """生成风险预警"""
        pass
```

---

### 2.1 报告模板模块 (优先级: 中) ⏳ 待开始

**路径**: `core/reporter/templates/`

**文件结构**:
```
core/reporter/templates/
├── __init__.py
├── base_template.py
├── template_30min.py
├── template_midday.py
└── template_daily.py
```

**功能需求**:

1. **基础模板类**
   - 模板渲染引擎
   - 数据格式化工具
   - 公共组件

2. **30分钟快报模板**
   - 简洁格式
   - 突出热点
   - 快速阅读

3. **盘中报告模板**
   - 中等详细度
   - 板块轮动分析
   - 操作建议

4. **每日总结模板**
   - 完整详细
   - 全市场分析
   - 明日展望

**模板示例** (30分钟快报):
```markdown
📊 30分钟资金热点快报
⏰ 时间: {time_range}
📈 市场状态: {market_status}

🔥 热点板块:
{#each hot_sectors}
{rank}. 【{name}】 {net_inflow_str} (占比{ratio}%)
{/each}

📈 龙头股表现:
{#each stock_leaders}
• {name} {net_inflow_str} ({sector})
{/each}

💰 资金分布:
• 主力资金: {main_flow_str} ({main_ratio}%)
• 超大单: {super_flow_str} ({super_ratio}%)
• 散户: {retail_flow_str} ({retail_ratio}%)

💡 操作建议:
{#each suggestions}
• {suggestion}
{/each}

⚠️ 风险提示: 本报告仅供参考，不构成投资建议
```

**接口规范**:
```python
class BaseTemplate:
    """基础模板类"""
    
    def __init__(self, template_str: str = None):
        """初始化"""
        self.template = template_str or self.default_template
    
    def render(self, data: Dict[str, Any]) -> str:
        """渲染模板"""
        pass
    
    def format_number(self, value: float) -> str:
        """格式化数字"""
        pass
    
    def format_percent(self, value: float) -> str:
        """格式化百分比"""
        pass

class Template30min(BaseTemplate):
    """30分钟快报模板"""
    
    default_template = """..."""
    
    def render(self, analysis_results: Dict) -> str:
        """渲染30分钟报告"""
        pass
```

---

### 2.2 报告生成器模块 (优先级: 中) ⏳ 待开始

**路径**: `core/reporter/generators/`

**文件结构**:
```
core/reporter/generators/
├── __init__.py
└── generator.py
```

**功能需求**:

1. **报告生成器**
   - 整合各分析模块结果
   - 应用对应模板
   - 生成最终报告

2. **报告类型**
   - 30分钟快报
   - 盘中报告
   - 每日总结
   - 自定义报告

3. **报告输出**
   - Markdown格式
   - 文件保存
   - 控制台输出

**接口规范**:
```python
class ReportGenerator:
    """报告生成器"""
    
    def __init__(self):
        """初始化"""
        from core.reporter.templates import Template30min, TemplateMidday, TemplateDaily
        self.templates = {
            '30min': Template30min(),
            'midday': TemplateMidday(),
            'daily': TemplateDaily()
        }
    
    def generate_30min_report(self, analysis_results: Dict, date: str = None) -> str:
        """生成30分钟快报"""
        pass
    
    def generate_midday_report(self, analysis_results: Dict, date: str = None) -> str:
        """生成盘中报告"""
        pass
    
    def generate_daily_report(self, analysis_results: Dict, date: str = None) -> str:
        """生成每日总结"""
        pass
    
    def generate_summary_report(self, analysis_results: Dict, date: str = None) -> str:
        """生成摘要报告"""
        pass
    
    def save_report(self, report: str, filepath: str) -> bool:
        """保存报告到文件"""
        pass
```

---

### 2.3 通知推送模块 (优先级: 中) ⏳ 待开始

**路径**: `core/reporter/notifier/`

**文件结构**:
```
core/reporter/notifier/
├── __init__.py
├── base_notifier.py
├── feishu_notifier.py
└── telegram_notifier.py
```

**功能需求**:

1. **基础通知类**
   - 通知接口定义
   - 错误处理
   - 重试机制

2. **飞书通知**
   - 飞书机器人推送
   - 富文本消息
   - @提醒功能

3. **Telegram通知**
   - Telegram Bot推送
   - Markdown格式
   - 分段发送

**配置信息** (来自settings.py):
```python
REPORT_CONFIG = {
    "push_channels": ["feishu"],
    "feishu_chat_id": "oc_c4b2b0445bac7845c2a410f105734f04",
    ...
}
```

**接口规范**:
```python
class BaseNotifier:
    """基础通知类"""
    
    def __init__(self, config: Dict):
        """初始化"""
        self.config = config
    
    def send(self, message: str, **kwargs) -> bool:
        """发送消息"""
        pass
    
    def format_message(self, report: str) -> str:
        """格式化消息"""
        pass

class FeishuNotifier(BaseNotifier):
    """飞书通知"""
    
    def send(self, message: str, **kwargs) -> bool:
        """发送飞书消息"""
        # 使用飞书API发送消息
        pass
    
    def send_rich_text(self, title: str, content: List) -> bool:
        """发送富文本消息"""
        pass

class TelegramNotifier(BaseNotifier):
    """Telegram通知"""
    
    def send(self, message: str, **kwargs) -> bool:
        """发送Telegram消息"""
        pass
```

**飞书消息格式示例**:
```python
{
    "msg_type": "interactive",
    "card": {
        "header": {
            "title": {"tag": "plain_text", "content": "📊 30分钟资金热点快报"},
            "template": "blue"
        },
        "elements": [
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**时间**: 10:00-10:30\n**市场状态**: 资金净流入+2.3亿"}
            },
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**🔥 热点板块**\n1. 人工智能 +1.8亿\n2. 半导体 +1.2亿"}
            }
        ]
    }
}
```

---

### 2.4 报告系统入口 (优先级: 中) ⏳ 待开始

**路径**: `core/reporter/__init__.py`

**功能需求**:

1. **统一入口**
   - 整合模板、生成器、通知模块
   - 提供简洁的API

2. **报告流程**
   - 接收分析结果
   - 选择报告类型
   - 生成报告
   - 推送通知

**接口规范**:
```python
# core/reporter/__init__.py

from .generators import ReportGenerator
from .notifier import ReportNotifier

class Reporter:
    """报告系统入口"""
    
    def __init__(self):
        """初始化"""
        self.generator = ReportGenerator()
        self.notifier = ReportNotifier()
    
    def generate_and_push(self, mode: str, analysis_results: Dict, 
                          push: bool = True, save: bool = True) -> Dict:
        """
        生成并推送报告
        
        Args:
            mode: 报告模式 (30min/midday/daily)
            analysis_results: 分析结果
            push: 是否推送
            save: 是否保存
            
        Returns:
            {'report': str, 'filepath': str, 'push_success': bool}
        """
        pass

# 导出便捷函数
def generate_30min_report(analysis_results: Dict) -> str:
    """生成30分钟快报"""
    reporter = Reporter()
    return reporter.generator.generate_30min_report(analysis_results)

def generate_and_push_daily(analysis_results: Dict) -> bool:
    """生成并推送每日报告"""
    reporter = Reporter()
    result = reporter.generate_and_push('daily', analysis_results, push=True)
    return result['push_success']
```

---

## 开发规范

### 1. 代码风格

```python
# 文件头部
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块描述
"""

import logging
from typing import Dict, Any, List
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class ClassName:
    """类描述"""
    
    def method_name(self, param: type) -> return_type:
        """
        方法描述
        
        Args:
            param: 参数描述
            
        Returns:
            返回值描述
        """
        pass
```

### 2. 错误处理

```python
def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
    """分析方法"""
    if data is None or data.empty:
        logger.warning("数据为空")
        return self._empty_result()
    
    try:
        # 处理逻辑
        result = {}
        return result
    except Exception as e:
        logger.error(f"分析失败: {e}")
        return self._empty_result()
```

### 3. 列名兼容

```python
def _find_column(self, data: pd.DataFrame, candidates: List[str]) -> str:
    """查找匹配的列名"""
    for col in candidates:
        if col in data.columns:
            return col
    return None

# 使用示例
change_col = self._find_column(data, ['涨跌幅', 'change_percent', 'pct_chg'])
```

### 4. 金额格式化

```python
def _format_amount(self, amount: float) -> str:
    """格式化金额"""
    if abs(amount) >= 1e8:
        return f"{amount/1e8:.2f}亿"
    elif abs(amount) >= 1e4:
        return f"{amount/1e4:.2f}万"
    return f"{amount:.2f}"
```

---

## 测试要求

每个模块完成后，需要：

1. **单元测试**
   - 测试正常输入
   - 测试空输入
   - 测试异常输入

2. **集成测试**
   - 与其他模块联调
   - 端到端测试

3. **测试脚本**
```python
# scripts/test_analyzer.py
def test_capital_analyzer():
    from core.analyzer.capital import CapitalAnalyzer
    
    analyzer = CapitalAnalyzer()
    
    # 测试空数据
    result = analyzer.analyze(pd.DataFrame())
    assert result['flow_summary']['total_net'] == 0
    
    # 测试正常数据
    data = create_test_data()
    result = analyzer.analyze(data)
    assert 'flow_summary' in result
    assert 'sector_flow' in result
```

---

## 交付清单

完成后请提供：

1. ✅ 所有Python文件
2. ✅ `__init__.py` 导出配置
3. ✅ 单元测试文件
4. ✅ 使用示例代码
5. ✅ 更新SKILL.md文档

---

## 开始开发

请按照以下顺序开发：

1. **1.4 资金分析模块** (优先)
2. **1.5 风险分析模块**
3. **2.1 报告模板模块**
4. **2.2 报告生成器模块**
5. **2.3 通知推送模块**
6. **2.4 报告系统入口**

每完成一个模块，请进行测试验证后再继续下一个。

---

*生成时间: 2026-03-18 18:00*
*项目路径: C:\Users\Administrator\clawd\skills\stock-analyzer-pro\*
