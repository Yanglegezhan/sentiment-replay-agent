"""图表生成模块测试

测试SentimentChartGenerator类的图表生成功能。

Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
"""

import os
from datetime import date, timedelta
from pathlib import Path

import pytest

from src.sentiment.chart_generator import SentimentChartGenerator
from src.sentiment.models import (
    SentimentIndicators,
    DailySentiment,
    CycleNode,
    NodeType
)


@pytest.fixture
def sample_indicators():
    """创建示例情绪指标数据"""
    base_date = date(2024, 1, 10)
    daily_sentiments = []
    
    for i in range(15):
        trading_date = base_date + timedelta(days=i)
        # 模拟三线数据：大盘系数和超短情绪上涨，亏钱效应下降
        daily_sentiments.append(
            DailySentiment(
                trading_date=trading_date,
                market_coefficient=140.0 + i * 3.5,
                ultra_short_sentiment=75.0 + i * 3.2,
                loss_effect=85.0 - i * 3.0
            )
        )
    
    return SentimentIndicators(daily_sentiments=daily_sentiments)


@pytest.fixture
def sample_cycle_nodes():
    """创建示例周期节点"""
    return [
        CycleNode(
            trading_date=date(2024, 1, 10),
            node_type=NodeType.ICE_POINT,
            description="亏钱效应达到85.0，市场恐慌",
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
            description="大盘系数率先反弹",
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
            description="大盘系数与超短情绪开始分化",
            key_indicators={
                "market_coefficient": 168.0,
                "ultra_short_sentiment": 100.6,
                "loss_effect": 64.0
            },
            confidence="中"
        )
    ]


@pytest.fixture
def output_dir(tmp_path):
    """创建临时输出目录"""
    output_path = tmp_path / "charts"
    output_path.mkdir(exist_ok=True)
    return output_path


class TestSentimentChartGenerator:
    """测试SentimentChartGenerator类"""
    
    def test_init(self):
        """测试初始化"""
        generator = SentimentChartGenerator()
        assert generator.figsize == (16, 10)
        assert generator.dpi == 100
        
        # 测试自定义参数
        generator = SentimentChartGenerator(figsize=(12, 8), dpi=150)
        assert generator.figsize == (12, 8)
        assert generator.dpi == 150
    
    def test_generate_chart_basic(
        self, 
        sample_indicators, 
        sample_cycle_nodes, 
        output_dir
    ):
        """测试基本图表生成功能"""
        generator = SentimentChartGenerator()
        output_path = str(output_dir / "test_chart.png")
        
        result_path = generator.generate_chart(
            indicators=sample_indicators,
            cycle_nodes=sample_cycle_nodes,
            output_path=output_path
        )
        
        # 验证文件已生成
        assert os.path.exists(result_path)
        assert result_path == output_path
        
        # 验证文件大小合理（应该大于10KB）
        file_size = os.path.getsize(result_path)
        assert file_size > 10000
    
    def test_generate_chart_without_nodes(
        self, 
        sample_indicators, 
        output_dir
    ):
        """测试不带周期节点的图表生成"""
        generator = SentimentChartGenerator()
        output_path = str(output_dir / "test_chart_no_nodes.png")
        
        result_path = generator.generate_chart(
            indicators=sample_indicators,
            cycle_nodes=[],  # 空节点列表
            output_path=output_path
        )
        
        # 验证文件已生成
        assert os.path.exists(result_path)
    
    def test_generate_chart_custom_title(
        self, 
        sample_indicators, 
        sample_cycle_nodes, 
        output_dir
    ):
        """测试自定义标题"""
        generator = SentimentChartGenerator()
        output_path = str(output_dir / "test_chart_custom_title.png")
        custom_title = "测试标题 - 情绪分析"
        
        result_path = generator.generate_chart(
            indicators=sample_indicators,
            cycle_nodes=sample_cycle_nodes,
            output_path=output_path,
            title=custom_title
        )
        
        # 验证文件已生成
        assert os.path.exists(result_path)
    
    def test_generate_chart_creates_directory(
        self, 
        sample_indicators, 
        sample_cycle_nodes, 
        tmp_path
    ):
        """测试自动创建输出目录"""
        generator = SentimentChartGenerator()
        # 使用不存在的子目录
        output_path = str(tmp_path / "new_dir" / "subdir" / "test_chart.png")
        
        result_path = generator.generate_chart(
            indicators=sample_indicators,
            cycle_nodes=sample_cycle_nodes,
            output_path=output_path
        )
        
        # 验证目录和文件都已创建
        assert os.path.exists(result_path)
        assert os.path.exists(os.path.dirname(result_path))
    
    def test_generate_chart_with_details(
        self, 
        sample_indicators, 
        sample_cycle_nodes, 
        output_dir
    ):
        """测试带详细信息的图表生成"""
        generator = SentimentChartGenerator()
        output_path = str(output_dir / "test_chart_with_details.png")
        
        result_path = generator.generate_chart_with_details(
            indicators=sample_indicators,
            cycle_nodes=sample_cycle_nodes,
            output_path=output_path,
            show_statistics=True
        )
        
        # 验证文件已生成
        assert os.path.exists(result_path)
        
        # 带详细信息的图表应该更大
        file_size = os.path.getsize(result_path)
        assert file_size > 15000
    
    def test_generate_chart_with_all_node_types(
        self, 
        sample_indicators, 
        output_dir
    ):
        """测试所有节点类型的标注"""
        # 创建包含所有节点类型的列表
        all_node_types = [
            NodeType.ICE_POINT,
            NodeType.RECOVERY,
            NodeType.DIVERGENCE_AFTER_RECOVERY,
            NodeType.RESONANCE_HIGH,
            NodeType.RETREAT,
            NodeType.ICE_POINT_NEW,
            NodeType.TOP_DIVERGENCE,
            NodeType.BOTTOM_DIVERGENCE,
            NodeType.THREE_LINE_COUPLING
        ]
        
        cycle_nodes = []
        base_date = date(2024, 1, 10)
        
        for i, node_type in enumerate(all_node_types):
            if i < 15:  # 只使用前15天的数据
                cycle_nodes.append(
                    CycleNode(
                        trading_date=base_date + timedelta(days=i),
                        node_type=node_type,
                        description=f"测试节点: {node_type.value}",
                        key_indicators={},
                        confidence="高" if i % 2 == 0 else "中"
                    )
                )
        
        generator = SentimentChartGenerator()
        output_path = str(output_dir / "test_chart_all_nodes.png")
        
        result_path = generator.generate_chart(
            indicators=sample_indicators,
            cycle_nodes=cycle_nodes,
            output_path=output_path
        )
        
        # 验证文件已生成
        assert os.path.exists(result_path)
    
    def test_chart_with_single_day_data(self, output_dir):
        """测试单日数据的图表生成"""
        single_day_indicators = SentimentIndicators(
            daily_sentiments=[
                DailySentiment(
                    trading_date=date(2024, 1, 15),
                    market_coefficient=165.8,
                    ultra_short_sentiment=95.2,
                    loss_effect=38.5
                )
            ]
        )
        
        generator = SentimentChartGenerator()
        output_path = str(output_dir / "test_chart_single_day.png")
        
        result_path = generator.generate_chart(
            indicators=single_day_indicators,
            cycle_nodes=[],
            output_path=output_path
        )
        
        # 验证文件已生成
        assert os.path.exists(result_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
