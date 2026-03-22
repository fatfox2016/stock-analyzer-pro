#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东方财富妙想数据采集器 - 使用妙想AI接口进行股票数据采集
优先级最高(priority=0)，作为首选数据源
"""

import os
import json
import logging
import requests
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

MX_API_ENDPOINT = "https://mkapi2.dfcfs.com/finskillshub/api/claw/stock-screen"
DEFAULT_MX_APIKEY = "mkt_9eKJY16kWYHRDr_vsj_6DUgEvgenGjh5mBM8FS0x75E"


class MiaoxiangCollector:
    """东方财富妙想数据采集器"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.environ.get("MX_APIKEY") or DEFAULT_MX_APIKEY
        self.endpoint = MX_API_ENDPOINT
        self.name = "miaoxiang"
        self.enabled = True
        self._session = requests.Session()
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Content-Type": "application/json",
            "apikey": self.api_key
        }
    
    def _request(self, keyword: str, page_no: int = 1, page_size: int = 100) -> Dict[str, Any]:
        """发送请求到妙想API"""
        payload = {
            "keyword": keyword,
            "pageNo": page_no,
            "pageSize": page_size
        }
        
        try:
            response = self._session.post(
                self.endpoint,
                headers=self._get_headers(),
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("status") == 0:
                return {
                    "success": True,
                    "data": result.get("data", {})
                }
            else:
                return {
                    "success": False,
                    "error": result.get("message", "未知错误")
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"妙想API请求失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
        except json.JSONDecodeError as e:
            logger.error(f"妙想API响应解析失败: {e}")
            return {
                "success": False,
                "error": f"JSON解析失败: {str(e)}"
            }
    
    def _parse_result(self, data: Dict) -> List[Dict]:
        """解析API返回结果"""
        data_container = data.get("data", {})
        all_results = data_container.get("allResults", {})
        result_obj = all_results.get("result", {})
        
        return result_obj.get("dataList", [])
    
    def collect_market_data(self) -> Optional[pd.DataFrame]:
        """采集市场数据 - 妙想不适合指数查询，返回None让其他数据源处理"""
        logger.info("妙想AI不支持指数数据查询，跳过市场数据采集")
        return None
    
    def collect_sector_data(self) -> Optional[pd.DataFrame]:
        """采集板块数据"""
        keywords = [
            "今日涨幅前10的板块",
            "今日跌幅前10的板块",
            "今日成交额前10的板块"
        ]
        
        all_data = []
        
        for keyword in keywords:
            result = self._request(keyword, page_size=20)
            if result.get("success"):
                data_list = self._parse_result(result.get("data", {}))
                if data_list:
                    for item in data_list:
                        sector_name = item.get("SECURITY_SHORT_NAME", item.get("板块名称", ""))
                        if sector_name:
                            all_data.append({
                                "板块名称": sector_name,
                                "涨跌幅": item.get("CHG", 0),
                                "成交额": item.get("TRADING_VOLUMES", 0),
                                "换手率": item.get("TURNOVER_RATE", 0),
                                "资金净流入": item.get("NET_INFLOW", 0)
                            })
        
        if all_data:
            df = pd.DataFrame(all_data)
            df = df.drop_duplicates(subset=["板块名称"], keep="first")
            logger.info(f"妙想采集板块数据成功: {len(df)}条")
            return df
        
        logger.warning("妙想采集板块数据返回空")
        return None
    
    def collect_limit_up_stocks(self) -> Optional[pd.DataFrame]:
        """采集涨停股数据"""
        keywords = [
            "今日涨停的股票",
            "今日涨停股"
        ]
        
        all_data = []
        
        for keyword in keywords:
            result = self._request(keyword, page_size=50)
            if result.get("success"):
                data_list = self._parse_result(result.get("data", {}))
                if data_list:
                    for item in data_list:
                        all_data.append({
                            "代码": item.get("SECURITY_CODE", ""),
                            "名称": item.get("SECURITY_SHORT_NAME", ""),
                            "涨跌幅": item.get("CHG", 0),
                            "最新价": item.get("NEWEST_PRICE", 0),
                            "市场": item.get("MARKET_SHORT_NAME", ""),
                            "换手率": item.get("TURNOVER_RATE", 0),
                            "成交额": item.get("TRADING_VOLUMES", 0)
                        })
        
        if all_data:
            df = pd.DataFrame(all_data)
            df = df.drop_duplicates(subset=["代码"], keep="first")
            df["涨跌幅"] = pd.to_numeric(df["涨跌幅"], errors="coerce").fillna(0)
            df = df[df["涨跌幅"] >= 9.9]
            logger.info(f"妙想采集涨停股数据成功: {len(df)}条")
            return df
        
        logger.warning("妙想采集涨停股数据返回空")
        return None
    
    def collect_limit_down_stocks(self) -> Optional[pd.DataFrame]:
        """采集跌停股数据"""
        result = self._request("今日跌停的股票", page_size=50)
        
        if result.get("success"):
            data_list = self._parse_result(result.get("data", {}))
            if data_list:
                df_data = []
                for item in data_list:
                    df_data.append({
                        "代码": item.get("SECURITY_CODE", ""),
                        "名称": item.get("SECURITY_SHORT_NAME", ""),
                        "涨跌幅": item.get("CHG", 0),
                        "最新价": item.get("NEWEST_PRICE", 0),
                        "市场": item.get("MARKET_SHORT_NAME", "")
                    })
                
                df = pd.DataFrame(df_data)
                df = df[df["涨跌幅"] <= -9.9]
                logger.info(f"妙想采集跌停股数据成功: {len(df)}条")
                return df
        
        return None
    
    def collect_capital_flow(self) -> Optional[pd.DataFrame]:
        """采集资金流向数据"""
        keywords = [
            "今日主力净流入前20的股票",
            "今日超大单净流入前20的股票"
        ]
        
        all_data = []
        
        for keyword in keywords:
            result = self._request(keyword, page_size=30)
            if result.get("success"):
                data_list = self._parse_result(result.get("data", {}))
                if data_list:
                    for item in data_list:
                        all_data.append({
                            "代码": item.get("SECURITY_CODE", ""),
                            "名称": item.get("SECURITY_SHORT_NAME", ""),
                            "涨跌幅": item.get("CHG", 0),
                            "最新价": item.get("NEWEST_PRICE", 0),
                            "主力净流入": item.get("NET_INFLOW", 0),
                            "市场": item.get("MARKET_SHORT_NAME", "")
                        })
        
        if all_data:
            df = pd.DataFrame(all_data)
            df = df.drop_duplicates(subset=["代码"], keep="first")
            logger.info(f"妙想采集资金流向数据成功: {len(df)}条")
            return df
        
        return None
    
    def search_stocks(self, keyword: str, page_size: int = 20) -> Optional[pd.DataFrame]:
        """通用股票搜索"""
        result = self._request(keyword, page_size=page_size)
        
        if result.get("success"):
            data_list = self._parse_result(result.get("data", {}))
            if data_list:
                df = pd.DataFrame(data_list)
                logger.info(f"妙想搜索'{keyword}'成功: {len(df)}条")
                return df
        
        return None
    
    def get_source_status(self) -> Dict[str, Any]:
        """获取数据源状态"""
        return {
            "name": self.name,
            "enabled": self.enabled,
            "endpoint": self.endpoint,
            "has_api_key": bool(self.api_key)
        }
    
    def get_north_flow(self) -> Dict[str, Any]:
        """
        获取北向资金流向数据
        
        Returns:
            Dict: {
                "total_flow": float,  # 总净流入（亿元）
                "sh_flow": float,     # 沪股通净流入
                "sz_flow": float,     # 深股通净流入
                "timestamp": str      # 时间戳
            }
        """
        try:
            import requests
            
            url = "https://push2.eastmoney.com/api/qt/stock/fflow/kline/get"
            params = {
                "lmt": 1,
                "klt": 101,
                "secid": "1.000001",
                "fields1": "f1,f2,f3,f7",
                "fields2": "f51,f52,f53,f54,f55,f56",
                "ut": "b2884a393a59ad64002292a3e90d46a5"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://data.eastmoney.com/hsgt/"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            if data.get("data") and data["data"].get("klines"):
                kline = data["data"]["klines"][0]
                parts = kline.split(",")
                if len(parts) >= 6:
                    return {
                        "total_flow": float(parts[1]) / 100000000 if parts[1] else 0,
                        "sh_flow": float(parts[3]) / 100000000 if parts[3] else 0,
                        "sz_flow": float(parts[4]) / 100000000 if parts[4] else 0,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
            
            return self._get_north_flow_backup()
            
        except Exception as e:
            logger.error(f"获取北向资金失败: {e}")
            return self._get_north_flow_backup()
    
    def _get_north_flow_backup(self) -> Dict[str, Any]:
        """北向资金备用获取方法"""
        try:
            import requests
            
            url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
            params = {
                "sortColumns": "TRADE_DATE",
                "sortTypes": "-1",
                "pageSize": 1,
                "pageNumber": 1,
                "reportName": "RPT_HSGT_NORTH_INCOME",
                "columns": "TRADE_DATE,SH_INCOME,SZ_INCOME,TOTAL_INCOME"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            data = response.json()
            
            if data.get("result") and data["result"].get("data"):
                item = data["result"]["data"][0]
                return {
                    "total_flow": float(item.get("TOTAL_INCOME", 0) or 0) / 100000000,
                    "sh_flow": float(item.get("SH_INCOME", 0) or 0) / 100000000,
                    "sz_flow": float(item.get("SZ_INCOME", 0) or 0) / 100000000,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        except Exception as e:
            logger.error(f"备用方法获取北向资金失败: {e}")
        
        return {"total_flow": 0.0, "sh_flow": 0.0, "sz_flow": 0.0, "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    
    def get_sector_stocks(self, sector_code: str) -> List[Dict[str, Any]]:
        """
        获取板块内个股列表
        
        Args:
            sector_code: 板块代码
        
        Returns:
            List[Dict]: 个股列表
        """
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
                "fs": f"m:90+t:2,m:90+t:20,m:90+t:21,m:90+t:22,m:90+t:23",
                "fields": "f12,f14,f2,f3,f5,f6,f7,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152"
            }
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=15)
            data = response.json()
            
            stocks = []
            if data.get("data") and data["data"].get("diff"):
                for item in data["data"]["diff"]:
                    stocks.append({
                        "code": item.get("f12", ""),
                        "name": item.get("f14", ""),
                        "price": float(item.get("f2", 0) or 0),
                        "change": float(item.get("f3", 0) or 0),
                        "volume_ratio": 1.0,
                        "float_cap": float(item.get("f20", 0) or 0) / 100000000,
                    })
            
            return stocks
            
        except Exception as e:
            logger.error(f"获取板块个股失败: {e}")
            return []


miaoxiang_collector = MiaoxiangCollector()
