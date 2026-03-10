@echo off
REM A股情绪分析Agent - Windows批处理脚本
REM 
REM 使用方法:
REM   run_sentiment_analysis.bat              - 分析最新交易日
REM   run_sentiment_analysis.bat 2024-01-26   - 分析指定日期
REM   run_sentiment_analysis.bat 2024-01-26 pdf - 分析指定日期并输出PDF

setlocal

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python
    exit /b 1
)

REM 设置参数
set DATE_ARG=
set FORMAT_ARG=md

if not "%~1"=="" (
    set DATE_ARG=--date %~1
)

if not "%~2"=="" (
    set FORMAT_ARG=%~2
)

REM 运行分析
echo 正在启动A股情绪分析Agent...
echo.

python sentiment_cli.py %DATE_ARG% --format %FORMAT_ARG%

REM 保存退出码
set EXIT_CODE=%errorlevel%

echo.
if %EXIT_CODE%==0 (
    echo 分析成功完成！
) else (
    echo 分析失败，退出码: %EXIT_CODE%
    echo 请查看 sentiment_cli.log 获取详细错误信息
)

endlocal
exit /b %EXIT_CODE%
