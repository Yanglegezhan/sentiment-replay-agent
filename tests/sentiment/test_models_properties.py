"""属性测试：数据模型

测试数据模型的标准化数据结构属性。

Feature: a-stock-sentiment-analysis
Property 8: 标准化数据结构
Validates: Requirements 2.5
"""

from datetime import date, timedelta
from typing import Any, Dict

import pytest
from hypothesis import given, settings, strategies as st
from pydantic import ValidationError

from src.sentiment.models import (
    MarketDayData,
    DailySentiment,
    SentimentIndicators,
    CycleNode,
    NodeType,
    SentimentAnalysisResult,
    DataSourceConfig,
    AgentConfig,
    AnalysisResult,
)


# ============ 策略定义 ============


def valid_date_strategy():
    """生成有效的日期（2020-2025年）"""
    return st.dates(
        min_value=date(2020, 1, 1),
        max_value=date(2025, 12, 31)
    )


def valid_percentage_strategy():
    """生成有效的百分比（-20% 到 +20%）"""
    return st.floats(
        min_value=-20.0,
        max_value=20.0,
        allow_nan=False,
        allow_infinity=False
    )


def valid_count_strategy():
    """生成有效的计数（0-10000）"""
    return st.integers(min_value=0, max_value=10000)


def valid_rate_strategy():
    """生成有效的比率（0-1）"""
    return st.floats(
        min_value=0.0,
        max_value=1.0,
        allow_nan=False,
        allow_infinity=False
    )


def consecutive_limit_up_strategy():
    """生成有效的连板家数分布"""
    return st.dictionaries(
        keys=st.integers(min_value=1, max_value=20),
        values=st.integers(min_value=0, max_value=100),
        min_size=0,
        max_size=10
    )


def market_day_data_strategy():
    """生成有效的MarketDayData对象"""
    return st.builds(
        MarketDayData,
        trading_date=valid_date_strategy(),
        index_change=valid_percentage_strategy(),
        all_a_change=valid_percentage_strategy(),
        up_count=valid_count_strategy(),
        down_count=valid_count_strategy(),
        limit_up_count=st.integers(min_value=0, max_value=500),
        consecutive_limit_up=consecutive_limit_up_strategy(),
        max_consecutive=st.integers(min_value=0, max_value=20),
        max_consecutive_stocks=st.text(min_size=0, max_size=100),
        max_consecutive_concepts=st.text(min_size=0, max_size=100),
        yesterday_limit_up_performance=valid_percentage_strategy(),
        new_100day_high_count=st.integers(min_value=0, max_value=500),
        limit_down_count=st.integers(min_value=0, max_value=500),
        blown_limit_up_count=st.integers(min_value=0, max_value=500),
        blown_limit_up_rate=valid_rate_strategy(),
        large_pullback_count=st.integers(min_value=0, max_value=1000),
        yesterday_blown_performance=valid_percentage_strategy(),
    )


# ============ Property 8: 标准化数据结构 ============


@given(market_day_data_strategy())
@settings(max_examples=100, deadline=None)
def test_property_8_market_day_data_has_all_required_fields(data: MarketDayData):
    """Feature: a-stock-sentiment-analysis, Property 8: 标准化数据结构
    
    For any 成功创建的MarketDayData对象，应该包含所有必需字段且类型正确
    
    Validates: Requirements 2.5
    """
    # 验证所有必需字段存在
    assert hasattr(data, 'trading_date')
    assert hasattr(data, 'index_change')
    assert hasattr(data, 'all_a_change')
    assert hasattr(data, 'up_count')
    assert hasattr(data, 'down_count')
    assert hasattr(data, 'limit_up_count')
    assert hasattr(data, 'consecutive_limit_up')
    assert hasattr(data, 'max_consecutive')
    assert hasattr(data, 'max_consecutive_stocks')
    assert hasattr(data, 'max_consecutive_concepts')
    assert hasattr(data, 'yesterday_limit_up_performance')
    assert hasattr(data, 'new_100day_high_count')
    assert hasattr(data, 'limit_down_count')
    assert hasattr(data, 'blown_limit_up_count')
    assert hasattr(data, 'blown_limit_up_rate')
    assert hasattr(data, 'large_pullback_count')
    assert hasattr(data, 'yesterday_blown_performance')
    
    # 验证字段类型正确
    assert isinstance(data.trading_date, date)
    assert isinstance(data.index_change, float)
    assert isinstance(data.all_a_change, float)
    assert isinstance(data.up_count, int)
    assert isinstance(data.down_count, int)
    assert isinstance(data.limit_up_count, int)
    assert isinstance(data.consecutive_limit_up, dict)
    assert isinstance(data.max_consecutive, int)
    assert isinstance(data.max_consecutive_stocks, str)
    assert isinstance(data.max_consecutive_concepts, str)
    assert isinstance(data.yesterday_limit_up_performance, float)
    assert isinstance(data.new_100day_high_count, int)
    assert isinstance(data.limit_down_count, int)
    assert isinstance(data.blown_limit_up_count, int)
    assert isinstance(data.blown_limit_up_rate, float)
    assert isinstance(data.large_pullback_count, int)
    assert isinstance(data.yesterday_blown_performance, float)
    
    # 验证数值约束
    assert data.up_count >= 0
    assert data.down_count >= 0
    assert data.limit_up_count >= 0
    assert data.max_consecutive >= 0
    assert data.new_100day_high_count >= 0
    assert data.limit_down_count >= 0
    assert data.blown_limit_up_count >= 0
    assert 0 <= data.blown_limit_up_rate <= 1
    assert data.large_pullback_count >= 0


@given(
    st.lists(
        st.builds(
            DailySentiment,
            trading_date=valid_date_strategy(),
            market_coefficient=st.floats(min_value=0, max_value=500, allow_nan=False, allow_infinity=False),
            ultra_short_sentiment=st.floats(min_value=0, max_value=500, allow_nan=False, allow_infinity=False),
            loss_effect=st.floats(min_value=0, max_value=500, allow_nan=False, allow_infinity=False),
        ),
        min_size=1,
        max_size=20,
        unique_by=lambda x: x.trading_date  # 确保日期唯一
    )
)
@settings(max_examples=100, deadline=None)
def test_property_8_sentiment_indicators_has_all_required_fields(daily_sentiments_list):
    """Feature: a-stock-sentiment-analysis, Property 8: 标准化数据结构
    
    For any 成功创建的SentimentIndicators对象，应该包含所有必需字段且类型正确
    
    Validates: Requirements 2.5
    """
    # 按日期排序以满足验证要求
    sorted_sentiments = sorted(daily_sentiments_list, key=lambda x: x.trading_date)
    
    indicators = SentimentIndicators(daily_sentiments=sorted_sentiments)
    
    # 验证必需字段存在
    assert hasattr(indicators, 'daily_sentiments')
    
    # 验证字段类型正确
    assert isinstance(indicators.daily_sentiments, list)
    assert len(indicators.daily_sentiments) > 0
    
    # 验证列表中的每个元素都是DailySentiment类型
    for sentiment in indicators.daily_sentiments:
        assert isinstance(sentiment, DailySentiment)
        assert isinstance(sentiment.trading_date, date)
        assert isinstance(sentiment.market_coefficient, float)
        assert isinstance(sentiment.ultra_short_sentiment, float)
        assert isinstance(sentiment.loss_effect, float)


@given(
    trading_date=valid_date_strategy(),
    node_type=st.sampled_from(list(NodeType)),
    description=st.text(min_size=1, max_size=200),
    key_indicators=st.dictionaries(
        keys=st.text(min_size=1, max_size=50),
        values=st.floats(min_value=-1000, max_value=1000, allow_nan=False, allow_infinity=False),
        min_size=0,
        max_size=10
    ),
    confidence=st.sampled_from(["高", "中", "低"])
)
@settings(max_examples=100, deadline=None)
def test_property_8_cycle_node_has_all_required_fields(
    trading_date, node_type, description, key_indicators, confidence
):
    """Feature: a-stock-sentiment-analysis, Property 8: 标准化数据结构
    
    For any 成功创建的CycleNode对象，应该包含所有必需字段且类型正确
    
    Validates: Requirements 2.5
    """
    node = CycleNode(
        trading_date=trading_date,
        node_type=node_type,
        description=description,
        key_indicators=key_indicators,
        confidence=confidence
    )
    
    # 验证必需字段存在
    assert hasattr(node, 'trading_date')
    assert hasattr(node, 'node_type')
    assert hasattr(node, 'description')
    assert hasattr(node, 'key_indicators')
    assert hasattr(node, 'confidence')
    
    # 验证字段类型正确
    assert isinstance(node.trading_date, date)
    assert isinstance(node.node_type, NodeType)
    assert isinstance(node.description, str)
    assert isinstance(node.key_indicators, dict)
    assert isinstance(node.confidence, str)
    assert node.confidence in ["高", "中", "低"]


@given(
    provider=st.sampled_from(["kaipanla", "akshare", "tushare"]),
    timeout=st.integers(min_value=1, max_value=300),
    max_retries=st.integers(min_value=0, max_value=10)
)
@settings(max_examples=100, deadline=None)
def test_property_8_data_source_config_has_all_required_fields(
    provider, timeout, max_retries
):
    """Feature: a-stock-sentiment-analysis, Property 8: 标准化数据结构
    
    For any 成功创建的DataSourceConfig对象，应该包含所有必需字段且类型正确
    
    Validates: Requirements 2.5
    """
    config = DataSourceConfig(
        provider=provider,
        timeout=timeout,
        max_retries=max_retries
    )
    
    # 验证必需字段存在
    assert hasattr(config, 'provider')
    assert hasattr(config, 'api_key')
    assert hasattr(config, 'timeout')
    assert hasattr(config, 'max_retries')
    
    # 验证字段类型正确
    assert isinstance(config.provider, str)
    assert config.api_key is None or isinstance(config.api_key, str)
    assert isinstance(config.timeout, int)
    assert isinstance(config.max_retries, int)
    
    # 验证数值约束
    assert config.timeout > 0
    assert config.max_retries >= 0
    assert config.provider in ["kaipanla", "akshare", "tushare"]


# ============ 边界情况测试 ============


def test_market_day_data_rejects_negative_counts():
    """测试MarketDayData拒绝负数计数"""
    with pytest.raises(ValidationError):
        MarketDayData(
            trading_date=date(2024, 1, 15),
            index_change=1.25,
            all_a_change=1.18,
            up_count=-100,  # 负数，应该被拒绝
            down_count=1684,
            limit_up_count=52,
            consecutive_limit_up={},
            max_consecutive=5,
            yesterday_limit_up_performance=2.3,
            new_100day_high_count=28,
            limit_down_count=8,
            blown_limit_up_count=10,
            blown_limit_up_rate=0.152,
            large_pullback_count=45,
            yesterday_blown_performance=-1.2
        )


def test_market_day_data_rejects_invalid_blown_rate():
    """测试MarketDayData拒绝无效的炸板率"""
    with pytest.raises(ValidationError):
        MarketDayData(
            trading_date=date(2024, 1, 15),
            index_change=1.25,
            all_a_change=1.18,
            up_count=3316,
            down_count=1684,
            limit_up_count=52,
            consecutive_limit_up={},
            max_consecutive=5,
            yesterday_limit_up_performance=2.3,
            new_100day_high_count=28,
            limit_down_count=8,
            blown_limit_up_count=10,
            blown_limit_up_rate=1.5,  # 大于1，应该被拒绝
            large_pullback_count=45,
            yesterday_blown_performance=-1.2
        )


def test_sentiment_indicators_rejects_unsorted_data():
    """测试SentimentIndicators拒绝未排序的数据"""
    sentiments = [
        DailySentiment(
            trading_date=date(2024, 1, 16),
            market_coefficient=168.3,
            ultra_short_sentiment=98.1,
            loss_effect=35.2
        ),
        DailySentiment(
            trading_date=date(2024, 1, 15),  # 日期倒序，应该被拒绝
            market_coefficient=165.8,
            ultra_short_sentiment=95.2,
            loss_effect=38.5
        ),
    ]
    
    with pytest.raises(ValidationError):
        SentimentIndicators(daily_sentiments=sentiments)


def test_cycle_node_rejects_invalid_confidence():
    """测试CycleNode拒绝无效的置信度"""
    with pytest.raises(ValidationError):
        CycleNode(
            trading_date=date(2024, 1, 15),
            node_type=NodeType.ICE_POINT,
            description="测试节点",
            key_indicators={},
            confidence="极高"  # 无效值，应该被拒绝
        )


def test_data_source_config_rejects_invalid_provider():
    """测试DataSourceConfig拒绝无效的数据源提供商"""
    with pytest.raises(ValidationError):
        DataSourceConfig(
            provider="invalid_provider",  # 无效值，应该被拒绝
            timeout=30,
            max_retries=3
        )


def test_data_source_config_rejects_zero_timeout():
    """测试DataSourceConfig拒绝零超时时间"""
    with pytest.raises(ValidationError):
        DataSourceConfig(
            provider="kaipanla",
            timeout=0,  # 零值，应该被拒绝
            max_retries=3
        )
