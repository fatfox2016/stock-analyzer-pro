#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据源管理器 - 实现多数据源可靠性评估、降级切换、健康检查
"""

import logging
import time
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
import pandas as pd

logger = logging.getLogger(__name__)


class SourceStatus(Enum):
    """数据源状态"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class SourceHealth:
    """数据源健康度"""
    name: str
    success_count: int = 0
    fail_count: int = 0
    last_success: Optional[datetime] = None
    last_fail: Optional[datetime] = None
    avg_response_time: float = 0.0
    consecutive_fails: int = 0
    status: SourceStatus = SourceStatus.UNKNOWN
    
    @property
    def success_rate(self) -> float:
        total = self.success_count + self.fail_count
        return self.success_count / total if total > 0 else 0.0
    
    @property
    def reliability_score(self) -> float:
        if self.consecutive_fails >= 3:
            return 0.0
        score = self.success_rate * 0.6
        if self.last_success:
            minutes_ago = (datetime.now() - self.last_success).total_seconds() / 60
            recency_score = max(0, 1 - minutes_ago / 60) * 0.2
            score += recency_score
        score += (1 - min(self.consecutive_fails / 5, 1)) * 0.2
        return score


@dataclass
class DataSource:
    """数据源配置"""
    name: str
    collector_func: Callable
    priority: int = 1
    enabled: bool = True
    timeout: int = 10
    retry_times: int = 3
    retry_delay: float = 1.0
    cooldown_period: int = 300
    health: SourceHealth = field(default_factory=lambda: SourceHealth(name=""))
    
    def __post_init__(self):
        self.health.name = self.name


class DataSourceManager:
    """数据源管理器"""
    
    DEFAULT_CONFIG = {
        "health_check_interval": 60,
        "cooldown_threshold": 3,
        "recovery_threshold": 0.8,
        "min_request_interval": 0.5,
        "max_response_time": 30.0,
        "cache_ttl": 300
    }
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        self.sources: Dict[str, DataSource] = {}
        self._lock = threading.RLock()
        self._last_request_time: Dict[str, float] = {}
        self._circuit_breaker: Dict[str, bool] = {}
        self._circuit_breaker_time: Dict[str, float] = {}
        
    def register_source(self, name: str, collector_func: Callable, 
                       priority: int = 1, enabled: bool = True,
                       timeout: int = 10, retry_times: int = 3) -> None:
        """注册数据源"""
        with self._lock:
            self.sources[name] = DataSource(
                name=name,
                collector_func=collector_func,
                priority=priority,
                enabled=enabled,
                timeout=timeout,
                retry_times=retry_times
            )
            logger.info(f"注册数据源: {name}, 优先级: {priority}")
    
    def get_source_order(self) -> List[str]:
        """获取按可靠性和优先级排序的数据源列表"""
        with self._lock:
            now = time.time()
            available_sources = []
            
            for name, source in self.sources.items():
                if not source.enabled:
                    continue
                
                if self._circuit_breaker.get(name, False):
                    breaker_time = self._circuit_breaker_time.get(name, 0)
                    if now - breaker_time < source.cooldown_period:
                        logger.debug(f"数据源 {name} 在冷却期，跳过")
                        continue
                    else:
                        self._circuit_breaker[name] = False
                        logger.info(f"数据源 {name} 冷却期结束，重新启用")
                
                available_sources.append(name)
            
            def sort_key(name):
                source = self.sources[name]
                return (
                    -source.health.reliability_score,
                    source.priority,
                    -source.health.success_rate
                )
            
            return sorted(available_sources, key=sort_key)
    
    def record_success(self, source_name: str, response_time: float = 0) -> None:
        """记录成功"""
        with self._lock:
            if source_name not in self.sources:
                return
            
            health = self.sources[source_name].health
            health.success_count += 1
            health.last_success = datetime.now()
            health.consecutive_fails = 0
            
            if response_time > 0:
                if health.avg_response_time == 0:
                    health.avg_response_time = response_time
                else:
                    health.avg_response_time = (health.avg_response_time * 0.8 + response_time * 0.2)
            
            self._update_status(source_name)
            logger.debug(f"数据源 {source_name} 成功, 可靠性评分: {health.reliability_score:.2f}")
    
    def record_failure(self, source_name: str, error: str = "") -> None:
        """记录失败"""
        with self._lock:
            if source_name not in self.sources:
                return
            
            health = self.sources[source_name].health
            health.fail_count += 1
            health.last_fail = datetime.now()
            health.consecutive_fails += 1
            
            if health.consecutive_fails >= self.config["cooldown_threshold"]:
                self._circuit_breaker[source_name] = True
                self._circuit_breaker_time[source_name] = time.time()
                logger.warning(f"数据源 {source_name} 连续失败 {health.consecutive_fails} 次，触发熔断")
            
            self._update_status(source_name)
            logger.warning(f"数据源 {source_name} 失败: {error}, 连续失败: {health.consecutive_fails}")
    
    def _update_status(self, source_name: str) -> None:
        """更新数据源状态"""
        health = self.sources[source_name].health
        
        if health.consecutive_fails >= 3:
            health.status = SourceStatus.UNHEALTHY
        elif health.reliability_score < 0.5:
            health.status = SourceStatus.DEGRADED
        elif health.success_rate > 0.8:
            health.status = SourceStatus.HEALTHY
        else:
            health.status = SourceStatus.DEGRADED
    
    def collect_with_fallback(self, data_type: str, *args, **kwargs) -> Any:
        """带降级机制的数据采集"""
        source_order = self.get_source_order()
        
        if not source_order:
            logger.error(f"没有可用的数据源用于采集 {data_type}")
            return None
        
        last_error = None
        for source_name in source_order:
            source = self.sources[source_name]
            
            try:
                now = time.time()
                last_req = self._last_request_time.get(source_name, 0)
                min_interval = self.config["min_request_interval"]
                if now - last_req < min_interval:
                    time.sleep(min_interval - (now - last_req))
                
                self._last_request_time[source_name] = time.time()
                
                start_time = time.time()
                result = source.collector_func(*args, **kwargs)
                response_time = time.time() - start_time
                
                if result is not None:
                    if isinstance(result, pd.DataFrame) and result.empty:
                        self.record_failure(source_name, "返回空数据")
                        continue
                    
                    self.record_success(source_name, response_time)
                    logger.info(f"数据源 {source_name} 成功采集 {data_type}")
                    return result
                else:
                    self.record_failure(source_name, "返回None")
                    
            except Exception as e:
                error_msg = str(e)
                last_error = error_msg
                self.record_failure(source_name, error_msg)
                logger.error(f"数据源 {source_name} 采集 {data_type} 异常: {e}")
                continue
        
        logger.error(f"所有数据源采集 {data_type} 失败，最后错误: {last_error}")
        return None
    
    def get_health_report(self) -> Dict[str, Any]:
        """获取健康报告"""
        with self._lock:
            report = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "sources": {},
                "summary": {
                    "total": len(self.sources),
                    "healthy": 0,
                    "degraded": 0,
                    "unhealthy": 0,
                    "unknown": 0
                }
            }
            
            for name, source in self.sources.items():
                health = source.health
                report["sources"][name] = {
                    "status": health.status.value,
                    "success_rate": f"{health.success_rate * 100:.1f}%",
                    "reliability_score": f"{health.reliability_score:.2f}",
                    "success_count": health.success_count,
                    "fail_count": health.fail_count,
                    "consecutive_fails": health.consecutive_fails,
                    "last_success": health.last_success.strftime("%Y-%m-%d %H:%M:%S") if health.last_success else None,
                    "last_fail": health.last_fail.strftime("%Y-%m-%d %H:%M:%S") if health.last_fail else None,
                    "avg_response_time": f"{health.avg_response_time:.2f}s",
                    "priority": source.priority,
                    "enabled": source.enabled,
                    "circuit_breaker": self._circuit_breaker.get(name, False)
                }
                
                status_count_key = health.status.value
                report["summary"][status_count_key] = report["summary"].get(status_count_key, 0) + 1
            
            return report
    
    def reset_source(self, source_name: str) -> bool:
        """重置数据源状态"""
        with self._lock:
            if source_name not in self.sources:
                return False
            
            self._circuit_breaker[source_name] = False
            health = self.sources[source_name].health
            health.consecutive_fails = 0
            health.status = SourceStatus.UNKNOWN
            
            logger.info(f"数据源 {source_name} 已重置")
            return True
    
    def enable_source(self, source_name: str) -> bool:
        """启用数据源"""
        with self._lock:
            if source_name not in self.sources:
                return False
            self.sources[source_name].enabled = True
            logger.info(f"数据源 {source_name} 已启用")
            return True
    
    def disable_source(self, source_name: str) -> bool:
        """禁用数据源"""
        with self._lock:
            if source_name not in self.sources:
                return False
            self.sources[source_name].enabled = False
            logger.info(f"数据源 {source_name} 已禁用")
            return True


class DataConsistencyValidator:
    """数据一致性校验器"""
    
    @staticmethod
    def validate_market_data(data: Dict) -> Dict[str, Any]:
        """校验市场数据"""
        result = {"valid": True, "errors": [], "warnings": []}
        
        required_fields = ['sh_close', 'sz_close', 'cyb_close']
        for field in required_fields:
            if field not in data or data[field] is None or data[field] == 0:
                result["warnings"].append(f"缺少或无效字段: {field}")
        
        for prefix in ['sh', 'sz', 'cyb']:
            close_key = f'{prefix}_close'
            change_pct_key = f'{prefix}_change_percent'
            
            if close_key in data and change_pct_key in data:
                close = data[close_key]
                change_pct = data[change_pct_key]
                
                if close and close > 0 and abs(change_pct) > 20:
                    result["warnings"].append(f"{prefix} 涨跌幅异常: {change_pct}%")
        
        if data.get('sh_close', 0) < 2000 or data.get('sh_close', 0) > 10000:
            result["warnings"].append(f"上证指数价格异常: {data.get('sh_close')}")
        
        return result
    
    @staticmethod
    def validate_sector_data(df: pd.DataFrame) -> Dict[str, Any]:
        """校验板块数据"""
        result = {"valid": True, "errors": [], "warnings": [], "stats": {}}
        
        if df.empty:
            result["valid"] = False
            result["errors"].append("板块数据为空")
            return result
        
        result["stats"]["total_sectors"] = len(df)
        
        name_cols = ['板块名称', 'name', 'sector_name', '板块', '行业']
        has_name = any(col in df.columns for col in name_cols)
        if not has_name:
            result["errors"].append("缺少板块名称列")
            result["valid"] = False
        
        change_cols = ['涨跌幅', 'change_percent', '涨幅', 'pct_change']
        has_change = any(col in df.columns for col in change_cols)
        if not has_change:
            result["warnings"].append("缺少涨跌幅列")
        
        if has_change:
            for col in change_cols:
                if col in df.columns:
                    changes = pd.to_numeric(df[col], errors='coerce')
                    abnormal = changes[(changes > 15) | (changes < -15)]
                    if len(abnormal) > 0:
                        result["warnings"].append(f"发现 {len(abnormal)} 个涨跌幅异常的板块")
                    break
        
        return result
    
    @staticmethod
    def validate_limit_up_data(df: pd.DataFrame) -> Dict[str, Any]:
        """校验涨停数据"""
        result = {"valid": True, "errors": [], "warnings": [], "stats": {}}
        
        if df.empty:
            result["warnings"].append("涨停数据为空")
            return result
        
        result["stats"]["total_count"] = len(df)
        
        required_cols = ['代码', '名称']
        for col in required_cols:
            if col not in df.columns:
                result["errors"].append(f"缺少必要列: {col}")
                result["valid"] = False
        
        if '涨跌幅' in df.columns:
            changes = pd.to_numeric(df['涨跌幅'], errors='coerce')
            non_limit = changes[changes < 9.5]
            if len(non_limit) > 0:
                result["warnings"].append(f"发现 {len(non_limit)} 只非涨停股票")
            
            result["stats"]["avg_change"] = changes.mean()
        
        return result
    
    @staticmethod
    def cross_validate(primary: pd.DataFrame, secondary: pd.DataFrame, 
                       key_column: str = '板块名称') -> Dict[str, Any]:
        """交叉验证两个数据源"""
        result = {"match_rate": 0, "differences": [], "missing_in_primary": [], "missing_in_secondary": []}
        
        if primary.empty or secondary.empty:
            return result
        
        if key_column not in primary.columns or key_column not in secondary.columns:
            return result
        
        primary_keys = set(primary[key_column].dropna().astype(str))
        secondary_keys = set(secondary[key_column].dropna().astype(str))
        
        result["missing_in_primary"] = list(secondary_keys - primary_keys)
        result["missing_in_secondary"] = list(primary_keys - secondary_keys)
        
        common_keys = primary_keys & secondary_keys
        if common_keys:
            result["match_rate"] = len(common_keys) / max(len(primary_keys), len(secondary_keys))
        
        return result


class CacheManager:
    """缓存管理器"""
    
    def __init__(self, cache_dir: str = None, ttl: int = 300):
        self._memory_cache: Dict[str, tuple] = {}
        self._cache_dir = cache_dir
        self._ttl = ttl
        
        if cache_dir:
            os.makedirs(cache_dir, exist_ok=True)
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        now = time.time()
        
        if key in self._memory_cache:
            data, timestamp = self._memory_cache[key]
            if now - timestamp < self._ttl:
                return data
            else:
                del self._memory_cache[key]
        
        if self._cache_dir:
            cache_file = os.path.join(self._cache_dir, f"{key}.json")
            if os.path.exists(cache_file):
                try:
                    file_mtime = os.path.getmtime(cache_file)
                    if now - file_mtime < self._ttl:
                        with open(cache_file, 'r', encoding='utf-8') as f:
                            return json.load(f)
                except:
                    pass
        
        return None
    
    def set(self, key: str, value: Any) -> None:
        """设置缓存"""
        now = time.time()
        self._memory_cache[key] = (value, now)
        
        if self._cache_dir:
            cache_file = os.path.join(self._cache_dir, f"{key}.json")
            try:
                with open(cache_file, 'w', encoding='utf-8') as f:
                    json.dump(value, f, ensure_ascii=False, indent=2, default=str)
            except:
                pass
    
    def clear(self, key: str = None) -> None:
        """清除缓存"""
        if key:
            self._memory_cache.pop(key, None)
            if self._cache_dir:
                cache_file = os.path.join(self._cache_dir, f"{key}.json")
                if os.path.exists(cache_file):
                    os.remove(cache_file)
        else:
            self._memory_cache.clear()
            if self._cache_dir:
                for f in os.listdir(self._cache_dir):
                    if f.endswith('.json'):
                        os.remove(os.path.join(self._cache_dir, f))


source_manager = DataSourceManager()
consistency_validator = DataConsistencyValidator()
