"""本地声音提醒（macOS）"""

import asyncio
import sys

from ticket12306.notify.base import Notifier
from ticket12306.utils.logger import logger


class SoundNotifier(Notifier):
    """系统声音提醒"""

    # macOS 系统自带提示音
    NORMAL_SOUND = "/System/Library/Sounds/Glass.aiff"
    URGENT_SOUND = "/System/Library/Sounds/Sosumi.aiff"

    async def send(self, title: str, message: str, urgent: bool = False) -> bool:
        if sys.platform != "darwin":
            logger.debug("声音提醒仅支持 macOS")
            return False

        sound_file = self.URGENT_SOUND if urgent else self.NORMAL_SOUND

        try:
            # 播放 3 次提示音（紧急时）
            repeat = 3 if urgent else 1
            for i in range(repeat):
                process = await asyncio.create_subprocess_exec(
                    "afplay", sound_file,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                await process.wait()
                if i < repeat - 1:
                    await asyncio.sleep(0.5)

            logger.debug(f"声音提醒已播放: {title}")
            return True
        except Exception as e:
            logger.warning(f"声音提醒失败: {e}")
            return False
