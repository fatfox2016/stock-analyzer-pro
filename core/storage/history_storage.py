#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
历史数据存储模块 - v2.1新增

功能描述：
    管理历史数据的存储、查询和归档
    支持按年分表存储，冷数据归档为Parquet格式
"""

import os
import json
import sqlite3
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class HistoryStorageConfig:
    """历史数据存储配置"""
    db_dir: str = ""
    parquet_dir: str = ""
    cold_data_threshold_days: int = 365
    batch_insert_size: int = 1000
    
    def __post_init__(self):
        if not self.db_dir:
            from config.settings import DATA_DIR
            self.db_dir = str(DATA_DIR / "database" / "history")
        if not self.parquet_dir:
            from config.settings import DATA_DIR
            self.parquet_dir = str(DATA_DIR / "history")


class HistoryStorage:
    """
    历史数据存储管理器 - v2.1新增
    
    功能：
        1. 按年分表存储历史数据
        2. 冷数据归档为Parquet格式
        3. 提供数据增删改查接口
    """
    
    TABLE_SCHEMAS = {
        "fund_flow_history": """
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(20) NOT NULL,
                name VARCHAR(50),
                date DATE NOT NULL,
                main_inflow REAL,
                super_inflow REAL,
                big_inflow REAL,
                medium_inflow REAL,
                small_inflow REAL,
                north_inflow REAL,
                time_share_flow TEXT,
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(code, date)
            )
        """,
        
        "dragon_list_history": """
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(20) NOT NULL,
                name VARCHAR(50),
                date DATE NOT NULL,
                reason VARCHAR(200),
                buy_seats TEXT,
                sell_seats TEXT,
                net_amount REAL,
                change_pct REAL,
                turnover_rate REAL,
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(code, date)
            )
        """,
        
        "institution_holding_history": """
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(20) NOT NULL,
                name VARCHAR(50),
                report_date DATE NOT NULL,
                institution_type VARCHAR(50),
                holding_shares REAL,
                holding_ratio REAL,
                change_type VARCHAR(10),
                change_ratio REAL,
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(code, report_date, institution_type)
            )
        """,
        
        "backtest_result": """
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                strategy_name VARCHAR(50) NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                win_rate REAL,
                avg_profit_pct REAL,
                max_drawdown REAL,
                trade_count INTEGER,
                profit_trades INTEGER,
                loss_trades INTEGER,
                total_return_pct REAL,
                sharpe_ratio REAL,
                config TEXT,
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """,
        
        "backtest_trades": """
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                backtest_id INTEGER NOT NULL,
                trade_date DATE NOT NULL,
                code VARCHAR(20) NOT NULL,
                name VARCHAR(50),
                action VARCHAR(10),
                buy_price REAL,
                sell_price REAL,
                profit_pct REAL,
                hold_days INTEGER,
                reason TEXT,
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """
    }
    
    INDEXES = {
        "fund_flow_history": [
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_code ON {table_name}(code)",
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_date ON {table_name}(date)",
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_code_date ON {table_name}(code, date)"
        ],
        "dragon_list_history": [
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_code ON {table_name}(code)",
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_date ON {table_name}(date)"
        ],
        "institution_holding_history": [
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_code ON {table_name}(code)",
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_report_date ON {table_name}(report_date)"
        ],
        "backtest_trades": [
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_backtest_id ON {table_name}(backtest_id)",
            "CREATE INDEX IF NOT EXISTS idx_{table_name}_trade_date ON {table_name}(trade_date)"
        ]
    }
    
    def __init__(self, config: HistoryStorageConfig = None):
        self.config = config or HistoryStorageConfig()
        self._ensure_directories()
        self._db_connections = {}
    
    def _ensure_directories(self):
        """确保目录存在"""
        Path(self.config.db_dir).mkdir(parents=True, exist_ok=True)
        Path(self.config.parquet_dir).mkdir(parents=True, exist_ok=True)
        
        for subdir in ["fund_flow", "dragon_list", "institution", "backtest"]:
            Path(self.config.parquet_dir).joinpath(subdir).mkdir(parents=True, exist_ok=True)
    
    def _get_db_path(self, year: int) -> str:
        """获取数据库路径"""
        return os.path.join(self.config.db_dir, f"history_{year}.db")
    
    def _get_connection(self, year: int) -> sqlite3.Connection:
        """获取数据库连接"""
        if year not in self._db_connections:
            db_path = self._get_db_path(year)
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            self._db_connections[year] = conn
        return self._db_connections[year]
    
    def _ensure_table(self, year: int, table_type: str):
        """确保表存在"""
        conn = self._get_connection(year)
        cursor = conn.cursor()
        
        table_name = f"{table_type}_{year}"
        
        if table_type in self.TABLE_SCHEMAS:
            create_sql = self.TABLE_SCHEMAS[table_type].format(table_name=table_name)
            cursor.execute(create_sql)
        
        if table_type in self.INDEXES:
            for index_sql in self.INDEXES[table_type]:
                cursor.execute(index_sql.format(table_name=table_name))
        
        conn.commit()
    
    def insert_fund_flow(self, data: List[Dict[str, Any]], year: int = None) -> int:
        """
        批量插入资金流向历史数据
        
        Args:
            data: 数据列表
            year: 年份，默认从数据中提取
        
        Returns:
            int: 插入记录数
        """
        if not data:
            return 0
        
        if year is None:
            year = datetime.now().year
        
        self._ensure_table(year, "fund_flow_history")
        conn = self._get_connection(year)
        cursor = conn.cursor()
        
        table_name = f"fund_flow_history_{year}"
        inserted = 0
        
        for item in data:
            try:
                cursor.execute(f"""
                    INSERT OR REPLACE INTO {table_name}
                    (code, name, date, main_inflow, super_inflow, big_inflow, 
                     medium_inflow, small_inflow, north_inflow, time_share_flow)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    item.get("code", ""),
                    item.get("name", ""),
                    item.get("date", ""),
                    float(item.get("main_inflow", 0) or 0),
                    float(item.get("super_inflow", 0) or 0),
                    float(item.get("big_inflow", 0) or 0),
                    float(item.get("medium_inflow", 0) or 0),
                    float(item.get("small_inflow", 0) or 0),
                    float(item.get("north_inflow", 0) or 0),
                    json.dumps(item.get("time_share_flow", []), ensure_ascii=False)
                ))
                inserted += 1
            except Exception as e:
                logger.error(f"插入资金流向数据失败: {e}")
        
        conn.commit()
        return inserted
    
    def insert_dragon_list(self, data: List[Dict[str, Any]], year: int = None) -> int:
        """
        批量插入龙虎榜历史数据
        
        Args:
            data: 数据列表
            year: 年份
        
        Returns:
            int: 插入记录数
        """
        if not data:
            return 0
        
        if year is None:
            year = datetime.now().year
        
        self._ensure_table(year, "dragon_list_history")
        conn = self._get_connection(year)
        cursor = conn.cursor()
        
        table_name = f"dragon_list_history_{year}"
        inserted = 0
        
        for item in data:
            try:
                cursor.execute(f"""
                    INSERT OR REPLACE INTO {table_name}
                    (code, name, date, reason, buy_seats, sell_seats, 
                     net_amount, change_pct, turnover_rate)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    item.get("code", ""),
                    item.get("name", ""),
                    item.get("date", ""),
                    item.get("reason", ""),
                    json.dumps(item.get("buy_seats", []), ensure_ascii=False),
                    json.dumps(item.get("sell_seats", []), ensure_ascii=False),
                    float(item.get("net_amount", 0) or 0),
                    float(item.get("change_pct", 0) or 0),
                    float(item.get("turnover_rate", 0) or 0)
                ))
                inserted += 1
            except Exception as e:
                logger.error(f"插入龙虎榜数据失败: {e}")
        
        conn.commit()
        return inserted
    
    def insert_institution_holding(self, data: List[Dict[str, Any]], year: int = None) -> int:
        """
        批量插入机构持仓历史数据
        
        Args:
            data: 数据列表
            year: 年份
        
        Returns:
            int: 插入记录数
        """
        if not data:
            return 0
        
        if year is None:
            year = datetime.now().year
        
        self._ensure_table(year, "institution_holding_history")
        conn = self._get_connection(year)
        cursor = conn.cursor()
        
        table_name = f"institution_holding_history_{year}"
        inserted = 0
        
        for item in data:
            try:
                cursor.execute(f"""
                    INSERT OR REPLACE INTO {table_name}
                    (code, name, report_date, institution_type, holding_shares, 
                     holding_ratio, change_type, change_ratio)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    item.get("code", ""),
                    item.get("name", ""),
                    item.get("report_date", ""),
                    item.get("institution_type", ""),
                    float(item.get("holding_shares", 0) or 0),
                    float(item.get("holding_ratio", 0) or 0),
                    item.get("change_type", ""),
                    float(item.get("change_ratio", 0) or 0)
                ))
                inserted += 1
            except Exception as e:
                logger.error(f"插入机构持仓数据失败: {e}")
        
        conn.commit()
        return inserted
    
    def insert_backtest_result(self, result: Dict[str, Any], trades: List[Dict[str, Any]] = None) -> int:
        """
        插入回测结果
        
        Args:
            result: 回测结果
            trades: 交易记录列表
        
        Returns:
            int: 回测ID
        """
        year = datetime.now().year
        self._ensure_table(year, "backtest_result")
        self._ensure_table(year, "backtest_trades")
        
        conn = self._get_connection(year)
        cursor = conn.cursor()
        
        cursor.execute(f"""
            INSERT INTO backtest_result_{year}
            (strategy_name, start_date, end_date, win_rate, avg_profit_pct, 
             max_drawdown, trade_count, profit_trades, loss_trades, 
             total_return_pct, sharpe_ratio, config)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            result.get("strategy_name", "t1"),
            result.get("start_date", ""),
            result.get("end_date", ""),
            float(result.get("win_rate", 0) or 0),
            float(result.get("avg_profit_pct", 0) or 0),
            float(result.get("max_drawdown", 0) or 0),
            int(result.get("trade_count", 0) or 0),
            int(result.get("profit_trades", 0) or 0),
            int(result.get("loss_trades", 0) or 0),
            float(result.get("total_return_pct", 0) or 0),
            float(result.get("sharpe_ratio", 0) or 0),
            json.dumps(result.get("config", {}), ensure_ascii=False)
        ))
        
        backtest_id = cursor.lastrowid
        
        if trades:
            for trade in trades:
                cursor.execute(f"""
                    INSERT INTO backtest_trades_{year}
                    (backtest_id, trade_date, code, name, action, buy_price, 
                     sell_price, profit_pct, hold_days, reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    backtest_id,
                    trade.get("trade_date", ""),
                    trade.get("code", ""),
                    trade.get("name", ""),
                    trade.get("action", ""),
                    float(trade.get("buy_price", 0) or 0),
                    float(trade.get("sell_price", 0) or 0),
                    float(trade.get("profit_pct", 0) or 0),
                    int(trade.get("hold_days", 0) or 0),
                    trade.get("reason", "")
                ))
        
        conn.commit()
        return backtest_id
    
    def query_fund_flow(self, code: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        查询资金流向历史数据
        
        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            List[Dict]: 数据列表
        """
        results = []
        
        start_year = int(start_date[:4])
        end_year = int(end_date[:4])
        
        for year in range(start_year, end_year + 1):
            try:
                conn = self._get_connection(year)
                cursor = conn.cursor()
                table_name = f"fund_flow_history_{year}"
                
                cursor.execute(f"""
                    SELECT * FROM {table_name}
                    WHERE code = ? AND date BETWEEN ? AND ?
                    ORDER BY date
                """, (code, start_date, end_date))
                
                rows = cursor.fetchall()
                for row in rows:
                    item = dict(row)
                    if item.get("time_share_flow"):
                        item["time_share_flow"] = json.loads(item["time_share_flow"])
                    results.append(item)
            except Exception as e:
                logger.warning(f"查询{year}年资金流向数据失败: {e}")
        
        return results
    
    def query_dragon_list(self, code: str = None, start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """
        查询龙虎榜历史数据
        
        Args:
            code: 股票代码（可选）
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            List[Dict]: 数据列表
        """
        results = []
        
        if start_date and end_date:
            start_year = int(start_date[:4])
            end_year = int(end_date[:4])
        else:
            start_year = datetime.now().year - 1
            end_year = datetime.now().year
        
        for year in range(start_year, end_year + 1):
            try:
                self._ensure_table(year, "dragon_list_history")
                conn = self._get_connection(year)
                cursor = conn.cursor()
                table_name = f"dragon_list_history_{year}"
                
                if code:
                    cursor.execute(f"""
                        SELECT * FROM {table_name}
                        WHERE code = ? AND date BETWEEN ? AND ?
                        ORDER BY date
                    """, (code, start_date or "1900-01-01", end_date or "2100-12-31"))
                else:
                    cursor.execute(f"""
                        SELECT * FROM {table_name}
                        WHERE date BETWEEN ? AND ?
                        ORDER BY date
                    """, (start_date or "1900-01-01", end_date or "2100-12-31"))
                
                rows = cursor.fetchall()
                for row in rows:
                    item = dict(row)
                    if item.get("buy_seats"):
                        item["buy_seats"] = json.loads(item["buy_seats"])
                    if item.get("sell_seats"):
                        item["sell_seats"] = json.loads(item["sell_seats"])
                    results.append(item)
            except Exception as e:
                logger.warning(f"查询{year}年龙虎榜数据失败: {e}")
        
        return results
    
    def query_institution_holding(self, code: str, start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """
        查询机构持仓历史数据
        
        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            List[Dict]: 数据列表
        """
        results = []
        
        if start_date and end_date:
            start_year = int(start_date[:4])
            end_year = int(end_date[:4])
        else:
            start_year = datetime.now().year - 2
            end_year = datetime.now().year
        
        for year in range(start_year, end_year + 1):
            try:
                self._ensure_table(year, "institution_holding_history")
                conn = self._get_connection(year)
                cursor = conn.cursor()
                table_name = f"institution_holding_history_{year}"
                
                cursor.execute(f"""
                    SELECT * FROM {table_name}
                    WHERE code = ? AND report_date BETWEEN ? AND ?
                    ORDER BY report_date
                """, (code, start_date or "1900-01-01", end_date or "2100-12-31"))
                
                rows = cursor.fetchall()
                results.extend([dict(row) for row in rows])
            except Exception as e:
                logger.warning(f"查询{year}年机构持仓数据失败: {e}")
        
        return results
    
    def query_backtest_results(self, strategy_name: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        查询回测结果
        
        Args:
            strategy_name: 策略名称
            limit: 返回数量限制
        
        Returns:
            List[Dict]: 回测结果列表
        """
        results = []
        year = datetime.now().year
        
        try:
            conn = self._get_connection(year)
            cursor = conn.cursor()
            table_name = f"backtest_result_{year}"
            
            if strategy_name:
                cursor.execute(f"""
                    SELECT * FROM {table_name}
                    WHERE strategy_name = ?
                    ORDER BY create_time DESC
                    LIMIT ?
                """, (strategy_name, limit))
            else:
                cursor.execute(f"""
                    SELECT * FROM {table_name}
                    ORDER BY create_time DESC
                    LIMIT ?
                """, (limit,))
            
            rows = cursor.fetchall()
            for row in rows:
                item = dict(row)
                if item.get("config"):
                    item["config"] = json.loads(item["config"])
                results.append(item)
        except Exception as e:
            logger.warning(f"查询回测结果失败: {e}")
        
        return results
    
    def get_data_count(self, table_type: str, year: int) -> int:
        """获取数据数量"""
        try:
            conn = self._get_connection(year)
            cursor = conn.cursor()
            table_name = f"{table_type}_{year}"
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            return cursor.fetchone()[0]
        except:
            return 0
    
    def archive_cold_data(self, year: int):
        """
        归档冷数据为Parquet格式
        
        Args:
            year: 年份
        """
        try:
            import pandas as pd
            
            conn = self._get_connection(year)
            
            for table_type in ["fund_flow_history", "dragon_list_history", "institution_holding_history"]:
                table_name = f"{table_type}_{year}"
                
                df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
                
                if not df.empty:
                    parquet_path = os.path.join(
                        self.config.parquet_dir,
                        table_type.replace("_history", ""),
                        f"{table_name}.parquet"
                    )
                    df.to_parquet(parquet_path, index=False)
                    logger.info(f"归档冷数据: {parquet_path}")
        except Exception as e:
            logger.error(f"归档冷数据失败: {e}")
    
    def close(self):
        """关闭所有连接"""
        for conn in self._db_connections.values():
            conn.close()
        self._db_connections.clear()


history_storage = HistoryStorage()
