# PromptEngine 实现说明

## 概述

PromptEngine 是情绪分析系统的提示词构建引擎，负责加载模板、格式化数据、构建完整的LLM提示词。

## 实现的功能

### 1. 提示词模板文件

创建了以下模板文件：

- **`prompts/sentiment/system.txt`**: 系统提示词
  - 包含周期方法论核心概念
  - 包含周期演绎顺序（冰冰点→修复→分歧→共振→退潮）
  - 包含关键信号识别（背离、共振、三线耦合、市场失灵点）
  - 包含顺序逻辑（大盘领先情绪的基本规律）
  - 包含极值定义（使用标准差定义极端冰点和极端高潮）
  - 包含分析任务说明
  - 包含JSON输出格式要求

- **`prompts/sentiment/analysis.txt`**: 分析提示词模板
  - 包含三线情绪指标表格占位符
  - 包含最新日与昨日环比数据占位符
  - 包含每日市场细节表格占位符
  - 包含最后一日市场细节占位符
  - 包含分析要求说明

- **`prompts/sentiment/examples/sentiment_example.json`**: Few-shot示例
  - 包含完整的输入输出示例
  - 展示期望的分析深度和格式

### 2. PromptEngine 类

实现了 `src/sentiment/prompt_engine.py`，提供以下功能：

#### 核心方法

1. **`load_template(template_name)`**: 加载提示词模板文件
2. **`get_system_prompt()`**: 获取系统提示词（带缓存）
3. **`get_analysis_template()`**: 获取分析提示词模板（带缓存）
4. **`load_examples()`**: 加载Few-shot示例（带缓存）
5. **`render_template(template, variables)`**: 渲染模板变量

#### 数据格式化方法

1. **`format_sentiment_data(indicators)`**: 格式化15日情绪数据表格
   - 输出Markdown表格格式
   - 包含交易日期、大盘系数、超短情绪、亏钱效应

2. **`format_latest_comparison(indicators)`**: 格式化最新日与昨日环比数据
   - 计算环比变化百分比
   - 格式化为易读的文本

3. **`format_daily_market_details_table(market_data_list)`**: 格式化每日市场细节表格
   - 包含指数涨幅、上涨家数、涨停数、最高板、炸板率等关键指标
   - 输出Markdown表格格式

4. **`format_latest_market_details(market_data)`**: 格式化最后一日市场细节
   - 包含所有市场指标的详细信息
   - 包含连板家数分布
   - 包含最高板个股信息（如果有）

5. **`build_prompt(indicators, market_data_list)`**: 构建完整的LLM提示词
   - 组合系统提示词和分析提示词
   - 渲染所有模板变量
   - 返回完整的提示词字符串

## 使用示例

```python
from src.sentiment import PromptEngine, SentimentCalculator

# 1. 准备数据
calculator = SentimentCalculator()
indicators = calculator.calculate_all_indicators(market_data_list)

# 2. 初始化PromptEngine
engine = PromptEngine(template_dir="prompts/sentiment/")

# 3. 构建完整提示词
full_prompt = engine.build_prompt(indicators, market_data_list)

# 4. 使用提示词调用LLM
# response = llm_client.chat(full_prompt)
```

详细示例请参考：
- `test_prompt_engine.py`: 功能测试脚本
- `examples/example_prompt_engine.py`: 完整使用示例

## 提示词结构

生成的完整提示词包含以下部分：

1. **系统提示词**（约1800字符）
   - 角色定义
   - 周期方法论
   - 分析任务
   - 输出格式

2. **三线情绪指标表格**
   - 15个交易日的数据
   - Markdown表格格式

3. **最新日与昨日环比数据**
   - 三条指标线的环比变化

4. **每日市场细节表格**
   - 15个交易日的详细市场数据
   - 包含涨停数、炸板率、百日新高等

5. **最后一日市场细节**
   - 最新一日的完整市场数据
   - 包含连板梯队、最高板个股等

6. **分析要求**
   - 特别关注事项
   - 分析重点

## 验证结果

运行 `test_prompt_engine.py` 的测试结果：

```
✓ 系统提示词长度: 1785 字符
✓ 包含'周期方法论': True
✓ 包含'冰冰点': True
✓ 包含'背离': True
✓ 包含'共振': True
✓ 完整提示词长度: 3034 字符
✓ 包含情绪数据表格: True
✓ 包含市场细节表格: True
✓ 包含环比数据: True
✓ 加载了 1 个Few-shot示例
```

## 符合的需求

本实现满足以下需求：

- **Requirements 6.1**: 包含周期方法论的完整定义和演绎顺序说明 ✓
- **Requirements 6.2**: 包含各类周期节点的识别标准和特征描述 ✓
- **Requirements 6.3**: 包含背离、共振、三线耦合等关键概念的详细解释 ✓
- **Requirements 6.4**: 包含顺序逻辑说明大盘领先情绪的基本规律 ✓
- **Requirements 6.5**: 包含极值定义使用标准差定义极端冰点和极端高潮 ✓
- **Requirements 6.6**: 包含15个交易日的三线数据以结构化格式呈现并包含最新日与昨日的环比数据 ✓
- **Requirements 6.7**: 包含Few-shot示例展示期望的分析深度和格式 ✓
- **Requirements 6.8**: 明确要求JSON格式输出避免额外的解释文本 ✓

## 下一步

PromptEngine 已经完成，可以继续实现：

- Task 6: 实现LLM分析模块（SentimentLLMAnalyzer）
  - 使用 PromptEngine 构建提示词
  - 调用LLM API
  - 解析JSON响应
  - 错误处理和重试逻辑
