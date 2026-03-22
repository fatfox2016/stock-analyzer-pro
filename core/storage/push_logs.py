#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
推送日志数据库系统 - 完整记录推送结果、标准化处理、历史档案管理
支持数据追溯、检索分析，确保数据安全性、完整性和可扩展性
"""

import logging
import sqlite3
import json
import os
import hashlib
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import pandas as pd
import gzip
import shutil

logger = logging.getLogger(__name__)


class PushStatus(Enum):
    """推送状态"""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRY = "retry"
    CANCELLED = "cancelled"


class PushChannel(Enum):
    """推送渠道"""
    FEISHU = "feishu"
    EMAIL = "email"
    WEBHOOK = "webhook"
    SYSTEM = "system"
    SMS = "sms"
    WECHAT = "wechat"


class DataType(Enum):
    """数据类型"""
    MARKET_DAILY = "market_daily"
    MARKET_30MIN = "market_30min"
    MARKET_MIDDAY = "market_midday"
    SECTOR_ANALYSIS = "sector_analysis"
    STOCK_ANALYSIS = "stock_analysis"
    RISK_ALERT = "risk_alert"
    LIMIT_UP = "limit_up"
    CAPITAL_FLOW = "capital_flow"
    CUSTOM = "custom"


@dataclass
class PushRecord:
    """推送记录"""
    id: Optional[int] = None
    push_id: str = ""
    channel: str = ""
    data_type: str = ""
    title: str = ""
    content: str = ""
    content_hash: str = ""
    recipient: str = ""
    status: str = PushStatus.PENDING.value
    error_message: str = ""
    retry_count: int = 0
    push_time: str = ""
    response_time_ms: int = 0
    response_data: str = ""
    metadata: str = ""
    created_at: str = ""
    updated_at: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DailyPushSummary:
    """每日推送汇总"""
    id: Optional[int] = None
    date: str = ""
    total_pushes: int = 0
    success_count: int = 0
    failed_count: int = 0
    retry_count: int = 0
    avg_response_time_ms: float = 0.0
    channels_used: str = ""
    data_types_pushed: str = ""
    first_push_time: str = ""
    last_push_time: str = ""
    error_summary: str = ""
    created_at: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ArchiveRecord:
    """归档记录"""
    id: Optional[int] = None
    archive_id: str = ""
    archive_type: str = ""
    date_range_start: str = ""
    date_range_end: str = ""
    record_count: int = 0
    file_path: str = ""
    file_size_bytes: int = 0
    checksum: str = ""
    compression_ratio: float = 0.0
    created_at: str = ""
    expires_at: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PushLogDatabase:
    """推送日志数据库管理器"""
    
    def __init__(self, db_path: str = None, archive_dir: str = None):
        self.db_path = db_path or "data/logs/push_logs.db"
        self.archive_dir = archive_dir or "data/logs/archive"
        self._lock = threading.RLock()
        
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(self.archive_dir, exist_ok=True)
        
        self._init_database()
        
        logger.info(f"推送日志数据库初始化完成: {self.db_path}")
    
    def _init_database(self):
        """初始化数据库表结构"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS push_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    push_id TEXT UNIQUE NOT NULL,
                    channel TEXT NOT NULL,
                    data_type TEXT NOT NULL,
                    title TEXT,
                    content TEXT,
                    content_hash TEXT,
                    recipient TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    error_message TEXT,
                    retry_count INTEGER DEFAULT 0,
                    push_time TEXT,
                    response_time_ms INTEGER DEFAULT 0,
                    response_data TEXT,
                    metadata TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_push_summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT UNIQUE NOT NULL,
                    total_pushes INTEGER DEFAULT 0,
                    success_count INTEGER DEFAULT 0,
                    failed_count INTEGER DEFAULT 0,
                    retry_count INTEGER DEFAULT 0,
                    avg_response_time_ms REAL DEFAULT 0,
                    channels_used TEXT,
                    data_types_pushed TEXT,
                    first_push_time TEXT,
                    last_push_time TEXT,
                    error_summary TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS archive_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    archive_id TEXT UNIQUE NOT NULL,
                    archive_type TEXT NOT NULL,
                    date_range_start TEXT NOT NULL,
                    date_range_end TEXT NOT NULL,
                    record_count INTEGER DEFAULT 0,
                    file_path TEXT NOT NULL,
                    file_size_bytes INTEGER DEFAULT 0,
                    checksum TEXT NOT NULL,
                    compression_ratio REAL DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    expires_at TEXT
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS push_content_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    template_id TEXT UNIQUE NOT NULL,
                    template_name TEXT NOT NULL,
                    data_type TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    content_template TEXT NOT NULL,
                    variables TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    is_active INTEGER DEFAULT 1
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS data_integrity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    log_type TEXT NOT NULL,
                    table_name TEXT NOT NULL,
                    record_id TEXT,
                    operation TEXT NOT NULL,
                    old_value TEXT,
                    new_value TEXT,
                    checksum TEXT,
                    verified INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_time ON push_records(push_time)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_status ON push_records(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_channel ON push_records(channel)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_data_type ON push_records(data_type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_date ON push_records(date(push_time))")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_summary_date ON daily_push_summaries(date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_archive_date ON archive_records(date_range_start)")
            
            conn.commit()
    
    def _generate_push_id(self) -> str:
        """生成唯一推送ID"""
        import uuid
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
        return f"PUSH_{timestamp}_{uuid.uuid4().hex[:8]}"
    
    def _calculate_content_hash(self, content: str) -> str:
        """计算内容哈希值"""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()[:16]
    
    def record_push(
        self,
        channel: str,
        data_type: str,
        title: str,
        content: str,
        recipient: str = "",
        status: str = PushStatus.PENDING.value,
        error_message: str = "",
        response_time_ms: int = 0,
        response_data: Dict = None,
        metadata: Dict = None
    ) -> str:
        """记录推送日志"""
        with self._lock:
            push_id = self._generate_push_id()
            content_hash = self._calculate_content_hash(content)
            push_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO push_records 
                    (push_id, channel, data_type, title, content, content_hash, recipient,
                     status, error_message, push_time, response_time_ms, response_data, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    push_id, channel, data_type, title, content, content_hash, recipient,
                    status, error_message, push_time, response_time_ms,
                    json.dumps(response_data, ensure_ascii=False) if response_data else None,
                    json.dumps(metadata, ensure_ascii=False) if metadata else None
                ))
                conn.commit()
            
            self._log_integrity("push_records", push_id, "INSERT", None, {"push_id": push_id})
            
            logger.debug(f"记录推送日志: {push_id}, 渠道: {channel}, 状态: {status}")
            return push_id
    
    def update_push_status(
        self,
        push_id: str,
        status: str,
        error_message: str = "",
        response_time_ms: int = 0,
        response_data: Dict = None
    ) -> bool:
        """更新推送状态"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("SELECT status FROM push_records WHERE push_id = ?", (push_id,))
                row = cursor.fetchone()
                old_status = row[0] if row else None
                
                cursor.execute("""
                    UPDATE push_records 
                    SET status = ?, error_message = ?, response_time_ms = ?, 
                        response_data = ?, updated_at = ?,
                        retry_count = CASE WHEN status = 'retry' THEN retry_count + 1 ELSE retry_count END
                    WHERE push_id = ?
                """, (
                    status, error_message, response_time_ms,
                    json.dumps(response_data, ensure_ascii=False) if response_data else None,
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    push_id
                ))
                conn.commit()
                
                self._log_integrity("push_records", push_id, "UPDATE", 
                                   {"status": old_status}, {"status": status})
                
                return cursor.rowcount > 0
    
    def get_push_record(self, push_id: str) -> Optional[PushRecord]:
        """获取单条推送记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM push_records WHERE push_id = ?", (push_id,))
            row = cursor.fetchone()
            if row:
                return self._row_to_push_record(row)
        return None
    
    def query_push_records(
        self,
        start_date: str = None,
        end_date: str = None,
        channel: str = None,
        data_type: str = None,
        status: str = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[PushRecord]:
        """查询推送记录"""
        conditions = []
        params = []
        
        if start_date:
            conditions.append("date(push_time) >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date(push_time) <= ?")
            params.append(end_date)
        if channel:
            conditions.append("channel = ?")
            params.append(channel)
        if data_type:
            conditions.append("data_type = ?")
            params.append(data_type)
        if status:
            conditions.append("status = ?")
            params.append(status)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT * FROM push_records 
                WHERE {where_clause}
                ORDER BY push_time DESC
                LIMIT ? OFFSET ?
            """, params + [limit, offset])
            
            rows = cursor.fetchall()
            return [self._row_to_push_record(row) for row in rows]
    
    def _row_to_push_record(self, row: tuple) -> PushRecord:
        """将数据库行转换为PushRecord对象"""
        return PushRecord(
            id=row[0],
            push_id=row[1],
            channel=row[2],
            data_type=row[3],
            title=row[4],
            content=row[5],
            content_hash=row[6],
            recipient=row[7],
            status=row[8],
            error_message=row[9],
            retry_count=row[10],
            push_time=row[11],
            response_time_ms=row[12],
            response_data=row[13],
            metadata=row[14],
            created_at=row[15],
            updated_at=row[16]
        )
    
    def generate_daily_summary(self, date: str = None) -> DailyPushSummary:
        """生成每日推送汇总"""
        date = date or datetime.now().strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = 'retry' THEN 1 ELSE 0 END) as retry,
                    AVG(response_time_ms) as avg_time,
                    GROUP_CONCAT(DISTINCT channel) as channels,
                    GROUP_CONCAT(DISTINCT data_type) as data_types,
                    MIN(push_time) as first_push,
                    MAX(push_time) as last_push
                FROM push_records
                WHERE date(push_time) = ?
            """, (date,))
            
            row = cursor.fetchone()
            
            cursor.execute("""
                SELECT error_message, COUNT(*) as cnt
                FROM push_records
                WHERE date(push_time) = ? AND status = 'failed'
                GROUP BY error_message
                ORDER BY cnt DESC
                LIMIT 5
            """, (date,))
            
            error_summary = json.dumps([{"error": e[0], "count": e[1]} for e in cursor.fetchall()])
            
            summary = DailyPushSummary(
                date=date,
                total_pushes=row[0] or 0,
                success_count=row[1] or 0,
                failed_count=row[2] or 0,
                retry_count=row[3] or 0,
                avg_response_time_ms=row[4] or 0,
                channels_used=row[5] or "",
                data_types_pushed=row[6] or "",
                first_push_time=row[7] or "",
                last_push_time=row[8] or "",
                error_summary=error_summary,
                created_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )
            
            cursor.execute("""
                INSERT OR REPLACE INTO daily_push_summaries
                (date, total_pushes, success_count, failed_count, retry_count,
                 avg_response_time_ms, channels_used, data_types_pushed,
                 first_push_time, last_push_time, error_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                summary.date, summary.total_pushes, summary.success_count,
                summary.failed_count, summary.retry_count, summary.avg_response_time_ms,
                summary.channels_used, summary.data_types_pushed,
                summary.first_push_time, summary.last_push_time, summary.error_summary
            ))
            conn.commit()
            
            return summary
    
    def get_daily_summary(self, date: str) -> Optional[DailyPushSummary]:
        """获取每日汇总"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM daily_push_summaries WHERE date = ?", (date,))
            row = cursor.fetchone()
            if row:
                return DailyPushSummary(
                    id=row[0], date=row[1], total_pushes=row[2],
                    success_count=row[3], failed_count=row[4], retry_count=row[5],
                    avg_response_time_ms=row[6], channels_used=row[7],
                    data_types_pushed=row[8], first_push_time=row[9],
                    last_push_time=row[10], error_summary=row[11], created_at=row[12]
                )
        return None
    
    def get_date_range_summaries(
        self,
        start_date: str,
        end_date: str
    ) -> List[DailyPushSummary]:
        """获取日期范围内的汇总"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM daily_push_summaries
                WHERE date >= ? AND date <= ?
                ORDER BY date
            """, (start_date, end_date))
            
            rows = cursor.fetchall()
            return [DailyPushSummary(
                id=row[0], date=row[1], total_pushes=row[2],
                success_count=row[3], failed_count=row[4], retry_count=row[5],
                avg_response_time_ms=row[6], channels_used=row[7],
                data_types_pushed=row[8], first_push_time=row[9],
                last_push_time=row[10], error_summary=row[11], created_at=row[12]
            ) for row in rows]
    
    def archive_old_records(
        self,
        days_old: int = 90,
        compress: bool = True
    ) -> ArchiveRecord:
        """归档旧记录"""
        cutoff_date = (datetime.now() - timedelta(days=days_old)).strftime('%Y-%m-%d')
        
        with self._lock:
            import uuid
            archive_id = f"ARCH_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
            
            records = self.query_push_records(end_date=cutoff_date, limit=100000)
            
            if not records:
                logger.info("没有需要归档的记录")
                return None
            
            records_data = [r.to_dict() for r in records]
            json_data = json.dumps(records_data, ensure_ascii=False, default=str)
            
            archive_filename = f"push_records_{cutoff_date}_{archive_id}.json"
            if compress:
                archive_filename += ".gz"
                archive_path = os.path.join(self.archive_dir, archive_filename)
                with gzip.open(archive_path, 'wt', encoding='utf-8') as f:
                    f.write(json_data)
            else:
                archive_path = os.path.join(self.archive_dir, archive_filename)
                with open(archive_path, 'w', encoding='utf-8') as f:
                    f.write(json_data)
            
            file_size = os.path.getsize(archive_path)
            checksum = self._calculate_file_checksum(archive_path)
            
            original_size = len(json_data.encode('utf-8'))
            compression_ratio = (1 - file_size / original_size) * 100 if compress else 0
            
            date_range_start = min(r.push_time[:10] for r in records if r.push_time)
            date_range_end = max(r.push_time[:10] for r in records if r.push_time)
            
            archive_record = ArchiveRecord(
                archive_id=archive_id,
                archive_type="push_records",
                date_range_start=date_range_start,
                date_range_end=date_range_end,
                record_count=len(records),
                file_path=archive_path,
                file_size_bytes=file_size,
                checksum=checksum,
                compression_ratio=compression_ratio,
                created_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                expires_at=(datetime.now() + timedelta(days=365*3)).strftime('%Y-%m-%d')
            )
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO archive_records
                    (archive_id, archive_type, date_range_start, date_range_end,
                     record_count, file_path, file_size_bytes, checksum,
                     compression_ratio, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    archive_record.archive_id, archive_record.archive_type,
                    archive_record.date_range_start, archive_record.date_range_end,
                    archive_record.record_count, archive_record.file_path,
                    archive_record.file_size_bytes, archive_record.checksum,
                    archive_record.compression_ratio, archive_record.created_at,
                    archive_record.expires_at
                ))
                
                cursor.execute("""
                    DELETE FROM push_records WHERE date(push_time) <= ?
                """, (cutoff_date,))
                
                conn.commit()
            
            logger.info(f"归档完成: {archive_id}, 记录数: {len(records)}, 文件大小: {file_size}字节")
            return archive_record
    
    def _calculate_file_checksum(self, file_path: str) -> str:
        """计算文件校验和"""
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                sha256.update(chunk)
        return sha256.hexdigest()
    
    def restore_from_archive(self, archive_id: str) -> int:
        """从归档恢复数据"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM archive_records WHERE archive_id = ?", (archive_id,))
            row = cursor.fetchone()
            
            if not row:
                raise ValueError(f"归档记录不存在: {archive_id}")
            
            archive_path = row[6]
            
            if not os.path.exists(archive_path):
                raise FileNotFoundError(f"归档文件不存在: {archive_path}")
            
            current_checksum = self._calculate_file_checksum(archive_path)
            if current_checksum != row[8]:
                raise ValueError("归档文件校验失败，文件可能已损坏")
            
            if archive_path.endswith('.gz'):
                with gzip.open(archive_path, 'rt', encoding='utf-8') as f:
                    records_data = json.load(f)
            else:
                with open(archive_path, 'r', encoding='utf-8') as f:
                    records_data = json.load(f)
            
            restored_count = 0
            for record in records_data:
                try:
                    cursor.execute("""
                        INSERT OR IGNORE INTO push_records
                        (push_id, channel, data_type, title, content, content_hash,
                         recipient, status, error_message, retry_count, push_time,
                         response_time_ms, response_data, metadata, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        record['push_id'], record['channel'], record['data_type'],
                        record['title'], record['content'], record['content_hash'],
                        record['recipient'], record['status'], record['error_message'],
                        record['retry_count'], record['push_time'], record['response_time_ms'],
                        record['response_data'], record['metadata'],
                        record['created_at'], record['updated_at']
                    ))
                    restored_count += 1
                except Exception as e:
                    logger.error(f"恢复记录失败: {record['push_id']}, 错误: {e}")
            
            conn.commit()
            logger.info(f"从归档恢复完成: {archive_id}, 恢复记录数: {restored_count}")
            return restored_count
    
    def _log_integrity(
        self,
        table_name: str,
        record_id: str,
        operation: str,
        old_value: Dict = None,
        new_value: Dict = None
    ):
        """记录数据完整性日志"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            checksum = self._calculate_content_hash(
                json.dumps({"old": old_value, "new": new_value}, default=str)
            )
            cursor.execute("""
                INSERT INTO data_integrity_logs
                (log_type, table_name, record_id, operation, old_value, new_value, checksum)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                "data_change", table_name, record_id, operation,
                json.dumps(old_value, default=str) if old_value else None,
                json.dumps(new_value, default=str) if new_value else None,
                checksum
            ))
            conn.commit()
    
    def verify_data_integrity(self, date: str = None) -> Dict[str, Any]:
        """验证数据完整性"""
        date = date or datetime.now().strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT COUNT(*) FROM push_records WHERE date(push_time) = ?
            """, (date,))
            record_count = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT COUNT(*) FROM data_integrity_logs 
                WHERE date(created_at) = ?
            """, (date,))
            log_count = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT push_id, content_hash FROM push_records 
                WHERE date(push_time) = ?
            """, (date,))
            
            verified_count = 0
            mismatch_count = 0
            for row in cursor.fetchall():
                push_id, stored_hash = row
                cursor.execute("""
                    SELECT content FROM push_records WHERE push_id = ?
                """, (push_id,))
                content = cursor.fetchone()[0]
                if content:
                    calculated_hash = self._calculate_content_hash(content)
                    if calculated_hash == stored_hash:
                        verified_count += 1
                    else:
                        mismatch_count += 1
            
            return {
                "date": date,
                "record_count": record_count,
                "integrity_log_count": log_count,
                "verified_count": verified_count,
                "mismatch_count": mismatch_count,
                "integrity_rate": f"{(verified_count/record_count*100):.2f}%" if record_count > 0 else "100%"
            }
    
    def get_statistics(
        self,
        start_date: str = None,
        end_date: str = None
    ) -> Dict[str, Any]:
        """获取统计数据"""
        start_date = start_date or (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        end_date = end_date or datetime.now().strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    AVG(response_time_ms) as avg_response_time
                FROM push_records
                WHERE date(push_time) >= ? AND date(push_time) <= ?
            """, (start_date, end_date))
            
            row = cursor.fetchone()
            
            cursor.execute("""
                SELECT channel, COUNT(*) as cnt
                FROM push_records
                WHERE date(push_time) >= ? AND date(push_time) <= ?
                GROUP BY channel
                ORDER BY cnt DESC
            """, (start_date, end_date))
            
            channel_stats = [{"channel": r[0], "count": r[1]} for r in cursor.fetchall()]
            
            cursor.execute("""
                SELECT data_type, COUNT(*) as cnt
                FROM push_records
                WHERE date(push_time) >= ? AND date(push_time) <= ?
                GROUP BY data_type
                ORDER BY cnt DESC
            """, (start_date, end_date))
            
            data_type_stats = [{"data_type": r[0], "count": r[1]} for r in cursor.fetchall()]
            
            cursor.execute("""
                SELECT date(push_time) as dt, COUNT(*) as cnt,
                       SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success_cnt
                FROM push_records
                WHERE date(push_time) >= ? AND date(push_time) <= ?
                GROUP BY dt
                ORDER BY dt
            """, (start_date, end_date))
            
            daily_trend = [{
                "date": r[0], "total": r[1], "success": r[2],
                "success_rate": f"{(r[2]/r[1]*100):.1f}%" if r[1] > 0 else "0%"
            } for r in cursor.fetchall()]
            
            return {
                "period": {"start": start_date, "end": end_date},
                "summary": {
                    "total_pushes": row[0] or 0,
                    "success_count": row[1] or 0,
                    "failed_count": row[2] or 0,
                    "success_rate": f"{((row[1] or 0)/(row[0] or 1)*100):.1f}%",
                    "avg_response_time_ms": round(row[3] or 0, 2)
                },
                "by_channel": channel_stats,
                "by_data_type": data_type_stats,
                "daily_trend": daily_trend
            }
    
    def export_to_dataframe(
        self,
        start_date: str = None,
        end_date: str = None
    ) -> pd.DataFrame:
        """导出数据为DataFrame"""
        records = self.query_push_records(
            start_date=start_date,
            end_date=end_date,
            limit=100000
        )
        
        if not records:
            return pd.DataFrame()
        
        df = pd.DataFrame([r.to_dict() for r in records])
        df['push_time'] = pd.to_datetime(df['push_time'])
        df['created_at'] = pd.to_datetime(df['created_at'])
        
        return df
    
    def search_content(
        self,
        keyword: str,
        start_date: str = None,
        end_date: str = None,
        limit: int = 100
    ) -> List[PushRecord]:
        """搜索推送内容"""
        conditions = ["content LIKE ? OR title LIKE ?"]
        params = [f"%{keyword}%", f"%{keyword}%"]
        
        if start_date:
            conditions.append("date(push_time) >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("date(push_time) <= ?")
            params.append(end_date)
        
        where_clause = " AND ".join(conditions)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT * FROM push_records 
                WHERE {where_clause}
                ORDER BY push_time DESC
                LIMIT ?
            """, params + [limit])
            
            rows = cursor.fetchall()
            return [self._row_to_push_record(row) for row in rows]
    
    def cleanup_old_logs(self, retention_days: int = 30) -> int:
        """清理旧的完整性日志"""
        cutoff_date = (datetime.now() - timedelta(days=retention_days)).strftime('%Y-%m-%d')
        
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM data_integrity_logs WHERE date(created_at) < ?
                """, (cutoff_date,))
                deleted_count = cursor.rowcount
                conn.commit()
            
            logger.info(f"清理旧日志完成: 删除 {deleted_count} 条记录")
            return deleted_count
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM push_records")
            push_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM daily_push_summaries")
            summary_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM archive_records")
            archive_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT MIN(push_time), MAX(push_time) FROM push_records")
            date_range = cursor.fetchone()
            
            return {
                "database_path": self.db_path,
                "database_size_mb": round(db_size / (1024 * 1024), 2),
                "push_records_count": push_count,
                "daily_summaries_count": summary_count,
                "archive_records_count": archive_count,
                "date_range": {
                    "start": date_range[0],
                    "end": date_range[1]
                } if date_range[0] else None,
                "archive_directory": self.archive_dir
            }


push_log_db = PushLogDatabase()
