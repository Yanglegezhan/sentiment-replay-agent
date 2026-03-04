"""PromptEngine使用示例

展示如何使用PromptEngine构建LLM提示词。
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import date
from src.sentiment import (
    PromptEngine,
    MarketDayData,
    SentimentCalculator
)


def main():
    """主函数：演示PromptEngine的使用"""
    
    # 1. 创建示例市场数据（15天）
    print("创建15天的示例市场数据...")
    market_data_list = []
    
    # 模拟15天的市场数据
    base_date = date(2024, 1, 10)
    for i in range(15):
        # 简单模拟：市场从冰点逐渐修复
        day_offset = i
        trading_date = date(2024, 1, 10 + day_offset) if day_offset < 22 else date(2024, 2, day_offset - 21)
        
        # 模拟数据趋势
        up_count = 1200 + i * 150  # 上涨家数逐渐增加
        limit_up_count = 15 + i * 3  # 涨停数逐渐增加
        blown_rate = 0.35 - i * 0.015  # 炸板率逐渐降低
        
        market_data = MarketDayData(
            trading_date=trading_date,
            index_change=-2.5 + i * 0.3,
            all_a_change=-2.3 + i * 0.28,
            up_count=int(up_count),
            down_count=5000 - int(up_count),
            limit_up_count=int(limit_up_count),
            consecutive_limit_up={2: 5 + i, 3: 2 + i//2, 4: max(0, i//3)},
            max_consecutive=3 + i//3,
            max_consecutive_stocks=f"股票{chr(65+i%5)}",
            max_consecutive_concepts=f"概念{chr(65+i%5)}",
            yesterday_limit_up_performance=-1.5 + i * 0.3,
            new_100day_high_count=8 + i * 2,
            limit_down_count=max(5, 45 - i * 2),
            blown_limit_up_count=int(limit_up_count * blown_rate),
            blown_limit_up_rate=max(0.1, blown_rate),
            large_pullback_count=max(20, 120 - i * 5),
            yesterday_blown_performance=-3.2 + i * 0.2
        )
        market_data_list.append(market_data)
    
    print(f"✓ 创建了 {len(market_data_list)} 天的市场数据\n")
    
    # 2. 计算情绪指标
    print("计算情绪指标...")
    calculator = SentimentCalculator()
    indicators = calculator.calculate_all_indicators(market_data_list)
    print(f"✓ 计算了 {len(indicators.daily_sentiments)} 天的情绪指标\n")
    
    # 3. 初始化PromptEngine
    print("初始化 PromptEngine...")
    engine = PromptEngine(template_dir="prompts/sentiment/")
    print("✓ PromptEngine 初始化成功\n")
    
    # 4. 构建完整提示词
    print("构建完整提示词...")
    full_prompt = engine.build_prompt(indicators, market_data_list)
    print(f"✓ 提示词构建完成，总长度: {len(full_prompt)} 字符\n")
    
    # 5. 保存提示词到文件
    output_file = "output/sentiment/example_prompt.txt"
    import os
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(full_prompt)
    
    print(f"✓ 提示词已保存到: {output_file}\n")
    
    # 6. 显示提示词的关键部分
    print("=" * 80)
    print("提示词预览")
    print("=" * 80)
    
    # 显示前1000个字符
    print("\n【系统提示词部分】（前1000字符）:")
    print("-" * 80)
    print(full_prompt[:1000])
    print("...\n")
    
    # 显示情绪数据表格部分
    if "| 交易日期 | 大盘系数 | 超短情绪 | 亏钱效应 |" in full_prompt:
        start_idx = full_prompt.index("| 交易日期 | 大盘系数 | 超短情绪 | 亏钱效应 |")
        print("\n【情绪数据表格部分】:")
        print("-" * 80)
        # 显示表格的前10行
        table_lines = full_prompt[start_idx:].split('\n')[:12]
        print('\n'.join(table_lines))
        print("...\n")
    
    # 显示环比数据部分
    if "最新一日与昨日环比" in full_prompt:
        start_idx = full_prompt.index("最新一日与昨日环比")
        print("\n【环比数据部分】:")
        print("-" * 80)
        comparison_lines = full_prompt[start_idx:].split('\n')[:5]
        print('\n'.join(comparison_lines))
        print("\n")
    
    # 7. 显示统计信息
    print("=" * 80)
    print("提示词统计信息")
    print("=" * 80)
    print(f"总字符数: {len(full_prompt)}")
    print(f"总行数: {len(full_prompt.split(chr(10)))}")
    print(f"包含'周期方法论': {'周期方法论' in full_prompt}")
    print(f"包含'冰冰点': {'冰冰点' in full_prompt}")
    print(f"包含'背离': {'背离' in full_prompt}")
    print(f"包含'共振': {'共振' in full_prompt}")
    print(f"包含'三线耦合': {'三线耦合' in full_prompt}")
    print(f"包含情绪数据表格: {'| 交易日期 | 大盘系数 | 超短情绪 | 亏钱效应 |' in full_prompt}")
    print(f"包含市场细节表格: {'| 交易日期 | 指数涨幅 | 上涨家数 |' in full_prompt}")
    print(f"包含环比数据: {'环比' in full_prompt}")
    print("\n✓ 示例运行完成！")


if __name__ == "__main__":
    main()
