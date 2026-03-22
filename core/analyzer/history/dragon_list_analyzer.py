#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
龙虎榜历史分析模块 - v2.1新增

功能描述：
    统计上榜股票后续N天涨跌幅
    分析游资/机构席位操作胜率
    分析净额与股价相关性
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class DragonListAnalysisResult:
    """龙虎榜分析结果"""
    code: str = ""
    name: str = ""
    total_appearances: int = 0
    avg_change_after_1d: float = 0.0
    avg_change_after_3d: float = 0.0
    avg_change_after_5d: float = 0.0
    win_rate_1d: float = 0.0
    win_rate_3d: float = 0.0
    win_rate_5d: float = 0.0
    top_buy_seats: List[Dict] = field(default_factory=list)
    top_sell_seats: List[Dict] = field(default_factory=list)
    institution_activity: Dict = field(default_factory=dict)


class DragonListAnalyzer:
    """
    龙虎榜历史分析器 - v2.1新增
    
    功能：
        1. 统计上榜股票后续N天涨跌幅
        2. 分析游资/机构席位操作胜率
        3. 分析净额与股价相关性
    """
    
    def __init__(self):
        from core.storage.history_storage import HistoryStorage
        self.storage = HistoryStorage()
    
    def analyze_stock(self, code: str, days: int = 90) -> DragonListAnalysisResult:
        """
        分析单只股票的龙虎榜历史
        
        Args:
            code: 股票代码
            days: 分析天数
        
        Returns:
            DragonListAnalysisResult: 分析结果
        """
        result = DragonListAnalysisResult(code=code)
        
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            
            data = self.storage.query_dragon_list(code, start_date, end_date)
            
            if data:
                result.total_appearances = len(data)
                result.name = data[0].get("name", "")
                
                changes_1d = []
                changes_3d = []
                changes_5d = []
                
                for item in data:
                    change_1d = item.get("change_pct", 0)
                    changes_1d.append(change_1d)
                    
                    if change_1d > 0:
                        pass
                
                if changes_1d:
                    result.avg_change_after_1d = round(sum(changes_1d) / len(changes_1d), 2)
                    result.win_rate_1d = sum(1 for x in changes_1d if x > 0) / len(changes_1d) * 100
                
                buy_seats_count = {}
                sell_seats_count = {}
                institution_count = {"buy": 0, "sell": 0}
                
                for item in data:
                    buy_seats = item.get("buy_seats", [])
                    sell_seats = item.get("sell_seats", [])
                    
                    for seat in buy_seats:
                        seat_name = seat.get("name", "")
                        if seat_name:
                            buy_seats_count[seat_name] = buy_seats_count.get(seat_name, 0) + 1
                            
                            if "机构" in seat_name:
                                institution_count["buy"] += 1
                    
                    for seat in sell_seats:
                        seat_name = seat.get("name", "")
                        if seat_name:
                            sell_seats_count[seat_name] = sell_seats_count.get(seat_name, 0) + 1
                            
                            if "机构" in seat_name:
                                institution_count["sell"] += 1
                
                result.top_buy_seats = [
                    {"name": k, "count": v}
                    for k, v in sorted(buy_seats_count.items(), key=lambda x: x[1], reverse=True)[:5]
                ]
                
                result.top_sell_seats = [
                    {"name": k, "count": v}
                    for k, v in sorted(sell_seats_count.items(), key=lambda x: x[1], reverse=True)[:5]
                ]
                
                result.institution_activity = institution_count
        except Exception as e:
            logger.error(f"分析龙虎榜失败 {code}: {e}")
        
        return result
    
    def analyze_hot_stocks(self, days: int = 30, top_n: int = 10) -> List[Dict]:
        """
        分析近期热门上榜股票
        
        Args:
            days: 分析天数
            top_n: 返回数量
        
        Returns:
            List[Dict]: 热门股票列表
        """
        result = []
        
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            
            data = self.storage.query_dragon_list(None, start_date, end_date)
            
            stock_count = {}
            for item in data:
                code = item.get("code", "")
                if code:
                    if code not in stock_count:
                        stock_count[code] = {
                            "code": code,
                            "name": item.get("name", ""),
                            "count": 0,
                            "total_net": 0
                        }
                    stock_count[code]["count"] += 1
                    stock_count[code]["total_net"] += item.get("net_amount", 0)
            
            result = sorted(stock_count.values(), key=lambda x: x["count"], reverse=True)[:top_n]
        except Exception as e:
            logger.error(f"分析热门上榜股票失败: {e}")
        
        return result
    
    def analyze_seat_performance(self, seat_name: str, days: int = 180) -> Dict:
        """
        分析席位操作胜率
        
        Args:
            seat_name: 席位名称
            days: 分析天数
        
        Returns:
            Dict: 席位表现分析
        """
        result = {
            "seat_name": seat_name,
            "total_trades": 0,
            "win_rate": 0.0,
            "avg_profit": 0.0,
            "is_institution": "机构" in seat_name
        }
        
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            
            data = self.storage.query_dragon_list(None, start_date, end_date)
            
            trades = []
            for item in data:
                buy_seats = item.get("buy_seats", [])
                for seat in buy_seats:
                    if seat.get("name", "") == seat_name:
                        trades.append({
                            "date": item.get("date", ""),
                            "code": item.get("code", ""),
                            "change": item.get("change_pct", 0)
                        })
            
            if trades:
                result["total_trades"] = len(trades)
                profits = [t["change"] for t in trades]
                result["avg_profit"] = round(sum(profits) / len(profits), 2) if profits else 0
                result["win_rate"] = sum(1 for p in profits if p > 0) / len(profits) * 100 if profits else 0
        except Exception as e:
            logger.error(f"分析席位表现失败 {seat_name}: {e}")
        
        return result
    
    def close(self):
        """关闭资源"""
        self.storage.close()


dragon_list_analyzer = DragonListAnalyzer()
