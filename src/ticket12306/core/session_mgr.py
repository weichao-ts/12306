"""Scrapling 会话封装，管理 12306 连接和 Cookie"""

import json
import time
from pathlib import Path

from ticket12306.settings import settings
from ticket12306.utils.logger import logger

# 会话保活间隔（秒）
SESSION_REFRESH_INTERVAL = 25 * 60  # 25 分钟


class SessionManager:
    """12306 会话管理器

    封装 Scrapling Fetcher，管理 Cookie 持久化和会话保活。
    使用 curl-cffi TLS 指纹伪装。
    """

    def __init__(self) -> None:
        self._cookies: dict[str, str] = {}
        self._last_refresh: float = 0
        self._is_logged_in: bool = False
        self._session_dir = settings.session_dir

    @property
    def is_logged_in(self) -> bool:
        return self._is_logged_in

    @property
    def cookies(self) -> dict[str, str]:
        return self._cookies.copy()

    def _ensure_session_dir(self) -> None:
        self._session_dir.mkdir(parents=True, exist_ok=True)

    def _cookie_file(self) -> Path:
        self._ensure_session_dir()
        return self._session_dir / "cookies.json"

    def save_cookies(self) -> None:
        """持久化 Cookie 到文件"""
        path = self._cookie_file()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._cookies, f, ensure_ascii=False, indent=2)
        logger.debug("Cookie 已保存")

    def load_cookies(self) -> bool:
        """从文件加载 Cookie"""
        path = self._cookie_file()
        if not path.exists():
            return False
        try:
            with open(path, encoding="utf-8") as f:
                self._cookies = json.load(f)
            logger.info("已加载保存的 Cookie")
            return True
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"加载 Cookie 失败: {e}")
            return False

    def update_cookies(self, cookies: dict[str, str]) -> None:
        """更新 Cookie"""
        self._cookies.update(cookies)
        self.save_cookies()

    def set_logged_in(self, logged_in: bool = True) -> None:
        self._is_logged_in = logged_in
        if logged_in:
            self._last_refresh = time.monotonic()

    def needs_refresh(self) -> bool:
        """检查会话是否需要刷新"""
        if not self._is_logged_in:
            return False
        elapsed = time.monotonic() - self._last_refresh
        return elapsed >= SESSION_REFRESH_INTERVAL

    async def get(self, url: str, params: dict | None = None, **kwargs) -> "Response":
        """发送 GET 请求"""
        return await self._request("GET", url, params=params, **kwargs)

    async def post(self, url: str, data: dict | None = None, json_data: dict | None = None, **kwargs) -> "Response":
        """发送 POST 请求"""
        return await self._request("POST", url, data=data, json_data=json_data, **kwargs)

    async def _request(self, method: str, url: str, **kwargs) -> "Response":
        """统一请求方法"""
        import asyncio

        params = kwargs.pop("params", None)
        data = kwargs.pop("data", None)
        json_data = kwargs.pop("json_data", None)
        headers = kwargs.pop("headers", {})

        # 添加常用请求头
        default_headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "X-Requested-With": "XMLHttpRequest",
            "Origin": "https://kyfw.12306.cn",
            "Referer": "https://kyfw.12306.cn/otn/leftTicket/init",
        }
        default_headers.update(headers)

        request_kwargs = {
            "stealthy_headers": True,
            "impersonate": "chrome",
            "timeout": 60,
            "retries": 3,
            "retry_delay": 2,
            "cookies": self._cookies,
            "headers": default_headers,
            **kwargs,
        }

        if settings.proxy_url:
            request_kwargs["proxy"] = settings.proxy_url

        if params:
            request_kwargs["params"] = params

        # 延迟导入 Scrapling（避免模块级依赖）
        from scrapling.fetchers import Fetcher

        # Scrapling Fetcher 是同步的，在线程池中运行
        loop = asyncio.get_event_loop()

        if method == "GET":
            response = await loop.run_in_executor(None, lambda: Fetcher.get(url, **request_kwargs))
        else:
            if json_data is not None:
                request_kwargs["json"] = json_data
            elif data is not None:
                request_kwargs["data"] = data
            response = await loop.run_in_executor(None, lambda: Fetcher.post(url, **request_kwargs))

        # 从响应中提取并更新 Cookie
        self._extract_cookies(response)

        return response

    def _extract_cookies(self, response) -> None:
        """从响应中提取 Cookie 并更新"""
        try:
            # Scrapling 响应有 cookies 属性
            if hasattr(response, "cookies") and response.cookies:
                for name, value in response.cookies.items():
                    self._cookies[name] = value
        except Exception:
            pass

    async def check_login(self) -> bool:
        """检查当前会话是否有效"""
        from ticket12306.core.constants import URL_LOGIN_CHECK

        try:
            resp = await self.post(URL_LOGIN_CHECK)
            result = resp.json()
            valid = result.get("data", {}).get("flag", False)
            self._is_logged_in = valid
            if valid:
                self._last_refresh = time.monotonic()
            return valid
        except Exception as e:
            logger.warning(f"检查登录状态失败: {e}")
            self._is_logged_in = False
            return False

    async def refresh_session(self) -> bool:
        """刷新会话保活"""
        from ticket12306.core.constants import URL_UAMTK, URL_UAMAUTH_CLIENT

        try:
            # 调用 uamtk 续期
            resp = await self.post(URL_UAMTK, data={"appid": "otn"})
            result = resp.json()
            if result.get("result_code") != 0:
                logger.warning(f"会话续期失败: {result}")
                self._is_logged_in = False
                return False

            tk = result.get("newapptk", "")

            # 调用 uamauthclient
            resp = await self.post(URL_UAMAUTH_CLIENT, data={"tk": tk})
            result = resp.json()
            if result.get("result_code") == 0:
                self._last_refresh = time.monotonic()
                logger.info("会话续期成功")
                return True

            logger.warning(f"会话续期失败: {result}")
            self._is_logged_in = False
            return False
        except Exception as e:
            logger.error(f"会话续期异常: {e}")
            self._is_logged_in = False
            return False


# 全局单例
session_manager = SessionManager()
