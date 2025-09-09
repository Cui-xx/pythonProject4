@echo off
echo [INFO] 正在运行自动化测试...
pytest -v --alluredir=allure-results --clean-alluredir

echo [INFO] 生成HTML测试报告...
allure generate allure-results -o allure-report --clean

echo [INFO] 打开测试报告...
start allure-report/index.html

echo [SUCCESS] 测试完成！报告已生成在 allure-report 目录