"""抢票工作协程（核心循环）"""

import asyncio
from datetime import datetime

from ticket12306.core.order import order_service
from ticket12306.core.query import ticket_query
from ticket12306.core.session_mgr import session_manager
from ticket12306.scheduler.models import TaskStatus, TicketTask
from ticket12306.settings import settings
from ticket12306.utils.logger import logger
from ticket12306.utils.rate_limiter import RateLimiter
from ticket12306.web.ws import ws_manager


class TicketWorker:
    """抢票工作协程，每个任务一个实例"""

    def __init__(self, task: TicketTask) -> None:
        self.task = task
        self.rate_limiter = RateLimiter(
            min_interval=settings.query_interval_min,
            max_interval=settings.query_interval_max,
        )

    async def run(self) -> None:
        """核心抢票循环"""
        task = self.task
        logger.info(f"[{task.name}] 抢票工作协程启动")

        try:
            while task.status == TaskStatus.RUNNING:
                # 1. 频率控制
                await self.rate_limiter.wait()

                # 2. 检查会话是否需要刷新
                if session_manager.needs_refresh():
                    logger.info(f"[{task.name}] 刷新会话...")
                    success = await session_manager.refresh_session()
                    if not success:
                        task.message = "会话已过期，请重新登录"
                        task.status = TaskStatus.FAILED
                        await ws_manager.broadcast_task_update(task.to_response())
                        return

                # 3. 查询余票
                logger.info(f"[{task.name}] 第 {task.query_count + 1} 次查票...")
                trains = await ticket_query.query(
                    train_date=task.train_date,
                    from_station=task.from_station,
                    to_station=task.to_station,
                )

                task.query_count += 1
                task.last_query_time = datetime.now().strftime("%H:%M:%S")

                if not trains:
                    task.message = f"查询返回 0 条结果"
                    self.rate_limiter.report_success()
                    await ws_manager.broadcast_task_update(task.to_response())
                    continue

                # 4. 筛选目标车次 + 检查座位
                available = ticket_query.filter_trains(
                    trains,
                    train_numbers=task.train_numbers or None,
                    seat_types=task.seat_types or None,
                )

                if not available:
                    task.message = f"共 {len(trains)} 趟列车，目标车次无票"
                    self.rate_limiter.report_success()
                    await ws_manager.broadcast_task_update(task.to_response())
                    continue

                # 5. 有票！尝试下单
                for train in available:
                    # 确定购买的座位类型
                    buy_seat = self._select_seat(train)
                    if not buy_seat:
                        continue

                    logger.info(
                        f"[{task.name}] 发现车票！{train.train_code} "
                        f"{train.from_station}->{train.to_station} "
                        f"{train.depart_time} {buy_seat}: {train.seats.get(buy_seat, '')}"
                    )

                    await ws_manager.broadcast_ticket_found({
                        "task_name": task.name,
                        "train_code": train.train_code,
                        "seat_type": buy_seat,
                        "from_station": train.from_station,
                        "to_station": train.to_station,
                        "depart_time": train.depart_time,
                    })

                    # 发送通知
                    await self._notify_ticket_found(train, buy_seat)

                    if not task.passengers:
                        task.message = f"发现车票 {train.train_code} {buy_seat}，但未设置乘客信息"
                        await ws_manager.broadcast_task_update(task.to_response())
                        continue

                    # 尝试下单
                    result = await order_service.submit_order(
                        secret_str=train.secret_str,
                        train_date=task.train_date,
                        from_station=task.from_station,
                        to_station=task.to_station,
                        passenger_names=task.passengers,
                        seat_type=buy_seat,
                    )

                    if result["success"]:
                        task.status = TaskStatus.SUCCESS
                        task.message = f"下单成功！订单号: {result['order_id']}"
                        logger.info(f"[{task.name}] {task.message}")
                        await ws_manager.broadcast_task_update(task.to_response())
                        await self._notify_order_success(train, buy_seat, result["order_id"])
                        return
                    else:
                        logger.warning(f"[{task.name}] 下单失败: {result['message']}")
                        task.message = f"下单失败: {result['message']}，继续抢票..."

                # 6. 候补（如果开启且没有直接购买成功）
                if task.candidate_enabled and task.status == TaskStatus.RUNNING:
                    await self._try_candidate(trains)

                self.rate_limiter.report_success()
                await ws_manager.broadcast_task_update(task.to_response())

        except asyncio.CancelledError:
            logger.info(f"[{task.name}] 工作协程被取消")
        except Exception as e:
            logger.error(f"[{task.name}] 工作协程异常: {e}")
            task.status = TaskStatus.FAILED
            task.message = f"异常: {e}"
            await ws_manager.broadcast_task_update(task.to_response())

    def _select_seat(self, train) -> str | None:
        """按优先级选择有票的座位类型"""
        seat_types = self.task.seat_types or ["二等座", "一等座", "商务座", "硬卧", "软卧", "硬座", "无座"]
        for st in seat_types:
            if train.has_seat(st):
                return st
        return None

    async def _try_candidate(self, trains) -> None:
        """尝试候补下单"""
        from ticket12306.core.candidate import candidate_service

        for train in trains:
            if not train.can_buy:
                # 不可直接购买的车次可能支持候补
                try:
                    result = await candidate_service.submit(
                        secret_str=train.secret_str,
                        train_date=self.task.train_date,
                    )
                    if result.get("success"):
                        self.task.message = f"候补已提交: {train.train_code}"
                        logger.info(f"[{self.task.name}] {self.task.message}")
                        return
                except Exception as e:
                    logger.warning(f"[{self.task.name}] 候补异常: {e}")

    async def _notify_ticket_found(self, train, seat_type: str) -> None:
        """发送发现车票通知"""
        from ticket12306.notify.base import notify_all

        message = (
            f"发现车票！\n"
            f"车次: {train.train_code}\n"
            f"区间: {train.from_station} → {train.to_station}\n"
            f"时间: {train.depart_time} - {train.arrive_time}\n"
            f"座位: {seat_type} ({train.seats.get(seat_type, '')})\n"
            f"任务: {self.task.name}"
        )
        await notify_all(title="发现车票", message=message)

    async def _notify_order_success(self, train, seat_type: str, order_id: str) -> None:
        """发送下单成功通知"""
        from ticket12306.notify.base import notify_all

        message = (
            f"下单成功！\n"
            f"订单号: {order_id}\n"
            f"车次: {train.train_code}\n"
            f"区间: {train.from_station} → {train.to_station}\n"
            f"时间: {train.depart_time}\n"
            f"座位: {seat_type}\n"
            f"请尽快完成支付！"
        )
        await notify_all(title="下单成功", message=message, urgent=True)
