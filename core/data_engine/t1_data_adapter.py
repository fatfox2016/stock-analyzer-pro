#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T+1策略数据适配器 - 基于现有数据采集引擎封装

功能描述：
    复用v1.0数据采集引擎，为T+1策略提供标准化的数据接口
    不新增数据采集器，仅做数据格式转换和聚合
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class IndexData:
    """指数数据"""
    code: str
    name: str
    price: float
    change: float
    change_pct: float
    open: float
    high: float
    low: float
    volume: int
    amount: float


@dataclass
class MarketBreadth:
    """市场宽度数据"""
    up_count: int = 0
    down_count: int = 0
    flat_count: int = 0
    limit_up: int = 0
    limit_down: int = 0
    limit_down_non_st: int = 0


@dataclass
class NorthFlow:
    """北向资金数据"""
    total_flow: float = 0.0
    sh_flow: float = 0.0
    sz_flow: float = 0.0


@dataclass
class SectorDetail:
    """板块详情"""
    code: str
    name: str
    change: float
    rank: int
    capital_inflow: float
    stocks_count: int
    up_count: int
    up_ratio: float
    limit_up_count: int


@dataclass
class StockCapital:
    """个股资金详情"""
    code: str
    main_net: float
    super_net: float
    big_net: float
    medium_net: float
    small_net: float
    big_ratio: float
    inflow_ratio: float
    total_amount: float


class T1DataAdapter:
    """
    T+1数据适配器 - 基于现有数据源封装
    
    复用数据源：
    - pytdx: 指数行情、个股行情、涨停股扫描
    - sina: 指数行情备用
    - miaoxiang: 板块数据、资金流向
    """
    
    INDEX_CODES = {
        "sh": ("000001", "上证指数"),
        "sz": ("399001", "深证成指"),
        "cy": ("399006", "创业板指"),
    }
    
    def __init__(self):
        from core.data_engine.collectors import DataCollectorManager
        self.collector = DataCollectorManager()
        self._cache = {}
        self._cache_time = {}
        self._cache_ttl = 60
    
    def _get_cached(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        if key in self._cache:
            if datetime.now().timestamp() - self._cache_time.get(key, 0) < self._cache_ttl:
                return self._cache[key]
        return None
    
    def _set_cached(self, key: str, data: Any):
        """设置缓存数据"""
        self._cache[key] = data
        self._cache_time[key] = datetime.now().timestamp()
    
    def get_index_data(self) -> Dict[str, IndexData]:
        """
        获取指数数据
        
        Returns:
            Dict[str, IndexData]: 指数数据字典
                - sh: 上证指数
                - sz: 深证成指
                - cy: 创业板指
        """
        cached = self._get_cached("index_data")
        if cached:
            return cached
        
        result = {}
        
        try:
            stocks = ["sh000001", "sz399001", "sz399006"]
            quotes = self.collector.get_stock_quotes(stocks)
            
            if quotes:
                for q in quotes:
                    code = q.get("code", "")
                    if code == "000001":
                        key = "sh"
                    elif code == "399001":
                        key = "sz"
                    elif code == "399006":
                        key = "cy"
                    else:
                        continue
                    
                    result[key] = IndexData(
                        code=code,
                        name=q.get("name", ""),
                        price=float(q.get("price", 0) or 0),
                        change=float(q.get("chg_amt", 0) or 0),
                        change_pct=float(q.get("chg_pct", 0) or 0),
                        open=float(q.get("open", 0) or 0),
                        high=float(q.get("high", 0) or 0),
                        low=float(q.get("low", 0) or 0),
                        volume=int(q.get("vol", 0) or 0),
                        amount=float(q.get("amount", 0) or 0),
                    )
        except Exception as e:
            logger.error(f"获取指数数据失败: {e}")
        
        self._set_cached("index_data", result)
        return result
    
    def get_market_breadth(self) -> MarketBreadth:
        """
        获取市场宽度数据
        
        Returns:
            MarketBreadth: 市场宽度数据
        """
        cached = self._get_cached("market_breadth")
        if cached:
            return cached
        
        result = MarketBreadth()
        
        try:
            limit_ups = self.collector.scan_limit_up()
            if limit_ups:
                result.limit_up = len(limit_ups)
            
            all_stocks = self.collector.pytdx._get_all_stock_codes()
            if all_stocks:
                stock_pool = [f"{'sh' if m == 1 else 'sz'}{c}" for m, c in all_stocks[:2000]]
                quotes = self.collector.get_stock_quotes(stock_pool)
                
                if quotes:
                    for q in quotes:
                        change = q.get("chg_pct", 0)
                        if change > 0:
                            result.up_count += 1
                        elif change < 0:
                            result.down_count += 1
                        else:
                            result.flat_count += 1
                        
                        if q.get("is_limit_down", False):
                            code = q.get("code", "")
                            if not code.startswith(("ST", "*ST")):
                                result.limit_down_non_st += 1
                            result.limit_down += 1
        except Exception as e:
            logger.error(f"获取市场宽度数据失败: {e}")
        
        self._set_cached("market_breadth", result)
        return result
    
    def get_north_flow(self) -> NorthFlow:
        """
        获取北向资金净流入
        
        Returns:
            NorthFlow: 北向资金数据
        """
        cached = self._get_cached("north_flow")
        if cached:
            return cached
        
        result = NorthFlow()
        
        try:
            from core.data_engine.miaoxiang import MiaoxiangCollector
            miaoxiang = MiaoxiangCollector()
            flow_data = miaoxiang.get_north_flow()
            
            if flow_data:
                result.total_flow = float(flow_data.get("total", 0) or 0)
                result.sh_flow = float(flow_data.get("sh", 0) or 0)
                result.sz_flow = float(flow_data.get("sz", 0) or 0)
        except Exception as e:
            logger.warning(f"获取北向资金失败: {e}")
        
        self._set_cached("north_flow", result)
        return result
    
    def get_environment_data(self) -> Dict[str, Any]:
        """
        获取大盘环境数据
        
        Returns:
            Dict: 包含指数、市场宽度、北向资金的完整环境数据
        """
        return {
            "indices": self.get_index_data(),
            "breadth": self.get_market_breadth(),
            "north_flow": self.get_north_flow(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    
    def get_sector_ranking(self, top_n: int = 20) -> List[SectorDetail]:
        """
        获取板块排名详情
        
        Args:
            top_n: 返回前N个板块
        
        Returns:
            List[SectorDetail]: 板块详情列表
        """
        cached = self._get_cached("sector_ranking")
        if cached:
            return cached[:top_n]
        
        result = []
        
        try:
            from core.data_engine.miaoxiang import MiaoxiangCollector
            miaoxiang = MiaoxiangCollector()
            sectors = miaoxiang.get_sector_ranking()
            
            if sectors:
                for i, s in enumerate(sectors[:top_n]):
                    detail = SectorDetail(
                        code=str(s.get("code", "")),
                        name=str(s.get("name", "")),
                        change=float(s.get("change", 0) or 0),
                        rank=i + 1,
                        capital_inflow=float(s.get("capital_inflow", 0) or 0),
                        stocks_count=int(s.get("stocks_count", 0) or 0),
                        up_count=int(s.get("up_count", 0) or 0),
                        up_ratio=float(s.get("up_ratio", 0) or 0),
                        limit_up_count=int(s.get("limit_up_count", 0) or 0),
                    )
                    result.append(detail)
        except Exception as e:
            logger.error(f"获取板块排名失败: {e}")
        
        self._set_cached("sector_ranking", result)
        return result
    
    def get_stock_capital_detail(self, code: str) -> Optional[StockCapital]:
        """
        获取个股资金详情
        
        Args:
            code: 股票代码
        
        Returns:
            StockCapital: 个股资金详情
        """
        cache_key = f"stock_capital_{code}"
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        result = None
        
        try:
            from core.data_engine.miaoxiang import MiaoxiangCollector
            miaoxiang = MiaoxiangCollector()
            flow_data = miaoxiang.get_stock_capital_flow(code)
            
            if flow_data:
                main_net = float(flow_data.get("main_net", 0) or 0)
                super_net = float(flow_data.get("super_net", 0) or 0)
                big_net = float(flow_data.get("big_net", 0) or 0)
                total_amount = float(flow_data.get("total_amount", 1) or 1)
                
                big_ratio = (super_net + big_net) / total_amount if total_amount > 0 else 0
                inflow_ratio = main_net / total_amount if total_amount > 0 else 0
                
                result = StockCapital(
                    code=code,
                    main_net=main_net,
                    super_net=super_net,
                    big_net=big_net,
                    medium_net=float(flow_data.get("medium_net", 0) or 0),
                    small_net=float(flow_data.get("small_net", 0) or 0),
                    big_ratio=round(big_ratio, 3),
                    inflow_ratio=round(inflow_ratio, 3),
                    total_amount=total_amount,
                )
        except Exception as e:
            logger.error(f"获取个股资金详情失败 {code}: {e}")
        
        if result:
            self._set_cached(cache_key, result)
        return result
    
    def get_stock_quotes(self, codes: List[str]) -> List[Dict[str, Any]]:
        """
        批量获取股票行情
        
        Args:
            codes: 股票代码列表
        
        Returns:
            List[Dict]: 股票行情列表
        """
        if not codes:
            return []
        
        try:
            return self.collector.get_stock_quotes(codes) or []
        except Exception as e:
            logger.error(f"获取股票行情失败: {e}")
            return []
    
    def get_stock_info(self, code: str) -> Dict[str, Any]:
        """
        获取股票基本信息
        
        Args:
            code: 股票代码
        
        Returns:
            Dict: 股票基本信息
        """
        result = {
            "code": code,
            "name": "",
            "float_cap": 0,
            "is_st": False,
            "continuous_board": 0,
        }
        
        try:
            quotes = self.collector.get_stock_quotes([code])
            if quotes:
                q = quotes[0]
                result["name"] = q.get("name", "")
                name = q.get("name", "")
                result["is_st"] = name.startswith("ST") or name.startswith("*ST")
        except Exception as e:
            logger.error(f"获取股票信息失败 {code}: {e}")
        
        return result
    
    def check_tail_pump(self, code: str) -> Dict[str, Any]:
        """
        检查尾盘诱多
        
        Args:
            code: 股票代码
        
        Returns:
            Dict: 包含is_tail_pump字段的结果
        """
        result = {
            "code": code,
            "is_tail_pump": False,
            "tail_change": 0,
        }
        
        try:
            klines = self.collector.get_kline("auto", code, "1min", 30)
            if klines and len(klines) >= 20:
                last_5 = klines[-5:]
                prev_15 = klines[-20:-5]
                
                last_5_change = sum(k.get("chg_pct", 0) for k in last_5)
                prev_15_change = sum(k.get("chg_pct", 0) for k in prev_15)
                
                if last_5_change > 2 and prev_15_change < 1:
                    result["is_tail_pump"] = True
                    result["tail_change"] = last_5_change
        except Exception as e:
            logger.error(f"检查尾盘诱多失败 {code}: {e}")
        
        return result
    
    def check_price_position(self, code: str) -> Dict[str, Any]:
        """
        检查价格位置（相对于分时均线）
        
        Args:
            code: 股票代码
        
        Returns:
            Dict: 包含current、avg、above_avg字段
        """
        result = {
            "code": code,
            "current": 0,
            "avg": 0,
            "above_avg": True,
            "buy_price_max": 0,
        }
        
        try:
            quotes = self.collector.get_stock_quotes([code])
            if quotes:
                q = quotes[0]
                result["current"] = float(q.get("price", 0) or 0)
            
            klines = self.collector.get_kline("auto", code, "1min", 240)
            if klines:
                total_amount = sum(k.get("amount", 0) for k in klines)
                total_vol = sum(k.get("vol", 0) for k in klines)
                if total_vol > 0:
                    result["avg"] = round(total_amount / total_vol / 100, 2)
                
                result["above_avg"] = result["current"] >= result["avg"]
                result["buy_price_max"] = round(result["avg"] * 1.01, 2)
        except Exception as e:
            logger.error(f"检查价格位置失败 {code}: {e}")
        
        return result
    
    def close(self):
        """关闭连接"""
        try:
            self.collector.close()
        except:
            pass
    
    def get_intraday_capital_flow(self, stock_code: str) -> List[float]:
        """
        获取分时资金流向数据
        
        Args:
            stock_code: 股票代码
        
        Returns:
            List[float]: 每分钟资金流向（万元）
        """
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/stock/fflow/kline/get"
            params = {
                "lmt": 0,
                "klt": 1,
                "secid": f"1.{stock_code}" if stock_code.startswith("6") else f"0.{stock_code}",
                "fields1": "f1,f2,f3,f7",
                "fields2": "f51,f52,f53,f54,f55,f56",
                "ut": "b2884a393a59ad64002292a3e90d46a5"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://data.eastmoney.com/stockdata/"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            flows = []
            if data.get("data") and data["data"].get("klines"):
                for kline in data["data"]["klines"]:
                    parts = kline.split(",")
                    if len(parts) >= 6:
                        flow = float(parts[5]) / 10000 if parts[5] else 0
                        flows.append(flow)
            
            return flows
        except Exception as e:
            logger.error(f"获取分时资金流向失败 {stock_code}: {e}")
            return []
    
    def get_intraday_data(self, stock_code: str) -> List[Dict[str, Any]]:
        """
        获取分时行情数据
        
        Args:
            stock_code: 股票代码
        
        Returns:
            List[Dict]: 分时数据列表
        """
        try:
            klines = self.collector.get_kline("auto", stock_code, "1min", 240)
            if klines:
                return [
                    {
                        "price": float(k.get("close", 0) or 0),
                        "volume": int(k.get("vol", 0) or 0),
                        "amount": float(k.get("amount", 0) or 0),
                    }
                    for k in klines
                ]
        except Exception as e:
            logger.error(f"获取分时数据失败 {stock_code}: {e}")
        return []
    
    def get_today_volume(self, stock_code: str) -> int:
        """
        获取当日成交量
        
        Args:
            stock_code: 股票代码
        
        Returns:
            int: 当日成交量
        """
        try:
            quotes = self.collector.get_stock_quotes([stock_code])
            if quotes:
                return int(quotes[0].get("vol", 0) or 0)
        except Exception as e:
            logger.error(f"获取当日成交量失败 {stock_code}: {e}")
        return 0
    
    def get_avg_volume(self, stock_code: str, days: int = 5) -> int:
        """
        获取N日平均成交量
        
        Args:
            stock_code: 股票代码
            days: 天数
        
        Returns:
            int: 平均成交量
        """
        try:
            klines = self.collector.get_kline("auto", stock_code, "day", days + 1)
            if klines and len(klines) >= days:
                volumes = [int(k.get("vol", 0) or 0) for k in klines[-days:]]
                return int(sum(volumes) / len(volumes)) if volumes else 0
        except Exception as e:
            logger.error(f"获取平均成交量失败 {stock_code}: {e}")
        return 0
    
    def get_limit_up_days(self, stock_code: str, days: int = 3) -> int:
        """
        获取近N天涨停天数
        
        Args:
            stock_code: 股票代码
            days: 天数
        
        Returns:
            int: 涨停天数
        """
        try:
            klines = self.collector.get_kline("auto", stock_code, "day", days + 1)
            if klines:
                count = 0
                for k in klines[-days:]:
                    change = float(k.get("chg_pct", 0) or 0)
                    if change >= 9.5:
                        count += 1
                return count
        except Exception as e:
            logger.error(f"获取涨停天数失败 {stock_code}: {e}")
        return 0
    
    def get_stock_info(self, stock_code: str) -> Dict[str, Any]:
        """
        获取股票详细信息
        
        Args:
            stock_code: 股票代码
        
        Returns:
            Dict: 股票信息
        """
        result = {
            "code": stock_code,
            "name": "",
            "float_cap": 0,
            "is_st": False,
            "is_st": False,
        }
        
        try:
            quotes = self.collector.get_stock_quotes([stock_code])
            if quotes:
                q = quotes[0]
                result["name"] = q.get("name", "")
                name = q.get("name", "")
                result["is_st"] = name.startswith("ST") or name.startswith("*ST")
        except Exception as e:
            logger.error(f"获取股票信息失败 {stock_code}: {e}")
        
        return result
    
    def get_unlock_info(self, stock_code: str, days: int = 30) -> Optional[Dict[str, Any]]:
        """
        获取解禁信息
        
        Args:
            stock_code: 股票代码
            days: 查询天数
        
        Returns:
            Optional[Dict]: 解禁信息
        """
        try:
            import requests
            
            url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
            params = {
                "sortColumns": "END_DATE",
                "sortTypes": "-1",
                "pageSize": 10,
                "pageNumber": 1,
                "reportName": "RPT_LIFT_STAGE",
                "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,END_DATE,LIFT_MARKETCAP,LIFT_RATIO",
                "filter": f'(SECURITY_CODE="{stock_code}")'
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            if data.get("result") and data["result"].get("data"):
                for item in data["result"]["data"]:
                    return {
                        "code": stock_code,
                        "date": item.get("END_DATE", ""),
                        "amount": float(item.get("LIFT_MARKETCAP", 0) or 0),
                        "ratio": float(item.get("LIFT_RATIO", 0) or 0),
                    }
        except Exception as e:
            logger.error(f"获取解禁信息失败 {stock_code}: {e}")
        
        return None
    
    def get_announcements(self, stock_code: str, days: int = 3) -> List[Dict[str, Any]]:
        """
        获取股票公告
        
        Args:
            stock_code: 股票代码
            days: 查询天数
        
        Returns:
            List[Dict]: 公告列表
        """
        try:
            import requests
            from datetime import datetime, timedelta
            
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            
            url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
            params = {
                "cb": "",
                "sr": -1,
                "page_size": 20,
                "page_index": 1,
                "ann_type": "SHA,SZA,BJA",
                "client_source": "web",
                "f_node": 0,
                "s_node": 0,
                "code": stock_code
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://data.eastmoney.com/notices/"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            announcements = []
            if data.get("data") and data["data"].get("list"):
                for item in data["data"]["list"]:
                    announcements.append({
                        "code": stock_code,
                        "title": item.get("title", ""),
                        "type": item.get("type", ""),
                        "date": item.get("notice_date", ""),
                        "url": f"https://data.eastmoney.com/notices/detail/{item.get('art_code', '')}.html"
                    })
            
            return announcements
        except Exception as e:
            logger.error(f"获取公告失败 {stock_code}: {e}")
            return []


t1_data_adapter = T1DataAdapter()
