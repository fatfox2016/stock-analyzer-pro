#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
个股分析器 - 涨跌统计、龙头股、异动股
"""

import logging
from typing import Dict, Any, List
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class StockAnalyzer:
    """个股分析器"""
    
    REASON_KEYWORDS = {
        '业绩驱动': ['业绩', '利润', '增长', '扭亏', '盈利', '财报'],
        '政策利好': ['政策', '规划', '支持', '补贴', '扶持', '利好'],
        '概念炒作': ['概念', '题材', '热点', '风口', '赛道'],
        '技术反弹': ['反弹', '超跌', '修复', '底部', '回升'],
        '资金推动': ['资金', '主力', '流入', '机构', '游资'],
        '重组并购': ['重组', '并购', '收购', '借壳', '注入'],
        '高送转': ['高送转', '分红', '派息', '转增'],
    }
    
    def __init__(self, top_n: int = 10):
        self.top_n = top_n
        self.limit_up_threshold = 9.5
        self.limit_down_threshold = -9.5
    
    def analyze(self, stock_data: pd.DataFrame) -> Dict[str, Any]:
        if stock_data is None or stock_data.empty:
            logger.warning("个股数据为空")
            return self._empty_result()
        
        result = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "hot_stocks": self._find_hot_stocks(stock_data),
            "limit_up_stocks": self._find_limit_up(stock_data),
            "limit_down_stocks": self._find_limit_down(stock_data),
            "high_volume_stocks": self._find_high_volume(stock_data),
            "capital_flow_leaders": self._find_capital_leaders(stock_data),
            "statistics": self._calculate_statistics(stock_data),
            "summary": ""
        }
        
        result["summary"] = self._generate_summary(result)
        
        return result
    
    def analyze_limit_up_stocks(self, limit_up_data: pd.DataFrame) -> pd.DataFrame:
        """分析涨停个股"""
        if limit_up_data.empty:
            return limit_up_data
        
        try:
            for idx, row in limit_up_data.iterrows():
                limit_up_data.at[idx, '涨停原因'] = self._analyze_limit_up_reason(row)
                limit_up_data.at[idx, '风险等级'] = self._assess_risk_level(row)
                limit_up_data.at[idx, '封板强度'] = self._calculate_seal_strength(row)
                limit_up_data.at[idx, '操作建议'] = self._generate_insights(row)
            
            return limit_up_data
        except Exception as e:
            logger.error(f"涨停股分析失败: {e}")
            return limit_up_data
    
    def _analyze_limit_up_reason(self, stock_data: pd.Series) -> str:
        """分析涨停原因"""
        reasons = []
        
        turnover = stock_data.get('换手率', 0)
        if isinstance(turnover, str):
            turnover = float(turnover.replace('%', '').replace(',', '')) if turnover else 0
        
        if turnover > 20:
            reasons.append("高换手")
        elif turnover < 5:
            reasons.append("低换手")
        
        fund_flow = stock_data.get('资金净流入', 0) or stock_data.get('主力净流入', 0)
        if fund_flow and fund_flow > 1e8:
            reasons.append("资金大幅流入")
        elif fund_flow and fund_flow > 5e7:
            reasons.append("资金流入")
        
        limit_time = str(stock_data.get('涨停时间', ''))
        if limit_time and limit_time != 'nan':
            if limit_time < '10:00':
                reasons.append("早盘封板")
            elif limit_time > '14:00':
                reasons.append("尾盘封板")
            else:
                reasons.append("盘中封板")
        
        seal_amount = stock_data.get('封单额', 0)
        if seal_amount and seal_amount > 1e8:
            reasons.append("大单封板")
        
        existing_reason = stock_data.get('涨停原因', '')
        if existing_reason and existing_reason != 'nan':
            for reason_type, keywords in self.REASON_KEYWORDS.items():
                for kw in keywords:
                    if kw in str(existing_reason):
                        reasons.append(reason_type)
                        break
        
        return "、".join(reasons) if reasons else "技术性涨停"
    
    def _assess_risk_level(self, stock_data: pd.Series) -> str:
        """评估风险等级"""
        risk_score = 0
        
        turnover = stock_data.get('换手率', 0)
        if isinstance(turnover, str):
            turnover = float(turnover.replace('%', '').replace(',', '')) if turnover else 0
        if turnover > 20:
            risk_score += 2
        elif turnover > 10:
            risk_score += 1
        
        limit_time = str(stock_data.get('涨停时间', ''))
        if limit_time and limit_time != 'nan':
            if limit_time > '14:30':
                risk_score += 2
            elif limit_time > '13:00':
                risk_score += 1
        
        seal_amount = stock_data.get('封单额', 0)
        if seal_amount:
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
    
    def _calculate_seal_strength(self, stock_data: pd.Series) -> str:
        """计算封板强度"""
        seal_amount = stock_data.get('封单额', 0)
        turnover = stock_data.get('成交额', 0) or stock_data.get('成交量', 0)
        
        if not seal_amount:
            return "未知"
        
        if seal_amount > 5e8:
            return "超强"
        elif seal_amount > 2e8:
            return "较强"
        elif seal_amount > 5e7:
            return "一般"
        else:
            return "较弱"
    
    def _generate_insights(self, stock_data: pd.Series) -> str:
        """生成操作建议"""
        risk = self._assess_risk_level(stock_data)
        seal = self._calculate_seal_strength(stock_data)
        
        if risk == "高风险":
            return "追高风险较大，建议观望"
        elif risk == "中风险":
            if seal in ["超强", "较强"]:
                return "可适度关注，注意风险控制"
            else:
                return "封板不稳，谨慎参与"
        else:
            if seal in ["超强", "较强"]:
                return "封板较强，可关注后续走势"
            else:
                return "封板一般，需观察"
    
    def _find_hot_stocks(self, data: pd.DataFrame) -> List[Dict]:
        """识别热点个股"""
        hot_stocks = []
        
        try:
            change_col = self._find_column(data, ['涨跌幅', 'change_percent', 'pct_chg', '涨跌'])
            name_col = self._find_column(data, ['名称', 'name', '股票名称'])
            code_col = self._find_column(data, ['代码', 'code', 'symbol', '股票代码'])
            
            if change_col is None:
                return hot_stocks
            
            data_sorted = data.copy()
            data_sorted['_change'] = pd.to_numeric(data_sorted[change_col], errors='coerce')
            data_sorted = data_sorted.dropna(subset=['_change'])
            data_sorted = data_sorted.sort_values('_change', ascending=False)
            
            for _, row in data_sorted.head(self.top_n).iterrows():
                hot_stocks.append({
                    "code": str(row[code_col]) if code_col else "",
                    "name": str(row[name_col]) if name_col else "",
                    "change_percent": round(float(row['_change']), 2),
                    "rank": len(hot_stocks) + 1
                })
                
        except Exception as e:
            logger.error(f"识别热点个股失败: {e}")
        
        return hot_stocks
    
    def _find_limit_up(self, data: pd.DataFrame) -> List[Dict]:
        """识别涨停股"""
        limit_up = []
        
        try:
            change_col = self._find_column(data, ['涨跌幅', 'change_percent', 'pct_chg'])
            name_col = self._find_column(data, ['名称', 'name', '股票名称'])
            code_col = self._find_column(data, ['代码', 'code', 'symbol'])
            
            if change_col is None:
                return limit_up
            
            data_filtered = data.copy()
            data_filtered['_change'] = pd.to_numeric(data_filtered[change_col], errors='coerce')
            data_filtered = data_filtered[data_filtered['_change'] >= self.limit_up_threshold]
            
            for _, row in data_filtered.iterrows():
                limit_up.append({
                    "code": str(row[code_col]) if code_col else "",
                    "name": str(row[name_col]) if name_col else "",
                    "change_percent": round(float(row['_change']), 2)
                })
                
        except Exception as e:
            logger.error(f"识别涨停股失败: {e}")
        
        return limit_up
    
    def _find_limit_down(self, data: pd.DataFrame) -> List[Dict]:
        """识别跌停股"""
        limit_down = []
        
        try:
            change_col = self._find_column(data, ['涨跌幅', 'change_percent', 'pct_chg'])
            name_col = self._find_column(data, ['名称', 'name', '股票名称'])
            code_col = self._find_column(data, ['代码', 'code', 'symbol'])
            
            if change_col is None:
                return limit_down
            
            data_filtered = data.copy()
            data_filtered['_change'] = pd.to_numeric(data_filtered[change_col], errors='coerce')
            data_filtered = data_filtered[data_filtered['_change'] <= self.limit_down_threshold]
            
            for _, row in data_filtered.iterrows():
                limit_down.append({
                    "code": str(row[code_col]) if code_col else "",
                    "name": str(row[name_col]) if name_col else "",
                    "change_percent": round(float(row['_change']), 2)
                })
                
        except Exception as e:
            logger.error(f"识别跌停股失败: {e}")
        
        return limit_down
    
    def _find_high_volume(self, data: pd.DataFrame) -> List[Dict]:
        """识别放量股"""
        high_volume = []
        
        try:
            volume_col = self._find_column(data, ['成交量', 'volume', '成交手数'])
            name_col = self._find_column(data, ['名称', 'name', '股票名称'])
            code_col = self._find_column(data, ['代码', 'code', 'symbol'])
            
            if volume_col is None:
                return high_volume
            
            data_sorted = data.copy()
            data_sorted['_volume'] = pd.to_numeric(data_sorted[volume_col], errors='coerce')
            data_sorted = data_sorted.dropna(subset=['_volume'])
            data_sorted = data_sorted.sort_values('_volume', ascending=False)
            
            for _, row in data_sorted.head(5).iterrows():
                high_volume.append({
                    "code": str(row[code_col]) if code_col else "",
                    "name": str(row[name_col]) if name_col else "",
                    "volume": float(row['_volume'])
                })
                
        except Exception as e:
            logger.error(f"识别放量股失败: {e}")
        
        return high_volume
    
    def _find_capital_leaders(self, data: pd.DataFrame) -> List[Dict]:
        """识别资金流入龙头"""
        leaders = []
        
        try:
            flow_col = self._find_column(data, ['主力净流入', 'net_inflow', '主力净买'])
            name_col = self._find_column(data, ['名称', 'name', '股票名称'])
            code_col = self._find_column(data, ['代码', 'code', 'symbol'])
            
            if flow_col is None:
                return leaders
            
            data_sorted = data.copy()
            data_sorted['_flow'] = pd.to_numeric(data_sorted[flow_col], errors='coerce')
            data_sorted = data_sorted.dropna(subset=['_flow'])
            data_sorted = data_sorted.sort_values('_flow', ascending=False)
            
            for _, row in data_sorted.head(5).iterrows():
                flow_value = float(row['_flow'])
                leaders.append({
                    "code": str(row[code_col]) if code_col else "",
                    "name": str(row[name_col]) if name_col else "",
                    "net_inflow": flow_value,
                    "net_inflow_str": self._format_amount(flow_value)
                })
                
        except Exception as e:
            logger.error(f"识别资金龙头失败: {e}")
        
        return leaders
    
    def _calculate_statistics(self, data: pd.DataFrame) -> Dict[str, Any]:
        """计算个股统计"""
        stats = {
            "total": len(data),
            "limit_up_count": 0,
            "limit_down_count": 0,
            "avg_change": 0
        }
        
        try:
            change_col = self._find_column(data, ['涨跌幅', 'change_percent', 'pct_chg'])
            if change_col:
                changes = pd.to_numeric(data[change_col], errors='coerce')
                stats["limit_up_count"] = int((changes >= self.limit_up_threshold).sum())
                stats["limit_down_count"] = int((changes <= self.limit_down_threshold).sum())
                stats["avg_change"] = round(float(changes.mean()), 2)
        except Exception as e:
            logger.error(f"计算个股统计失败: {e}")
        
        return stats
    
    def _generate_summary(self, result: Dict) -> str:
        """生成个股摘要"""
        parts = []
        
        stats = result.get("statistics", {})
        if stats.get("total", 0) > 0:
            parts.append(f"共{stats['total']}只股票")
            if stats.get("limit_up_count", 0) > 0:
                parts.append(f"涨停{stats['limit_up_count']}只")
            if stats.get("limit_down_count", 0) > 0:
                parts.append(f"跌停{stats['limit_down_count']}只")
        
        hot = result.get("hot_stocks", [])
        if hot:
            parts.append(f"涨幅榜: {hot[0]['name']}({hot[0]['change_percent']:+.2f}%)")
        
        return "；".join(parts) if parts else "个股数据不足"
    
    def _find_column(self, data: pd.DataFrame, candidates: List[str]) -> str:
        """查找匹配的列名"""
        for col in candidates:
            if col in data.columns:
                return col
        return None
    
    def _format_amount(self, amount: float) -> str:
        """格式化金额"""
        if abs(amount) >= 1e8:
            return f"{amount/1e8:.2f}亿"
        elif abs(amount) >= 1e4:
            return f"{amount/1e4:.2f}万"
        return f"{amount:.2f}"
    
    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "hot_stocks": [],
            "limit_up_stocks": [],
            "limit_down_stocks": [],
            "high_volume_stocks": [],
            "capital_flow_leaders": [],
            "statistics": {"total": 0, "limit_up_count": 0, "limit_down_count": 0, "avg_change": 0},
            "summary": "无个股数据"
        }
