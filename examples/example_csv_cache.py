"""CSV缓存功能使用示例

演示如何使用KaipanlaSentimentSource的CSV缓存功能。
"""

import sys
from datetime import date
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.data.kaipanla_sentiment_source import KaipanlaSentimentSource


def example_1_basic_usage():
    """示例1: 基本使用（启用缓存）"""
    print("=" * 60)
    print("示例1: 基本使用（启用缓存）")
    print("=" * 60)
    
    # 创建数据源实例（默认启用缓存）
    source = KaipanlaSentimentSource(
        max_retries=5,
        timeout=60,
        enable_cache=True  # 启用CSV缓存（默认）
    )
    
    # 获取最近15个交易日的数据
    print("\n获取最近15个交易日的数据...")
    market_data_list = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=15
    )
    
    print(f"\n✓ 成功获取 {len(market_data_list)} 个交易日的数据")
    
    # 显示数据摘要
    print(f"\n数据摘要（前5个）:")
    for i, market_data in enumerate(market_data_list[:5], 1):
        print(f"  {i}. {market_data.trading_date}: "
              f"指数{market_data.index_change:+.2f}%, "
              f"涨停{market_data.limit_up_count}只, "
              f"最高{market_data.max_consecutive}连板, "
              f"炸板率{market_data.blown_limit_up_rate:.2%}")


def example_2_incremental_update():
    """示例2: 增量更新"""
    print("\n" + "=" * 60)
    print("示例2: 增量更新")
    print("=" * 60)
    
    source = KaipanlaSentimentSource(enable_cache=True)
    
    # 第一次获取15个交易日
    print("\n第一次获取15个交易日的数据...")
    market_data_list_1 = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=15
    )
    print(f"✓ 获取了 {len(market_data_list_1)} 个交易日")
    
    # 第二次获取30个交易日（会增量更新）
    print("\n第二次获取30个交易日的数据（增量更新）...")
    market_data_list_2 = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=30
    )
    print(f"✓ 获取了 {len(market_data_list_2)} 个交易日")
    
    print(f"\n增量更新了 {len(market_data_list_2) - len(market_data_list_1)} 个交易日")


def example_3_cache_performance():
    """示例3: 缓存性能对比"""
    print("\n" + "=" * 60)
    print("示例3: 缓存性能对比")
    print("=" * 60)
    
    import time
    
    source = KaipanlaSentimentSource(enable_cache=True)
    
    # 第一次获取（可能需要从API获取）
    print("\n第一次获取数据...")
    start_time = time.time()
    market_data_list_1 = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=10
    )
    time_1 = time.time() - start_time
    print(f"✓ 耗时: {time_1:.2f}秒")
    
    # 第二次获取相同数据（从缓存读取）
    print("\n第二次获取相同数据（从缓存）...")
    start_time = time.time()
    market_data_list_2 = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=10
    )
    time_2 = time.time() - start_time
    print(f"✓ 耗时: {time_2:.2f}秒")
    
    # 性能对比
    if time_2 > 0:
        speedup = time_1 / time_2
        print(f"\n性能提升: {speedup:.1f}倍")


def example_4_custom_cache_dir():
    """示例4: 自定义缓存目录"""
    print("\n" + "=" * 60)
    print("示例4: 自定义缓存目录")
    print("=" * 60)
    
    # 指定自定义缓存目录
    custom_cache_dir = "my_custom_cache"
    
    source = KaipanlaSentimentSource(
        cache_dir=custom_cache_dir,
        enable_cache=True
    )
    
    print(f"\n使用自定义缓存目录: {custom_cache_dir}")
    
    # 获取数据
    market_data_list = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=5
    )
    
    print(f"✓ 成功获取 {len(market_data_list)} 个交易日的数据")
    
    # 检查缓存文件
    cache_file = Path(custom_cache_dir) / "market_data_cache.csv"
    if cache_file.exists():
        print(f"✓ 缓存文件已创建: {cache_file}")


def example_5_disable_cache():
    """示例5: 禁用缓存"""
    print("\n" + "=" * 60)
    print("示例5: 禁用缓存")
    print("=" * 60)
    
    # 禁用缓存
    source = KaipanlaSentimentSource(enable_cache=False)
    
    print("\n禁用缓存，直接从API获取数据...")
    
    # 使用原有方法（不使用缓存）
    market_data_list = source.fetch_sentiment_market_data(
        end_date=date(2026, 1, 16),
        num_days=3
    )
    
    print(f"✓ 成功获取 {len(market_data_list)} 个交易日的数据")


def example_6_data_analysis():
    """示例6: 使用缓存数据进行分析"""
    print("\n" + "=" * 60)
    print("示例6: 使用缓存数据进行分析")
    print("=" * 60)
    
    source = KaipanlaSentimentSource(enable_cache=True)
    
    # 获取数据
    market_data_list = source.fetch_sentiment_market_data_with_cache(
        end_date=date(2026, 1, 16),
        num_days=15
    )
    
    # 分析数据
    print(f"\n数据分析（{len(market_data_list)}个交易日）:")
    
    # 计算平均值
    avg_limit_up = sum(d.limit_up_count for d in market_data_list) / len(market_data_list)
    avg_blown_rate = sum(d.blown_limit_up_rate for d in market_data_list) / len(market_data_list)
    max_consecutive = max(d.max_consecutive for d in market_data_list)
    
    print(f"  平均涨停数: {avg_limit_up:.1f}只")
    print(f"  平均炸板率: {avg_blown_rate:.2%}")
    print(f"  最高连板: {max_consecutive}连板")
    
    # 找出涨停最多的一天
    max_limit_up_day = max(market_data_list, key=lambda x: x.limit_up_count)
    print(f"\n涨停最多的一天:")
    print(f"  日期: {max_limit_up_day.trading_date}")
    print(f"  涨停数: {max_limit_up_day.limit_up_count}只")
    print(f"  指数涨幅: {max_limit_up_day.index_change:+.2f}%")
    
    # 找出炸板率最高的一天
    max_blown_day = max(market_data_list, key=lambda x: x.blown_limit_up_rate)
    print(f"\n炸板率最高的一天:")
    print(f"  日期: {max_blown_day.trading_date}")
    print(f"  炸板率: {max_blown_day.blown_limit_up_rate:.2%}")
    print(f"  涨停数: {max_blown_day.limit_up_count}只")


if __name__ == "__main__":
    print("CSV缓存功能使用示例")
    print("=" * 60)
    
    # 运行所有示例
    try:
        example_1_basic_usage()
        example_2_incremental_update()
        example_3_cache_performance()
        example_4_custom_cache_dir()
        example_5_disable_cache()
        example_6_data_analysis()
        
        print("\n" + "=" * 60)
        print("所有示例运行完成！")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ 示例运行失败: {e}")
        import traceback
        traceback.print_exc()
