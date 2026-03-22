#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
机构持仓分析模块 - v2.1新增

功能描述：
    分析机构持仓增减仓与股价走势的相关性
    识别机构重仓股/减仓风险股
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class InstitutionHoldingResult:
    """机构持仓分析结果"""
    code: str = ""
    name: str = ""
    total_institutions: int = 0
    total_holding_ratio: float = 0.0
    recent_change: str = "unknown"
    change_ratio: float = 0.0
    institution_types: Dict = field(default_factory=dict)
    holding_history: List[Dict] = field(default_factory=list)


class InstitutionHoldingAnalyzer:
    """
    机构持仓历史分析器 - v2.1新增
    
    功能：
        1. 分析机构持仓增减仓与股价走势的相关性
        2. 识别机构重仓股/减仓风险股
    """
    
    def __init__(self):
        from core.storage.history_storage import HistoryStorage
        self.storage = HistoryStorage()
    
    def analyze_stock(self, code: str, quarters: int = 4) -> InstitutionHoldingResult:
        """
        分析单只股票的机构持仓情况
        
        Args:
            code: 股票代码
            quarters: 分析季度数
        
        Returns:
            InstitutionHoldingResult: 分析结果
        """
        result = InstitutionHoldingResult(code=code)
        
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=quarters * 90)).strftime("%Y-%m-%d")
            
            data = self.storage.query_institution_holding(code, start_date, end_date)
            
            if data:
                result.name = data[0].get("name", "")
                
                latest_date = max(d.get("report_date", "") for d in data)
                latest_data = [d for d in data if d.get("report_date") == latest_date]
                
                result.total_institutions = len(latest_data)
                result.total_holding_ratio = sum(d.get("holding_ratio", 0) for d in latest_data)
                
                institution_types = {}
                for d in latest_data:
                    inst_type = d.get("institution_type", "unknown")
                    if inst_type not in institution_types:
                        institution_types[inst_type] = {"count": 0, "ratio": 0}
                    institution_types[inst_type]["count"] += 1
                    institution_types[inst_type]["ratio"] += d.get("holding_ratio", 0)
                
                result.institution_types = institution_types
                
                if len(data) > 1:
                    sorted_data = sorted(data, key=lambda x: x.get("report_date", ""), reverse=True)
                    result.holding_history = sorted_data[:quarters]
                    
                    if len(sorted_data) >= 2:
                        current = sorted_data[0].get("holding_ratio", 0)
                        previous = sorted_data[1].get("holding_ratio", 0)
                        
                        if previous > 0:
                            change_pct = (current - previous) / previous * 100
                            result.change_ratio = round(change_pct, 2)
                            
                            if change_pct > 10:
                                result.recent_change = "significant_increase"
                            elif change_pct > 0:
                                result.recent_change = "increase"
                            elif change_pct > -10:
                                result.recent_change = "decrease"
                            else:
                                result.recent_change = "significant_decrease"
        except Exception as e:
            logger.error(f"分析机构持仓失败 {code}: {e}")
        
        return result
    
    def find_heavy_holding_stocks(self, min_ratio: float = 10.0, limit: int = 20) -> List[Dict]:
        """
        查找机构重仓股
        
        Args:
            min_ratio: 最小持仓比例
            limit: 返回数量
        
        Returns:
            List[Dict]: 重仓股列表
        """
        result = []
        
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
            
            data = self.storage.query_institution_holding(None, start_date, end_date)
            
            stock_holdings = {}
            for item in data:
                code = item.get("code", "")
                if code:
                    if code not in stock_holdings:
                        stock_holdings[code] = {
                            "code": code,
                            "name": item.get("name", ""),
                            "total_ratio": 0,
                            "institution_count": 0
                        }
                    stock_holdings[code]["total_ratio"] += item.get("holding_ratio", 0)
                    stock_holdings[code]["institution_count"] += 1
            
            result = [
                s for s in stock_holdings.values()
                if s["total_ratio"] >= min_ratio
            ]
            result = sorted(result, key=lambda x: x["total_ratio"], reverse=True)[:limit]
        except Exception as e:
            logger.error(f"查找机构重仓股失败: {e}")
        
        return result
    
    def find_reducing_stocks(self, min_reduce_ratio: float = 20.0, limit: int = 20) -> List[Dict]:
        """
        查找机构减仓风险股
        
        Args:
            min_reduce_ratio: 最小减仓比例
            limit: 返回数量
        
        Returns:
            List[Dict]: 减仓股列表
        """
        result = []
        
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d")
            
            data = self.storage.query_institution_holding(None, start_date, end_date)
            
            stock_changes = {}
            for item in data:
                code = item.get("code", "")
                report_date = item.get("report_date", "")
                
                if code:
                    if code not in stock_changes:
                        stock_changes[code] = {
                            "code": code,
                            "name": item.get("name", ""),
                            "reports": {}
                        }
                    
                    if report_date not in stock_changes[code]["reports"]:
                        stock_changes[code]["reports"][report_date] = 0
                    stock_changes[code]["reports"][report_date] += item.get("holding_ratio", 0)
            
            for code, info in stock_changes.items():
                reports = sorted(info["reports"].items(), key=lambda x: x[0], reverse=True)
                
                if len(reports) >= 2:
                    current = reports[0][1]
                    previous = reports[1][1]
                    
                    if previous > 0:
                        change_pct = (current - previous) / previous * 100
                        
                        if change_pct <= -min_reduce_ratio:
                            info["change_ratio"] = round(change_pct, 2)
                            info["current_ratio"] = current
                            info["previous_ratio"] = previous
                            result.append(info)
            
            result = sorted(result, key=lambda x: x.get("change_ratio", 0))[:limit]
        except Exception as e:
            logger.error(f"查找机构减仓股失败: {e}")
        
        return result
    
    def close(self):
        """关闭资源"""
        self.storage.close()


institution_holding_analyzer = InstitutionHoldingAnalyzer()
