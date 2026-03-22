#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
熔断器 - v2.0新增

功能描述：
    实现交易熔断机制
    防止连续亏损扩大
"""

import logging
import sqlite3
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, date
from pathlib import Path

logger = logging.getLogger(__name__)


class CircuitBreaker:
    """
    熔断器 - v2.0新增
    
    熔断规则：
        1. 连续2笔止损 → 当日暂停
        2. 当日亏损超3笔 → 暂停
        3. 每日重置
    """
    
    DEFAULT_RULES = {
        "consecutive_loss_limit": 2,
        "daily_loss_limit": 3,
        "daily_trade_limit": 5,
    }
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            from config.settings import DATA_DIR
            db_path = str(DATA_DIR / "database" / "t1_strategy.db")
        
        self.db_path = db_path
        self.rules = self.DEFAULT_RULES.copy()
        self._ensure_database()
        self._load_state()
    
    def _ensure_database(self):
        """确保数据库和表存在"""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS circuit_breaker_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL UNIQUE,
                consecutive_losses INTEGER DEFAULT 0,
                daily_trades INTEGER DEFAULT 0,
                daily_losses INTEGER DEFAULT 0,
                is_triggered BOOLEAN DEFAULT FALSE,
                trigger_reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def _load_state(self):
        """加载当日状态"""
        today = date.today().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT consecutive_losses, daily_trades, daily_losses, is_triggered, trigger_reason
            FROM circuit_breaker_state WHERE date = ?
        """, (today,))
        
        row = cursor.fetchone()
        
        if row:
            self.consecutive_losses = row[0] or 0
            self.daily_trades = row[1] or 0
            self.daily_losses = row[2] or 0
            self.is_triggered = bool(row[3])
            self.trigger_reason = row[4] or ""
        else:
            self.consecutive_losses = 0
            self.daily_trades = 0
            self.daily_losses = 0
            self.is_triggered = False
            self.trigger_reason = ""
            
            cursor.execute("""
                INSERT INTO circuit_breaker_state (date, consecutive_losses, daily_trades, daily_losses)
                VALUES (?, 0, 0, 0)
            """, (today,))
            conn.commit()
        
        conn.close()
    
    def _save_state(self):
        """保存状态"""
        today = date.today().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE circuit_breaker_state 
            SET consecutive_losses = ?, 
                daily_trades = ?, 
                daily_losses = ?, 
                is_triggered = ?, 
                trigger_reason = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE date = ?
        """, (
            self.consecutive_losses,
            self.daily_trades,
            self.daily_losses,
            self.is_triggered,
            self.trigger_reason,
            today,
        ))
        
        conn.commit()
        conn.close()
    
    def check_tradable(self) -> Tuple[bool, str]:
        """
        检查是否可交易
        
        Returns:
            Tuple[bool, str]: (是否可交易, 原因)
        """
        self._check_reset()
        
        if self.is_triggered:
            return False, self.trigger_reason
        
        if self.consecutive_losses >= self.rules["consecutive_loss_limit"]:
            return False, f"连续{self.consecutive_losses}笔止损，当日暂停操作"
        
        if self.daily_losses >= self.rules["daily_loss_limit"]:
            return False, f"当日亏损{self.daily_losses}笔，暂停操作"
        
        return True, "可交易"
    
    def record_trade(self, result: str, profit_pct: float = 0):
        """
        记录交易结果
        
        Args:
            result: 交易结果 (win/loss)
            profit_pct: 盈亏比例
        """
        self._check_reset()
        
        self.daily_trades += 1
        
        if result == "loss" or profit_pct < 0:
            self.consecutive_losses += 1
            self.daily_losses += 1
            logger.warning(f"记录亏损交易，连续亏损{self.consecutive_losses}次")
        else:
            self.consecutive_losses = 0
            logger.info(f"记录盈利交易，重置连续亏损计数")
        
        if self.consecutive_losses >= self.rules["consecutive_loss_limit"]:
            self.is_triggered = True
            self.trigger_reason = f"连续{self.consecutive_losses}笔止损触发熔断"
        
        if self.daily_losses >= self.rules["daily_loss_limit"]:
            self.is_triggered = True
            self.trigger_reason = f"当日亏损{self.daily_losses}笔触发熔断"
        
        self._save_state()
    
    def check_triggered(self) -> bool:
        """检查是否触发熔断"""
        self._check_reset()
        tradable, _ = self.check_tradable()
        return not tradable
    
    def _check_reset(self):
        """检查是否需要重置（新的一天）"""
        today = date.today().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT date FROM circuit_breaker_state WHERE date = ?", (today,))
        row = cursor.fetchone()
        
        if not row:
            self.consecutive_losses = 0
            self.daily_trades = 0
            self.daily_losses = 0
            self.is_triggered = False
            self.trigger_reason = ""
            
            cursor.execute("""
                INSERT INTO circuit_breaker_state (date, consecutive_losses, daily_trades, daily_losses)
                VALUES (?, 0, 0, 0)
            """, (today,))
            conn.commit()
        
        conn.close()
    
    def reset(self):
        """手动重置熔断状态"""
        self.consecutive_losses = 0
        self.daily_trades = 0
        self.daily_losses = 0
        self.is_triggered = False
        self.trigger_reason = ""
        
        self._save_state()
        logger.info("熔断状态已重置")
    
    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        self._check_reset()
        
        return {
            "consecutive_losses": self.consecutive_losses,
            "daily_trades": self.daily_trades,
            "daily_losses": self.daily_losses,
            "is_triggered": self.is_triggered,
            "trigger_reason": self.trigger_reason,
            "rules": self.rules,
        }


circuit_breaker = CircuitBreaker()
