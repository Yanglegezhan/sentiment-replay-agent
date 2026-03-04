"""报告导出示例

演示如何使用SentimentReportExporter生成Markdown和PDF格式的情绪分析报告。
"""

import sys
from datetime import date
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.sentiment.report_exporter import SentimentReportExporter
from src.sentiment.models import (
    SentimentIndicators,
    DailySentiment,
    SentimentAnalysisResult,
    CycleNode,
    NodeType,
    MarketDayData
)


def create_sample_data():
    """创建示例数据"""
    # 创建15个交易日的情绪指标数据
    daily_sentiments = []
    for i in range(1, 16):
        sentiment = DailySentiment(
            trading_date=date(2024, 1, i),
            market_coefficient=140.0 + i * 3,
            ultra_short_sentiment=75.0 + i * 2.5,
            loss_effect=60.0 - i * 1.5
        )
        daily_sentiments.append(sentiment)
    
    indicators = SentimentIndicators(daily_sentiments=daily_sentiments)
    
    # 创建周期节点
    cycle_nodes = [
        CycleNode(
            trading_date=date(2024, 1, 3),
            node_type=NodeType.ICE_POINT,
            description="亏钱效应达到高位，市场恐慌情绪浓厚，三线同时处于低位",
            key_indicators={
                "market_coefficient": 149.0,
                "ultra_short_sentiment": 82.5,
                "loss_effect": 55.5
            },
            confidence="高"
        ),
        CycleNode(
            trading_date=date(2024, 1, 4),
            node_type=NodeType.RECOVERY,
            description="冰冰点次日修复，大盘系数率先反弹，超短情绪跟随",
            key_indicators={
                "market_coefficient": 152.0,
                "ultra_short_sentiment": 85.0,
                "loss_effect": 54.0
            },
            confidence="高"
        ),
        CycleNode(
            trading_date=date(2024, 1, 10),
            node_type=NodeType.DIVERGENCE_AFTER_RECOVERY,
            description="修复后分歧，大盘系数与超短情绪开始分化，出现第二买点特征",
            key_indicators={
                "market_coefficient": 170.0,
                "ultra_short_sentiment": 100.0,
                "loss_effect": 45.0
            },
            confidence="中"
        )
    ]
    
    # 创建分析结果
    analysis_result = SentimentAnalysisResult(
        cycle_nodes=cycle_nodes,
        current_stage="共振高潮前期",
        stage_position="周期演绎顺序第4阶段，大盘系数与超短情绪同步上涨，进入共振阶段",
        money_making_score=85,
        divergence_analysis=(
            "当前大盘系数（185.0）与超短情绪（112.5）保持同步上涨，未出现明显背离。"
            "从环比数据看，大盘系数环比+1.64%，超短情绪环比+2.27%，情绪略强于大盘，"
            "但仍属于健康的共振状态。亏钱效应持续下降至37.5（环比-3.85%），"
            "说明市场赚钱效应良好。"
        ),
        detail_analysis=(
            "最高板为6连板，连板梯队完整，说明市场情绪高涨。"
            "昨日涨停今日平均表现良好，溢价充足。炸板率仅12.5%，处于低位，"
            "说明市场分歧较小，一致性强。新增百日新高个股数量增加，说明市场广度良好。"
            "从环比数据看，三线指标均向好，特别是超短情绪环比+2.27%，显示市场情绪加速升温。"
        ),
        strategy_suggestion=(
            "当前处于共振高潮前期，市场情绪高涨，赚钱效应良好。建议重仓参与，"
            "重点关注连板股和新高股。但需警惕共振高潮后的退潮风险，"
            "一旦出现大盘与情绪背离，或炸板率快速上升，应及时减仓。"
        ),
        position_advice="重仓",
        risk_warning=(
            "1. 共振高潮后可能快速进入退潮阶段；"
            "2. 连板高度已达6板，需警惕高位风险；"
            "3. 市场情绪过热，注意控制仓位和止盈"
        ),
        next_node_prediction=(
            "如果大盘系数与超短情绪继续同步上涨，将进入共振高潮阶段。"
            "关键触发条件：超短情绪突破120，大盘系数突破190。"
            "如果出现大盘上涨但情绪回落，或炸板率快速上升，则可能直接进入退潮阶段。"
        )
    )
    
    # 创建市场数据
    market_data = [
        MarketDayData(
            trading_date=date(2024, 1, 15),
            index_change=1.35,
            all_a_change=1.28,
            up_count=3420,
            down_count=1580,
            limit_up_count=65,
            consecutive_limit_up={2: 18, 3: 12, 4: 6, 5: 3, 6: 1},
            max_consecutive=6,
            max_consecutive_stocks="妖股A/妖股B",
            max_consecutive_concepts="AI概念/新能源",
            yesterday_limit_up_performance=2.8,
            new_100day_high_count=35,
            limit_down_count=5,
            blown_limit_up_count=8,
            blown_limit_up_rate=0.125,
            large_pullback_count=38,
            yesterday_blown_performance=-0.8
        )
    ]
    
    return indicators, analysis_result, market_data


def example_1_export_markdown():
    """示例1：导出Markdown格式报告"""
    print("=" * 60)
    print("示例1：导出Markdown格式报告")
    print("=" * 60)
    
    # 创建示例数据
    indicators, analysis_result, market_data = create_sample_data()
    
    # 创建报告导出器
    exporter = SentimentReportExporter(output_dir="output/sentiment/")
    
    # 导出Markdown报告
    report_path = exporter.export_report(
        indicators=indicators,
        analysis_result=analysis_result,
        market_data=market_data,
        output_format="md"
    )
    
    print(f"\n✓ Markdown报告已生成: {report_path}")
    print(f"  文件大小: {Path(report_path).stat().st_size} 字节")
    
    # 显示报告内容的前几行
    with open(report_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()[:20]
    
    print("\n报告内容预览（前20行）：")
    print("-" * 60)
    print("".join(lines))
    print("-" * 60)


def example_2_export_pdf():
    """示例2：导出PDF格式报告"""
    print("\n" + "=" * 60)
    print("示例2：导出PDF格式报告")
    print("=" * 60)
    
    try:
        import reportlab
    except ImportError:
        print("\n⚠ reportlab未安装，跳过PDF导出示例")
        print("  安装命令: pip install reportlab")
        return
    
    # 创建示例数据
    indicators, analysis_result, market_data = create_sample_data()
    
    # 创建报告导出器
    exporter = SentimentReportExporter(output_dir="output/sentiment/")
    
    # 导出PDF报告
    report_path = exporter.export_report(
        indicators=indicators,
        analysis_result=analysis_result,
        market_data=market_data,
        output_format="pdf"
    )
    
    print(f"\n✓ PDF报告已生成: {report_path}")
    print(f"  文件大小: {Path(report_path).stat().st_size} 字节")


def example_3_export_with_chart():
    """示例3：导出包含图表的报告"""
    print("\n" + "=" * 60)
    print("示例3：导出包含图表的报告")
    print("=" * 60)
    
    # 创建示例数据
    indicators, analysis_result, market_data = create_sample_data()
    
    # 创建一个假的图表文件（实际使用中应该是真实的图表）
    chart_dir = Path("output/sentiment/charts")
    chart_dir.mkdir(parents=True, exist_ok=True)
    chart_path = chart_dir / "sentiment_20240115.png"
    
    # 创建一个简单的图表（使用PIL）
    try:
        from PIL import Image, ImageDraw, ImageFont
        
        # 创建图表
        img = Image.new('RGB', (800, 600), color='white')
        draw = ImageDraw.Draw(img)
        
        # 绘制标题
        draw.text((300, 50), "情绪趋势图", fill='black')
        
        # 绘制简单的线条（模拟三线）
        draw.line([(100, 500), (700, 200)], fill='purple', width=3)  # 大盘系数
        draw.line([(100, 450), (700, 250)], fill='red', width=3)     # 超短情绪
        draw.line([(100, 400), (700, 300)], fill='green', width=3)   # 亏钱效应
        
        # 保存图表
        img.save(str(chart_path))
        print(f"\n✓ 图表已生成: {chart_path}")
        
    except ImportError:
        print("\n⚠ PIL未安装，使用空图表文件")
        chart_path.touch()
    
    # 创建报告导出器
    exporter = SentimentReportExporter(output_dir="output/sentiment/")
    
    # 导出包含图表的Markdown报告
    report_path = exporter.export_report(
        indicators=indicators,
        analysis_result=analysis_result,
        market_data=market_data,
        chart_path=str(chart_path),
        output_format="md"
    )
    
    print(f"✓ 包含图表的Markdown报告已生成: {report_path}")
    
    # 验证报告中包含图表引用
    with open(report_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if "![三线趋势图]" in content:
        print("  ✓ 报告中已嵌入图表引用")


def example_4_custom_output_path():
    """示例4：自定义输出路径"""
    print("\n" + "=" * 60)
    print("示例4：自定义输出路径")
    print("=" * 60)
    
    # 创建示例数据
    indicators, analysis_result, market_data = create_sample_data()
    
    # 创建报告导出器
    exporter = SentimentReportExporter(output_dir="output/sentiment/")
    
    # 自定义输出路径
    custom_path = "output/sentiment/reports/custom_report_20240115.md"
    
    # 导出报告
    report_path = exporter.export_report(
        indicators=indicators,
        analysis_result=analysis_result,
        market_data=market_data,
        output_format="md",
        output_path=custom_path
    )
    
    print(f"\n✓ 报告已生成到自定义路径: {report_path}")
    print(f"  验证路径匹配: {report_path == custom_path}")


def main():
    """运行所有示例"""
    print("\n" + "=" * 60)
    print("情绪分析报告导出示例")
    print("=" * 60)
    
    # 运行示例
    example_1_export_markdown()
    example_2_export_pdf()
    example_3_export_with_chart()
    example_4_custom_output_path()
    
    print("\n" + "=" * 60)
    print("所有示例运行完成！")
    print("=" * 60)
    print("\n生成的文件位于: output/sentiment/")
    print("  - reports/: Markdown和PDF报告")
    print("  - charts/: 图表文件")


if __name__ == "__main__":
    main()

