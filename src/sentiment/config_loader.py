"""情绪分析配置加载器

扩展现有的LLM配置加载器，添加情绪分析特定的配置加载和验证功能。
支持从yaml文件和环境变量加载配置，提供默认值降级。

Requirements: 7.1, 7.2, 7.3, 7.4, 7.5
"""

import logging
import os
from pathlib import Path
from typing import Optional, Dict, Any

# 使用绝对导入
try:
    from src.llm.config_loader import load_config as load_llm_config
    from src.llm.base import LLMConfig
    from src.sentiment.models import DataSourceConfig, AgentConfig
except ImportError:
    # 如果绝对导入失败，尝试相对导入
    from ..llm.config_loader import load_config as load_llm_config
    from ..llm.base import LLMConfig
    from .models import DataSourceConfig, AgentConfig

logger = logging.getLogger(__name__)


def load_sentiment_config(
    config_path: Optional[str] = None,
    env_prefix: str = "SENTIMENT_"
) -> AgentConfig:
    """加载情绪分析配置
    
    优先级: 环境变量 > config.yaml > 默认值
    
    环境变量:
        SENTIMENT_DATA_SOURCE_PROVIDER: 数据源提供商
        SENTIMENT_DATA_SOURCE_TIMEOUT: 超时时间
        SENTIMENT_DATA_SOURCE_MAX_RETRIES: 最大重试次数
        SENTIMENT_NUM_TRADING_DAYS: 分析的交易日数量
        SENTIMENT_OUTPUT_DIR: 输出目录
        SENTIMENT_OUTPUT_FORMAT: 默认输出格式
        SENTIMENT_CHART_FORMAT: 图表格式
        SENTIMENT_TEMPLATE_DIR: 提示词模板目录
    
    Args:
        config_path: 配置文件路径，默认查找 config.yaml
        env_prefix: 环境变量前缀
    
    Returns:
        AgentConfig: 配置对象
        
    Raises:
        ValueError: 配置验证失败
        
    Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5
    """
    config_data = {}
    
    # 1. 尝试从yaml文件加载
    if config_path is None:
        # 查找配置文件
        for name in ["config.yaml", "config.yml", "config.example.yaml"]:
            if Path(name).exists():
                config_path = name
                break
    
    if config_path and Path(config_path).exists():
        try:
            import yaml
            with open(config_path, "r", encoding="utf-8") as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config and "sentiment" in yaml_config:
                    config_data = yaml_config["sentiment"]
                    logger.info(f"成功从 {config_path} 加载情绪分析配置")
                else:
                    logger.warning(f"配置文件 {config_path} 中未找到 'sentiment' 配置节，将使用默认配置")
        except ImportError:
            logger.warning("未安装 PyYAML 库，跳过配置文件加载")
        except Exception as e:
            logger.warning(f"加载配置文件失败: {e}，将使用默认配置")
    else:
        logger.warning(f"未找到配置文件，将使用默认配置")
    
    # 2. 从环境变量覆盖
    env_overrides = _load_from_env(env_prefix)
    config_data = _merge_config(config_data, env_overrides)
    
    # 3. 应用默认值
    config_data = _apply_defaults(config_data)
    
    # 4. 验证配置
    try:
        validated_config = _validate_config(config_data)
        logger.info("配置验证成功")
        return validated_config
    except Exception as e:
        logger.error(f"配置验证失败: {e}")
        raise


def _load_from_env(env_prefix: str) -> Dict[str, Any]:
    """从环境变量加载配置
    
    Args:
        env_prefix: 环境变量前缀
        
    Returns:
        从环境变量加载的配置字典
    """
    env_config: Dict[str, Any] = {}
    
    # 数据源配置
    data_source_config: Dict[str, Any] = {}
    
    provider = os.environ.get(f"{env_prefix}DATA_SOURCE_PROVIDER")
    if provider:
        data_source_config["provider"] = provider
    
    timeout = os.environ.get(f"{env_prefix}DATA_SOURCE_TIMEOUT")
    if timeout:
        try:
            data_source_config["timeout"] = int(timeout)
        except ValueError:
            logger.warning(f"无效的超时时间: {timeout}，将使用默认值")
    
    max_retries = os.environ.get(f"{env_prefix}DATA_SOURCE_MAX_RETRIES")
    if max_retries:
        try:
            data_source_config["max_retries"] = int(max_retries)
        except ValueError:
            logger.warning(f"无效的最大重试次数: {max_retries}，将使用默认值")
    
    api_key = os.environ.get(f"{env_prefix}DATA_SOURCE_API_KEY")
    if api_key:
        data_source_config["api_key"] = api_key
    
    if data_source_config:
        env_config["data_source"] = data_source_config
    
    # 分析参数
    num_trading_days = os.environ.get(f"{env_prefix}NUM_TRADING_DAYS")
    if num_trading_days:
        try:
            env_config["num_trading_days"] = int(num_trading_days)
        except ValueError:
            logger.warning(f"无效的交易日数量: {num_trading_days}，将使用默认值")
    
    # 输出配置
    output_config: Dict[str, Any] = {}
    
    output_dir = os.environ.get(f"{env_prefix}OUTPUT_DIR")
    if output_dir:
        output_config["dir"] = output_dir
    
    default_format = os.environ.get(f"{env_prefix}OUTPUT_FORMAT")
    if default_format:
        output_config["default_format"] = default_format
    
    chart_format = os.environ.get(f"{env_prefix}CHART_FORMAT")
    if chart_format:
        output_config["chart_format"] = chart_format
    
    if output_config:
        env_config["output"] = output_config
    
    # 提示词配置
    prompts_config: Dict[str, Any] = {}
    
    template_dir = os.environ.get(f"{env_prefix}TEMPLATE_DIR")
    if template_dir:
        prompts_config["template_dir"] = template_dir
    
    temperature = os.environ.get(f"{env_prefix}TEMPERATURE")
    if temperature:
        try:
            prompts_config["temperature"] = float(temperature)
        except ValueError:
            logger.warning(f"无效的温度参数: {temperature}，将使用默认值")
    
    max_tokens = os.environ.get(f"{env_prefix}MAX_TOKENS")
    if max_tokens:
        try:
            prompts_config["max_tokens"] = int(max_tokens)
        except ValueError:
            logger.warning(f"无效的最大token数: {max_tokens}，将使用默认值")
    
    if prompts_config:
        env_config["prompts"] = prompts_config
    
    return env_config


def _merge_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """合并配置字典，override中的值会覆盖base中的值
    
    Args:
        base: 基础配置
        override: 覆盖配置
        
    Returns:
        合并后的配置
    """
    result = base.copy()
    
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            # 递归合并嵌套字典
            result[key] = _merge_config(result[key], value)
        else:
            result[key] = value
    
    return result


def _apply_defaults(config: Dict[str, Any]) -> Dict[str, Any]:
    """应用默认配置值
    
    Args:
        config: 当前配置
        
    Returns:
        应用默认值后的配置
        
    Validates: Requirements 7.5
    """
    # 数据源默认值
    if "data_source" not in config:
        config["data_source"] = {}
    
    config["data_source"].setdefault("provider", "kaipanla")
    config["data_source"].setdefault("timeout", 60)
    config["data_source"].setdefault("max_retries", 5)
    config["data_source"].setdefault("api_key", None)
    
    # 分析参数默认值
    config.setdefault("num_trading_days", 15)
    
    # 输出配置默认值
    if "output" not in config:
        config["output"] = {}
    
    config["output"].setdefault("dir", "output/sentiment/")
    config["output"].setdefault("default_format", "md")
    config["output"].setdefault("chart_format", "png")
    
    # 提示词配置默认值
    if "prompts" not in config:
        config["prompts"] = {}
    
    config["prompts"].setdefault("template_dir", "prompts/sentiment/")
    config["prompts"].setdefault("temperature", 0.3)
    config["prompts"].setdefault("max_tokens", 4096)
    
    # 其他默认值
    config.setdefault("verbose", True)
    
    return config


def _validate_config(config: Dict[str, Any]) -> AgentConfig:
    """验证配置并转换为AgentConfig对象
    
    Args:
        config: 配置字典
        
    Returns:
        验证后的AgentConfig对象
        
    Raises:
        ValueError: 配置验证失败
        
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    try:
        # 构建DataSourceConfig
        data_source_config = DataSourceConfig(**config["data_source"])
        
        # 构建AgentConfig
        agent_config = AgentConfig(
            data_source_config=data_source_config,
            template_dir=config["prompts"]["template_dir"],
            output_dir=config["output"]["dir"],
            num_trading_days=config["num_trading_days"],
            verbose=config.get("verbose", True)
        )
        
        return agent_config
    except Exception as e:
        raise ValueError(f"配置验证失败: {e}")


def load_full_config(
    config_path: Optional[str] = None
) -> tuple[LLMConfig, AgentConfig]:
    """加载完整配置（LLM配置 + 情绪分析配置）
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        (LLMConfig, AgentConfig) 元组
        
    Raises:
        ValueError: 配置加载或验证失败
    """
    try:
        llm_config = load_llm_config(config_path)
        logger.info("成功加载LLM配置")
    except Exception as e:
        logger.error(f"加载LLM配置失败: {e}")
        raise
    
    try:
        sentiment_config = load_sentiment_config(config_path)
        logger.info("成功加载情绪分析配置")
    except Exception as e:
        logger.error(f"加载情绪分析配置失败: {e}")
        raise
    
    return llm_config, sentiment_config


# 便捷函数
def get_data_source_config(config_path: Optional[str] = None) -> DataSourceConfig:
    """获取数据源配置
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        DataSourceConfig对象
    """
    agent_config = load_sentiment_config(config_path)
    return agent_config.data_source_config


def get_output_config(config_path: Optional[str] = None) -> Dict[str, str]:
    """获取输出配置
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        输出配置字典
    """
    config_path_obj = Path(config_path) if config_path else None
    
    if config_path_obj is None:
        for name in ["config.yaml", "config.yml"]:
            if Path(name).exists():
                config_path_obj = Path(name)
                break
    
    if config_path_obj and config_path_obj.exists():
        try:
            import yaml
            with open(config_path_obj, "r", encoding="utf-8") as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config and "sentiment" in yaml_config:
                    output_config = yaml_config["sentiment"].get("output", {})
                    output_config.setdefault("dir", "output/sentiment/")
                    output_config.setdefault("default_format", "md")
                    output_config.setdefault("chart_format", "png")
                    return output_config
        except Exception:
            pass
    
    # 返回默认值
    return {
        "dir": "output/sentiment/",
        "default_format": "md",
        "chart_format": "png"
    }
