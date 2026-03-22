#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资金流向回溯分析模块 - v2.1新增

功能描述：
    分析个股/板块资金流向的历史趋势
    识别资金持续流入/流出的关键节点
    T+1策略回测
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """回测结果"""
    strategy_name: str = "t1"
    start_date: str = ""
    end_date: str = ""
    win_rate: float = 0.0
    avg_profit_pct: float = 0.0
    max_drawdown: float = 0.0
    trade_count: int = 0
    profit_trades: int = 0
    loss_trades: int = 0
    total_return_pct: float = 0.0
    sharpe_ratio: float = 0.0
    max_consecutive_loss: int = 0
    avg_hold_days: float = 0.0
    config: Dict = field(default_factory=dict)
    trades: List[Dict] = field(default_factory=list)


class FundFlowBacktest:
    """
    资金流向回溯分析器 - v2.1新增
    
    功能：
        1. 分析个股/板块资金流向历史趋势
        2. 识别资金持续流入/流出的关键节点
        3. T+1策略回测
    """
    
    DEFAULT_CONFIG = {
        "main_inflow_min": 3000,
        "change_min": 3.0,
        "change_max": 8.0,
        "stop_loss_pct": -2.0,
        "take_profit_pct": 3.0,
        "max_hold_days": 1,
        "position_size": 0.2,
        "enable_risk_control": True,
        "consecutive_loss_limit": 2,
    }
    
    def __init__(self, config: Dict = None):
        from core.storage.history_storage import HistoryStorage
        self.storage = HistoryStorage()
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
    
    def backtest_t1_strategy(
        self,
        start_date: str,
        end_date: str,
        sector_filter: List[str] = None,
        risk_control: bool = True
    ) -> BacktestResult:
        """
        T+1策略回测
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            sector_filter: 板块筛选列表
            risk_control: 是否启用风控
        
        Returns:
            BacktestResult: 回测结果
        """
        result = BacktestResult(
            strategy_name="t1",
            start_date=start_date,
            end_date=end_date,
            config={"risk_control": risk_control, "sector_filter": sector_filter}
        )
        
        try:
            trades = self._simulate_trades(start_date, end_date, sector_filter, risk_control)
            
            if trades:
                result.trades = trades
                result.trade_count = len(trades)
                result.profit_trades = sum(1 for t in trades if t.get("profit_pct", 0) > 0)
                result.loss_trades = sum(1 for t in trades if t.get("profit_pct", 0) <= 0)
                
                if result.trade_count > 0:
                    result.win_rate = result.profit_trades / result.trade_count
                
                profits = [t.get("profit_pct", 0) for t in trades]
                result.avg_profit_pct = sum(profits) / len(profits) if profits else 0
                
                cumulative = 0
                max_cumulative = 0
                max_drawdown = 0
                
                for p in profits:
                    cumulative += p
                    if cumulative > max_cumulative:
                        max_cumulative = cumulative
                    drawdown = max_cumulative - cumulative
                    if drawdown > max_drawdown:
                        max_drawdown = drawdown
                
                result.max_drawdown = max_drawdown
                result.total_return_pct = cumulative
                
                hold_days = [t.get("hold_days", 1) for t in trades]
                result.avg_hold_days = sum(hold_days) / len(hold_days) if hold_days else 0
                
                if result.avg_profit_pct > 0:
                    result.sharpe_ratio = result.avg_profit_pct / (result.max_drawdown + 0.01)
                
                self.storage.insert_backtest_result({
                    "strategy_name": result.strategy_name,
                    "start_date": result.start_date,
                    "end_date": result.end_date,
                    "win_rate": result.win_rate,
                    "avg_profit_pct": result.avg_profit_pct,
                    "max_drawdown": result.max_drawdown,
                    "trade_count": result.trade_count,
                    "profit_trades": result.profit_trades,
                    "loss_trades": result.loss_trades,
                    "total_return_pct": result.total_return_pct,
                    "sharpe_ratio": result.sharpe_ratio,
                    "config": result.config
                }, trades)
        except Exception as e:
            logger.error(f"T+1策略回测失败: {e}")
        
        return result
    
    def _simulate_trades(
        self,
        start_date: str,
        end_date: str,
        sector_filter: List[str],
        risk_control: bool
    ) -> List[Dict]:
        """模拟交易"""
        trades = []
        
        try:
            from core.data_engine.collectors import DataCollectorManager
            collector = DataCollectorManager()
            
            current_date = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            
            consecutive_losses = 0
            is_suspended = False
            suspend_until = None
            
            while current_date <= end:
                date_str = current_date.strftime("%Y-%m-%d")
                
                if current_date.weekday() < 5:
                    if risk_control and is_suspended:
                        if suspend_until and current_date >= suspend_until:
                            is_suspended = False
                            consecutive_losses = 0
                    else:
                        signals = self._generate_signals(collector, date_str, sector_filter)
                        
                        for signal in signals:
                            trade = self._execute_trade(collector, signal, date_str)
                            
                            if trade:
                                trades.append(trade)
                                
                                if trade.get("profit_pct", 0) <= 0:
                                    consecutive_losses += 1
                                    
                                    if risk_control and consecutive_losses >= self.config["consecutive_loss_limit"]:
                                        is_suspended = True
                                        suspend_until = current_date + timedelta(days=1)
                                        logger.warning(f"触发熔断，暂停交易至{suspend_until}")
                                else:
                                    consecutive_losses = 0
                
                current_date += timedelta(days=1)
            
            collector.close()
        except Exception as e:
            logger.error(f"模拟交易失败: {e}")
        
        return trades
    
    def _generate_signals(self, collector, date_str: str, sector_filter: List[str]) -> List[Dict]:
        """生成买入信号"""
        signals = []
        
        try:
            limit_ups = collector.scan_limit_up()
            
            for stock in limit_ups[:10]:
                code = stock.get("code", "")
                name = stock.get("name", "")
                change = stock.get("chg_pct", 0)
                
                if self.config["change_min"] <= change <= self.config["change_max"]:
                    signals.append({
                        "code": code,
                        "name": name,
                        "date": date_str,
                        "change": change
                    })
        except Exception as e:
            logger.error(f"生成信号失败: {e}")
        
        return signals
    
    def _execute_trade(self, collector, signal: Dict, date_str: str) -> Optional[Dict]:
        """执行交易"""
        try:
            code = signal.get("code", "")
            
            buy_price = self._get_next_day_open(collector, code, date_str)
            
            if not buy_price:
                return None
            
            sell_price, sell_date = self._get_sell_price(collector, code, buy_price, date_str)
            
            if not sell_price:
                return None
            
            profit_pct = (sell_price - buy_price) / buy_price * 100
            
            return {
                "trade_date": date_str,
                "code": code,
                "name": signal.get("name", ""),
                "action": "BUY",
                "buy_price": buy_price,
                "sell_price": sell_price,
                "profit_pct": round(profit_pct, 2),
                "hold_days": 1,
                "reason": f"涨停板买入，{date_str}买入，{sell_date}卖出"
            }
        except Exception as e:
            logger.error(f"执行交易失败: {e}")
            return None
    
    def _get_next_day_open(self, collector, code: str, date_str: str) -> Optional[float]:
        """获取次日开盘价"""
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d")
            next_day = date + timedelta(days=1)
            
            while next_day.weekday() >= 5:
                next_day += timedelta(days=1)
            
            next_day_str = next_day.strftime("%Y-%m-%d")
            
            klines = collector.get_kline("auto", code, "day", 5)
            
            if klines:
                return float(klines[-1].get("open", 0) or 0)
        except Exception as e:
            logger.error(f"获取次日开盘价失败: {e}")
        
        return None
    
    def _get_sell_price(self, collector, code: str, buy_price: float, date_str: str) -> Tuple[Optional[float], Optional[str]]:
        """获取卖出价格"""
        try:
            klines = collector.get_kline("auto", code, "day", 5)
            
            if klines:
                for kline in klines:
                    high = float(kline.get("high", 0) or 0)
                    low = float(kline.get("low", 0) or 0)
                    close = float(kline.get("close", 0) or 0)
                    
                    take_profit_price = buy_price * (1 + self.config["take_profit_pct"] / 100)
                    stop_loss_price = buy_price * (1 + self.config["stop_loss_pct"] / 100)
                    
                    if high >= take_profit_price:
                        return take_profit_price, kline.get("date", "")
                    
                    if low <= stop_loss_price:
                        return stop_loss_price, kline.get("date", "")
                    
                    return close, kline.get("date", "")
        except Exception as e:
            logger.error(f"获取卖出价格失败: {e}")
        
        return None, None
    
    def analyze_fund_flow_trend(self, code: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        分析资金流向趋势
        
        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            Dict: 趋势分析结果
        """
        result = {
            "code": code,
            "start_date": start_date,
            "end_date": end_date,
            "total_main_inflow": 0,
            "avg_main_inflow": 0,
            "inflow_days": 0,
            "outflow_days": 0,
            "continuous_inflow_max": 0,
            "continuous_outflow_max": 0,
            "trend": "neutral",
            "key_dates": []
        }
        
        try:
            data = self.storage.query_fund_flow(code, start_date, end_date)
            
            if data:
                main_inflows = [d.get("main_inflow", 0) for d in data]
                
                result["total_main_inflow"] = round(sum(main_inflows), 2)
                result["avg_main_inflow"] = round(sum(main_inflows) / len(main_inflows), 2)
                result["inflow_days"] = sum(1 for x in main_inflows if x > 0)
                result["outflow_days"] = sum(1 for x in main_inflows if x < 0)
                
                continuous_inflow = 0
                continuous_outflow = 0
                max_inflow = 0
                max_outflow = 0
                
                for x in main_inflows:
                    if x > 0:
                        continuous_inflow += 1
                        continuous_outflow = 0
                        max_inflow = max(max_inflow, continuous_inflow)
                    else:
                        continuous_outflow += 1
                        continuous_inflow = 0
                        max_outflow = max(max_outflow, continuous_outflow)
                
                result["continuous_inflow_max"] = max_inflow
                result["continuous_outflow_max"] = max_outflow
                
                if result["total_main_inflow"] > 0:
                    result["trend"] = "inflow"
                elif result["total_main_inflow"] < 0:
                    result["trend"] = "outflow"
                
                sorted_data = sorted(data, key=lambda x: abs(x.get("main_inflow", 0)), reverse=True)
                result["key_dates"] = [
                    {"date": d.get("date"), "main_inflow": d.get("main_inflow")}
                    for d in sorted_data[:5]
                ]
        except Exception as e:
            logger.error(f"分析资金流向趋势失败: {e}")
        
        return result
    
    def close(self):
        """关闭资源"""
        self.storage.close()


fund_flow_backtest = FundFlowBacktest()
