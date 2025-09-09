import pytest
import yaml
import os
import logging
from pathlib import Path
import sys

# 添加项目根目录到Python路径 - 这是关键！
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import logger  # ← 这里立即执行 logger.py 中的代码,导入时自动实例化
from utils.request_utils import set_api_config


def pytest_addoption(parser):
    """添加命令行选项"""
    # parser.addoption("--env", action="store", default="test", help="测试环境: test 或 dev")
    # parser.addoption("--log-level", action="store", default="INFO", help="日志级别: DEBUG, INFO, WARNING, ERROR")
    """
    pytest_addoption: Pytest的钩子函数，用于添加自定义命令行参数
    parser: Pytest提供的参数解析器对象
    这个函数会在Pytest启动时自动被调用
    
    --env: 命令行参数名称（使用时：pytest --env=dev）
    action="store": 存储参数值（默认动作，可以省略）
    default="test": 默认值为"test"环境
    help="测试环境: test 或 dev": 帮助信息
    """
    parser.addoption("--env", action="store", default="test", help="测试环境: test 或 dev")
    parser.addoption("--log-level-config", action="store", default="INFO", help="日志级别配置: DEBUG, INFO, WARNING, ERROR")


def load_test_data(yaml_file):
    """加载YAML测试数据文件"""
    try:
        base_dir = Path(__file__).parent
        yaml_path = base_dir / yaml_file
        #当您使用 / 拼接路径时，Pathlib 会自动处理路径分隔符,路径规范化：自动处理 .. 和 .

        # 添加调试信息
        print(f"当前文件: {__file__}")
        print(f"基目录: {base_dir}")
        print(f"YAML路径: {yaml_path}")
        print(f"文件存在: {yaml_path.exists()}")

        if not yaml_path.exists():
            logger.warning(f"测试数据文件不存在: {yaml_path}")
            return {}

        with open(yaml_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
            logger.info(f"成功加载测试数据，包含 {len(data)} 个测试类别")
            return data

    except Exception as e:
        logger.error(f"加载测试数据失败: {str(e)}")
        return {}


@pytest.fixture(scope="session")
def env_config(request):
    """获取环境配置"""
    env = request.config.getoption("--env")
    # log_level = request.config.getoption("--log-level")
    log_level = request.config.getoption("--log-level-config")  # 改为新的选项名

    # 设置日志级别
    logger.setLevel(getattr(logging, log_level.upper()))
    """
    这实际上是覆盖了 logger.py 中的默认设置 logging.INFO，实现了：
    默认级别：INFO（在 logger.py 中设置）
    动态覆盖：根据命令行参数动态调整（在 conftest.py 中）
    1、log_level.upper()
    # 假设命令行参数: --log-level-config=debug
        log_level = "debug"
        log_level.upper()  # 转换为 "DEBUG"
    作用：将输入的日志级别字符串统一转为大写
    为什么需要：logging.DEBUG 是常量，需要大写形式匹配
    2、getattr(logging, log_level.upper())
    # 相当于：getattr(logging, "DEBUG")
            getattr(logging, "DEBUG")  # 返回 logging.DEBUG 的值（通常是10）
            getattr(object, name)：获取对象的属性值
            logging：Python标准日志模块
            "DEBUG"：要获取的属性名
    3、logger.setLevel(level)
    logger.setLevel(logging.DEBUG)  # 设置日志级别为DEBUG
    作用：设置logger对象处理的最低日志级别
    级别值：logging.DEBUG = 10
    """

    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')

    logger.info(f"加载环境配置，环境: {env}, 日志级别: {log_level}")

    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)

        env_config = config.get(f'{env}_env')

        if env_config:
            logger.info(f"成功加载 {env} 环境配置")
            return env_config
        else:
            error_msg = f"环境配置不存在: {env}_env"
            logger.error(error_msg)
            # 返回默认配置
            return {
                'name': f'{env}环境',
                'base_url': 'https://httpbin.org',
                'api_timeout': 30
            }

    except FileNotFoundError:
        logger.warning(f"配置文件不存在: {config_path}, 使用默认配置")
        return {
            'name': f'{env}环境',
            'base_url': 'https://httpbin.org',
            'api_timeout': 30
        }
    except yaml.YAMLError as e:
        logger.error(f"配置文件格式错误: {str(e)}")
        raise


@pytest.fixture(scope="session", autouse=True)
#scope="session"：指定 fixture 的作用域为整个测试会话（所有测试只执行一次）
def initialize_api_utils(env_config):
    """初始化API工具"""
    set_api_config(env_config)
    yield


@pytest.fixture(scope="session", autouse=True)
def setup_logging(env_config):
    """设置测试会话的日志"""
    logger.info("=" * 50)
    logger.info(f"开始测试会话 - 环境: {env_config.get('name', '未知')}")
    logger.info("=" * 50)
    yield
    logger.info("=" * 50)
    logger.info("测试会话结束")
    logger.info("=" * 50)


@pytest.fixture(scope="function", autouse=True)
def log_test_start_end(request):
    """记录每个测试的开始和结束"""
    test_name = request.node.name
    logger.info(f"开始测试: {test_name}")
    yield
    logger.info(f"结束测试: {test_name}")


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    @pytest.hookimpl：pytest 钩子函数装饰器
    tryfirst=True：尽量先执行这个钩子（优先级高）
    hookwrapper=True：这是一个包装器钩子，可以拦截和修改结果
    """
    """
    钩子函数：pytest_runtest_makereport 是 pytest 内置钩子
    item：测试项目对象，包含测试信息
    call：测试调用阶段信息
    """
    """获取测试结果并记录日志"""
    outcome = yield
    """
    yield 让 pytest 先执行实际的测试
    outcome：包含测试执行结果的对象
    """
    report = outcome.get_result()  #从 outcome 中提取最终的测试报告对象

    if report.when == "call":    #检查阶段：只关注测试执行的"call"阶段（排除setup/teardown）
        if report.failed:    #report.failed：布尔值，表示测试是否失败
            logger.error(f"测试失败: {item.name}")   #如果测试失败，记录错误日志
        elif report.passed:     #report.passed：布尔值，表示测试是否通过
            logger.info(f"测试通过: {item.name}")    #如果测试通过，记录信息日志
        else:
            logger.warning(f"测试跳过: {item.name}")        #如果测试被跳过，记录警告日志


def pytest_configure(config):
    """pytest配置钩子，加载测试数据"""
    """
    pytest_configure：pytest 的内置钩子名称，在 pytest 启动时自动调用
    config：pytest 的配置对象，用于访问和修改 pytest 的配置
    """
    test_data = load_test_data("test_data/api_test_data.yaml")
    """
    加载测试数据：调用 load_test_data 函数
    参数："test_data/api_test_data.yaml" - YAML 测试数据文件的路径
    返回值：test_data 变量接收加载的测试数据
    """
    config.test_data = test_data
    """
    存储测试数据：将加载的测试数据存储到 pytest 配置对象中
    config.test_data：在 config 对象上动态添加一个属性
    目的：让所有测试都能访问到这个测试数据
    所有测试数据在一个地方加载和管理
    """


@pytest.fixture(scope="session")
def api_test_data(pytestconfig):
    """提供API测试数据的fixture"""
    return pytestconfig.test_data
    """
    返回测试数据：从 pytest 配置对象中获取并返回测试数据
    pytestconfig.test_data：访问之前存储在 config 中的测试数据
    """