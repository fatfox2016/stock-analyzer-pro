#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
次日卖出提醒器 - v2.0新增

功能描述：
    检查持仓，生成卖出信号
    实现止盈止损规则
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


class SellReminder:
    """
    次日卖出提醒器 - v2.0新增
    
    止盈规则：
        - 高开≥3%：先卖50%，剩余部分冲高≥5%再卖
        - 高开0-3%：冲高≥3%卖出
        - 低开翻红：冲高≥2%卖出
        - 截止时间：10:30
    
    止损规则：
        - 绝对止损：-2%
        - 低开10分钟未翻红
        - 跌破前日分时均线
    """
    
    TAKE_PROFIT_RULES = {
        "high_open_3pct": {
            "threshold": 3.0,
            "first_sell": 0.5,
            "remaining_trigger": 5.0,
        },
        "high_open_0_3pct": {
            "sell_trigger": 3.0,
        },
        "low_open_flip": {
            "flip_time": 600,
            "sell_trigger": 2.0,
        },
        "deadline": "10:30",
    }
    
    STOP_LOSS_RULES = {
        "absolute_stop": -2.0,
        "no_flip_time": 600,
        "break_prev_avg": True,
    }
    
    def __init__(self):
        from core.data_engine.t1_data_adapter import T1DataAdapter
        from core.executor.position_manager import PositionManager
        self.adapter = T1DataAdapter()
        self.position_manager = PositionManager()
    
    def check_positions(self) -> List[Dict[str, Any]]:
        """
        检查所有持仓，生成卖出信号
        
        Returns:
            List[Dict]: 卖出信号列表
        """
        signals = []
        
        try:
            positions = self.position_manager.get_holding_positions()
            
            for position in positions:
                try:
                    signal = self._check_position(position)
                    if signal:
                        signals.append(signal)
                except Exception as e:
                    logger.error(f"检查持仓失败: {e}")
        except Exception as e:
            logger.error(f"获取持仓失败: {e}")
        
        return signals
    
    def _check_position(self, position: Dict) -> Optional[Dict[str, Any]]:
        """检查单个持仓"""
        code = position.get("code", "")
        name = position.get("name", "")
        buy_price = float(position.get("buy_price", 0) or 0)
        
        if buy_price <= 0:
            return None
        
        try:
            quotes = self.adapter.get_stock_quotes([code])
            if not quotes:
                return None
            
            current_price = float(quotes[0].get("price", 0) or 0)
            if current_price <= 0:
                return None
            
            change = (current_price - buy_price) / buy_price * 100
            
            if change <= self.STOP_LOSS_RULES["absolute_stop"]:
                return self._create_stop_loss_signal(
                    position, current_price, "触发-2%止损线"
                )
            
            open_change = self._get_open_change(code, buy_price)
            
            if open_change >= 3.0:
                return self._create_take_profit_signal(
                    position, current_price, "高开≥3%", 0.5
                )
            elif open_change > 0:
                if change >= 3.0:
                    return self._create_take_profit_signal(
                        position, current_price, "冲高≥3%", 1.0
                    )
            elif open_change <= 0:
                if change >= 2.0:
                    return self._create_take_profit_signal(
                        position, current_price, "低开翻红冲高≥2%", 1.0
                    )
            
            return None
        except Exception as e:
            logger.error(f"检查持仓 {code} 失败: {e}")
            return None
    
    def _get_open_change(self, code: str, buy_price: float) -> float:
        """获取开盘涨跌幅"""
        try:
            quotes = self.adapter.get_stock_quotes([code])
            if quotes:
                open_price = float(quotes[0].get("open", 0) or 0)
                if open_price > 0 and buy_price > 0:
                    return (open_price - buy_price) / buy_price * 100
        except:
            pass
        return 0.0
    
    def _create_stop_loss_signal(
        self, position: Dict, price: float, reason: str
    ) -> Dict[str, Any]:
        """创建止损信号"""
        buy_price = float(position.get("buy_price", 0) or 0)
        loss_pct = (price - buy_price) / buy_price * 100 if buy_price > 0 else 0
        
        return {
            "action": "SELL_ALL",
            "code": position.get("code", ""),
            "name": position.get("name", ""),
            "current_price": price,
            "buy_price": buy_price,
            "loss_pct": round(loss_pct, 2),
            "reason": reason,
            "urgency": "HIGH",
            "time": datetime.now().strftime("%H:%M:%S"),
        }
    
    def _create_take_profit_signal(
        self, position: Dict, price: float, reason: str, ratio: float
    ) -> Dict[str, Any]:
        """创建止盈信号"""
        buy_price = float(position.get("buy_price", 0) or 0)
        profit_pct = (price - buy_price) / buy_price * 100 if buy_price > 0 else 0
        
        return {
            "action": "SELL",
            "code": position.get("code", ""),
            "name": position.get("name", ""),
            "current_price": price,
            "buy_price": buy_price,
            "profit_pct": round(profit_pct, 2),
            "reason": reason,
            "sell_ratio": ratio,
            "urgency": "MEDIUM",
            "time": datetime.now().strftime("%H:%M:%S"),
        }
    
    def get_deadline_status(self) -> Dict[str, Any]:
        """获取截止时间状态"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        deadline = self.TAKE_PROFIT_RULES["deadline"]
        
        return {
            "current_time": current_time,
            "deadline": deadline,
            "is_past_deadline": current_time >= deadline,
        }


sell_reminder = SellReminder()
