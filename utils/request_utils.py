import requests
from .logger import logger

# 全局配置
_api_config = None


def set_api_config(config):
    """设置API配置"""
    global _api_config
    _api_config = config
    logger.info(f"API配置已设置: {config.get('name', '未知环境')}")
    """
    f"API配置已设置: {config.get('name', '未知环境')}" 是一个格式化字符串
    config.get('name', '未知环境') 尝试从配置字典中获取 'name' 键的值，如果不存在则返回默认值 '未知环境'
    """


def get_api_config():
    """获取API配置"""
    return _api_config


def api_request(method, endpoint, **kwargs):
    """发送API请求"""
    if not _api_config:
        # 如果没有配置，使用默认值
        base_url = "https://httpbin.org"
        timeout = 30
        logger.warning("API配置未初始化，使用默认配置")
    else:
        base_url = _api_config.get('base_url', 'https://httpbin.org')
        timeout = _api_config.get('api_timeout', 30)

    full_url = f"{base_url}{endpoint}"

    logger.debug(f"发送请求: {method} {full_url}")

    try:
        response = requests.request(
            method=method,
            url=full_url,
            timeout=timeout,
            **kwargs
        )
        logger.debug(f"收到响应: 状态码 {response.status_code}")
        return response

    except requests.exceptions.Timeout:
        logger.error(f"请求超时: {full_url}, 超时时间: {timeout}s")
        raise
    except requests.exceptions.RequestException as e:
        logger.error(f"请求失败: {full_url}, 错误: {str(e)}")
        raise