"""通知接口抽象和统一发送"""

from abc import ABC, abstractmethod

from ticket12306.utils.logger import logger


class Notifier(ABC):
    """通知器抽象基类"""

    @abstractmethod
    async def send(self, title: str, message: str, urgent: bool = False) -> bool:
        """发送通知

        Args:
            title: 通知标题
            message: 通知内容
            urgent: 是否紧急（影响声音提醒等）

        Returns:
            是否发送成功
        """
        ...


# 已注册的通知器列表
_notifiers: list[Notifier] = []


def register_notifier(notifier: Notifier) -> None:
    """注册通知器"""
    _notifiers.append(notifier)


async def notify_all(title: str, message: str, urgent: bool = False) -> None:
    """通过所有已注册的通知器发送通知"""
    for notifier in _notifiers:
        try:
            await notifier.send(title, message, urgent)
        except Exception as e:
            logger.warning(f"通知发送失败 ({notifier.__class__.__name__}): {e}")


def init_notifiers() -> None:
    """根据配置初始化通知器"""
    from ticket12306.settings import settings

    if settings.dingtalk_webhook:
        from ticket12306.notify.dingtalk import DingTalkNotifier

        register_notifier(DingTalkNotifier(settings.dingtalk_webhook, settings.dingtalk_secret))
        logger.info("已启用钉钉通知")

    if settings.feishu_webhook:
        from ticket12306.notify.feishu import FeishuNotifier

        register_notifier(FeishuNotifier(settings.feishu_webhook, settings.feishu_secret))
        logger.info("已启用飞书通知")

    if settings.sound_enabled:
        from ticket12306.notify.sound import SoundNotifier

        register_notifier(SoundNotifier())
        logger.info("已启用声音提醒")
