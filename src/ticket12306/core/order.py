"""9 步完整下单流程"""

import re
import time
from urllib.parse import unquote

from ticket12306.core.constants import (
    SEAT_TYPE_MAP,
    TICKET_TYPE_ADULT,
    URL_CHECK_ORDER,
    URL_CONFIRM_SINGLE,
    URL_GET_PASSENGERS,
    URL_GET_QUEUE_COUNT,
    URL_INIT_DC,
    URL_ORDER_RESULT,
    URL_QUERY_ORDER_WAIT,
    URL_SUBMIT_ORDER,
)
from ticket12306.core.session_mgr import session_manager
from ticket12306.utils.logger import logger


class OrderService:
    """下单服务，实现完整的 9 步购票流程"""

    async def submit_order(
        self,
        secret_str: str,
        train_date: str,
        from_station: str,
        to_station: str,
        passenger_names: list[str],
        seat_type: str = "二等座",
    ) -> dict:
        """完整下单流程

        步骤:
        1. submitOrderRequest - 提交订单请求
        2. initDc - 初始化下单页面，获取 token
        3. getPassengerDTOs - 获取乘客信息
        4. 匹配目标乘客
        5. checkOrderInfo - 检查订单信息
        6. getQueueCount - 获取排队人数
        7. confirmSingleForQueue - 确认下单
        8. queryOrderWaitTime - 轮询等待出票
        9. resultOrderForDcQueue - 获取出票结果

        Returns:
            {"success": bool, "order_id": str, "message": str}
        """
        try:
            # 步骤 1: 提交订单请求
            logger.info(f"[下单] 步骤 1/9: 提交订单请求 {from_station}->{to_station}")
            resp = await session_manager.post(
                URL_SUBMIT_ORDER,
                data={
                    "secretStr": unquote(secret_str),
                    "train_date": train_date,
                    "back_train_date": train_date,
                    "tour_flag": "dc",
                    "purpose_codes": "ADULT",
                    "query_from_station_name": from_station,
                    "query_to_station_name": to_station,
                },
            )
            result = resp.json()
            if not result.get("status"):
                return {"success": False, "order_id": "", "message": f"提交订单失败: {result.get('messages', [])}"}

            # 步骤 2: 初始化下单页面
            logger.info("[下单] 步骤 2/9: 初始化下单页面")
            resp = await session_manager.post(URL_INIT_DC, data={"_json_att": ""})
            html = resp.body.decode("utf-8") if isinstance(resp.body, bytes) else str(resp.body)

            # 提取 token
            token_match = re.search(r"globalRepeatSubmitToken\s*=\s*'([^']+)'", html)
            key_check_match = re.search(r"'key_check_isChange':'([^']+)'", html)
            left_ticket_match = re.search(r"'leftTicketStr':'([^']+)'", html)

            if not all([token_match, key_check_match, left_ticket_match]):
                return {"success": False, "order_id": "", "message": "获取下单 token 失败"}

            token = token_match.group(1)
            key_check = key_check_match.group(1)
            left_ticket_str = left_ticket_match.group(1)

            # 步骤 3: 获取乘客信息
            logger.info("[下单] 步骤 3/9: 获取乘客信息")
            resp = await session_manager.post(
                URL_GET_PASSENGERS,
                data={"_json_att": "", "REPEAT_SUBMIT_TOKEN": token},
            )
            result = resp.json()
            passengers_data = result.get("data", {}).get("normal_passengers", [])

            if not passengers_data:
                return {"success": False, "order_id": "", "message": "未找到乘客信息，请先在 12306 添加联系人"}

            # 步骤 4: 匹配目标乘客
            logger.info("[下单] 步骤 4/9: 匹配乘客信息")
            selected_passengers = []
            for name in passenger_names:
                for p in passengers_data:
                    if p.get("passenger_name") == name:
                        selected_passengers.append(p)
                        break
                else:
                    return {"success": False, "order_id": "", "message": f"未找到乘客: {name}"}

            # 构建乘客票信息
            seat_code = SEAT_TYPE_MAP.get(seat_type, "O")
            passenger_ticket_str = []
            old_passenger_str = []
            for p in selected_passengers:
                passenger_ticket_str.append(
                    f"{seat_code},0,{TICKET_TYPE_ADULT},{p['passenger_name']},"
                    f"{p['passenger_id_type_code']},{p['passenger_id_no']},"
                    f"{p.get('mobile_no', '')},N,{p.get('allEncStr', '')}"
                )
                old_passenger_str.append(
                    f"{p['passenger_name']},{p['passenger_id_type_code']},"
                    f"{p['passenger_id_no']},{TICKET_TYPE_ADULT}_"
                )

            passenger_ticket = "_".join(passenger_ticket_str)
            old_passenger = "".join(old_passenger_str)

            # 步骤 5: 检查订单
            logger.info("[下单] 步骤 5/9: 检查订单信息")
            resp = await session_manager.post(
                URL_CHECK_ORDER,
                data={
                    "cancel_flag": "2",
                    "bed_level_order_num": "000000000000000000000000000000",
                    "passengerTicketStr": passenger_ticket,
                    "oldPassengerStr": old_passenger,
                    "tour_flag": "dc",
                    "randCode": "",
                    "whatsSelect": "1",
                    "_json_att": "",
                    "REPEAT_SUBMIT_TOKEN": token,
                },
            )
            result = resp.json()
            if not result.get("data", {}).get("submitStatus"):
                return {"success": False, "order_id": "", "message": f"订单检查失败: {result.get('data', {}).get('errMsg', '')}"}

            # 步骤 6: 获取排队计数
            logger.info("[下单] 步骤 6/9: 获取排队人数")
            # 日期格式转换: 2026-01-28 -> Wed Jan 28 2026 00:00:00 GMT+0800
            from datetime import datetime

            dt = datetime.strptime(train_date, "%Y-%m-%d")
            train_date_gmt = dt.strftime("%a %b %d %Y 00:00:00 GMT+0800 (中国标准时间)")

            resp = await session_manager.post(
                URL_GET_QUEUE_COUNT,
                data={
                    "train_date": train_date_gmt,
                    "train_no": "",
                    "stationTrainCode": "",
                    "seatType": seat_code,
                    "fromStationTelecode": "",
                    "toStationTelecode": "",
                    "leftTicket": left_ticket_str,
                    "purpose_codes": "00",
                    "train_location": "",
                    "_json_att": "",
                    "REPEAT_SUBMIT_TOKEN": token,
                },
            )
            result = resp.json()
            queue_count = result.get("data", {}).get("count", "0")
            logger.info(f"[下单] 当前排队人数: {queue_count}")

            # 步骤 7: 确认下单
            logger.info("[下单] 步骤 7/9: 确认下单")
            resp = await session_manager.post(
                URL_CONFIRM_SINGLE,
                data={
                    "passengerTicketStr": passenger_ticket,
                    "oldPassengerStr": old_passenger,
                    "randCode": "",
                    "purpose_codes": "00",
                    "key_check_isChange": key_check,
                    "leftTicketStr": left_ticket_str,
                    "train_location": "",
                    "choose_seats": "",
                    "seatDetailType": "000",
                    "whatsSelect": "1",
                    "roomType": "00",
                    "dwAll": "N",
                    "_json_att": "",
                    "REPEAT_SUBMIT_TOKEN": token,
                },
            )
            result = resp.json()
            if not result.get("data", {}).get("submitStatus"):
                return {"success": False, "order_id": "", "message": f"确认下单失败: {result.get('data', {}).get('errMsg', '')}"}

            # 步骤 8: 轮询等待出票
            logger.info("[下单] 步骤 8/9: 等待出票...")
            order_id = await self._wait_for_order(token)

            if not order_id:
                return {"success": False, "order_id": "", "message": "等待出票超时"}

            # 步骤 9: 获取结果
            logger.info(f"[下单] 步骤 9/9: 出票成功！订单号: {order_id}")
            return {"success": True, "order_id": order_id, "message": "下单成功！"}

        except Exception as e:
            logger.error(f"[下单] 异常: {e}")
            return {"success": False, "order_id": "", "message": f"下单异常: {e}"}

    async def _wait_for_order(self, token: str, max_wait: int = 60) -> str:
        """轮询等待出票结果

        Returns:
            订单号，超时返回空字符串
        """
        import asyncio

        start = time.monotonic()
        while time.monotonic() - start < max_wait:
            await asyncio.sleep(1)
            try:
                resp = await session_manager.get(
                    URL_QUERY_ORDER_WAIT,
                    params={
                        "random": str(int(time.time() * 1000)),
                        "tourFlag": "dc",
                        "_json_att": "",
                        "REPEAT_SUBMIT_TOKEN": token,
                    },
                )
                result = resp.json()
                data = result.get("data", {})

                order_id = data.get("orderId")
                if order_id:
                    return order_id

                wait_time = data.get("waitTime", -1)
                if wait_time == -1:
                    # 出票失败
                    msg = data.get("msg", "未知错误")
                    logger.warning(f"[下单] 出票失败: {msg}")
                    return ""

                if wait_time == -2:
                    # 排队中
                    logger.info(f"[下单] 排队中，等待...")
                    continue

                if wait_time == -3:
                    # 已出票，需要再确认
                    order_id = data.get("orderId", "")
                    return order_id

                logger.info(f"[下单] 等待出票，预计 {wait_time} 秒")

            except Exception as e:
                logger.warning(f"[下单] 查询出票状态异常: {e}")

        return ""


# 全局单例
order_service = OrderService()
