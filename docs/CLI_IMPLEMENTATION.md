# CLI实现报告

## 概述

本文档记录了A股情绪分析Agent命令行接口（CLI）的实现细节。

## 实现日期

2024-01-20

## 实现的功能

### 1. 命令行参数解析 (Requirements 11.1, 11.2, 11.3)

实现了完整的命令行参数解析功能，支持以下参数：

- `--date`: 指定分析日期（格式：YYYY-MM-DD）
- `--format`: 指定输出格式（md/pdf/all）
- `--output`: 指定输出文件路径
- `--config`: 指定配置文件路径
- `--verbose`: 显示详细执行进度（默认开启）
- `--quiet`: 静默模式
- `--help`: 显示帮助信息

### 2. 执行进度显示 (Requirements 11.4, 11.5)

实现了详细的执行进度显示，包括：

- 配置加载进度
- LLM客户端初始化进度
- Agent初始化进度
- 5个分析阶段的进度：
  1. 📊 数据获取
  2. 🧮 指标计算
  3. 🤖 LLM分析
  4. 📈 图表生成
  5. 📝 报告导出

### 3. 错误处理和退出码 (Requirements 11.6)

实现了完善的错误处理机制和退出码：

| 退出码 | 含义 | 场景 |
|--------|------|------|
| 0 | 成功 | 所有操作成功完成 |
| 1 | 失败 | 配置错误、初始化失败、分析失败 |
| 2 | 部分成功 | 使用all格式时，部分格式成功 |
| 130 | 用户中断 | 用户按Ctrl+C中断执行 |

### 4. 错误信息输出

为每种错误类型提供了清晰的错误信息和建议：

- **配置加载失败**：提示检查配置文件
- **日期格式错误**：提示使用正确的日期格式
- **输出路径错误**：提示文件扩展名与格式不匹配
- **LLM客户端初始化失败**：提示检查API密钥
- **数据获取失败**：提示检查网络连接
- **LLM分析失败**：提示检查API配额，并自动降级

## 文件结构

```
sentiment_replay_agent/
├── sentiment_cli.py              # CLI主程序
├── run_sentiment_analysis.bat    # Windows批处理脚本
├── CLI_USAGE.md                  # CLI使用指南
├── CLI_IMPLEMENTATION.md         # 本文档
└── sentiment_cli.log             # 执行日志（运行时生成）
```

## 核心实现

### 1. 参数解析

```python
def parse_arguments() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='A股情绪分析Agent - 基于LLM的智能市场情绪分析工具',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--date', type=str, default=None)
    parser.add_argument('--format', type=str, choices=['md', 'pdf', 'all'], default='md')
    parser.add_argument('--output', type=str, default=None)
    parser.add_argument('--config', type=str, default=None)
    parser.add_argument('--verbose', action='store_true', default=True)
    parser.add_argument('--quiet', action='store_true', default=False)
    
    return parser.parse_args()
```

### 2. 日期解析和验证

```python
def parse_date(date_str: Optional[str]) -> Optional[date]:
    """解析日期字符串"""
    if date_str is None:
        return None
    
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError as e:
        raise ValueError(f"日期格式错误: {date_str}，请使用 YYYY-MM-DD 格式") from e
```

### 3. 输出路径验证

```python
def validate_output_path(output_path: Optional[str], output_format: str) -> Optional[str]:
    """验证输出路径"""
    if output_path is None:
        return None
    
    path = Path(output_path)
    
    # 检查文件扩展名是否匹配格式
    if output_format == 'md' and not path.suffix == '.md':
        raise ValueError(f"输出格式为md，但文件扩展名为 {path.suffix}，请使用 .md 扩展名")
    elif output_format == 'pdf' and not path.suffix == '.pdf':
        raise ValueError(f"输出格式为pdf，但文件扩展名为 {path.suffix}，请使用 .pdf 扩展名")
    
    # 确保父目录存在
    if path.parent != Path('.'):
        path.parent.mkdir(parents=True, exist_ok=True)
    
    return str(path)
```

### 4. 分析执行

```python
def run_analysis(
    analysis_date: Optional[date],
    output_format: str,
    output_path: Optional[str],
    config_path: Optional[str],
    verbose: bool
) -> int:
    """执行情绪分析"""
    try:
        # 1. 加载配置
        llm_config = load_llm_config(config_path)
        sentiment_config = load_sentiment_config(config_path)
        sentiment_config.verbose = verbose
        
        # 2. 初始化LLM客户端
        llm_client = LLMClient(llm_config)
        
        # 3. 初始化Agent
        agent = SentimentAnalysisAgent(
            config=sentiment_config,
            llm_client=llm_client
        )
        
        # 4. 执行分析
        formats_to_run = ['md', 'pdf'] if output_format == 'all' else [output_format]
        
        results = []
        for fmt in formats_to_run:
            result = agent.analyze(
                analysis_date=analysis_date,
                output_format=fmt,
                output_path=current_output_path
            )
            results.append((fmt, result))
        
        # 5. 返回退出码
        success_count = sum(1 for _, r in results if r.success)
        if success_count == 0:
            return 1
        elif success_count < len(results):
            return 2
        else:
            return 0
            
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        logger.exception("执行过程中发生未预期的错误")
        return 1
```

### 5. 主函数

```python
def main() -> int:
    """主函数"""
    try:
        # 解析参数
        args = parse_arguments()
        
        # 处理quiet模式
        verbose = args.verbose and not args.quiet
        
        # 解析日期
        analysis_date = parse_date(args.date)
        
        # 验证输出路径
        output_path = validate_output_path(args.output, args.format)
        
        # 执行分析
        return run_analysis(
            analysis_date=analysis_date,
            output_format=args.format,
            output_path=output_path,
            config_path=args.config,
            verbose=verbose
        )
        
    except Exception as e:
        logger.exception("程序执行失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

## 错误处理策略

### 1. 配置错误

- **场景**：配置文件不存在或格式错误
- **处理**：输出清晰的错误信息，提示检查配置文件
- **退出码**：1

### 2. 参数错误

- **场景**：日期格式错误、输出路径格式错误
- **处理**：输出具体的错误信息和正确格式示例
- **退出码**：1

### 3. 初始化错误

- **场景**：LLM客户端初始化失败、Agent初始化失败
- **处理**：输出错误信息，提示检查配置和API密钥
- **退出码**：1

### 4. 执行错误

- **场景**：数据获取失败、LLM分析失败、报告生成失败
- **处理**：
  - 输出错误信息和建议
  - 尝试降级策略（如LLM失败时提供基础报告）
  - 记录详细日志到文件
- **退出码**：1（完全失败）或 2（部分成功）

### 5. 用户中断

- **场景**：用户按Ctrl+C中断执行
- **处理**：优雅退出，输出中断信息
- **退出码**：130

## 日志记录

所有执行过程都会记录到 `sentiment_cli.log` 文件，包括：

- 配置加载信息
- 模块初始化信息
- 数据获取过程
- 指标计算过程
- LLM分析过程
- 图表生成过程
- 报告导出过程
- 错误和警告信息

日志配置：

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sentiment_cli.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
```

## Windows批处理脚本

为Windows用户提供了便捷的批处理脚本 `run_sentiment_analysis.bat`：

```batch
@echo off
REM A股情绪分析Agent - Windows批处理脚本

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
python sentiment_cli.py %DATE_ARG% --format %FORMAT_ARG%

REM 保存退出码
set EXIT_CODE=%errorlevel%

if %EXIT_CODE%==0 (
    echo 分析成功完成！
) else (
    echo 分析失败，退出码: %EXIT_CODE%
)

exit /b %EXIT_CODE%
```

使用方法：

```batch
REM 分析最新交易日
run_sentiment_analysis.bat

REM 分析指定日期
run_sentiment_analysis.bat 2024-01-26

REM 分析指定日期并输出PDF
run_sentiment_analysis.bat 2024-01-26 pdf
```

## 使用示例

### 示例1：基本使用

```bash
# 分析最新交易日
python sentiment_cli.py
```

输出：

```
============================================================
A股情绪分析Agent
============================================================
分析日期: 最新交易日
输出格式: md
============================================================

⚙️  正在加载配置...
   LLM提供商: deepseek
   数据源: kaipanla
   分析天数: 15个交易日

🔌 正在初始化LLM客户端...
   LLM客户端初始化成功

🤖 正在初始化情绪分析Agent...
   Agent初始化成功

🚀 开始执行情绪分析...

📊 [1/5] 正在获取市场数据...
🧮 [2/5] 正在计算情绪指标...
🤖 [3/5] 正在进行LLM情绪分析...
📈 [4/5] 正在生成情绪趋势图...
📝 [5/5] 正在导出分析报告...
✅ 情绪分析完成！
   报告路径: output/sentiment/reports/sentiment_20240126.md
   图表路径: output/sentiment/charts/sentiment_20240126.png

============================================================
分析完成
============================================================
✅ MD格式:
   报告路径: output/sentiment/reports/sentiment_20240126.md
   图表路径: output/sentiment/charts/sentiment_20240126.png

============================================================
```

### 示例2：指定日期和格式

```bash
# 分析指定日期，输出PDF格式
python sentiment_cli.py --date 2024-01-26 --format pdf
```

### 示例3：静默模式

```bash
# 静默模式，只输出结果
python sentiment_cli.py --quiet
```

输出：

```
============================================================
分析完成
============================================================
✅ MD格式:
   报告路径: output/sentiment/reports/sentiment_20240126.md
   图表路径: output/sentiment/charts/sentiment_20240126.png

============================================================
```

### 示例4：输出所有格式

```bash
# 同时输出Markdown和PDF格式
python sentiment_cli.py --format all
```

### 示例5：自定义输出路径

```bash
# 指定输出路径
python sentiment_cli.py --output ./reports/weekly_report.md
```

## 测试验证

### 1. 帮助信息测试

```bash
python sentiment_cli.py --help
```

✅ 通过：正确显示帮助信息和使用示例

### 2. 参数解析测试

```bash
# 测试日期参数
python sentiment_cli.py --date 2024-01-26

# 测试格式参数
python sentiment_cli.py --format pdf

# 测试输出路径参数
python sentiment_cli.py --output ./test.md
```

✅ 通过：所有参数正确解析

### 3. 错误处理测试

```bash
# 测试日期格式错误
python sentiment_cli.py --date 2024/01/26

# 测试输出路径格式错误
python sentiment_cli.py --format md --output ./test.pdf
```

✅ 通过：正确捕获错误并输出清晰的错误信息

### 4. 退出码测试

```bash
# 测试成功退出码
python sentiment_cli.py
echo $?  # 应该输出 0

# 测试失败退出码
python sentiment_cli.py --date invalid
echo $?  # 应该输出 1
```

✅ 通过：退出码符合预期

## 集成到自动化工作流

### Python脚本集成

```python
import subprocess

# 执行情绪分析
result = subprocess.run(
    ["python", "sentiment_cli.py", "--date", "2024-01-26"],
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("分析成功")
else:
    print("分析失败")
```

### Shell脚本集成

```bash
#!/bin/bash

# 执行情绪分析
python sentiment_cli.py --date 2024-01-26

if [ $? -eq 0 ]; then
    echo "分析成功"
else
    echo "分析失败"
    exit 1
fi
```

### Windows定时任务

1. 打开任务计划程序
2. 创建基本任务
3. 设置触发器（每日16:00）
4. 设置操作：运行 `run_sentiment_analysis.bat`

## 需求验证

### Requirements 11.1: 接受分析日期参数

✅ 实现：`--date` 参数，默认为最新交易日

### Requirements 11.2: 接受输出格式参数

✅ 实现：`--format` 参数，支持 md/pdf/all

### Requirements 11.3: 接受输出路径参数

✅ 实现：`--output` 参数，可选

### Requirements 11.4: 显示执行进度

✅ 实现：5个阶段的详细进度显示

### Requirements 11.5: 输出报告和图表路径

✅ 实现：分析完成后输出所有文件路径

### Requirements 11.6: 输出错误信息和退出码

✅ 实现：
- 成功：退出码 0
- 失败：退出码 1
- 部分成功：退出码 2
- 用户中断：退出码 130
- 所有错误都有清晰的错误信息

## 后续改进建议

1. **配置验证**：添加配置文件格式验证
2. **进度条**：使用tqdm库添加进度条
3. **彩色输出**：使用colorama库添加彩色输出
4. **交互模式**：添加交互式参数输入模式
5. **批量分析**：支持批量分析多个日期
6. **结果缓存**：添加结果缓存功能，避免重复分析
7. **邮件通知**：添加邮件通知功能
8. **Web界面**：开发Web界面版本

## 总结

CLI实现完成了所有需求（Requirements 11.1-11.6），提供了：

1. ✅ 完整的命令行参数解析
2. ✅ 详细的执行进度显示
3. ✅ 完善的错误处理和退出码
4. ✅ 清晰的错误信息和建议
5. ✅ Windows批处理脚本支持
6. ✅ 详细的使用文档

CLI可以独立运行，也可以集成到自动化工作流中，为用户提供了便捷的命令行接口。
