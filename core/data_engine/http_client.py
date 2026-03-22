#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTTP请求客户端模块 - 实现浏览器级请求头、频率控制、容错机制
"""

import time
import random
import logging
from typing import Dict, Optional, Any, Union
from dataclasses import dataclass
from functools import wraps
import threading

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


@dataclass
class RequestConfig:
    """请求配置"""
    connect_timeout: int = 5
    read_timeout: int = 10
    min_delay: float = 1.0
    max_delay: float = 3.0
    max_retries: int = 3
    backoff_factor: float = 1.0


class BrowserHeaders:
    """浏览器请求头管理器"""
    
    DEFAULT_USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    ]
    
    @classmethod
    def get_headers(cls, referer: str = "https://www.eastmoney.com/", 
                   custom_headers: Dict = None) -> Dict[str, str]:
        """
        获取完整的浏览器请求头
        
        Args:
            referer: 来源页面
            custom_headers: 自定义请求头（会覆盖默认值）
        
        Returns:
            完整的请求头字典
        """
        headers = {
            "User-Agent": random.choice(cls.DEFAULT_USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
            "Referer": referer,
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0",
            "Sec-Ch-Ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-site",
            "Sec-Fetch-User": "?1",
        }
        
        if custom_headers:
            headers.update(custom_headers)
        
        return headers
    
    @classmethod
    def get_api_headers(cls, referer: str = "https://www.eastmoney.com/",
                       origin: str = "https://www.eastmoney.com") -> Dict[str, str]:
        """
        获取API请求头（用于JSON请求）
        """
        headers = cls.get_headers(referer)
        headers.update({
            "Accept": "application/json, text/plain, */*",
            "Origin": origin,
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-site",
        })
        return headers


class RateLimiter:
    """请求频率控制器"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, min_delay: float = 1.0, max_delay: float = 3.0):
        if not hasattr(self, '_initialized'):
            self.min_delay = min_delay
            self.max_delay = max_delay
            self._last_request_time: Dict[str, float] = {}
            self._request_counts: Dict[str, int] = {}
            self._initialized = True
    
    def wait(self, domain: str = "default") -> float:
        """
        执行请求前等待
        
        Args:
            domain: 域名标识，不同域名独立控制
        
        Returns:
            实际等待时间
        """
        with self._lock:
            now = time.time()
            last_time = self._last_request_time.get(domain, 0)
            
            delay = random.uniform(self.min_delay, self.max_delay)
            
            elapsed = now - last_time
            if elapsed < delay:
                wait_time = delay - elapsed
                time.sleep(wait_time)
            else:
                wait_time = 0
            
            self._last_request_time[domain] = time.time()
            self._request_counts[domain] = self._request_counts.get(domain, 0) + 1
            
            return wait_time
    
    def get_stats(self, domain: str = None) -> Dict:
        """获取请求统计"""
        if domain:
            return {
                "count": self._request_counts.get(domain, 0),
                "last_time": self._last_request_time.get(domain, 0)
            }
        return {
            "counts": self._request_counts.copy(),
            "last_times": self._last_request_time.copy()
        }


class RetryStrategy:
    """重试策略"""
    
    RETRYABLE_EXCEPTIONS = (
        requests.exceptions.Timeout,
        requests.exceptions.ConnectionError,
        requests.exceptions.HTTPError,
        ConnectionResetError,
        OSError,
    )
    
    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
    
    @classmethod
    def should_retry(cls, exception: Exception = None, status_code: int = None) -> bool:
        """判断是否应该重试"""
        if exception is not None:
            return isinstance(exception, cls.RETRYABLE_EXCEPTIONS)
        
        if status_code is not None:
            return status_code in cls.RETRYABLE_STATUS_CODES
        
        return False
    
    @classmethod
    def get_backoff_delay(cls, attempt: int, base_delay: float = 1.0) -> float:
        """
        获取指数退避延迟
        
        Args:
            attempt: 当前重试次数（从1开始）
            base_delay: 基础延迟时间
        
        Returns:
            延迟时间（秒）
        """
        return base_delay * (2 ** (attempt - 1))


class HttpClient:
    """
    HTTP客户端 - 集成浏览器请求头、频率控制、容错机制
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, config: RequestConfig = None):
        if not hasattr(self, '_initialized'):
            self.config = config or RequestConfig()
            self.rate_limiter = RateLimiter(
                min_delay=self.config.min_delay,
                max_delay=self.config.max_delay
            )
            self._session: Optional[requests.Session] = None
            self._request_stats = {
                "total": 0,
                "success": 0,
                "failed": 0,
                "retries": 0
            }
            self._initialized = True
    
    def _create_session(self) -> requests.Session:
        """创建带有重试机制的Session"""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=self.config.max_retries,
            backoff_factor=self.config.backoff_factor,
            status_forcelist=RetryStrategy.RETRYABLE_STATUS_CODES,
            allowed_methods=["GET", "POST"],
            raise_on_status=False,
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    @property
    def session(self) -> requests.Session:
        """获取或创建Session"""
        if self._session is None:
            self._session = self._create_session()
        return self._session
    
    def _extract_domain(self, url: str) -> str:
        """从URL提取域名"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc or "default"
        except:
            return "default"
    
    def request(
        self,
        method: str,
        url: str,
        headers: Dict = None,
        referer: str = "https://www.eastmoney.com/",
        params: Dict = None,
        data: Dict = None,
        json_data: Dict = None,
        timeout: tuple = None,
        **kwargs
    ) -> Optional[requests.Response]:
        """
        发送HTTP请求
        
        Args:
            method: 请求方法
            url: 请求URL
            headers: 自定义请求头
            referer: Referer头
            params: URL参数
            data: 表单数据
            json_data: JSON数据
            timeout: 超时设置 (connect_timeout, read_timeout)
            **kwargs: 其他requests参数
        
        Returns:
            Response对象或None
        """
        domain = self._extract_domain(url)
        
        self.rate_limiter.wait(domain)
        
        if headers is None:
            headers = BrowserHeaders.get_headers(referer)
        
        if timeout is None:
            timeout = (self.config.connect_timeout, self.config.read_timeout)
        
        last_exception = None
        
        for attempt in range(1, self.config.max_retries + 1):
            self._request_stats["total"] += 1
            
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    data=data,
                    json=json_data,
                    timeout=timeout,
                    **kwargs
                )
                
                if response.status_code == 200:
                    self._request_stats["success"] += 1
                    return response
                
                if RetryStrategy.should_retry(status_code=response.status_code):
                    self._request_stats["retries"] += 1
                    delay = RetryStrategy.get_backoff_delay(attempt)
                    logger.warning(
                        f"请求失败 (状态码: {response.status_code}), "
                        f"第{attempt}次重试, 等待{delay}秒"
                    )
                    time.sleep(delay)
                    continue
                
                self._request_stats["failed"] += 1
                logger.error(f"请求失败 (状态码: {response.status_code}): {url}")
                return response
                
            except RetryStrategy.RETRYABLE_EXCEPTIONS as e:
                last_exception = e
                self._request_stats["retries"] += 1
                
                if attempt < self.config.max_retries:
                    delay = RetryStrategy.get_backoff_delay(attempt)
                    logger.warning(
                        f"请求异常 ({type(e).__name__}): {str(e)[:100]}, "
                        f"第{attempt}次重试, 等待{delay}秒"
                    )
                    time.sleep(delay)
                else:
                    self._request_stats["failed"] += 1
                    logger.error(f"请求最终失败: {url}, 错误: {e}")
        
        self._request_stats["failed"] += 1
        return None
    
    def get(
        self,
        url: str,
        headers: Dict = None,
        referer: str = "https://www.eastmoney.com/",
        params: Dict = None,
        **kwargs
    ) -> Optional[requests.Response]:
        """GET请求"""
        return self.request("GET", url, headers=headers, referer=referer, 
                          params=params, **kwargs)
    
    def post(
        self,
        url: str,
        headers: Dict = None,
        referer: str = "https://www.eastmoney.com/",
        data: Dict = None,
        json_data: Dict = None,
        **kwargs
    ) -> Optional[requests.Response]:
        """POST请求"""
        return self.request("POST", url, headers=headers, referer=referer,
                          data=data, json_data=json_data, **kwargs)
    
    def get_json(
        self,
        url: str,
        headers: Dict = None,
        referer: str = "https://www.eastmoney.com/",
        params: Dict = None,
        **kwargs
    ) -> Optional[Dict]:
        """获取JSON响应"""
        headers = headers or BrowserHeaders.get_api_headers(referer)
        response = self.get(url, headers=headers, referer=referer, 
                          params=params, **kwargs)
        
        if response is not None and response.status_code == 200:
            try:
                return response.json()
            except Exception as e:
                logger.error(f"JSON解析失败: {e}")
        
        return None
    
    def get_stats(self) -> Dict:
        """获取请求统计"""
        return {
            **self._request_stats,
            "rate_limiter": self.rate_limiter.get_stats()
        }
    
    def reset_stats(self):
        """重置统计"""
        self._request_stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "retries": 0
        }
    
    def close(self):
        """关闭Session"""
        if self._session is not None:
            self._session.close()
            self._session = None


http_client = HttpClient()


def test_network_connectivity():
    """测试网络连通性"""
    print("=" * 60)
    print("网络连通性测试")
    print("=" * 60)
    
    test_urls = [
        ("东方财富官网", "https://www.eastmoney.com/"),
        ("东方财富API", "https://push2.eastmoney.com/"),
        ("新浪财经", "https://finance.sina.com.cn/"),
    ]
    
    results = []
    
    for name, url in test_urls:
        print(f"\n测试: {name}")
        print(f"URL: {url}")
        
        try:
            response = http_client.get(url, timeout=(5, 10))
            
            if response is not None:
                status = "✅ 成功" if response.status_code == 200 else f"⚠️ 状态码: {response.status_code}"
                print(f"状态: {status}")
                results.append({
                    "name": name,
                    "url": url,
                    "status": "success" if response.status_code == 200 else "warning",
                    "status_code": response.status_code
                })
            else:
                print("状态: ❌ 请求失败")
                results.append({
                    "name": name,
                    "url": url,
                    "status": "failed",
                    "status_code": None
                })
        except Exception as e:
            print(f"状态: ❌ 异常 - {e}")
            results.append({
                "name": name,
                "url": url,
                "status": "error",
                "error": str(e)
            })
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    success_count = sum(1 for r in results if r["status"] == "success")
    print(f"成功: {success_count}/{len(results)}")
    
    for r in results:
        status_icon = "✅" if r["status"] == "success" else ("⚠️" if r["status"] == "warning" else "❌")
        print(f"  {status_icon} {r['name']}: {r.get('status_code', r.get('error', 'N/A'))}")
    
    return results


if __name__ == "__main__":
    test_network_connectivity()
