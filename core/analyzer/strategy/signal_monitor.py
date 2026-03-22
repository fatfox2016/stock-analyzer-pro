#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
尾盘信号监控器 - v2.0新增

功能描述：
    在买入窗口（14:50-14:57）监控候选个股
    生成买入信号
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


class SignalMonitor:
    """
    尾盘信号监控器 - v2.0新增
    
    时间窗口：
        - 观察期：14:30-14:50
        - 买入期：14:50-14:57
    
    价格规则：
        - 最高买入价不超过均线上方1%
        - 跌破均线后30秒未恢复则放弃
    """
    
    TIME_WINDOWS = {
        "observe_start": "14:30",
        "observe_end": "14:50",
        "buy_start": "14:50",
        "buy_end": "14:57",
    }
    
    PRICE_RULES = {
        "max_above_avg": 0.01,
        "break_avg_timeout": 30,
    }
    
    def __init__(self):
        from core.data_engine.t1_data_adapter import T1DataAdapter
        self.adapter = T1DataAdapter()
    
    def monitor(self, candidates: List[Any]) -> List[Dict[str, Any]]:
        """
        监控候选个股，生成买入信号
        
        Args:
            candidates: 候选个股列表
        
        Returns:
            List[Dict]: 买入信号列表
        """
        signals = []
        
        if not self._is_in_buy_window():
            logger.info("当前不在买入窗口，跳过信号生成")
            return signals
        
        for candidate in candidates:
            try:
                signal = self._generate_signal(candidate)
                if signal:
                    signals.append(signal)
            except Exception as e:
                logger.error(f"生成信号失败: {e}")
        
        return signals
    
    def _generate_signal(self, candidate: Any) -> Optional[Dict[str, Any]]:
        """生成买入信号"""
        now = datetime.now()
        current_time = now.strftime("%H:%M:%S")
        
        code = candidate.code if hasattr(candidate, 'code') else candidate.get('code', '')
        name = candidate.name if hasattr(candidate, 'name') else candidate.get('name', '')
        sector = candidate.sector if hasattr(candidate, 'sector') else candidate.get('sector', '')
        score = candidate.score if hasattr(candidate, 'score') else candidate.get('score', 0)
        
        try:
            position = self.adapter.check_price_position(code)
            
            current_price = position.get("current", 0)
            avg_price = position.get("avg", 0)
            
            if avg_price <= 0:
                return None
            
            max_buy_price = avg_price * (1 + self.PRICE_RULES["max_above_avg"])
            
            if current_price > max_buy_price:
                logger.info(f"{code} 价格过高，跳过: {current_price} > {max_buy_price:.2f}")
                return None
            
            if current_price < avg_price:
                logger.info(f"{code} 价格低于均线，跳过: {current_price} < {avg_price}")
                return None
            
            return {
                "action": "BUY",
                "code": code,
                "name": name,
                "current_price": current_price,
                "avg_price": avg_price,
                "buy_price_max": round(max_buy_price, 2),
                "sector": sector,
                "confidence": score,
                "time": current_time,
            }
        except Exception as e:
            logger.error(f"生成买入信号失败 {code}: {e}")
            return None
    
    def _is_in_buy_window(self) -> bool:
        """检查是否在买入窗口"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        return self.TIME_WINDOWS["buy_start"] <= current_time <= self.TIME_WINDOWS["buy_end"]
    
    def _is_in_observe_window(self) -> bool:
        """检查是否在观察窗口"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        return self.TIME_WINDOWS["observe_start"] <= current_time <= self.TIME_WINDOWS["observe_end"]
    
    def get_time_status(self) -> Dict[str, Any]:
        """获取时间状态"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        
        return {
            "current_time": current_time,
            "in_observe_window": self._is_in_observe_window(),
            "in_buy_window": self._is_in_buy_window(),
            "observe_start": self.TIME_WINDOWS["observe_start"],
            "observe_end": self.TIME_WINDOWS["observe_end"],
            "buy_start": self.TIME_WINDOWS["buy_start"],
            "buy_end": self.TIME_WINDOWS["buy_end"],
        }


signal_monitor = SignalMonitor()
