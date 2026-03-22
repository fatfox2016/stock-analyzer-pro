#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T+1策略核心 - v2.0新增

功能描述：
    整合环境分析、板块筛选、个股精选、信号生成
    提供完整的T+1策略分析流程
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


class T1Strategy:
    """
    T+1策略核心 - v2.0新增
    
    分析流程：
        1. 大盘环境分析 → 判断是否可操作
        2. 热点板块筛选 → 找出强势板块
        3. 个股精准筛选 → 找出目标个股
        4. 买入信号生成 → 尾盘监控
        5. 持仓检查 → 次日卖出提醒
    """
    
    def __init__(self):
        from core.analyzer.market.environment_analyzer import EnvironmentAnalyzer
        from core.analyzer.sector.hot_sector_filter import HotSectorFilter
        from core.analyzer.stock.stock_selector import StockSelector
        from core.analyzer.strategy.signal_monitor import SignalMonitor
        from core.analyzer.strategy.sell_reminder import SellReminder
        
        self.env_analyzer = EnvironmentAnalyzer()
        self.sector_filter = HotSectorFilter()
        self.stock_selector = StockSelector()
        self.signal_monitor = SignalMonitor()
        self.sell_reminder = SellReminder()
    
    def run_full_analysis(self) -> Dict[str, Any]:
        """
        运行完整分析流程
        
        Returns:
            Dict: 包含环境、板块、个股、信号的分析结果
        """
        result = {
            "environment": None,
            "hot_sectors": [],
            "stock_candidates": [],
            "buy_signals": [],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "success",
        }
        
        try:
            env = self.env_analyzer.analyze()
            result["environment"] = {
                "tradable": env.tradable,
                "score": env.score,
                "level": env.level,
                "level_text": env.level_text,
                "signals": env.signals,
                "warnings": env.warnings,
                "data": env.data,
            }
            
            if not env.tradable:
                result["status"] = "environment_not_tradable"
                return result
            
            sectors = self.sector_filter.filter()
            result["hot_sectors"] = [
                {
                    "code": s.code,
                    "name": s.name,
                    "score": s.score,
                    "change": s.change,
                    "rank": s.rank,
                    "capital_inflow": s.capital_inflow,
                    "up_ratio": s.up_ratio,
                    "limit_up_count": s.limit_up_count,
                    "matches": s.matches,
                }
                for s in sectors
            ]
            
            if not sectors:
                result["status"] = "no_hot_sectors"
                return result
            
            stocks = self.stock_selector.select(sectors)
            result["stock_candidates"] = [
                {
                    "code": s.code,
                    "name": s.name,
                    "sector": s.sector,
                    "score": s.score,
                    "price": s.price,
                    "change": s.change,
                    "capital_inflow": s.capital_inflow,
                    "inflow_ratio": s.inflow_ratio,
                    "buy_range": s.buy_range,
                    "signals": s.signals,
                }
                for s in stocks
            ]
            
            if self._is_in_buy_window():
                signals = self.signal_monitor.monitor(stocks)
                result["buy_signals"] = signals
            
        except Exception as e:
            logger.error(f"T+1策略分析失败: {e}")
            result["status"] = f"error: {str(e)}"
        
        return result
    
    def check_positions(self) -> List[Dict[str, Any]]:
        """
        检查持仓，生成卖出信号
        
        Returns:
            List[Dict]: 卖出信号列表
        """
        return self.sell_reminder.check_positions()
    
    def _is_in_buy_window(self) -> bool:
        """检查是否在买入窗口"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        return "14:50" <= current_time <= "14:57"
    
    def quick_analysis(self) -> Dict[str, Any]:
        """
        快速分析（仅环境+板块）
        
        Returns:
            Dict: 简化的分析结果
        """
        result = {
            "tradable": False,
            "environment_score": 0,
            "environment_level": "",
            "hot_sectors": [],
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        
        try:
            env = self.env_analyzer.analyze()
            result["tradable"] = env.tradable
            result["environment_score"] = env.score
            result["environment_level"] = env.level_text
            
            if env.tradable:
                sectors = self.sector_filter.filter()
                result["hot_sectors"] = [
                    {"name": s.name, "change": s.change, "score": s.score}
                    for s in sectors[:5]
                ]
        except Exception as e:
            logger.error(f"快速分析失败: {e}")
        
        return result


t1_strategy = T1Strategy()
