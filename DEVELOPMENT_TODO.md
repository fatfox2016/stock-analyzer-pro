# T+1策略v2.0 - 开发任务清单

> **总预计工时**: 33小时（4个工作日）
> **建议开发周期**: 6天

---

## 📋 任务清单

### 🔴 高优先级（核心功能，预计2天）

- [ ] **任务1**: 北向资金接口修复（2小时）
  - 文件: `core/data_engine/miaoxiang.py`
  - 问题: `'MiaoxiangCollector' object has no attribute 'get_north_flow'`
  - 解决: 添加 `get_north_flow()` 方法

- [ ] **任务2**: 资金流入持续性检查（4小时）
  - 文件: `core/analyzer/stock/stock_selector.py`
  - 方法: `_check_capital_continuity(stock_code: str) -> bool`
  - 功能: 检查资金是否全天持续流入，避免尾盘做线

- [ ] **任务3**: 分时走势健康度检查（4小时）
  - 文件: `core/analyzer/stock/stock_selector.py`
  - 方法: `_check_intraday_trend(stock_code: str) -> bool`
  - 功能: 检查分时走势是否健康，尾盘无跳水

- [ ] **任务4**: 量能放大检查（2小时）
  - 文件: `core/analyzer/stock/stock_selector.py`
  - 方法: `_check_volume_expansion(stock_code: str) -> bool`
  - 功能: 检查量能是否放大≥20%

- [ ] **任务5**: 高位连板过滤（2小时）
  - 文件: `core/analyzer/stock/stock_selector.py`
  - 方法: `_check_high_position(stock_code: str) -> bool`
  - 功能: 排除近3天≥2个涨停的股票

---

### 🟡 中优先级（功能增强，预计1天）

- [ ] **任务6**: 雷区过滤（4小时）
  - 文件: `core/analyzer/stock/stock_selector.py`
  - 方法: `_check_risk_zone(stock_code: str) -> Tuple[bool, List[str]]`
  - 功能: 排除ST/解禁/暴雷/减持股票
  - 依赖: 公告数据源、解禁数据源

- [ ] **任务7**: 走势稳定性检查（3小时）
  - 文件: `core/analyzer/sector/hot_sector_filter.py`
  - 方法: `_check_stability(sector_data: Dict) -> bool`
  - 功能: 识别尾盘突然拉升的骗线板块

- [ ] **任务8**: 一字板涨停排除（2小时）
  - 文件: `core/analyzer/sector/hot_sector_filter.py`
  - 方法: `_count_non_one_board_limit_up(sector_data: Dict) -> int`
  - 功能: 统计涨停家数时排除一字板

---

### 🟢 增强功能（可选，预计1天）

- [ ] **任务9**: 消息催化加分（4小时）
  - 文件: `core/analyzer/sector/hot_sector_filter.py`
  - 方法: `_check_catalyst(sector_name: str) -> List[Dict]`
  - 功能: 检查板块是否有政策/行业/事件催化

- [ ] **任务10**: 分时资金流向数据源（3小时）
  - 文件: `core/data_engine/t1_data_adapter.py`
  - 方法: `get_intraday_capital_flow(stock_code: str) -> List[float]`
  - 功能: 获取个股分时资金流向数据

- [ ] **任务11**: 公告数据源（3小时）
  - 文件: `core/data_engine/collectors.py`
  - 方法: `get_announcements(stock_code: str, days: int) -> List[Dict]`
  - 功能: 获取股票公告数据

- [ ] **任务12**: 解禁数据源（2小时）
  - 文件: `core/data_engine/collectors.py`
  - 方法: `get_unlock_info(stock_code: str, days: int) -> Optional[Dict]`
  - 功能: 获取股票解禁数据

---

## 📊 开发进度跟踪

| 阶段 | 任务数 | 预计工时 | 实际工时 | 状态 |
|------|--------|---------|---------|------|
| 第一批（高优先级） | 5 | 14小时 | - | ⏳ 待开始 |
| 第二批（中优先级） | 3 | 9小时 | - | ⏳ 待开始 |
| 第三批（增强功能） | 4 | 12小时 | - | ⏳ 待开始 |
| **总计** | **12** | **35小时** | **-** | **⏳** |

---

## 🧪 测试要求

### 单元测试（必须）

- [ ] `tests/test_stock_selector.py` - 覆盖率≥80%
- [ ] `tests/test_sector_filter.py` - 覆盖率≥80%
- [ ] `tests/test_data_adapter.py` - 覆盖率≥80%

### 集成测试（必须）

- [ ] `tests/test_integration.py` - 完整流程测试

---

## 📝 开发规范

### 代码规范
- ✅ Python 3.9+语法
- ✅ PEP 8编码规范
- ✅ 所有函数必须有docstring
- ✅ 关键逻辑必须有注释

### 日志规范
```python
logger.info(f"开始检查股票 {stock_code}")
logger.warning(f"股票 {stock_code} 尾盘资金异常流入")
logger.error(f"获取数据失败: {e}")
```

### 异常处理
```python
try:
    result = self._check_capital_continuity(stock_code)
except Exception as e:
    logger.error(f"检查资金持续性失败: {e}")
    return False  # 失败时返回False，避免误判
```

---

## 🚀 开发流程

### Step 1: 环境准备（0.5天）
- [ ] 搭建开发环境
- [ ] 配置数据源
- [ ] 准备测试数据

### Step 2: 核心功能开发（2天）
- [ ] 开发高优先级5项功能
- [ ] 编写单元测试
- [ ] 本地测试验证

### Step 3: 数据源适配（1天）
- [ ] 修复北向资金接口
- [ ] 新增公告和解禁数据源
- [ ] 新增分时资金流向数据源

### Step 4: 增强功能开发（1天）
- [ ] 开发中优先级3项功能
- [ ] 编写单元测试
- [ ] 本地测试验证

### Step 5: 集成测试（0.5天）
- [ ] 编写集成测试
- [ ] 执行完整流程测试
- [ ] 修复发现的问题

### Step 6: 部署上线（0.5天）
- [ ] 代码审查
- [ ] 部署到生产环境
- [ ] 监控运行状态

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

## 📞 联系方式

如有问题，请参考详细开发需求文档：
- `DEVELOPMENT_REQUIREMENTS.md`（17.8KB）

---

**文档生成时间**: 2026-03-21 10:35:00
