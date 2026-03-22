# 数据采集模块测试报告 (efinance)

**测试时间**: 2026-03-20 19:13:24

---

## 测试概览

| 数据类型 | 测试结果 | 成功数据源 |
|----------|----------|------------|
| 市场数据 | ❌ 失败 | - |
| 板块数据 | ❌ 失败 | - |
| 个股数据 | ❌ 失败 | - |
| 涨停数据 | ❌ 失败 | - |
| 资金流向 | ❌ 失败 | - |

---

## 市场数据采集详情

### ❌ efinance

- **状态**: 异常
- **错误信息**: module 'efinance.stock' has no attribute 'get_index_basic_info'

## 板块数据采集详情

### ❌ efinance

- **状态**: 异常
- **错误信息**: module 'efinance.stock' has no attribute 'get_industry_quotes'

## 个股数据采集详情

### ❌ efinance

- **状态**: 异常
- **错误信息**: HTTPConnectionPool(host='push2.eastmoney.com', port=80): Max retries exceeded with url: /api/qt/clis

## 涨停数据采集详情

### ❌ efinance

- **状态**: 异常
- **错误信息**: HTTPConnectionPool(host='push2.eastmoney.com', port=80): Max retries exceeded with url: /api/qt/clis

## 资金流向采集详情

### ❌ efinance

- **状态**: 异常
- **错误信息**: module 'efinance.stock' has no attribute 'get_industry_money_flow'

---

*本报告由股票分析专业版数据采集测试模块自动生成*
