#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交易日志 - v2.0新增

功能描述：
    记录所有交易
    提供交易查询和统计功能
"""

import logging
import sqlite3
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class TradeLogger:
    """
    交易日志 - v2.0新增
    
    功能：
        1. 记录买入/卖出交易
        2. 查询交易记录
        3. 交易统计
    """
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            from config.settings import DATA_DIR
            db_path = str(DATA_DIR / "database" / "t1_strategy.db")
        
        self.db_path = db_path
        self._ensure_database()
    
    def _ensure_database(self):
        """确保数据库和表存在"""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trade_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                time TIME NOT NULL,
                action VARCHAR(20) NOT NULL,
                code VARCHAR(10) NOT NULL,
                name VARCHAR(50) NOT NULL,
                price DECIMAL(10, 2),
                quantity INTEGER,
                amount DECIMAL(10, 2),
                profit_pct DECIMAL(5, 2),
                reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def log_trade(self, trade: Dict[str, Any]) -> int:
        """
        记录交易
        
        Args:
            trade: 交易信息字典
        
        Returns:
            int: 记录ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.now()
        
        cursor.execute("""
            INSERT INTO trade_log 
            (date, time, action, code, name, price, quantity, amount, profit_pct, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            trade.get("action", ""),
            trade.get("code", ""),
            trade.get("name", ""),
            trade.get("price", 0),
            trade.get("quantity", 0),
            trade.get("amount", 0),
            trade.get("profit_pct"),
            trade.get("reason", ""),
        ))
        
        trade_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"记录交易: {trade.get('action')} {trade.get('code')} {trade.get('name')}")
        return trade_id
    
    def get_daily_trades(self, date: str = None) -> List[Dict[str, Any]]:
        """
        获取当日交易记录
        
        Args:
            date: 日期，默认今天
        
        Returns:
            List[Dict]: 交易记录列表
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM trade_log WHERE date = ? ORDER BY time
        """, (date,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_trade_stats(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        获取交易统计
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            Dict: 统计数据
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_trades,
                SUM(CASE WHEN action = 'buy' THEN 1 ELSE 0 END) as buys,
                SUM(CASE WHEN action = 'sell' THEN 1 ELSE 0 END) as sells,
                SUM(CASE WHEN profit_pct > 0 THEN 1 ELSE 0 END) as wins,
                AVG(CASE WHEN action = 'sell' THEN profit_pct END) as avg_profit
            FROM trade_log 
            WHERE date BETWEEN ? AND ?
        """, (start_date, end_date))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "total_trades": row[0] or 0,
                "buys": row[1] or 0,
                "sells": row[2] or 0,
                "wins": row[3] or 0,
                "avg_profit": round(row[4] or 0, 2),
            }
        
        return {
            "total_trades": 0,
            "buys": 0,
            "sells": 0,
            "wins": 0,
            "avg_profit": 0,
        }
    
    def get_recent_trades(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取最近交易记录"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM trade_log 
            ORDER BY date DESC, time DESC 
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


trade_logger = TradeLogger()
