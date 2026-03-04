"""图表生成器使用示例

演示如何使用SentimentChartGenerator生成三线趋势图。

Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
"""

import sys
from pathlib import Path
from datetime import date, timedelta

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.sentiment.chart_generator import SentimentChartGenerator
from src.sentiment.models import (
    SentimentIndicators,
    DailySentiment,
    CycleNode,
    NodeType
)


def create_sample_data():
    """创建示例数据"""
    # 创建15个交易日的情绪指标数据
    base_date = date(2024, 1, 10)
    daily_sentiments = []
    
    for i in range(15):
        trading_date = base_date + timedelta(days=i)
        # 模拟市场从冰点到共振高潮的过程
        daily_sentiments.append(
            DailySentiment(
                trading_date=trading_date,
                market_coefficient=140.0 + i * 3.5,  # 逐步上涨
                ultra_short_sentiment=75.0 + i * 3.2,  # 逐步上涨
                loss_effect=85.0 - i * 3.0  # 逐步下降
            )
        )
    
    indicators = SentimentIndicators(daily_sentiments=daily_sentiments)
    
    # 创建周期节点
    cycle_nodes = [
        CycleNode(
            trading_date=date(2024, 1, 10),
            node_type=NodeType.ICE_POINT,
            description="亏钱效应达到85.0，显著高于大盘系数（140.0）和超短情绪（75.0），三线同时处于低位，市场恐慌情绪浓厚",
            key_indicators={
                "market_coefficient": 140.0,
                "ultra_short_sentiment": 75.0,
                "loss_effect": 85.0
            },
            confidence="高"
        ),
        CycleNode(
            trading_date=date(2024, 1, 11),
            node_type=NodeType.RECOVERY,
            description="大盘系数率先反弹至143.5，超短情绪跟随至78.2，亏钱效应回落至82.0，大盘领先修复",
            key_indicators={
                "market_coefficient": 143.5,
                "ultra_short_sentiment": 78.2,
                "loss_effect": 82.0
            },
            confidence="高"
        ),
        CycleNode(
            trading_date=date(2024, 1, 18),
            node_type=NodeType.DIVERGENCE_AFTER_RECOVERY,
            description="大盘系数与超短情绪开始分化，大盘系数168.0，超短情绪100.6，出现第二买点特征",
            key_indicators={
                "market_coefficient": 168.0,
                "ultra_short_sentiment": 100.6,
                "loss_effect": 64.0
            },
            confidence="中"
        ),
        CycleNode(
            trading_date=date(2024, 1, 24),
            node_type=NodeType.RESONANCE_HIGH,
            description="大盘系数与超短情绪同步上涨，进入共振高潮阶段",
            key_indicators={
                "market_coefficient": 189.0,
                "ultra_short_sentiment": 119.8,
                "loss_effect": 43.0
            },
            confidence="高"
        )
    ]
    
    return indicators, cycle_nodes


def example_1_basic_chart():
    """示例1：生成基本图表"""
    print("=" * 60)
    print("示例1：生成基本图表")
    print("=" * 60)
    
    # 创建示例数据
    indicators, cycle_nodes = create_sample_data()
    
    # 创建图表生成器
    generator = SentimentChartGenerator()
    
    # 生成图表
    output_path = "output/sentiment/charts/example_basic_chart.png"
    result_path = generator.generate_chart(
        indicators=indicators,
        cycle_nodes=cycle_nodes,
        output_path=output_path,
        title="A股情绪分析 - 三线趋势图（示例）"
    )
    
    print(f"✓ 图表已生成: {result_path}")
    print(f"✓ 包含 {len(indicators.daily_sentiments)} 个交易日的数据")
    print(f"✓ 标注了 {len(cycle_nodes)} 个周期节点")
    print()


def example_2_chart_without_nodes():
    """示例2：生成不带节点标注的图表"""
    print("=" * 60)
    print("示例2：生成不带节点标注的图表")
    print("=" * 60)
    
    # 创建示例数据（只要指标，不要节点）
    indicators, _ = create_sample_data()
    
    # 创建图表生成器
    generator = SentimentChartGenerator()
    
    # 生成图表（不传入节点）
    output_path = "output/sentiment/charts/example_no_nodes_chart.png"
    result_path = generator.generate_chart(
        indicators=indicators,
        cycle_nodes=[],  # 空节点列表
        output_path=output_path,
        title="A股情绪分析 - 三线趋势图（无节点标注）"
    )
    
    print(f"✓ 图表已生成: {result_path}")
    print(f"✓ 仅显示三线趋势，不包含节点标注")
    print()


def example_3_chart_with_details():
    """示例3：生成带详细统计信息的图表"""
    print("=" * 60)
    print("示例3：生成带详细统计信息的图表")
    print("=" * 60)
    
    # 创建示例数据
    indicators, cycle_nodes = create_sample_data()
    
    # 创建图表生成器
    generator = SentimentChartGenerator()
    
    # 生成带详细信息的图表
    output_path = "output/sentiment/charts/example_detailed_chart.png"
    result_path = generator.generate_chart_with_details(
        indicators=indicators,
        cycle_nodes=cycle_nodes,
        output_path=output_path,
        title="A股情绪分析 - 三线趋势图（详细版）",
        show_statistics=True
    )
    
    print(f"✓ 图表已生成: {result_path}")
    print(f"✓ 包含统计信息面板和节点信息面板")
    
    # 显示最新指标
    latest = indicators.get_latest()
    changes = indicators.calculate_change_pct()
    print(f"\n最新指标 ({latest.trading_date}):")
    print(f"  大盘系数: {latest.market_coefficient:.2f} ({changes['market_coefficient_change']:+.2f}%)")
    print(f"  超短情绪: {latest.ultra_short_sentiment:.2f} ({changes['ultra_short_sentiment_change']:+.2f}%)")
    print(f"  亏钱效应: {latest.loss_effect:.2f} ({changes['loss_effect_change']:+.2f}%)")
    print()


def example_4_custom_size_and_dpi():
    """示例4：自定义图表尺寸和分辨率"""
    print("=" * 60)
    print("示例4：自定义图表尺寸和分辨率")
    print("=" * 60)
    
    # 创建示例数据
    indicators, cycle_nodes = create_sample_data()
    
    # 创建图表生成器（自定义尺寸和DPI）
    generator = SentimentChartGenerator(
        figsize=(20, 12),  # 更大的图表
        dpi=150  # 更高的分辨率
    )
    
    # 生成图表
    output_path = "output/sentiment/charts/example_high_res_chart.png"
    result_path = generator.generate_chart(
        indicators=indicators,
        cycle_nodes=cycle_nodes,
        output_path=output_path,
        title="A股情绪分析 - 三线趋势图（高分辨率）"
    )
    
    print(f"✓ 图表已生成: {result_path}")
    print(f"✓ 图表尺寸: 20x12 英寸")
    print(f"✓ 分辨率: 150 DPI")
    print()


def example_5_all_node_types():
    """示例5：展示所有节点类型"""
    print("=" * 60)
    print("示例5：展示所有节点类型")
    print("=" * 60)
    
    # 创建示例数据
    indicators, _ = create_sample_data()
    
    # 创建包含所有节点类型的列表
    all_node_types = [
        (NodeType.ICE_POINT, "冰冰点"),
        (NodeType.RECOVERY, "冰冰点次日修复"),
        (NodeType.DIVERGENCE_AFTER_RECOVERY, "修复后分歧"),
        (NodeType.RESONANCE_HIGH, "共振高潮"),
        (NodeType.RETREAT, "退潮阶段"),
        (NodeType.ICE_POINT_NEW, "冰点"),
        (NodeType.TOP_DIVERGENCE, "顶背离"),
        (NodeType.BOTTOM_DIVERGENCE, "底背离"),
        (NodeType.THREE_LINE_COUPLING, "三线耦合")
    ]
    
    cycle_nodes = []
    base_date = date(2024, 1, 10)
    
    for i, (node_type, description) in enumerate(all_node_types):
        if i < 15:  # 只使用前15天的数据
            cycle_nodes.append(
                CycleNode(
                    trading_date=base_date + timedelta(days=i),
                    node_type=node_type,
                    description=f"示例节点: {description}",
                    key_indicators={},
                    confidence="高" if i % 2 == 0 else "中"
                )
            )
    
    # 创建图表生成器
    generator = SentimentChartGenerator()
    
    # 生成图表
    output_path = "output/sentiment/charts/example_all_node_types.png"
    result_path = generator.generate_chart(
        indicators=indicators,
        cycle_nodes=cycle_nodes,
        output_path=output_path,
        title="A股情绪分析 - 所有节点类型展示"
    )
    
    print(f"✓ 图表已生成: {result_path}")
    print(f"✓ 展示了 {len(cycle_nodes)} 种不同的节点类型")
    print("\n节点类型列表:")
    for node in cycle_nodes:
        print(f"  - {node.trading_date}: {node.node_type.value} (置信度: {node.confidence})")
    print()


def main():
    """运行所有示例"""
    print("\n" + "=" * 60)
    print("图表生成器使用示例")
    print("=" * 60 + "\n")
    
    # 确保输出目录存在
    Path("output/sentiment/charts").mkdir(parents=True, exist_ok=True)
    
    # 运行所有示例
    example_1_basic_chart()
    example_2_chart_without_nodes()
    example_3_chart_with_details()
    example_4_custom_size_and_dpi()
    example_5_all_node_types()
    
    print("=" * 60)
    print("所有示例运行完成！")
    print("=" * 60)
    print("\n生成的图表保存在: output/sentiment/charts/")
    print("请查看生成的PNG文件以查看效果。\n")


if __name__ == "__main__":
    main()
