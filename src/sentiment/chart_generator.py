"""情绪分析图表生成模块

使用matplotlib和seaborn绘制三线趋势图，标注周期节点。

Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
"""

import os
from datetime import date
from pathlib import Path
from typing import List, Optional

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle
import seaborn as sns

from .models import SentimentIndicators, CycleNode


class SentimentChartGenerator:
    """情绪分析图表生成器
    
    使用matplotlib和seaborn绘制三条情绪指标线的趋势图，
    并在对应交易日期下方标注周期节点。
    
    Validates: Requirements 9.1, 9.2, 9.3, 9.4, 9.5
    """
    
    def __init__(self, figsize: tuple = (16, 10), dpi: int = 100):
        """初始化图表生成器
        
        Args:
            figsize: 图表尺寸 (宽, 高)，单位英寸
            dpi: 图表分辨率
        """
        self.figsize = figsize
        self.dpi = dpi
        
        # 先设置seaborn样式
        sns.set_style("whitegrid")
        sns.set_context("notebook", font_scale=1.2)
        
        # 然后设置中文字体支持（必须在seaborn之后，因为seaborn会重置字体）
        self._setup_chinese_font()
    
    def _setup_chinese_font(self):
        """设置中文字体支持
        
        尝试多种中文字体，确保在不同系统上都能正确显示中文。
        """
        import platform
        from matplotlib.font_manager import FontProperties, findfont, FontManager
        
        # 根据操作系统选择合适的中文字体
        system = platform.system()
        
        if system == 'Windows':
            # Windows系统常见中文字体
            font_list = [
                'Microsoft YaHei',  # 微软雅黑
                'SimHei',           # 黑体
                'SimSun',           # 宋体
                'KaiTi',            # 楷体
                'FangSong'          # 仿宋
            ]
        elif system == 'Darwin':  # macOS
            # macOS系统常见中文字体
            font_list = [
                'PingFang SC',      # 苹方-简
                'Heiti SC',         # 黑体-简
                'STHeiti',          # 华文黑体
                'Arial Unicode MS'
            ]
        else:  # Linux
            # Linux系统常见中文字体
            font_list = [
                'WenQuanYi Micro Hei',  # 文泉驿微米黑
                'WenQuanYi Zen Hei',    # 文泉驿正黑
                'Noto Sans CJK SC',     # 思源黑体
                'Droid Sans Fallback'
            ]
        
        # 尝试找到可用的中文字体
        available_font = None
        for font_name in font_list:
            try:
                # 尝试查找字体
                font_path = findfont(FontProperties(family=font_name))
                if font_path and 'DejaVu' not in font_path and 'ttf' in font_path.lower():
                    available_font = font_name
                    break
            except:
                continue
        
        # 设置字体
        if available_font:
            # 清除之前的字体缓存
            plt.rcParams['font.sans-serif'] = [available_font, 'DejaVu Sans']
            plt.rcParams['font.family'] = 'sans-serif'
            self.chinese_font = available_font
        else:
            # 如果找不到中文字体，使用系统默认字体并警告用户
            print("警告: 未找到合适的中文字体，图表中的中文可能无法正确显示")
            print("建议安装以下字体之一:")
            if system == 'Windows':
                print("  - Microsoft YaHei (微软雅黑)")
                print("  - SimHei (黑体)")
            elif system == 'Darwin':
                print("  - PingFang SC (苹方)")
            else:
                print("  - WenQuanYi Micro Hei (文泉驿微米黑)")
                print("  - Noto Sans CJK SC (思源黑体)")
            self.chinese_font = None
        
        # 解决负号显示问题
        plt.rcParams['axes.unicode_minus'] = False
    
    def generate_chart(
        self,
        indicators: SentimentIndicators,
        cycle_nodes: List[CycleNode],
        output_path: str,
        title: str = "A股情绪分析 - 三线趋势图"
    ) -> str:
        """生成三线趋势图
        
        绘制大盘系数、超短情绪、亏钱效应三条主线，
        并在对应交易日期下方标注周期节点。
        
        Args:
            indicators: 情绪指标数据
            cycle_nodes: 周期节点列表
            output_path: 输出文件路径
            title: 图表标题
            
        Returns:
            生成的图片文件路径
            
        Validates: Requirements 9.1, 9.2, 9.3, 9.4, 9.5
        """
        from scipy.interpolate import make_interp_spline
        import numpy as np
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # 创建图表
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        
        # 提取数据
        df = indicators.to_dataframe()
        dates = df['trading_date'].tolist()
        market_coefficient = df['market_coefficient'].tolist()
        ultra_short_sentiment = df['ultra_short_sentiment'].tolist()
        loss_effect = df['loss_effect'].tolist()
        
        # 使用索引作为x轴（跳过非交易日，紧凑显示）
        x_indices = np.arange(len(dates))
        
        # 生成平滑曲线（使用样条插值）
        if len(dates) > 3:  # 至少需要4个点才能进行三次样条插值
            x_smooth = np.linspace(x_indices.min(), x_indices.max(), len(dates) * 10)
            
            # 大盘系数平滑曲线
            spl_mc = make_interp_spline(x_indices, market_coefficient, k=3)
            mc_smooth = spl_mc(x_smooth)
            
            # 超短情绪平滑曲线
            spl_us = make_interp_spline(x_indices, ultra_short_sentiment, k=3)
            us_smooth = spl_us(x_smooth)
            
            # 亏钱效应平滑曲线
            spl_le = make_interp_spline(x_indices, loss_effect, k=3)
            le_smooth = spl_le(x_smooth)
        else:
            # 数据点太少，不进行平滑
            x_smooth = x_indices
            mc_smooth = market_coefficient
            us_smooth = ultra_short_sentiment
            le_smooth = loss_effect
        
        # 绘制三条平滑主线
        # 大盘系数 - 紫色实线
        ax.plot(
            x_smooth, 
            mc_smooth, 
            color='purple', 
            linewidth=2.5, 
            label='大盘系数',
            alpha=0.8
        )
        
        # 超短情绪 - 红色粗虚线
        ax.plot(
            x_smooth, 
            us_smooth, 
            color='red', 
            linewidth=3.5, 
            linestyle='--',
            label='超短情绪',
            alpha=0.8
        )
        
        # 亏钱效应 - 绿色实线
        ax.plot(
            x_smooth, 
            le_smooth, 
            color='green', 
            linewidth=2.5, 
            label='亏钱效应',
            alpha=0.8
        )
        
        # 在原始数据点上添加标记和数值标注
        for i, (idx, date) in enumerate(zip(x_indices, dates)):
            # 大盘系数标记和数值
            ax.plot(idx, market_coefficient[i], 'o', color='purple', markersize=8, zorder=5)
            ax.text(idx, market_coefficient[i], f'{int(round(market_coefficient[i]))}', 
                   fontsize=11, ha='center', va='bottom', color='purple', fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='purple', 
                            alpha=0.8, linewidth=1.5), zorder=10)
            
            # 超短情绪标记和数值
            ax.plot(idx, ultra_short_sentiment[i], 's', color='red', markersize=8, zorder=5)
            ax.text(idx, ultra_short_sentiment[i], f'{int(round(ultra_short_sentiment[i]))}', 
                   fontsize=11, ha='center', va='top', color='red', fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='red', 
                            alpha=0.8, linewidth=1.5), zorder=10)
            
            # 亏钱效应标记和数值
            ax.plot(idx, loss_effect[i], '^', color='green', markersize=8, zorder=5)
            ax.text(idx, loss_effect[i], f'{int(round(loss_effect[i]))}', 
                   fontsize=11, ha='center', va='bottom', color='green', fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='green', 
                            alpha=0.8, linewidth=1.5), zorder=10)
        
        # 标注周期节点（在对应交易日期下方）
        self._annotate_cycle_nodes(ax, cycle_nodes, dates, x_indices)
        
        # 设置标题和标签
        ax.set_title(title, fontsize=18, fontweight='bold', pad=20)
        ax.set_xlabel('交易日期', fontsize=14, fontweight='bold')
        ax.set_ylabel('指标数值', fontsize=14, fontweight='bold')
        
        # 设置x轴刻度为日期（使用索引位置，显示日期标签）
        ax.set_xticks(x_indices)
        ax.set_xticklabels([d.strftime('%m-%d') for d in dates], rotation=45, ha='right')
        
        # 添加图例
        legend = ax.legend(
            loc='upper left',
            fontsize=12,
            frameon=True,
            shadow=True,
            fancybox=True
        )
        legend.get_frame().set_alpha(0.9)
        
        # 添加网格（更明显）
        ax.grid(True, alpha=0.5, linestyle='--', linewidth=1.0, color='gray', which='major')
        ax.grid(True, alpha=0.2, linestyle=':', linewidth=0.5, color='gray', which='minor')
        ax.minorticks_on()
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        plt.savefig(output_path, dpi=self.dpi, bbox_inches='tight')
        plt.close(fig)
        
        return output_path
    
    def _annotate_cycle_nodes(
        self, 
        ax: plt.Axes, 
        cycle_nodes: List[CycleNode],
        dates: List[date],
        x_indices: 'np.ndarray'
    ) -> None:
        """在图表上标注周期节点
        
        在对应交易日期的下方添加标记和文字。
        
        Args:
            ax: matplotlib坐标轴对象
            cycle_nodes: 周期节点列表
            dates: 交易日期列表
            x_indices: x轴索引数组
            
        Validates: Requirements 9.3, 9.4
        """
        if not cycle_nodes:
            return
        
        # 获取y轴范围用于定位标注
        y_min, y_max = ax.get_ylim()
        y_range = y_max - y_min
        
        # 标注位置：在图表下方
        annotation_y = y_min - y_range * 0.15
        
        # 节点类型到颜色的映射
        node_colors = {
            "冰冰点": "#0000FF",  # 蓝色
            "冰冰点次日修复": "#00BFFF",  # 深天蓝
            "修复后分歧": "#FFD700",  # 金色
            "共振高潮": "#FF4500",  # 橙红色
            "退潮阶段": "#FF69B4",  # 热粉红
            "冰点": "#4169E1",  # 皇家蓝
            "顶背离": "#DC143C",  # 深红色
            "底背离": "#32CD32",  # 酸橙绿
            "三线耦合": "#9370DB",  # 中紫色
        }
        
        # 为每个节点添加标注
        for node in cycle_nodes:
            # 检查节点日期是否在数据范围内
            if node.trading_date not in dates:
                continue
            
            # 获取节点在x轴上的索引位置
            node_idx = dates.index(node.trading_date)
            node_x = x_indices[node_idx]
            
            # 获取节点颜色
            node_color = node_colors.get(node.node_type.value, "#808080")
            
            # 在节点位置添加垂直线
            ax.axvline(
                x=node_x,
                color=node_color,
                linestyle=':',
                linewidth=2,
                alpha=0.6
            )
            
            # 添加节点标记（在x轴下方）
            ax.plot(
                node_x,
                annotation_y,
                marker='v',
                markersize=12,
                color=node_color,
                markeredgecolor='black',
                markeredgewidth=1,
                clip_on=False,
                zorder=10
            )
            
            # 添加节点文字标注
            # 根据置信度调整字体样式
            font_weight = 'bold' if node.confidence == '高' else 'normal'
            font_size = 10 if node.confidence == '高' else 9
            
            ax.text(
                node_x,
                annotation_y - y_range * 0.05,
                node.node_type.value,
                ha='center',
                va='top',
                fontsize=font_size,
                fontweight=font_weight,
                color=node_color,
                bbox=dict(
                    boxstyle='round,pad=0.3',
                    facecolor='white',
                    edgecolor=node_color,
                    alpha=0.8
                ),
                rotation=45,
                clip_on=False,
                zorder=10
            )
        
        # 扩展y轴范围以容纳标注
        ax.set_ylim(annotation_y - y_range * 0.1, y_max)
    
    def generate_chart_with_details(
        self,
        indicators: SentimentIndicators,
        cycle_nodes: List[CycleNode],
        output_path: str,
        title: str = "A股情绪分析 - 三线趋势图",
        show_statistics: bool = True
    ) -> str:
        """生成带详细统计信息的图表
        
        在基础图表上添加统计信息面板。
        
        Args:
            indicators: 情绪指标数据
            cycle_nodes: 周期节点列表
            output_path: 输出文件路径
            title: 图表标题
            show_statistics: 是否显示统计信息
            
        Returns:
            生成的图片文件路径
        """
        from scipy.interpolate import make_interp_spline
        import numpy as np
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # 创建图表（如果显示统计信息，使用子图布局）
        if show_statistics:
            fig = plt.figure(figsize=(18, 12), dpi=self.dpi)
            gs = fig.add_gridspec(3, 1, height_ratios=[3, 0.5, 0.5], hspace=0.3)
            ax_main = fig.add_subplot(gs[0])
            ax_stats = fig.add_subplot(gs[1])
            ax_nodes = fig.add_subplot(gs[2])
        else:
            fig, ax_main = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        
        # 提取数据
        df = indicators.to_dataframe()
        dates = df['trading_date'].tolist()
        market_coefficient = df['market_coefficient'].tolist()
        ultra_short_sentiment = df['ultra_short_sentiment'].tolist()
        loss_effect = df['loss_effect'].tolist()
        
        # 使用索引作为x轴（跳过非交易日，紧凑显示）
        x_indices = np.arange(len(dates))
        
        # 生成平滑曲线（使用样条插值）
        if len(dates) > 3:  # 至少需要4个点才能进行三次样条插值
            x_smooth = np.linspace(x_indices.min(), x_indices.max(), len(dates) * 10)
            
            # 大盘系数平滑曲线
            spl_mc = make_interp_spline(x_indices, market_coefficient, k=3)
            mc_smooth = spl_mc(x_smooth)
            
            # 超短情绪平滑曲线
            spl_us = make_interp_spline(x_indices, ultra_short_sentiment, k=3)
            us_smooth = spl_us(x_smooth)
            
            # 亏钱效应平滑曲线
            spl_le = make_interp_spline(x_indices, loss_effect, k=3)
            le_smooth = spl_le(x_smooth)
        else:
            # 数据点太少，不进行平滑
            x_smooth = x_indices
            mc_smooth = market_coefficient
            us_smooth = ultra_short_sentiment
            le_smooth = loss_effect
        
        # 绘制三条平滑主线
        ax_main.plot(
            x_smooth, mc_smooth, 
            color='purple', linewidth=2.5, label='大盘系数', alpha=0.8
        )
        ax_main.plot(
            x_smooth, us_smooth, 
            color='red', linewidth=3.5, linestyle='--', label='超短情绪', alpha=0.8
        )
        ax_main.plot(
            x_smooth, le_smooth, 
            color='green', linewidth=2.5, label='亏钱效应', alpha=0.8
        )
        
        # 在原始数据点上添加标记和数值标注
        for i, (idx, date) in enumerate(zip(x_indices, dates)):
            # 大盘系数标记和数值
            ax_main.plot(idx, market_coefficient[i], 'o', color='purple', markersize=8, zorder=5)
            ax_main.text(idx, market_coefficient[i], f'{int(round(market_coefficient[i]))}', 
                        fontsize=11, ha='center', va='bottom', color='purple', fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='purple', 
                                 alpha=0.8, linewidth=1.5), zorder=10)
            
            # 超短情绪标记和数值
            ax_main.plot(idx, ultra_short_sentiment[i], 's', color='red', markersize=8, zorder=5)
            ax_main.text(idx, ultra_short_sentiment[i], f'{int(round(ultra_short_sentiment[i]))}', 
                        fontsize=11, ha='center', va='top', color='red', fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='red', 
                                 alpha=0.8, linewidth=1.5), zorder=10)
            
            # 亏钱效应标记和数值
            ax_main.plot(idx, loss_effect[i], '^', color='green', markersize=8, zorder=5)
            ax_main.text(idx, loss_effect[i], f'{int(round(loss_effect[i]))}', 
                        fontsize=11, ha='center', va='bottom', color='green', fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='green', 
                                 alpha=0.8, linewidth=1.5), zorder=10)
        
        # 标注周期节点
        self._annotate_cycle_nodes(ax_main, cycle_nodes, dates, x_indices)
        
        # 设置主图标题和标签
        ax_main.set_title(title, fontsize=18, fontweight='bold', pad=20)
        ax_main.set_xlabel('交易日期', fontsize=14, fontweight='bold')
        ax_main.set_ylabel('指标数值', fontsize=14, fontweight='bold')
        
        # 设置x轴刻度为日期（使用索引位置，显示日期标签）
        ax_main.set_xticks(x_indices)
        ax_main.set_xticklabels([d.strftime('%m-%d') for d in dates], rotation=45, ha='right')
        
        legend = ax_main.legend(
            loc='upper left', fontsize=12, frameon=True, shadow=True, fancybox=True
        )
        legend.get_frame().set_alpha(0.9)
        
        # 添加网格（更明显）
        ax_main.grid(True, alpha=0.5, linestyle='--', linewidth=1.0, color='gray', which='major')
        ax_main.grid(True, alpha=0.2, linestyle=':', linewidth=0.5, color='gray', which='minor')
        ax_main.minorticks_on()
        
        # 添加统计信息面板
        if show_statistics:
            self._add_statistics_panel(ax_stats, indicators)
            self._add_nodes_panel(ax_nodes, cycle_nodes)
        
        # 调整布局
        plt.tight_layout()
        
        # 保存图表
        plt.savefig(output_path, dpi=self.dpi, bbox_inches='tight')
        plt.close(fig)
        
        return output_path
    
    def _add_statistics_panel(
        self, 
        ax: plt.Axes, 
        indicators: SentimentIndicators
    ) -> None:
        """添加统计信息面板
        
        Args:
            ax: matplotlib坐标轴对象
            indicators: 情绪指标数据
        """
        ax.axis('off')
        
        latest = indicators.get_latest()
        previous = indicators.get_previous()
        changes = indicators.calculate_change_pct()
        
        stats_text = f"""
        最新指标 ({latest.trading_date.strftime('%Y-%m-%d')}):
        大盘系数: {latest.market_coefficient:.2f} ({changes['market_coefficient_change']:+.2f}%)
        超短情绪: {latest.ultra_short_sentiment:.2f} ({changes['ultra_short_sentiment_change']:+.2f}%)
        亏钱效应: {latest.loss_effect:.2f} ({changes['loss_effect_change']:+.2f}%)
        """
        
        ax.text(
            0.5, 0.5, stats_text.strip(),
            ha='center', va='center',
            fontsize=11,
            bbox=dict(boxstyle='round,pad=1', facecolor='lightyellow', alpha=0.8)
        )
    
    def _add_nodes_panel(
        self, 
        ax: plt.Axes, 
        cycle_nodes: List[CycleNode]
    ) -> None:
        """添加节点信息面板
        
        Args:
            ax: matplotlib坐标轴对象
            cycle_nodes: 周期节点列表
        """
        ax.axis('off')
        
        if not cycle_nodes:
            nodes_text = "未识别到周期节点"
        else:
            nodes_list = [
                f"{node.trading_date.strftime('%m-%d')}: {node.node_type.value}"
                for node in cycle_nodes[-5:]  # 只显示最近5个节点
            ]
            nodes_text = "最近周期节点: " + " | ".join(nodes_list)
        
        ax.text(
            0.5, 0.5, nodes_text,
            ha='center', va='center',
            fontsize=10,
            bbox=dict(boxstyle='round,pad=1', facecolor='lightblue', alpha=0.8)
        )
