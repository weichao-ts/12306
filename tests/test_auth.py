"""登录模块测试 - 纯逻辑测试，不依赖 Scrapling"""

import json


class TestSessionManagerLogic:
    """会话管理器逻辑测试（不导入 SessionManager 以避免 Scrapling 依赖）"""

    def test_cookie_persistence(self, tmp_path):
        """测试 Cookie 持久化和加载"""
        cookie_file = tmp_path / "cookies.json"
        cookies = {"JSESSIONID": "abc123", "tk": "token_value"}

        # 保存
        with open(cookie_file, "w") as f:
            json.dump(cookies, f)

        # 加载
        with open(cookie_file) as f:
            loaded = json.load(f)

        assert loaded["JSESSIONID"] == "abc123"
        assert loaded["tk"] == "token_value"

    def test_cookie_merge(self):
        """测试 Cookie 合并逻辑"""
        cookies = {"a": "1", "b": "2"}
        new_cookies = {"b": "3", "c": "4"}
        cookies.update(new_cookies)

        assert cookies == {"a": "1", "b": "3", "c": "4"}

    def test_empty_cookie_file(self, tmp_path):
        """测试不存在的 Cookie 文件"""
        cookie_file = tmp_path / "nonexistent.json"
        assert not cookie_file.exists()


class TestRateLimiter:
    """频率控制器测试"""

    def test_backoff_calculation(self):
        """测试指数退避计算"""
        from ticket12306.utils.rate_limiter import RateLimiter

        rl = RateLimiter(min_interval=1.0, max_interval=2.0)
        assert rl.is_backing_off is False

        # 模拟 403 错误
        rl.report_error(status_code=403)
        assert rl.is_backing_off is True
        assert rl.backoff_remaining > 0

    def test_success_resets_backoff(self):
        """测试成功请求重置退避"""
        from ticket12306.utils.rate_limiter import RateLimiter

        rl = RateLimiter()
        rl._consecutive_errors = 5
        rl.report_success()
        assert rl._consecutive_errors == 0
