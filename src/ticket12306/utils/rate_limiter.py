"""请求频率控制，支持随机间隔和指数退避"""

import asyncio
import random
import time


class RateLimiter:
    """自适应请求频率控制器"""

    def __init__(self, min_interval: float = 3.0, max_interval: float = 5.0) -> None:
        self.min_interval = min_interval
        self.max_interval = max_interval
        self._last_request_time: float = 0
        self._backoff_until: float = 0
        self._consecutive_errors: int = 0

    async def wait(self) -> None:
        """等待到可以发送下一个请求的时间"""
        now = time.monotonic()

        # 如果在退避期间，等待更长时间
        if now < self._backoff_until:
            wait_time = self._backoff_until - now
            await asyncio.sleep(wait_time)
            self._last_request_time = time.monotonic()
            return

        # 正常随机间隔
        elapsed = now - self._last_request_time
        interval = random.uniform(self.min_interval, self.max_interval)

        if elapsed < interval:
            await asyncio.sleep(interval - elapsed)

        self._last_request_time = time.monotonic()

    def report_success(self) -> None:
        """报告请求成功，重置退避"""
        self._consecutive_errors = 0

    def report_error(self, status_code: int = 0) -> None:
        """报告请求错误，触发指数退避"""
        self._consecutive_errors += 1

        if status_code in (403, 429):
            # 被限流/封禁，指数退避
            backoff = min(2**self._consecutive_errors * 5, 300)  # 最长 5 分钟
            jitter = random.uniform(0, backoff * 0.3)
            self._backoff_until = time.monotonic() + backoff + jitter
        else:
            # 其他错误，短暂退避
            backoff = min(2**self._consecutive_errors, 30)
            self._backoff_until = time.monotonic() + backoff

    @property
    def is_backing_off(self) -> bool:
        return time.monotonic() < self._backoff_until

    @property
    def backoff_remaining(self) -> float:
        remaining = self._backoff_until - time.monotonic()
        return max(0, remaining)
