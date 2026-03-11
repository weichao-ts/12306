"""统一日志模块，支持文件输出和 WebSocket 广播"""

import sys
from collections.abc import Callable

from loguru import logger as _logger

# 移除默认 handler
_logger.remove()

# 控制台输出
_logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level:<7}</level> | <cyan>{name}</cyan> - <level>{message}</level>",
    level="DEBUG",
    colorize=True,
)

# 文件日志
_logger.add(
    "logs/ticket12306_{time:YYYY-MM-DD}.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level:<7} | {name}:{function}:{line} - {message}",
    level="INFO",
    rotation="00:00",
    retention="7 days",
    encoding="utf-8",
)

# WebSocket 广播回调列表
_ws_callbacks: list[Callable] = []


def add_ws_callback(callback: Callable) -> None:
    """注册 WebSocket 日志广播回调"""
    _ws_callbacks.append(callback)


def remove_ws_callback(callback: Callable) -> None:
    """移除 WebSocket 日志广播回调"""
    if callback in _ws_callbacks:
        _ws_callbacks.remove(callback)


def _ws_sink(message) -> None:
    """将日志发送到所有已注册的 WebSocket 回调"""
    record = message.record
    log_entry = {
        "time": record["time"].strftime("%H:%M:%S"),
        "level": record["level"].name,
        "message": record["message"],
        "module": record["name"],
    }
    for callback in _ws_callbacks:
        try:
            callback(log_entry)
        except Exception:
            pass


# 注册 WebSocket sink
_logger.add(_ws_sink, format="{message}", level="INFO")

# 导出
logger = _logger
