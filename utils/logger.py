import logging
import os
import sys
from logging.handlers import RotatingFileHandler


def setup_logger(name='api_tests', log_level=logging.INFO):
    """设置并返回配置好的logger"""

    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    # 避免重复添加handler
    if logger.handlers:
        return logger

    # 创建formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台handler  - 将日志输出到标准输出(stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter) # 设置格式
    logger.addHandler(console_handler)  # 将handler添加到logger

    # 文件handler - 使用UTF-8编码
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    os.makedirs(log_dir, exist_ok=True)   # 创建日志目录(如果不存在)

    # 创建轮转文件handler，限制单个文件大小和备份数量
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, 'api_tests.log'),
        maxBytes=10 * 1024 * 1024, # 10MB
        backupCount=5, # 保留5个备份文件
        encoding='utf-8'  # 关键修改：添加UTF-8编码，支持中文
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


# 创建默认logger实例
logger = setup_logger() # 文件底部的这行代码在导入时立即执行← 创建并配置logger实例