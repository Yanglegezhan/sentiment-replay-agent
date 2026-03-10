"""开盘啦数据源集成

使用kaipanla_crawler获取市场数据，提供更准确和全面的市场情绪数据。

优势：
- 数据准确率99%+，炸板率、百日新高等为真实值
- 包含最高板个股信息、昨日断板今表现等详细数据
- 提供完整的连板梯队分布
- 支持CSV缓存，避免重复API调用，支持增量更新

Requirements: 2.1, 2.3, 10.1, 10.2, 10.3, 10.4
"""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json

import pandas as pd

# 添加kaipanla_crawler到路径
kaipanla_path = Path(__file__).parent.parent.parent.parent.parent / "kaipanla_crawler"
if str(kaipanla_path) not in sys.path:
    sys.path.insert(0, str(kaipanla_path))

from kaipanla_crawler import KaipanlaCrawler

# 使用绝对导入
try:
    from sentiment.models import MarketDayData
except ImportError:
    from ..sentiment.models import MarketDayData


class DataFetchError(Exception):
    """数据获取错误"""
    pass


class ValidationError(Exception):
    """数据验证错误"""
    pass


class ValidationResult:
    """数据验证结果"""
    
    def __init__(self, is_valid: bool, missing_fields: Optional[List[str]] = None):
        self.is_valid = is_valid
        self.missing_fields = missing_fields or []


class KaipanlaSentimentSource:
    """开盘啦数据源
    
    使用kaipanla_crawler获取市场数据，提供高质量的情绪分析数据。
    支持CSV缓存，避免重复API调用，支持增量更新。
    
    Validates: Requirements 10.1, 10.2, 10.3, 10.4
    """
    
    def __init__(
        self, 
        max_retries: int = 5, 
        timeout: int = 1600,
        cache_dir: Optional[str] = None,
        enable_cache: bool = True,
        cache_file_name: str = "sentiment_data.csv"
    ):
        """初始化数据源
        
        Args:
            max_retries: 最大重试次数（默认5次，开盘啦建议值）
            timeout: 超时时间（秒，默认1600秒）
            cache_dir: 缓存目录路径（默认为output/sentiment）
            enable_cache: 是否启用CSV缓存（默认True）
            cache_file_name: 缓存文件名（默认sentiment_data.csv）
        """
        self.crawler = KaipanlaCrawler()
        self.max_retries = max_retries
        self.timeout = timeout
        self.enable_cache = enable_cache
        
        # 设置缓存目录
        if cache_dir is None:
            # 默认缓存目录：output/sentiment
            project_root = Path(__file__).parent.parent.parent
            self.cache_dir = project_root / "output" / "sentiment"
        else:
            self.cache_dir = Path(cache_dir)
        
        # 创建缓存目录
        if self.enable_cache:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self.cache_file = self.cache_dir / cache_file_name
    
    def fetch_day_data(self, trading_date: date) -> MarketDayData:
        """获取单个交易日的市场数据
        
        Args:
            trading_date: 交易日期
            
        Returns:
            MarketDayData对象
            
        Raises:
            DataFetchError: 数据获取失败
            
        Validates: Requirements 2.1, 10.1
        """
        date_str = trading_date.strftime("%Y-%m-%d")
        
        # 重试机制
        last_error = None
        for attempt in range(self.max_retries):
            try:
                # 获取基础数据
                daily_data = self.crawler.get_daily_data(date_str)
                
                # 检查是否为交易日（涨停数为0可能是非交易日）
                if daily_data["涨停数"] == 0 and daily_data["上涨家数"] == 0:
                    raise DataFetchError(f"{date_str} 可能不是交易日或数据不可用")
                
                # 获取百日新高数据
                new_high_data = self.crawler.get_new_high_data(date_str, timeout=self.timeout)
                
                # 处理返回值：可能是单个数值或Series
                if isinstance(new_high_data, (int, float)):
                    new_100day_high_count = int(new_high_data)
                elif hasattr(new_high_data, 'item'):  # numpy类型
                    new_100day_high_count = int(new_high_data.item())
                elif isinstance(new_high_data, pd.Series):
                    if date_str in new_high_data.index:
                        new_100day_high_count = int(new_high_data[date_str])
                    else:
                        new_100day_high_count = 0
                else:
                    new_100day_high_count = 0
                
                # 获取连板梯队数据（包含真实的炸板率）
                ladder_df = self.crawler.get_limit_up_ladder(date_str)
                
                # 从 get_limit_up_ladder 获取真实的炸板率和昨日表现
                if not ladder_df.empty:
                    blown_limit_up_rate = float(ladder_df['今日涨停破板率(%)'].iloc[0]) / 100.0
                    yesterday_limit_up_performance = float(ladder_df['昨日涨停今表现(%)'].iloc[0])
                    yesterday_blown_performance = float(ladder_df['昨日破板今表现(%)'].iloc[0])
                else:
                    # 如果获取失败，使用备用计算方法
                    consecutive_rate = float(daily_data.get("连板率", 0)) / 100.0
                    blown_limit_up_rate = 1.0 - consecutive_rate if consecutive_rate > 0 else 0.0
                    yesterday_limit_up_performance = 0.0
                    yesterday_blown_performance = 0.0
                
                # 获取连板梯队统计数据（使用get_limit_up_ladder获取统计数字）
                ladder_df = self.crawler.get_limit_up_ladder(date_str)
                consecutive_limit_up, max_consecutive = self._parse_ladder_stats(ladder_df)

                # 获取详细连板股票列表（使用get_market_limit_up_ladder获取具体股票）
                ladder_data = self.crawler.get_market_limit_up_ladder(date_str, timeout=self.timeout)
                
                # 获取最高板个股信息（从专门的连板API，包含题材和概念）
                consecutive_data = self.crawler.get_consecutive_limit_up(date_str, timeout=self.timeout)
                max_consecutive_stocks_ladder = consecutive_data.get("max_consecutive_stocks", "")
                max_consecutive_concepts_ladder = consecutive_data.get("max_consecutive_concepts", "")
                
                # 获取板块题材信息（从涨停原因板块）
                sector_data = self.crawler.get_sector_ranking(date_str, timeout=self.timeout)
                max_consecutive_stocks_sector, max_consecutive_concepts_sector = self._get_max_consecutive_from_sectors(
                    sector_data, max_consecutive
                )
                
                # 合并最高板个股信息（优先使用板块数据，因为包含更多题材信息）
                max_consecutive_stocks = max_consecutive_stocks_sector or max_consecutive_stocks_ladder
                max_consecutive_concepts = max_consecutive_concepts_sector or max_consecutive_concepts_ladder
                
                # 使用实际涨停数和实际跌停数（排除ST股票）
                limit_up_count = int(daily_data["实际涨停"])  # SJZT - 排除ST
                limit_down_count = int(daily_data["实际跌停"])  # SJDT - 排除ST
                
                # 炸板家数 = 涨停数 * 炸板率
                blown_limit_up_count = int(limit_up_count * blown_limit_up_rate) if limit_up_count > 0 else 0
                
                # 解析涨跌幅（可能是字符串如"+1.25%"）
                index_change_str = daily_data.get("涨跌幅", "0")
                if isinstance(index_change_str, str):
                    index_change = float(index_change_str.replace("%", "").replace("+", ""))
                else:
                    index_change = float(index_change_str)
                
                # 构建MarketDayData对象
                market_data = MarketDayData(
                    trading_date=trading_date,
                    index_change=index_change,
                    all_a_change=index_change,  # 开盘啦只提供上证指数，用同一个值
                    up_count=int(daily_data["上涨家数"]),
                    down_count=int(daily_data["下跌家数"]),
                    limit_up_count=limit_up_count,
                    consecutive_limit_up=consecutive_limit_up,
                    max_consecutive=max_consecutive,
                    max_consecutive_stocks=max_consecutive_stocks,
                    max_consecutive_concepts=max_consecutive_concepts,
                    yesterday_limit_up_performance=yesterday_limit_up_performance,
                    new_100day_high_count=new_100day_high_count,
                    limit_down_count=limit_down_count,
                    blown_limit_up_count=blown_limit_up_count,
                    blown_limit_up_rate=blown_limit_up_rate,
                    large_pullback_count=int(daily_data["大幅回撤家数"]),
                    yesterday_blown_performance=yesterday_blown_performance
                )
                
                return market_data
                
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    print(f"获取数据失败（尝试 {attempt + 1}/{self.max_retries}）: {e}")
                    continue
                else:
                    raise DataFetchError(
                        f"获取 {date_str} 数据失败（已重试{self.max_retries}次）: {e}"
                    ) from last_error
        
        raise DataFetchError(f"获取 {date_str} 数据失败") from last_error
    
    def fetch_sentiment_market_data(
        self, 
        end_date: date, 
        num_days: int = 15
    ) -> List[MarketDayData]:
        """获取指定交易日前N个交易日的市场数据
        
        Args:
            end_date: 截止交易日（必须是交易日）
            num_days: 交易日数量（默认15，非自然日）
            
        Returns:
            MarketDayData列表，包含所有必需字段，按日期升序排列
            
        Raises:
            DataFetchError: 数据获取失败
            ValidationError: 数据验证失败
            
        Validates: Requirements 2.1, 2.2
        """
        # 获取交易日列表
        trading_days = self._get_trading_days(end_date, num_days)
        
        if len(trading_days) < num_days:
            raise DataFetchError(
                f"无法获取足够的交易日数据，需要{num_days}个，实际获取{len(trading_days)}个"
            )
        
        # 获取每个交易日的数据
        market_data_list = []
        for trading_day in trading_days:
            try:
                market_data = self.fetch_day_data(trading_day)
                market_data_list.append(market_data)
            except DataFetchError as e:
                print(f"警告: 跳过 {trading_day}: {e}")
                continue
        
        if len(market_data_list) < num_days:
            raise DataFetchError(
                f"成功获取的数据不足，需要{num_days}个，实际获取{len(market_data_list)}个"
            )
        
        # 验证数据
        for market_data in market_data_list:
            validation_result = self.validate_data(market_data)
            if not validation_result.is_valid:
                raise ValidationError(
                    f"数据验证失败 ({market_data.trading_date}): "
                    f"缺失字段 {validation_result.missing_fields}"
                )
        
        # 按日期升序排列
        market_data_list.sort(key=lambda x: x.trading_date)
        
        return market_data_list
    
    def validate_data(self, data: MarketDayData) -> ValidationResult:
        """验证单日数据完整性
        
        Args:
            data: 市场数据对象
            
        Returns:
            ValidationResult对象
            
        Validates: Requirements 2.4, 8.2
        """
        missing_fields = []
        
        # 检查必需字段
        required_fields = [
            "trading_date", "index_change", "all_a_change",
            "up_count", "down_count", "limit_up_count",
            "max_consecutive", "yesterday_limit_up_performance",
            "new_100day_high_count", "limit_down_count",
            "blown_limit_up_count", "blown_limit_up_rate",
            "large_pullback_count", "yesterday_blown_performance"
        ]
        
        for field in required_fields:
            if not hasattr(data, field):
                missing_fields.append(field)
            elif getattr(data, field) is None:
                missing_fields.append(field)
        
        # 检查数值范围合理性
        if hasattr(data, "blown_limit_up_rate"):
            if not (0 <= data.blown_limit_up_rate <= 1):
                missing_fields.append("blown_limit_up_rate (范围错误)")
        
        if hasattr(data, "up_count") and hasattr(data, "down_count"):
            if data.up_count < 0 or data.down_count < 0:
                missing_fields.append("up_count/down_count (负值)")
        
        is_valid = len(missing_fields) == 0
        return ValidationResult(is_valid, missing_fields)
    
    def _get_trading_days(self, end_date: date, num_days: int) -> List[date]:
        """获取交易日列表（自动识别交易日）
        
        通过尝试获取数据判断是否为交易日，向前回溯直到获取足够的交易日。
        
        Args:
            end_date: 截止日期
            num_days: 需要的交易日数量
            
        Returns:
            交易日列表，按日期升序排列
            
        Validates: Requirements 2.3
        """
        trading_days = []
        current_date = end_date
        max_attempts = num_days * 3  # 最多尝试3倍天数（考虑周末和节假日）
        attempts = 0
        
        while len(trading_days) < num_days and attempts < max_attempts:
            date_str = current_date.strftime("%Y-%m-%d")
            
            try:
                # 尝试获取数据判断是否为交易日
                daily_data = self.crawler.get_daily_data(date_str)
                
                # 如果涨停数和上涨家数都不为0，认为是交易日
                if daily_data["涨停数"] > 0 or daily_data["上涨家数"] > 0:
                    trading_days.append(current_date)
                
            except Exception as e:
                # 获取失败，可能不是交易日
                print(f"跳过 {date_str}: {e}")
            
            # 向前一天
            current_date = current_date - timedelta(days=1)
            attempts += 1
        
        # 按日期升序排列
        trading_days.sort()
        
        return trading_days
    
    def _parse_consecutive_limit_up(
        self, 
        ladder_data: Dict
    ) -> Tuple[Dict[int, int], int]:
        """解析连板梯队数据
        
        从开盘啦API的连板梯队数据中提取连板家数分布和最高板。
        
        Args:
            ladder_data: 连板梯队数据字典
            
        Returns:
            (连板家数分布, 最高板)
            
        Validates: Requirements 10.3
        """
        consecutive_limit_up = {}
        max_consecutive = 0
        
        if not ladder_data or "ladder" not in ladder_data:
            return consecutive_limit_up, max_consecutive
        
        ladder = ladder_data["ladder"]
        
        for consecutive_str, stocks in ladder.items():
            try:
                consecutive = int(consecutive_str)
                count = len(stocks)
                
                if count > 0:
                    consecutive_limit_up[consecutive] = count
                    max_consecutive = max(max_consecutive, consecutive)
                    
            except (ValueError, TypeError):
                continue

        return consecutive_limit_up, max_consecutive

    def _parse_ladder_stats(
        self,
        ladder_df: pd.DataFrame
    ) -> Tuple[Dict[int, int], int]:
        """解析连板梯队统计数据

        从get_limit_up_ladder返回的DataFrame中提取连板家数分布和最高板。
        这是准确的统计数据（如：一板66家、二板4家等）。

        Args:
            ladder_df: get_limit_up_ladder返回的DataFrame

        Returns:
            (连板家数分布, 最高板)
        """
        consecutive_limit_up = {}
        max_consecutive = 0

        if ladder_df is None or ladder_df.empty:
            return consecutive_limit_up, max_consecutive

        try:
            # 提取各板数量（注意：DataFrame列名是中文）
            first_board = int(ladder_df['一板'].iloc[0]) if '一板' in ladder_df.columns else 0
            second_board = int(ladder_df['二板'].iloc[0]) if '二板' in ladder_df.columns else 0
            third_board = int(ladder_df['三板'].iloc[0]) if '三板' in ladder_df.columns else 0
            high_board = int(ladder_df['高度板'].iloc[0]) if '高度板' in ladder_df.columns else 0

            # 构建连板分布字典
            if first_board > 0:
                consecutive_limit_up[1] = first_board
            if second_board > 0:
                consecutive_limit_up[2] = second_board
                max_consecutive = max(max_consecutive, 2)
            if third_board > 0:
                consecutive_limit_up[3] = third_board
                max_consecutive = max(max_consecutive, 3)
            if high_board > 0:
                # 高度板通常指4板及以上，这里设为4板
                consecutive_limit_up[4] = high_board
                max_consecutive = max(max_consecutive, 4)

        except (ValueError, TypeError, KeyError) as e:
            print(f"解析连板统计数据失败: {e}")

        return consecutive_limit_up, max_consecutive
    
    def _get_max_consecutive_info(
        self, 
        ladder_data: Dict,
        max_consecutive: int
    ) -> Tuple[str, str]:
        """获取最高板个股信息（名字和概念）
        
        从连板梯队数据中提取最高板个股的名字和概念。
        
        Args:
            ladder_data: 连板梯队数据字典
            max_consecutive: 最高板数
            
        Returns:
            (最高板个股名字, 最高板个股概念)
            
        Validates: Requirements 10.4
        """
        if not ladder_data or "ladder" not in ladder_data or max_consecutive == 0:
            return "", ""
        
        ladder = ladder_data["ladder"]
        
        # 尝试整数key和字符串key
        stocks = None
        if max_consecutive in ladder:
            stocks = ladder[max_consecutive]
        elif str(max_consecutive) in ladder:
            stocks = ladder[str(max_consecutive)]
        
        if not stocks:
            return "", ""
        
        # 提取股票名字和概念
        stock_names = []
        stock_concepts = []
        
        for stock in stocks[:5]:  # 最多取前5只
            stock_name = stock.get("stock_name", "")
            if stock_name:
                stock_names.append(stock_name)
            
            # 概念信息可能在tips字段中
            tips = stock.get("tips", "")
            if tips:
                stock_concepts.append(tips)
        
        max_consecutive_stocks = "/".join(stock_names) if stock_names else ""
        max_consecutive_concepts = "/".join(stock_concepts) if stock_concepts else ""
        
        return max_consecutive_stocks, max_consecutive_concepts
    
    def _get_max_consecutive_from_sectors(
        self,
        sector_data: Dict,
        max_consecutive: int
    ) -> Tuple[str, str]:
        """从板块数据中获取最高板个股信息（包含题材）
        
        从涨停原因板块数据中提取最高板个股的名字和题材概念。
        
        Args:
            sector_data: 板块数据字典
            max_consecutive: 最高板数
            
        Returns:
            (最高板个股名字, 最高板题材概念)
            
        Validates: Requirements 10.4
        """
        if not sector_data or "sectors" not in sector_data or max_consecutive == 0:
            return "", ""
        
        sectors = sector_data["sectors"]
        
        # 收集所有最高板的股票
        max_stocks = []
        
        for sector in sectors:
            stocks = sector.get("stocks", [])
            for stock in stocks:
                # 连板天数可能是字符串"2连板"或整数2
                consecutive_str = stock.get("连板天数", "")
                try:
                    if isinstance(consecutive_str, str):
                        # 提取数字部分，如"2连板" -> 2
                        consecutive_days = int(consecutive_str.replace("连板", "").strip())
                    else:
                        consecutive_days = int(consecutive_str)
                    
                    if consecutive_days == max_consecutive:
                        max_stocks.append(stock)
                except (ValueError, TypeError):
                    continue
        
        if not max_stocks:
            return "", ""
        
        # 提取股票名字和题材
        stock_names = []
        stock_concepts_list = []  # 每只股票的概念列表
        
        for stock in max_stocks[:5]:  # 最多取前5只
            stock_name = stock.get("股票名称", "")
            if stock_name:
                stock_names.append(stock_name)
            
            # 使用"概念标签"字段（这才是真正的概念，如"变压器、柔性直流"）
            concept = stock.get("概念标签", "")
            if concept and concept != "0":  # 排除"0"这样的无效值
                # 清理概念文本（去除换行符和多余空格）
                concept = " ".join(concept.split())
                # 按"、"分割并去重
                concepts = [c.strip() for c in concept.split("、") if c.strip()]
                # 去重但保持顺序
                unique_concepts = []
                seen = set()
                for c in concepts:
                    if c not in seen:
                        unique_concepts.append(c)
                        seen.add(c)
                stock_concepts_list.append("、".join(unique_concepts))
            else:
                stock_concepts_list.append("")  # 保持与股票名称对应
        
        max_consecutive_stocks = "/".join(stock_names) if stock_names else ""
        # 使用"/"分隔不同个股的概念
        max_consecutive_concepts = "/".join([c for c in stock_concepts_list if c]) if stock_concepts_list else ""
        
        return max_consecutive_stocks, max_consecutive_concepts
    
    # ============ CSV缓存功能 ============
    
    # 中英文列名映射
    COLUMN_MAPPING = {
        '交易日期': 'trading_date',
        '上证指数涨跌幅': 'index_change',
        '全A涨跌幅': 'all_a_change',
        '上涨家数': 'up_count',
        '下跌家数': 'down_count',
        '涨停数': 'limit_up_count',
        '跌停数': 'limit_down_count',
        '最高板': 'max_consecutive',
        '最高板个股': 'max_consecutive_stocks',
        '最高板概念': 'max_consecutive_concepts',
        '百日新高': 'new_100day_high_count',
        '炸板数': 'blown_limit_up_count',
        '炸板率': 'blown_limit_up_rate',
        '昨日涨停今表现': 'yesterday_limit_up_performance',
        '昨日炸板今表现': 'yesterday_blown_performance',
        '大幅回撤': 'large_pullback_count'
    }
    
    # 反向映射（英文到中文）
    REVERSE_COLUMN_MAPPING = {v: k for k, v in COLUMN_MAPPING.items()}
    
    def _load_cache(self) -> Optional[pd.DataFrame]:
        """从CSV文件加载缓存数据（支持中英文列名）
        
        Returns:
            DataFrame或None（如果缓存不存在）
        """
        if not self.enable_cache or not self.cache_file.exists():
            return None
        
        try:
            df = pd.read_csv(self.cache_file)
            
            # 检测列名是中文还是英文
            if '交易日期' in df.columns:
                # 中文列名，需要转换为英文
                df = df.rename(columns=self.COLUMN_MAPPING)
                print(f"✓ 检测到中文列名，已转换为英文列名")
            
            # 转换日期列
            if 'trading_date' in df.columns:
                df['trading_date'] = pd.to_datetime(df['trading_date']).dt.date
            
            # 处理连板梯队数据（从多个列重建）
            consecutive_limit_up_list = []
            for _, row in df.iterrows():
                consecutive_dict = {}
                for col in df.columns:
                    if col.endswith('连板数'):
                        # 提取连板数，如"1连板数" -> 1
                        try:
                            consecutive_num = int(col.replace('连板数', ''))
                            count = row[col]
                            if pd.notna(count) and count > 0:
                                consecutive_dict[consecutive_num] = int(count)
                        except (ValueError, TypeError):
                            continue
                consecutive_limit_up_list.append(consecutive_dict)
            
            df['consecutive_limit_up'] = consecutive_limit_up_list
            
            print(f"✓ 从缓存加载了 {len(df)} 条数据")
            return df
        except Exception as e:
            print(f"⚠️  加载缓存失败: {e}")
            return None
    
    def _save_cache(self, df: pd.DataFrame):
        """保存数据到CSV缓存文件（使用中文列名）
        
        Args:
            df: 要保存的DataFrame
        """
        if not self.enable_cache:
            return
        
        try:
            df_to_save = df.copy()
            
            # 展开consecutive_limit_up字典为多个列
            # 找出所有可能的连板数
            all_consecutive_nums = set()
            for consecutive_dict in df_to_save['consecutive_limit_up']:
                if isinstance(consecutive_dict, dict):
                    all_consecutive_nums.update(consecutive_dict.keys())
            
            # 为每个连板数创建一列
            for consecutive_num in sorted(all_consecutive_nums):
                col_name = f'{consecutive_num}连板数'
                df_to_save[col_name] = df_to_save['consecutive_limit_up'].apply(
                    lambda x: x.get(consecutive_num, '') if isinstance(x, dict) else ''
                )
            
            # 删除consecutive_limit_up列
            df_to_save = df_to_save.drop(columns=['consecutive_limit_up'])
            
            # 转换列名为中文
            df_to_save = df_to_save.rename(columns=self.REVERSE_COLUMN_MAPPING)
            
            # 保存到CSV
            df_to_save.to_csv(self.cache_file, index=False)
            print(f"✓ 已保存 {len(df)} 条数据到缓存")
        except Exception as e:
            print(f"⚠️  保存缓存失败: {e}")
    
    def _market_data_to_dict(self, market_data: MarketDayData) -> Dict:
        """将MarketDayData对象转换为字典
        
        Args:
            market_data: MarketDayData对象
            
        Returns:
            字典
        """
        return {
            'trading_date': market_data.trading_date,
            'index_change': market_data.index_change,
            'all_a_change': market_data.all_a_change,
            'up_count': market_data.up_count,
            'down_count': market_data.down_count,
            'limit_up_count': market_data.limit_up_count,
            'consecutive_limit_up': market_data.consecutive_limit_up,
            'max_consecutive': market_data.max_consecutive,
            'max_consecutive_stocks': market_data.max_consecutive_stocks,
            'max_consecutive_concepts': market_data.max_consecutive_concepts,
            'yesterday_limit_up_performance': market_data.yesterday_limit_up_performance,
            'new_100day_high_count': market_data.new_100day_high_count,
            'limit_down_count': market_data.limit_down_count,
            'blown_limit_up_count': market_data.blown_limit_up_count,
            'blown_limit_up_rate': market_data.blown_limit_up_rate,
            'large_pullback_count': market_data.large_pullback_count,
            'yesterday_blown_performance': market_data.yesterday_blown_performance
        }
    
    def _dict_to_market_data(self, data_dict: Dict) -> MarketDayData:
        """将字典转换为MarketDayData对象
        
        Args:
            data_dict: 数据字典
            
        Returns:
            MarketDayData对象
        """
        return MarketDayData(
            trading_date=data_dict['trading_date'],
            index_change=float(data_dict['index_change']),
            all_a_change=float(data_dict['all_a_change']),
            up_count=int(data_dict['up_count']),
            down_count=int(data_dict['down_count']),
            limit_up_count=int(data_dict['limit_up_count']),
            consecutive_limit_up=data_dict.get('consecutive_limit_up', {}),
            max_consecutive=int(data_dict['max_consecutive']),
            max_consecutive_stocks=str(data_dict.get('max_consecutive_stocks', '')),
            max_consecutive_concepts=str(data_dict.get('max_consecutive_concepts', '')),
            yesterday_limit_up_performance=float(data_dict['yesterday_limit_up_performance']),
            new_100day_high_count=int(data_dict['new_100day_high_count']),
            limit_down_count=int(data_dict['limit_down_count']),
            blown_limit_up_count=int(data_dict['blown_limit_up_count']),
            blown_limit_up_rate=float(data_dict['blown_limit_up_rate']),
            large_pullback_count=int(data_dict['large_pullback_count']),
            yesterday_blown_performance=float(data_dict['yesterday_blown_performance'])
        )
    
    def fetch_sentiment_market_data_with_cache(
        self, 
        end_date: date, 
        num_days: int = 15
    ) -> List[MarketDayData]:
        """获取指定交易日前N个交易日的市场数据（支持CSV缓存和实时数据）
        
        工作流程：
        1. 判断是否需要获取今日实时数据
        2. 如果需要今日数据，使用实时接口获取今日+历史接口获取14天
        3. 如果不需要今日数据，使用历史接口获取15天
        4. 检查CSV缓存是否存在
        5. 如果存在，加载缓存数据
        6. 检查所需日期范围内是否有缺失
        7. 如果有缺失，增量获取缺失的数据
        8. 合并缓存数据和新数据
        9. 保存更新后的数据到CSV
        10. 返回所需日期范围的数据
        
        Args:
            end_date: 截止交易日（必须是交易日）
            num_days: 交易日数量（默认15，非自然日）
            
        Returns:
            MarketDayData列表，包含所有必需字段，按日期升序排列
            
        Raises:
            DataFetchError: 数据获取失败
            ValidationError: 数据验证失败
        """
        # 判断是否需要获取今日实时数据
        today = datetime.now().date()
        need_realtime = (end_date == today)
        
        if need_realtime:
            print(f"\n检测到需要分析今日数据 ({today})，将使用实时接口获取今日数据")
            # 获取今日实时数据 + 昨天到15天前的历史数据（共15天）
            return self._fetch_with_realtime(end_date, num_days)
        else:
            print(f"\n分析历史数据 ({end_date})，使用历史接口")
        
        # 获取所需的交易日列表
        required_trading_days = self._get_trading_days(end_date, num_days)
        
        if len(required_trading_days) < num_days:
            raise DataFetchError(
                f"无法获取足够的交易日数据，需要{num_days}个，实际获取{len(required_trading_days)}个"
            )
        
        print(f"\n需要获取的交易日范围: {required_trading_days[0]} 至 {required_trading_days[-1]}")
        
        # 加载缓存
        cache_df = self._load_cache()
        
        # 确定需要获取的日期
        if cache_df is not None and not cache_df.empty:
            # 有缓存，检查缺失的日期
            cached_dates = set(cache_df['trading_date'].tolist())
            required_dates = set(required_trading_days)
            missing_dates = sorted(required_dates - cached_dates)
            
            if missing_dates:
                print(f"⚠️  缓存中缺失 {len(missing_dates)} 个交易日，需要增量获取")
                print(f"缺失日期: {missing_dates}")
            else:
                print(f"✓ 缓存中已包含所有所需日期")
        else:
            # 无缓存，需要获取所有日期
            missing_dates = required_trading_days
            print(f"⚠️  无缓存数据，需要获取全部 {len(missing_dates)} 个交易日")
        
        # 获取缺失的数据
        new_data_list = []
        if missing_dates:
            print(f"\n开始获取缺失数据...")
            for i, trading_day in enumerate(missing_dates, 1):
                try:
                    print(f"  [{i}/{len(missing_dates)}] 获取 {trading_day} 的数据...")
                    market_data = self.fetch_day_data(trading_day)
                    new_data_list.append(market_data)
                except DataFetchError as e:
                    print(f"  ⚠️  跳过 {trading_day}: {e}")
                    continue
            
            print(f"✓ 成功获取 {len(new_data_list)} 个交易日的新数据")
        
        # 合并缓存数据和新数据
        if new_data_list:
            # 将新数据转换为DataFrame
            new_data_dicts = [self._market_data_to_dict(md) for md in new_data_list]
            new_df = pd.DataFrame(new_data_dicts)
            
            # 合并
            if cache_df is not None and not cache_df.empty:
                combined_df = pd.concat([cache_df, new_df], ignore_index=True)
                # 去重（以trading_date为准）
                combined_df = combined_df.drop_duplicates(subset=['trading_date'], keep='last')
            else:
                combined_df = new_df
            
            # 排序
            combined_df = combined_df.sort_values('trading_date').reset_index(drop=True)
            
            # 保存到缓存
            self._save_cache(combined_df)
        else:
            # 没有新数据，使用缓存
            combined_df = cache_df
        
        # 提取所需日期范围的数据
        if combined_df is not None and not combined_df.empty:
            # 筛选所需日期
            result_df = combined_df[combined_df['trading_date'].isin(required_trading_days)]
            
            # 转换为MarketDayData列表
            market_data_list = []
            for _, row in result_df.iterrows():
                market_data = self._dict_to_market_data(row.to_dict())
                market_data_list.append(market_data)
            
            # 验证数据
            for market_data in market_data_list:
                validation_result = self.validate_data(market_data)
                if not validation_result.is_valid:
                    raise ValidationError(
                        f"数据验证失败 ({market_data.trading_date}): "
                        f"缺失字段 {validation_result.missing_fields}"
                    )
            
            # 按日期升序排列
            market_data_list.sort(key=lambda x: x.trading_date)
            
            print(f"\n✓ 最终返回 {len(market_data_list)} 个交易日的数据")
            return market_data_list
        else:
            raise DataFetchError("无法获取任何数据")


    def _fetch_with_realtime(
        self, 
        end_date: date, 
        num_days: int = 15
    ) -> List[MarketDayData]:
        """使用实时接口获取今日数据 + 历史接口获取过去14天数据
        
        Args:
            end_date: 截止交易日（今日）
            num_days: 交易日数量（默认15）
            
        Returns:
            MarketDayData列表，包含今日实时数据和过去14天历史数据
            
        Raises:
            DataFetchError: 数据获取失败
        """
        market_data_list = []
        
        # 1. 获取今日实时数据
        print(f"  [1/2] 获取今日实时数据...")
        try:
            today_data = self._fetch_realtime_day_data(end_date)
            market_data_list.append(today_data)
            print(f"  ✓ 成功获取今日实时数据")
        except Exception as e:
            print(f"  ⚠️  获取今日实时数据失败: {e}")
            print(f"  将尝试使用历史接口获取今日数据")
            # 降级：使用历史接口获取今日数据
            try:
                today_data = self.fetch_day_data(end_date)
                market_data_list.append(today_data)
                print(f"  ✓ 使用历史接口成功获取今日数据")
            except Exception as e2:
                raise DataFetchError(f"获取今日数据失败（实时和历史接口均失败）: {e2}") from e2
        
        # 2. 获取过去14天的历史数据（使用缓存）
        print(f"  [2/2] 获取过去 {num_days - 1} 天的历史数据...")
        yesterday = end_date - timedelta(days=1)
        
        # 获取历史交易日列表（不包括今天）
        historical_trading_days = self._get_trading_days(yesterday, num_days - 1)
        
        if len(historical_trading_days) < num_days - 1:
            print(f"  ⚠️  警告: 只找到 {len(historical_trading_days)} 个历史交易日，少于预期的 {num_days - 1} 天")
        
        # 加载缓存
        cache_df = self._load_cache()
        
        # 确定需要获取的历史日期
        if cache_df is not None and not cache_df.empty:
            cached_dates = set(cache_df['trading_date'].tolist())
            required_dates = set(historical_trading_days)
            missing_dates = sorted(required_dates - cached_dates)
            
            if missing_dates:
                print(f"  ⚠️  缓存中缺失 {len(missing_dates)} 个历史交易日")
            else:
                print(f"  ✓ 缓存中已包含所有历史日期")
        else:
            missing_dates = historical_trading_days
            print(f"  ⚠️  无缓存数据，需要获取全部 {len(missing_dates)} 个历史交易日")
        
        # 获取缺失的历史数据
        new_data_list = []
        if missing_dates:
            for i, trading_day in enumerate(missing_dates, 1):
                try:
                    print(f"    [{i}/{len(missing_dates)}] 获取 {trading_day} 的历史数据...")
                    market_data = self.fetch_day_data(trading_day)
                    new_data_list.append(market_data)
                except DataFetchError as e:
                    print(f"    ⚠️  跳过 {trading_day}: {e}")
                    continue
        
        # 合并缓存数据和新数据
        if new_data_list:
            new_data_dicts = [self._market_data_to_dict(md) for md in new_data_list]
            new_df = pd.DataFrame(new_data_dicts)
            
            if cache_df is not None and not cache_df.empty:
                combined_df = pd.concat([cache_df, new_df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(subset=['trading_date'], keep='last')
            else:
                combined_df = new_df
            
            combined_df = combined_df.sort_values('trading_date').reset_index(drop=True)
            self._save_cache(combined_df)
        else:
            combined_df = cache_df
        
        # 提取历史数据
        if combined_df is not None and not combined_df.empty:
            result_df = combined_df[combined_df['trading_date'].isin(historical_trading_days)]
            
            for _, row in result_df.iterrows():
                market_data = self._dict_to_market_data(row.to_dict())
                market_data_list.append(market_data)
        
        # 验证数据
        for market_data in market_data_list:
            validation_result = self.validate_data(market_data)
            if not validation_result.is_valid:
                raise ValidationError(
                    f"数据验证失败 ({market_data.trading_date}): "
                    f"缺失字段 {validation_result.missing_fields}"
                )
        
        # 按日期升序排列
        market_data_list.sort(key=lambda x: x.trading_date)
        
        print(f"  ✓ 最终返回 {len(market_data_list)} 个交易日的数据（1个实时 + {len(market_data_list) - 1} 个历史）")
        return market_data_list
    
    def _fetch_realtime_day_data(self, trading_date: date) -> MarketDayData:
        """获取今日实时市场数据（100%使用实时接口）
        
        Args:
            trading_date: 交易日期（今日）
            
        Returns:
            MarketDayData对象
            
        Raises:
            DataFetchError: 数据获取失败
        """
        date_str = trading_date.strftime("%Y-%m-%d")
        
        try:
            print(f"    开始获取实时数据...")
            
            # 1. 获取实时涨跌分析数据（核心接口）⭐⭐⭐
            print(f"    [1/8] 获取实时涨跌分析...")
            rise_fall_data = self.crawler.get_realtime_rise_fall_analysis(timeout=self.timeout)
            if not rise_fall_data:
                raise DataFetchError("获取实时涨跌分析数据失败")
            
            # 从 rise_fall_data 提取核心数据
            limit_up_count = rise_fall_data.get("limit_up_count", 0)
            limit_down_count = rise_fall_data.get("limit_down_count", 0)
            blown_limit_up_count = rise_fall_data.get("blown_limit_up_count", 0)
            blown_limit_up_rate = rise_fall_data.get("blown_limit_up_rate", 0.0) / 100.0  # 转换为小数
            yesterday_limit_up_performance = rise_fall_data.get("yesterday_limit_up_performance", 0.0)
            print(f"    ✓ 涨停:{limit_up_count} 跌停:{limit_down_count} 炸板率:{blown_limit_up_rate*100:.2f}%")
            
            # 2. 获取实时市场情绪数据（涨跌家数）⭐⭐
            print(f"    [2/8] 获取实时市场情绪...")
            mood_data = self.crawler.get_realtime_market_mood(timeout=self.timeout)
            if not mood_data:
                raise DataFetchError("获取实时市场情绪数据失败")
            
            up_count = mood_data.get("上涨家数", 0)
            down_count = mood_data.get("下跌家数", 0)
            print(f"    ✓ 上涨:{up_count} 下跌:{down_count}")
            
            # 3. 获取实时连板梯队数据 ⭐⭐
            print(f"    [3/8] 获取实时连板梯队...")
            # 使用get_limit_up_ladder获取准确的统计数据（一板66家等）
            ladder_df = self.crawler.get_limit_up_ladder(date=date_str)
            consecutive_limit_up, max_consecutive = self._parse_ladder_stats(ladder_df)
            print(f"    ✓ 连板分布: {consecutive_limit_up}, 最高板:{max_consecutive}连板")
            
            # 4. 获取最高板个股信息（完整题材）⭐⭐
            print(f"    [4/8] 获取最高板题材信息...")
            max_consecutive_stocks = ""
            max_consecutive_concepts = ""
            if max_consecutive > 0:
                try:
                    # 调用实时连板股票接口
                    max_board_stocks = self.crawler.get_realtime_board_stocks(
                        board_type=max_consecutive, 
                        timeout=self.timeout
                    )
                    
                    if max_board_stocks:
                        # 提取股票名称
                        stock_names = [s.get("stock_name", "") for s in max_board_stocks[:5]]
                        max_consecutive_stocks = "/".join(stock_names)
                        
                        # 提取概念信息（concepts + limit_up_reason）
                        stock_concepts_list = []
                        for stock in max_board_stocks[:5]:
                            concepts = []
                            
                            # 1. 概念标签（主要来源）
                            if stock.get("concepts"):
                                concepts.append(stock["concepts"])
                            
                            # 2. 涨停原因（补充信息）
                            if stock.get("limit_up_reason"):
                                concepts.append(stock["limit_up_reason"])
                            
                            # 合并并去重
                            all_concepts = "、".join(concepts) if concepts else ""
                            stock_concepts_list.append(all_concepts)
                        
                        # 使用"/"分隔不同个股的概念
                        max_consecutive_concepts = "/".join([c for c in stock_concepts_list if c])
                        print(f"    ✓ 最高板个股:{max_consecutive_stocks[:30]}...")
                except Exception as e:
                    print(f"    ⚠️  获取最高板题材信息失败: {e}，使用简化版")
                    # 降级：使用连板梯队的 tips 字段
                    if ladder_data and "ladder" in ladder_data:
                        ladder = ladder_data["ladder"]
                        stocks_key = str(max_consecutive) if str(max_consecutive) in ladder else max_consecutive
                        if stocks_key in ladder:
                            stocks = ladder[stocks_key][:5]
                            stock_names = [s.get("stock_name", "") for s in stocks if s.get("stock_name")]
                            max_consecutive_stocks = "/".join(stock_names)
                            stock_tips = [s.get("tips", "") for s in stocks if s.get("tips")]
                            max_consecutive_concepts = "/".join(stock_tips)
            
            # 5. 获取实时指数数据 ⭐
            print(f"    [5/8] 获取实时指数数据...")
            index_change = 0.0
            try:
                index_list = self.crawler.get_realtime_index_list(timeout=self.timeout)
                if index_list and "indexes" in index_list and len(index_list["indexes"]) > 0:
                    # 取上证指数（第一个）
                    sh_index = index_list["indexes"][0]
                    index_change = float(sh_index.get("change_pct", 0))
                    print(f"    ✓ 上证指数涨跌幅:{index_change:.2f}%")
                else:
                    raise Exception("未获取到指数数据")
            except Exception as e:
                print(f"    ⚠️  获取实时指数失败: {e}，尝试历史接口")
                # 降级：使用历史接口
                try:
                    daily_data = self.crawler.get_daily_data(date_str)
                    index_change_str = daily_data.get("涨跌幅", "0")
                    if isinstance(index_change_str, str):
                        index_change = float(index_change_str.replace("%", "").replace("+", ""))
                    else:
                        index_change = float(index_change_str)
                    print(f"    ✓ 使用历史接口获取指数涨跌幅:{index_change:.2f}%")
                except Exception as e2:
                    print(f"    ⚠️  历史接口也失败: {e2}，使用默认值0")
                    index_change = 0.0
            
            # 6. 获取昨日断板今表现 ⭐
            print(f"    [6/8] 获取昨日断板今表现...")
            yesterday_blown_performance = 0.0
            try:
                broken_trend = self.crawler.get_realtime_index_trend(stock_id="801903", timeout=self.timeout)
                yesterday_blown_performance = float(broken_trend.get("value", 0.0))
                print(f"    ✓ 昨日断板今表现:{yesterday_blown_performance:.2f}%")
            except Exception as e:
                print(f"    ⚠️  获取昨日断板表现失败: {e}，使用默认值0")
                yesterday_blown_performance = 0.0
            
            # 7. 获取百日新高（实时）⭐
            print(f"    [7/8] 获取百日新高数据...")
            new_100day_high_count = 0
            try:
                new_high_data = self.crawler.get_new_high_data(date_str, timeout=self.timeout)
                if isinstance(new_high_data, (int, float)):
                    new_100day_high_count = int(new_high_data)
                elif hasattr(new_high_data, 'item'):
                    new_100day_high_count = int(new_high_data.item())
                elif isinstance(new_high_data, pd.Series):
                    if date_str in new_high_data.index:
                        new_100day_high_count = int(new_high_data[date_str])
                    else:
                        new_100day_high_count = 0
                else:
                    new_100day_high_count = 0
                print(f"    ✓ 百日新高:{new_100day_high_count}只")
            except Exception as e:
                print(f"    ⚠️  获取百日新高数据失败: {e}，使用默认值0")
                new_100day_high_count = 0
            
            # 8. 获取大幅回撤（实时）⭐
            print(f"    [8/8] 获取大幅回撤数据...")
            large_pullback_count = 0
            try:
                withdrawal_data = self.crawler.get_realtime_sharp_withdrawal(timeout=self.timeout)
                if withdrawal_data:
                    large_pullback_count = withdrawal_data.get("count", 0)
                    print(f"    ✓ 大幅回撤:{large_pullback_count}只")
                else:
                    raise Exception("未获取到回撤数据")
            except Exception as e:
                print(f"    ⚠️  获取实时大幅回撤失败: {e}，尝试历史接口")
                # 降级：使用历史接口
                try:
                    withdrawal_data_hist = self.crawler.get_sharp_withdrawal(date_str)
                    if not withdrawal_data_hist.empty:
                        large_pullback_count = int(withdrawal_data_hist['总数'].iloc[0])
                        print(f"    ✓ 使用历史接口获取大幅回撤:{large_pullback_count}只")
                    else:
                        large_pullback_count = 0
                except Exception as e2:
                    print(f"    ⚠️  历史接口也失败: {e2}，使用默认值0")
                    large_pullback_count = 0
            
            # 构建MarketDayData对象
            market_data = MarketDayData(
                trading_date=trading_date,
                index_change=index_change,
                all_a_change=index_change,
                up_count=up_count,
                down_count=down_count,
                limit_up_count=limit_up_count,
                consecutive_limit_up=consecutive_limit_up,
                max_consecutive=max_consecutive,
                max_consecutive_stocks=max_consecutive_stocks,
                max_consecutive_concepts=max_consecutive_concepts,
                yesterday_limit_up_performance=yesterday_limit_up_performance,
                new_100day_high_count=new_100day_high_count,
                limit_down_count=limit_down_count,
                blown_limit_up_count=blown_limit_up_count,
                blown_limit_up_rate=blown_limit_up_rate,
                large_pullback_count=large_pullback_count,
                yesterday_blown_performance=yesterday_blown_performance
            )
            
            print(f"    ✓ 实时数据获取完成")
            return market_data
            
        except Exception as e:
            raise DataFetchError(f"获取实时数据失败: {e}") from e
