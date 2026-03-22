#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
个股精准筛选器 - v2.0新增

功能描述：
    从热点板块中筛选符合条件的个股
    检查资金条件、量价条件、基本面条件
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class StockCandidate:
    """个股候选"""
    code: str
    name: str
    sector: str
    score: int = 0
    price: float = 0.0
    change: float = 0.0
    capital_inflow: float = 0.0
    inflow_ratio: float = 0.0
    float_cap: float = 0.0
    avg_price: float = 0.0
    buy_range: Dict[str, float] = field(default_factory=dict)
    signals: List[str] = field(default_factory=list)


class StockSelector:
    """
    个股精准筛选器 - v2.0新增
    
    筛选标准：
        资金条件：
            - 主力净流入≥3000万
            - 超大单+大单占比≥60%
            - 净流入占成交额比≥8%
        
        量价条件：
            - 涨幅在3%-8%区间
            - 在分时均线上方
            - 量能放大≥1.2倍
        
        基本面条件：
            - 流通市值30-500亿
            - 非ST股
            - 无风险事件
            - 非高位连板
    """
    
    CAPITAL_CRITERIA = {
        "main_inflow_min": 3000,
        "big_ratio_min": 0.6,
        "inflow_ratio_min": 0.08,
    }
    
    PRICE_CRITERIA = {
        "change_min": 3.0,
        "change_max": 8.0,
        "volume_increase_min": 1.2,
    }
    
    FUNDAMENTAL_CRITERIA = {
        "float_cap_min": 30,
        "float_cap_max": 500,
    }
    
    def __init__(self):
        from core.data_engine.t1_data_adapter import T1DataAdapter
        self.adapter = T1DataAdapter()
    
    def select(self, hot_sectors: List[Any]) -> List[StockCandidate]:
        """
        从热点板块中筛选个股
        
        Args:
            hot_sectors: 热点板块列表
        
        Returns:
            List[StockCandidate]: 筛选后的个股列表
        """
        candidates = []
        
        for sector in hot_sectors:
            stocks = self._get_sector_stocks(sector)
            for stock in stocks:
                if self._check_all_criteria(stock):
                    candidate = self._build_candidate(stock, sector)
                    candidates.append(candidate)
        
        candidates.sort(key=lambda x: x.score, reverse=True)
        
        return candidates[:10]
    
    def _get_sector_stocks(self, sector: Any) -> List[Dict[str, Any]]:
        """获取板块内个股"""
        stocks = []
        
        try:
            from core.data_engine.miaoxiang import MiaoxiangCollector
            miaoxiang = MiaoxiangCollector()
            sector_stocks = miaoxiang.get_sector_stocks(sector.code if hasattr(sector, 'code') else sector.get('code', ''))
            
            if sector_stocks:
                for s in sector_stocks[:50]:
                    stocks.append({
                        "code": s.get("code", ""),
                        "name": s.get("name", ""),
                        "price": float(s.get("price", 0) or 0),
                        "change": float(s.get("change", 0) or 0),
                        "volume_ratio": float(s.get("volume_ratio", 1) or 1),
                        "float_cap": float(s.get("float_cap", 0) or 0),
                        "sector": sector.name if hasattr(sector, 'name') else sector.get('name', ''),
                    })
        except Exception as e:
            logger.error(f"获取板块个股失败: {e}")
        
        return stocks
    
    def _check_all_criteria(self, stock: Dict) -> bool:
        """检查所有筛选条件"""
        if not self._check_capital_criteria(stock):
            return False
        
        if not self._check_price_criteria(stock):
            return False
        
        if not self._check_fundamental_criteria(stock):
            return False
        
        if self._check_tail_pump(stock):
            return False
        
        code = stock.get("code", "")
        
        if not self._check_capital_continuity(code):
            logger.info(f"股票 {code} 资金流入持续性检查失败")
            return False
        
        if not self._check_intraday_trend(code):
            logger.info(f"股票 {code} 分时走势健康度检查失败")
            return False
        
        if not self._check_volume_expansion(code):
            logger.info(f"股票 {code} 量能放大检查失败")
            return False
        
        if not self._check_high_position(code):
            logger.info(f"股票 {code} 高位连板过滤")
            return False
        
        is_safe, risks = self._check_risk_zone(code)
        if not is_safe:
            logger.info(f"股票 {code} 雷区过滤: {risks}")
            return False
        
        return True
    
    def _check_capital_continuity(self, stock_code: str) -> bool:
        """
        检查资金流入是否为全天持续
        
        要求：
        - 资金流入为全天持续净流入
        - 非尾盘最后10分钟突然流入（占比<30%）
        - 分时资金曲线平稳向上，无大幅流出跳水
        """
        try:
            intraday_flow = self.adapter.get_intraday_capital_flow(stock_code)
            
            if not intraday_flow or len(intraday_flow) < 10:
                return True
            
            total_flow = sum(intraday_flow)
            if total_flow <= 0:
                return False
            
            last_10min_flow = intraday_flow[-10:] if len(intraday_flow) >= 10 else intraday_flow[-len(intraday_flow):]
            last_10min_total = sum(last_10min_flow)
            
            if abs(last_10min_total) / abs(total_flow) > 0.3:
                logger.warning(f"股票 {stock_code} 尾盘资金异常流入，可能为做线")
                return False
            
            for i, flow in enumerate(intraday_flow):
                if flow < -500:
                    logger.warning(f"股票 {stock_code} 第{i}分钟资金大幅流出")
                    return False
            
            return True
        except Exception as e:
            logger.error(f"检查资金持续性失败 {stock_code}: {e}")
            return True
    
    def _check_intraday_trend(self, stock_code: str) -> bool:
        """
        检查分时走势是否健康
        
        要求：
        - 全天在分时均线上方运行（>70%时间）
        - 回调从未有效跌破分时均线
        - 尾盘无放量跳水
        """
        try:
            intraday = self.adapter.get_intraday_data(stock_code)
            
            if not intraday or len(intraday) < 10:
                return True
            
            prices = [d.get("price", 0) for d in intraday]
            volumes = [d.get("volume", 0) for d in intraday]
            
            if not prices or sum(prices) == 0:
                return True
            
            avg_price = sum(prices) / len(prices)
            
            below_avg_count = sum(1 for p in prices if p > 0 and p < avg_price)
            
            if below_avg_count / len(prices) > 0.3:
                return False
            
            if volumes and len(volumes) >= 10:
                avg_volume = sum(volumes) / len(volumes)
                last_10min_prices = prices[-10:] if len(prices) >= 10 else prices
                last_10min_volumes = volumes[-10:] if len(volumes) >= 10 else volumes
                
                for price, volume in zip(last_10min_prices, last_10min_volumes):
                    if price < avg_price and volume > avg_volume * 2:
                        logger.warning(f"股票 {stock_code} 尾盘放量跳水")
                        return False
            
            return True
        except Exception as e:
            logger.error(f"检查分时走势失败 {stock_code}: {e}")
            return True
    
    def _check_volume_expansion(self, stock_code: str) -> bool:
        """
        检查量能是否配合
        
        要求：
        - 当日成交量较前5日日均放大≥20%
        """
        try:
            today_volume = self.adapter.get_today_volume(stock_code)
            avg_5d_volume = self.adapter.get_avg_volume(stock_code, days=5)
            
            if avg_5d_volume == 0:
                return True
            
            expansion_ratio = (today_volume - avg_5d_volume) / avg_5d_volume
            
            return expansion_ratio >= 0.2
        except Exception as e:
            logger.error(f"检查量能放大失败 {stock_code}: {e}")
            return True
    
    def _check_high_position(self, stock_code: str) -> bool:
        """
        检查是否为高位连板股
        
        排除：
        - 近3天有2个及以上涨停
        """
        try:
            limit_up_days = self.adapter.get_limit_up_days(stock_code, days=3)
            return limit_up_days < 2
        except Exception as e:
            logger.error(f"检查高位连板失败 {stock_code}: {e}")
            return True
    
    def _check_risk_zone(self, stock_code: str) -> tuple[bool, List[str]]:
        """
        检查是否处于雷区
        
        排除：
        - ST/*ST股票
        - 近1个月有大额解禁（>1亿）
        - 近3天有业绩暴雷/监管问询/大股东减持公告
        """
        risks: List[str] = []
        
        try:
            stock_info = self.adapter.get_stock_info(stock_code)
            if stock_info.get("is_st", False):
                risks.append("ST股票")
            
            unlock_info = self.adapter.get_unlock_info(stock_code, days=30)
            if unlock_info and unlock_info.get("amount", 0) > 1e8:
                risks.append(f"近30天有{unlock_info['amount']/1e8:.2f}亿解禁")
            
            announcements = self.adapter.get_announcements(stock_code, days=3)
            for ann in announcements:
                title = ann.get("title", "")
                if "业绩暴雷" in title or "亏损" in title:
                    risks.append("近3天有业绩暴雷公告")
                if "问询" in title or "监管" in title:
                    risks.append("近3天有监管问询")
                if "减持" in title:
                    risks.append("近3天有大股东减持公告")
        except Exception as e:
            logger.error(f"检查雷区失败 {stock_code}: {e}")
        
        return len(risks) == 0, risks
    
    def _check_capital_criteria(self, stock: Dict) -> bool:
        """检查资金条件"""
        code = stock.get("code", "")
        
        try:
            flow = self.adapter.get_stock_capital_detail(code)
            if not flow:
                return False
            
            if flow.main_net < self.CAPITAL_CRITERIA["main_inflow_min"]:
                return False
            
            if flow.big_ratio < self.CAPITAL_CRITERIA["big_ratio_min"]:
                return False
            
            if flow.inflow_ratio < self.CAPITAL_CRITERIA["inflow_ratio_min"]:
                return False
            
            stock["capital_flow"] = flow
            return True
        except Exception as e:
            logger.error(f"检查资金条件失败 {code}: {e}")
            return False
    
    def _check_price_criteria(self, stock: Dict) -> bool:
        """检查量价条件"""
        change = stock.get("change", 0)
        
        if change < self.PRICE_CRITERIA["change_min"] or \
           change > self.PRICE_CRITERIA["change_max"]:
            return False
        
        code = stock.get("code", "")
        
        try:
            position = self.adapter.check_price_position(code)
            if not position.get("above_avg", True):
                return False
            
            stock["avg_price"] = position.get("avg", 0)
            stock["buy_price_max"] = position.get("buy_price_max", 0)
            return True
        except Exception as e:
            logger.error(f"检查量价条件失败 {code}: {e}")
            return True
    
    def _check_fundamental_criteria(self, stock: Dict) -> bool:
        """检查基本面条件"""
        code = stock.get("code", "")
        
        try:
            info = self.adapter.get_stock_info(code)
            
            if info.get("is_st", False):
                return False
            
            float_cap = stock.get("float_cap", 0)
            if float_cap > 0:
                if float_cap < self.FUNDAMENTAL_CRITERIA["float_cap_min"] or \
                   float_cap > self.FUNDAMENTAL_CRITERIA["float_cap_max"]:
                    return False
            
            return True
        except Exception as e:
            logger.error(f"检查基本面条件失败 {code}: {e}")
            return True
    
    def _check_tail_pump(self, stock: Dict) -> bool:
        """检查尾盘诱多"""
        code = stock.get("code", "")
        
        try:
            result = self.adapter.check_tail_pump(code)
            return result.get("is_tail_pump", False)
        except Exception as e:
            logger.error(f"检查尾盘诱多失败 {code}: {e}")
            return False
    
    def _build_candidate(self, stock: Dict, sector: Any) -> StockCandidate:
        """构建候选个股"""
        flow = stock.get("capital_flow")
        sector_name = sector.name if hasattr(sector, 'name') else sector.get('name', '')
        sector_score = sector.score if hasattr(sector, 'score') else sector.get('score', 0)
        
        score = self._calculate_score(stock, flow, sector_score)
        signals = self._get_signals(stock, flow)
        
        return StockCandidate(
            code=stock.get("code", ""),
            name=stock.get("name", ""),
            sector=sector_name,
            score=score,
            price=stock.get("price", 0),
            change=stock.get("change", 0),
            capital_inflow=flow.main_net if flow else 0,
            inflow_ratio=flow.inflow_ratio if flow else 0,
            float_cap=stock.get("float_cap", 0),
            avg_price=stock.get("avg_price", 0),
            buy_range={
                "min": stock.get("avg_price", 0),
                "max": stock.get("buy_price_max", 0),
            },
            signals=signals,
        )
    
    def _calculate_score(self, stock: Dict, flow: Any, sector_score: int) -> int:
        """计算个股得分"""
        score = 0
        
        if flow:
            if flow.main_net >= 10000:
                score += 40
            elif flow.main_net >= 5000:
                score += 30
            elif flow.main_net >= 3000:
                score += 20
            
            if flow.big_ratio >= 0.8:
                score += 20
            elif flow.big_ratio >= 0.7:
                score += 15
            elif flow.big_ratio >= 0.6:
                score += 10
        
        change = stock.get("change", 0)
        if 4 <= change <= 6:
            score += 20
        elif 3 <= change < 4 or 6 < change <= 8:
            score += 15
        
        score += int(sector_score * 0.2)
        
        return score
    
    def _get_signals(self, stock: Dict, flow: Any) -> List[str]:
        """获取信号列表"""
        signals = []
        
        if flow:
            signals.append(f"主力净流入{flow.main_net:.0f}万(占比{flow.inflow_ratio*100:.1f}%)")
        
        signals.append(f"涨幅{stock.get('change', 0):.2f}%，在3%-8%区间")
        signals.append(f"全天在分时均线上方")
        
        volume_ratio = stock.get("volume_ratio", 1)
        signals.append(f"量能放大{volume_ratio*100:.0f}%")
        
        float_cap = stock.get("float_cap", 0)
        if float_cap > 0:
            signals.append(f"流通市值{float_cap:.0f}亿")
        
        return signals
    
    def get_top_stocks(self, top_n: int = 5) -> List[Dict[str, Any]]:
        """
        获取热门个股（简化接口）
        
        Args:
            top_n: 返回前N只个股
        
        Returns:
            List[Dict]: 个股列表
        """
        from core.analyzer.sector.hot_sector_filter import hot_sector_filter
        
        sectors = hot_sector_filter.filter()
        if not sectors:
            return []
        
        candidates = self.select(sectors)
        result = []
        
        for c in candidates[:top_n]:
            result.append({
                "code": c.code,
                "name": c.name,
                "sector": c.sector,
                "score": c.score,
                "price": c.price,
                "change": c.change,
                "capital_inflow": c.capital_inflow,
                "inflow_ratio": c.inflow_ratio,
                "buy_range": c.buy_range,
                "signals": c.signals,
            })
        
        return result


stock_selector = StockSelector()
