"""情绪指标计算模块

根据市场原始数据计算三条情绪指标线：
- 大盘系数 = 上涨家数 / 20
- 超短情绪 = 涨停数 + (新增百日新高 / 2) + (昨日涨停表现 * 10)
- 亏钱效应 = (炸板率 * 100) + (跌停数 + 大幅回撤家数) * 2

Requirements: 1.1, 1.2, 1.3, 1.5
"""

from typing import List

from .models import DailySentiment, MarketDayData, SentimentIndicators


class SentimentCalculator:
    """情绪指标计算器
    
    提供静态方法计算三条情绪指标线，以及计算完整的15日情绪数据。
    所有计算方法都是确定性的，便于测试和验证。
    """

    @staticmethod
    def calculate_market_coefficient(up_count: int) -> float:
        """计算大盘系数
        
        大盘系数反映市场整体强弱，计算公式：上涨家数 / 20
        
        Args:
            up_count: 上涨家数（非负整数）
            
        Returns:
            大盘系数（浮点数）
            
        Validates: Requirements 1.1
        
        Examples:
            >>> SentimentCalculator.calculate_market_coefficient(3316)
            165.8
            >>> SentimentCalculator.calculate_market_coefficient(0)
            0.0
        """
        return up_count / 20.0

    @staticmethod
    def calculate_ultra_short_sentiment(
        limit_up_count: int,
        new_100day_high_count: int,
        yesterday_limit_up_performance: float
    ) -> float:
        """计算超短情绪
        
        超短情绪反映市场短线赚钱效应，计算公式：
        涨停数 + (新增百日新高 / 2) + (昨日涨停表现 * 10)
        
        注意：昨日涨停表现已经是百分比格式（如2.3表示2.3%），所以乘以10而不是1000
        
        Args:
            limit_up_count: 涨停数（非负整数）
            new_100day_high_count: 新增百日新高个股家数（非负整数）
            yesterday_limit_up_performance: 昨日涨停今日表现（百分比，如2.3表示2.3%）
            
        Returns:
            超短情绪（浮点数）
            
        Validates: Requirements 1.2
        
        Examples:
            >>> SentimentCalculator.calculate_ultra_short_sentiment(52, 28, 2.3)
            89.0
            >>> SentimentCalculator.calculate_ultra_short_sentiment(0, 0, 0.0)
            0.0
        """
        return limit_up_count + (new_100day_high_count / 2.0) + (yesterday_limit_up_performance * 10.0)

    @staticmethod
    def calculate_loss_effect(
        blown_limit_up_rate: float,
        limit_down_count: int,
        large_pullback_count: int
    ) -> float:
        """计算亏钱效应
        
        亏钱效应反映市场风险程度，计算公式：
        (炸板率 * 100) + (跌停数 + 大幅回撤家数) * 2
        
        Args:
            blown_limit_up_rate: 炸板率（0-1之间的浮点数，如0.152表示15.2%）
            limit_down_count: 跌停数（非负整数）
            large_pullback_count: 大幅回撤家数（非负整数）
            
        Returns:
            亏钱效应（浮点数）
            
        Validates: Requirements 1.3
        
        Examples:
            >>> SentimentCalculator.calculate_loss_effect(0.152, 8, 45)
            121.2
            >>> SentimentCalculator.calculate_loss_effect(0.0, 0, 0)
            0.0
        """
        return (blown_limit_up_rate * 100.0) + (limit_down_count + large_pullback_count) * 2.0

    def calculate_all_indicators(
        self, 
        data_list: List[MarketDayData]
    ) -> SentimentIndicators:
        """计算所有指标
        
        对输入的市场数据列表（通常为15个交易日）计算三条情绪指标线。
        
        Args:
            data_list: 市场数据列表，按日期升序排列
            
        Returns:
            SentimentIndicators对象，包含三条线的数据
            
        Raises:
            ValueError: 如果data_list为空
            
        Validates: Requirements 1.5
        
        Examples:
            >>> calculator = SentimentCalculator()
            >>> data = [MarketDayData(...), ...]  # 15个交易日数据
            >>> indicators = calculator.calculate_all_indicators(data)
            >>> len(indicators.daily_sentiments)
            15
        """
        if not data_list:
            raise ValueError("市场数据列表不能为空")
        
        daily_sentiments = []
        
        for market_data in data_list:
            # 计算三条指标线
            market_coefficient = self.calculate_market_coefficient(
                market_data.up_count
            )
            
            ultra_short_sentiment = self.calculate_ultra_short_sentiment(
                market_data.limit_up_count,
                market_data.new_100day_high_count,
                market_data.yesterday_limit_up_performance
            )
            
            loss_effect = self.calculate_loss_effect(
                market_data.blown_limit_up_rate,
                market_data.limit_down_count,
                market_data.large_pullback_count
            )
            
            # 创建单日情绪指标
            daily_sentiment = DailySentiment(
                trading_date=market_data.trading_date,
                market_coefficient=market_coefficient,
                ultra_short_sentiment=ultra_short_sentiment,
                loss_effect=loss_effect
            )
            
            daily_sentiments.append(daily_sentiment)
        
        return SentimentIndicators(daily_sentiments=daily_sentiments)

    @staticmethod
    def calculate_change_pct(current: float, previous: float) -> float:
        """计算环比变化百分比
        
        计算当前值相对于前一个值的变化百分比。
        
        Args:
            current: 当前值
            previous: 前一个值
            
        Returns:
            环比变化百分比（如果previous为0，返回0.0）
            
        Examples:
            >>> SentimentCalculator.calculate_change_pct(168.3, 165.8)
            1.5078431372549019
            >>> SentimentCalculator.calculate_change_pct(100.0, 0.0)
            0.0
        """
        if previous == 0:
            return 0.0
        return (current - previous) / previous * 100.0
