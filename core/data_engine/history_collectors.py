#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
历史数据采集模块 - v2.1新增

功能描述：
    采集资金流向、龙虎榜、机构持仓的历史数据
    支持全量采集和增量采集
"""

import logging
import time
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class CollectResult:
    """采集结果"""
    success: bool = False
    data_type: str = ""
    count: int = 0
    start_date: str = ""
    end_date: str = ""
    error: str = ""
    data: List[Dict] = field(default_factory=list)


class HistoryDataCollector:
    """
    历史数据采集器 - v2.1新增
    
    功能：
        1. 采集资金流向历史数据
        2. 采集龙虎榜历史数据
        3. 采集机构持仓历史数据
        4. 支持全量和增量采集
    """
    
    EASTMONEY_FUND_FLOW_URL = "https://push2his.eastmoney.com/api/qt/stock/fflow/kline/get"
    EASTMONEY_DRAGON_LIST_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    EASTMONEY_INSTITUTION_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    
    def __init__(self):
        from core.storage.history_storage import HistoryStorage
        self.storage = HistoryStorage()
        self._init_session()
    
    def _init_session(self):
        """初始化HTTP会话"""
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Referer": "https://data.eastmoney.com/",
            })
        except Exception as e:
            logger.error(f"初始化HTTP会话失败: {e}")
            self.session = None
    
    def collect_fund_flow_history(
        self,
        start_date: str,
        end_date: str,
        scope: str = "stock",
        code: str = None,
        incremental: bool = False
    ) -> CollectResult:
        """
        采集资金流向历史数据
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            scope: 采集范围 (stock/sector/market)
            code: 股票/板块代码
            incremental: 是否增量采集
        
        Returns:
            CollectResult: 采集结果
        """
        result = CollectResult(
            data_type="fund_flow",
            start_date=start_date,
            end_date=end_date
        )
        
        try:
            if scope == "stock" and not code:
                result.error = "scope=stock时必须提供code参数"
                return result
            
            if scope == "stock":
                data = self._collect_stock_fund_flow(code, start_date, end_date)
            elif scope == "sector":
                data = self._collect_sector_fund_flow(code, start_date, end_date)
            else:
                data = self._collect_market_fund_flow(start_date, end_date)
            
            if data:
                result.data = data
                result.count = len(data)
                result.success = True
                
                self._save_fund_flow_data(data)
            else:
                result.error = "未获取到数据"
        except Exception as e:
            result.error = str(e)
            logger.error(f"采集资金流向历史数据失败: {e}")
        
        return result
    
    def _collect_stock_fund_flow(self, code: str, start_date: str, end_date: str) -> List[Dict]:
        """采集个股资金流向历史数据"""
        data = []
        
        try:
            secid = f"1.{code}" if code.startswith("6") else f"0.{code}"
            
            params = {
                "lmt": 0,
                "klt": 101,
                "secid": secid,
                "fields1": "f1,f2,f3,f7",
                "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63",
                "ut": "b2884a393a59ad64002292a3e90d46a5"
            }
            
            if self.session:
                response = self.session.get(
                    self.EASTMONEY_FUND_FLOW_URL,
                    params=params,
                    timeout=30
                )
                
                if response.status_code == 200:
                    json_data = response.json()
                    
                    if json_data.get("data") and json_data["data"].get("klines"):
                        for kline in json_data["data"]["klines"]:
                            parts = kline.split(",")
                            if len(parts) >= 13:
                                date_str = parts[0]
                                
                                if start_date <= date_str <= end_date:
                                    data.append({
                                        "code": code,
                                        "name": "",
                                        "date": date_str,
                                        "main_inflow": float(parts[1]) / 10000 if parts[1] else 0,
                                        "super_inflow": float(parts[2]) / 10000 if parts[2] else 0,
                                        "big_inflow": float(parts[3]) / 10000 if parts[3] else 0,
                                        "medium_inflow": float(parts[4]) / 10000 if parts[4] else 0,
                                        "small_inflow": float(parts[5]) / 10000 if parts[5] else 0,
                                        "north_inflow": 0,
                                        "time_share_flow": []
                                    })
            
            time.sleep(0.3)
        except Exception as e:
            logger.error(f"采集个股资金流向失败 {code}: {e}")
        
        return data
    
    def _collect_sector_fund_flow(self, code: str, start_date: str, end_date: str) -> List[Dict]:
        """采集板块资金流向历史数据"""
        data = []
        
        try:
            params = {
                "sortColumns": "TRADE_DATE",
                "sortTypes": "-1",
                "pageSize": 500,
                "pageNumber": 1,
                "reportName": "RPT_BOARDFUND_FLOW",
                "columns": "TRADE_DATE,BOARD_CODE,BOARD_NAME,MAIN_NET_IN,SUPER_NET_IN,BIG_NET_IN,MEDIUM_NET_IN,SMALL_NET_IN",
                "filter": f'(BOARD_CODE="{code}")'
            }
            
            if self.session:
                response = self.session.get(
                    self.EASTMONEY_DRAGON_LIST_URL,
                    params=params,
                    timeout=30
                )
                
                if response.status_code == 200:
                    json_data = response.json()
                    
                    if json_data.get("result") and json_data["result"].get("data"):
                        for item in json_data["result"]["data"]:
                            date_str = item.get("TRADE_DATE", "")
                            
                            if start_date <= date_str <= end_date:
                                data.append({
                                    "code": code,
                                    "name": item.get("BOARD_NAME", ""),
                                    "date": date_str,
                                    "main_inflow": float(item.get("MAIN_NET_IN", 0) or 0) / 10000,
                                    "super_inflow": float(item.get("SUPER_NET_IN", 0) or 0) / 10000,
                                    "big_inflow": float(item.get("BIG_NET_IN", 0) or 0) / 10000,
                                    "medium_inflow": float(item.get("MEDIUM_NET_IN", 0) or 0) / 10000,
                                    "small_inflow": float(item.get("SMALL_NET_IN", 0) or 0) / 10000,
                                    "north_inflow": 0,
                                    "time_share_flow": []
                                })
        except Exception as e:
            logger.error(f"采集板块资金流向失败 {code}: {e}")
        
        return data
    
    def _collect_market_fund_flow(self, start_date: str, end_date: str) -> List[Dict]:
        """采集市场整体资金流向历史数据"""
        data = []
        
        try:
            params = {
                "sortColumns": "TRADE_DATE",
                "sortTypes": "-1",
                "pageSize": 500,
                "pageNumber": 1,
                "reportName": "RPT_MARKET_FUNDFLOW",
                "columns": "TRADE_DATE,MAIN_NET_IN,SUPER_NET_IN,BIG_NET_IN,MEDIUM_NET_IN,SMALL_NET_IN,NORTH_NET_IN"
            }
            
            if self.session:
                response = self.session.get(
                    self.EASTMONEY_DRAGON_LIST_URL,
                    params=params,
                    timeout=30
                )
                
                if response.status_code == 200:
                    json_data = response.json()
                    
                    if json_data.get("result") and json_data["result"].get("data"):
                        for item in json_data["result"]["data"]:
                            date_str = item.get("TRADE_DATE", "")
                            
                            if start_date <= date_str <= end_date:
                                data.append({
                                    "code": "MARKET",
                                    "name": "市场整体",
                                    "date": date_str,
                                    "main_inflow": float(item.get("MAIN_NET_IN", 0) or 0) / 10000,
                                    "super_inflow": float(item.get("SUPER_NET_IN", 0) or 0) / 10000,
                                    "big_inflow": float(item.get("BIG_NET_IN", 0) or 0) / 10000,
                                    "medium_inflow": float(item.get("MEDIUM_NET_IN", 0) or 0) / 10000,
                                    "small_inflow": float(item.get("SMALL_NET_IN", 0) or 0) / 10000,
                                    "north_inflow": float(item.get("NORTH_NET_IN", 0) or 0) / 10000,
                                    "time_share_flow": []
                                })
        except Exception as e:
            logger.error(f"采集市场资金流向失败: {e}")
        
        return data
    
    def _save_fund_flow_data(self, data: List[Dict]):
        """保存资金流向数据"""
        if not data:
            return
        
        data_by_year = {}
        for item in data:
            year = int(item["date"][:4])
            if year not in data_by_year:
                data_by_year[year] = []
            data_by_year[year].append(item)
        
        for year, year_data in data_by_year.items():
            count = self.storage.insert_fund_flow(year_data, year)
            logger.info(f"保存{year}年资金流向数据: {count}条")
    
    def collect_dragon_list_history(
        self,
        start_date: str,
        end_date: str,
        code: str = None,
        incremental: bool = False
    ) -> CollectResult:
        """
        采集龙虎榜历史数据
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            code: 股票代码（可选）
            incremental: 是否增量采集
        
        Returns:
            CollectResult: 采集结果
        """
        result = CollectResult(
            data_type="dragon_list",
            start_date=start_date,
            end_date=end_date
        )
        
        try:
            data = self._collect_dragon_list(start_date, end_date, code)
            
            if data:
                result.data = data
                result.count = len(data)
                result.success = True
                
                self._save_dragon_list_data(data)
            else:
                result.error = "未获取到数据"
        except Exception as e:
            result.error = str(e)
            logger.error(f"采集龙虎榜历史数据失败: {e}")
        
        return result
    
    def _collect_dragon_list(self, start_date: str, end_date: str, code: str = None) -> List[Dict]:
        """采集龙虎榜数据"""
        data = []
        
        try:
            params = {
                "sortColumns": "TRADE_DATE",
                "sortTypes": "-1",
                "pageSize": 500,
                "pageNumber": 1,
                "reportName": "RPT_BILLBOARD_DAILYDETAIL",
                "columns": "TRADE_DATE,SECURITY_CODE,SECURITY_NAME,EXPLAIN,ACCUM_AMT,BUY_AMT,SELL_AMT,NET_AMT,CHANGE_RATE,TURNOVER_RATE"
            }
            
            if code:
                params["filter"] = f'(SECURITY_CODE="{code}")'
            
            if self.session:
                response = self.session.get(
                    self.EASTMONEY_DRAGON_LIST_URL,
                    params=params,
                    timeout=30
                )
                
                if response.status_code == 200:
                    json_data = response.json()
                    
                    if json_data.get("result") and json_data["result"].get("data"):
                        for item in json_data["result"]["data"]:
                            date_str = item.get("TRADE_DATE", "")
                            
                            if start_date <= date_str <= end_date:
                                data.append({
                                    "code": item.get("SECURITY_CODE", ""),
                                    "name": item.get("SECURITY_NAME", ""),
                                    "date": date_str,
                                    "reason": item.get("EXPLAIN", ""),
                                    "buy_seats": [],
                                    "sell_seats": [],
                                    "net_amount": float(item.get("NET_AMT", 0) or 0) / 10000,
                                    "change_pct": float(item.get("CHANGE_RATE", 0) or 0),
                                    "turnover_rate": float(item.get("TURNOVER_RATE", 0) or 0)
                                })
        except Exception as e:
            logger.error(f"采集龙虎榜数据失败: {e}")
        
        return data
    
    def _save_dragon_list_data(self, data: List[Dict]):
        """保存龙虎榜数据"""
        if not data:
            return
        
        data_by_year = {}
        for item in data:
            year = int(item["date"][:4])
            if year not in data_by_year:
                data_by_year[year] = []
            data_by_year[year].append(item)
        
        for year, year_data in data_by_year.items():
            count = self.storage.insert_dragon_list(year_data, year)
            logger.info(f"保存{year}年龙虎榜数据: {count}条")
    
    def collect_institution_holding_history(
        self,
        start_date: str,
        end_date: str,
        code: str = None,
        incremental: bool = False
    ) -> CollectResult:
        """
        采集机构持仓历史数据
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            code: 股票代码（可选）
            incremental: 是否增量采集
        
        Returns:
            CollectResult: 采集结果
        """
        result = CollectResult(
            data_type="institution_holding",
            start_date=start_date,
            end_date=end_date
        )
        
        try:
            data = self._collect_institution_holding(start_date, end_date, code)
            
            if data:
                result.data = data
                result.count = len(data)
                result.success = True
                
                self._save_institution_holding_data(data)
            else:
                result.error = "未获取到数据"
        except Exception as e:
            result.error = str(e)
            logger.error(f"采集机构持仓历史数据失败: {e}")
        
        return result
    
    def _collect_institution_holding(self, start_date: str, end_date: str, code: str = None) -> List[Dict]:
        """采集机构持仓数据"""
        data = []
        
        try:
            params = {
                "sortColumns": "REPORT_DATE",
                "sortTypes": "-1",
                "pageSize": 500,
                "pageNumber": 1,
                "reportName": "RPT_INSTITUTION_HOLDING",
                "columns": "REPORT_DATE,SECURITY_CODE,SECURITY_NAME,INSTITUTION_TYPE,HOLDING_SHARES,HOLDING_RATIO,CHANGE_TYPE,CHANGE_RATIO"
            }
            
            if code:
                params["filter"] = f'(SECURITY_CODE="{code}")'
            
            if self.session:
                response = self.session.get(
                    self.EASTMONEY_INSTITUTION_URL,
                    params=params,
                    timeout=30
                )
                
                if response.status_code == 200:
                    json_data = response.json()
                    
                    if json_data.get("result") and json_data["result"].get("data"):
                        for item in json_data["result"]["data"]:
                            date_str = item.get("REPORT_DATE", "")
                            
                            if start_date <= date_str <= end_date:
                                data.append({
                                    "code": item.get("SECURITY_CODE", ""),
                                    "name": item.get("SECURITY_NAME", ""),
                                    "report_date": date_str,
                                    "institution_type": item.get("INSTITUTION_TYPE", ""),
                                    "holding_shares": float(item.get("HOLDING_SHARES", 0) or 0),
                                    "holding_ratio": float(item.get("HOLDING_RATIO", 0) or 0),
                                    "change_type": item.get("CHANGE_TYPE", ""),
                                    "change_ratio": float(item.get("CHANGE_RATIO", 0) or 0)
                                })
        except Exception as e:
            logger.error(f"采集机构持仓数据失败: {e}")
        
        return data
    
    def _save_institution_holding_data(self, data: List[Dict]):
        """保存机构持仓数据"""
        if not data:
            return
        
        data_by_year = {}
        for item in data:
            year = int(item["report_date"][:4])
            if year not in data_by_year:
                data_by_year[year] = []
            data_by_year[year].append(item)
        
        for year, year_data in data_by_year.items():
            count = self.storage.insert_institution_holding(year_data, year)
            logger.info(f"保存{year}年机构持仓数据: {count}条")
    
    def incremental_collect(self, data_type: str, last_collect_date: str) -> CollectResult:
        """
        增量采集
        
        Args:
            data_type: 数据类型 (fund_flow/dragon_list/institution)
            last_collect_date: 上次采集日期
        
        Returns:
            CollectResult: 采集结果
        """
        end_date = datetime.now().strftime("%Y-%m-%d")
        
        if data_type == "fund_flow":
            return self.collect_fund_flow_history(
                last_collect_date, end_date, scope="market", incremental=True
            )
        elif data_type == "dragon_list":
            return self.collect_dragon_list_history(
                last_collect_date, end_date, incremental=True
            )
        elif data_type == "institution":
            return self.collect_institution_holding_history(
                last_collect_date, end_date, incremental=True
            )
        else:
            return CollectResult(error=f"未知数据类型: {data_type}")
    
    def close(self):
        """关闭资源"""
        if self.session:
            self.session.close()
        self.storage.close()


history_collector = HistoryDataCollector()
