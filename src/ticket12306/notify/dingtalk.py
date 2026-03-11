"""钉钉 Webhook 通知"""

import hashlib
import hmac
import time
import base64
from urllib.parse import quote_plus

import httpx

from ticket12306.notify.base import Notifier
from ticket12306.utils.logger import logger


class DingTalkNotifier(Notifier):
    """钉钉群机器人通知"""

    def __init__(self, webhook: str, secret: str = "") -> None:
        self.webhook = webhook
        self.secret = secret

    def _sign(self) -> str:
        """生成签名 URL 参数"""
        if not self.secret:
            return ""
        timestamp = str(round(time.time() * 1000))
        string_to_sign = f"{timestamp}\n{self.secret}"
        hmac_code = hmac.new(
            self.secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        sign = quote_plus(base64.b64encode(hmac_code))
        return f"&timestamp={timestamp}&sign={sign}"

    async def send(self, title: str, message: str, urgent: bool = False) -> bool:
        url = self.webhook + self._sign()
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"### {title}\n\n{message}",
            },
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=10)
            result = resp.json()

        if result.get("errcode") == 0:
            logger.debug(f"钉钉通知发送成功: {title}")
            return True

        logger.warning(f"钉钉通知发送失败: {result}")
        return False
