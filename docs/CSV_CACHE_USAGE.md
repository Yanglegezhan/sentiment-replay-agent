# CSV缓存功能使用说明

## 概述

KaipanlaSentimentSource现在支持CSV缓存功能，可以避免重复调用API，提高数据获取效率。支持增量更新，当需要更多历史数据时，只获取缺失的日期。

## 功能特性

### 1. 自动缓存管理
- ✅ 首次获取数据时自动创建CSV缓存文件
- ✅ 后续获取相同日期范围的数据时直接从缓存读取
- ✅ 需要更多历史数据时自动增量更新
- ✅ 支持禁用缓存，直接从API获取

### 2. 智能增量更新
- ✅ 自动检测缺失的交易日
- ✅ 只获取缺失的日期，避免重复请求
- ✅ 自动合并缓存数据和新数据
- ✅ 自动保存更新后的数据到CSV

### 3. 数据完整性
- ✅ 所有字段完整保存
- ✅ 连板梯队数据以JSON格式存储
- ✅ 日期自动排序
- ✅ 数据验证确保质量

## 使用方法

### 基本使用（启用缓存）

```python
from datetime import date
from src.data.kaipanla_sentiment_source import KaipanlaSentimentSource

# 创建数据源实例（默认启用缓存）
source = KaipanlaSentimentSource(
    max_retries=5,
    timeout=60,
    enable_cache=True  # 启用CSV缓存（默认）
)

# 获取数据（自动使用缓存）
market_data_list = source.fetch_sentiment_market_data_with_cache(
    end_date=date(2026, 1, 16),
    num_days=15
)

print(f"获取了 {len(market_data_list)} 个交易日的数据")
```

### 自定义缓存目录

```python
# 指定自定义缓存目录
source = KaipanlaSentimentSource(
    cache_dir="my_custom_cache",  # 自定义缓存目录
    enable_cache=True
)
```

### 禁用缓存

```python
# 禁用缓存，直接从API获取
source = KaipanlaSentimentSource(
    enable_cache=False  # 禁用缓存
)

# 使用原有方法（不使用缓存）
market_data_list = source.fetch_sentiment_market_data(
    end_date=date(2026, 1, 16),
    num_days=15
)
```

## 工作流程

### 首次使用（无缓存）

```
1. 检查CSV缓存 → 不存在
2. 识别所需的交易日（如15个）
3. 从API获取所有15个交易日的数据
4. 保存到CSV缓存文件
5. 返回数据
```

**输出示例**：
```
需要获取的交易日范围: 2026-01-02 至 2026-01-16
⚠️  无缓存数据，需要获取全部 15 个交易日

开始获取缺失数据...
  [1/15] 获取 2026-01-02 的数据...
  [2/15] 获取 2026-01-03 的数据...
  ...
✓ 成功获取 15 个交易日的新数据
✓ 已保存 15 条数据到缓存
```

### 第二次使用（有缓存，无缺失）

```
1. 检查CSV缓存 → 存在
2. 加载缓存数据
3. 检查所需日期 → 全部存在
4. 直接从缓存返回数据（无API调用）
```

**输出示例**：
```
需要获取的交易日范围: 2026-01-02 至 2026-01-16
✓ 从缓存加载了 15 条数据
✓ 缓存中已包含所有所需日期

✓ 最终返回 15 个交易日的数据
```

### 增量更新（有缓存，有缺失）

```
1. 检查CSV缓存 → 存在
2. 加载缓存数据（如15条）
3. 检查所需日期（如需要20条）→ 缺失5条
4. 只从API获取缺失的5个交易日
5. 合并缓存数据和新数据
6. 保存更新后的数据到CSV
7. 返回所需的20个交易日数据
```

**输出示例**：
```
需要获取的交易日范围: 2025-12-25 至 2026-01-16
✓ 从缓存加载了 15 条数据
⚠️  缓存中缺失 5 个交易日，需要增量获取
缺失日期: [2025-12-25, 2025-12-26, 2025-12-27, 2025-12-30, 2025-12-31]

开始获取缺失数据...
  [1/5] 获取 2025-12-25 的数据...
  [2/5] 获取 2025-12-26 的数据...
  ...
✓ 成功获取 5 个交易日的新数据
✓ 已保存 20 条数据到缓存

✓ 最终返回 20 个交易日的数据
```

## 缓存文件

### 默认位置

```
sentiment_replay_agent/
└── output/
    └── sentiment/
        └── cache/
            └── market_data_cache.csv
```

### 文件格式

CSV文件包含以下列：

| 列名 | 类型 | 说明 |
|------|------|------|
| trading_date | date | 交易日期 |
| index_change | float | 指数涨幅(%) |
| all_a_change | float | 全A涨幅(%) |
| up_count | int | 上涨家数 |
| down_count | int | 下跌家数 |
| limit_up_count | int | 涨停数 |
| consecutive_limit_up | JSON | 连板梯队分布 |
| max_consecutive | int | 最高板 |
| max_consecutive_stocks | str | 最高板个股名字 |
| max_consecutive_concepts | str | 最高板个股概念 |
| yesterday_limit_up_performance | float | 昨日涨停今表现(%) |
| new_100day_high_count | int | 百日新高家数 |
| limit_down_count | int | 跌停数 |
| blown_limit_up_count | int | 炸板家数 |
| blown_limit_up_rate | float | 炸板率 |
| large_pullback_count | int | 大幅回撤家数 |
| yesterday_blown_performance | float | 昨日断板今表现(%) |

### 示例数据

```csv
trading_date,index_change,all_a_change,up_count,down_count,limit_up_count,consecutive_limit_up,max_consecutive,...
2026-01-12,1.09,1.09,3958,1111,178,"{""1"": 3, ""2"": 3, ""3"": 2, ""4"": 1, ""6"": 1}",6,...
2026-01-13,-0.64,-0.64,2077,3003,65,"{""1"": 3, ""2"": 3, ""3"": 3, ""4"": 2, ""6"": 1}",6,...
```

## 性能对比

### 无缓存（每次都从API获取）

```
获取15个交易日数据：
- API调用次数: 15次
- 耗时: ~75秒（每次5秒）
- 网络依赖: 高
```

### 有缓存（首次）

```
获取15个交易日数据：
- API调用次数: 15次
- 耗时: ~75秒
- 缓存创建: ✓
```

### 有缓存（第二次，无缺失）

```
获取15个交易日数据：
- API调用次数: 0次
- 耗时: <1秒
- 网络依赖: 无
- 性能提升: 75倍
```

### 有缓存（增量更新）

```
获取20个交易日数据（缓存中有15个）：
- API调用次数: 5次（只获取缺失的）
- 耗时: ~25秒
- 网络依赖: 低
- 性能提升: 3倍
```

## 最佳实践

### 1. 日常使用

```python
# 推荐：启用缓存，提高效率
source = KaipanlaSentimentSource(enable_cache=True)

# 每天只需获取一次，后续直接使用缓存
market_data = source.fetch_sentiment_market_data_with_cache(
    end_date=date.today(),
    num_days=15
)
```

### 2. 历史数据分析

```python
# 首次获取大量历史数据
source = KaipanlaSentimentSource(enable_cache=True)

# 获取60个交易日的数据（约3个月）
market_data = source.fetch_sentiment_market_data_with_cache(
    end_date=date(2026, 1, 16),
    num_days=60
)

# 后续分析直接使用缓存，无需重复获取
```

### 3. 定期更新

```python
# 每天定时更新缓存
from datetime import date

source = KaipanlaSentimentSource(enable_cache=True)

# 获取最新数据（自动增量更新）
market_data = source.fetch_sentiment_market_data_with_cache(
    end_date=date.today(),
    num_days=15
)
```

### 4. 清理缓存

```python
# 如果需要重新获取所有数据，删除缓存文件
from pathlib import Path

cache_file = Path("output/sentiment/cache/market_data_cache.csv")
if cache_file.exists():
    cache_file.unlink()
    print("缓存已清理")
```

## 注意事项

### 1. 缓存更新策略

- 缓存文件不会自动过期
- 如果需要更新已有日期的数据，需要手动删除缓存文件
- 建议定期（如每周）清理缓存，重新获取最新数据

### 2. 磁盘空间

- 每条记录约1KB
- 100个交易日约100KB
- 1年数据（约250个交易日）约250KB
- 磁盘空间占用很小

### 3. 数据一致性

- 缓存数据与API数据可能存在时间差
- 如果开盘啦数据有更新，缓存不会自动同步
- 建议在重要分析前清理缓存

### 4. 并发访问

- 当前实现不支持多进程并发写入
- 如果需要并发，建议使用数据库而非CSV

## 故障排查

### 问题1: 缓存文件损坏

**症状**: 加载缓存时报错

**解决方案**:
```python
# 删除缓存文件，重新获取
cache_file = Path("output/sentiment/cache/market_data_cache.csv")
cache_file.unlink()
```

### 问题2: 缓存数据不完整

**症状**: 缓存中缺少某些字段

**解决方案**:
```python
# 清理缓存，使用新版本重新获取
cache_file = Path("output/sentiment/cache/market_data_cache.csv")
cache_file.unlink()
```

### 问题3: 增量更新失败

**症状**: 增量更新时API调用失败

**解决方案**:
```python
# 增加重试次数和超时时间
source = KaipanlaSentimentSource(
    max_retries=10,  # 增加重试次数
    timeout=120,     # 增加超时时间
    enable_cache=True
)
```

## 测试验证

运行测试脚本验证CSV缓存功能：

```bash
cd sentiment_replay_agent
python test_csv_cache.py
```

**预期输出**:
```
CSV缓存功能测试
============================================================
首次使用缓存: ✓ 通过
第二次使用缓存: ✓ 通过
增量更新: ✓ 通过
禁用缓存: ✓ 通过
检查缓存文件: ✓ 通过

总计: 5/5 测试通过

🎉 所有测试通过！
```

## 总结

CSV缓存功能的优势：

1. ✅ **性能提升**: 避免重复API调用，速度提升75倍
2. ✅ **智能增量**: 只获取缺失的数据，节省时间
3. ✅ **简单易用**: 默认启用，无需额外配置
4. ✅ **数据完整**: 所有字段完整保存
5. ✅ **灵活控制**: 支持启用/禁用，自定义缓存目录

建议在日常使用中启用CSV缓存，可以显著提高数据获取效率！
