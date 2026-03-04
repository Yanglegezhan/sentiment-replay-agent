# A股情绪分析Agent

基于LLM的智能A股市场情绪分析系统，通过计算三条核心情绪指标线（大盘系数、超短情绪、亏钱效应），利用大语言模型识别市场周期节点和分析情绪状态，为短线交易提供决策支持。

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

编辑 `config.yaml` 文件，配置LLM和数据源：

```yaml
llm:
  provider: zhipu  # 或 deepseek
  api_key: your_api_key_here

sentiment:
  data_source:
    provider: kaipanla
    timeout: 60
    max_retries: 5
  num_trading_days: 15
```

### 3. 运行分析

```bash
# 分析最新交易日
python sentiment_cli.py

# 分析指定日期
python sentiment_cli.py --date 2026-01-19

# 输出PDF格式
python sentiment_cli.py --format pdf

# Windows用户可以使用批处理脚本
run_sentiment_analysis.bat
```

## 项目结构

```
sentiment_replay_agent/
├── src/                          # 源代码
│   ├── data/                     # 数据获取模块
│   ├── llm/                      # LLM客户端
│   └── sentiment/                # 情绪分析核心模块
│       ├── agent.py              # 主控Agent
│       ├── calculator.py         # 指标计算器
│       ├── chart_generator.py    # 图表生成器
│       ├── config_loader.py      # 配置加载器
│       ├── error_handler.py      # 错误处理器
│       ├── llm_analyzer.py       # LLM分析器
│       ├── models.py             # 数据模型
│       ├── prompt_engine.py      # 提示词引擎
│       └── report_exporter.py    # 报告导出器
├── tests/                        # 测试文件
├── examples/                     # 示例代码
├── prompts/                      # 提示词模板
├── output/                       # 输出目录
│   └── sentiment/
│       ├── reports/              # 分析报告
│       ├── charts/               # 趋势图表
│       └── cache/                # 数据缓存
├── docs/                         # 文档
│   ├── CLI_USAGE.md              # CLI使用指南
│   ├── CLI_IMPLEMENTATION.md     # CLI实现文档
│   ├── AGENT_IMPLEMENTATION.md   # Agent实现文档
│   └── ...                       # 其他文档
├── sentiment_cli.py              # 命令行接口
├── run_sentiment_analysis.bat    # Windows批处理脚本
├── config.yaml                   # 配置文件
└── README.md                     # 本文件
```

## 核心功能

### 1. 情绪指标计算

- **大盘系数** = 上涨家数 / 20
- **超短情绪** = 涨停数 + (新增百日新高 / 2) + (昨日涨停表现 * 10)
- **亏钱效应** = (炸板率 * 100) + (跌停数 + 大幅回撤家数) * 2

### 2. 周期节点识别

基于LLM识别市场周期节点：
- 冰冰点（周期之始）
- 冰冰点次日修复
- 修复后分歧（第二买点）
- 共振高潮
- 退潮阶段
- 顶背离/底背离
- 三线耦合

### 3. 情绪分析

- 赚钱效应评分（0-100分）
- 背离分析（大盘与情绪的领先滞后关系）
- 细节盘点（最高板溢价、断板反馈、炸板率等）
- 操作策略建议（仓位建议、风险提示）
- 下一节点预判

### 4. 可视化报告

- 三线趋势图（大盘系数、超短情绪、亏钱效应）
- 周期节点标注
- Markdown/PDF格式报告

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--date` | 分析日期 (YYYY-MM-DD) | 最新交易日 |
| `--format` | 输出格式 (md/pdf/all) | md |
| `--output` | 输出文件路径 | 自动生成 |
| `--config` | 配置文件路径 | config.yaml |
| `--verbose` | 显示详细进度 | 开启 |
| `--quiet` | 静默模式 | 关闭 |

## 使用示例

### 基本使用

```bash
# 分析最新交易日
python sentiment_cli.py
```

### 指定日期

```bash
# 分析2026年1月19日
python sentiment_cli.py --date 2026-01-19
```

### 输出所有格式

```bash
# 同时生成Markdown和PDF
python sentiment_cli.py --format all
```

### 自定义输出路径

```bash
# 指定输出路径
python sentiment_cli.py --output ./reports/weekly_report.md
```

## 输出示例

### 成功执行

```
============================================================
A股情绪分析Agent
============================================================
分析日期: 2026-01-19
输出格式: md
============================================================

⚙️  正在加载配置...
   LLM提供商: zhipu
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
   报告路径: output/sentiment/reports/sentiment_20260119.md
   图表路径: output/sentiment/charts/sentiment_20260119.png

============================================================
分析完成
============================================================
✅ MD格式:
   报告路径: output/sentiment/reports/sentiment_20260119.md
   图表路径: output/sentiment/charts/sentiment_20260119.png

============================================================
```

## 错误处理

系统具有完善的错误处理和降级策略：

1. **LLM分析失败** → 提供基础指标数据和图表
2. **图表生成失败** → 仍然生成文本报告
3. **PDF导出失败** → 降级为Markdown格式
4. **数据获取失败** → 自动重试（最多5次）

## 退出码

| 退出码 | 含义 |
|--------|------|
| 0 | 成功 |
| 1 | 失败 |
| 2 | 部分成功 |
| 130 | 用户中断 |

## 数据源

系统支持多种数据源：

- **开盘啦（推荐）**：提供高质量市场数据，准确率99%+
- **AKShare（备选）**：部分指标为估算值

## 配置说明

### LLM配置

```yaml
llm:
  provider: zhipu  # 支持: zhipu, deepseek
  model: glm-4-flash  # 模型名称
  api_key: your_api_key_here
  base_url: https://open.bigmodel.cn/api/paas/v4/  # API地址
  temperature: 0.3
  max_tokens: 4096
```

### 情绪分析配置

```yaml
sentiment:
  data_source:
    provider: kaipanla  # 数据源提供商
    timeout: 60         # 超时时间（秒）
    max_retries: 5      # 最大重试次数
  
  num_trading_days: 15  # 分析的交易日数量
  
  output:
    dir: output/sentiment/  # 输出目录
    default_format: md      # 默认格式
    chart_format: png       # 图表格式
  
  prompts:
    template_dir: prompts/sentiment/  # 提示词模板目录
    temperature: 0.3                  # LLM温度参数
    max_tokens: 4096                  # 最大token数
```

## 开发文档

详细的开发文档请查看 `docs/` 目录：

- [CLI使用指南](docs/CLI_USAGE.md)
- [CLI实现文档](docs/CLI_IMPLEMENTATION.md)
- [Agent实现文档](docs/AGENT_IMPLEMENTATION.md)
- [配置管理文档](docs/CONFIG_MANAGEMENT_IMPLEMENTATION.md)
- [图表生成文档](docs/CHART_GENERATOR_IMPLEMENTATION.md)
- [LLM分析器文档](docs/LLM_ANALYZER_IMPLEMENTATION.md)
- [提示词引擎文档](docs/PROMPT_ENGINE_IMPLEMENTATION.md)
- [报告导出器文档](docs/REPORT_EXPORTER_IMPLEMENTATION.md)
- [开盘啦集成文档](docs/KAIPANLA_INTEGRATION.md)
- [CSV缓存使用文档](docs/CSV_CACHE_USAGE.md)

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

### Q: LLM调用失败怎么办？

A: 系统会自动重试3次，如果仍然失败，会使用降级模式生成基础报告（不包含LLM分析）。

## 集成到自动化工作流

### Python脚本集成

```python
import subprocess

result = subprocess.run(
    ["python", "sentiment_cli.py", "--date", "2026-01-19"],
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("分析成功")
else:
    print("分析失败")
```

### Windows定时任务

1. 打开任务计划程序
2. 创建基本任务
3. 设置触发器（每日16:00）
4. 设置操作：运行 `run_sentiment_analysis.bat`

### Linux Cron

```bash
# 每天收盘后执行（16:00）
0 16 * * 1-5 cd /path/to/sentiment_replay_agent && python sentiment_cli.py
```

## 技术栈

- **Python 3.8+**
- **LLM**: 智谱AI / DeepSeek
- **数据源**: 开盘啦 / AKShare
- **可视化**: Matplotlib, Seaborn
- **PDF生成**: ReportLab
- **测试**: Pytest, Hypothesis

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 更新日志

### v1.1.0 (2026-03-04)

- ✅ 添加每日定时任务脚本 `daily_task.py`
- ✅ 飞书图片直接显示（无需点击链接）
- ✅ 支持 MiniMax 模型
- ✅ GitHub Actions 自动化
- ✅ 修复 Windows UTF-8 编码问题

### v1.0.0 (2026-01-20)

- ✅ 初始版本发布
- ✅ 支持命令行接口
- ✅ 支持多种输出格式（md/pdf/all）
- ✅ 完善的错误处理和降级策略
- ✅ 详细的进度显示
- ✅ Windows批处理脚本支持
- ✅ 开盘啦数据源集成
- ✅ LLM情绪分析
- ✅ 周期节点识别
- ✅ 三线趋势图生成

## 联系方式

如有问题，请提交Issue或联系开发者。
