#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大盘环境分析器 - v2.0新增

功能描述：
    分析大盘环境，判断是否可操作
    计算环境评分，生成环境评估报告
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class EnvironmentResult:
    """环境分析结果"""
    tradable: bool = False
    score: int = 0
    level: str = "stop"
    signals: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = ""
    
    @property
    def level_text(self) -> str:
        """环境等级文本"""
        level_map = {
            "excellent": "优秀",
            "good": "良好",
            "normal": "一般",
            "poor": "较差",
            "stop": "停止操作",
        }
        return level_map.get(self.level, "未知")
    
    @property
    def tradable_text(self) -> str:
        """操作建议文本"""
        if self.tradable:
            return "可操作"
        else:
            return "暂停操作"


class EnvironmentAnalyzer:
    """
    大盘环境分析器 - v2.0新增
    
    功能：
        1. 检查空仓信号（指数跳水、恐慌杀跌）
        2. 检查可操作条件（指数涨跌幅、上涨家数、跌停家数、北向资金）
        3. 计算环境评分（0-100分）
        4. 判断环境等级（excellent/good/normal/poor/stop）
    """
    
    TRADABLE_THRESHOLDS = {
        "index_change_min": -1.5,
        "up_count_min": 1500,
        "limit_down_max": 10,
        "north_outflow_max": 50,
    }
    
    STOP_SIGNALS = {
        "index_drop_max": -2.0,
        "down_count_max": 3000,
        "consecutive_stop_loss": 2,
    }
    
    LEVEL_THRESHOLDS = {
        "excellent": 80,
        "good": 60,
        "normal": 40,
        "poor": 20,
    }
    
    def __init__(self):
        from core.data_engine.t1_data_adapter import T1DataAdapter
        from core.executor.circuit_breaker import CircuitBreaker
        self.adapter = T1DataAdapter()
        self.circuit_breaker = CircuitBreaker()
    
    def analyze(self) -> EnvironmentResult:
        """
        分析大盘环境
        
        Returns:
            EnvironmentResult: 环境分析结果
        """
        result = EnvironmentResult()
        result.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        market_data = self._collect_market_data()
        result.data = market_data
        
        stop_signals = self._check_stop_signals(market_data)
        if stop_signals:
            result.tradable = False
            result.level = "stop"
            result.warnings = stop_signals
            result.score = 0
            return result
        
        tradable, signals = self._check_tradable_conditions(market_data)
        result.tradable = tradable
        result.signals = signals
        
        result.score = self._calculate_score(market_data)
        result.level = self._get_level(result.score)
        
        if self.circuit_breaker.check_triggered():
            result.tradable = False
            result.warnings.append("触发熔断机制，暂停操作")
        
        return result
    
    def _collect_market_data(self) -> Dict[str, Any]:
        """采集大盘数据"""
        data = {
            "indices": {},
            "breadth": {},
            "north_flow": {},
        }
        
        try:
            indices = self.adapter.get_index_data()
            data["indices"] = {
                "sh": {
                    "code": indices.get("sh").code if indices.get("sh") else "000001",
                    "name": indices.get("sh").name if indices.get("sh") else "上证指数",
                    "change_pct": indices.get("sh").change_pct if indices.get("sh") else 0,
                },
                "cy": {
                    "code": indices.get("cy").code if indices.get("cy") else "399006",
                    "name": indices.get("cy").name if indices.get("cy") else "创业板指",
                    "change_pct": indices.get("cy").change_pct if indices.get("cy") else 0,
                },
            }
        except Exception as e:
            logger.error(f"获取指数数据失败: {e}")
            data["indices"] = {
                "sh": {"code": "000001", "name": "上证指数", "change_pct": 0},
                "cy": {"code": "399006", "name": "创业板指", "change_pct": 0},
            }
        
        try:
            breadth = self.adapter.get_market_breadth()
            data["breadth"] = {
                "up_count": breadth.up_count,
                "down_count": breadth.down_count,
                "flat_count": breadth.flat_count,
                "limit_up": breadth.limit_up,
                "limit_down": breadth.limit_down,
                "limit_down_non_st": breadth.limit_down_non_st,
            }
        except Exception as e:
            logger.error(f"获取市场宽度失败: {e}")
            data["breadth"] = {
                "up_count": 0, "down_count": 0, "flat_count": 0,
                "limit_up": 0, "limit_down": 0, "limit_down_non_st": 0,
            }
        
        try:
            north = self.adapter.get_north_flow()
            data["north_flow"] = {
                "total_flow": north.total_flow,
                "sh_flow": north.sh_flow,
                "sz_flow": north.sz_flow,
            }
        except Exception as e:
            logger.error(f"获取北向资金失败: {e}")
            data["north_flow"] = {"total_flow": 0, "sh_flow": 0, "sz_flow": 0}
        
        return data
    
    def _check_stop_signals(self, data: Dict) -> List[str]:
        """检查空仓信号"""
        warnings = []
        
        sh_change = data["indices"]["sh"]["change_pct"]
        cy_change = data["indices"]["cy"]["change_pct"]
        
        if sh_change < self.STOP_SIGNALS["index_drop_max"] or \
           cy_change < self.STOP_SIGNALS["index_drop_max"]:
            warnings.append(f"指数跳水: 上证{sh_change}%, 创业板{cy_change}%")
        
        down_count = data["breadth"]["down_count"]
        if down_count > self.STOP_SIGNALS["down_count_max"]:
            warnings.append(f"恐慌杀跌: {down_count}只个股下跌")
        
        return warnings
    
    def _check_tradable_conditions(self, data: Dict) -> tuple:
        """检查可操作条件"""
        signals = []
        tradable = True
        
        sh_change = data["indices"]["sh"]["change_pct"]
        cy_change = data["indices"]["cy"]["change_pct"]
        
        if sh_change > self.TRADABLE_THRESHOLDS["index_change_min"] and \
           cy_change > self.TRADABLE_THRESHOLDS["index_change_min"]:
            signals.append(f"指数表现正常: 上证{sh_change}%, 创业板{cy_change}%")
        else:
            signals.append(f"指数偏弱: 上证{sh_change}%, 创业板{cy_change}%")
            tradable = False
        
        up_count = data["breadth"]["up_count"]
        if up_count >= self.TRADABLE_THRESHOLDS["up_count_min"]:
            signals.append(f"上涨家数{up_count}家，赚钱效应良好")
        else:
            signals.append(f"上涨家数仅{up_count}家，赚钱效应不足")
            tradable = False
        
        limit_down = data["breadth"]["limit_down_non_st"]
        if limit_down < self.TRADABLE_THRESHOLDS["limit_down_max"]:
            signals.append(f"跌停{limit_down}家，无恐慌情绪")
        else:
            signals.append(f"跌停{limit_down}家，需警惕风险")
        
        north_flow = data["north_flow"]["total_flow"]
        if north_flow > -self.TRADABLE_THRESHOLDS["north_outflow_max"]:
            if north_flow > 0:
                signals.append(f"北向资金净流入{north_flow:.2f}亿")
            else:
                signals.append(f"北向资金净流出{abs(north_flow):.2f}亿")
        else:
            signals.append(f"北向资金大幅流出{abs(north_flow):.2f}亿")
        
        return tradable, signals
    
    def _calculate_score(self, data: Dict) -> int:
        """计算环境评分"""
        score = 50
        
        sh_change = data["indices"]["sh"]["change_pct"]
        cy_change = data["indices"]["cy"]["change_pct"]
        avg_change = (sh_change + cy_change) / 2
        score += min(20, max(-20, avg_change * 10))
        
        up_count = data["breadth"]["up_count"]
        total = up_count + data["breadth"]["down_count"]
        up_ratio = up_count / total if total > 0 else 0
        score += int((up_ratio - 0.5) * 30)
        
        north_flow = data["north_flow"]["total_flow"]
        score += min(10, max(-10, north_flow))
        
        limit_down = data["breadth"]["limit_down_non_st"]
        score -= min(5, limit_down)
        
        return max(0, min(100, int(score)))
    
    def _get_level(self, score: int) -> str:
        """获取环境等级"""
        if score >= self.LEVEL_THRESHOLDS["excellent"]:
            return "excellent"
        elif score >= self.LEVEL_THRESHOLDS["good"]:
            return "good"
        elif score >= self.LEVEL_THRESHOLDS["normal"]:
            return "normal"
        elif score >= self.LEVEL_THRESHOLDS["poor"]:
            return "poor"
        else:
            return "stop"
    
    def quick_check(self) -> bool:
        """快速检查是否可操作"""
        result = self.analyze()
        return result.tradable


environment_analyzer = EnvironmentAnalyzer()
