"""情绪分析报告导出模块

负责生成包含图表和分析的Markdown/PDF报告。

Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 5.10
"""

import os
from datetime import date
from pathlib import Path
from typing import List, Optional

from .models import (
    SentimentIndicators,
    SentimentAnalysisResult,
    CycleNode,
    MarketDayData
)


class SentimentReportExporter:
    """情绪分析报告导出器
    
    负责将情绪分析结果导出为Markdown或PDF格式的报告。
    
    Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 5.10
    """
    
    def __init__(self, output_dir: str = "output/sentiment/"):
        """初始化报告导出器
        
        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = Path(output_dir)
        self.reports_dir = self.output_dir / "reports"
        self.charts_dir = self.output_dir / "charts"
        
        # 创建输出目录
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)
    
    def export_report(
        self,
        indicators: SentimentIndicators,
        analysis_result: Optional[SentimentAnalysisResult],
        market_data: List[MarketDayData],
        chart_path: Optional[str] = None,
        output_format: str = "md",
        output_path: Optional[str] = None
    ) -> str:
        """导出情绪分析报告
        
        Args:
            indicators: 情绪指标数据
            analysis_result: LLM分析结果
            market_data: 市场原始数据列表
            chart_path: 图表文件路径（可选）
            output_format: 输出格式 (md/pdf)
            output_path: 输出路径（可选，默认自动生成）
            
        Returns:
            报告文件路径
            
        Validates: Requirements 5.8, 5.9, 5.10
        """
        if output_format.lower() == "md":
            return self._export_markdown(
                indicators, analysis_result, market_data, chart_path, output_path
            )
        elif output_format.lower() == "pdf":
            return self._export_pdf(
                indicators, analysis_result, market_data, chart_path, output_path
            )
        else:
            raise ValueError(f"不支持的输出格式: {output_format}")
    
    def _export_markdown(
        self,
        indicators: SentimentIndicators,
        analysis_result: Optional[SentimentAnalysisResult],
        market_data: List[MarketDayData],
        chart_path: Optional[str] = None,
        output_path: Optional[str] = None
    ) -> str:
        """导出Markdown格式报告
        
        Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.10
        """
        # 生成报告内容
        content = self._format_markdown(
            indicators, analysis_result, market_data, chart_path
        )
        
        # 确定输出路径
        if output_path is None:
            latest_date = indicators.get_latest().trading_date
            filename = f"sentiment_{latest_date.strftime('%Y%m%d')}.md"
            output_path = str(self.reports_dir / filename)
        
        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return output_path
    
    def _format_markdown(
        self,
        indicators: SentimentIndicators,
        analysis_result: Optional[SentimentAnalysisResult],
        market_data: List[MarketDayData],
        chart_path: Optional[str] = None
    ) -> str:
        """生成Markdown报告内容
        
        Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7
        """
        latest = indicators.get_latest()
        previous = indicators.get_previous()
        change_pct = indicators.calculate_change_pct()
        
        # 获取最新一日的市场数据
        latest_market_data = market_data[-1] if market_data else None
        
        # 数据时间范围
        start_date = indicators.daily_sentiments[0].trading_date
        end_date = latest.trading_date
        
        # 构建报告
        lines = []
        
        # 标题和基本信息
        lines.append("# A股情绪分析报告")
        lines.append("")
        lines.append(f"**分析日期**: {end_date.strftime('%Y年%m月%d日')}")
        lines.append(f"**数据时间范围**: {start_date.strftime('%Y年%m月%d日')} 至 {end_date.strftime('%Y年%m月%d日')}（{len(indicators.daily_sentiments)}个交易日）")
        lines.append("")
        
        # 一、核心指标概览
        lines.append("## 一、核心指标概览")
        lines.append("")
        lines.append(self._format_indicators_table(latest, previous, change_pct))
        lines.append("")
        if analysis_result is None:
            lines.append("**赚钱效应评分**: N/A（LLM分析失败，已降级为基础指标报告）")
        else:
            lines.append(f"**赚钱效应评分**: {analysis_result.money_making_score}/100")
        lines.append("")
        
        # 二、情绪趋势图
        lines.append("## 二、情绪趋势图")
        lines.append("")
        if chart_path and os.path.exists(chart_path):
            lines.append(self._embed_chart(chart_path))
        else:
            lines.append("*图表生成失败或未提供*")
        lines.append("")
        lines.append("*注：图中周期节点标注在对应交易日期下方*")
        lines.append("")
        
        # 三、周期节点识别
        lines.append("## 三、周期节点识别")
        lines.append("")
        if analysis_result is None:
            lines.append("*LLM分析失败，未生成周期节点识别内容*")
        else:
            lines.append(self._format_cycle_nodes(analysis_result.cycle_nodes))
        lines.append("")
        lines.append("### 当前所处阶段")
        lines.append("")
        if analysis_result is None:
            lines.append("**阶段**: N/A")
        else:
            lines.append(f"**阶段**: {analysis_result.current_stage}")
        lines.append("")
        if analysis_result is None:
            lines.append("**位置**: N/A")
        else:
            lines.append(f"**位置**: {analysis_result.stage_position}")
        lines.append("")
        
        # 四、背离分析
        lines.append("## 四、背离分析")
        lines.append("")
        if analysis_result is None:
            lines.append("*LLM分析失败，未生成背离分析内容*")
        else:
            lines.append(analysis_result.divergence_analysis)
        lines.append("")
        
        # 五、细节盘点
        lines.append("## 五、细节盘点")
        lines.append("")
        if latest_market_data:
            lines.append(self._format_market_details(latest_market_data))
            lines.append("")
        if analysis_result is None:
            lines.append("*LLM分析失败，未生成细节盘点内容*")
        else:
            lines.append(analysis_result.detail_analysis)
        lines.append("")
        
        # 六、操作策略建议
        lines.append("## 六、操作策略建议")
        lines.append("")
        if analysis_result is None:
            lines.append("**仓位建议**: N/A")
        else:
            lines.append(f"**仓位建议**: {analysis_result.position_advice}")
        lines.append("")
        if analysis_result is None:
            lines.append("**策略**: N/A")
        else:
            lines.append(f"**策略**: {analysis_result.strategy_suggestion}")
        lines.append("")
        if analysis_result is None:
            lines.append("**风险提示**: N/A")
        else:
            lines.append(f"**风险提示**: {analysis_result.risk_warning}")
        lines.append("")
        
        # 七、下一节点预判
        lines.append("## 七、下一节点预判")
        lines.append("")
        if analysis_result is None:
            lines.append("*LLM分析失败，未生成下一节点预判内容*")
        else:
            lines.append(analysis_result.next_node_prediction)
        lines.append("")
        
        return "\n".join(lines)
    
    def _format_indicators_table(
        self,
        latest: 'DailySentiment',
        previous: Optional['DailySentiment'],
        change_pct: dict
    ) -> str:
        """格式化指标表格
        
        Validates: Requirements 5.1
        """
        lines = []
        lines.append("| 指标 | 最新值 | 昨日值 | 环比变化 |")
        lines.append("|------|--------|--------|----------|")
        
        # 大盘系数
        prev_mc = previous.market_coefficient if previous else 0
        change_mc = change_pct.get("market_coefficient_change", 0)
        sign_mc = "+" if change_mc >= 0 else ""
        lines.append(
            f"| 大盘系数 | {latest.market_coefficient:.2f} | "
            f"{prev_mc:.2f} | {sign_mc}{change_mc:.2f}% |"
        )
        
        # 超短情绪
        prev_us = previous.ultra_short_sentiment if previous else 0
        change_us = change_pct.get("ultra_short_sentiment_change", 0)
        sign_us = "+" if change_us >= 0 else ""
        lines.append(
            f"| 超短情绪 | {latest.ultra_short_sentiment:.2f} | "
            f"{prev_us:.2f} | {sign_us}{change_us:.2f}% |"
        )
        
        # 亏钱效应
        prev_le = previous.loss_effect if previous else 0
        change_le = change_pct.get("loss_effect_change", 0)
        sign_le = "+" if change_le >= 0 else ""
        lines.append(
            f"| 亏钱效应 | {latest.loss_effect:.2f} | "
            f"{prev_le:.2f} | {sign_le}{change_le:.2f}% |"
        )
        
        return "\n".join(lines)
    
    def _format_cycle_nodes(self, cycle_nodes: List[CycleNode]) -> str:
        """格式化周期节点
        
        Validates: Requirements 5.3
        """
        if not cycle_nodes:
            return "*未识别到明显的周期节点*"
        
        lines = []
        lines.append("### 识别的周期节点")
        lines.append("")
        
        for i, node in enumerate(cycle_nodes, 1):
            lines.append(f"{i}. **{node.trading_date.strftime('%Y年%m月%d日')} - {node.node_type.value}**")
            lines.append(f"   - 描述：{node.description}")
            
            if node.key_indicators:
                indicators_str = "、".join(
                    f"{k}: {v:.2f}" for k, v in node.key_indicators.items()
                )
                lines.append(f"   - 关键指标：{indicators_str}")
            
            lines.append(f"   - 置信度：{node.confidence}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _format_market_details(self, market_data: MarketDayData) -> str:
        """格式化市场细节数据
        
        Validates: Requirements 4.3
        """
        lines = []
        lines.append("### 市场细节数据")
        lines.append("")
        lines.append(f"- **指数涨幅**: {market_data.index_change:+.2f}%")
        lines.append(f"- **全A涨幅**: {market_data.all_a_change:+.2f}%")
        lines.append(f"- **上涨家数**: {market_data.up_count}")
        lines.append(f"- **下跌家数**: {market_data.down_count}")
        lines.append(f"- **涨停数**: {market_data.limit_up_count}")
        
        # 连板家数分布
        if market_data.consecutive_limit_up:
            consecutive_str = "、".join(
                f"{k}连板{v}家" 
                for k, v in sorted(market_data.consecutive_limit_up.items())
            )
            lines.append(f"- **连板家数**: {consecutive_str}")
        
        lines.append(f"- **最高板**: {market_data.max_consecutive}连板")
        
        if market_data.max_consecutive_stocks:
            lines.append(f"- **最高板个股**: {market_data.max_consecutive_stocks}")
        
        if market_data.max_consecutive_concepts:
            lines.append(f"- **最高板概念**: {market_data.max_consecutive_concepts}")
        
        lines.append(f"- **昨日涨停今日表现**: 平均{market_data.yesterday_limit_up_performance:+.2f}%")
        lines.append(f"- **新增百日新高个股**: {market_data.new_100day_high_count}家")
        lines.append(f"- **跌停数**: {market_data.limit_down_count}家")
        lines.append(f"- **炸板率**: {market_data.blown_limit_up_rate*100:.2f}%")
        lines.append(f"- **大幅回撤家数**: {market_data.large_pullback_count}家")
        lines.append(f"- **昨日断板今日表现**: 平均{market_data.yesterday_blown_performance:+.2f}%")
        lines.append("")
        
        return "\n".join(lines)
    
    def _embed_chart(self, chart_path: str) -> str:
        """嵌入图表
        
        Validates: Requirements 5.2
        """
        # 转换为相对路径（如果可能）
        try:
            chart_path_obj = Path(chart_path)
            report_dir = self.reports_dir
            
            if chart_path_obj.is_absolute():
                # 尝试转换为相对于报告目录的路径
                try:
                    # 计算从报告目录到图表文件的相对路径
                    rel_path = os.path.relpath(chart_path, report_dir)
                    chart_path = rel_path.replace("\\", "/")  # 统一使用正斜杠
                except ValueError:
                    # 如果无法转换为相对路径，使用绝对路径
                    chart_path = str(chart_path_obj).replace("\\", "/")
            else:
                # 已经是相对路径，统一使用正斜杠
                chart_path = str(chart_path).replace("\\", "/")
        except Exception as e:
            # 出错时使用原始路径
            chart_path = str(chart_path).replace("\\", "/")
        
        return f"![三线趋势图]({chart_path})"
    
    def _export_pdf(
        self,
        indicators: SentimentIndicators,
        analysis_result: Optional[SentimentAnalysisResult],
        market_data: List[MarketDayData],
        chart_path: Optional[str] = None,
        output_path: Optional[str] = None
    ) -> str:
        """导出PDF格式报告
        
        Validates: Requirements 5.9
        """
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                Image, PageBreak
            )
            from reportlab.lib import colors
            from reportlab.lib.enums import TA_LEFT, TA_CENTER
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
        except ImportError:
            raise ImportError(
                "PDF导出需要安装reportlab库。请运行: pip install reportlab"
            )
        
        # 确定输出路径
        if output_path is None:
            latest_date = indicators.get_latest().trading_date
            filename = f"sentiment_{latest_date.strftime('%Y%m%d')}.pdf"
            output_path = str(self.reports_dir / filename)
        
        # 注册中文字体
        self._register_chinese_fonts()
        
        # 创建PDF文档
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        # 构建内容
        story = []
        styles = getSampleStyleSheet()
        
        # 添加中文样式
        chinese_style = ParagraphStyle(
            'Chinese',
            parent=styles['Normal'],
            fontName='SimSun',
            fontSize=10,
            leading=14
        )
        
        title_style = ParagraphStyle(
            'ChineseTitle',
            parent=styles['Title'],
            fontName='SimHei',
            fontSize=18,
            leading=22,
            alignment=TA_CENTER
        )
        
        heading1_style = ParagraphStyle(
            'ChineseHeading1',
            parent=styles['Heading1'],
            fontName='SimHei',
            fontSize=14,
            leading=18
        )
        
        heading2_style = ParagraphStyle(
            'ChineseHeading2',
            parent=styles['Heading2'],
            fontName='SimHei',
            fontSize=12,
            leading=16
        )
        
        # 标题
        latest = indicators.get_latest()
        story.append(Paragraph("A股情绪分析报告", title_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 基本信息
        start_date = indicators.daily_sentiments[0].trading_date
        end_date = latest.trading_date
        info_text = f"""
        <b>分析日期</b>: {end_date.strftime('%Y年%m月%d日')}<br/>
        <b>数据时间范围</b>: {start_date.strftime('%Y年%m月%d日')} 至 {end_date.strftime('%Y年%m月%d日')}
        （{len(indicators.daily_sentiments)}个交易日）
        """
        story.append(Paragraph(info_text, chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 一、核心指标概览
        story.append(Paragraph("一、核心指标概览", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        
        # 指标表格
        previous = indicators.get_previous()
        change_pct = indicators.calculate_change_pct()
        
        table_data = [
            ['指标', '最新值', '昨日值', '环比变化']
        ]
        
        # 大盘系数
        prev_mc = previous.market_coefficient if previous else 0
        change_mc = change_pct.get("market_coefficient_change", 0)
        sign_mc = "+" if change_mc >= 0 else ""
        table_data.append([
            '大盘系数',
            f'{latest.market_coefficient:.2f}',
            f'{prev_mc:.2f}',
            f'{sign_mc}{change_mc:.2f}%'
        ])
        
        # 超短情绪
        prev_us = previous.ultra_short_sentiment if previous else 0
        change_us = change_pct.get("ultra_short_sentiment_change", 0)
        sign_us = "+" if change_us >= 0 else ""
        table_data.append([
            '超短情绪',
            f'{latest.ultra_short_sentiment:.2f}',
            f'{prev_us:.2f}',
            f'{sign_us}{change_us:.2f}%'
        ])
        
        # 亏钱效应
        prev_le = previous.loss_effect if previous else 0
        change_le = change_pct.get("loss_effect_change", 0)
        sign_le = "+" if change_le >= 0 else ""
        table_data.append([
            '亏钱效应',
            f'{latest.loss_effect:.2f}',
            f'{prev_le:.2f}',
            f'{sign_le}{change_le:.2f}%'
        ])
        
        table = Table(table_data, colWidths=[4*cm, 3*cm, 3*cm, 3*cm])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'SimSun'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        story.append(table)
        story.append(Spacer(1, 0.3*cm))
        
        if analysis_result is None:
            score_text = "<b>赚钱效应评分</b>: N/A（LLM分析失败，已降级为基础指标报告）"
        else:
            score_text = f"<b>赚钱效应评分</b>: {analysis_result.money_making_score}/100"
        story.append(Paragraph(score_text, chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 二、情绪趋势图
        story.append(Paragraph("二、情绪趋势图", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        
        if chart_path and os.path.exists(chart_path):
            try:
                img = Image(chart_path, width=15*cm, height=10*cm)
                story.append(img)
            except Exception as e:
                story.append(Paragraph(f"图表加载失败: {str(e)}", chinese_style))
        else:
            story.append(Paragraph("图表生成失败或未提供", chinese_style))
        
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph("注：图中周期节点标注在对应交易日期下方", chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 三、周期节点识别
        story.append(Paragraph("三、周期节点识别", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        
        if analysis_result and analysis_result.cycle_nodes:
            story.append(Paragraph("识别的周期节点", heading2_style))
            story.append(Spacer(1, 0.2*cm))
            
            for i, node in enumerate(analysis_result.cycle_nodes, 1):
                node_text = f"""
                <b>{i}. {node.trading_date.strftime('%Y年%m月%d日')} - {node.node_type.value}</b><br/>
                描述：{node.description}<br/>
                置信度：{node.confidence}
                """
                story.append(Paragraph(node_text, chinese_style))
                story.append(Spacer(1, 0.2*cm))
        else:
            story.append(Paragraph("未识别到明显的周期节点", chinese_style))
        
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("当前所处阶段", heading2_style))
        story.append(Spacer(1, 0.2*cm))
        
        if analysis_result is None:
            stage_text = """
            <b>阶段</b>: N/A<br/>
            <b>位置</b>: N/A
            """
        else:
            stage_text = f"""
            <b>阶段</b>: {analysis_result.current_stage}<br/>
            <b>位置</b>: {analysis_result.stage_position}
            """
        story.append(Paragraph(stage_text, chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 四、背离分析
        story.append(Paragraph("四、背离分析", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        if analysis_result is None:
            story.append(Paragraph("LLM分析失败，未生成背离分析内容", chinese_style))
        else:
            story.append(Paragraph(analysis_result.divergence_analysis, chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 五、细节盘点
        story.append(Paragraph("五、细节盘点", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        if analysis_result is None:
            story.append(Paragraph("LLM分析失败，未生成细节盘点内容", chinese_style))
        else:
            story.append(Paragraph(analysis_result.detail_analysis, chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 六、操作策略建议
        story.append(Paragraph("六、操作策略建议", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        
        if analysis_result is None:
            strategy_text = """
            <b>仓位建议</b>: N/A<br/><br/>
            <b>策略</b>: N/A<br/><br/>
            <b>风险提示</b>: N/A
            """
        else:
            strategy_text = f"""
            <b>仓位建议</b>: {analysis_result.position_advice}<br/><br/>
            <b>策略</b>: {analysis_result.strategy_suggestion}<br/><br/>
            <b>风险提示</b>: {analysis_result.risk_warning}
            """
        story.append(Paragraph(strategy_text, chinese_style))
        story.append(Spacer(1, 0.5*cm))
        
        # 七、下一节点预判
        story.append(Paragraph("七、下一节点预判", heading1_style))
        story.append(Spacer(1, 0.3*cm))
        if analysis_result is None:
            story.append(Paragraph("LLM分析失败，未生成下一节点预判内容", chinese_style))
        else:
            story.append(Paragraph(analysis_result.next_node_prediction, chinese_style))
        
        # 生成PDF
        doc.build(story)
        
        return output_path
    
    def _register_chinese_fonts(self):
        """注册中文字体
        
        尝试注册系统中的中文字体，支持Windows、macOS和Linux。
        """
        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            
            # 尝试常见的中文字体路径
            font_paths = [
                # Windows
                ('SimSun', 'C:/Windows/Fonts/simsun.ttc'),
                ('SimHei', 'C:/Windows/Fonts/simhei.ttf'),
                # macOS
                ('SimSun', '/System/Library/Fonts/PingFang.ttc'),
                ('SimHei', '/System/Library/Fonts/STHeiti Light.ttc'),
                # Linux
                ('SimSun', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'),
                ('SimHei', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'),
            ]
            
            registered = set()
            for font_name, font_path in font_paths:
                if font_name not in registered and os.path.exists(font_path):
                    try:
                        pdfmetrics.registerFont(TTFont(font_name, font_path))
                        registered.add(font_name)
                    except Exception:
                        pass
            
            # 如果没有注册成功任何字体，使用默认字体
            if not registered:
                # 使用Helvetica作为后备
                pass
                
        except Exception:
            # 字体注册失败，使用默认字体
            pass

