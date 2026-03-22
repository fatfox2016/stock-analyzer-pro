#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
持仓管理器 - v2.0新增

功能描述：
    管理持仓记录
    提供持仓增删改查功能
"""

import logging
import sqlite3
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class PositionManager:
    """
    持仓管理器 - v2.0新增
    
    功能：
        1. 添加持仓
        2. 获取当前持仓
        3. 平仓
        4. 持仓统计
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
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code VARCHAR(10) NOT NULL,
                name VARCHAR(50) NOT NULL,
                sector VARCHAR(50),
                buy_date DATE NOT NULL,
                buy_time TIME NOT NULL,
                buy_price DECIMAL(10, 2) NOT NULL,
                buy_amount DECIMAL(10, 2) NOT NULL,
                quantity INTEGER NOT NULL,
                status VARCHAR(20) DEFAULT 'holding',
                sell_date DATE,
                sell_time TIME,
                sell_price DECIMAL(10, 2),
                profit_pct DECIMAL(5, 2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_position(self, position: Dict[str, Any]) -> int:
        """
        添加持仓
        
        Args:
            position: 持仓信息字典
        
        Returns:
            int: 持仓ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.now()
        
        cursor.execute("""
            INSERT INTO positions 
            (code, name, sector, buy_date, buy_time, buy_price, buy_amount, quantity, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'holding')
        """, (
            position.get("code", ""),
            position.get("name", ""),
            position.get("sector", ""),
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            position.get("buy_price", 0),
            position.get("buy_amount", 0),
            position.get("quantity", 0),
        ))
        
        position_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"添加持仓: {position.get('code')} {position.get('name')}")
        return position_id
    
    def get_holding_positions(self) -> List[Dict[str, Any]]:
        """
        获取当前持仓
        
        Returns:
            List[Dict]: 持仓列表
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM positions 
            WHERE status = 'holding' 
            ORDER BY buy_date, buy_time
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_position(self, position_id: int) -> Optional[Dict[str, Any]]:
        """
        获取单个持仓
        
        Args:
            position_id: 持仓ID
        
        Returns:
            Dict: 持仓信息
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM positions WHERE id = ?", (position_id,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def close_position(self, position_id: int, sell_price: float) -> Dict[str, Any]:
        """
        平仓
        
        Args:
            position_id: 持仓ID
            sell_price: 卖出价格
        
        Returns:
            Dict: 平仓结果
        """
        position = self.get_position(position_id)
        if not position:
            return {"success": False, "error": "持仓不存在"}
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        buy_price = float(position.get("buy_price", 0) or 0)
        profit_pct = (sell_price - buy_price) / buy_price * 100 if buy_price > 0 else 0
        
        now = datetime.now()
        
        cursor.execute("""
            UPDATE positions 
            SET status = 'sold', 
                sell_date = ?, 
                sell_time = ?, 
                sell_price = ?, 
                profit_pct = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            sell_price,
            round(profit_pct, 2),
            now.strftime("%Y-%m-%d %H:%M:%S"),
            position_id,
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"平仓: {position.get('code')} {position.get('name')} 盈亏{profit_pct:.2f}%")
        
        return {
            "success": True,
            "position": position,
            "sell_price": sell_price,
            "profit_pct": round(profit_pct, 2),
        }
    
    def get_position_stats(self) -> Dict[str, Any]:
        """
        获取持仓统计
        
        Returns:
            Dict: 统计数据
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_trades,
                SUM(CASE WHEN profit_pct > 0 THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN profit_pct <= 0 THEN 1 ELSE 0 END) as losses,
                AVG(profit_pct) as avg_profit,
                MAX(profit_pct) as max_profit,
                MIN(profit_pct) as min_profit
            FROM positions 
            WHERE status = 'sold'
        """)
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "total_trades": row[0] or 0,
                "wins": row[1] or 0,
                "losses": row[2] or 0,
                "win_rate": round((row[1] or 0) / (row[0] or 1) * 100, 2),
                "avg_profit": round(row[3] or 0, 2),
                "max_profit": round(row[4] or 0, 2),
                "min_profit": round(row[5] or 0, 2),
            }
        
        return {
            "total_trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0,
            "avg_profit": 0,
            "max_profit": 0,
            "min_profit": 0,
        }
    
    def get_today_positions(self) -> List[Dict[str, Any]]:
        """获取今日持仓"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM positions 
            WHERE buy_date = ? AND status = 'holding'
            ORDER BY buy_time
        """, (today,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


position_manager = PositionManager()
