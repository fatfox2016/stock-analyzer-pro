#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据存储模块 - 数据库操作、历史记录查询和推送频率控制
"""

import logging
import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import threading
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class StorageConfig:
    """存储配置"""
    database_path: str = "data/database/stock_analyzer.db"
    cache_size: int = 1000
    retention_days: int = 365
    backup_enabled: bool = True
    backup_interval_hours: int = 24


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or "data/database/stock_analyzer.db"
        self._lock = threading.RLock()
        self._ensure_database()
    
    def _ensure_database(self):
        """确保数据库和表存在"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    data_type TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, data_type)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sector_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    sector_name TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, sector_name)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT,
                    data_json TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, stock_code)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS limit_up_stocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT,
                    limit_up_time TEXT,
                    seal_amount REAL,
                    turnover_rate REAL,
                    reason TEXT,
                    data_json TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, stock_code)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notification_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    channel TEXT NOT NULL,
                    priority TEXT,
                    status TEXT,
                    sent_at TEXT,
                    error_message TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_name TEXT NOT NULL,
                    task_type TEXT,
                    status TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    duration_seconds REAL,
                    result_json TEXT,
                    error_message TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_market_date ON market_data(trade_date)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sector_date ON sector_data(trade_date)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_stock_date ON stock_data(trade_date)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_limitup_date ON limit_up_stocks(trade_date)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_notification_date ON notification_history(created_at)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_task_date ON task_history(created_at)
            """)
            
            conn.commit()
            logger.info(f"数据库初始化完成: {self.db_path}")
    
    def save_market_data(self, trade_date: str, data_type: str, data: Dict[str, Any]) -> bool:
        """保存市场数据"""
        with self._lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT OR REPLACE INTO market_data (trade_date, data_type, data_json, created_at)
                        VALUES (?, ?, ?, ?)
                    """, (trade_date, data_type, json.dumps(data, ensure_ascii=False), datetime.now().isoformat()))
                    conn.commit()
                    logger.debug(f"保存市场数据: {trade_date} - {data_type}")
                    return True
            except Exception as e:
                logger.error(f"保存市场数据失败: {e}")
                return False
    
    def get_market_data(self, trade_date: str, data_type: str = None) -> Optional[Dict[str, Any]]:
        """获取市场数据"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if data_type:
                    cursor.execute("""
                        SELECT data_json FROM market_data 
                        WHERE trade_date = ? AND data_type = ?
                    """, (trade_date, data_type))
                else:
                    cursor.execute("""
                        SELECT data_type, data_json FROM market_data WHERE trade_date = ?
                    """, (trade_date,))
                
                if data_type:
                    row = cursor.fetchone()
                    return json.loads(row[0]) if row else None
                else:
                    rows = cursor.fetchall()
                    return {row[0]: json.loads(row[1]) for row in rows}
        except Exception as e:
            logger.error(f"获取市场数据失败: {e}")
            return None
    
    def save_sector_data(self, trade_date: str, sector_data: pd.DataFrame) -> bool:
        """保存板块数据"""
        with self._lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    for _, row in sector_data.iterrows():
                        sector_name = row.get('板块名称', row.get('sector_name', ''))
                        if sector_name:
                            cursor.execute("""
                                INSERT OR REPLACE INTO sector_data 
                                (trade_date, sector_name, data_json, created_at)
                                VALUES (?, ?, ?, ?)
                            """, (trade_date, sector_name, 
                                  json.dumps(row.to_dict(), ensure_ascii=False, default=str),
                                  datetime.now().isoformat()))
                    conn.commit()
                    logger.debug(f"保存板块数据: {trade_date} - {len(sector_data)}条")
                    return True
            except Exception as e:
                logger.error(f"保存板块数据失败: {e}")
                return False
    
    def get_sector_data(self, trade_date: str) -> Optional[pd.DataFrame]:
        """获取板块数据"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT data_json FROM sector_data WHERE trade_date = ?
                """, (trade_date,))
                rows = cursor.fetchall()
                if rows:
                    data = [json.loads(row[0]) for row in rows]
                    return pd.DataFrame(data)
                return None
        except Exception as e:
            logger.error(f"获取板块数据失败: {e}")
            return None
    
    def save_limit_up_data(self, trade_date: str, limit_up_data: pd.DataFrame) -> bool:
        """保存涨停数据"""
        with self._lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    for _, row in limit_up_data.iterrows():
                        stock_code = row.get('代码', row.get('stock_code', ''))
                        if stock_code:
                            cursor.execute("""
                                INSERT OR REPLACE INTO limit_up_stocks 
                                (trade_date, stock_code, stock_name, limit_up_time, 
                                 seal_amount, turnover_rate, reason, data_json, created_at)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                trade_date,
                                stock_code,
                                row.get('名称', row.get('stock_name', '')),
                                row.get('涨停时间', row.get('limit_up_time', '')),
                                row.get('封单额', row.get('seal_amount', 0)),
                                row.get('换手率', row.get('turnover_rate', 0)),
                                row.get('涨停原因', row.get('reason', '')),
                                json.dumps(row.to_dict(), ensure_ascii=False, default=str),
                                datetime.now().isoformat()
                            ))
                    conn.commit()
                    logger.debug(f"保存涨停数据: {trade_date} - {len(limit_up_data)}条")
                    return True
            except Exception as e:
                logger.error(f"保存涨停数据失败: {e}")
                return False
    
    def get_limit_up_data(self, trade_date: str) -> Optional[pd.DataFrame]:
        """获取涨停数据"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT data_json FROM limit_up_stocks WHERE trade_date = ?
                """, (trade_date,))
                rows = cursor.fetchall()
                if rows:
                    data = [json.loads(row[0]) for row in rows]
                    return pd.DataFrame(data)
                return None
        except Exception as e:
            logger.error(f"获取涨停数据失败: {e}")
            return None
    
    def save_notification(self, notification: Dict[str, Any]) -> bool:
        """保存通知记录"""
        with self._lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO notification_history 
                        (title, content, channel, priority, status, sent_at, error_message, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        notification.get('title', ''),
                        notification.get('content', ''),
                        notification.get('channel', ''),
                        notification.get('priority', ''),
                        notification.get('status', ''),
                        notification.get('sent_at', ''),
                        notification.get('error_message', ''),
                        datetime.now().isoformat()
                    ))
                    conn.commit()
                    return True
            except Exception as e:
                logger.error(f"保存通知记录失败: {e}")
                return False
    
    def get_notification_history(self, limit: int = 100, channel: str = None) -> List[Dict[str, Any]]:
        """获取通知历史"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if channel:
                    cursor.execute("""
                        SELECT title, content, channel, priority, status, sent_at, error_message, created_at
                        FROM notification_history WHERE channel = ?
                        ORDER BY created_at DESC LIMIT ?
                    """, (channel, limit))
                else:
                    cursor.execute("""
                        SELECT title, content, channel, priority, status, sent_at, error_message, created_at
                        FROM notification_history ORDER BY created_at DESC LIMIT ?
                    """, (limit,))
                
                rows = cursor.fetchall()
                return [{
                    'title': row[0],
                    'content': row[1],
                    'channel': row[2],
                    'priority': row[3],
                    'status': row[4],
                    'sent_at': row[5],
                    'error_message': row[6],
                    'created_at': row[7]
                } for row in rows]
        except Exception as e:
            logger.error(f"获取通知历史失败: {e}")
            return []
    
    def save_task_record(self, task_name: str, task_type: str, status: str,
                         started_at: str, completed_at: str = None,
                         result: Dict = None, error: str = None) -> bool:
        """保存任务记录"""
        with self._lock:
            try:
                duration = None
                if started_at and completed_at:
                    start = datetime.fromisoformat(started_at)
                    end = datetime.fromisoformat(completed_at)
                    duration = (end - start).total_seconds()
                
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO task_history 
                        (task_name, task_type, status, started_at, completed_at, 
                         duration_seconds, result_json, error_message, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        task_name, task_type, status, started_at, completed_at,
                        duration, json.dumps(result, ensure_ascii=False) if result else None,
                        error, datetime.now().isoformat()
                    ))
                    conn.commit()
                    return True
            except Exception as e:
                logger.error(f"保存任务记录失败: {e}")
                return False
    
    def get_task_history(self, task_name: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """获取任务历史"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if task_name:
                    cursor.execute("""
                        SELECT task_name, task_type, status, started_at, completed_at,
                               duration_seconds, result_json, error_message, created_at
                        FROM task_history WHERE task_name = ?
                        ORDER BY created_at DESC LIMIT ?
                    """, (task_name, limit))
                else:
                    cursor.execute("""
                        SELECT task_name, task_type, status, started_at, completed_at,
                               duration_seconds, result_json, error_message, created_at
                        FROM task_history ORDER BY created_at DESC LIMIT ?
                    """, (limit,))
                
                rows = cursor.fetchall()
                return [{
                    'task_name': row[0],
                    'task_type': row[1],
                    'status': row[2],
                    'started_at': row[3],
                    'completed_at': row[4],
                    'duration_seconds': row[5],
                    'result': json.loads(row[6]) if row[6] else None,
                    'error_message': row[7],
                    'created_at': row[8]
                } for row in rows]
        except Exception as e:
            logger.error(f"获取任务历史失败: {e}")
            return []
    
    def cleanup_old_data(self, retention_days: int = 365) -> int:
        """清理过期数据"""
        cutoff_date = (datetime.now() - timedelta(days=retention_days)).strftime('%Y-%m-%d')
        deleted_count = 0
        
        with self._lock:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    for table in ['market_data', 'sector_data', 'stock_data', 'limit_up_stocks']:
                        cursor.execute(f"DELETE FROM {table} WHERE trade_date < ?", (cutoff_date,))
                        deleted_count += cursor.rowcount
                    
                    cutoff_datetime = (datetime.now() - timedelta(days=retention_days)).isoformat()
                    for table in ['notification_history', 'task_history']:
                        cursor.execute(f"DELETE FROM {table} WHERE created_at < ?", (cutoff_datetime,))
                        deleted_count += cursor.rowcount
                    
                    conn.commit()
                    logger.info(f"清理过期数据完成: 删除 {deleted_count} 条记录")
                    
            except Exception as e:
                logger.error(f"清理过期数据失败: {e}")
        
        return deleted_count
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取存储统计信息"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                stats = {}
                
                cursor.execute("SELECT COUNT(DISTINCT trade_date) FROM market_data")
                stats['market_data_days'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM sector_data")
                stats['sector_records'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM limit_up_stocks")
                stats['limit_up_records'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM notification_history")
                stats['notification_count'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM task_history")
                stats['task_count'] = cursor.fetchone()[0]
                
                db_size = os.path.getsize(self.db_path)
                stats['database_size_mb'] = round(db_size / (1024 * 1024), 2)
                
                return stats
        except Exception as e:
            logger.error(f"获取存储统计失败: {e}")
            return {}


class PushRateLimiter:
    """推送频率控制器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {
            "min_interval_seconds": 60,
            "max_per_hour": 10,
            "max_per_day": 50,
            "burst_allowance": 3
        }
        self._push_history: List[datetime] = []
        self._lock = threading.Lock()
    
    def can_push(self, channel: str = None) -> Tuple[bool, str]:
        """检查是否可以推送"""
        with self._lock:
            now = datetime.now()
            
            self._push_history = [t for t in self._push_history 
                                  if (now - t).total_seconds() < 86400]
            
            min_interval = self.config.get("min_interval_seconds", 60)
            if self._push_history:
                last_push = max(self._push_history)
                if (now - last_push).total_seconds() < min_interval:
                    wait_time = min_interval - (now - last_push).total_seconds()
                    return False, f"推送间隔过短，需等待 {wait_time:.0f} 秒"
            
            max_per_hour = self.config.get("max_per_hour", 10)
            hour_ago = now - timedelta(hours=1)
            hourly_count = len([t for t in self._push_history if t > hour_ago])
            if hourly_count >= max_per_hour:
                return False, f"小时推送次数已达上限 ({max_per_hour})"
            
            max_per_day = self.config.get("max_per_day", 50)
            daily_count = len(self._push_history)
            if daily_count >= max_per_day:
                return False, f"今日推送次数已达上限 ({max_per_day})"
            
            return True, "可以推送"
    
    def record_push(self):
        """记录推送"""
        with self._lock:
            self._push_history.append(datetime.now())
    
    def get_stats(self) -> Dict[str, Any]:
        """获取推送统计"""
        with self._lock:
            now = datetime.now()
            hour_ago = now - timedelta(hours=1)
            
            return {
                "total_today": len(self._push_history),
                "last_hour": len([t for t in self._push_history if t > hour_ago]),
                "last_push": max(self._push_history).isoformat() if self._push_history else None,
                "config": self.config
            }


class HistoryQuery:
    """历史记录查询器"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def query_market_trend(self, days: int = 30) -> pd.DataFrame:
        """查询市场趋势"""
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            with sqlite3.connect(self.db.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT trade_date, data_type, data_json FROM market_data
                    WHERE trade_date >= ? AND trade_date <= ?
                    ORDER BY trade_date
                """, (start_date, end_date))
                
                rows = cursor.fetchall()
                if rows:
                    data = []
                    for row in rows:
                        record = json.loads(row[2])
                        record['trade_date'] = row[0]
                        record['data_type'] = row[1]
                        data.append(record)
                    return pd.DataFrame(data)
                return pd.DataFrame()
        except Exception as e:
            logger.error(f"查询市场趋势失败: {e}")
            return pd.DataFrame()
    
    def query_sector_performance(self, sector_name: str = None, days: int = 30) -> pd.DataFrame:
        """查询板块表现"""
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            with sqlite3.connect(self.db.db_path) as conn:
                cursor = conn.cursor()
                if sector_name:
                    cursor.execute("""
                        SELECT trade_date, data_json FROM sector_data
                        WHERE trade_date >= ? AND trade_date <= ? AND sector_name = ?
                        ORDER BY trade_date
                    """, (start_date, end_date, sector_name))
                else:
                    cursor.execute("""
                        SELECT trade_date, data_json FROM sector_data
                        WHERE trade_date >= ? AND trade_date <= ?
                        ORDER BY trade_date
                    """, (start_date, end_date))
                
                rows = cursor.fetchall()
                if rows:
                    data = []
                    for row in rows:
                        record = json.loads(row[1])
                        record['trade_date'] = row[0]
                        data.append(record)
                    return pd.DataFrame(data)
                return pd.DataFrame()
        except Exception as e:
            logger.error(f"查询板块表现失败: {e}")
            return pd.DataFrame()
    
    def query_limit_up_frequency(self, stock_code: str = None, days: int = 30) -> Dict[str, Any]:
        """查询涨停频率"""
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            with sqlite3.connect(self.db.db_path) as conn:
                cursor = conn.cursor()
                if stock_code:
                    cursor.execute("""
                        SELECT trade_date, stock_code, stock_name FROM limit_up_stocks
                        WHERE trade_date >= ? AND trade_date <= ? AND stock_code = ?
                        ORDER BY trade_date
                    """, (start_date, end_date, stock_code))
                else:
                    cursor.execute("""
                        SELECT trade_date, stock_code, stock_name FROM limit_up_stocks
                        WHERE trade_date >= ? AND trade_date <= ?
                        ORDER BY trade_date
                    """, (start_date, end_date))
                
                rows = cursor.fetchall()
                
                daily_counts = {}
                stock_counts = {}
                for row in rows:
                    trade_date = row[0]
                    code = row[1]
                    daily_counts[trade_date] = daily_counts.get(trade_date, 0) + 1
                    stock_counts[code] = stock_counts.get(code, 0) + 1
                
                return {
                    "total_limit_ups": len(rows),
                    "daily_average": len(rows) / days if days > 0 else 0,
                    "daily_counts": daily_counts,
                    "top_stocks": dict(sorted(stock_counts.items(), key=lambda x: x[1], reverse=True)[:10])
                }
        except Exception as e:
            logger.error(f"查询涨停频率失败: {e}")
            return {}


db_manager = DatabaseManager()
push_rate_limiter = PushRateLimiter()
history_query = HistoryQuery(db_manager)
