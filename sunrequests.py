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


class RateLimiter(object):
    """
    基于域名的频率限制器
    """
    _instance_lock = threading.Lock()
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._instance_lock:
                if not cls._instance:
                    cls._instance = object.__new__(cls)
                    cls._instance._init()
        return cls._instance
    
    def _init(self):
        """
        初始化频率限制器
        """
        self._domain_requests = {}
        self._domain_limits = {}
        self._lock = threading.Lock()
        self._default_limit = 30  # 默认每分钟30次请求
    
    def set_domain_limit(self, domain, limit):
        """
        设置域名的请求限制
        :param domain: 域名
        :param limit: 每分钟请求次数限制
        """
        with self._lock:
            self._domain_limits[domain] = limit
    
    def set_default_limit(self, limit):
        """
        设置默认的请求限制
        :param limit: 每分钟请求次数限制
        """
        with self._lock:
            self._default_limit = limit
    
    def get_domain_limit(self, domain):
        """
        获取域名的请求限制
        :param domain: 域名
        :return: 每分钟请求次数限制
        """
        with self._lock:
            return self._domain_limits.get(domain, self._default_limit)
    
    def check_rate_limit(self, domain):
        """
        检查域名的请求频率是否超过限制
        :param domain: 域名
        :return: True表示允许请求，False表示超过限制
        """
        current_time = time.time()
        one_minute_ago = current_time - 60
        
        with self._lock:
            # 清理一分钟前的请求记录
            if domain in self._domain_requests:
                self._domain_requests[domain] = [t for t in self._domain_requests[domain] if t > one_minute_ago]
            
            # 检查请求次数是否超过限制
            limit = self._domain_limits.get(domain, self._default_limit)
            if domain not in self._domain_requests or len(self._domain_requests[domain]) < limit:
                # 记录本次请求时间
                if domain not in self._domain_requests:
                    self._domain_requests[domain] = []
                self._domain_requests[domain].append(current_time)
                return True
            return False


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self.rate_limiter = RateLimiter()

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 1. 解析域名并检查频率限制
        domain = urlparse(url).netloc
        if not self.rate_limiter.check_rate_limit(domain):
            # 超过限制，等待一段时间后重试
            time.sleep(1)
            return self.request(method=method, url=url, times=times, retry_wait_time=retry_wait_time, proxies=proxies, wait_time=wait_time, **kwargs)
        
        # 2. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 3. 请求数据结果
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

    def set_domain_limit(self, domain, limit):
        """
        设置域名的请求限制
        :param domain: 域名
        :param limit: 每分钟请求次数限制
        """
        self.rate_limiter.set_domain_limit(domain, limit)

    def set_default_limit(self, limit):
        """
        设置默认的请求限制
        :param limit: 每分钟请求次数限制
        """
        self.rate_limiter.set_default_limit(limit)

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


sun_requests = SunRequests()
