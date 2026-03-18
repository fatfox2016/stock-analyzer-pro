#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市场分析器 - 指数行情、涨跌统计、市场热度
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class MarketAnalyzer:
    """市场分析器"""
    
    def __init__(self):
        self.indices = {
            "000001": "上证指数",
            "399001": "深证成指",
            "399006": "创业板指"
        }
    
    def analyze(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """
        分析市场数据
        
        Args:
            market_data: 市场数据DataFrame
            
        Returns:
            分析结果字典
        """
        if market_data is None or market_data.empty:
            logger.warning("市场数据为空")
            return self._empty_result()
        
        result = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "index_analysis": self._analyze_indices(market_data),
            "market_breadth": self._analyze_breadth(market_data),
            "market_sentiment": self._analyze_sentiment(market_data),
            "summary": ""
        }
        
        # 生成摘要
        result["summary"] = self._generate_summary(result)
        
        return result
    
    def _analyze_indices(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析主要指数"""
        indices_result = {}
        
        for code, name in self.indices.items():
            try:
                # 尝试匹配指数代码
                index_data = data[data['代码'].str.contains(code, na=False)]
                if index_data.empty:
                    # 尝试其他列名
                    for col in ['symbol', 'code', '股票代码']:
                        if col in data.columns:
                            index_data = data[data[col].astype(str).str.contains(code, na=False)]
                            if not index_data.empty:
                                break
                
                if not index_data.empty:
                    row = index_data.iloc[0]
                    change_pct = self._safe_float(row, '涨跌幅')
                    indices_result[name] = {
                        "code": code,
                        "price": self._safe_float(row, '最新价'),
                        "change_percent": change_pct,
                        "volume": self._safe_float(row, '成交量'),
                        "amount": self._safe_float(row, '成交额'),
                        "trend": self._get_trend(change_pct)
                    }
            except Exception as e:
                logger.debug(f"解析指数 {name} 失败: {e}")
        
        return indices_result
    
    def _analyze_breadth(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析市场广度（涨跌家数）"""
        try:
            # 查找涨跌幅列
            change_col = None
            for col in ['涨跌幅', 'change_percent', 'pct_chg', '涨跌']:
                if col in data.columns:
                    change_col = col
                    break
            
            if change_col is None:
                return {"up": 0, "down": 0, "flat": 0, "up_ratio": 0}
            
            changes = pd.to_numeric(data[change_col], errors='coerce')
            
            up = (changes > 0).sum()
            down = (changes < 0).sum()
            flat = (changes == 0).sum()
            total = up + down + flat
            
            return {
                "up": int(up),
                "down": int(down),
                "flat": int(flat),
                "total": int(total),
                "up_ratio": round(up / total * 100, 2) if total > 0 else 0
            }
        except Exception as e:
            logger.error(f"分析市场广度失败: {e}")
            return {"up": 0, "down": 0, "flat": 0, "up_ratio": 0}
    
    def _analyze_sentiment(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析市场情绪"""
        breadth = self._analyze_breadth(data)
        up_ratio = breadth["up_ratio"]
        
        # 情绪等级
        if up_ratio >= 70:
            sentiment = "极强"
            score = 5
        elif up_ratio >= 55:
            sentiment = "偏强"
            score = 4
        elif up_ratio >= 45:
            sentiment = "中性"
            score = 3
        elif up_ratio >= 30:
            sentiment = "偏弱"
            score = 2
        else:
            sentiment = "极弱"
            score = 1
        
        return {
            "sentiment": sentiment,
            "score": score,
            "up_ratio": up_ratio,
            "description": f"上涨家数占比 {up_ratio}%，市场情绪{sentiment}"
        }
    
    def _generate_summary(self, result: Dict) -> str:
        """生成市场摘要"""
        parts = []
        
        # 指数表现
        indices = result.get("index_analysis", {})
        if indices:
            for name, data in indices.items():
                change = data.get("change_percent", 0)
                trend = data.get("trend", "平")
                parts.append(f"{name}{trend}{abs(change):.2f}%")
        
        # 市场广度
        breadth = result.get("market_breadth", {})
        if breadth.get("total", 0) > 0:
            parts.append(f"涨跌比 {breadth['up']}:{breadth['down']}")
        
        # 情绪
        sentiment = result.get("market_sentiment", {})
        if sentiment:
            parts.append(f"情绪{sentiment['sentiment']}")
        
        return "，".join(parts) if parts else "市场数据不足"
    
    def _safe_float(self, row: pd.Series, col_name: str) -> float:
        """安全获取浮点值"""
        try:
            for col in [col_name, col_name.lower(), col_name.upper()]:
                if col in row.index:
                    val = row[col]
                    if pd.notna(val):
                        return float(val)
        except:
            pass
        return 0.0
    
    def _get_trend(self, change_pct: float) -> str:
        """获取涨跌方向"""
        if change_pct > 0:
            return "涨"
        elif change_pct < 0:
            return "跌"
        return "平"
    
    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "index_analysis": {},
            "market_breadth": {"up": 0, "down": 0, "flat": 0, "up_ratio": 0},
            "market_sentiment": {"sentiment": "未知", "score": 0},
            "summary": "无市场数据"
        }
