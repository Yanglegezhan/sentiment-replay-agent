# 文档索引

本目录包含A股情绪分析Agent的所有技术文档。

## 用户文档

### 快速开始
- [CLI使用指南](CLI_USAGE.md) - 命令行接口的详细使用说明
- [CSV缓存快速开始](QUICKSTART_CSV_CACHE.md) - 快速了解CSV缓存功能

### 使用指南
- [CSV缓存使用文档](CSV_CACHE_USAGE.md) - CSV缓存的详细使用说明
- [开盘啦集成文档](KAIPANLA_INTEGRATION.md) - 开盘啦数据源集成说明

## 开发文档

### 核心模块实现

#### 主控模块
- [Agent实现文档](AGENT_IMPLEMENTATION.md) - 情绪分析Agent主控模块的实现细节

#### 数据处理
- [CSV缓存实现文档](CSV_CACHE_IMPLEMENTATION.md) - CSV缓存机制的实现细节
- [开盘啦集成验证](KAIPANLA_INTEGRATION_VERIFICATION.md) - 开盘啦数据源集成验证报告
- [最高板信息更新](MAX_CONSECUTIVE_INFO_UPDATE.md) - 最高板个股信息功能更新说明

#### 分析模块
- [LLM分析器实现文档](LLM_ANALYZER_IMPLEMENTATION.md) - LLM情绪分析器的实现细节
- [提示词引擎实现文档](PROMPT_ENGINE_IMPLEMENTATION.md) - 提示词构建引擎的实现细节

#### 输出模块
- [图表生成器实现文档](CHART_GENERATOR_IMPLEMENTATION.md) - 情绪趋势图生成器的实现细节
- [报告导出器实现文档](REPORT_EXPORTER_IMPLEMENTATION.md) - Markdown/PDF报告导出器的实现细节

#### 配置和工具
- [配置管理实现文档](CONFIG_MANAGEMENT_IMPLEMENTATION.md) - 配置加载和验证的实现细节
- [CLI实现文档](CLI_IMPLEMENTATION.md) - 命令行接口的实现细节

### 技术问题解决

- [中文字体修复](CHINESE_FONT_FIX.md) - 图表中文字体显示问题的解决方案
- [LLM连接测试报告](LLM_CONNECTION_TEST_REPORT.md) - LLM API连接测试结果

## 文档分类

### 按功能分类

#### 数据获取
- 开盘啦集成文档
- 开盘啦集成验证
- CSV缓存实现文档
- CSV缓存使用文档
- 最高板信息更新

#### 指标计算
- Agent实现文档（包含计算器）

#### LLM分析
- LLM分析器实现文档
- 提示词引擎实现文档
- LLM连接测试报告

#### 可视化输出
- 图表生成器实现文档
- 报告导出器实现文档
- 中文字体修复

#### 系统配置
- 配置管理实现文档
- CLI实现文档
- CLI使用指南

### 按读者分类

#### 用户文档
- CLI使用指南
- CSV缓存使用文档
- 快速开始指南
- 开盘啦集成文档

#### 开发者文档
- Agent实现文档
- LLM分析器实现文档
- 提示词引擎实现文档
- 图表生成器实现文档
- 报告导出器实现文档
- 配置管理实现文档
- CLI实现文档
- CSV缓存实现文档

#### 维护文档
- 开盘啦集成验证
- LLM连接测试报告
- 中文字体修复
- 最高板信息更新

## 推荐阅读顺序

### 新用户
1. [CLI使用指南](CLI_USAGE.md) - 了解如何使用系统
2. [快速开始](QUICKSTART_CSV_CACHE.md) - 快速上手
3. [开盘啦集成文档](KAIPANLA_INTEGRATION.md) - 了解数据源

### 开发者
1. [Agent实现文档](AGENT_IMPLEMENTATION.md) - 了解系统架构
2. [配置管理实现文档](CONFIG_MANAGEMENT_IMPLEMENTATION.md) - 了解配置系统
3. [LLM分析器实现文档](LLM_ANALYZER_IMPLEMENTATION.md) - 了解核心分析逻辑
4. [提示词引擎实现文档](PROMPT_ENGINE_IMPLEMENTATION.md) - 了解提示词构建
5. [图表生成器实现文档](CHART_GENERATOR_IMPLEMENTATION.md) - 了解可视化
6. [报告导出器实现文档](REPORT_EXPORTER_IMPLEMENTATION.md) - 了解报告生成
7. [CLI实现文档](CLI_IMPLEMENTATION.md) - 了解命令行接口

### 维护者
1. [开盘啦集成验证](KAIPANLA_INTEGRATION_VERIFICATION.md) - 验证数据源
2. [LLM连接测试报告](LLM_CONNECTION_TEST_REPORT.md) - 测试LLM连接
3. [中文字体修复](CHINESE_FONT_FIX.md) - 解决字体问题
4. [最高板信息更新](MAX_CONSECUTIVE_INFO_UPDATE.md) - 功能更新说明

## 文档更新日志

### 2026-01-20
- ✅ 创建文档索引
- ✅ 整理所有文档到docs目录
- ✅ 添加README.md主文档

### 2026-01-19
- ✅ 完成CLI实现文档
- ✅ 完成CLI使用指南

### 2026-01-15
- ✅ 完成Agent实现文档
- ✅ 完成配置管理实现文档
- ✅ 完成图表生成器实现文档
- ✅ 完成报告导出器实现文档

### 2026-01-10
- ✅ 完成LLM分析器实现文档
- ✅ 完成提示词引擎实现文档
- ✅ 完成开盘啦集成文档

## 贡献指南

如果您想为文档做出贡献，请遵循以下规范：

1. **文档命名**：使用大写字母和下划线，如 `MODULE_NAME_IMPLEMENTATION.md`
2. **文档结构**：包含概述、实现细节、使用示例、常见问题等章节
3. **代码示例**：提供清晰的代码示例和注释
4. **更新日志**：在文档末尾记录更新历史

## 联系方式

如有文档相关问题，请提交Issue或联系开发者。
