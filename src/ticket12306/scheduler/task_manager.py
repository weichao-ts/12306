"""任务 CRUD + 生命周期管理"""

import asyncio

from ticket12306.scheduler.models import TaskStatus, TicketTask
from ticket12306.utils.logger import logger
from ticket12306.web.ws import ws_manager


class TaskManager:
    """任务管理器，负责任务 CRUD 和工作协程的生命周期"""

    def __init__(self) -> None:
        self._tasks: dict[str, TicketTask] = {}
        self._workers: dict[str, asyncio.Task] = {}

    @property
    def tasks(self) -> list[TicketTask]:
        return list(self._tasks.values())

    @property
    def active_count(self) -> int:
        return sum(1 for t in self._tasks.values() if t.status == TaskStatus.RUNNING)

    def get(self, task_id: str) -> TicketTask | None:
        return self._tasks.get(task_id)

    def create(self, task: TicketTask) -> TicketTask:
        """创建任务"""
        self._tasks[task.task_id] = task
        logger.info(f"任务已创建: {task.name} ({task.task_id})")
        return task

    def delete(self, task_id: str) -> bool:
        """删除任务（同时停止工作协程）"""
        task = self._tasks.get(task_id)
        if not task:
            return False

        self._stop_worker(task_id)
        del self._tasks[task_id]
        logger.info(f"任务已删除: {task.name} ({task_id})")
        return True

    async def start(self, task_id: str) -> bool:
        """启动任务"""
        task = self._tasks.get(task_id)
        if not task:
            return False

        if task.status == TaskStatus.RUNNING:
            return True

        task.status = TaskStatus.RUNNING
        task.message = "运行中"

        # 启动工作协程
        from ticket12306.scheduler.ticket_worker import TicketWorker

        worker = TicketWorker(task)
        self._workers[task_id] = asyncio.create_task(worker.run())
        self._workers[task_id].add_done_callback(lambda _: self._on_worker_done(task_id))

        logger.info(f"任务已启动: {task.name}")
        await self._broadcast_update(task)
        return True

    async def pause(self, task_id: str) -> bool:
        """暂停任务"""
        task = self._tasks.get(task_id)
        if not task or task.status != TaskStatus.RUNNING:
            return False

        task.status = TaskStatus.PAUSED
        task.message = "已暂停"
        self._stop_worker(task_id)
        logger.info(f"任务已暂停: {task.name}")
        await self._broadcast_update(task)
        return True

    async def resume(self, task_id: str) -> bool:
        """恢复任务"""
        task = self._tasks.get(task_id)
        if not task or task.status != TaskStatus.PAUSED:
            return False

        return await self.start(task_id)

    def _stop_worker(self, task_id: str) -> None:
        """停止工作协程"""
        worker = self._workers.pop(task_id, None)
        if worker and not worker.done():
            worker.cancel()

    def _on_worker_done(self, task_id: str) -> None:
        """工作协程结束回调"""
        self._workers.pop(task_id, None)
        task = self._tasks.get(task_id)
        if task and task.status == TaskStatus.RUNNING:
            task.status = TaskStatus.FAILED
            task.message = "工作协程异常退出"

    async def _broadcast_update(self, task: TicketTask) -> None:
        """广播任务状态更新"""
        await ws_manager.broadcast_task_update(task.to_response())


# 全局单例
task_manager = TaskManager()
