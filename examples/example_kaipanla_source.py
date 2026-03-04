"""开盘啦数据源使用示例

展示如何使用KaipanlaSentimentSource获取市场数据。

Requirements: 10.1, 10.2, 10.3, 10.4
"""

import sys
from pathlib import Path
from datetime import date

# 添加src到路径
src_path = Path(__file__).parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from data.kaipanla_sentiment_source import (
    DataFetchError,
    KaipanlaSentimentSource,
    ValidationError,
)
from sentiment.calculator import SentimentCalculator


def example_1_basic_usage():
    """示例1: 基本使用 - 获取单日数据"""
    print("=" * 60)
    print("示例1: 基本使用 - 获取单日数据")
    print("=" * 60)
    
    # 创建数据源实例
    source = KaipanlaSentimentSource(max_retries=5, timeout=60)
    
    # 获取指定日期的数据
    trading_date = date(2026, 1, 16)
    
    try:
        market_data = source.fetch_day_data(trading_date)
        
        print(f"\n交易日期: {market_data.trading_date}")
        print(f"指数涨幅: {market_data.index_change:.2f}%")
        print(f"上涨家数: {market_data.up_count}")
        print(f"下跌家数: {market_data.down_count}")
        print(f"涨停数: {market_data.limit_up_count}")
        print(f"跌停数: {market_data.limit_down_count}")
        print(f"炸板率: {market_data.blown_limit_up_rate:.2%}")
        print(f"最高板: {market_data.max_consecutive}")
        print(f"百日新高: {market_data.new_100day_high_count}")
        print(f"大幅回撤: {market_data.large_pullback_count}")
        
    except DataFetchError as e:
        print(f"获取数据失败: {e}")


def example_2_multiple_days():
    """示例2: 获取多日数据"""
    print("\n" + "=" * 60)
    print("示例2: 获取多日数据（15个交易日）")
    print("=" * 60)
    
    source = KaipanlaSentimentSource(max_retries=5, timeout=60)
    
    # 获取截止到指定日期的15个交易日数据
    end_date = date(2026, 1, 16)
    num_days = 15
    
    try:
        market_data_list = source.fetch_sentiment_market_data(end_date, num_days)
        
        print(f"\n成功获取 {len(market_data_list)} 个交易日的数据")
        print(f"日期范围: {market_data_list[0].trading_date} 至 {market_data_list[-1].trading_date}")
        
        # 显示每日数据摘要
        print("\n每日数据摘要:")
        print(f"{'日期':<12} {'涨停':<6} {'最高板':<6} {'炸板率':<8} {'百日新高':<8}")
        print("-" * 50)
        
        for data in market_data_list:
            print(f"{data.trading_date} {data.limit_up_count:>4}只 "
                  f"{data.max_consecutive:>4}板 "
                  f"{data.blown_limit_up_rate:>6.1%} "
                  f"{data.new_100day_high_count:>6}只")
        
    except (DataFetchError, ValidationError) as e:
        print(f"获取数据失败: {e}")


def example_3_data_validation():
    """示例3: 数据验证"""
    print("\n" + "=" * 60)
    print("示例3: 数据验证")
    print("=" * 60)
    
    source = KaipanlaSentimentSource()
    
    trading_date = date(2026, 1, 16)
    
    try:
        market_data = source.fetch_day_data(trading_date)
        
        # 验证数据完整性
        validation_result = source.validate_data(market_data)
        
        if validation_result.is_valid:
            print(f"\n✓ 数据验证通过")
            print(f"  所有必需字段完整且数值范围合理")
        else:
            print(f"\n✗ 数据验证失败")
            print(f"  缺失字段: {validation_result.missing_fields}")
        
    except DataFetchError as e:
        print(f"获取数据失败: {e}")


def example_4_consecutive_limit_up_analysis():
    """示例4: 连板梯队分析"""
    print("\n" + "=" * 60)
    print("示例4: 连板梯队分析")
    print("=" * 60)
    
    source = KaipanlaSentimentSource()
    
    trading_date = date(2026, 1, 16)
    
    try:
        market_data = source.fetch_day_data(trading_date)
        
        print(f"\n交易日期: {market_data.trading_date}")
        print(f"总涨停数: {market_data.limit_up_count}")
        print(f"最高板: {market_data.max_consecutive}")
        
        # 显示连板梯队分布
        print(f"\n连板梯队分布:")
        if market_data.consecutive_limit_up:
            for consecutive in sorted(market_data.consecutive_limit_up.keys(), reverse=True):
                count = market_data.consecutive_limit_up[consecutive]
                print(f"  {consecutive}连板: {count}只")
        else:
            print("  无连板数据")
        
        # 显示最高板个股信息
        if market_data.max_consecutive_stocks:
            print(f"\n最高板个股:")
            stocks = market_data.max_consecutive_stocks.split("/")
            for stock in stocks:
                print(f"  {stock}")
        
        if market_data.max_consecutive_concepts:
            print(f"\n最高板概念:")
            concepts = market_data.max_consecutive_concepts.split("/")
            for concept in concepts[:5]:  # 显示前5个
                print(f"  {concept}")
        
    except DataFetchError as e:
        print(f"获取数据失败: {e}")


def example_5_sentiment_calculation():
    """示例5: 完整分析流程 - 数据获取 + 情绪指标计算"""
    print("\n" + "=" * 60)
    print("示例5: 完整分析流程 - 数据获取 + 情绪指标计算")
    print("=" * 60)
    
    # 1. 获取数据
    source = KaipanlaSentimentSource()
    end_date = date(2026, 1, 16)
    
    try:
        market_data_list = source.fetch_sentiment_market_data(end_date, num_days=15)
        print(f"\n✓ 成功获取 {len(market_data_list)} 个交易日的数据")
        
        # 2. 计算情绪指标
        calculator = SentimentCalculator()
        indicators = calculator.calculate_all_indicators(market_data_list)
        print(f"✓ 成功计算情绪指标")
        
        # 3. 显示最新一日的情绪指标
        latest = indicators.get_latest()
        print(f"\n最新一日情绪指标 ({latest.trading_date}):")
        print(f"  大盘系数: {latest.market_coefficient:.2f}")
        print(f"  超短情绪: {latest.ultra_short_sentiment:.2f}")
        print(f"  亏钱效应: {latest.loss_effect:.2f}")
        
        # 4. 计算环比变化
        change_pct = indicators.calculate_change_pct()
        print(f"\n环比变化:")
        print(f"  大盘系数: {change_pct['market_coefficient_change']:+.2f}%")
        print(f"  超短情绪: {change_pct['ultra_short_sentiment_change']:+.2f}%")
        print(f"  亏钱效应: {change_pct['loss_effect_change']:+.2f}%")
        
        # 5. 显示15日趋势
        print(f"\n15日情绪指标趋势:")
        print(f"{'日期':<12} {'大盘系数':<10} {'超短情绪':<10} {'亏钱效应':<10}")
        print("-" * 50)
        
        for sentiment in indicators.daily_sentiments:
            print(f"{sentiment.trading_date} "
                  f"{sentiment.market_coefficient:>8.2f} "
                  f"{sentiment.ultra_short_sentiment:>10.2f} "
                  f"{sentiment.loss_effect:>10.2f}")
        
    except (DataFetchError, ValidationError) as e:
        print(f"分析失败: {e}")


if __name__ == "__main__":
    print("开盘啦数据源使用示例")
    print("=" * 60)
    print("注意: 这些示例需要网络连接，可能需要较长时间")
    print("=" * 60)
    
    # 运行所有示例
    example_1_basic_usage()
    example_2_multiple_days()
    example_3_data_validation()
    example_4_consecutive_limit_up_analysis()
    example_5_sentiment_calculation()
    
    print("\n" + "=" * 60)
    print("所有示例运行完成")
    print("=" * 60)
