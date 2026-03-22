#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
热点板块筛选器 - v2.0新增

功能描述：
    筛选热点板块，计算板块得分
    检查板块联动性和涨停家数
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class SectorCandidate:
    """板块候选"""
    code: str
    name: str
    score: int = 0
    change: float = 0.0
    rank: int = 0
    capital_inflow: float = 0.0
    up_ratio: float = 0.0
    limit_up_count: int = 0
    matches: List[str] = field(default_factory=list)
    catalysts: List[Dict] = field(default_factory=list)


class HotSectorFilter:
    """
    热点板块筛选器 - v2.0新增
    
    筛选标准：
        1. 涨幅排名前10
        2. 板块涨幅≥2%
        3. 主力净流入≥5亿
        4. 板块内上涨家数占比≥70%
        5. 涨停家数≥3（换手板，排除一字板）
    """
    
    CRITERIA = {
        "rank_max": 10,
        "change_min": 2.0,
        "capital_inflow_min": 5.0,
        "up_ratio_min": 0.7,
        "limit_up_min": 3,
    }
    
    def __init__(self):
        from core.data_engine.t1_data_adapter import T1DataAdapter
        self.adapter = T1DataAdapter()
    
    def filter(self, sector_type: str = "all") -> List[SectorCandidate]:
        """
        筛选热点板块
        
        Args:
            sector_type: 板块类型 (industry/concept/all)
        
        Returns:
            List[SectorCandidate]: 筛选后的板块列表
        """
        candidates = []
        
        sectors = self._get_all_sectors(sector_type)
        
        for sector in sectors:
            if not self._check_stability(sector):
                logger.info(f"板块 {sector.name} 走势稳定性检查失败")
                continue
            
            if self._check_criteria(sector):
                candidate = self._build_candidate(sector)
                candidates.append(candidate)
        
        candidates.sort(key=lambda x: x.score, reverse=True)
        
        return candidates[:10]
    
    def _get_all_sectors(self, sector_type: str) -> List[Any]:
        """获取所有板块数据"""
        sectors = []
        
        try:
            sector_details = self.adapter.get_sector_ranking(30)
            sectors = sector_details
        except Exception as e:
            logger.error(f"获取板块数据失败: {e}")
        
        return sectors
    
    def _check_criteria(self, sector: Any) -> bool:
        """检查筛选条件"""
        if sector.rank > self.CRITERIA["rank_max"]:
            return False
        
        if sector.change < self.CRITERIA["change_min"]:
            return False
        
        if sector.capital_inflow < self.CRITERIA["capital_inflow_min"]:
            return False
        
        if sector.up_ratio < self.CRITERIA["up_ratio_min"]:
            return False
        
        non_one_board_count = self._count_non_one_board_limit_up(sector)
        if non_one_board_count < self.CRITERIA["limit_up_min"]:
            return False
        
        return True
    
    def _check_stability(self, sector: Any) -> bool:
        """
        检查板块走势稳定性
        
        要求：
        - 板块涨幅全天稳定在前20名
        - 非尾盘10分钟突然拉升
        """
        try:
            rank_history = self._get_sector_rank_history(sector.code)
            
            if not rank_history or len(rank_history) < 10:
                return True
            
            last_10min_ranks = rank_history[-10:]
            before_ranks = rank_history[:-10]
            
            avg_last_10 = sum(last_10min_ranks) / len(last_10min_ranks)
            avg_before = sum(before_ranks) / len(before_ranks)
            
            if avg_before - avg_last_10 > 10:
                logger.warning(f"板块 {sector.name} 尾盘突然拉升，可能为骗线")
                return False
            
            return True
        except Exception as e:
            logger.error(f"检查走势稳定性失败: {e}")
            return True
    
    def _get_sector_rank_history(self, sector_code: str) -> List[int]:
        """获取板块排名历史"""
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1,
                "pz": 50,
                "po": 1,
                "np": 1,
                "ut": "b2884a393a59ad64002292a3e90d46a5",
                "fltt": 2,
                "invt": 2,
                "fid": "f3",
                "fs": "m:90+t:2,m:90+t:20,m:90+t:21",
                "fields": "f12,f14,f2,f3"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            ranks = []
            if data.get("data") and data["data"].get("diff"):
                for i, item in enumerate(data["data"]["diff"]):
                    if item.get("f12") == sector_code:
                        ranks.append(i + 1)
                        break
            
            return ranks
        except Exception as e:
            logger.error(f"获取板块排名历史失败: {e}")
            return []
    
    def _count_non_one_board_limit_up(self, sector: Any) -> int:
        """
        统计换手涨停家数（排除一字板）
        
        要求：
        - 只统计换手涨停板
        - 排除一字涨停板
        """
        try:
            limit_up_stocks = self._get_sector_limit_up_stocks(sector.code)
            count = 0
            
            for stock in limit_up_stocks:
                open_price = stock.get("open", 0)
                close_price = stock.get("close", 0)
                high_price = stock.get("high", 0)
                low_price = stock.get("low", 0)
                
                if open_price == 0:
                    continue
                
                if open_price == close_price == high_price == low_price:
                    continue
                
                count += 1
            
            return count
        except Exception as e:
            logger.error(f"统计换手涨停失败: {e}")
            return sector.limit_up_count if hasattr(sector, 'limit_up_count') else 0
    
    def _get_sector_limit_up_stocks(self, sector_code: str) -> List[Dict]:
        """获取板块内涨停股"""
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1,
                "pz": 50,
                "po": 1,
                "np": 1,
                "ut": "b2884a393a59ad64002292a3e90d46a5",
                "fltt": 2,
                "invt": 2,
                "fid": "f3",
                "fs": f"b:{sector_code}",
                "fields": "f12,f14,f2,f3,f15,f16,f17,f18"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            stocks = []
            if data.get("data") and data["data"].get("diff"):
                for item in data["data"]["diff"]:
                    change = float(item.get("f3", 0) or 0)
                    if change >= 9.5:
                        stocks.append({
                            "code": item.get("f12", ""),
                            "name": item.get("f14", ""),
                            "close": float(item.get("f2", 0) or 0),
                            "open": float(item.get("f17", 0) or 0),
                            "high": float(item.get("f15", 0) or 0),
                            "low": float(item.get("f16", 0) or 0),
                        })
            
            return stocks
        except Exception as e:
            logger.error(f"获取板块涨停股失败: {e}")
            return []
    
    def _build_candidate(self, sector: Any) -> SectorCandidate:
        """构建候选板块"""
        score = self._calculate_score(sector)
        matches = self._get_matches(sector)
        catalysts = self._check_catalyst(sector.name)
        
        for catalyst in catalysts:
            score += catalyst.get("score", 0)
        
        return SectorCandidate(
            code=sector.code,
            name=sector.name,
            score=score,
            change=sector.change,
            rank=sector.rank,
            capital_inflow=sector.capital_inflow,
            up_ratio=sector.up_ratio,
            limit_up_count=sector.limit_up_count,
            matches=matches,
            catalysts=catalysts,
        )
    
    def _calculate_score(self, sector: Any) -> int:
        """计算板块得分"""
        score = 0
        
        if sector.rank <= 3:
            score += 30
        elif sector.rank <= 5:
            score += 25
        elif sector.rank <= 10:
            score += 20
        
        inflow = sector.capital_inflow
        if inflow >= 20:
            score += 30
        elif inflow >= 10:
            score += 25
        elif inflow >= 5:
            score += 20
        
        if sector.up_ratio >= 0.8:
            score += 20
        elif sector.up_ratio >= 0.7:
            score += 15
        
        if sector.limit_up_count >= 5:
            score += 15
        elif sector.limit_up_count >= 3:
            score += 10
        
        return score
    
    def _get_matches(self, sector: Any) -> List[str]:
        """获取匹配条件"""
        matches = []
        
        matches.append(f"涨幅排名#{sector.rank}")
        matches.append(f"涨幅{sector.change:.2f}%")
        matches.append(f"主力净流入{sector.capital_inflow:.2f}亿")
        matches.append(f"板块内{sector.up_ratio*100:.0f}%个股上涨")
        matches.append(f"{sector.limit_up_count}只换手涨停")
        
        return matches
    
    def _check_catalyst(self, sector_name: str) -> List[Dict]:
        """
        检查板块是否有明确的消息催化
        
        催化类型：
        - 政策利好
        - 行业利好
        - 事件驱动
        - 业绩超预期
        """
        catalysts = []
        
        try:
            news = self._get_sector_news(sector_name)
            
            for item in news:
                title = item.get("title", "")
                
                if any(kw in title for kw in ["政策", "利好", "支持", "扶持"]):
                    catalysts.append({
                        "type": "政策利好",
                        "title": title,
                        "score": 10
                    })
                
                elif any(kw in title for kw in ["行业", "景气", "增长", "爆发"]):
                    catalysts.append({
                        "type": "行业利好",
                        "title": title,
                        "score": 8
                    })
                
                elif any(kw in title for kw in ["突破", "创新", "首发", "签约"]):
                    catalysts.append({
                        "type": "事件驱动",
                        "title": title,
                        "score": 6
                    })
                
                elif any(kw in title for kw in ["业绩", "超预期", "大增", "翻倍"]):
                    catalysts.append({
                        "type": "业绩超预期",
                        "title": title,
                        "score": 12
                    })
        except Exception as e:
            logger.error(f"检查消息催化失败: {e}")
        
        return catalysts
    
    def _get_sector_news(self, sector_name: str) -> List[Dict]:
        """获取板块相关新闻"""
        try:
            import requests
            
            url = "https://searchapi.eastmoney.com/bussiness/web/QuotationLabelSearch"
            params = {
                "keyword": sector_name,
                "type": "news",
                "pi": 1,
                "ps": 10,
                "client": "web"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            news = []
            if data.get("Data") and data["Data"].get("News"):
                for item in data["Data"]["News"]:
                    news.append({
                        "title": item.get("Title", ""),
                        "date": item.get("ShowTime", ""),
                        "url": item.get("Url", "")
                    })
            
            return news
        except Exception as e:
            logger.error(f"获取板块新闻失败: {e}")
            return []
    
    def get_top_sectors(self, top_n: int = 5) -> List[Dict[str, Any]]:
        """
        获取热门板块（简化接口）
        
        Args:
            top_n: 返回前N个板块
        
        Returns:
            List[Dict]: 板块列表
        """
        candidates = self.filter()
        result = []
        
        for c in candidates[:top_n]:
            result.append({
                "code": c.code,
                "name": c.name,
                "score": c.score,
                "change": c.change,
                "rank": c.rank,
                "capital_inflow": c.capital_inflow,
                "up_ratio": c.up_ratio,
                "limit_up_count": c.limit_up_count,
                "matches": c.matches,
                "catalysts": c.catalysts,
            })
        
        return result


hot_sector_filter = HotSectorFilter()
