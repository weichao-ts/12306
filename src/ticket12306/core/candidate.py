"""候补下单"""

from ticket12306.core.constants import (
    URL_CANDIDATE_CONFIRM,
    URL_CANDIDATE_QUERY,
    URL_CANDIDATE_QUEUE,
    URL_CANDIDATE_SUBMIT,
)
from ticket12306.core.session_mgr import session_manager
from ticket12306.utils.logger import logger


class CandidateService:
    """候补订票服务"""

    async def submit(self, secret_str: str, train_date: str) -> dict:
        """提交候补订单

        Returns:
            {"success": bool, "message": str}
        """
        try:
            # 1. 提交候补请求
            logger.info("[候补] 提交候补请求...")
            resp = await session_manager.post(
                URL_CANDIDATE_SUBMIT,
                data={
                    "secretList": secret_str,
                    "train_date": train_date,
                    "tour_flag": "dc",
                },
            )
            result = resp.json()
            if not result.get("status"):
                return {"success": False, "message": f"候补提交失败: {result.get('messages', [])}"}

            # 2. 查询候补排队
            logger.info("[候补] 查询排队信息...")
            resp = await session_manager.post(URL_CANDIDATE_QUEUE)
            result = resp.json()
            queue_count = result.get("data", {}).get("count", "未知")
            logger.info(f"[候补] 当前候补排队: {queue_count}")

            # 3. 确认候补
            logger.info("[候补] 确认候补...")
            resp = await session_manager.post(URL_CANDIDATE_CONFIRM)
            result = resp.json()

            if result.get("status"):
                logger.info("[候补] 候补提交成功")
                return {"success": True, "message": "候补已提交"}
            else:
                return {"success": False, "message": f"候补确认失败: {result.get('messages', [])}"}

        except Exception as e:
            logger.error(f"[候补] 异常: {e}")
            return {"success": False, "message": f"候补异常: {e}"}

    async def query_status(self) -> dict:
        """查询候补状态"""
        try:
            resp = await session_manager.post(URL_CANDIDATE_QUERY)
            return resp.json()
        except Exception as e:
            logger.error(f"[候补] 查询状态异常: {e}")
            return {}


# 全局单例
candidate_service = CandidateService()
