"""情绪分析命令行接口

提供命令行接口用于执行A股情绪分析，支持参数配置和进度显示。

Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6

使用示例:
    # 分析最新交易日，输出Markdown格式
    python sentiment_cli.py

    # 分析指定日期
    python sentiment_cli.py --date 2024-01-26

    # 输出PDF格式
    python sentiment_cli.py --format pdf

    # 输出所有格式
    python sentiment_cli.py --format all

    # 指定输出路径
    python sentiment_cli.py --output ./reports/sentiment_20240126.md

    # 指定配置文件
    python sentiment_cli.py --config ./config.yaml
"""

import argparse
import logging
import sys
import io
from datetime import datetime, date
from pathlib import Path
from typing import Optional

# 强制使用 UTF-8 编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 添加src目录到路径
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from llm.client import LLMClient
from llm.config_loader import load_config as load_llm_config
from sentiment.agent import SentimentAnalysisAgent
from sentiment.config_loader import load_sentiment_config


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sentiment_cli.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """解析命令行参数
    
    Returns:
        解析后的参数对象
        
    Validates: Requirements 11.1, 11.2, 11.3
    """
    parser = argparse.ArgumentParser(
        description='A股情绪分析Agent - 基于LLM的智能市场情绪分析工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s                                    # 分析最新交易日
  %(prog)s --date 2024-01-26                  # 分析指定日期
  %(prog)s --format pdf                       # 输出PDF格式
  %(prog)s --format all                       # 输出所有格式
  %(prog)s --output ./reports/report.md       # 指定输出路径
  %(prog)s --config ./config.yaml             # 指定配置文件
        """
    )
    
    parser.add_argument(
        '--date',
        type=str,
        default=None,
        help='分析日期 (格式: YYYY-MM-DD)，默认为最新交易日'
    )
    
    parser.add_argument(
        '--format',
        type=str,
        choices=['md', 'pdf', 'all'],
        default='md',
        help='输出格式: md (Markdown), pdf (PDF), all (所有格式)，默认为md'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='输出文件路径（可选），默认保存到output/sentiment/reports/'
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='配置文件路径（可选），默认使用config.yaml'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        default=True,
        help='显示详细执行进度（默认开启）'
    )
    
    parser.add_argument(
        '--quiet',
        action='store_true',
        default=False,
        help='静默模式，不显示进度信息'
    )
    
    return parser.parse_args()


def parse_date(date_str: Optional[str]) -> Optional[date]:
    """解析日期字符串
    
    Args:
        date_str: 日期字符串 (YYYY-MM-DD)
        
    Returns:
        date对象，如果为None则返回None
        
    Raises:
        ValueError: 日期格式错误
    """
    if date_str is None:
        return None
    
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError as e:
        raise ValueError(f"日期格式错误: {date_str}，请使用 YYYY-MM-DD 格式") from e


def validate_output_path(output_path: Optional[str], output_format: str) -> Optional[str]:
    """验证输出路径
    
    Args:
        output_path: 输出路径
        output_format: 输出格式
        
    Returns:
        验证后的输出路径
        
    Raises:
        ValueError: 输出路径格式错误
    """
    if output_path is None:
        return None
    
    path = Path(output_path)
    
    # 检查文件扩展名是否匹配格式
    if output_format == 'md' and not path.suffix == '.md':
        raise ValueError(f"输出格式为md，但文件扩展名为 {path.suffix}，请使用 .md 扩展名")
    elif output_format == 'pdf' and not path.suffix == '.pdf':
        raise ValueError(f"输出格式为pdf，但文件扩展名为 {path.suffix}，请使用 .pdf 扩展名")
    
    # 确保父目录存在
    if path.parent != Path('.'):
        path.parent.mkdir(parents=True, exist_ok=True)
    
    return str(path)


def run_analysis(
    analysis_date: Optional[date],
    output_format: str,
    output_path: Optional[str],
    config_path: Optional[str],
    verbose: bool
) -> int:
    """执行情绪分析
    
    Args:
        analysis_date: 分析日期
        output_format: 输出格式
        output_path: 输出路径
        config_path: 配置文件路径
        verbose: 是否显示详细进度
        
    Returns:
        退出码 (0: 成功, 非0: 失败)
        
    Validates: Requirements 11.4, 11.5, 11.6
    """
    try:
        # 显示开始信息
        if verbose:
            print("=" * 60)
            print("A股情绪分析Agent")
            print("=" * 60)
            if analysis_date:
                print(f"分析日期: {analysis_date.strftime('%Y-%m-%d')}")
            else:
                print("分析日期: 最新交易日")
            print(f"输出格式: {output_format}")
            if output_path:
                print(f"输出路径: {output_path}")
            print("=" * 60)
            print()
        
        # 加载配置
        if verbose:
            print("⚙️  正在加载配置...")
        
        try:
            llm_config = load_llm_config(config_path)
            sentiment_config = load_sentiment_config(config_path)
            
            # 覆盖verbose设置
            sentiment_config.verbose = verbose
            
            if verbose:
                print(f"   LLM提供商: {llm_config.provider}")
                print(f"   数据源: {sentiment_config.data_source_config.provider}")
                print(f"   分析天数: {sentiment_config.num_trading_days}个交易日")
                print()
        except Exception as e:
            logger.error(f"配置加载失败: {e}")
            print(f"❌ 配置加载失败: {e}")
            print("   请检查配置文件是否存在且格式正确")
            return 1
        
        # 初始化LLM客户端
        if verbose:
            print("🔌 正在初始化LLM客户端...")
        
        try:
            llm_client = LLMClient(llm_config)
            if verbose:
                print("   LLM客户端初始化成功")
                print()
        except Exception as e:
            logger.error(f"LLM客户端初始化失败: {e}")
            print(f"❌ LLM客户端初始化失败: {e}")
            print("   请检查LLM配置和API密钥")
            return 1
        
        # 初始化Agent
        if verbose:
            print("🤖 正在初始化情绪分析Agent...")
        
        try:
            agent = SentimentAnalysisAgent(
                config=sentiment_config,
                llm_client=llm_client
            )
            if verbose:
                print("   Agent初始化成功")
                print()
        except Exception as e:
            logger.error(f"Agent初始化失败: {e}")
            print(f"❌ Agent初始化失败: {e}")
            return 1
        
        # 执行分析
        if verbose:
            print("🚀 开始执行情绪分析...")
            print()
        
        # 处理all格式
        formats_to_run = ['md', 'pdf'] if output_format == 'all' else [output_format]
        
        results = []
        for fmt in formats_to_run:
            # 调整输出路径
            current_output_path = output_path
            if output_path and output_format == 'all':
                # 为all格式调整文件扩展名
                path = Path(output_path)
                current_output_path = str(path.with_suffix(f'.{fmt}'))
            
            try:
                result = agent.analyze(
                    analysis_date=analysis_date,
                    output_format=fmt,
                    output_path=current_output_path
                )
                results.append((fmt, result))
            except Exception as e:
                logger.error(f"{fmt.upper()}格式分析失败: {e}")
                print(f"❌ {fmt.upper()}格式分析失败: {e}")
                if fmt == output_format:  # 如果是唯一格式，返回错误
                    return 1
        
        # 检查结果
        if not results:
            print("❌ 所有格式的分析都失败了")
            return 1
        
        # 显示结果
        print()
        print("=" * 60)
        print("分析完成")
        print("=" * 60)
        
        success_count = 0
        for fmt, result in results:
            if result.success:
                success_count += 1
                print(f"✅ {fmt.upper()}格式:")
                if result.report_path:
                    print(f"   报告路径: {result.report_path}")
                if result.chart_path:
                    print(f"   图表路径: {result.chart_path}")
            else:
                print(f"❌ {fmt.upper()}格式失败:")
                if result.errors:
                    for error in result.errors:
                        print(f"   错误: {error}")
            
            if result.warnings:
                print(f"   警告:")
                for warning in result.warnings:
                    print(f"   - {warning}")
            print()
        
        print("=" * 60)
        
        # 返回退出码
        if success_count == 0:
            return 1
        elif success_count < len(results):
            return 2  # 部分成功
        else:
            return 0  # 全部成功
        
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断执行")
        logger.info("用户中断执行")
        return 130  # 标准的Ctrl+C退出码
    except Exception as e:
        logger.exception("执行过程中发生未预期的错误")
        print(f"\n❌ 执行失败: {e}")
        print("   详细错误信息已记录到 sentiment_cli.log")
        return 1


def main() -> int:
    """主函数
    
    Returns:
        退出码 (0: 成功, 非0: 失败)
    """
    try:
        # 解析参数
        args = parse_arguments()
        
        # 处理quiet模式
        verbose = args.verbose and not args.quiet
        
        # 解析日期
        try:
            analysis_date = parse_date(args.date)
        except ValueError as e:
            print(f"❌ {e}")
            return 1
        
        # 验证输出路径
        try:
            output_path = validate_output_path(args.output, args.format)
        except ValueError as e:
            print(f"❌ {e}")
            return 1
        
        # 执行分析
        return run_analysis(
            analysis_date=analysis_date,
            output_format=args.format,
            output_path=output_path,
            config_path=args.config,
            verbose=verbose
        )
        
    except Exception as e:
        logger.exception("程序执行失败")
        print(f"❌ 程序执行失败: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
