# -*- coding: utf-8 -*-
"""
@desc: readme
@author: 1nchaos
@time: 2023/3/29
@log: change log
"""
from .snowflake import worker
from .sunrequests import sun_requests as requests

# 导出频率限制相关方法
def set_rate_limit(domain: str, limit: int):
    """
    设置指定域名的请求频率限制
    
    :param domain: 域名，例如 'api.example.com' 或完整的URL
    :param limit: 每分钟最大请求次数
    
    示例:
        # 设置特定域名的限制
        set_rate_limit('query.sse.com.cn', 60)  # 每分钟60次
        
        # 使用URL设置
        set_rate_limit('https://query.sse.com.cn/stock', 60)
    """
    requests.set_rate_limit(domain, limit)


def set_default_rate_limit(limit: int):
    """
    设置默认的请求频率限制（适用于所有未单独设置的域名）
    
    :param limit: 每分钟最大请求次数，默认30次
    
    示例:
        # 修改默认限制为每分钟20次
        set_default_rate_limit(20)
    """
    requests.set_default_rate_limit(limit)


