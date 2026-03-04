"""属性测试：情绪指标计算模块

测试情绪指标计算的正确性属性。

Feature: a-stock-sentiment-analysis
Property 1: 大盘系数计算正确性
Validates: Requirements 1.1
"""

from hypothesis import given, settings, strategies as st

from src.sentiment.calculator import SentimentCalculator


# ============ Property 1: 大盘系数计算正确性 ============


@given(st.integers(min_value=0, max_value=10000))
@settings(max_examples=100, deadline=None)
def test_property_1_market_coefficient_calculation_correctness(up_count: int):
    """Feature: a-stock-sentiment-analysis, Property 1: 大盘系数计算正确性
    
    For any 非负整数上涨家数，计算得到的大盘系数应该等于上涨家数除以20
    
    Validates: Requirements 1.1
    """
    # 计算大盘系数
    result = SentimentCalculator.calculate_market_coefficient(up_count)
    
    # 期望值：上涨家数 / 20
    expected = up_count / 20.0
    
    # 验证计算结果正确（使用浮点数比较容差）
    assert abs(result - expected) < 1e-10, (
        f"大盘系数计算错误: up_count={up_count}, "
        f"expected={expected}, got={result}"
    )
    
    # 验证返回值类型
    assert isinstance(result, float), (
        f"大盘系数应该返回float类型，实际返回: {type(result)}"
    )
    
    # 验证结果非负
    assert result >= 0, (
        f"大盘系数不应该为负数: up_count={up_count}, result={result}"
    )


# ============ 边界情况测试 ============


def test_market_coefficient_zero():
    """测试上涨家数为0的情况"""
    result = SentimentCalculator.calculate_market_coefficient(0)
    assert result == 0.0, "上涨家数为0时，大盘系数应该为0"


def test_market_coefficient_typical_value():
    """测试典型的上涨家数"""
    # 典型值：3316家上涨
    result = SentimentCalculator.calculate_market_coefficient(3316)
    expected = 3316 / 20.0
    assert abs(result - expected) < 1e-10, (
        f"典型值计算错误: expected={expected}, got={result}"
    )


def test_market_coefficient_max_value():
    """测试极大的上涨家数"""
    # 极大值：5000家上涨（理论最大值）
    result = SentimentCalculator.calculate_market_coefficient(5000)
    expected = 5000 / 20.0
    assert abs(result - expected) < 1e-10, (
        f"极大值计算错误: expected={expected}, got={result}"
    )


def test_market_coefficient_small_value():
    """测试较小的上涨家数"""
    # 小值：20家上涨
    result = SentimentCalculator.calculate_market_coefficient(20)
    expected = 1.0
    assert abs(result - expected) < 1e-10, (
        f"小值计算错误: expected={expected}, got={result}"
    )


# ============ Property 2: 超短情绪计算正确性 ============


@given(
    st.integers(min_value=0, max_value=500),
    st.integers(min_value=0, max_value=500),
    st.floats(min_value=-10.0, max_value=10.0, allow_nan=False, allow_infinity=False)
)
@settings(max_examples=100, deadline=None)
def test_property_2_ultra_short_sentiment_calculation_correctness(
    limit_up_count: int,
    new_100day_high_count: int,
    yesterday_limit_up_performance: float
):
    """Feature: a-stock-sentiment-analysis, Property 2: 超短情绪计算正确性
    
    For any 有效的涨停数、新增百日新高家数、昨日涨停表现，
    计算得到的超短情绪应该等于涨停数加上新增百日新高除以2再加上昨日涨停表现乘以10
    
    注意：昨日涨停表现已经是百分比格式（如2.3表示2.3%），所以乘以10而不是1000
    
    Validates: Requirements 1.2
    """
    # 计算超短情绪
    result = SentimentCalculator.calculate_ultra_short_sentiment(
        limit_up_count,
        new_100day_high_count,
        yesterday_limit_up_performance
    )
    
    # 期望值：涨停数 + (新增百日新高 / 2) + (昨日涨停表现 * 10)
    expected = limit_up_count + (new_100day_high_count / 2.0) + (yesterday_limit_up_performance * 10.0)
    
    # 验证计算结果正确（使用浮点数比较容差）
    assert abs(result - expected) < 1e-10, (
        f"超短情绪计算错误: limit_up_count={limit_up_count}, "
        f"new_100day_high_count={new_100day_high_count}, "
        f"yesterday_limit_up_performance={yesterday_limit_up_performance}, "
        f"expected={expected}, got={result}"
    )
    
    # 验证返回值类型
    assert isinstance(result, float), (
        f"超短情绪应该返回float类型，实际返回: {type(result)}"
    )


# ============ 边界情况测试 ============


def test_ultra_short_sentiment_all_zero():
    """测试所有输入为0的情况"""
    result = SentimentCalculator.calculate_ultra_short_sentiment(0, 0, 0.0)
    assert result == 0.0, "所有输入为0时，超短情绪应该为0"


def test_ultra_short_sentiment_typical_value():
    """测试典型的超短情绪计算"""
    # 典型值：52个涨停，28个新高，昨日涨停表现2.3%
    result = SentimentCalculator.calculate_ultra_short_sentiment(52, 28, 2.3)
    expected = 52 + (28 / 2.0) + (2.3 * 10.0)
    assert abs(result - expected) < 1e-10, (
        f"典型值计算错误: expected={expected}, got={result}"
    )


def test_ultra_short_sentiment_negative_performance():
    """测试昨日涨停表现为负的情况"""
    # 昨日涨停今日表现为负（如-1.5%）
    result = SentimentCalculator.calculate_ultra_short_sentiment(50, 20, -1.5)
    expected = 50 + (20 / 2.0) + (-1.5 * 10.0)
    assert abs(result - expected) < 1e-10, (
        f"负值表现计算错误: expected={expected}, got={result}"
    )


def test_ultra_short_sentiment_high_values():
    """测试较大的输入值"""
    # 极端情况：涨停数很多
    result = SentimentCalculator.calculate_ultra_short_sentiment(200, 100, 5.0)
    expected = 200 + (100 / 2.0) + (5.0 * 10.0)
    assert abs(result - expected) < 1e-10, (
        f"大值计算错误: expected={expected}, got={result}"
    )


def test_ultra_short_sentiment_only_limit_up():
    """测试只有涨停数的情况"""
    result = SentimentCalculator.calculate_ultra_short_sentiment(50, 0, 0.0)
    expected = 50.0
    assert abs(result - expected) < 1e-10, (
        f"只有涨停数计算错误: expected={expected}, got={result}"
    )


def test_ultra_short_sentiment_only_new_high():
    """测试只有新高的情况"""
    result = SentimentCalculator.calculate_ultra_short_sentiment(0, 40, 0.0)
    expected = 20.0  # 40 / 2
    assert abs(result - expected) < 1e-10, (
        f"只有新高计算错误: expected={expected}, got={result}"
    )


def test_ultra_short_sentiment_only_performance():
    """测试只有昨日表现的情况"""
    result = SentimentCalculator.calculate_ultra_short_sentiment(0, 0, 3.5)
    expected = 35.0  # 3.5 * 10
    assert abs(result - expected) < 1e-10, (
        f"只有昨日表现计算错误: expected={expected}, got={result}"
    )


# ============ Property 3: 亏钱效应计算正确性 ============


@given(
    st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    st.integers(min_value=0, max_value=500),
    st.integers(min_value=0, max_value=500)
)
@settings(max_examples=100, deadline=None)
def test_property_3_loss_effect_calculation_correctness(
    blown_limit_up_rate: float,
    limit_down_count: int,
    large_pullback_count: int
):
    """Feature: a-stock-sentiment-analysis, Property 3: 亏钱效应计算正确性
    
    For any 有效的炸板率、跌停数、大幅回撤家数，
    计算得到的亏钱效应应该等于炸板率乘以100加上跌停数与大幅回撤家数之和乘以2
    
    Validates: Requirements 1.3
    """
    # 计算亏钱效应
    result = SentimentCalculator.calculate_loss_effect(
        blown_limit_up_rate,
        limit_down_count,
        large_pullback_count
    )
    
    # 期望值：(炸板率 * 100) + (跌停数 + 大幅回撤家数) * 2
    expected = (blown_limit_up_rate * 100.0) + (limit_down_count + large_pullback_count) * 2.0
    
    # 验证计算结果正确（使用浮点数比较容差）
    assert abs(result - expected) < 1e-10, (
        f"亏钱效应计算错误: blown_limit_up_rate={blown_limit_up_rate}, "
        f"limit_down_count={limit_down_count}, "
        f"large_pullback_count={large_pullback_count}, "
        f"expected={expected}, got={result}"
    )
    
    # 验证返回值类型
    assert isinstance(result, float), (
        f"亏钱效应应该返回float类型，实际返回: {type(result)}"
    )
    
    # 验证结果非负
    assert result >= 0, (
        f"亏钱效应不应该为负数: blown_limit_up_rate={blown_limit_up_rate}, "
        f"limit_down_count={limit_down_count}, "
        f"large_pullback_count={large_pullback_count}, "
        f"result={result}"
    )


# ============ 边界情况测试 ============


def test_loss_effect_all_zero():
    """测试所有输入为0的情况"""
    result = SentimentCalculator.calculate_loss_effect(0.0, 0, 0)
    assert result == 0.0, "所有输入为0时，亏钱效应应该为0"


def test_loss_effect_typical_value():
    """测试典型的亏钱效应计算"""
    # 典型值：炸板率15.2%，8个跌停，45个大幅回撤
    result = SentimentCalculator.calculate_loss_effect(0.152, 8, 45)
    expected = (0.152 * 100.0) + (8 + 45) * 2.0
    assert abs(result - expected) < 1e-10, (
        f"典型值计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_only_blown_rate():
    """测试只有炸板率的情况"""
    result = SentimentCalculator.calculate_loss_effect(0.25, 0, 0)
    expected = 25.0  # 0.25 * 100
    assert abs(result - expected) < 1e-10, (
        f"只有炸板率计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_only_limit_down():
    """测试只有跌停数的情况"""
    result = SentimentCalculator.calculate_loss_effect(0.0, 10, 0)
    expected = 20.0  # 10 * 2
    assert abs(result - expected) < 1e-10, (
        f"只有跌停数计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_only_pullback():
    """测试只有大幅回撤的情况"""
    result = SentimentCalculator.calculate_loss_effect(0.0, 0, 30)
    expected = 60.0  # 30 * 2
    assert abs(result - expected) < 1e-10, (
        f"只有大幅回撤计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_high_blown_rate():
    """测试高炸板率的情况"""
    # 极端情况：炸板率80%
    result = SentimentCalculator.calculate_loss_effect(0.8, 5, 10)
    expected = (0.8 * 100.0) + (5 + 10) * 2.0
    assert abs(result - expected) < 1e-10, (
        f"高炸板率计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_high_counts():
    """测试高跌停数和回撤数的情况"""
    # 极端情况：跌停数和回撤数都很高
    result = SentimentCalculator.calculate_loss_effect(0.3, 50, 100)
    expected = (0.3 * 100.0) + (50 + 100) * 2.0
    assert abs(result - expected) < 1e-10, (
        f"高跌停数和回撤数计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_zero_blown_rate():
    """测试炸板率为0的情况"""
    result = SentimentCalculator.calculate_loss_effect(0.0, 5, 10)
    expected = (5 + 10) * 2.0
    assert abs(result - expected) < 1e-10, (
        f"炸板率为0计算错误: expected={expected}, got={result}"
    )


def test_loss_effect_small_blown_rate():
    """测试小炸板率的情况"""
    # 小炸板率：5%
    result = SentimentCalculator.calculate_loss_effect(0.05, 3, 8)
    expected = (0.05 * 100.0) + (3 + 8) * 2.0
    assert abs(result - expected) < 1e-10, (
        f"小炸板率计算错误: expected={expected}, got={result}"
    )
