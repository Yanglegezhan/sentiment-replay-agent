"""LLM分析器测试

测试LLM分析器的核心功能，包括提示词构建、响应解析和错误处理。

Requirements: 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 6.8, 8.4
"""

import json
from datetime import date
from unittest.mock import Mock, patch

import pytest

from src.sentiment.llm_analyzer import SentimentLLMAnalyzer
from src.sentiment.models import (
    CycleNode,
    DailySentiment,
    MarketDayData,
    NodeType,
    SentimentAnalysisResult,
    SentimentIndicators,
)
from src.sentiment.prompt_engine import PromptEngine


@pytest.fixture
def sample_indicators():
    """创建示例情绪指标数据"""
    return SentimentIndicators(
        daily_sentiments=[
            DailySentiment(
                trading_date=date(2024, 1, 10),
                market_coefficient=142.3,
                ultra_short_sentiment=78.5,
                loss_effect=85.2
            ),
            DailySentiment(
                trading_date=date(2024, 1, 11),
                market_coefficient=155.8,
                ultra_short_sentiment=82.1,
                loss_effect=72.3
            ),
        ]
    )


@pytest.fixture
def sample_market_data():
    """创建示例市场数据"""
    return [
        MarketDayData(
            trading_date=date(2024, 1, 10),
            index_change=1.25,
            all_a_change=1.18,
            up_count=3316,
            down_count=1684,
            limit_up_count=52,
            consecutive_limit_up={2: 15, 3: 8, 4: 3, 5: 1},
            max_consecutive=5,
            max_consecutive_stocks="股票A/股票B",
            max_consecutive_concepts="概念A/概念B",
            yesterday_limit_up_performance=2.3,
            new_100day_high_count=28,
            limit_down_count=8,
            blown_limit_up_count=10,
            blown_limit_up_rate=0.152,
            large_pullback_count=45,
            yesterday_blown_performance=-1.2
        ),
        MarketDayData(
            trading_date=date(2024, 1, 11),
            index_change=0.85,
            all_a_change=0.92,
            up_count=2850,
            down_count=2150,
            limit_up_count=38,
            consecutive_limit_up={2: 10, 3: 5, 4: 2},
            max_consecutive=4,
            max_consecutive_stocks="股票C",
            max_consecutive_concepts="概念C",
            yesterday_limit_up_performance=1.8,
            new_100day_high_count=15,
            limit_down_count=12,
            blown_limit_up_count=8,
            blown_limit_up_rate=0.174,
            large_pullback_count=52,
            yesterday_blown_performance=-2.1
        ),
    ]


@pytest.fixture
def mock_llm_client():
    """创建模拟的LLM客户端"""
    return Mock()


@pytest.fixture
def prompt_engine():
    """创建提示词引擎"""
    return PromptEngine(template_dir="prompts/sentiment/")


@pytest.fixture
def analyzer(mock_llm_client, prompt_engine):
    """创建LLM分析器"""
    return SentimentLLMAnalyzer(
        llm_client=mock_llm_client,
        prompt_engine=prompt_engine
    )


class TestSentimentLLMAnalyzer:
    """LLM分析器测试"""
    
    def test_build_prompt_contains_required_elements(
        self, analyzer, sample_indicators, sample_market_data
    ):
        """测试提示词包含所有必需元素
        
        Validates: Requirements 6.1, 6.2, 6.3, 6.6
        """
        prompt = analyzer.build_prompt(sample_indicators, sample_market_data)
        
        # 验证包含周期方法论关键词
        assert "冰冰点" in prompt or "冰点" in prompt
        assert "共振" in prompt
        assert "背离" in prompt
        
        # 验证包含数据表格
        assert "大盘系数" in prompt
        assert "超短情绪" in prompt
        assert "亏钱效应" in prompt
        
        # 验证包含日期
        assert "2024-01-10" in prompt
        assert "2024-01-11" in prompt
    
    def test_parse_response_success(self, analyzer):
        """测试成功解析LLM响应
        
        Validates: Requirements 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
        """
        response = json.dumps({
            "cycle_nodes": [
                {
                    "trading_date": "2024-01-10",
                    "node_type": "冰冰点",
                    "description": "市场恐慌情绪浓厚",
                    "key_indicators": {
                        "market_coefficient": 142.3,
                        "ultra_short_sentiment": 78.5,
                        "loss_effect": 85.2
                    },
                    "confidence": "高"
                }
            ],
            "current_stage": "共振高潮前期",
            "stage_position": "周期演绎顺序第4阶段",
            "money_making_score": 85,
            "divergence_analysis": "当前大盘系数与超短情绪保持同步上涨",
            "detail_analysis": "最高板为6连板，连板梯队完整",
            "strategy_suggestion": "建议重仓参与，重点关注连板股和新高股",
            "position_advice": "重仓",
            "risk_warning": "共振高潮后可能快速进入退潮阶段",
            "next_node_prediction": "如果大盘系数与超短情绪继续同步上涨，将进入共振高潮阶段"
        }, ensure_ascii=False)
        
        result = analyzer.parse_response(response)
        
        assert isinstance(result, SentimentAnalysisResult)
        assert result.current_stage == "共振高潮前期"
        assert result.money_making_score == 85
        assert result.position_advice == "重仓"
        assert len(result.cycle_nodes) == 1
        assert result.cycle_nodes[0].node_type == NodeType.ICE_POINT
    
    def test_parse_response_with_markdown_code_block(self, analyzer):
        """测试解析带markdown代码块的响应
        
        Validates: Requirements 6.8
        """
        response = """```json
{
    "cycle_nodes": [],
    "current_stage": "修复阶段",
    "stage_position": "周期演绎顺序第2阶段",
    "money_making_score": 60,
    "divergence_analysis": "大盘领先情绪修复",
    "detail_analysis": "涨停数回升",
    "strategy_suggestion": "轻仓试探",
    "position_advice": "轻仓",
    "risk_warning": "修复可能不持续",
    "next_node_prediction": "可能出现分歧"
}
```"""
        
        result = analyzer.parse_response(response)
        
        assert isinstance(result, SentimentAnalysisResult)
        assert result.current_stage == "修复阶段"
        assert result.money_making_score == 60
    
    def test_parse_response_missing_required_field(self, analyzer):
        """测试响应缺少必需字段
        
        Validates: Requirements 8.2
        """
        response = json.dumps({
            "current_stage": "共振高潮前期",
            # 缺少其他必需字段
        }, ensure_ascii=False)
        
        with pytest.raises(ValueError) as exc_info:
            analyzer.parse_response(response)
        
        assert "缺少必需字段" in str(exc_info.value)
    
    def test_parse_response_invalid_json(self, analyzer):
        """测试无效的JSON响应
        
        Validates: Requirements 8.2
        """
        response = "这不是有效的JSON"
        
        with pytest.raises(ValueError) as exc_info:
            analyzer.parse_response(response)
        
        assert "不是有效的JSON格式" in str(exc_info.value)
    
    def test_parse_cycle_node_fuzzy_match(self, analyzer):
        """测试周期节点类型的模糊匹配"""
        node_data = {
            "trading_date": "2024-01-10",
            "node_type": "这是一个冰冰点",  # 包含关键词"冰冰点"
            "description": "测试",
            "confidence": "高"
        }
        
        node = analyzer._parse_cycle_node(node_data)
        
        assert node.node_type == NodeType.ICE_POINT
    
    def test_analyze_sentiment_with_retry(
        self, analyzer, mock_llm_client, sample_indicators, sample_market_data
    ):
        """测试LLM调用失败后重试
        
        Validates: Requirements 8.4
        """
        # 模拟前两次失败，第三次成功
        mock_response = Mock()
        mock_response.content = json.dumps({
            "cycle_nodes": [],
            "current_stage": "测试阶段",
            "stage_position": "测试位置",
            "money_making_score": 50,
            "divergence_analysis": "测试",
            "detail_analysis": "测试",
            "strategy_suggestion": "测试",
            "position_advice": "半仓",
            "risk_warning": "测试",
            "next_node_prediction": "测试"
        }, ensure_ascii=False)
        
        mock_llm_client.chat.side_effect = [
            Exception("第一次失败"),
            Exception("第二次失败"),
            mock_response
        ]
        
        result = analyzer.analyze_sentiment(sample_indicators, sample_market_data)
        
        assert isinstance(result, SentimentAnalysisResult)
        assert result.current_stage == "测试阶段"
        assert mock_llm_client.chat.call_count == 3
    
    def test_analyze_sentiment_all_retries_failed(
        self, analyzer, mock_llm_client, sample_indicators, sample_market_data
    ):
        """测试所有重试都失败
        
        Validates: Requirements 8.4
        """
        mock_llm_client.chat.side_effect = Exception("持续失败")
        
        with pytest.raises(RuntimeError) as exc_info:
            analyzer.analyze_sentiment(sample_indicators, sample_market_data)
        
        assert "已重试3次" in str(exc_info.value)
        assert mock_llm_client.chat.call_count == 3
    
    def test_analyze_sentiment_empty_data(self, analyzer, mock_llm_client):
        """测试空数据验证
        
        Validates: Requirements 8.2
        """
        # Pydantic会在创建时就验证，所以我们测试空市场数据
        indicators = SentimentIndicators(
            daily_sentiments=[
                DailySentiment(
                    trading_date=date(2024, 1, 10),
                    market_coefficient=142.3,
                    ultra_short_sentiment=78.5,
                    loss_effect=85.2
                )
            ]
        )
        empty_market_data = []
        
        with pytest.raises(ValueError) as exc_info:
            analyzer.analyze_sentiment(indicators, empty_market_data)
        
        assert "不能为空" in str(exc_info.value)
    
    def test_analyze_sentiment_data_length_mismatch(
        self, analyzer, mock_llm_client, sample_indicators
    ):
        """测试数据长度不匹配
        
        Validates: Requirements 8.2
        """
        # 只有一条市场数据，但有两条情绪指标
        market_data = [
            MarketDayData(
                trading_date=date(2024, 1, 10),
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
                blown_limit_up_rate=0.152,
                large_pullback_count=45,
                yesterday_blown_performance=-1.2
            )
        ]
        
        with pytest.raises(ValueError) as exc_info:
            analyzer.analyze_sentiment(sample_indicators, market_data)
        
        assert "数量不匹配" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
