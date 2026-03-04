"""LLM情绪分析器

负责构建提示词、调用LLM进行情绪分析和周期节点识别、解析LLM响应。

Requirements: 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 6.8, 8.4
"""

import json
import logging
import sys
import time
from pathlib import Path
from typing import List, Optional

# 添加父目录到路径以支持相对导入
current_dir = Path(__file__).parent
src_dir = current_dir.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from llm.base import LLMMessage
from llm.client import LLMClient
from sentiment.models import (
    CycleNode,
    MarketDayData,
    NodeType,
    SentimentAnalysisResult,
    SentimentIndicators,
)
from sentiment.prompt_engine import PromptEngine


logger = logging.getLogger(__name__)


class SentimentLLMAnalyzer:
    """LLM情绪分析器
    
    使用LLM进行市场情绪分析和周期节点识别。
    
    Validates: Requirements 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 6.8, 8.4
    """
    
    def __init__(
        self,
        llm_client: LLMClient,
        prompt_engine: PromptEngine,
        max_retries: int = 0,  # 改为0，不重试
        request_delay: float = 3.0
    ):
        """初始化LLM分析器
        
        Args:
            llm_client: LLM客户端
            prompt_engine: 提示词引擎
            max_retries: 最大重试次数（默认0次，不重试）
            request_delay: 请求前延迟时间（秒，默认3秒）
        """
        self.llm_client = llm_client
        self.prompt_engine = prompt_engine
        self.max_retries = max_retries
        self.request_delay = request_delay
    
    def analyze_sentiment(
        self,
        indicators: SentimentIndicators,
        market_data: List[MarketDayData]
    ) -> SentimentAnalysisResult:
        """执行情绪分析
        
        Args:
            indicators: 情绪指标数据
            market_data: 市场原始数据列表
            
        Returns:
            SentimentAnalysisResult对象
            
        Raises:
            ValueError: 数据验证失败
            RuntimeError: LLM调用失败（重试3次后）
            
        Validates: Requirements 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 8.4
        """
        # 验证输入数据
        if len(indicators.daily_sentiments) == 0:
            raise ValueError("情绪指标数据不能为空")
        if len(market_data) == 0:
            raise ValueError("市场数据不能为空")
        if len(indicators.daily_sentiments) != len(market_data):
            raise ValueError(
                f"情绪指标数据({len(indicators.daily_sentiments)}条)"
                f"与市场数据({len(market_data)}条)数量不匹配"
            )
        
        # 构建提示词
        prompt = self.build_prompt(indicators, market_data)
        
        # 调用LLM（不重试）
        try:
            logger.info("调用LLM进行情绪分析")
            
            # 添加请求前延迟，避免速率限制
            if self.request_delay > 0:
                logger.info(f"等待 {self.request_delay:.1f} 秒以避免速率限制...")
                time.sleep(self.request_delay)
            
            response = self._call_llm(prompt)
            
            # 解析响应
            logger.info("解析LLM响应")
            result = self.parse_response(response)
            
            logger.info("情绪分析完成")
            return result
            
        except Exception as e:
            error_msg = f"LLM调用失败: {str(e)}"
            logger.error(error_msg)
            raise RuntimeError(error_msg) from e
    
    def build_prompt(
        self,
        indicators: SentimentIndicators,
        market_data: List[MarketDayData]
    ) -> str:
        """构建LLM提示词
        
        包含：
        - 系统提示词（周期方法论、判断依据）
        - 数据上下文（15日三线数据表格 + 最新日与昨日环比）
        - Few-shot示例
        - 输出格式要求
        
        Args:
            indicators: 情绪指标数据
            market_data: 市场原始数据列表
            
        Returns:
            完整的提示词字符串
            
        Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8
        """
        return self.prompt_engine.build_prompt(indicators, market_data)
    
    def _call_llm(self, prompt: str) -> str:
        """调用LLM API
        
        Args:
            prompt: 提示词
            
        Returns:
            LLM响应内容
            
        Raises:
            Exception: LLM调用失败
        """
        messages = [
            LLMMessage(role="user", content=prompt)
        ]
        
        response = self.llm_client.chat(messages)
        
        # 检查响应是否为空
        if not response.content or response.content.strip() == "":
            raise ValueError("LLM返回了空响应")
        
        logger.info(f"LLM响应长度: {len(response.content)} 字符")
        logger.debug(f"LLM响应前200字符: {response.content[:200]}")
        
        return response.content
    
    def parse_response(self, response: str) -> SentimentAnalysisResult:
        """解析LLM响应
        
        提取：
        - 周期节点列表
        - 当前阶段判断
        - 赚钱效应评分
        - 操作策略建议
        - 下一节点预判
        
        Args:
            response: LLM响应内容
            
        Returns:
            SentimentAnalysisResult对象
            
        Raises:
            ValueError: 响应格式错误或缺少必需字段
            
        Validates: Requirements 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6
        """
        # 清理响应内容（移除可能的markdown代码块标记）
        cleaned_response = response.strip()
        
        # 记录原始响应用于调试
        logger.debug(f"原始响应前500字符: {response[:500]}")
        
        # 移除markdown代码块标记
        if cleaned_response.startswith("```json"):
            cleaned_response = cleaned_response[7:]
        elif cleaned_response.startswith("```"):
            cleaned_response = cleaned_response[3:]
        
        if cleaned_response.endswith("```"):
            cleaned_response = cleaned_response[:-3]
        
        cleaned_response = cleaned_response.strip()
        
        # 尝试提取JSON部分（如果响应中包含其他文本）
        # 查找第一个 { 和最后一个 }
        start_idx = cleaned_response.find('{')
        end_idx = cleaned_response.rfind('}')
        
        if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
            cleaned_response = cleaned_response[start_idx:end_idx + 1]
            logger.debug(f"提取JSON部分: {cleaned_response[:200]}...")
        else:
            logger.warning(f"未找到有效的JSON结构，原始响应: {response[:500]}")
        
        # 解析JSON
        try:
            data = json.loads(cleaned_response)
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {str(e)}")
            logger.error(f"清理后的响应: {cleaned_response[:1000]}")
            raise ValueError(
                f"LLM响应不是有效的JSON格式: {str(e)}\n"
                f"原始响应前1000字符: {response[:1000]}\n"
                f"清理后响应前1000字符: {cleaned_response[:1000]}"
            )
        
        # 验证必需字段
        required_fields = [
            "current_stage",
            "stage_position",
            "money_making_score",
            "divergence_analysis",
            "detail_analysis",
            "strategy_suggestion",
            "position_advice",
            "risk_warning",
            "next_node_prediction"
        ]
        
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise ValueError(
                f"LLM响应缺少必需字段: {', '.join(missing_fields)}\n"
                f"响应内容: {response}"
            )
        
        # 解析周期节点列表
        cycle_nodes = []
        if "cycle_nodes" in data and isinstance(data["cycle_nodes"], list):
            for node_data in data["cycle_nodes"]:
                try:
                    cycle_nodes.append(self._parse_cycle_node(node_data))
                except Exception as e:
                    logger.warning(f"解析周期节点失败: {str(e)}, 节点数据: {node_data}")
                    # 继续解析其他节点
        
        # 构建结果对象（使用Pydantic进行验证）
        try:
            result = SentimentAnalysisResult(
                cycle_nodes=cycle_nodes,
                current_stage=data["current_stage"],
                stage_position=data["stage_position"],
                money_making_score=int(data["money_making_score"]),
                divergence_analysis=data["divergence_analysis"],
                detail_analysis=data["detail_analysis"],
                strategy_suggestion=data["strategy_suggestion"],
                position_advice=data["position_advice"],
                risk_warning=data["risk_warning"],
                next_node_prediction=data["next_node_prediction"]
            )
            return result
        except Exception as e:
            raise ValueError(f"构建分析结果对象失败: {str(e)}\n响应数据: {data}")
    
    def _parse_cycle_node(self, node_data: dict) -> CycleNode:
        """解析单个周期节点
        
        Args:
            node_data: 节点数据字典
            
        Returns:
            CycleNode对象
            
        Raises:
            ValueError: 节点数据格式错误
        """
        # 验证必需字段
        required_fields = ["trading_date", "node_type", "description", "confidence"]
        missing_fields = [field for field in required_fields if field not in node_data]
        if missing_fields:
            raise ValueError(f"周期节点缺少必需字段: {', '.join(missing_fields)}")
        
        # 解析日期
        from datetime import datetime
        try:
            if isinstance(node_data["trading_date"], str):
                trading_date = datetime.strptime(
                    node_data["trading_date"], "%Y-%m-%d"
                ).date()
            else:
                trading_date = node_data["trading_date"]
        except Exception as e:
            raise ValueError(f"日期格式错误: {node_data['trading_date']}, {str(e)}")
        
        # 解析节点类型
        node_type_str = node_data["node_type"]
        try:
            # 尝试直接匹配枚举值
            node_type = NodeType(node_type_str)
        except ValueError:
            # 如果直接匹配失败，尝试模糊匹配
            node_type = self._fuzzy_match_node_type(node_type_str)
        
        # 解析关键指标
        key_indicators = node_data.get("key_indicators", {})
        if not isinstance(key_indicators, dict):
            key_indicators = {}
        
        # 构建CycleNode对象（使用Pydantic进行验证）
        return CycleNode(
            trading_date=trading_date,
            node_type=node_type,
            description=node_data["description"],
            key_indicators=key_indicators,
            confidence=node_data["confidence"]
        )
    
    def _fuzzy_match_node_type(self, node_type_str: str) -> NodeType:
        """模糊匹配节点类型
        
        Args:
            node_type_str: 节点类型字符串
            
        Returns:
            NodeType枚举值
            
        Raises:
            ValueError: 无法匹配节点类型
        """
        # 定义关键词映射（更全面的映射，基于实盘数据）
        keyword_mapping = {
            "冰冰点": NodeType.ICE_POINT,
            "冰冰次日修复": NodeType.RECOVERY,
            "冰冰次日": NodeType.RECOVERY,
            "分歧": NodeType.DIVERGENCE,
            "前分修复": NodeType.PRE_DIVERGENCE_RECOVERY,
            "高潮": NodeType.HIGH_TIDE,
            "三线耦合": NodeType.THREE_LINE_COUPLING,
            "耦合": NodeType.THREE_LINE_COUPLING,
            "修复": NodeType.GENERAL_RECOVERY,
            "顶背离": NodeType.TOP_DIVERGENCE,
            "底背离": NodeType.BOTTOM_DIVERGENCE,
            # 添加更多可能的别名
            "周期开始": NodeType.ICE_POINT,
            "周期之始": NodeType.ICE_POINT,
            "情绪转弱": NodeType.DIVERGENCE,
            "情绪回落": NodeType.DIVERGENCE,
            "恐慌": NodeType.ICE_POINT,
            "修复期": NodeType.GENERAL_RECOVERY,
            "分化": NodeType.DIVERGENCE,
        }
        
        # 尝试关键词匹配
        for keyword, node_type in keyword_mapping.items():
            if keyword in node_type_str:
                logger.info(f"模糊匹配节点类型: '{node_type_str}' -> {node_type.value}")
                return node_type
        
        # 无法匹配，抛出异常
        raise ValueError(
            f"无法识别的节点类型: {node_type_str}. "
            f"支持的类型: {', '.join([nt.value for nt in NodeType])}"
        )
