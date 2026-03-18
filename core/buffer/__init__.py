#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据缓冲模块 - 增强系统数据处理稳定性和可靠性
实现数据接收、暂存、优先级排序、有序释放、过期清理、完整性校验和状态监控
"""

import logging
import threading
import time
import json
import hashlib
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from queue import PriorityQueue
import pickle

logger = logging.getLogger(__name__)


class BufferPriority(Enum):
    """缓冲数据优先级"""
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3
    BACKGROUND = 4


class BufferStatus(Enum):
    """缓冲数据状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass
class BufferItem:
    """缓冲数据项"""
    id: str
    data: Any
    data_type: str
    priority: BufferPriority = BufferPriority.NORMAL
    status: BufferStatus = BufferStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3
    checksum: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: str = ""
    
    def __lt__(self, other):
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.created_at < other.created_at
    
    def calculate_checksum(self) -> str:
        """计算数据校验和"""
        try:
            data_str = json.dumps(self.data, sort_keys=True, default=str)
            return hashlib.md5(data_str.encode()).hexdigest()
        except:
            return hashlib.md5(str(self.data).encode()).hexdigest()
    
    def verify_integrity(self) -> bool:
        """验证数据完整性"""
        if not self.checksum:
            return True
        return self.calculate_checksum() == self.checksum
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "data_type": self.data_type,
            "priority": self.priority.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "retry_count": self.retry_count,
            "checksum": self.checksum,
            "metadata": self.metadata,
            "error_message": self.error_message
        }


@dataclass
class BufferStats:
    """缓冲区统计信息"""
    total_items: int = 0
    pending_items: int = 0
    processing_items: int = 0
    completed_items: int = 0
    failed_items: int = 0
    expired_items: int = 0
    peak_items: int = 0
    total_bytes: int = 0
    avg_processing_time: float = 0.0
    throughput_per_minute: float = 0.0
    last_updated: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_items": self.total_items,
            "pending_items": self.pending_items,
            "processing_items": self.processing_items,
            "completed_items": self.completed_items,
            "failed_items": self.failed_items,
            "expired_items": self.expired_items,
            "peak_items": self.peak_items,
            "total_bytes": self.total_bytes,
            "avg_processing_time": round(self.avg_processing_time, 3),
            "throughput_per_minute": round(self.throughput_per_minute, 2),
            "last_updated": self.last_updated.isoformat()
        }


class BufferConfig:
    """缓冲区配置"""
    
    def __init__(
        self,
        max_items: int = 10000,
        max_bytes: int = 1024 * 1024 * 1024,  # 1GB
        default_ttl_seconds: int = 3600,  # 1小时
        cleanup_interval_seconds: int = 60,
        high_watermark: float = 0.8,
        low_watermark: float = 0.3,
        enable_persistence: bool = True,
        persistence_path: str = "data/buffer"
    ):
        self.max_items = max_items
        self.max_bytes = max_bytes
        self.default_ttl_seconds = default_ttl_seconds
        self.cleanup_interval_seconds = cleanup_interval_seconds
        self.high_watermark = high_watermark
        self.low_watermark = low_watermark
        self.enable_persistence = enable_persistence
        self.persistence_path = persistence_path


class DataBuffer:
    """数据缓冲管理器"""
    
    def __init__(self, config: BufferConfig = None, processor: Callable = None):
        self.config = config or BufferConfig()
        self.processor = processor
        
        self._buffer: Dict[str, BufferItem] = {}
        self._priority_queue: PriorityQueue = PriorityQueue()
        self._processing: Dict[str, BufferItem] = {}
        
        self._stats = BufferStats()
        self._processing_times: List[float] = []
        self._throughput_history: List[Tuple[datetime, int]] = []
        
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        
        self._cleanup_thread = None
        self._monitor_thread = None
        
        self._on_high_watermark: Optional[Callable] = None
        self._on_low_watermark: Optional[Callable] = None
        self._on_item_expired: Optional[Callable] = None
        
        if self.config.enable_persistence:
            self._ensure_persistence_dir()
            self._load_from_disk()
    
    def _ensure_persistence_dir(self):
        """确保持久化目录存在"""
        os.makedirs(self.config.persistence_path, exist_ok=True)
    
    def _generate_id(self) -> str:
        """生成唯一ID"""
        import uuid
        return f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
    
    def _calculate_data_size(self, data: Any) -> int:
        """计算数据大小"""
        try:
            return len(pickle.dumps(data))
        except:
            return len(str(data))
    
    def _update_peak(self):
        """更新峰值记录"""
        current = len(self._buffer) + len(self._processing)
        if current > self._stats.peak_items:
            self._stats.peak_items = current
    
    def _check_watermark(self):
        """检查水位线"""
        usage = self._get_usage_ratio()
        
        if usage >= self.config.high_watermark:
            logger.warning(f"缓冲区达到高水位线: {usage*100:.1f}%")
            if self._on_high_watermark:
                try:
                    self._on_high_watermark(usage)
                except Exception as e:
                    logger.error(f"高水位线回调执行失败: {e}")
        
        elif usage <= self.config.low_watermark:
            if self._on_low_watermark:
                try:
                    self._on_low_watermark(usage)
                except Exception as e:
                    logger.error(f"低水位线回调执行失败: {e}")
    
    def _get_usage_ratio(self) -> float:
        """获取使用率"""
        current_items = len(self._buffer) + len(self._processing)
        return current_items / self.config.max_items
    
    def put(
        self,
        data: Any,
        data_type: str,
        priority: BufferPriority = BufferPriority.NORMAL,
        ttl_seconds: int = None,
        metadata: Dict[str, Any] = None
    ) -> str:
        """
        放入数据到缓冲区
        
        Args:
            data: 数据内容
            data_type: 数据类型
            priority: 优先级
            ttl_seconds: 过期时间（秒）
            metadata: 元数据
            
        Returns:
            数据项ID
        """
        with self._lock:
            current_items = len(self._buffer) + len(self._processing)
            if current_items >= self.config.max_items:
                raise BufferError(f"缓冲区已满: {current_items}/{self.config.max_items}")
            
            item_id = self._generate_id()
            
            expires_at = None
            if ttl_seconds is not None or self.config.default_ttl_seconds > 0:
                ttl = ttl_seconds or self.config.default_ttl_seconds
                expires_at = datetime.now() + timedelta(seconds=ttl)
            
            item = BufferItem(
                id=item_id,
                data=data,
                data_type=data_type,
                priority=priority,
                expires_at=expires_at,
                metadata=metadata or {}
            )
            
            item.checksum = item.calculate_checksum()
            
            self._buffer[item_id] = item
            self._priority_queue.put(item)
            
            self._stats.total_items += 1
            self._stats.pending_items += 1
            self._stats.total_bytes += self._calculate_data_size(data)
            
            self._update_peak()
            self._check_watermark()
            
            if self.config.enable_persistence:
                self._persist_item(item)
            
            logger.debug(f"数据已缓冲: {item_id}, 类型: {data_type}, 优先级: {priority.value}")
            
            return item_id
    
    def get(self, block: bool = True, timeout: float = None) -> Optional[BufferItem]:
        """
        从缓冲区获取数据
        
        Args:
            block: 是否阻塞等待
            timeout: 超时时间
            
        Returns:
            缓冲数据项
        """
        try:
            if block:
                item = self._priority_queue.get(block=True, timeout=timeout)
            else:
                item = self._priority_queue.get_nowait()
            
            with self._lock:
                if item.id not in self._buffer:
                    return None
                
                if item.is_expired():
                    self._handle_expired_item(item)
                    return None
                
                if not item.verify_integrity():
                    logger.error(f"数据完整性校验失败: {item.id}")
                    self._handle_failed_item(item, "数据完整性校验失败")
                    return None
                
                del self._buffer[item.id]
                item.status = BufferStatus.PROCESSING
                item.processing_started_at = datetime.now()
                self._processing[item.id] = item
                
                self._stats.pending_items -= 1
                self._stats.processing_items += 1
                
                return item
                
        except Exception as e:
            if "Empty" not in str(e):
                logger.error(f"获取缓冲数据失败: {e}")
            return None
    
    def ack(self, item_id: str, success: bool = True, error_message: str = None):
        """
        确认数据处理完成
        
        Args:
            item_id: 数据项ID
            success: 是否成功
            error_message: 错误信息
        """
        with self._lock:
            item = self._processing.pop(item_id, None)
            if not item:
                logger.warning(f"确认处理完成时找不到数据项: {item_id}")
                return
            
            item.completed_at = datetime.now()
            
            if success:
                item.status = BufferStatus.COMPLETED
                self._stats.completed_items += 1
                
                processing_time = (item.completed_at - item.processing_started_at).total_seconds()
                self._processing_times.append(processing_time)
                if len(self._processing_times) > 1000:
                    self._processing_times = self._processing_times[-1000:]
                self._stats.avg_processing_time = sum(self._processing_times) / len(self._processing_times)
                
                self._throughput_history.append((datetime.now(), self._stats.completed_items))
                self._cleanup_throughput_history()
                
            else:
                item.retry_count += 1
                item.error_message = error_message or ""
                
                if item.retry_count < item.max_retries:
                    item.status = BufferStatus.PENDING
                    self._buffer[item_id] = item
                    self._priority_queue.put(item)
                    self._stats.pending_items += 1
                    logger.info(f"数据项将重试: {item_id}, 重试次数: {item.retry_count}/{item.max_retries}")
                else:
                    item.status = BufferStatus.FAILED
                    self._stats.failed_items += 1
                    logger.error(f"数据项处理失败: {item_id}, 错误: {error_message}")
            
            self._stats.processing_items -= 1
            self._stats.last_updated = datetime.now()
            
            if self.config.enable_persistence:
                self._remove_persisted_item(item_id)
    
    def _handle_expired_item(self, item: BufferItem):
        """处理过期数据项"""
        item.status = BufferStatus.EXPIRED
        self._stats.expired_items += 1
        self._stats.pending_items -= 1
        
        if item.id in self._buffer:
            del self._buffer[item.id]
        
        logger.warning(f"数据项已过期: {item.id}")
        
        if self._on_item_expired:
            try:
                self._on_item_expired(item)
            except Exception as e:
                logger.error(f"过期回调执行失败: {e}")
    
    def _handle_failed_item(self, item: BufferItem, error_message: str):
        """处理失败数据项"""
        item.status = BufferStatus.FAILED
        item.error_message = error_message
        self._stats.failed_items += 1
        self._stats.pending_items -= 1
        
        if item.id in self._buffer:
            del self._buffer[item.id]
    
    def _cleanup_throughput_history(self):
        """清理吞吐量历史记录"""
        cutoff = datetime.now() - timedelta(minutes=5)
        self._throughput_history = [(t, c) for t, c in self._throughput_history if t > cutoff]
        
        if len(self._throughput_history) >= 2:
            time_diff = (self._throughput_history[-1][0] - self._throughput_history[0][0]).total_seconds()
            if time_diff > 0:
                count_diff = self._throughput_history[-1][1] - self._throughput_history[0][1]
                self._stats.throughput_per_minute = (count_diff / time_diff) * 60
    
    def cleanup_expired(self) -> int:
        """清理过期数据"""
        cleaned = 0
        with self._lock:
            expired_ids = []
            for item_id, item in self._buffer.items():
                if item.is_expired():
                    expired_ids.append(item_id)
            
            for item_id in expired_ids:
                item = self._buffer.pop(item_id)
                self._handle_expired_item(item)
                cleaned += 1
            
            if cleaned > 0:
                logger.info(f"清理过期数据: {cleaned}条")
        
        return cleaned
    
    def _cleanup_loop(self):
        """清理循环"""
        while not self._stop_event.is_set():
            try:
                self.cleanup_expired()
                
                if self.config.enable_persistence:
                    self._persist_all()
                
            except Exception as e:
                logger.error(f"清理循环错误: {e}")
            
            self._stop_event.wait(self.config.cleanup_interval_seconds)
    
    def _persist_item(self, item: BufferItem):
        """持久化单个数据项"""
        try:
            file_path = os.path.join(self.config.persistence_path, f"{item.id}.pkl")
            with open(file_path, 'wb') as f:
                pickle.dump(item, f)
        except Exception as e:
            logger.error(f"持久化数据项失败: {item.id}, 错误: {e}")
    
    def _remove_persisted_item(self, item_id: str):
        """删除持久化文件"""
        try:
            file_path = os.path.join(self.config.persistence_path, f"{item_id}.pkl")
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            logger.error(f"删除持久化文件失败: {item_id}, 错误: {e}")
    
    def _persist_all(self):
        """持久化所有数据"""
        try:
            with self._lock:
                for item in list(self._buffer.values()) + list(self._processing.values()):
                    self._persist_item(item)
        except Exception as e:
            logger.error(f"批量持久化失败: {e}")
    
    def _load_from_disk(self):
        """从磁盘加载数据"""
        try:
            files = [f for f in os.listdir(self.config.persistence_path) if f.endswith('.pkl')]
            loaded = 0
            
            for filename in files:
                try:
                    file_path = os.path.join(self.config.persistence_path, filename)
                    with open(file_path, 'rb') as f:
                        item = pickle.load(f)
                    
                    if item.is_expired():
                        os.remove(file_path)
                        continue
                    
                    self._buffer[item.id] = item
                    self._priority_queue.put(item)
                    self._stats.total_items += 1
                    self._stats.pending_items += 1
                    loaded += 1
                    
                except Exception as e:
                    logger.error(f"加载数据项失败: {filename}, 错误: {e}")
            
            if loaded > 0:
                logger.info(f"从磁盘加载缓冲数据: {loaded}条")
                
        except Exception as e:
            logger.error(f"从磁盘加载数据失败: {e}")
    
    def start(self):
        """启动缓冲区"""
        self._stop_event.clear()
        
        self._cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self._cleanup_thread.start()
        
        logger.info("数据缓冲区已启动")
    
    def stop(self):
        """停止缓冲区"""
        self._stop_event.set()
        
        if self._cleanup_thread:
            self._cleanup_thread.join(timeout=5)
        
        if self.config.enable_persistence:
            self._persist_all()
        
        logger.info("数据缓冲区已停止")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            self._stats.last_updated = datetime.now()
            return self._stats.to_dict()
    
    def get_status(self) -> Dict[str, Any]:
        """获取缓冲区状态"""
        with self._lock:
            return {
                "is_running": not self._stop_event.is_set(),
                "usage_ratio": self._get_usage_ratio(),
                "current_items": len(self._buffer) + len(self._processing),
                "max_items": self.config.max_items,
                "pending_items": len(self._buffer),
                "processing_items": len(self._processing),
                "stats": self.get_stats()
            }
    
    def get_items_by_type(self, data_type: str) -> List[Dict[str, Any]]:
        """按类型获取数据项"""
        with self._lock:
            return [item.to_dict() for item in self._buffer.values() if item.data_type == data_type]
    
    def get_items_by_priority(self, priority: BufferPriority) -> List[Dict[str, Any]]:
        """按优先级获取数据项"""
        with self._lock:
            return [item.to_dict() for item in self._buffer.values() if item.priority == priority]
    
    def clear(self):
        """清空缓冲区"""
        with self._lock:
            self._buffer.clear()
            self._processing.clear()
            
            while not self._priority_queue.empty():
                try:
                    self._priority_queue.get_nowait()
                except:
                    break
            
            self._stats = BufferStats()
            
            if self.config.enable_persistence:
                for f in os.listdir(self.config.persistence_path):
                    if f.endswith('.pkl'):
                        os.remove(os.path.join(self.config.persistence_path, f))
            
            logger.info("缓冲区已清空")
    
    def set_callbacks(
        self,
        on_high_watermark: Callable = None,
        on_low_watermark: Callable = None,
        on_item_expired: Callable = None
    ):
        """设置回调函数"""
        self._on_high_watermark = on_high_watermark
        self._on_low_watermark = on_low_watermark
        self._on_item_expired = on_item_expired
    
    def flush_to_processor(self, batch_size: int = 100) -> int:
        """将缓冲数据刷新到处理器"""
        if not self.processor:
            logger.warning("未设置处理器，无法刷新数据")
            return 0
        
        processed = 0
        for _ in range(batch_size):
            item = self.get(block=False)
            if not item:
                break
            
            try:
                result = self.processor(item.data, item.data_type, item.metadata)
                self.ack(item.id, success=True)
                processed += 1
            except Exception as e:
                self.ack(item.id, success=False, error_message=str(e))
        
        return processed


class BufferError(Exception):
    """缓冲区错误"""
    pass


data_buffer = DataBuffer()
