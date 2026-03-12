# -*- coding: utf-8 -*-
"""
代理:https://jahttp.zhimaruanjian.com/getapi/

@desc: adata 请求工具类
@author: 1nchaos
@time:2023/3/30
@log: 封装请求次数
"""

import threading
import time
from urllib.parse import urlparse
from collections import defaultdict, deque

import requests


class SunProxy(object):
    _data = {}
    _instance_lock = threading.Lock()

    def __init__(self):
        pass

    def __new__(cls, *args, **kwargs):
        if not hasattr(SunProxy, "_instance"):
            with SunProxy._instance_lock:
                if not hasattr(SunProxy, "_instance"):
                    SunProxy._instance = object.__new__(cls)

    @classmethod
    def set(cls, key, value):
        cls._data[key] = value

    @classmethod
    def get(cls, key):
        return cls._data.get(key)

    @classmethod
    def delete(cls, key):
        if key in cls._data:
            del cls._data[key]


class RateLimiter:
    """
    频率限制器，用于控制每个域名的请求频率
    默认每个域名每分钟30次请求
    """
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        # 存储每个域名的请求时间戳队列 {domain: deque([timestamp, ...])}
        self._domain_requests = defaultdict(deque)
        # 存储每个域名的限制配置 {domain: max_requests_per_minute}
        self._domain_limits = {}
        # 默认限制：每分钟30次
        self._default_limit = 30
        # 时间窗口：60秒
        self._time_window = 60
        self._lock = threading.Lock()
    
    def set_limit(self, domain: str, limit: int):
        """
        设置指定域名的请求频率限制
        
        :param domain: 域名，例如 'api.example.com'
        :param limit: 每分钟最大请求次数
        """
        with self._lock:
            self._domain_limits[domain] = limit
    
    def set_default_limit(self, limit: int):
        """
        设置默认的请求频率限制（适用于所有未单独设置的域名）
        
        :param limit: 每分钟最大请求次数
        """
        with self._lock:
            self._default_limit = limit
    
    def get_limit(self, domain: str) -> int:
        """
        获取指定域名的请求频率限制
        
        :param domain: 域名
        :return: 每分钟最大请求次数
        """
        return self._domain_limits.get(domain, self._default_limit)
    
    def acquire(self, url: str):
        """
        获取请求许可，如果超过频率限制则等待
        
        :param url: 请求的URL
        """
        domain = self._extract_domain(url)
        limit = self.get_limit(domain)
        
        with self._lock:
            now = time.time()
            request_queue = self._domain_requests[domain]
            
            # 清理过期的请求记录（超过时间窗口的）
            while request_queue and request_queue[0] < now - self._time_window:
                request_queue.popleft()
            
            # 如果当前请求数已达到限制，等待直到可以发送请求
            if len(request_queue) >= limit:
                # 计算需要等待的时间
                wait_time = request_queue[0] + self._time_window - now
                if wait_time > 0:
                    time.sleep(wait_time)
                    # 重新获取当前时间并清理过期记录
                    now = time.time()
                    while request_queue and request_queue[0] < now - self._time_window:
                        request_queue.popleft()
            
            # 记录当前请求时间
            request_queue.append(time.time())
    
    def _extract_domain(self, url: str) -> str:
        """
        从URL中提取域名
        
        :param url: 完整的URL
        :return: 域名
        """
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except Exception:
            return url.lower()


# 全局频率限制器实例
rate_limiter = RateLimiter()


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, 
                rate_limit=True, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param rate_limit: 是否启用频率限制，默认为True
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 0. 频率限制检查
        if rate_limit and url:
            rate_limiter.acquire(url)
        
        # 1. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 2. 请求数据结果
        res = None
        for i in range(times):
            if wait_time:
                time.sleep(wait_time / 1000)
            res = requests.request(method=method, url=url, proxies=proxies, **kwargs)
            if res.status_code in (200, 404):
                return res
            time.sleep(retry_wait_time / 1000)
            if i == times - 1:
                return res
        return res

    def __get_proxies(self, proxies):
        """
        获取代理配置
        """
        if proxies is None:
            proxies = {}
        is_proxy = SunProxy.get('is_proxy')
        ip = SunProxy.get('ip')
        proxy_url = SunProxy.get('proxy_url')
        if not ip and is_proxy and proxy_url:
            ip = requests.get(url=proxy_url).text.replace('\r\n', '') \
                .replace('\r', '').replace('\n', '').replace('\t', '')
        if is_proxy and ip:
            proxies = {'https': f"http://{ip}", 'http': f"http://{ip}"}
        return proxies
    
    def set_rate_limit(self, domain: str, limit: int):
        """
        设置指定域名的请求频率限制
        
        :param domain: 域名，例如 'api.example.com' 或 'https://api.example.com/path'
        :param limit: 每分钟最大请求次数
        """
        # 如果传入的是完整URL，提取域名
        if '://' in domain or '/' in domain:
            domain = rate_limiter._extract_domain(domain)
        rate_limiter.set_limit(domain, limit)
    
    def set_default_rate_limit(self, limit: int):
        """
        设置默认的请求频率限制
        
        :param limit: 每分钟最大请求次数
        """
        rate_limiter.set_default_limit(limit)


sun_requests = SunRequests()
