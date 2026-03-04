"""统一错误处理模块

提供统一的错误处理机制，包括错误分类、错误信息格式化、
日志记录和错误恢复建议。

Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.8
"""

import logging
from dataclasses import dataclass
from typing import Optional


logger = logging.getLogger(__name__)


@dataclass
class ErrorResult:
    """错误处理结果
    
    包含错误类型、错误信息、建议和是否可重试等信息。
    """
    error_type: str
    message: str
    suggestion: Optional[str] = None
    retryable: bool = False
    original_error: Optional[Exception] = None


class ErrorHandler:
    """统一错误处理器
    
    提供各种错误场景的处理方法，包括数据获取错误、验证错误、
    LLM调用错误、文件操作错误等。
    
    Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5, 8.8
    """
    
    @staticmethod
    def handle_data_fetch_error(error: Exception) -> ErrorResult:
        """处理数据获取错误
        
        包括API调用失败、网络超时、数据源不可用等错误。
        
        Args:
            error: 原始异常对象
            
        Returns:
            ErrorResult对象
            
        Validates: Requirements 8.1
        """
        error_str = str(error)
        error_type_name = type(error).__name__
        
        # 超时错误
        if isinstance(error, TimeoutError) or "timeout" in error_str.lower():
            logger.error(f"数据获取超时: {error_str}")
            return ErrorResult(
                error_type="TIMEOUT",
                message="数据获取超时，可能是网络连接不稳定或API响应缓慢",
                suggestion="请检查网络连接，或稍后重试。如果使用开盘啦数据源，建议增加timeout配置（如60秒）",
                retryable=True,
                original_error=error
            )
        
        # 连接错误
        if "connection" in error_str.lower() or "connect" in error_str.lower():
            logger.error(f"网络连接失败: {error_str}")
            return ErrorResult(
                error_type="CONNECTION_ERROR",
                message="无法连接到数据源API，请检查网络连接",
                suggestion="请确认网络连接正常，或检查防火墙设置",
                retryable=True,
                original_error=error
            )
        
        # HTTP错误
        if "http" in error_str.lower() or "status" in error_str.lower():
            logger.error(f"HTTP请求失败: {error_str}")
            return ErrorResult(
                error_type="HTTP_ERROR",
                message=f"API请求失败: {error_str}",
                suggestion="请检查API服务是否正常，或稍后重试",
                retryable=True,
                original_error=error
            )
        
        # 数据源不可用
        if "unavailable" in error_str.lower() or "not available" in error_str.lower():
            logger.error(f"数据源不可用: {error_str}")
            return ErrorResult(
                error_type="DATA_SOURCE_UNAVAILABLE",
                message="数据源暂时不可用",
                suggestion="请稍后重试，或尝试使用其他数据源（如akshare）",
                retryable=True,
                original_error=error
            )
        
        # 通用数据获取错误
        logger.error(f"数据获取失败 ({error_type_name}): {error_str}")
        return ErrorResult(
            error_type="DATA_FETCH_ERROR",
            message=f"数据获取失败: {error_str}",
            suggestion="请检查数据源配置和网络连接，或查看日志了解详细信息",
            retryable=True,
            original_error=error
        )
    
    @staticmethod
    def handle_validation_error(
        missing_fields: Optional[list] = None,
        error: Optional[Exception] = None
    ) -> ErrorResult:
        """处理数据验证错误
        
        包括必需字段缺失、数据类型错误、数值范围异常等。
        
        Args:
            missing_fields: 缺失的字段列表
            error: 原始异常对象
            
        Returns:
            ErrorResult对象
            
        Validates: Requirements 8.2
        """
        if missing_fields:
            fields_str = ", ".join(missing_fields)
            message = f"数据验证失败，缺失必需字段: {fields_str}"
            logger.error(message)
            return ErrorResult(
                error_type="VALIDATION_ERROR",
                message=message,
                suggestion="请检查数据源是否返回了完整的数据，或手动补充缺失数据",
                retryable=False,
                original_error=error
            )
        
        if error:
            error_str = str(error)
            logger.error(f"数据验证失败: {error_str}")
            return ErrorResult(
                error_type="VALIDATION_ERROR",
                message=f"数据验证失败: {error_str}",
                suggestion="请检查数据格式和内容是否符合要求",
                retryable=False,
                original_error=error
            )
        
        # 通用验证错误
        message = "数据验证失败"
        logger.error(message)
        return ErrorResult(
            error_type="VALIDATION_ERROR",
            message=message,
            suggestion="请检查数据格式和内容",
            retryable=False
        )
    
    @staticmethod
    def handle_calculation_error(
        error: Exception,
        context: Optional[str] = None
    ) -> ErrorResult:
        """处理计算错误
        
        包括除零错误、数值溢出等。
        
        Args:
            error: 原始异常对象
            context: 错误上下文信息
            
        Returns:
            ErrorResult对象
            
        Validates: Requirements 8.3
        """
        error_str = str(error)
        error_type_name = type(error).__name__
        
        context_str = f" ({context})" if context else ""
        
        # 除零错误
        if isinstance(error, ZeroDivisionError):
            message = f"计算错误{context_str}: 除数为零"
            logger.warning(message)
            return ErrorResult(
                error_type="DIVISION_BY_ZERO",
                message=message,
                suggestion="将使用默认值0.0，或跳过该数据点",
                retryable=False,
                original_error=error
            )
        
        # 数值溢出
        if isinstance(error, OverflowError):
            message = f"计算错误{context_str}: 数值溢出"
            logger.warning(message)
            return ErrorResult(
                error_type="OVERFLOW_ERROR",
                message=message,
                suggestion="将使用最大/最小值，或跳过该数据点",
                retryable=False,
                original_error=error
            )
        
        # 通用计算错误
        message = f"计算错误{context_str} ({error_type_name}): {error_str}"
        logger.error(message)
        return ErrorResult(
            error_type="CALCULATION_ERROR",
            message=message,
            suggestion="请检查输入数据是否有效，或查看日志了解详细信息",
            retryable=False,
            original_error=error
        )
    
    @staticmethod
    def handle_llm_error(error: Exception) -> ErrorResult:
        """处理LLM调用错误
        
        包括API调用失败、响应超时、响应解析失败等。
        
        Args:
            error: 原始异常对象
            
        Returns:
            ErrorResult对象
            
        Validates: Requirements 8.4
        """
        error_str = str(error)
        error_type_name = type(error).__name__
        
        # API调用失败
        if "api" in error_str.lower() or "request" in error_str.lower():
            logger.error(f"LLM API调用失败: {error_str}")
            return ErrorResult(
                error_type="LLM_API_ERROR",
                message=f"LLM API调用失败: {error_str}",
                suggestion="请检查API密钥是否有效，或稍后重试",
                retryable=True,
                original_error=error
            )
        
        # 响应超时
        if isinstance(error, TimeoutError) or "timeout" in error_str.lower():
            logger.error(f"LLM响应超时: {error_str}")
            return ErrorResult(
                error_type="LLM_TIMEOUT",
                message="LLM响应超时，可能是模型负载过高",
                suggestion="请稍后重试，或尝试使用其他LLM模型",
                retryable=True,
                original_error=error
            )
        
        # 响应解析失败
        if "parse" in error_str.lower() or "json" in error_str.lower():
            logger.error(f"LLM响应解析失败: {error_str}")
            return ErrorResult(
                error_type="LLM_PARSE_ERROR",
                message=f"LLM响应解析失败: {error_str}",
                suggestion="LLM返回的格式可能不正确，将重试",
                retryable=True,
                original_error=error
            )
        
        # 配额超限
        if "quota" in error_str.lower() or "limit" in error_str.lower():
            logger.error(f"LLM配额超限: {error_str}")
            return ErrorResult(
                error_type="LLM_QUOTA_ERROR",
                message="LLM API配额已用尽",
                suggestion="请检查API配额，或稍后重试",
                retryable=False,
                original_error=error
            )
        
        # 通用LLM错误
        logger.error(f"LLM调用失败 ({error_type_name}): {error_str}")
        return ErrorResult(
            error_type="LLM_ERROR",
            message=f"LLM调用失败: {error_str}",
            suggestion="请检查LLM配置和网络连接，或查看日志了解详细信息",
            retryable=True,
            original_error=error
        )
    
    @staticmethod
    def handle_file_error(
        error: Exception,
        operation: str = "文件操作"
    ) -> ErrorResult:
        """处理文件操作错误
        
        包括文件不存在、权限不足、磁盘空间不足等。
        
        Args:
            error: 原始异常对象
            operation: 操作描述（如"图表生成"、"报告导出"）
            
        Returns:
            ErrorResult对象
            
        Validates: Requirements 8.5
        """
        error_str = str(error)
        error_type_name = type(error).__name__
        
        # 文件不存在
        if isinstance(error, FileNotFoundError):
            message = f"{operation}失败: 文件或目录不存在"
            logger.error(f"{message}: {error_str}")
            return ErrorResult(
                error_type="FILE_NOT_FOUND",
                message=message,
                suggestion="请检查文件路径是否正确，或确保目录已创建",
                retryable=False,
                original_error=error
            )
        
        # 权限不足
        if isinstance(error, PermissionError):
            message = f"{operation}失败: 权限不足"
            logger.error(f"{message}: {error_str}")
            return ErrorResult(
                error_type="PERMISSION_ERROR",
                message=message,
                suggestion="请检查文件或目录的访问权限",
                retryable=False,
                original_error=error
            )
        
        # 磁盘空间不足
        if "disk" in error_str.lower() or "space" in error_str.lower():
            message = f"{operation}失败: 磁盘空间不足"
            logger.error(f"{message}: {error_str}")
            return ErrorResult(
                error_type="DISK_SPACE_ERROR",
                message=message,
                suggestion="请清理磁盘空间后重试",
                retryable=False,
                original_error=error
            )
        
        # 通用文件错误
        message = f"{operation}失败 ({error_type_name}): {error_str}"
        logger.error(message)
        return ErrorResult(
            error_type="FILE_ERROR",
            message=message,
            suggestion="请检查文件路径和权限，或查看日志了解详细信息",
            retryable=False,
            original_error=error
        )
    
    @staticmethod
    def log_error(error_result: ErrorResult):
        """记录错误到日志
        
        Args:
            error_result: 错误处理结果
            
        Validates: Requirements 8.8
        """
        log_message = f"[{error_result.error_type}] {error_result.message}"
        
        if error_result.suggestion:
            log_message += f" | 建议: {error_result.suggestion}"
        
        if error_result.retryable:
            log_message += " | 可重试"
        
        logger.error(log_message)
        
        # 如果有原始异常，记录完整的堆栈跟踪
        if error_result.original_error:
            logger.debug(
                "原始异常详情:",
                exc_info=error_result.original_error
            )
    
    @staticmethod
    def format_error_message(
        error_result: ErrorResult,
        include_suggestion: bool = True
    ) -> str:
        """格式化错误信息为用户友好的字符串
        
        Args:
            error_result: 错误处理结果
            include_suggestion: 是否包含建议
            
        Returns:
            格式化的错误信息
            
        Validates: Requirements 8.8
        """
        message = f"❌ {error_result.message}"
        
        if include_suggestion and error_result.suggestion:
            message += f"\n💡 建议: {error_result.suggestion}"
        
        return message


def configure_logging(
    log_file: str = "sentiment_agent.log",
    log_level: int = logging.INFO,
    console_level: int = logging.INFO
):
    """配置日志系统
    
    Args:
        log_file: 日志文件路径
        log_level: 文件日志级别
        console_level: 控制台日志级别
        
    Validates: Requirements 8.8
    """
    # 创建logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)  # 设置为最低级别，由handler控制
    
    # 清除现有的handlers
    logger.handlers.clear()
    
    # 文件处理器
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(log_level)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    
    # 格式化器
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_formatter = logging.Formatter(
        '%(levelname)s - %(message)s'
    )
    
    file_handler.setFormatter(file_formatter)
    console_handler.setFormatter(console_formatter)
    
    # 添加handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    logging.info(f"日志系统已配置: 文件={log_file}, 级别={logging.getLevelName(log_level)}")
