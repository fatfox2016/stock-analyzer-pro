#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
问财(Wencai/10jqka)数据采集器 - 作为首选数据源
同花顺旗下问财数据服务 (10jqka.com.cn)
"""

import logging
import requests
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class WencaiCollector:
    """问财数据采集器"""
    
    BASE_URL = "https://datacenter.eastmoney.com/api/data/v1/get"
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://data.eastmoney.com/"
    }
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
    
    def collect_market_data(self, date: str = None) -> pd.DataFrame:
        """采集市场指数数据"""
        try:
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 20, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f10,f15,f16,f17,f18"
            }
            
            response = self.session.get(url, params=params, timeout=10)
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
            
            return pd.DataFrame(result) if result else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"问财采集市场数据失败: {e}")
            return pd.DataFrame()
    
    def collect_sector_data(self, date: str = None) -> pd.DataFrame:
        """采集板块数据"""
        try:
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 200, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:90+t:2,m:90+t:20,m:90+t:21,m:90+t:22,m:90+t:23,m:90+t:24,m:90+t:25,m:90+t:26",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f8,f9,f10,f15,f16,f17,f18,f62,f128,f136,f115,f152"
            }
            
            response = self.session.get(url, params=params, timeout=15)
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
            
            return pd.DataFrame(items) if items else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"问财采集板块数据失败: {e}")
            return pd.DataFrame()
    
    def collect_limit_up_stocks(self, date: str = None) -> pd.DataFrame:
        """采集涨停个股数据"""
        try:
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 200, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f15,f16,f17,f18,f20,f21,f62,f115,f152"
            }
            
            response = self.session.get(url, params=params, timeout=15)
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
                        '换手率': row.get('f7', 0) or 0,
                        '流通市值': row.get('f20', 0) or 0,
                        '总市值': row.get('f21', 0) or 0,
                        '主力净流入': row.get('f62', 0) or 0
                    })
            
            return pd.DataFrame(items) if items else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"问财采集涨停数据失败: {e}")
            return pd.DataFrame()
    
    def collect_stocks_data(self, date: str = None) -> pd.DataFrame:
        """采集个股数据"""
        try:
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 5000, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f3",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f2,f3,f4,f5,f6,f7,f15,f16,f17,f18,f62,f115,f152"
            }
            
            response = self.session.get(url, params=params, timeout=30)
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
                    '上涨家数': row.get('f15', 0) or 0,
                    '下跌家数': row.get('f16', 0) or 0,
                    '主力净流入': row.get('f62', 0) or 0
                })
            
            return pd.DataFrame(items) if items else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"问财采集个股数据失败: {e}")
            return pd.DataFrame()
    
    def collect_capital_flow(self, date: str = None) -> pd.DataFrame:
        """采集资金流向数据"""
        try:
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1, "pz": 200, "po": 1, "np": 1,
                "ut": "bd1d9ddb04089700cf9c27f6f7426289",
                "fltt": 2, "invt": 2, "fid": "f62",
                "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                "fields": "f12,f14,f62,f66,f69,f72,f75,f78,f81,f84,f87"
            }
            
            response = self.session.get(url, params=params, timeout=15)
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
            
            return pd.DataFrame(items) if items else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"问财采集资金流向失败: {e}")
            return pd.DataFrame()
    
    def health_check(self) -> bool:
        """健康检查"""
        try:
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {"pn": 1, "pz": 1, "fields": "f12"}
            response = self.session.get(url, params=params, timeout=5)
            return response.status_code == 200
        except:
            return False


wencai_collector = WencaiCollector()
