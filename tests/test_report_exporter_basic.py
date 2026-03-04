"""基本测试：验证报告导出模块的基本功能

这是一个简单的测试，验证报告导出器能够正常工作。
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


def test_export_markdown_report(sample_indicators, sample_analysis_result, sample_market_data):
    """测试导出Markdown报告"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        report_path = exporter.export_report(
            indicators=sample_indicators,
            analysis_result=sample_analysis_result,
            market_data=sample_market_data,
            output_format="md"
        )
        
        # 验证文件存在
        assert os.path.exists(report_path)
        assert report_path.endswith(".md")
        
        # 验证文件内容
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 验证包含必需章节
        assert "# A股情绪分析报告" in content
        assert "## 一、核心指标概览" in content
        assert "## 二、情绪趋势图" in content
        assert "## 三、周期节点识别" in content
        assert "## 四、背离分析" in content
        assert "## 五、细节盘点" in content
        assert "## 六、操作策略建议" in content
        assert "## 七、下一节点预判" in content
        
        # 验证包含关键数据
        assert "赚钱效应评分" in content
        assert "85/100" in content
        assert "重仓" in content


def test_export_markdown_with_chart(sample_indicators, sample_analysis_result, sample_market_data):
    """测试导出包含图表的Markdown报告"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        # 创建一个假的图表文件
        chart_path = os.path.join(tmpdir, "test_chart.png")
        Path(chart_path).touch()
        
        report_path = exporter.export_report(
            indicators=sample_indicators,
            analysis_result=sample_analysis_result,
            market_data=sample_market_data,
            chart_path=chart_path,
            output_format="md"
        )
        
        # 验证文件存在
        assert os.path.exists(report_path)
        
        # 验证包含图表引用
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        assert "![三线趋势图]" in content


def test_format_indicators_table(sample_indicators):
    """测试指标表格格式化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        latest = sample_indicators.get_latest()
        previous = sample_indicators.get_previous()
        change_pct = sample_indicators.calculate_change_pct()
        
        table = exporter._format_indicators_table(latest, previous, change_pct)
        
        # 验证表格包含必需列
        assert "| 指标 | 最新值 | 昨日值 | 环比变化 |" in table
        assert "大盘系数" in table
        assert "超短情绪" in table
        assert "亏钱效应" in table


def test_format_cycle_nodes(sample_analysis_result):
    """测试周期节点格式化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        nodes_text = exporter._format_cycle_nodes(sample_analysis_result.cycle_nodes)
        
        # 验证包含节点信息
        assert "识别的周期节点" in nodes_text
        assert "冰冰点" in nodes_text
        assert "市场恐慌情绪浓厚" in nodes_text
        assert "置信度：高" in nodes_text


def test_format_cycle_nodes_empty():
    """测试空周期节点列表的格式化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        nodes_text = exporter._format_cycle_nodes([])
        
        # 验证返回提示信息
        assert "未识别到明显的周期节点" in nodes_text


def test_format_market_details(sample_market_data):
    """测试市场细节格式化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        details_text = exporter._format_market_details(sample_market_data[0])
        
        # 验证包含市场数据
        assert "市场细节数据" in details_text
        assert "指数涨幅" in details_text
        assert "涨停数" in details_text
        assert "最高板" in details_text
        assert "炸板率" in details_text


def test_invalid_output_format(sample_indicators, sample_analysis_result, sample_market_data):
    """测试无效的输出格式"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exporter = SentimentReportExporter(output_dir=tmpdir)
        
        with pytest.raises(ValueError, match="不支持的输出格式"):
            exporter.export_report(
                indicators=sample_indicators,
                analysis_result=sample_analysis_result,
                market_data=sample_market_data,
                output_format="invalid"
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

