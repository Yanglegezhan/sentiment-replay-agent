"""PDF导出测试：验证PDF报告生成功能

测试PDF格式报告的生成和中文字体支持。
"""

import os
import tempfile
from datetime import date
from pathlib import Path

import pytest

from src.sentiment.report_exporter import SentimentReportExporter
from src.sentiment.models import (
    SentimentIndicators,
    DailySentiment,
    SentimentAnalysisResult,
    CycleNode,
    NodeType,
    MarketDayData
)


@pytest.fixture
def sample_indicators():
    """创建示例情绪指标数据"""
    daily_sentiments = [
        DailySentiment(
            trading_date=date(2024, 1, i),
            market_coefficient=150.0 + i,
            ultra_short_sentiment=80.0 + i,
            loss_effect=50.0 - i
        )
        for i in range(1, 16)
    ]
    return SentimentIndicators(daily_sentiments=daily_sentiments)


@pytest.fixture
def sample_analysis_result():
    """创建示例分析结果"""
    cycle_nodes = [
        CycleNode(
            trading_date=date(2024, 1, 5),
            node_type=NodeType.ICE_POINT,
            description="市场恐慌情绪浓厚",
            key_indicators={
                "market_coefficient": 155.0,
                "ultra_short_sentiment": 85.0,
                "loss_effect": 45.0
            },
            confidence="高"
        )
    ]
    
    return SentimentAnalysisResult(
        cycle_nodes=cycle_nodes,
        current_stage="共振高潮前期",
        stage_position="周期演绎顺序第4阶段",
        money_making_score=85,
        divergence_analysis="当前大盘系数与超短情绪保持同步上涨",
        detail_analysis="最高板为6连板，连板梯队完整",
        strategy_suggestion="建议重仓参与，重点关注连板股和新高股",
        position_advice="重仓",
        risk_warning="共振高潮后可能快速进入退潮阶段",
        next_node_prediction="如果大盘系数与超短情绪继续同步上涨，将进入共振高潮阶段"
    )


@pytest.fixture
def sample_market_data():
    """创建示例市场数据"""
    return [
        MarketDayData(
            trading_date=date(2024, 1, 15),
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
        )
    ]


def test_export_pdf_report(sample_indicators, sample_analysis_result, sample_market_data):
    """测试导出PDF报告"""
    try:
        import reportlab
    except ImportError:
        pytest.skip("reportlab未安装，跳过PDF测试")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        report_path = exporter.export_report(
            indicators=sample_indicators,
            analysis_result=sample_analysis_result,
            market_data=sample_market_data,
            output_format="pdf"
        )
        
        # 验证文件存在
        assert os.path.exists(report_path)
        assert report_path.endswith(".pdf")
        
        # 验证文件大小（PDF文件应该有一定大小）
        file_size = os.path.getsize(report_path)
        assert file_size > 1000  # 至少1KB


def test_export_pdf_with_chart(sample_indicators, sample_analysis_result, sample_market_data):
    """测试导出包含图表的PDF报告"""
    try:
        import reportlab
        from PIL import Image
    except ImportError:
        pytest.skip("reportlab或PIL未安装，跳过PDF测试")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        # 创建一个有效的图表文件（使用PIL）
        chart_path = os.path.join(tmpdir, "test_chart.png")
        img = Image.new('RGB', (100, 100), color='white')
        img.save(chart_path)
        
        report_path = exporter.export_report(
            indicators=sample_indicators,
            analysis_result=sample_analysis_result,
            market_data=sample_market_data,
            chart_path=chart_path,
            output_format="pdf"
        )
        
        # 验证文件存在
        assert os.path.exists(report_path)
        
        # 验证文件大小（包含图表的PDF应该更大）
        file_size = os.path.getsize(report_path)
        assert file_size > 1000


def test_pdf_custom_output_path(sample_indicators, sample_analysis_result, sample_market_data):
    """测试自定义PDF输出路径"""
    try:
        import reportlab
    except ImportError:
        pytest.skip("reportlab未安装，跳过PDF测试")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        custom_path = os.path.join(tmpdir, "custom_report.pdf")
        
        report_path = exporter.export_report(
            indicators=sample_indicators,
            analysis_result=sample_analysis_result,
            market_data=sample_market_data,
            output_format="pdf",
            output_path=custom_path
        )
        
        # 验证使用了自定义路径
        assert report_path == custom_path
        assert os.path.exists(custom_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

