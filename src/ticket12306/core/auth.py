"""12306 扫码登录 + 会话保活"""

import base64

from ticket12306.core.constants import (
    URL_QR_CHECK,
    URL_QR_CREATE,
    URL_UAMAUTH_CLIENT,
    URL_UAMTK,
    URL_USER_LOGIN,
)
from ticket12306.core.session_mgr import session_manager
from ticket12306.utils.logger import logger


class AuthService:
    """扫码登录服务"""

    async def create_qr(self) -> dict:
        """创建登录二维码

        Returns:
            {"uuid": "...", "image": "base64 图片数据"}
        """
        resp = await session_manager.post(URL_QR_CREATE, data={"appid": "otn"})
        result = resp.json()

        if result.get("result_code") != "0":
            raise RuntimeError(f"创建二维码失败: {result.get('result_message', '未知错误')}")

        uuid = result.get("uuid", "")
        image_b64 = result.get("image", "")

        logger.info(f"二维码已生成，UUID: {uuid[:8]}...")
        return {"uuid": uuid, "image": image_b64}

    async def check_qr(self, uuid: str) -> dict:
        """检查二维码扫描状态

        Returns:
            {"status": "waiting|scanned|confirmed|expired", "message": "..."}
        """
        resp = await session_manager.post(
            URL_QR_CHECK,
            data={"uuid": uuid, "appid": "otn"},
        )
        result = resp.json()
        result_code = result.get("result_code", "")

        status_map = {
            "0": "waiting",     # 等待扫码
            "1": "expired",     # 二维码过期
            "2": "scanned",     # 已扫码，等待确认
            "3": "confirmed",   # 已确认
        }

        status = status_map.get(str(result_code), "unknown")

        if status == "confirmed":
            # 扫码确认后，执行登录流程
            uamtk = result.get("uamtk", "")
            await self._complete_login(uamtk)

        return {"status": status, "message": result.get("result_message", "")}

    async def _complete_login(self, uamtk: str) -> None:
        """扫码确认后完成完整登录流程

        流程: userLogin -> uamtk -> uamauthclient
        """
        # 1. userLogin
        resp = await session_manager.post(URL_USER_LOGIN, data={"appid": "otn"})
        logger.debug(f"userLogin 响应: {resp.status}")

        # 2. uamtk - 获取 newapptk
        resp = await session_manager.post(URL_UAMTK, data={"appid": "otn"})
        result = resp.json()
        if result.get("result_code") != 0:
            raise RuntimeError(f"获取 UAMTK 失败: {result}")

        new_tk = result.get("newapptk", "")
        username = result.get("username", "")
        logger.info(f"UAMTK 获取成功，用户: {username}")

        # 3. uamauthclient - 客户端认证
        resp = await session_manager.post(URL_UAMAUTH_CLIENT, data={"tk": new_tk})
        result = resp.json()
        if result.get("result_code") != 0:
            raise RuntimeError(f"客户端认证失败: {result}")

        session_manager.set_logged_in(True)
        session_manager.save_cookies()
        logger.info(f"登录成功！用户: {result.get('username', username)}")

    async def logout(self) -> None:
        """登出"""
        session_manager.set_logged_in(False)
        logger.info("已登出")


# 全局单例
auth_service = AuthService()
