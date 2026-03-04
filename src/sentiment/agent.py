"""情绪分析Agent主控模块

协调整个情绪分析流程，包括数据获取、指标计算、LLM分析、图表生成和报告导出。
实现统一的错误处理和降级策略。

Requirements: 11.4, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8
"""

import logging
import os
import sys
from datetime import date
from pathlib import Path
from typing import Optional

# 添加父目录到路径以支持相对导入
current_dir = Path(__file__).parent
src_dir = current_dir.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from data.kaipanla_sentiment_source import KaipanlaSentimentSource
from llm.client import LLMClient
from sentiment.calculator import SentimentCalculator
from sentiment.chart_generator import SentimentChartGenerator
from sentiment.error_handler import ErrorHandler, ErrorResult
from sentiment.llm_analyzer import SentimentLLMAnalyzer
from sentiment.models import AgentConfig, AnalysisResult, SentimentAnalysisResult
from sentiment.prompt_engine import PromptEngine
from sentiment.report_exporter import SentimentReportExporter


logger = logging.getLogger(__name__)


class SentimentAnalysisAgent:
    """情绪分析Agent主控模块
    
    协调整个分析流程：
    1. 数据获取（Data Fetcher）
    2. 指标计算（Sentiment Calculator）
    3. LLM分析（LLM Analyzer）
    4. 图表生成（Chart Generator）
    5. 报告导出（Report Exporter）
    
    每个阶段都有错误处理和进度显示。
    
    Validates: Requirements 11.4
    """
    
    def __init__(
        self,
        config: AgentConfig,
        llm_client: LLMClient
    ):
        """初始化Agent
        
        Args:
            config: Agent配置
            llm_client: LLM客户端
        """
        self.config = config
        self.llm_client = llm_client
        self.error_handler = ErrorHandler()
        
        # 初始化各个子模块
        self._init_modules()
        
        # 确保输出目录存在
        self._ensure_output_dirs()
        
        logger.info("情绪分析Agent初始化完成")
    
    def _init_modules(self):
        """初始化所有子模块"""
        # 数据源（使用output/sentiment作为缓存目录，文件名为sentiment_data.csv）
        self.data_source = KaipanlaSentimentSource(
            max_retries=self.config.data_source_config.max_retries,
            timeout=self.config.data_source_config.timeout,
            cache_dir=str(Path(self.config.output_dir)),
            enable_cache=True,
            cache_file_name="sentiment_data.csv"
        )
        
        # 指标计算器
        self.calculator = SentimentCalculator()
        
        # 提示词引擎
        self.prompt_engine = PromptEngine(
            template_dir=self.config.template_dir
        )
        
        # LLM分析器
        self.llm_analyzer = SentimentLLMAnalyzer(
            llm_client=self.llm_client,
            prompt_engine=self.prompt_engine,
            max_retries=3
        )
        
        # 图表生成器
        self.chart_generator = SentimentChartGenerator()
        
        # 报告导出器
        self.report_exporter = SentimentReportExporter()
    
    def _ensure_output_dirs(self):
        """确保输出目录存在"""
        output_dir = Path(self.config.output_dir)
        reports_dir = output_dir / "reports"
        charts_dir = output_dir / "charts"
        
        reports_dir.mkdir(parents=True, exist_ok=True)
        charts_dir.mkdir(parents=True, exist_ok=True)
    
    def analyze(
        self,
        analysis_date: Optional[date] = None,
        output_format: str = "md",
        output_path: Optional[str] = None
    ) -> AnalysisResult:
        """执行完整的情绪分析流程
        
        Args:
            analysis_date: 分析日期（默认最新交易日）
            output_format: 输出格式 (md/pdf/all)
            output_path: 输出路径（可选）
            
        Returns:
            AnalysisResult对象
            
        Validates: Requirements 11.4
        """
        errors = []
        warnings = []
        
        try:
            # 阶段1: 数据获取
            if self.config.verbose:
                print("📊 [1/5] 正在获取市场数据...")
            
            market_data = self._fetch_data(analysis_date, errors, warnings)
            if market_data is None:
                return self._create_error_result(errors, warnings)
            
            # 阶段2: 指标计算
            if self.config.verbose:
                print("🧮 [2/5] 正在计算情绪指标...")
            
            indicators = self._calculate_indicators(market_data, errors, warnings)
            if indicators is None:
                return self._create_error_result(errors, warnings)
            
            # 阶段3: LLM分析
            if self.config.verbose:
                print("🤖 [3/5] 正在进行LLM情绪分析...")
            
            analysis_result = self._analyze_sentiment(
                indicators, market_data, errors, warnings
            )
            
            # 阶段4: 图表生成
            if self.config.verbose:
                print("📈 [4/5] 正在生成情绪趋势图...")
            
            chart_path = self._generate_chart(
                indicators, analysis_result, errors, warnings
            )
            
            # 阶段5: 报告导出
            if self.config.verbose:
                print("📝 [5/5] 正在导出分析报告...")
            
            report_path = self._export_report(
                indicators,
                market_data,
                analysis_result,
                chart_path,
                output_format,
                output_path,
                errors,
                warnings
            )
            
            # 完成
            if self.config.verbose:
                print("✅ 情绪分析完成！")
                if report_path:
                    print(f"   报告路径: {report_path}")
                if chart_path:
                    print(f"   图表路径: {chart_path}")
            
            return AnalysisResult(
                success=True,
                report_path=report_path,
                chart_path=chart_path,
                analysis_result=analysis_result,
                errors=errors if errors else None,
                warnings=warnings if warnings else None
            )
            
        except Exception as e:
            logger.exception("情绪分析过程中发生未预期的错误")
            errors.append(f"未预期的错误: {str(e)}")
            return self._create_error_result(errors, warnings)
    
    def _fetch_data(
        self,
        analysis_date: Optional[date],
        errors: list,
        warnings: list
    ):
        """获取市场数据
        
        Validates: Requirements 8.1, 8.2
        """
        try:
            # 如果未指定日期，使用最新交易日
            if analysis_date is None:
                from datetime import datetime
                analysis_date = datetime.now().date()
            
            # 获取数据（使用带缓存的方法）
            market_data = self.data_source.fetch_sentiment_market_data_with_cache(
                end_date=analysis_date,
                num_days=self.config.num_trading_days
            )
            
            if not market_data:
                error_msg = "未获取到任何市场数据"
                logger.error(error_msg)
                errors.append(error_msg)
                return None
            
            logger.info(f"成功获取{len(market_data)}个交易日的市场数据")
            return market_data
            
        except Exception as e:
            error_result = self.error_handler.handle_data_fetch_error(e)
            logger.error(f"数据获取失败: {error_result.message}")
            errors.append(error_result.message)
            if error_result.suggestion:
                warnings.append(f"建议: {error_result.suggestion}")
            return None
    
    def _calculate_indicators(
        self,
        market_data,
        errors: list,
        warnings: list
    ):
        """计算情绪指标
        
        Validates: Requirements 8.3
        """
        try:
            indicators = self.calculator.calculate_all_indicators(market_data)
            logger.info("情绪指标计算完成")
            return indicators
            
        except Exception as e:
            error_msg = f"指标计算失败: {str(e)}"
            logger.error(error_msg)
            errors.append(error_msg)
            return None
    
    def _analyze_sentiment(
        self,
        indicators,
        market_data,
        errors: list,
        warnings: list
    ) -> Optional[SentimentAnalysisResult]:
        """LLM情绪分析
        
        Validates: Requirements 8.4, 8.7
        """
        try:
            analysis_result = self.llm_analyzer.analyze_sentiment(
                indicators, market_data
            )
            logger.info("LLM情绪分析完成")
            return analysis_result
            
        except Exception as e:
            error_result = self.error_handler.handle_llm_error(e)
            logger.error(f"LLM分析失败: {error_result.message}")
            errors.append(error_result.message)
            if error_result.suggestion:
                warnings.append(f"建议: {error_result.suggestion}")
            
            # 降级策略：LLM分析失败时提供基础指标数据
            warnings.append("将使用降级模式：仅提供基础指标数据，不包含LLM分析")
            return None
    
    def _generate_chart(
        self,
        indicators,
        analysis_result: Optional[SentimentAnalysisResult],
        errors: list,
        warnings: list
    ) -> Optional[str]:
        """生成情绪趋势图
        
        Validates: Requirements 8.6
        """
        try:
            # 准备输出路径
            output_dir = Path(self.config.output_dir) / "charts"
            latest_date = indicators.get_latest().trading_date
            chart_filename = f"sentiment_{latest_date.strftime('%Y%m%d')}.png"
            chart_path = str(output_dir / chart_filename)
            
            # 提取周期节点（如果有）
            cycle_nodes = []
            if analysis_result and analysis_result.cycle_nodes:
                cycle_nodes = analysis_result.cycle_nodes
            
            # 生成图表
            self.chart_generator.generate_chart(
                indicators=indicators,
                cycle_nodes=cycle_nodes,
                output_path=chart_path
            )
            
            logger.info(f"图表生成完成: {chart_path}")
            return chart_path
            
        except Exception as e:
            error_result = self.error_handler.handle_file_error(e, "图表生成")
            logger.warning(f"图表生成失败: {error_result.message}")
            warnings.append(error_result.message)
            
            # 降级策略：图表生成失败时仍然生成文本报告
            warnings.append("将继续生成文本报告（不包含图表）")
            return None
    
    def _export_report(
        self,
        indicators,
        market_data,
        analysis_result: Optional[SentimentAnalysisResult],
        chart_path: Optional[str],
        output_format: str,
        output_path: Optional[str],
        errors: list,
        warnings: list
    ) -> Optional[str]:
        """导出分析报告
        
        Validates: Requirements 8.6, 8.7
        """
        try:
            # 准备输出路径
            if output_path is None:
                output_dir = Path(self.config.output_dir) / "reports"
                latest_date = indicators.get_latest().trading_date
                
                if output_format == "pdf":
                    report_filename = f"sentiment_{latest_date.strftime('%Y%m%d')}.pdf"
                else:
                    report_filename = f"sentiment_{latest_date.strftime('%Y%m%d')}.md"
                
                output_path = str(output_dir / report_filename)
            
            # 导出报告
            report_path = self.report_exporter.export_report(
                indicators=indicators,
                analysis_result=analysis_result,
                market_data=market_data,
                chart_path=chart_path,
                output_format=output_format,
                output_path=output_path
            )
            
            logger.info(f"报告导出完成: {report_path}")
            return report_path
            
        except Exception as e:
            error_result = self.error_handler.handle_file_error(e, "报告导出")
            logger.error(f"报告导出失败: {error_result.message}")
            errors.append(error_result.message)
            
            # 降级策略：PDF导出失败时降级为Markdown
            if output_format == "pdf":
                warnings.append("PDF导出失败，尝试降级为Markdown格式")
                try:
                    # 修改输出路径为.md
                    md_output_path = output_path.replace(".pdf", ".md")
                    report_path = self.report_exporter.export_report(
                        indicators=indicators,
                        analysis_result=analysis_result,
                        market_data=market_data,
                        chart_path=chart_path,
                        output_format="md",
                        output_path=md_output_path
                    )
                    logger.info(f"Markdown报告导出完成: {report_path}")
                    return report_path
                except Exception as e2:
                    logger.error(f"Markdown报告导出也失败: {str(e2)}")
                    errors.append(f"Markdown报告导出失败: {str(e2)}")
            
            return None
    
    def _create_error_result(
        self,
        errors: list,
        warnings: list
    ) -> AnalysisResult:
        """创建错误结果对象"""
        return AnalysisResult(
            success=False,
            report_path=None,
            chart_path=None,
            analysis_result=None,
            errors=errors if errors else None,
            warnings=warnings if warnings else None
        )
