"""LLM分析器使用示例

演示如何使用SentimentLLMAnalyzer进行市场情绪分析。

Requirements: 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
"""

import sys
from datetime import date
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.sentiment.llm_analyzer import SentimentLLMAnalyzer
from src.sentiment.models import DailySentiment, MarketDayData, SentimentIndicators
from src.sentiment.prompt_engine import PromptEngine
from src.llm.client import create_client


def example_1_basic_usage():
    """示例1：基本使用"""
    print("=" * 60)
    print("示例1：基本使用")
    print("=" * 60)
    
    # 1. 准备数据
    indicators = SentimentIndicators(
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
    
    market_data = [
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
    
    # 2. 创建LLM客户端（需要配置API密钥）
    # 注意：这里需要真实的API密钥才能运行
    try:
        llm_client = create_client(
            api_key="your-api-key-here",  # 替换为真实的API密钥
            model="glm-4",
            provider="zhipu"
        )
        
        # 3. 创建提示词引擎
        prompt_engine = PromptEngine(template_dir="prompts/sentiment/")
        
        # 4. 创建LLM分析器
        analyzer = SentimentLLMAnalyzer(
            llm_client=llm_client,
            prompt_engine=prompt_engine
        )
        
        # 5. 执行分析
        print("\n正在调用LLM进行情绪分析...")
        result = analyzer.analyze_sentiment(indicators, market_data)
        
        # 6. 输出结果
        print("\n分析结果：")
        print(f"当前阶段: {result.current_stage}")
        print(f"阶段位置: {result.stage_position}")
        print(f"赚钱效应评分: {result.money_making_score}/100")
        print(f"仓位建议: {result.position_advice}")
        print(f"\n识别的周期节点数量: {len(result.cycle_nodes)}")
        for node in result.cycle_nodes:
            print(f"  - {node.trading_date}: {node.node_type.value} (置信度: {node.confidence})")
        
    except Exception as e:
        print(f"\n注意：此示例需要真实的API密钥才能运行")
        print(f"错误信息: {str(e)}")


def example_2_build_prompt_only():
    """示例2：仅构建提示词（不调用LLM）"""
    print("\n" + "=" * 60)
    print("示例2：仅构建提示词")
    print("=" * 60)
    
    # 准备数据
    indicators = SentimentIndicators(
        daily_sentiments=[
            DailySentiment(
                trading_date=date(2024, 1, 10),
                market_coefficient=142.3,
                ultra_short_sentiment=78.5,
                loss_effect=85.2
            ),
        ]
    )
    
    market_data = [
        MarketDayData(
            trading_date=date(2024, 1, 10),
            index_change=1.25,
            all_a_change=1.18,
            up_count=3316,
            down_count=1684,
            limit_up_count=52,
            consecutive_limit_up={2: 15, 3: 8},
            max_consecutive=2,
            yesterday_limit_up_performance=2.3,
            new_100day_high_count=28,
            limit_down_count=8,
            blown_limit_up_count=10,
            blown_limit_up_rate=0.152,
            large_pullback_count=45,
            yesterday_blown_performance=-1.2
        ),
    ]
    
    # 创建提示词引擎
    prompt_engine = PromptEngine(template_dir="prompts/sentiment/")
    
    # 创建分析器（使用None作为LLM客户端，因为我们不会调用它）
    analyzer = SentimentLLMAnalyzer(
        llm_client=None,  # type: ignore
        prompt_engine=prompt_engine
    )
    
    # 构建提示词
    prompt = analyzer.build_prompt(indicators, market_data)
    
    # 输出提示词（截取前500字符）
    print("\n构建的提示词（前500字符）：")
    print(prompt[:500])
    print("...")
    print(f"\n提示词总长度: {len(prompt)} 字符")


def example_3_parse_response():
    """示例3：解析LLM响应"""
    print("\n" + "=" * 60)
    print("示例3：解析LLM响应")
    print("=" * 60)
    
    # 模拟LLM响应
    mock_response = """```json
{
    "cycle_nodes": [
        {
            "trading_date": "2024-01-10",
            "node_type": "冰冰点",
            "description": "亏钱效应达到85.2，市场恐慌情绪浓厚",
            "key_indicators": {
                "market_coefficient": 142.3,
                "ultra_short_sentiment": 78.5,
                "loss_effect": 85.2
            },
            "confidence": "高"
        }
    ],
    "current_stage": "冰冰点修复阶段",
    "stage_position": "周期演绎顺序第1-2阶段",
    "money_making_score": 35,
    "divergence_analysis": "当前处于冰冰点后的修复阶段，大盘系数开始回升",
    "detail_analysis": "涨停数52家，连板梯队完整，但炸板率较高达15.2%",
    "strategy_suggestion": "轻仓试探，关注修复持续性",
    "position_advice": "轻仓",
    "risk_warning": "修复可能不持续，需警惕二次探底",
    "next_node_prediction": "如果修复持续，可能出现修复后分歧节点"
}
```"""
    
    # 创建分析器
    analyzer = SentimentLLMAnalyzer(
        llm_client=None,  # type: ignore
        prompt_engine=PromptEngine()
    )
    
    # 解析响应
    result = analyzer.parse_response(mock_response)
    
    # 输出解析结果
    print("\n解析结果：")
    print(f"当前阶段: {result.current_stage}")
    print(f"赚钱效应评分: {result.money_making_score}/100")
    print(f"仓位建议: {result.position_advice}")
    print(f"\n周期节点:")
    for node in result.cycle_nodes:
        print(f"  日期: {node.trading_date}")
        print(f"  类型: {node.node_type.value}")
        print(f"  描述: {node.description}")
        print(f"  置信度: {node.confidence}")
    print(f"\n背离分析: {result.divergence_analysis}")
    print(f"策略建议: {result.strategy_suggestion}")
    print(f"风险提示: {result.risk_warning}")


def example_4_error_handling():
    """示例4：错误处理"""
    print("\n" + "=" * 60)
    print("示例4：错误处理")
    print("=" * 60)
    
    analyzer = SentimentLLMAnalyzer(
        llm_client=None,  # type: ignore
        prompt_engine=PromptEngine()
    )
    
    # 测试1：无效的JSON
    print("\n测试1：解析无效的JSON")
    try:
        analyzer.parse_response("这不是JSON")
    except ValueError as e:
        print(f"✓ 捕获到预期的错误: {str(e)[:50]}...")
    
    # 测试2：缺少必需字段
    print("\n测试2：解析缺少必需字段的响应")
    try:
        analyzer.parse_response('{"current_stage": "测试"}')
    except ValueError as e:
        print(f"✓ 捕获到预期的错误: {str(e)[:50]}...")
    
    # 测试3：无效的节点类型
    print("\n测试3：解析无效的节点类型")
    try:
        invalid_response = """{
            "cycle_nodes": [{
                "trading_date": "2024-01-10",
                "node_type": "无效的节点类型",
                "description": "测试",
                "confidence": "高"
            }],
            "current_stage": "测试",
            "stage_position": "测试",
            "money_making_score": 50,
            "divergence_analysis": "测试",
            "detail_analysis": "测试",
            "strategy_suggestion": "测试",
            "position_advice": "半仓",
            "risk_warning": "测试",
            "next_node_prediction": "测试"
        }"""
        analyzer.parse_response(invalid_response)
    except ValueError as e:
        print(f"✓ 捕获到预期的错误: {str(e)[:50]}...")


if __name__ == "__main__":
    # 运行所有示例
    example_1_basic_usage()
    example_2_build_prompt_only()
    example_3_parse_response()
    example_4_error_handling()
    
    print("\n" + "=" * 60)
    print("所有示例运行完成！")
    print("=" * 60)
