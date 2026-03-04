"""LLM提示词构建引擎

负责加载提示词模板、渲染模板变量、格式化数据表格等功能。

Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

from .models import MarketDayData, SentimentIndicators


class PromptEngine:
    """提示词构建引擎
    
    提供加载模板、渲染变量、格式化数据等功能，用于构建高质量的LLM提示词。
    
    Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8
    """
    
    def __init__(self, template_dir: str = "prompts/sentiment/"):
        """初始化提示词引擎
        
        Args:
            template_dir: 提示词模板目录路径
        """
        self.template_dir = Path(template_dir)
        self._system_prompt: Optional[str] = None
        self._analysis_template: Optional[str] = None
        self._examples: Optional[List[Dict]] = None
    
    def load_template(self, template_name: str) -> str:
        """加载提示词模板
        
        Args:
            template_name: 模板文件名（如 'system.txt', 'analysis.txt'）
            
        Returns:
            模板内容字符串
            
        Raises:
            FileNotFoundError: 模板文件不存在
        """
        template_path = self.template_dir / template_name
        
        if not template_path.exists():
            raise FileNotFoundError(f"模板文件不存在: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def get_system_prompt(self) -> str:
        """获取系统提示词
        
        Returns:
            系统提示词内容
            
        Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5
        """
        if self._system_prompt is None:
            self._system_prompt = self.load_template('system.txt')
        return self._system_prompt
    
    def get_analysis_template(self) -> str:
        """获取分析提示词模板
        
        Returns:
            分析提示词模板内容
        """
        if self._analysis_template is None:
            self._analysis_template = self.load_template('analysis.txt')
        return self._analysis_template
    
    def load_examples(self) -> List[Dict]:
        """加载Few-shot示例
        
        Returns:
            示例列表
            
        Validates: Requirements 6.7
        """
        if self._examples is None:
            examples_dir = self.template_dir / 'examples'
            self._examples = []
            
            if examples_dir.exists():
                for example_file in examples_dir.glob('*.json'):
                    with open(example_file, 'r', encoding='utf-8') as f:
                        example = json.load(f)
                        self._examples.append(example)
        
        return self._examples
    
    def render_template(self, template: str, variables: Dict[str, str]) -> str:
        """渲染模板变量
        
        使用简单的字符串替换渲染模板中的变量（{{variable_name}}格式）。
        
        Args:
            template: 模板字符串
            variables: 变量字典
            
        Returns:
            渲染后的字符串
        """
        result = template
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        return result
    
    def format_sentiment_data(
        self, 
        indicators: SentimentIndicators
    ) -> str:
        """格式化15日情绪数据表格
        
        将情绪指标数据格式化为Markdown表格。
        
        Args:
            indicators: 情绪指标数据
            
        Returns:
            格式化的Markdown表格字符串
            
        Validates: Requirements 6.6
        """
        lines = [
            "| 交易日期 | 大盘系数 | 超短情绪 | 亏钱效应 |",
            "|----------|----------|----------|----------|"
        ]
        
        for sentiment in indicators.daily_sentiments:
            line = (
                f"| {sentiment.trading_date} | "
                f"{sentiment.market_coefficient:.2f} | "
                f"{sentiment.ultra_short_sentiment:.2f} | "
                f"{sentiment.loss_effect:.2f} |"
            )
            lines.append(line)
        
        return "\n".join(lines)
    
    def format_latest_comparison(
        self, 
        indicators: SentimentIndicators
    ) -> str:
        """格式化最新日与昨日环比数据
        
        Args:
            indicators: 情绪指标数据
            
        Returns:
            格式化的环比数据字符串
            
        Validates: Requirements 6.6
        """
        latest = indicators.get_latest()
        previous = indicators.get_previous()
        
        if previous is None:
            return "（仅有一日数据，无法计算环比）"
        
        changes = indicators.calculate_change_pct()
        
        lines = [
            f"- 大盘系数：{latest.market_coefficient:.2f}（昨日{previous.market_coefficient:.2f}，环比{changes['market_coefficient_change']:+.2f}%）",
            f"- 超短情绪：{latest.ultra_short_sentiment:.2f}（昨日{previous.ultra_short_sentiment:.2f}，环比{changes['ultra_short_sentiment_change']:+.2f}%）",
            f"- 亏钱效应：{latest.loss_effect:.2f}（昨日{previous.loss_effect:.2f}，环比{changes['loss_effect_change']:+.2f}%）"
        ]
        
        return "\n".join(lines)
    
    def format_daily_market_details_table(
        self,
        market_data_list: List[MarketDayData]
    ) -> str:
        """格式化每日市场细节数据表格
        
        将每日市场数据格式化为Markdown表格，包含所有关键指标。
        
        Args:
            market_data_list: 市场数据列表
            
        Returns:
            格式化的Markdown表格字符串
        """
        lines = [
            "| 交易日期 | 指数涨幅 | 上涨家数 | 涨停数 | 最高板 | 炸板率 | 跌停数 | 百日新高 | 昨涨停今表现 |",
            "|----------|----------|----------|--------|--------|--------|--------|----------|--------------|"
        ]
        
        for data in market_data_list:
            line = (
                f"| {data.trading_date} | "
                f"{data.index_change:+.2f}% | "
                f"{data.up_count} | "
                f"{data.limit_up_count} | "
                f"{data.max_consecutive}连板 | "
                f"{data.blown_limit_up_rate*100:.1f}% | "
                f"{data.limit_down_count} | "
                f"{data.new_100day_high_count} | "
                f"{data.yesterday_limit_up_performance:+.2f}% |"
            )
            lines.append(line)
        
        return "\n".join(lines)
    
    def format_latest_market_details(
        self, 
        market_data: MarketDayData
    ) -> str:
        """格式化最后一日市场细节数据
        
        Args:
            market_data: 最后一日的市场数据
            
        Returns:
            格式化的市场细节字符串
        """
        # 格式化连板家数分布
        consecutive_str = ""
        if market_data.consecutive_limit_up:
            consecutive_parts = []
            for boards, count in sorted(market_data.consecutive_limit_up.items()):
                consecutive_parts.append(f"{boards}连板{count}家")
            consecutive_str = "、".join(consecutive_parts)
        else:
            consecutive_str = "无连板"
        
        lines = [
            f"- **指数涨幅**: {market_data.index_change:+.2f}%",
            f"- **全A涨幅**: {market_data.all_a_change:+.2f}%",
            f"- **上涨家数**: {market_data.up_count}",
            f"- **下跌家数**: {market_data.down_count}",
            f"- **涨停数**: {market_data.limit_up_count}",
            f"- **连板家数**: {consecutive_str}",
            f"- **最高板**: {market_data.max_consecutive}连板",
        ]
        
        # 添加最高板个股信息（如果有）
        if market_data.max_consecutive_stocks:
            lines.append(f"- **最高板个股**: {market_data.max_consecutive_stocks}")
        if market_data.max_consecutive_concepts:
            lines.append(f"- **最高板概念**: {market_data.max_consecutive_concepts}")
        
        lines.extend([
            f"- **昨日涨停今日表现**: 平均{market_data.yesterday_limit_up_performance:+.2f}%",
            f"- **新增百日新高个股**: {market_data.new_100day_high_count}家",
            f"- **跌停数**: {market_data.limit_down_count}家",
            f"- **炸板率**: {market_data.blown_limit_up_rate*100:.1f}%",
            f"- **炸板家数**: {market_data.blown_limit_up_count}家",
            f"- **大幅回撤家数**: {market_data.large_pullback_count}家",
            f"- **昨日断板今日表现**: 平均{market_data.yesterday_blown_performance:+.2f}%"
        ])
        
        return "\n".join(lines)
    
    def build_prompt(
        self,
        indicators: SentimentIndicators,
        market_data_list: List[MarketDayData]
    ) -> str:
        """构建完整的LLM提示词
        
        组合系统提示词、数据上下文、Few-shot示例，构建完整的提示词。
        
        Args:
            indicators: 情绪指标数据
            market_data_list: 市场原始数据列表
            
        Returns:
            完整的提示词字符串
            
        Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8
        """
        # 获取系统提示词
        system_prompt = self.get_system_prompt()
        
        # 获取分析模板
        analysis_template = self.get_analysis_template()
        
        # 准备模板变量
        latest_data = market_data_list[-1]
        variables = {
            'num_days': str(len(indicators.daily_sentiments)),
            'sentiment_data_table': self.format_sentiment_data(indicators),
            'latest_comparison': self.format_latest_comparison(indicators),
            'daily_market_details_table': self.format_daily_market_details_table(market_data_list),
            'latest_date': str(latest_data.trading_date),
            'latest_market_details': self.format_latest_market_details(latest_data)
        }
        
        # 渲染分析提示词
        analysis_prompt = self.render_template(analysis_template, variables)
        
        # 组合完整提示词
        full_prompt = f"{system_prompt}\n\n{analysis_prompt}"
        
        # 记录提示词长度（用于调试）
        import logging
        logger = logging.getLogger(__name__)
        prompt_length = len(full_prompt)
        prompt_tokens_estimate = prompt_length // 2  # 粗略估算token数（中文约2字符=1token）
        logger.info(f"提示词长度: {prompt_length} 字符, 估算约 {prompt_tokens_estimate} tokens")
        
        # 可选：添加Few-shot示例
        # examples = self.load_examples()
        # if examples:
        #     examples_text = "\n\n## 示例\n\n"
        #     for i, example in enumerate(examples, 1):
        #         examples_text += f"### 示例 {i}\n\n"
        #         examples_text += f"**输入数据**:\n{json.dumps(example['input'], ensure_ascii=False, indent=2)}\n\n"
        #         examples_text += f"**期望输出**:\n{json.dumps(example['output'], ensure_ascii=False, indent=2)}\n\n"
        #     full_prompt = f"{system_prompt}\n\n{examples_text}\n\n{analysis_prompt}"
        
        return full_prompt
