#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一数据采集引擎 - 集成多数据源管理与降级机制
"""

import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
import pandas as pd

try:
    from config.settings import DATA_SOURCES, CACHE_CONFIG, TRADING_CONFIG
    Constants = type('Constants', (), {
        'DATE_FORMAT': '%Y-%m-%d',
        'TRADING_HOURS': TRADING_CONFIG.get('trading_hours', {}),
        'TRADING_DAYS': TRADING_CONFIG.get('trading_days', [0, 1, 2, 3, 4]),
        'MARKET_INDICES': TRADING_CONFIG.get('market_indices', ['000001', '399001', '399006'])
    })()
except ImportError:
    DATA_SOURCES = {
        "miaoxiang": {"enabled": True, "priority": 0, "timeout": 30, "retry_times": 3},
        "sina": {"enabled": True, "priority": 0, "timeout": 10, "retry_times": 2},
        "wencai": {"enabled": False, "priority": 1, "timeout": 10, "retry_times": 3},
        "eastmoney_api": {"enabled": False, "priority": 2, "timeout": 10, "retry_times": 3},
        "eastmoney_web": {"enabled": False, "priority": 3, "timeout": 15, "retry_times": 2},
        "akshare": {"enabled": False, "priority": 4, "timeout": 15, "retry_times": 2}
    }
    CACHE_CONFIG = {"memory": {"enabled": True, "ttl": 1800, "max_size": 1000}}
    Constants = type('Constants', (), {
        'DATE_FORMAT': '%Y-%m-%d',
        'TRADING_HOURS': {},
        'TRADING_DAYS': [0, 1, 2, 3, 4],
        'MARKET_INDICES': ['000001', '399001', '399006']
    })()

from .source_manager import (
    DataSourceManager, 
    DataConsistencyValidator, 
    CacheManager,
    source_manager,
    consistency_validator
)
from .wencai import wencai_collector
from .miaoxiang import miaoxiang_collector

logger = logging.getLogger(__name__)


class DataCollector:
    """统一数据采集器 - 集成降级机制"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.sources = DATA_SOURCES
        self.cache_config = CACHE_CONFIG
        
        self._memory_cache = {}
        self._cache_hits = 0
        self._cache_misses = 0
        
        self.source_status = {}
        for source_name in self.sources:
            self.source_status[source_name] = {
                "enabled": self.sources[source_name].get("enabled", True),
                "last_success": None,
                "error_count": 0,
                "success_rate": 1.0
            }
        
        self._init_source_manager()
        
        self._cache_manager = CacheManager(ttl=self.cache_config.get("memory", {}).get("ttl", 1800))
        
        logger.info("数据采集引擎初始化完成（集成降级机制）")
    
    def _init_source_manager(self):
        """初始化数据源管理器"""
        for source_name, source_config in self.sources.items():
            if source_config.get("enabled", True):
                collector_func = self._get_collector_func(source_name)
                if collector_func:
                    source_manager.register_source(
                        name=source_name,
                        collector_func=collector_func,
                        priority=source_config.get("priority", 99),
                        enabled=True,
                        timeout=source_config.get("timeout", 10),
                        retry_times=source_config.get("retry_times", 3)
                    )
    
    def _get_collector_func(self, source_name: str):
        """获取采集函数"""
        func_map = {
            "miaoxiang": self._collect_market_from_miaoxiang,
            "wencai": self._collect_market_from_wencai,
            "eastmoney_api": self._collect_market_from_eastmoney_api,
            "eastmoney_web": self._collect_market_from_eastmoney_api,
            "akshare": self._collect_market_from_akshare,
            "sina": self._collect_market_from_sina
        }
        return func_map.get(source_name)
    
    def collect_market_data(self, date: str = None) -> pd.DataFrame:
        """采集市场数据（带降级机制）"""
        if date is None:
            date = datetime.now().strftime(Constants.DATE_FORMAT)
        
        cache_key = f"market_{date}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            logger.info(f"使用缓存的市场数据: {date}")
            return cached_data
        
        logger.info(f"采集市场数据: {date}")
        
        data = source_manager.collect_with_fallback("market_data", date)
        
        if data is not None and not data.empty:
            validation = consistency_validator.validate_market_data(data.to_dict('records')[0] if isinstance(data, pd.DataFrame) else data)
            if validation["warnings"]:
                for warning in validation["warnings"]:
                    logger.warning(f"数据校验警告: {warning}")
            
            self._save_to_cache(cache_key, data)
            return data
        
        logger.warning("所有数据源采集市场数据失败，尝试备用方案")
        return self._fallback_market_data(date)
    
    def _fallback_market_data(self, date: str) -> pd.DataFrame:
        """市场数据备用方案"""
        try:
            import akshare as ak
            index_data = ak.stock_zh_index_spot_em()
            result = {}
            for _, row in index_data.iterrows():
                name = str(row.get('名称', ''))
                if '上证指数' in name:
                    result['sh_close'] = row.get('最新价', 0)
                    result['sh_change_percent'] = row.get('涨跌幅', 0)
                elif '深证成指' in name:
                    result['sz_close'] = row.get('最新价', 0)
                    result['sz_change_percent'] = row.get('涨跌幅', 0)
                elif '创业板指' in name:
                    result['cyb_close'] = row.get('最新价', 0)
                    result['cyb_change_percent'] = row.get('涨跌幅', 0)
            
            if result:
                result['trade_date'] = date
                return pd.DataFrame([result])
        except Exception as e:
            logger.error(f"备用方案采集市场数据失败: {e}")
        
        return pd.DataFrame()
    
    def _collect_market_from_miaoxiang(self, date: str) -> pd.DataFrame:
        """从妙想AI采集市场数据"""
        try:
            data = miaoxiang_collector.collect_market_data()
            if data is not None and not data.empty:
                logger.info(f"妙想AI成功采集市场数据: {len(data)}条")
            return data
        except Exception as e:
            logger.error(f"妙想AI采集市场数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_market_from_wencai(self, date: str) -> pd.DataFrame:
        """从问财采集市场数据"""
        try:
            data = wencai_collector.collect_market_data(date)
            if data is not None and not data.empty:
                logger.info(f"问财成功采集市场数据: {len(data)}条")
            return data
        except Exception as e:
            logger.error(f"问财采集市场数据失败: {e}")
            return pd.DataFrame()
    
    def collect_sector_data(self, date: str = None) -> pd.DataFrame:
        """采集板块数据"""
        if date is None:
            date = datetime.now().strftime(Constants.DATE_FORMAT)
        
        cache_key = f"sector_{date}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            logger.info(f"使用缓存的板块数据: {date}")
            return cached_data
        
        logger.info(f"采集板块数据: {date}")
        
        data = None
        for source_name in sorted(self.sources.keys(), 
                                 key=lambda x: self.sources[x]["priority"]):
            if not self.source_status[source_name]["enabled"]:
                continue
            
            try:
                if source_name == "miaoxiang":
                    data = self._collect_sector_from_miaoxiang(date)
                elif source_name == "wencai":
                    data = self._collect_sector_from_wencai(date)
                elif source_name == "eastmoney_api":
                    data = self._collect_sector_from_eastmoney_api(date)
                elif source_name == "eastmoney_web":
                    data = self._collect_sector_from_eastmoney_web(date)
                elif source_name == "akshare":
                    data = self._collect_sector_from_akshare(date)
                
                if data is not None and not data.empty:
                    self._update_source_status(source_name, success=True)
                    break
                else:
                    self._update_source_status(source_name, success=False)
                    
            except Exception as e:
                logger.error(f"数据源 {source_name} 采集失败: {e}")
                self._update_source_status(source_name, success=False)
                continue
        
        if data is None or data.empty:
            logger.error(f"所有数据源采集板块数据失败: {date}")
            return pd.DataFrame()
        
        # 缓存数据
        self._save_to_cache(cache_key, data)
        
        return data
    
    def _collect_sector_from_miaoxiang(self, date: str) -> pd.DataFrame:
        """从妙想AI采集板块数据"""
        try:
            data = miaoxiang_collector.collect_sector_data()
            if data is not None and not data.empty:
                logger.info(f"妙想AI成功采集板块数据: {len(data)}条")
            return data
        except Exception as e:
            logger.error(f"妙想AI采集板块数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_sector_from_wencai(self, date: str) -> pd.DataFrame:
        """从问财采集板块数据"""
        try:
            data = wencai_collector.collect_sector_data(date)
            if data is not None and not data.empty:
                logger.info(f"问财成功采集板块数据: {len(data)}条")
            return data
        except Exception as e:
            logger.error(f"问财采集板块数据失败: {e}")
            return pd.DataFrame()
    
    def collect_stock_data(self, stock_codes: List[str] = None, 
                          date: str = None) -> pd.DataFrame:
        """采集个股数据"""
        if date is None:
            date = datetime.now().strftime(Constants.DATE_FORMAT)
        
        cache_key = f"stocks_{date}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            logger.info(f"使用缓存的个股数据: {date}")
            return cached_data
        
        logger.info(f"采集个股数据: {date}")
        
        data = None
        for source_name in sorted(self.sources.keys(), 
                                 key=lambda x: self.sources[x]["priority"]):
            if not self.source_status[source_name]["enabled"]:
                continue
            
            try:
                if source_name == "eastmoney_api":
                    data = self._collect_stocks_from_eastmoney_api(date)
                elif source_name == "akshare":
                    data = self._collect_stocks_from_akshare(date)
                
                if data is not None and not data.empty:
                    self._update_source_status(source_name, success=True)
                    break
                else:
                    self._update_source_status(source_name, success=False)
                    
            except Exception as e:
                logger.error(f"数据源 {source_name} 采集失败: {e}")
                self._update_source_status(source_name, success=False)
                continue
        
        if data is None or data.empty:
            logger.error(f"所有数据源采集个股数据失败: {date}")
            return pd.DataFrame()
        
        # 缓存数据
        self._save_to_cache(cache_key, data)
        
        return data
    
    def collect_capital_flow(self, date: str = None, 
                            time_range: str = None) -> pd.DataFrame:
        """采集资金流向数据"""
        if date is None:
            date = datetime.now().strftime(Constants.DATE_FORMAT)
        
        cache_key = f"capital_{date}_{time_range or 'full'}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            logger.info(f"使用缓存的资金流向数据: {date}")
            return cached_data
        
        logger.info(f"采集资金流向数据: {date}")
        
        data = None
        for source_name in sorted(self.sources.keys(), 
                                 key=lambda x: self.sources[x]["priority"]):
            if not self.source_status[source_name]["enabled"]:
                continue
            
            try:
                if source_name == "eastmoney_api":
                    data = self._collect_capital_from_eastmoney_api(date)
                elif source_name == "eastmoney_web":
                    data = self._collect_capital_from_eastmoney_web(date)
                
                if data is not None and not data.empty:
                    self._update_source_status(source_name, success=True)
                    break
                else:
                    self._update_source_status(source_name, success=False)
                    
            except Exception as e:
                logger.error(f"数据源 {source_name} 采集失败: {e}")
                self._update_source_status(source_name, success=False)
                continue
        
        if data is None or data.empty:
            logger.error(f"所有数据源采集资金流向数据失败: {date}")
            return pd.DataFrame()
        
        # 缓存数据
        self._save_to_cache(cache_key, data)
        
        return data
    
    def collect_news_data(self, date: str = None, 
                         keywords: List[str] = None) -> pd.DataFrame:
        """采集新闻数据"""
        if date is None:
            date = datetime.now().strftime(Constants.DATE_FORMAT)
        
        cache_key = f"news_{date}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            logger.info(f"使用缓存的新闻数据: {date}")
            return cached_data
        
        logger.info(f"采集新闻数据: {date}")
        
        data = None
        for source_name in sorted(self.sources.keys(), 
                                 key=lambda x: self.sources[x]["priority"]):
            if not self.source_status[source_name]["enabled"]:
                continue
            
            try:
                if source_name == "eastmoney_web":
                    data = self._collect_news_from_eastmoney_web(date, keywords)
                
                if data is not None and not data.empty:
                    self._update_source_status(source_name, success=True)
                    break
                else:
                    self._update_source_status(source_name, success=False)
                    
            except Exception as e:
                logger.error(f"数据源 {source_name} 采集失败: {e}")
                self._update_source_status(source_name, success=False)
                continue
        
        if data is None or data.empty:
            logger.warning(f"新闻数据采集失败或无数据: {date}")
            return pd.DataFrame()
        
        # 缓存数据
        self._save_to_cache(cache_key, data)
        
        return data
    
    def _get_from_cache(self, cache_key: str) -> Optional[pd.DataFrame]:
        """从缓存获取数据"""
        if not self.cache_config["memory"]["enabled"]:
            return None
        
        if cache_key in self._memory_cache:
            data, timestamp = self._memory_cache[cache_key]
            ttl = self.cache_config["memory"]["ttl"]
            
            if datetime.now().timestamp() - timestamp < ttl:
                self._cache_hits += 1
                return data
        
        self._cache_misses += 1
        return None
    
    def _save_to_cache(self, cache_key: str, data: pd.DataFrame):
        """保存数据到缓存"""
        if not self.cache_config["memory"]["enabled"]:
            return
        
        # 检查缓存大小
        max_size = self.cache_config["memory"]["max_size"]
        if len(self._memory_cache) >= max_size:
            # 移除最旧的数据
            oldest_key = min(self._memory_cache.keys(), 
                           key=lambda k: self._memory_cache[k][1])
            del self._memory_cache[oldest_key]
        
        self._memory_cache[cache_key] = (data, datetime.now().timestamp())
    
    def _update_source_status(self, source_name: str, success: bool):
        """更新数据源状态"""
        if source_name not in self.source_status:
            return
        
        status = self.source_status[source_name]
        
        if success:
            status["last_success"] = datetime.now()
            status["error_count"] = 0
            status["success_rate"] = min(1.0, status["success_rate"] + 0.1)
        else:
            status["error_count"] += 1
            status["success_rate"] = max(0.0, status["success_rate"] - 0.2)
            
            # 如果连续失败次数过多，暂时禁用
            if status["error_count"] >= 5:
                status["enabled"] = False
                logger.warning(f"数据源 {source_name} 因连续失败被禁用")
    
    def get_collection_stats(self) -> Dict:
        """获取采集统计信息"""
        return {
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "cache_hit_rate": (self._cache_hits / (self._cache_hits + self._cache_misses) 
                             if (self._cache_hits + self._cache_misses) > 0 else 0),
            "source_status": self.source_status
        }
    
    def clear_cache(self):
        """清理缓存"""
        self._memory_cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        logger.info("缓存已清理")
    
    def _collect_market_from_eastmoney_api(self, date: str) -> pd.DataFrame:
        """从东方财富API采集市场数据"""
        try:
            import requests
            import numpy as np
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 20, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f10,f15,f16,f17,f18"
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            index_map = {
                '000001': {'name': '上证指数', 'prefix': 'sh'},
                '399001': {'name': '深证成指', 'prefix': 'sz'},
                '399006': {'name': '创业板指', 'prefix': 'cyb'}
            }
            
            result = []
            for row in data.get('data', {}).get('diff', []):
                code = str(row.get('f12', ''))
                if code in index_map:
                    info = index_map[code]
                    result.append({
                        '代码': code,
                        '名称': info['name'],
                        '收盘价': row.get('f2', 0) or 0,
                        '涨跌幅': row.get('f3', 0) or 0,
                        '涨跌额': row.get('f4', 0) or 0,
                        '成交量': row.get('f5', 0) or 0,
                        '成交额': row.get('f6', 0) or 0,
                        'prefix': info['prefix']
                    })
            
            return pd.DataFrame(result)
        except Exception as e:
            logger.error(f"东方财富API采集市场数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_market_from_sina(self, date: str) -> pd.DataFrame:
        """从新浪API采集市场数据（备用）"""
        try:
            import requests
            
            url = "https://hq.sinajs.cn/list=sh000001,sz399001,sz399006"
            headers = {"Referer": "https://finance.sina.com.cn"}
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'gbk'
            content = response.text
            
            index_map = {
                'sh000001': {'name': '上证指数', 'code': '000001', 'field_prefix': 'sh'},
                'sz399001': {'name': '深证成指', 'code': '399001', 'field_prefix': 'sz'},
                'sz399006': {'name': '创业板指', 'code': '399006', 'field_prefix': 'cyb'}
            }
            
            result = {"trade_date": date}
            
            for line in content.split('\n'):
                if 'var hq_str_' in line and '=' in line:
                    parts = line.split('=')
                    code_key = parts[0].split('_')[-1]
                    if code_key in index_map and len(parts) > 1:
                        data_str = parts[1].strip().strip('";')
                        data_parts = data_str.split(',')
                        if len(data_parts) >= 4:
                            info = index_map[code_key]
                            prefix = info['field_prefix']
                            try:
                                close = float(data_parts[3])
                                open_price = float(data_parts[1])
                                change = close - open_price
                                change_pct = (change / open_price * 100) if open_price else 0
                                
                                result[f"{prefix}_close"] = close
                                result[f"{prefix}_change_percent"] = round(change_pct, 2)
                                result[f"{prefix}_change"] = round(change, 2)
                            except (ValueError, ZeroDivisionError):
                                continue
            
            if len(result) > 1:
                return pd.DataFrame([result])
            
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"新浪API采集市场数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_market_from_akshare(self, date: str) -> pd.DataFrame:
        """从akshare采集市场数据"""
        try:
            import akshare as ak
            data = ak.stock_zh_index_spot_em()
            return data
        except Exception as e:
            logger.error(f"akshare采集市场数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_sector_from_eastmoney_api(self, date: str) -> pd.DataFrame:
        """从东方财富API采集板块数据"""
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 200, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:90+t:2,m:90+t:20,m:90+t:21,m:90+t:22,m:90+t:23,m:90+t:24,m:90+t:25,m:90+t:26",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f10,f15,f16,f17,f18,f62,f128,f136,f115,f152"
            }
            
            response = requests.get(url, params=params, timeout=15)
            data = response.json()
            
            items = []
            for row in data.get('data', {}).get('diff', []):
                items.append({
                    '板块名称': row.get('f14', ''),
                    '板块代码': row.get('f12', ''),
                    '最新价': row.get('f2', 0) or 0,
                    '涨跌幅': row.get('f3', 0) or 0,
                    '涨跌额': row.get('f4', 0) or 0,
                    '成交量': row.get('f5', 0) or 0,
                    '成交额': row.get('f6', 0) or 0,
                    '换手率': row.get('f8', 0) or 0,
                    '上涨家数': row.get('f15', 0) or 0,
                    '下跌家数': row.get('f16', 0) or 0,
                    '主力净流入': row.get('f62', 0) or 0,
                    '净流入占比': row.get('f128', 0) or 0
                })
            
            df = pd.DataFrame(items)
            return self._standardize_sector_columns(df)
        except Exception as e:
            logger.error(f"东方财富API采集板块数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_sector_from_eastmoney_web(self, date: str) -> pd.DataFrame:
        """从东方财富网站采集板块数据"""
        try:
            import requests
            from bs4 import BeautifulSoup
            
            url = "http://quote.eastmoney.com/center/boardlist.html"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            items = []
            for tr in soup.select('tbody tr'):
                tds = tr.select('td')
                if len(tds) >= 5:
                    items.append({
                        '板块名称': tds[0].text.strip(),
                        '涨跌幅': float(tds[1].text.strip().replace('%', '')) if tds[1].text.strip() else 0,
                        '涨跌额': float(tds[2].text.strip()) if tds[2].text.strip() else 0,
                        '成交额': tds[3].text.strip()
                    })
            
            return pd.DataFrame(items)
        except Exception as e:
            logger.error(f"东方财富网站采集板块数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_sector_from_akshare(self, date: str) -> pd.DataFrame:
        """从akshare采集板块数据"""
        try:
            import akshare as ak
            data = ak.stock_sector_fund_flow_rank(indicator="今日", sector_type="行业")
            return self._standardize_sector_columns(data)
        except Exception as e:
            logger.error(f"akshare采集板块数据失败: {e}")
            return pd.DataFrame()
    
    def _standardize_sector_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化板块数据列名"""
        if df.empty:
            return df
        
        column_mapping = {
            '板块': '板块名称', '名称': '板块名称', 'label': '板块名称',
            'sector_name': '板块名称', 'sector': '板块名称', '行业': '板块名称',
            'industry': '板块名称', 'name': '板块名称',
            '涨幅': '涨跌幅', '涨幅%': '涨跌幅', 'change_percent': '涨跌幅',
            'pct_change': '涨跌幅', 'change': '涨跌幅', 'change_pct': '涨跌幅',
            '资金流向': '资金净流入', '主力净流入': '资金净流入', '净流入': '资金净流入',
            'fund_flow': '资金净流入', 'net_inflow': '资金净流入',
            '总成交量': '成交量', 'volume': '成交量',
            '总成交额': '成交额', 'turnover': '成交额',
            '换手率': '换手率', 'turnover_rate': '换手率',
            '上涨家数': '上涨家数', 'up_count': '上涨家数',
            '下跌家数': '下跌家数', 'down_count': '下跌家数'
        }
        
        rename_dict = {}
        for col in df.columns:
            if col in column_mapping:
                rename_dict[col] = column_mapping[col]
        
        if rename_dict:
            df = df.rename(columns=rename_dict)
        
        if df.columns.duplicated().any():
            df = df.loc[:, ~df.columns.duplicated()]
        
        return df
    
    def collect_limit_up_stocks(self, date: str = None) -> pd.DataFrame:
        """采集涨停个股数据"""
        if date is None:
            date = datetime.now().strftime(Constants.DATE_FORMAT)
        
        cache_key = f"limit_up_{date}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data
        
        logger.info(f"采集涨停个股数据: {date}")
        
        limit_up_dfs = []
        sources = [
            ('miaoxiang', self._get_limit_up_data_miaoxiang),
            ('akshare', self._get_limit_up_data_akshare),
            ('eastmoney', self._get_limit_up_data_eastmoney),
            ('market_scan', lambda: self._scan_limit_up_stocks(date))
        ]
        
        for source_name, func in sources:
            try:
                data = func()
                if data is not None and not data.empty:
                    limit_up_dfs.append(data)
                    logger.info(f"{source_name}获取{len(data)}条涨停数据")
            except Exception as e:
                logger.error(f"{source_name}涨停数据获取失败: {e}")
                continue
        
        if limit_up_dfs:
            merged_df = pd.concat(limit_up_dfs, ignore_index=True)
            merged_df = merged_df.drop_duplicates(subset=['代码'], keep='first')
            merged_df = self._standardize_limit_up_data(merged_df)
            merged_df['trade_date'] = date
            self._save_to_cache(cache_key, merged_df)
            return merged_df
        
        return pd.DataFrame()
    
    def _get_limit_up_data_miaoxiang(self) -> pd.DataFrame:
        """从妙想AI获取涨停数据"""
        try:
            data = miaoxiang_collector.collect_limit_up_stocks()
            if data is not None and not data.empty:
                logger.info(f"妙想AI获取{len(data)}条涨停数据")
            return data
        except Exception as e:
            logger.error(f"妙想AI涨停数据获取失败: {e}")
            return pd.DataFrame()
    
    def _get_limit_up_data_akshare(self) -> pd.DataFrame:
        """从Akshare获取涨停数据"""
        try:
            import akshare as ak
            limit_up_data = None
            
            for func_name in ['stock_zt_pool_em', 'stock_zt_pool_zt_em']:
                try:
                    if hasattr(ak, func_name):
                        limit_up_data = getattr(ak, func_name)()
                        if limit_up_data is not None and not limit_up_data.empty:
                            break
                except:
                    continue
            
            if limit_up_data is not None and not limit_up_data.empty:
                column_mapping = {
                    '代码': '代码', '股票代码': '代码', '代码': '代码',
                    '名称': '名称', '股票名称': '名称',
                    '最新价': '最新价', '现价': '最新价',
                    '涨跌幅': '涨跌幅', '涨幅': '涨跌幅',
                    '涨停时间': '涨停时间', '封板时间': '涨停时间',
                    '涨停封单': '封单额', '封单金额': '封单额', '封单': '封单额',
                    '换手率': '换手率', '流通市值': '流通市值', '流通值': '流通市值',
                    '行业': '所属行业', '概念': '概念板块', '涨停原因': '涨停原因'
                }
                rename_dict = {k: v for k, v in column_mapping.items() if k in limit_up_data.columns}
                if rename_dict:
                    limit_up_data = limit_up_data.rename(columns=rename_dict)
                return limit_up_data
            
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"Akshare涨停数据获取失败: {e}")
            return pd.DataFrame()
    
    def _get_limit_up_data_eastmoney(self) -> pd.DataFrame:
        """从东方财富API获取涨停数据"""
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 100, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:0+t:6,m:0+t:80",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f15,f16,f17"
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            items = []
            for row in data.get('data', {}).get('diff', []):
                change_pct = row.get('f3', 0) or 0
                if change_pct >= 9.5:
                    items.append({
                        '代码': row.get('f12', ''),
                        '名称': row.get('f14', ''),
                        '最新价': row.get('f2', 0) or 0,
                        '涨跌幅': change_pct,
                        '涨跌额': row.get('f4', 0) or 0,
                        '成交量': row.get('f5', 0) or 0,
                        '成交额': row.get('f6', 0) or 0,
                        '换手率': row.get('f7', 0) or 0
                    })
            
            return pd.DataFrame(items)
        except Exception as e:
            logger.error(f"东方财富涨停数据获取失败: {e}")
            return pd.DataFrame()
    
    def _scan_limit_up_stocks(self, date: str) -> pd.DataFrame:
        """扫描市场涨停股"""
        try:
            import akshare as ak
            stock_list = ak.stock_zh_a_spot_em()
            if not stock_list.empty:
                change_col = self._find_change_column(stock_list)
                if change_col:
                    limit_up = stock_list[pd.to_numeric(stock_list[change_col], errors='coerce') >= 9.5]
                    return limit_up
        except Exception as e:
            logger.error(f"市场扫描涨停股失败: {e}")
        return pd.DataFrame()
    
    def _find_change_column(self, df: pd.DataFrame) -> str:
        """查找涨跌幅列"""
        for col in ['涨跌幅', 'change_percent', 'pct_chg', '涨幅']:
            if col in df.columns:
                return col
        return None
    
    def _standardize_limit_up_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化涨停数据"""
        if df.empty:
            return df
        
        column_mapping = {
            '股票代码': '代码', '股票名称': '名称', '现价': '最新价', '价格': '最新价',
            '涨幅': '涨跌幅', '涨停封单': '封单额', '封单金额': '封单额', '封单': '封单额',
            '涨跌幅%': '涨跌幅', '流通值': '流通市值', '行业': '所属行业',
            '概念': '概念板块', '原因': '涨停原因', '涨停动因': '涨停原因',
            '封板时间': '涨停时间', '封板金额': '封单额'
        }
        
        df = df.rename(columns=column_mapping)
        
        numeric_cols = ['最新价', '涨跌幅', '封单额', '换手率', '流通市值']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(
                    df[col].astype(str).str.replace(',', '').str.replace('%', ''),
                    errors='coerce'
                )
        
        return df
    
    def _collect_stocks_from_eastmoney_api(self, date: str) -> pd.DataFrame:
        """从东方财富API采集个股数据"""
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 5000, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f15,f16,f17,f18,f62"
            }
            
            response = requests.get(url, params=params, timeout=30)
            data = response.json()
            
            items = []
            for row in data.get('data', {}).get('diff', []):
                items.append({
                    '代码': row.get('f12', ''),
                    '名称': row.get('f14', ''),
                    '最新价': row.get('f2', 0) or 0,
                    '涨跌幅': row.get('f3', 0) or 0,
                    '涨跌额': row.get('f4', 0) or 0,
                    '成交量': row.get('f5', 0) or 0,
                    '成交额': row.get('f6', 0) or 0,
                    '换手率': row.get('f7', 0) or 0,
                    '主力净流入': row.get('f62', 0) or 0
                })
            
            return pd.DataFrame(items)
        except Exception as e:
            logger.error(f"东方财富API采集个股数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_stocks_from_akshare(self, date: str) -> pd.DataFrame:
        """从akshare采集个股数据"""
        try:
            import akshare as ak
            data = ak.stock_zh_a_spot_em()
            return data
        except Exception as e:
            logger.error(f"akshare采集个股数据失败: {e}")
            return pd.DataFrame()
    
    def _collect_capital_from_eastmoney_api(self, date: str) -> pd.DataFrame:
        """从东方财富API采集资金流向数据"""
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 200, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f62",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f62,f66,f69,f72,f75,f78,f81,f84,f87"
            }
            
            response = requests.get(url, params=params, timeout=15)
            data = response.json()
            
            items = []
            for row in data.get('data', {}).get('diff', []):
                items.append({
                    '代码': row.get('f12', ''),
                    '名称': row.get('f14', ''),
                    '主力净流入': row.get('f62', 0) or 0,
                    '超大单净流入': row.get('f66', 0) or 0,
                    '大单净流入': row.get('f72', 0) or 0,
                    '中单净流入': row.get('f78', 0) or 0,
                    '小单净流入': row.get('f84', 0) or 0
                })
            
            return pd.DataFrame(items)
        except Exception as e:
            logger.error(f"东方财富API采集资金流向失败: {e}")
            return pd.DataFrame()
    
    def _collect_capital_from_eastmoney_web(self, date: str) -> pd.DataFrame:
        """从东方财富网站采集资金流向数据"""
        try:
            import akshare as ak
            data = ak.stock_individual_fund_flow_rank(indicator="今日")
            return data
        except Exception as e:
            logger.error(f"东方财富网站采集资金流向失败: {e}")
            return pd.DataFrame()
    
    def _collect_news_from_eastmoney_web(self, date: str, keywords: List[str]) -> pd.DataFrame:
        """从东方财富网站采集新闻数据"""
        try:
            import requests
            
            url = "https://np-listapi.eastmoney.com/comm/web/getFastNewsList"
            params = {
                "client": "web", "biz": "web_724", "fastColumn": "102",
                "sortEnd": "", "pageSize": 50
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            items = []
            for item in data.get('data', {}).get('fastNewsList', []):
                items.append({
                    '标题': item.get('title', ''),
                    '时间': item.get('showTime', ''),
                    '内容': item.get('digest', ''),
                    '来源': item.get('source', '')
                })
            
            return pd.DataFrame(items)
        except Exception as e:
            logger.error(f"东方财富网站采集新闻数据失败: {e}")
            return pd.DataFrame()


# 导出主要类
__all__ = ["DataCollector"]