#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务调度器 - 定时任务管理、依赖关系、失败重试和日志记录
"""

import logging
import threading
import time
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from queue import PriorityQueue
import traceback

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class TaskPriority(Enum):
    """任务优先级"""
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3


@dataclass
class Task:
    """任务定义"""
    id: str
    name: str
    func: Callable
    task_type: str = "general"
    priority: TaskPriority = TaskPriority.NORMAL
    cron_expression: str = None
    interval_seconds: int = None
    next_run_time: datetime = None
    dependencies: List[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3
    retry_delay: int = 60
    timeout: int = 300
    enabled: bool = True
    last_run_time: datetime = None
    last_run_status: TaskStatus = None
    last_error: str = None
    run_count: int = 0
    
    def __lt__(self, other):
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return (self.next_run_time or datetime.max) < (other.next_run_time or datetime.max)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "task_type": self.task_type,
            "priority": self.priority.value,
            "cron_expression": self.cron_expression,
            "interval_seconds": self.interval_seconds,
            "next_run_time": self.next_run_time.isoformat() if self.next_run_time else None,
            "dependencies": self.dependencies,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "enabled": self.enabled,
            "last_run_time": self.last_run_time.isoformat() if self.last_run_time else None,
            "last_run_status": self.last_run_status.value if self.last_run_status else None,
            "last_error": self.last_error,
            "run_count": self.run_count
        }


@dataclass
class TaskResult:
    """任务执行结果"""
    task_id: str
    status: TaskStatus
    started_at: datetime
    completed_at: datetime = None
    result: Any = None
    error: str = None
    duration_seconds: float = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "result": self.result if not callable(self.result) else None,
            "error": self.error,
            "duration_seconds": self.duration_seconds
        }


class CronParser:
    """Cron表达式解析器"""
    
    @staticmethod
    def parse(expression: str) -> Dict[str, Any]:
        """解析Cron表达式"""
        parts = expression.split()
        if len(parts) != 5:
            raise ValueError(f"无效的Cron表达式: {expression}")
        
        return {
            "minute": parts[0],
            "hour": parts[1],
            "day_of_month": parts[2],
            "month": parts[3],
            "day_of_week": parts[4]
        }
    
    @staticmethod
    def get_next_run_time(expression: str, from_time: datetime = None) -> datetime:
        """获取下次运行时间"""
        from_time = from_time or datetime.now()
        parsed = CronParser.parse(expression)
        
        next_time = from_time.replace(second=0, microsecond=0)
        
        for _ in range(10000):
            next_time += timedelta(minutes=1)
            
            if not CronParser._match_field(parsed["minute"], next_time.minute, 0, 59):
                continue
            if not CronParser._match_field(parsed["hour"], next_time.hour, 0, 23):
                continue
            if not CronParser._match_field(parsed["day_of_month"], next_time.day, 1, 31):
                continue
            if not CronParser._match_field(parsed["month"], next_time.month, 1, 12):
                continue
            if not CronParser._match_field(parsed["day_of_week"], next_time.weekday(), 0, 6):
                continue
            
            return next_time
        
        return None
    
    @staticmethod
    def _match_field(field: str, value: int, min_val: int, max_val: int) -> bool:
        """匹配字段"""
        if field == "*":
            return True
        
        if "/" in field:
            base, step = field.split("/")
            step = int(step)
            if base == "*":
                return (value - min_val) % step == 0
            else:
                return value >= int(base) and (value - int(base)) % step == 0
        
        if "-" in field:
            start, end = field.split("-")
            return int(start) <= value <= int(end)
        
        if "," in field:
            return value in [int(x) for x in field.split(",")]
        
        return value == int(field)


class TaskScheduler:
    """任务调度器"""
    
    def __init__(self, storage=None, max_workers: int = 4):
        self.storage = storage
        self.max_workers = max_workers
        
        self.tasks: Dict[str, Task] = {}
        self.task_queue = PriorityQueue()
        self.results: Dict[str, TaskResult] = {}
        
        self._running = False
        self._scheduler_thread = None
        self._worker_threads: List[threading.Thread] = []
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
    
    def register_task(
        self,
        task_id: str,
        name: str,
        func: Callable,
        task_type: str = "general",
        priority: TaskPriority = TaskPriority.NORMAL,
        cron_expression: str = None,
        interval_seconds: int = None,
        dependencies: List[str] = None,
        max_retries: int = 3,
        timeout: int = 300,
        enabled: bool = True
    ) -> Task:
        """注册任务"""
        with self._lock:
            task = Task(
                id=task_id,
                name=name,
                func=func,
                task_type=task_type,
                priority=priority,
                cron_expression=cron_expression,
                interval_seconds=interval_seconds,
                dependencies=dependencies or [],
                max_retries=max_retries,
                timeout=timeout,
                enabled=enabled
            )
            
            if cron_expression:
                task.next_run_time = CronParser.get_next_run_time(cron_expression)
            elif interval_seconds:
                task.next_run_time = datetime.now() + timedelta(seconds=interval_seconds)
            
            self.tasks[task_id] = task
            logger.info(f"注册任务: {name} (ID: {task_id}, 类型: {task_type})")
            
            return task
    
    def unregister_task(self, task_id: str) -> bool:
        """注销任务"""
        with self._lock:
            if task_id in self.tasks:
                del self.tasks[task_id]
                logger.info(f"注销任务: {task_id}")
                return True
            return False
    
    def enable_task(self, task_id: str) -> bool:
        """启用任务"""
        with self._lock:
            if task_id in self.tasks:
                self.tasks[task_id].enabled = True
                logger.info(f"启用任务: {task_id}")
                return True
            return False
    
    def disable_task(self, task_id: str) -> bool:
        """禁用任务"""
        with self._lock:
            if task_id in self.tasks:
                self.tasks[task_id].enabled = False
                logger.info(f"禁用任务: {task_id}")
                return True
            return False
    
    def run_task_now(self, task_id: str) -> bool:
        """立即执行任务"""
        with self._lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.next_run_time = datetime.now()
                self.task_queue.put(task)
                logger.info(f"立即执行任务: {task_id}")
                return True
            return False
    
    def _check_dependencies(self, task: Task) -> bool:
        """检查任务依赖"""
        for dep_id in task.dependencies:
            dep_task = self.tasks.get(dep_id)
            if not dep_task:
                logger.warning(f"任务 {task.id} 的依赖 {dep_id} 不存在")
                return False
            
            if dep_task.last_run_status != TaskStatus.COMPLETED:
                logger.debug(f"任务 {task.id} 的依赖 {dep_id} 未完成")
                return False
        
        return True
    
    def _execute_task(self, task: Task) -> TaskResult:
        """执行任务"""
        result = TaskResult(
            task_id=task.id,
            status=TaskStatus.RUNNING,
            started_at=datetime.now()
        )
        
        try:
            logger.info(f"开始执行任务: {task.name}")
            
            if not self._check_dependencies(task):
                result.status = TaskStatus.FAILED
                result.error = "依赖任务未完成"
                return result
            
            task_result = task.func()
            
            result.status = TaskStatus.COMPLETED
            result.result = task_result
            result.completed_at = datetime.now()
            result.duration_seconds = (result.completed_at - result.started_at).total_seconds()
            
            task.last_run_status = TaskStatus.COMPLETED
            task.last_error = None
            task.retry_count = 0
            
            logger.info(f"任务完成: {task.name}, 耗时: {result.duration_seconds:.2f}秒")
            
        except Exception as e:
            error_msg = str(e)
            tb = traceback.format_exc()
            
            result.status = TaskStatus.FAILED
            result.error = error_msg
            result.completed_at = datetime.now()
            result.duration_seconds = (result.completed_at - result.started_at).total_seconds()
            
            task.last_run_status = TaskStatus.FAILED
            task.last_error = error_msg
            task.retry_count += 1
            
            logger.error(f"任务失败: {task.name}, 错误: {error_msg}\n{tb}")
            
            if task.retry_count < task.max_retries:
                result.status = TaskStatus.RETRYING
                retry_time = datetime.now() + timedelta(seconds=task.retry_delay)
                task.next_run_time = retry_time
                logger.info(f"任务将在 {task.retry_delay} 秒后重试: {task.name}")
        
        task.last_run_time = result.started_at
        task.run_count += 1
        
        self._schedule_next_run(task)
        
        if self.storage:
            self.storage.save_task_record(
                task_name=task.name,
                task_type=task.task_type,
                status=result.status.value,
                started_at=result.started_at.isoformat(),
                completed_at=result.completed_at.isoformat() if result.completed_at else None,
                result=result.result if isinstance(result.result, dict) else None,
                error=result.error
            )
        
        return result
    
    def _schedule_next_run(self, task: Task):
        """安排下次运行"""
        if task.cron_expression:
            task.next_run_time = CronParser.get_next_run_time(task.cron_expression)
        elif task.interval_seconds:
            task.next_run_time = datetime.now() + timedelta(seconds=task.interval_seconds)
        else:
            task.next_run_time = None
    
    def _scheduler_loop(self):
        """调度循环"""
        while not self._stop_event.is_set():
            try:
                now = datetime.now()
                
                with self._lock:
                    for task in self.tasks.values():
                        if not task.enabled:
                            continue
                        
                        if task.next_run_time and task.next_run_time <= now:
                            if task.last_run_status == TaskStatus.RETRYING:
                                if task.retry_count >= task.max_retries:
                                    continue
                            
                            self.task_queue.put(task)
                
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"调度循环错误: {e}")
    
    def _worker_loop(self):
        """工作线程循环"""
        while not self._stop_event.is_set():
            try:
                if self.task_queue.empty():
                    time.sleep(0.5)
                    continue
                
                task = self.task_queue.get(timeout=1)
                
                with self._lock:
                    current_task = self.tasks.get(task.id)
                    if not current_task or not current_task.enabled:
                        continue
                
                result = self._execute_task(current_task)
                self.results[task.id] = result
                
            except Exception as e:
                logger.error(f"工作线程错误: {e}")
    
    def start(self):
        """启动调度器"""
        if self._running:
            logger.warning("调度器已在运行")
            return
        
        self._running = True
        self._stop_event.clear()
        
        self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._scheduler_thread.start()
        
        for i in range(self.max_workers):
            worker = threading.Thread(target=self._worker_loop, daemon=True)
            worker.start()
            self._worker_threads.append(worker)
        
        logger.info(f"任务调度器已启动，工作线程数: {self.max_workers}")
    
    def stop(self):
        """停止调度器"""
        if not self._running:
            return
        
        self._stop_event.set()
        self._running = False
        
        if self._scheduler_thread:
            self._scheduler_thread.join(timeout=5)
        
        for worker in self._worker_threads:
            worker.join(timeout=2)
        
        self._worker_threads.clear()
        logger.info("任务调度器已停止")
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        with self._lock:
            task = self.tasks.get(task_id)
            if task:
                status = task.to_dict()
                if task_id in self.results:
                    status["last_result"] = self.results[task_id].to_dict()
                return status
            return None
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """获取所有任务"""
        with self._lock:
            return [task.to_dict() for task in self.tasks.values()]
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取调度器统计"""
        with self._lock:
            total = len(self.tasks)
            enabled = sum(1 for t in self.tasks.values() if t.enabled)
            
            status_counts = {}
            for task in self.tasks.values():
                status = task.last_run_status.value if task.last_run_status else "never_run"
                status_counts[status] = status_counts.get(status, 0) + 1
            
            return {
                "total_tasks": total,
                "enabled_tasks": enabled,
                "disabled_tasks": total - enabled,
                "status_counts": status_counts,
                "queue_size": self.task_queue.qsize(),
                "is_running": self._running,
                "max_workers": self.max_workers
            }


class TaskBuilder:
    """任务构建器"""
    
    def __init__(self, scheduler: TaskScheduler):
        self.scheduler = scheduler
        self._task_id = None
        self._name = None
        self._func = None
        self._task_type = "general"
        self._priority = TaskPriority.NORMAL
        self._cron = None
        self._interval = None
        self._dependencies = []
        self._max_retries = 3
        self._timeout = 300
    
    def id(self, task_id: str) -> "TaskBuilder":
        self._task_id = task_id
        return self
    
    def name(self, name: str) -> "TaskBuilder":
        self._name = name
        return self
    
    def func(self, func: Callable) -> "TaskBuilder":
        self._func = func
        return self
    
    def task_type(self, task_type: str) -> "TaskBuilder":
        self._task_type = task_type
        return self
    
    def priority(self, priority: TaskPriority) -> "TaskBuilder":
        self._priority = priority
        return self
    
    def cron(self, expression: str) -> "TaskBuilder":
        self._cron = expression
        return self
    
    def interval(self, seconds: int) -> "TaskBuilder":
        self._interval = seconds
        return self
    
    def depends_on(self, *task_ids: str) -> "TaskBuilder":
        self._dependencies.extend(task_ids)
        return self
    
    def max_retries(self, count: int) -> "TaskBuilder":
        self._max_retries = count
        return self
    
    def timeout(self, seconds: int) -> "TaskBuilder":
        self._timeout = seconds
        return self
    
    def build(self) -> Task:
        """构建并注册任务"""
        if not all([self._task_id, self._name, self._func]):
            raise ValueError("任务ID、名称和函数为必填项")
        
        return self.scheduler.register_task(
            task_id=self._task_id,
            name=self._name,
            func=self._func,
            task_type=self._task_type,
            priority=self._priority,
            cron_expression=self._cron,
            interval_seconds=self._interval,
            dependencies=self._dependencies,
            max_retries=self._max_retries,
            timeout=self._timeout
        )


task_scheduler = TaskScheduler()
