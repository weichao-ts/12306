"""飞书 Webhook 通知"""

import hashlib
import hmac
import time
import base64

import httpx

from ticket12306.notify.base import Notifier
from ticket12306.utils.logger import logger


class FeishuNotifier(Notifier):
    """飞书群机器人通知"""

    def __init__(self, webhook: str, secret: str = "") -> None:
        self.webhook = webhook
        self.secret = secret

    def _sign(self) -> dict:
        """生成签名参数"""
        if not self.secret:
            return {}
        timestamp = str(int(time.time()))
        string_to_sign = f"{timestamp}\n{self.secret}"
        hmac_code = hmac.new(
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        sign = base64.b64encode(hmac_code).decode("utf-8")
        return {"timestamp": timestamp, "sign": sign}

    async def send(self, title: str, message: str, urgent: bool = False) -> bool:
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "red" if urgent else "blue",
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": message,
                    }
                ],
            },
            **self._sign(),
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(self.webhook, json=payload, timeout=10)
            result = resp.json()

        if result.get("code") == 0 or result.get("StatusCode") == 0:
            logger.debug(f"飞书通知发送成功: {title}")
            return True

        logger.warning(f"飞书通知发送失败: {result}")
        return False
