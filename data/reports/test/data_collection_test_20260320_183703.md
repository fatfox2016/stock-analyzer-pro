# 数据采集模块测试报告

**测试时间**: 2026-03-20 18:36:40

---

## 测试概览

| 数据类型 | 测试结果 | 成功数据源 |
|----------|----------|------------|
| 市场数据 | ✅ 成功 | sina |
| 板块数据 | ❌ 失败 | - |
| 个股数据 | ❌ 失败 | - |
| 涨停数据 | ❌ 失败 | - |
| 资金流向 | ❌ 失败 | - |

---

## 市场数据采集详情

### ✅ sina

- **状态**: 成功
- **记录数**: 3
- **耗时**: 1.00s
- **数据预览**: 列: ['代码', '名称', '收盘价', '涨跌幅'], 行数: 3

### ❌ eastmoney_api

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

### ❌ akshare

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

**数据样例**:

```
       代码    名称         收盘价   涨跌幅
0  000001  上证指数   3957.0527 -1.19
1  399001  深证成指  13866.2020 -1.11
2  399006  创业板指   3352.1030 -0.30
```

## 板块数据采集详情

### ❌ eastmoney_api

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

### ❌ akshare

- **状态**: 异常
- **错误信息**: '行业'

## 个股数据采集详情

### ❌ eastmoney_api

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

### ❌ akshare

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

## 涨停数据采集详情

### ❌ akshare

- **状态**: 失败
- **错误信息**: 返回空数据

### ❌ eastmoney_scan

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

## 资金流向采集详情

### ❌ eastmoney_api

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

### ❌ akshare

- **状态**: 异常
- **错误信息**: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))

---

*本报告由股票分析专业版数据采集测试模块自动生成*
