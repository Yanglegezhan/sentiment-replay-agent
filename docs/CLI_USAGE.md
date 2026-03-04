# 情绪分析CLI使用指南

## 概述

`sentiment_cli.py` 是A股情绪分析Agent的命令行接口，提供便捷的方式执行市场情绪分析。

## 快速开始

### 基本使用

```bash
# 分析最新交易日，输出Markdown格式
python sentiment_cli.py

# Windows用户可以使用批处理脚本
run_sentiment_analysis.bat
```

### 指定分析日期

```bash
# 分析指定日期
python sentiment_cli.py --date 2024-01-26

# Windows批处理
run_sentiment_analysis.bat 2024-01-26
```

### 选择输出格式

```bash
# 输出Markdown格式（默认）
python sentiment_cli.py --format md

# 输出PDF格式
python sentiment_cli.py --format pdf

# 输出所有格式
python sentiment_cli.py --format all

# Windows批处理
run_sentiment_analysis.bat 2024-01-26 pdf
```

### 指定输出路径

```bash
# 自定义输出路径
python sentiment_cli.py --output ./reports/sentiment_20240126.md

# 输出到特定目录
python sentiment_cli.py --output D:/reports/sentiment.md
```

### 使用自定义配置文件

```bash
# 指定配置文件
python sentiment_cli.py --config ./my_config.yaml
```

## 命令行参数

### 必选参数

无必选参数，所有参数都是可选的。

### 可选参数

| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--date` | 分析日期 (YYYY-MM-DD) | 最新交易日 | `--date 2024-01-26` |
| `--format` | 输出格式 (md/pdf/all) | md | `--format pdf` |
| `--output` | 输出文件路径 | output/sentiment/reports/ | `--output ./report.md` |
| `--config` | 配置文件路径 | config.yaml | `--config ./my_config.yaml` |
| `--verbose` | 显示详细进度 | 开启 | `--verbose` |
| `--quiet` | 静默模式 | 关闭 | `--quiet` |
| `--help` | 显示帮助信息 | - | `--help` |

## 输出说明

### 成功执行

当分析成功完成时，CLI会输出：

```
============================================================
分析完成
============================================================
✅ MD格式:
   报告路径: output/sentiment/reports/sentiment_20240126.md
   图表路径: output/sentiment/charts/sentiment_20240126.png

============================================================
```

退出码：`0`

### 部分成功

当使用 `--format all` 且部分格式成功时：

```
============================================================
分析完成
============================================================
✅ MD格式:
   报告路径: output/sentiment/reports/sentiment_20240126.md
   图表路径: output/sentiment/charts/sentiment_20240126.png

❌ PDF格式失败:
   错误: PDF导出失败
   警告: 已降级为Markdown格式

============================================================
```

退出码：`2`

### 执行失败

当分析失败时，CLI会输出详细的错误信息：

```
❌ 配置加载失败: 未找到配置文件 config.yaml
   请检查配置文件是否存在且格式正确
```

退出码：`1`

## 退出码说明

| 退出码 | 含义 | 说明 |
|--------|------|------|
| 0 | 成功 | 所有操作成功完成 |
| 1 | 失败 | 执行过程中发生错误 |
| 2 | 部分成功 | 使用all格式时，部分格式成功 |
| 130 | 用户中断 | 用户按Ctrl+C中断执行 |

## 进度显示

默认情况下，CLI会显示详细的执行进度：

```
============================================================
A股情绪分析Agent
============================================================
分析日期: 2024-01-26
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
```

### 静默模式

使用 `--quiet` 参数可以关闭进度显示，只输出最终结果：

```bash
python sentiment_cli.py --quiet
```

## 错误处理

### 配置错误

如果配置文件不存在或格式错误：

```
❌ 配置加载失败: 未找到配置文件 config.yaml
   请检查配置文件是否存在且格式正确
```

**解决方案**：
1. 确保 `config.yaml` 文件存在
2. 检查配置文件格式是否正确
3. 使用 `--config` 参数指定配置文件路径

### 日期格式错误

如果日期格式不正确：

```
❌ 日期格式错误: 2024/01/26，请使用 YYYY-MM-DD 格式
```

**解决方案**：使用正确的日期格式 `YYYY-MM-DD`

### 输出路径错误

如果输出路径与格式不匹配：

```
❌ 输出格式为md，但文件扩展名为 .pdf，请使用 .md 扩展名
```

**解决方案**：确保输出文件扩展名与格式匹配

### 数据获取失败

如果数据获取失败：

```
❌ 数据获取失败: 网络连接超时
   建议: 请检查网络连接或稍后重试
```

**解决方案**：
1. 检查网络连接
2. 检查数据源API是否可用
3. 稍后重试

### LLM调用失败

如果LLM调用失败：

```
❌ LLM分析失败: API调用失败
   建议: 请检查API密钥和配额
   警告: 将使用降级模式：仅提供基础指标数据，不包含LLM分析
```

**解决方案**：
1. 检查LLM API密钥是否正确
2. 检查API配额是否充足
3. 系统会自动降级，仍然生成基础报告

## 日志文件

所有执行日志都会记录到 `sentiment_cli.log` 文件中，包括：

- 配置加载信息
- 数据获取过程
- 指标计算过程
- LLM分析过程
- 错误和警告信息

查看日志：

```bash
# Windows
type sentiment_cli.log

# Linux/Mac
cat sentiment_cli.log
```

## 集成到自动化工作流

### 定时任务

#### Windows任务计划程序

1. 打开任务计划程序
2. 创建基本任务
3. 设置触发器（每日、每周等）
4. 设置操作：运行 `run_sentiment_analysis.bat`

#### Linux Cron

```bash
# 每天收盘后执行（16:00）
0 16 * * 1-5 cd /path/to/sentiment_replay_agent && python sentiment_cli.py
```

### 脚本集成

#### Python脚本

```python
import subprocess
import sys

# 执行情绪分析
result = subprocess.run(
    ["python", "sentiment_cli.py", "--date", "2024-01-26"],
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("分析成功")
    print(result.stdout)
else:
    print("分析失败")
    print(result.stderr)
    sys.exit(1)
```

#### Shell脚本

```bash
#!/bin/bash

# 执行情绪分析
python sentiment_cli.py --date 2024-01-26

# 检查退出码
if [ $? -eq 0 ]; then
    echo "分析成功"
else
    echo "分析失败"
    exit 1
fi
```

## 常见问题

### Q: 如何分析最新交易日？

A: 直接运行 `python sentiment_cli.py`，不需要指定日期参数。

### Q: 如何同时生成Markdown和PDF格式？

A: 使用 `--format all` 参数：`python sentiment_cli.py --format all`

### Q: 输出文件保存在哪里？

A: 默认保存在 `output/sentiment/` 目录下：
- 报告：`output/sentiment/reports/`
- 图表：`output/sentiment/charts/`

### Q: 如何修改默认配置？

A: 编辑 `config.yaml` 文件中的 `sentiment` 配置节，或使用环境变量覆盖。

### Q: 如何查看详细的错误信息？

A: 查看 `sentiment_cli.log` 日志文件。

### Q: 可以在没有LLM的情况下运行吗？

A: 不可以，LLM是核心功能。但如果LLM调用失败，系统会自动降级，仍然生成基础指标报告。

## 示例场景

### 场景1：每日收盘后分析

```bash
# 分析最新交易日，输出Markdown格式
python sentiment_cli.py

# 查看报告
type output\sentiment\reports\sentiment_20240126.md
```

### 场景2：回测历史数据

```bash
# 分析多个历史日期
python sentiment_cli.py --date 2024-01-15
python sentiment_cli.py --date 2024-01-16
python sentiment_cli.py --date 2024-01-17
```

### 场景3：生成PDF报告分享

```bash
# 生成PDF格式报告
python sentiment_cli.py --format pdf --output ./reports/weekly_report.pdf
```

### 场景4：静默模式集成到脚本

```bash
# 静默模式，只输出结果
python sentiment_cli.py --quiet > result.txt
```

## 技术支持

如有问题，请：

1. 查看 `sentiment_cli.log` 日志文件
2. 检查 `config.yaml` 配置文件
3. 参考项目README文档
4. 提交Issue到项目仓库

## 更新日志

### v1.0.0 (2024-01-20)

- ✅ 初始版本发布
- ✅ 支持命令行参数解析
- ✅ 支持多种输出格式（md/pdf/all）
- ✅ 支持自定义配置文件
- ✅ 完善的错误处理和退出码
- ✅ 详细的进度显示
- ✅ Windows批处理脚本支持
