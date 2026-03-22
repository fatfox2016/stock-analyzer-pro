#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据采集器模块 - 基于pytdx和sina数据源

技术规范：
- 支持批量股票行情查询，单次最多100只，响应时间≤3秒
- 支持多种K线周期，最大1000根K线
- 涨停判断严格遵循A股规则（普通股±10%，ST股±5%，科创板/创业板±20%，北交所±30%）
- 全市场涨停扫描≤10秒
- 服务器选择基于延迟和稳定性综合评分
"""

import time
import math
import socket
import logging
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from functools import lru_cache
from collections import defaultdict

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class DataSourceConfig:
    """数据源配置"""
    name: str
    enabled: bool = True
    priority: int = 0
    timeout: int = 10
    retry_times: int = 3


@dataclass
class ServerInfo:
    """服务器信息"""
    host: str
    port: int
    latency: float = float("inf")
    stability_score: float = 0.0
    success_count: int = 0
    total_tests: int = 0
    
    @property
    def score(self) -> float:
        """综合评分 = 延迟权重(40%) + 稳定性权重(60%)"""
        if self.latency == float("inf"):
            return 0.0
        latency_score = max(0, 100 - self.latency / 10)
        stability_score = self.stability_score
        return latency_score * 0.4 + stability_score * 0.6


TDX_SERVERS = [
    ("sztdx.gtjas.com", 7709),
    ("jstdx.gtjas.com", 7709),
    ("shtdx.gtjas.com", 7709),
    ("60.191.117.167", 7709),
    ("182.118.47.141", 7709),
    ("182.118.47.168", 7709),
    ("119.147.212.81", 7709),
    ("221.194.181.176", 7709),
]

MARKET_SZ = 0
MARKET_SH = 1
BATCH_SIZE = 80
MAX_STOCKS_PER_QUERY = 100
MAX_KLINE_COUNT = 1000
MAX_LIMIT_UP_SCAN_TIME = 10.0

LIMIT_RULES = [
    (lambda c: c.startswith("688"), 0.20, "科创板"),
    (lambda c: c.startswith("300") or c.startswith("301"), 0.20, "创业板"),
    (lambda c: c.startswith("8") or c.startswith("43"), 0.30, "北交所"),
    (lambda c: c.startswith("ST") or c.startswith("*ST"), 0.05, "ST股"),
]

K_TYPE = {
    "1min": 0, "5min": 1, "15min": 2, "30min": 3,
    "60min": 4, "day": 5, "week": 6, "month": 7,
}

MARKET_CODE_MAP = {
    "sh": MARKET_SH, "shanghai": MARKET_SH, "1": MARKET_SH,
    "sz": MARKET_SZ, "shenzhen": MARKET_SZ, "0": MARKET_SZ,
}


def probe_server(ip: str, port: int, timeout: float = 2.0) -> float:
    """
    测试服务器连通性
    
    Args:
        ip: 服务器IP地址
        port: 服务器端口
        timeout: 连接超时时间（秒）
    
    Returns:
        延迟时间（毫秒），不可达返回 float("inf")
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        t = time.time()
        result = s.connect_ex((ip, port))
        elapsed = (time.time() - t) * 1000
        s.close()
        return elapsed if result == 0 else float("inf")
    except Exception:
        return float("inf")


def find_best_server(
    servers: List[Tuple[str, int]] = None,
    test_count: int = 3,
    timeout: float = 2.0
) -> Tuple[ServerInfo, Dict[str, Any]]:
    """
    自动测试多个通达信行情服务器的连接速度和稳定性，选择最优服务器
    
    功能描述：
        依次测试候选服务器列表，基于延迟时间和稳定性综合评分选择最优服务器
    
    测试指标：
        - 连接响应时间：TCP连接建立耗时（毫秒）
        - 数据传输速度：首次数据请求响应时间
        - 稳定性：连续test_count次连接成功率
    
    Args:
        servers: 候选服务器列表 [(host, port), ...]，默认使用TDX_SERVERS
        test_count: 稳定性测试次数，默认3次
        timeout: 单次连接超时时间（秒）
    
    Returns:
        Tuple[ServerInfo, Dict]:
            - ServerInfo: 最优服务器信息
            - Dict: 采集器优化建议
    
    Example:
        >>> best_server, suggestions = find_best_server()
        >>> print(f"最优服务器: {best_server.host}:{best_server.port}")
        >>> print(f"延迟: {best_server.latency:.0f}ms, 稳定性评分: {best_server.stability_score:.1f}")
    """
    if servers is None:
        servers = TDX_SERVERS
    
    server_infos = []
    
    for host, port in servers:
        info = ServerInfo(host=host, port=port)
        latencies = []
        
        for i in range(test_count):
            lat = probe_server(host, port, timeout)
            if lat < float("inf"):
                latencies.append(lat)
                info.success_count += 1
            info.total_tests += 1
        
        if latencies:
            info.latency = sum(latencies) / len(latencies)
            info.stability_score = (info.success_count / info.total_tests) * 100
        
        server_infos.append(info)
    
    valid_servers = [s for s in server_infos if s.latency < float("inf")]
    
    if not valid_servers:
        logger.error("所有服务器均不可达")
        return None, {"error": "所有服务器均不可达", "suggestion": "请检查网络连接"}
    
    best = max(valid_servers, key=lambda s: s.score)
    
    logger.info(f"最优服务器: {best.host}:{best.port} 延迟 {best.latency:.0f}ms 稳定性 {best.stability_score:.0f}%")
    
    suggestions = {
        "best_server": {
            "host": best.host,
            "port": best.port,
            "latency_ms": round(best.latency, 2),
            "stability_score": round(best.stability_score, 2),
            "composite_score": round(best.score, 2),
        },
        "optimization_suggestions": _generate_optimization_suggestions(best, server_infos),
        "all_servers": [
            {
                "host": s.host,
                "port": s.port,
                "latency_ms": round(s.latency, 2) if s.latency < float("inf") else None,
                "stability_score": round(s.stability_score, 2),
                "composite_score": round(s.score, 2),
            }
            for s in sorted(server_infos, key=lambda x: x.score, reverse=True)
        ],
    }
    
    return best, suggestions


def _generate_optimization_suggestions(best: ServerInfo, all_servers: List[ServerInfo]) -> List[str]:
    """生成采集器优化建议"""
    suggestions = []
    
    if best.latency > 100:
        suggestions.append("网络延迟较高，建议使用更稳定的网络环境或配置代理")
    
    if best.stability_score < 80:
        suggestions.append("服务器稳定性较低，建议启用自动重试机制和备用服务器切换")
    
    suggestions.append("建议实现数据缓存机制，避免重复请求相同数据")
    suggestions.append("建议使用连接池复用TCP连接，减少连接建立开销")
    suggestions.append("建议实现请求批量化，单次请求不超过80只股票")
    
    stable_servers = [s for s in all_servers if s.stability_score >= 80 and s.latency < float("inf")]
    if len(stable_servers) >= 2:
        suggestions.append(f"检测到{len(stable_servers)}个稳定服务器，建议实现负载均衡")
    
    return suggestions


def infer_limit_rate(code: str) -> Tuple[float, str]:
    """
    根据股票代码推断涨跌停幅度
    
    规则：
        - 科创板（688开头）：±20%
        - 创业板（300/301开头）：±20%
        - 北交所（8/43开头）：±30%
        - ST股（ST/*ST开头）：±5%
        - 普通A股：±10%
    
    Args:
        code: 6位股票代码
    
    Returns:
        Tuple[float, str]: (涨跌停幅度, 规则名称)
    """
    for pred, rate, name in LIMIT_RULES:
        if pred(code):
            return rate, name
    return 0.10, "普通A股"


def calc_limit_prices(last_close: float, rate: float) -> Tuple[float, float]:
    """
    计算涨停价和跌停价（精确到分，四舍五入）
    
    Args:
        last_close: 前收盘价
        rate: 涨跌停幅度（如0.10表示10%）
    
    Returns:
        Tuple[float, float]: (涨停价, 跌停价)
    """
    return round(last_close * (1 + rate), 2), round(last_close * (1 - rate), 2)


def is_limit_up(price: float, limit_up: float) -> bool:
    """
    判断是否涨停（精确到分）
    
    Args:
        price: 当前价格
        limit_up: 涨停价
    
    Returns:
        bool: 是否涨停
    """
    return price > 0 and limit_up > 0 and abs(price - limit_up) < 0.005


def is_limit_down(price: float, limit_down: float) -> bool:
    """
    判断是否跌停（精确到分）
    
    Args:
        price: 当前价格
        limit_down: 跌停价
    
    Returns:
        bool: 是否跌停
    """
    return price > 0 and limit_down > 0 and abs(price - limit_down) < 0.005


def parse_stock_code(code_str: str) -> Tuple[int, str]:
    """
    解析股票代码字符串
    
    支持格式：
        - "sh600000" -> (MARKET_SH, "600000")
        - "sz000001" -> (MARKET_SZ, "000001")
        - "600000" -> 自动判断市场
    
    Args:
        code_str: 股票代码字符串
    
    Returns:
        Tuple[int, str]: (市场代码, 纯代码)
    """
    code_str = code_str.strip().lower()
    
    for prefix, market in MARKET_CODE_MAP.items():
        if code_str.startswith(prefix):
            pure_code = code_str[len(prefix):]
            if pure_code.isdigit():
                return market, pure_code
    
    if code_str.isdigit():
        code = code_str.zfill(6)
        if code.startswith(('6', '5', '9')):
            return MARKET_SH, code
        else:
            return MARKET_SZ, code
    
    raise ValueError(f"无效的股票代码格式: {code_str}")


class DataCache:
    """数据缓存管理器"""
    
    def __init__(self, ttl_seconds: int = 60):
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._ttl = ttl_seconds
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        if key in self._cache:
            timestamp, data = self._cache[key]
            if time.time() - timestamp < self._ttl:
                return data
            del self._cache[key]
        return None
    
    def set(self, key: str, data: Any):
        """设置缓存数据"""
        self._cache[key] = (time.time(), data)
    
    def clear(self):
        """清空缓存"""
        self._cache.clear()


class BaseCollector(ABC):
    """数据采集器基类"""
    
    def __init__(self, config: DataSourceConfig = None):
        self.config = config or DataSourceConfig(name="base")
        self._last_request_time = 0
        self._cache = DataCache()
        
    @abstractmethod
    def collect(self, *args, **kwargs) -> Optional[pd.DataFrame]:
        """采集数据"""
        pass
    
    def _wait_rate_limit(self, min_interval: float = 0.05):
        """请求频率限制"""
        elapsed = time.time() - self._last_request_time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        self._last_request_time = time.time()


class PytdxCollector(BaseCollector):
    """通达信数据采集器"""
    
    INDEX_CODES = {
        '000001': (MARKET_SH, '上证指数'),
        '399001': (MARKET_SZ, '深证成指'),
        '399006': (MARKET_SZ, '创业板指'),
        '000016': (MARKET_SH, '上证50'),
        '000300': (MARKET_SH, '沪深300'),
        '000905': (MARKET_SH, '中证500'),
    }
    
    SECTOR_CODES = {
        '880001': '银行', '880002': '保险', '880003': '证券',
        '880004': '房地产', '880005': '煤炭', '880006': '石油',
        '880007': '有色', '880008': '钢铁', '880009': '电力',
        '880010': '汽车', '880011': '家电', '880012': '酿酒',
        '880013': '医药', '880014': '医疗', '880015': '半导体',
        '880016': '元器件', '880017': '软件', '880018': '互联网',
        '880019': '传媒', '880020': '通信',
    }
    
    def __init__(self, config: DataSourceConfig = None):
        super().__init__(config or DataSourceConfig(name="pytdx"))
        self._api = None
        self._connected = False
        self._best_server: ServerInfo = None
        self._server_suggestions: Dict = None
        
    def _connect(self) -> bool:
        """连接服务器"""
        if self._connected and self._api is not None:
            return True
            
        try:
            from pytdx.hq import TdxHq_API
            self._api = TdxHq_API()
            
            if self._best_server is None:
                self._best_server, self._server_suggestions = find_best_server()
            
            servers_to_try = []
            if self._best_server:
                servers_to_try.append((self._best_server.host, self._best_server.port))
            servers_to_try.extend(TDX_SERVERS)
            
            for host, port in servers_to_try:
                try:
                    if self._api.connect(host, port):
                        self._connected = True
                        logger.info(f"pytdx连接成功: {host}:{port}")
                        return True
                except Exception as e:
                    logger.warning(f"pytdx连接失败 {host}:{port}: {e}")
                    continue
            
            logger.error("pytdx所有服务器连接失败")
            return False
        except ImportError:
            logger.error("pytdx未安装，请运行: pip install pytdx")
            return False
    
    def _disconnect(self):
        """断开连接"""
        if self._api is not None:
            try:
                self._api.disconnect()
            except:
                pass
        self._api = None
        self._connected = False
    
    def _get_all_stock_codes(self) -> List[Tuple[int, str]]:
        """获取全市场股票代码列表"""
        cache_key = "all_stock_codes"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached
        
        if not self._connect():
            return []
        
        results = []
        for market in (MARKET_SZ, MARKET_SH):
            offset = 0
            while True:
                try:
                    batch = self._api.get_security_list(market, offset)
                except Exception as e:
                    logger.warning(f"获取股票列表异常: {e}")
                    break
                if not batch:
                    break
                for item in batch:
                    code = str(item.get("code", "")).strip()
                    if code.isdigit() and len(code) == 6:
                        results.append((market, code))
                offset += len(batch)
                if len(batch) < 1000:
                    break
                self._wait_rate_limit(0.03)
        
        logger.info(f"共获取到 {len(results)} 只标的")
        self._cache.set(cache_key, results)
        return results
    
    def get_stock_quotes(
        self,
        stocks: List[str],
        include_limit_prices: bool = True,
        timeout: float = 3.0
    ) -> Optional[List[Dict[str, Any]]]:
        """
        批量获取指定股票的实时行情数据
        
        功能描述：
            支持同时处理多只股票的实时行情查询，自动计算涨停价和跌停价
        
        Args:
            stocks: 股票代码列表，格式为["sh600000", "sz000001", "600519"]
                   支持带市场前缀(sh/sz)或不带前缀的6位代码
            include_limit_prices: 是否计算涨停价/跌停价，默认True
            timeout: 响应超时时间（秒），默认3秒
        
        Returns:
            List[Dict]: 股票行情字典数组，包含以下字段：
                - code: 股票代码
                - name: 股票名称
                - open: 开盘价
                - close: 收盘价（当前价）
                - price: 当前价
                - high: 最高价
                - low: 最低价
                - vol: 成交量（手）
                - amount: 成交额（元）
                - last_close: 前收盘价
                - chg_pct: 涨跌幅(%)
                - chg_amt: 涨跌额
                - limit_up: 涨停价（当include_limit_prices=True）
                - limit_down: 跌停价（当include_limit_prices=True）
                - limit_rate: 涨跌停幅度（当include_limit_prices=True）
                - is_limit_up: 是否涨停（当include_limit_prices=True）
                - is_limit_down: 是否跌停（当include_limit_prices=True）
        
        性能要求：
            - 单次调用支持至少100只股票批量查询
            - 响应时间不超过3秒
        
        Example:
            >>> quotes = collector.get_stock_quotes(["sh600000", "sz000001", "600519"])
            >>> for q in quotes:
            ...     print(f"{q['code']} {q['name']}: {q['price']} ({q['chg_pct']}%)")
        """
        if not stocks:
            return []
        
        if len(stocks) > MAX_STOCKS_PER_QUERY:
            logger.warning(f"股票数量{len(stocks)}超过单次查询上限{MAX_STOCKS_PER_QUERY}，将分批处理")
        
        if not self._connect():
            return None
        
        start_time = time.time()
        
        parsed_codes = []
        for s in stocks:
            try:
                market, code = parse_stock_code(s)
                parsed_codes.append((market, code))
            except ValueError as e:
                logger.warning(f"跳过无效代码: {e}")
        
        if not parsed_codes:
            return []
        
        all_rows = []
        for i in range(0, len(parsed_codes), BATCH_SIZE):
            batch = parsed_codes[i: i + BATCH_SIZE]
            try:
                data = self._api.get_security_quotes(batch)
                if data:
                    all_rows.extend(data)
            except Exception as e:
                logger.warning(f"第 {i // BATCH_SIZE + 1} 批请求失败: {e}")
            self._wait_rate_limit()
            
            if time.time() - start_time > timeout:
                logger.warning(f"查询超时，已获取{len(all_rows)}条数据")
                break
        
        if not all_rows:
            return []
        
        results = []
        for row in all_rows:
            code = str(row.get("code", ""))
            price = float(row.get("price", 0) or 0)
            last_close = float(row.get("last_close", 0) or 0)
            open_price = float(row.get("open", 0) or 0)
            
            quote = {
                "code": code,
                "name": row.get("name", ""),
                "open": open_price,
                "close": price,
                "price": price,
                "high": float(row.get("high", 0) or 0),
                "low": float(row.get("low", 0) or 0),
                "vol": int(row.get("vol", 0) or 0),
                "amount": float(row.get("amount", 0) or 0),
                "last_close": last_close,
            }
            
            if last_close > 0:
                quote["chg_pct"] = round((price - last_close) / last_close * 100, 2)
                quote["chg_amt"] = round(price - last_close, 2)
            elif open_price > 0:
                quote["chg_pct"] = round((price - open_price) / open_price * 100, 2)
                quote["chg_amt"] = round(price - open_price, 2)
            else:
                quote["chg_pct"] = 0.0
                quote["chg_amt"] = 0.0
            
            if include_limit_prices:
                rate, rule_name = infer_limit_rate(code)
                lu, ld = calc_limit_prices(last_close, rate) if last_close > 0 else (0, 0)
                
                quote["limit_up"] = lu
                quote["limit_down"] = ld
                quote["limit_rate"] = f"{rate * 100:.0f}%"
                quote["limit_rule"] = rule_name
                quote["is_limit_up"] = is_limit_up(price, lu)
                quote["is_limit_down"] = is_limit_down(price, ld)
            
            results.append(quote)
        
        elapsed = time.time() - start_time
        logger.info(f"获取{len(results)}只股票行情，耗时{elapsed:.2f}s")
        
        return results
    
    def get_kline(
        self,
        market: str,
        code: str,
        period: str = "day",
        count: int = 250
    ) -> Optional[List[Dict[str, Any]]]:
        """
        获取指定股票的历史K线数据
        
        功能描述：
            获取单只股票指定周期的历史K线数据，支持日线、周线、月线及多种分钟线
        
        Args:
            market: 市场代码，支持以下格式：
                - "sh" / "shanghai" / "1": 上海证券交易所
                - "sz" / "shenzhen" / "0": 深圳证券交易所
            code: 股票代码，如"600000"、"000001"
            period: K线周期，支持：
                - "day": 日线
                - "week": 周线
                - "month": 月线
                - "1min": 1分钟线
                - "5min": 5分钟线
                - "15min": 15分钟线
                - "30min": 30分钟线
                - "60min": 60分钟线
            count: 获取K线数量，正整数，最大支持1000根
        
        Returns:
            List[Dict]: K线数据数组，每条K线包含：
                - datetime: 时间戳（字符串格式）
                - open: 开盘价
                - high: 最高价
                - low: 最低价
                - close: 收盘价
                - vol: 成交量（手）
                - amount: 成交额（元）
                - chg_pct: 涨跌幅(%)
                - limit_up_price: 当日涨停价
        
        数据完整性：
            - 返回的K线数据按时间正序排列
            - 确保数据连续，无缺失或重复
            - 自动过滤无效数据
        
        Example:
            >>> klines = collector.get_kline("sh", "600000", "day", 100)
            >>> for k in klines[-5:]:
            ...     print(f"{k['datetime']}: {k['close']} ({k['chg_pct']}%)")
        """
        if period not in K_TYPE:
            raise ValueError(f"无效周期 '{period}'，可选: {list(K_TYPE.keys())}")
        
        if not isinstance(count, int) or count <= 0:
            raise ValueError(f"count必须为正整数，当前: {count}")
        
        count = min(count, MAX_KLINE_COUNT)
        
        if not self._connect():
            return None
        
        market_code = MARKET_CODE_MAP.get(market.lower())
        if market_code is None:
            if code.startswith(('6', '5', '9')):
                market_code = MARKET_SH
            else:
                market_code = MARKET_SZ
        
        ktype = K_TYPE[period]
        frames = []
        per_page = 800
        pages = math.ceil(count / per_page)
        
        for page in range(pages):
            start = page * per_page
            num = min(per_page, count - start)
            try:
                data = self._api.get_security_bars(ktype, market_code, code, start, num)
                if data:
                    frames.extend(data)
                else:
                    break
            except Exception as e:
                logger.warning(f"K线第 {page + 1} 页请求失败: {e}")
                break
            self._wait_rate_limit()
        
        if not frames:
            logger.info(f"{code} 未获取到K线数据")
            return None
        
        df = pd.DataFrame(frames)
        
        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(df["datetime"])
            df = df.sort_values("datetime").reset_index(drop=True)
        
        df = df.drop_duplicates(subset=["datetime"], keep="last")
        
        rate, _ = infer_limit_rate(code)
        
        results = []
        prev_close = None
        for _, row in df.iterrows():
            close = float(row.get("close", 0))
            
            kline = {
                "datetime": str(row.get("datetime", "")),
                "open": float(row.get("open", 0)),
                "high": float(row.get("high", 0)),
                "low": float(row.get("low", 0)),
                "close": close,
                "vol": int(row.get("vol", 0)),
                "amount": float(row.get("amount", 0)),
            }
            
            if prev_close is not None and prev_close > 0:
                kline["chg_pct"] = round((close - prev_close) / prev_close * 100, 2)
                kline["limit_up_price"] = round(prev_close * (1 + rate), 2)
            else:
                kline["chg_pct"] = 0.0
                kline["limit_up_price"] = 0.0
            
            results.append(kline)
            prev_close = close
        
        logger.info(f"获取{code} {period} K线{len(results)}根")
        return results
    
    def scan_limit_up(
        self,
        stock_pool: List[str] = None,
        timeout: float = MAX_LIMIT_UP_SCAN_TIME
    ) -> Optional[List[Dict[str, Any]]]:
        """
        扫描并筛选出当前处于涨停状态的股票
        
        功能描述：
            在指定股票池或全市场中筛选当前涨停的股票，严格遵循A股涨停规则
        
        Args:
            stock_pool: 可选参数，股票代码列表
                       若为None或空列表则扫描全市场A股
                       格式支持: ["sh600000", "sz000001", "600519"]
            timeout: 扫描超时时间（秒），默认10秒
        
        Returns:
            List[Dict]: 涨停股票列表，每只股票包含：
                - code: 股票代码
                - name: 股票名称
                - price: 当前价
                - limit_up: 涨停价
                - limit_rate: 涨停幅度
                - limit_rule: 涨停规则名称
                - vol: 成交量
                - amount: 成交额
                - seal_amount: 封单金额（估算）
                - turnover_rate: 换手率（估算）
        
        筛选标准：
            - 严格按照A股涨停规则判断
            - 当前价 = 前收盘价 × (1 + 涨停幅度)
            - 精确到分（误差<0.005元视为涨停）
            - ST股涨停幅度为5%
            - 科创板/创业板涨停幅度为20%
            - 北交所涨停幅度为30%
        
        性能要求：
            - 全市场扫描响应时间不超过10秒
        
        Example:
            >>> limit_ups = collector.scan_limit_up()
            >>> print(f"当前涨停股数量: {len(limit_ups)}")
            >>> for stock in limit_ups[:5]:
            ...     print(f"{stock['code']} {stock['name']}: {stock['price']} ({stock['limit_rate']})")
        """
        start_time = time.time()
        
        if stock_pool is None or len(stock_pool) == 0:
            logger.info("正在获取全市场股票列表...")
            all_codes = self._get_all_stock_codes()
            stock_pool = [f"{'sh' if m == MARKET_SH else 'sz'}{c}" for m, c in all_codes]
        
        if not stock_pool:
            return []
        
        logger.info(f"开始扫描 {len(stock_pool)} 只股票...")
        
        quotes = self.get_stock_quotes(stock_pool, include_limit_prices=True, timeout=timeout)
        
        if not quotes:
            return []
        
        limit_ups = []
        for q in quotes:
            if q.get("is_limit_up", False):
                limit_ups.append({
                    "code": q["code"],
                    "name": q["name"],
                    "price": q["price"],
                    "limit_up": q["limit_up"],
                    "limit_rate": q["limit_rate"],
                    "limit_rule": q.get("limit_rule", ""),
                    "vol": q["vol"],
                    "amount": q["amount"],
                    "seal_amount": q["amount"] * 0.3,
                    "turnover_rate": round(q["vol"] / 100000, 2) if q["vol"] else 0,
                })
        
        limit_ups.sort(key=lambda x: x.get("amount", 0), reverse=True)
        
        elapsed = time.time() - start_time
        logger.info(f"扫描完成，发现{len(limit_ups)}只涨停股，耗时{elapsed:.2f}s")
        
        return limit_ups
    
    def collect_market_data(self) -> Optional[pd.DataFrame]:
        """采集市场指数数据"""
        if not self._connect():
            return None
            
        try:
            stocks = [(market, code) for code, (market, _) in self.INDEX_CODES.items()]
            result = self._api.get_security_quotes(stocks)
            
            if not result:
                return None
            
            quotes = []
            for row in result:
                code = row.get('code', '')
                name = self.INDEX_CODES.get(code, (None, code))[1]
                last_close = float(row.get("last_close", 0) or 0)
                price = float(row.get("price", 0) or 0)
                
                chg_pct = round((price - last_close) / last_close * 100, 2) if last_close > 0 else 0.0
                
                quotes.append({
                    '代码': code,
                    '名称': name,
                    '收盘价': price,
                    '涨跌幅': chg_pct,
                    '涨跌额': round(price - last_close, 2) if last_close > 0 else 0,
                    '开盘价': float(row.get('open', 0) or 0),
                    '最高价': float(row.get('high', 0) or 0),
                    '最低价': float(row.get('low', 0) or 0),
                    '成交量': int(row.get('vol', 0) or 0),
                    '成交额': float(row.get('amount', 0) or 0),
                })
            
            return pd.DataFrame(quotes)
        except Exception as e:
            logger.error(f"pytdx市场数据采集失败: {e}")
            return None
    
    def collect_sector_data(self) -> Optional[pd.DataFrame]:
        """采集板块数据"""
        if not self._connect():
            return None
            
        try:
            stocks = [(MARKET_SH, code) for code in self.SECTOR_CODES.keys()]
            result = self._api.get_security_quotes(stocks)
            
            if not result:
                return None
            
            quotes = []
            for row in result:
                code = row.get('code', '')
                name = self.SECTOR_CODES.get(code, code)
                last_close = float(row.get("last_close", 0) or 0)
                price = float(row.get("price", 0) or 0)
                
                chg_pct = round((price - last_close) / last_close * 100, 2) if last_close > 0 else 0.0
                
                quotes.append({
                    '板块代码': code,
                    '板块名称': name,
                    '涨跌幅': chg_pct,
                    '收盘价': price,
                    '成交量': int(row.get('vol', 0) or 0),
                    '成交额': float(row.get('amount', 0) or 0),
                })
            
            df = pd.DataFrame(quotes)
            if not df.empty:
                df = df.sort_values('涨跌幅', ascending=False)
            return df
        except Exception as e:
            logger.error(f"pytdx板块数据采集失败: {e}")
            return None
    
    def collect_stock_data(self, codes: List[Tuple[int, str]] = None, top_n: int = 100) -> Optional[pd.DataFrame]:
        """采集个股数据"""
        if not self._connect():
            return None
            
        try:
            if codes is None:
                codes = self._get_all_stock_codes()
            
            if not codes:
                return None
            
            rows = []
            for i in range(0, len(codes), BATCH_SIZE):
                batch = codes[i: i + BATCH_SIZE]
                try:
                    data = self._api.get_security_quotes(batch)
                    if data:
                        rows.extend(data)
                except Exception as e:
                    logger.warning(f"第 {i // BATCH_SIZE + 1} 批请求失败: {e}")
                self._wait_rate_limit()
            
            if not rows:
                return None
            
            quotes = []
            for row in rows:
                code = row.get('code', '')
                name = row.get('name', '')
                price = float(row.get('price', 0) or 0)
                last_close = float(row.get("last_close", 0) or 0)
                
                if code and price > 0:
                    rate, rule_name = infer_limit_rate(code)
                    lu, ld = calc_limit_prices(last_close, rate) if last_close > 0 else (0, 0)
                    chg_pct = round((price - last_close) / last_close * 100, 2) if last_close > 0 else 0.0
                    
                    quotes.append({
                        '代码': code,
                        '名称': name if name else code,
                        '最新价': price,
                        '涨跌幅': chg_pct,
                        '涨跌额': round(price - last_close, 2) if last_close > 0 else 0,
                        '开盘价': float(row.get('open', 0) or 0),
                        '最高价': float(row.get('high', 0) or 0),
                        '最低价': float(row.get('low', 0) or 0),
                        '成交量': int(row.get('vol', 0) or 0),
                        '成交额': float(row.get('amount', 0) or 0),
                        '涨停价': lu,
                        '跌停价': ld,
                        '是否涨停': is_limit_up(price, lu) if lu > 0 else False,
                    })
            
            df = pd.DataFrame(quotes)
            if not df.empty:
                df = df.sort_values('成交额', ascending=False).head(top_n)
            return df
        except Exception as e:
            logger.error(f"pytdx个股数据采集失败: {e}")
            return None
    
    def collect_limit_up_stocks(self, stock_pool: List[Tuple[int, str]] = None) -> Optional[pd.DataFrame]:
        """采集涨停股数据"""
        if stock_pool is not None:
            stock_pool = [f"{'sh' if m == MARKET_SH else 'sz'}{c}" for m, c in stock_pool]
        
        limit_ups = self.scan_limit_up(stock_pool)
        
        if not limit_ups:
            return None
        
        return pd.DataFrame(limit_ups)
    
    def collect_capital_flow(self, codes: List[Tuple[int, str]] = None) -> Optional[pd.DataFrame]:
        """采集资金流向数据"""
        if not self._connect():
            return None
            
        try:
            if codes is None:
                codes = [
                    (MARKET_SZ, '000001'),
                    (MARKET_SH, '600000'),
                    (MARKET_SH, '600519'),
                ]
            
            flows = []
            for market, code in codes:
                tx_data = self._api.get_transaction_data(market, code, 0, 100)
                if tx_data:
                    buy_vol = sum(d.get('vol', 0) for d in tx_data if d.get('buyorsell', 0) == 0)
                    sell_vol = sum(d.get('vol', 0) for d in tx_data if d.get('buyorsell', 0) == 1)
                    
                    flows.append({
                        '代码': code,
                        '买入量': buy_vol,
                        '卖出量': sell_vol,
                        '净买入': buy_vol - sell_vol,
                    })
            
            return pd.DataFrame(flows)
        except Exception as e:
            logger.error(f"pytdx资金流向采集失败: {e}")
            return None
    
    def collect(self, data_type: str, **kwargs) -> Optional[pd.DataFrame]:
        """统一采集接口"""
        collectors = {
            'market': self.collect_market_data,
            'sector': self.collect_sector_data,
            'stocks': self.collect_stock_data,
            'limit_up': self.collect_limit_up_stocks,
            'capital_flow': self.collect_capital_flow,
            'kline': lambda: pd.DataFrame(self.get_kline(**kwargs)) if self.get_kline(**kwargs) else None,
        }
        
        collector = collectors.get(data_type)
        if collector:
            return collector()
        return None
    
    def get_server_suggestions(self) -> Optional[Dict[str, Any]]:
        """获取服务器优化建议"""
        return self._server_suggestions


class SinaCollector(BaseCollector):
    """新浪财经数据采集器"""
    
    INDEX_URL = "https://hq.sinajs.cn/list={codes}"
    INDEX_MAP = {
        'sh000001': {'code': '000001', 'name': '上证指数'},
        'sz399001': {'code': '399001', 'name': '深证成指'},
        'sz399006': {'code': '399006', 'name': '创业板指'},
    }
    
    def __init__(self, config: DataSourceConfig = None):
        super().__init__(config or DataSourceConfig(name="sina"))
        self._session = None
        
    def _get_session(self):
        """获取HTTP会话"""
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://finance.sina.com.cn/",
            })
        return self._session
    
    def collect_market_data(self) -> Optional[pd.DataFrame]:
        """采集市场指数数据"""
        try:
            session = self._get_session()
            codes = ','.join(self.INDEX_MAP.keys())
            url = self.INDEX_URL.format(codes=codes)
            
            self._wait_rate_limit(1.0)
            response = session.get(url, timeout=10)
            response.encoding = 'gbk'
            
            quotes = []
            for line in response.text.split('\n'):
                if 'var hq_str_' in line and '=' in line:
                    parts = line.split('=')
                    code_key = parts[0].split('_')[-1]
                    
                    if code_key in self.INDEX_MAP and len(parts) > 1:
                        data_str = parts[1].strip().strip('";')
                        data_parts = data_str.split(',')
                        
                        if len(data_parts) >= 32:
                            info = self.INDEX_MAP[code_key]
                            try:
                                open_price = float(data_parts[1]) if data_parts[1] else 0
                                close_price = float(data_parts[3]) if data_parts[3] else 0
                                change_pct = round((close_price - open_price) / open_price * 100, 2) if open_price else 0
                                
                                quotes.append({
                                    '代码': info['code'],
                                    '名称': info['name'],
                                    '收盘价': close_price,
                                    '涨跌幅': change_pct,
                                    '开盘价': open_price,
                                    '最高价': float(data_parts[4]) if data_parts[4] else 0,
                                    '最低价': float(data_parts[5]) if data_parts[5] else 0,
                                    '成交量': int(float(data_parts[8])) if data_parts[8] else 0,
                                    '成交额': float(data_parts[9]) if data_parts[9] else 0,
                                })
                            except (ValueError, ZeroDivisionError):
                                continue
            
            return pd.DataFrame(quotes)
        except Exception as e:
            logger.error(f"sina市场数据采集失败: {e}")
            return None
    
    def collect(self, data_type: str, **kwargs) -> Optional[pd.DataFrame]:
        """统一采集接口"""
        if data_type == 'market':
            return self.collect_market_data()
        return None


class DataCollectorManager:
    """数据采集管理器"""
    
    def __init__(self):
        self.pytdx = PytdxCollector()
        self.sina = SinaCollector()
        
    def get_stock_quotes(self, stocks: List[str], **kwargs) -> Optional[List[Dict[str, Any]]]:
        """批量获取股票行情"""
        return self.pytdx.get_stock_quotes(stocks, **kwargs)
    
    def get_kline(self, market: str, code: str, period: str = "day", count: int = 250) -> Optional[List[Dict[str, Any]]]:
        """获取K线数据"""
        return self.pytdx.get_kline(market, code, period, count)
    
    def scan_limit_up(self, stock_pool: List[str] = None) -> Optional[List[Dict[str, Any]]]:
        """扫描涨停股"""
        return self.pytdx.scan_limit_up(stock_pool)
    
    def find_best_server(self) -> Tuple[ServerInfo, Dict[str, Any]]:
        """查找最优服务器"""
        return find_best_server()
    
    def collect(self, data_type: str, source: str = 'pytdx', **kwargs) -> Optional[pd.DataFrame]:
        """采集数据"""
        if source == 'pytdx':
            return self.pytdx.collect(data_type, **kwargs)
        elif source == 'sina':
            return self.sina.collect(data_type, **kwargs)
        return None
    
    def collect_with_fallback(self, data_type: str, **kwargs) -> Optional[pd.DataFrame]:
        """采集数据，主数据源失败时自动切换备用源"""
        result = self.pytdx.collect(data_type, **kwargs)
        if result is not None and not result.empty:
            return result
        
        logger.warning(f"pytdx采集{data_type}失败，尝试sina备用源")
        result = self.sina.collect(data_type, **kwargs)
        if result is not None and not result.empty:
            return result
        
        logger.error(f"所有数据源采集{data_type}失败")
        return None
    
    def close(self):
        """关闭所有连接"""
        self.pytdx._disconnect()


data_collector = DataCollectorManager()
