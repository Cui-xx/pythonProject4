import pytest
import allure
from utils.logger import logger
from utils.request_utils import api_request


def validate_response(data, validations):
    """验证响应数据的通用函数"""
    validation_errors = []

    for validation in validations:
        field_path = validation['field']
        expected_value = validation['expected_value']

        current_data = data
        fields = field_path.split('.')  #分割字段路径：将路径按点号分割成字段列表，示例："json.name" → ["json", "name"]

        try:
            for field in fields:
                if isinstance(current_data, dict) and field in current_data:  #检查字段存在：如果当前数据是字典且包含该字段
                    current_data = current_data[field] #深入下一级：获取嵌套字段的值,示例：从 {"json": {"name": "test_user"}} 中获取 json.name
                else:
                    raise KeyError(f"字段 '{field}' 不存在")

            if current_data != expected_value:
                validation_errors.append(
                    f"字段 '{field_path}': 期望值 '{expected_value}', 实际值 '{current_data}'"    #记录验证失败：将错误信息添加到错误列表
                )

        except (KeyError, TypeError) as e:
            validation_errors.append(f"字段 '{field_path}' 验证失败: {str(e)}")

    return validation_errors


@allure.feature("HTTPBin API测试")
class TestDemoAPI:

    @allure.story("基本GET请求测试")
    def test_get_request(self):
        """测试GET请求,这些是硬编码测试，直接在代码中写死了请求参数："""
        logger.info("开始执行GET请求测试")

        try:
            with allure.step("发送GET请求"):
                logger.debug("发送GET请求到 /get")
                response = api_request("GET", "/get")  # 参数直接写在代码里
                logger.debug(f"收到响应: 状态码 {response.status_code}")

            with allure.step("验证响应状态码"):
                assert response.status_code == 200
                logger.info("状态码验证通过")

            with allure.step("验证响应数据格式"):
                data = response.json()
                assert "url" in data
                assert "https://httpbin.org/get" in data["url"]
                logger.info("响应数据验证通过")

        except Exception as e:
            logger.error(f"GET请求测试失败: {str(e)}")
            raise

        logger.info("GET请求测试完成")

    @allure.story("POST请求测试")
    def test_post_request(self):
        """测试POST请求"""
        test_data = {"name": "test_user", "email": "test@example.com"} # 硬编码数据
        logger.info(f"开始执行POST请求测试，数据: {test_data}")

        try:
            with allure.step("发送POST请求"):
                logger.debug("发送POST请求到 /post")
                response = api_request("POST", "/post", json=test_data)
                logger.debug(f"收到响应: 状态码 {response.status_code}")

            with allure.step("验证响应状态码"):
                assert response.status_code == 200
                logger.info("状态码验证通过")

            with allure.step("验证响应数据"):
                data = response.json()
                assert "json" in data
                assert data["json"]["name"] == test_data["name"]
                assert data["json"]["email"] == test_data["email"]
                logger.info("响应数据验证通过")

        except Exception as e:
            logger.error(f"POST请求测试失败: {str(e)}")
            raise

        logger.info("POST请求测试完成")

    @allure.story("数据驱动GET测试")
    @pytest.mark.parametrize("test_case", [
        {"endpoint": "/get", "expected_status": 200},# 代码中的数据
        {"endpoint": "/status/200", "expected_status": 200},# 代码中的数据
    ])
    def test_get_data_driven(self, test_case):  #使用 pytest参数化，数据来自代码中的列表↑
        """数据驱动的GET测试"""
        logger.info(f"数据驱动测试: {test_case}")

        response = api_request("GET", test_case["endpoint"])
        assert response.status_code == test_case["expected_status"]
        logger.info(f"测试通过: {test_case['endpoint']}")


@allure.feature("数据驱动API测试")
class TestDataDrivenAPI:

    @allure.story("YAML数据驱动测试")
    def test_yaml_data_driven(self, api_test_data):
        """使用YAML数据驱动的测试"""
        if not api_test_data:
            pytest.skip("没有可用的测试数据")

        logger.info(f"开始YAML数据驱动测试，测试用例数: {len(api_test_data.get('get_test_cases', []))}")

        for test_case in api_test_data.get('get_test_cases', []):
            # test_cases = [
            #     {name: "基本GET请求测试", method: "GET", endpoint: "/get", ...},
            #     {name: "带参数的GET请求", method: "GET", endpoint: "/get?param1=value1", ...}
            # ]
            with allure.step(test_case['name']):
                logger.info(f"执行测试: {test_case['name']}")

                response = api_request(
                    test_case['method'],
                    test_case['endpoint']
                )

                assert response.status_code == test_case['expected_status']
                logger.info(f"测试通过: {test_case['name']}")

    @allure.story("POST请求数据驱动测试")
    def test_post_requests(self, api_test_data):
        """测试YAML中的所有POST请求用例"""
        if not api_test_data:
            pytest.skip("没有可用的测试数据")

        post_test_cases = api_test_data.get('post_test_cases', [])
        logger.info(f"开始POST请求数据驱动测试，用例数: {len(post_test_cases)}")

        for test_case in post_test_cases:
            with allure.step(test_case['name']):
                logger.info(f"执行POST测试: {test_case['name']}")

                # 获取请求数据
                request_data = test_case.get('request_data', {})

                # 发送POST请求
                response = api_request(
                    test_case['method'],
                    test_case['endpoint'],
                    json=request_data
                )

                # 验证状态码
                assert response.status_code == test_case['expected_status']

                # 如果有验证规则，执行验证
                if 'validations' in test_case:
                    response_data = response.json()
                    errors = validate_response(response_data, test_case['validations'])
                    assert not errors, f"验证失败: {errors}"

                logger.info(f"POST测试通过: {test_case['name']}")

    @allure.story("状态码测试数据驱动测试")
    def test_status_code_requests(self, api_test_data):
        """测试YAML中的所有状态码测试用例"""
        if not api_test_data:
            pytest.skip("没有可用的测试数据")

        status_test_cases = api_test_data.get('status_code_test_cases', [])
        logger.info(f"开始状态码测试，用例数: {len(status_test_cases)}")

        for test_case in status_test_cases:
            with allure.step(test_case['name']):
                logger.info(f"执行状态码测试: {test_case['name']}")

                # 发送请求
                response = api_request(
                    test_case['method'],
                    test_case['endpoint']
                )

                # 验证状态码
                assert response.status_code == test_case['expected_status']
                logger.info(f"状态码测试通过: {test_case['name']}")

    @allure.story("全量数据驱动测试")
    def test_all_requests(self, api_test_data):
        """测试YAML中的所有类型的请求用例"""
        if not api_test_data:
            pytest.skip("没有可用的测试数据")

        # 合并所有测试用例
        all_test_cases = []
        all_test_cases.extend(api_test_data.get('get_test_cases', []))
        all_test_cases.extend(api_test_data.get('post_test_cases', []))
        all_test_cases.extend(api_test_data.get('status_code_test_cases', []))

        logger.info(f"开始全量数据驱动测试，总用例数: {len(all_test_cases)}")

        for test_case in all_test_cases:
            with allure.step(test_case['name']):
                logger.info(f"执行测试: {test_case['name']}")

                # 准备请求数据（如果是POST请求）
                request_data = {}
                if test_case['method'] == 'POST':
                    request_data = test_case.get('request_data', {})

                # 发送请求
                response = api_request(
                    test_case['method'],
                    test_case['endpoint'],
                    json=request_data if test_case['method'] == 'POST' else None
                )

                # 验证状态码
                assert response.status_code == test_case['expected_status']

                # 如果有验证规则，执行验证
                if 'validations' in test_case:
                    response_data = response.json()
                    errors = validate_response(response_data, test_case['validations'])
                    assert not errors, f"验证失败: {errors}"

                logger.info(f"测试通过: {test_case['name']}")