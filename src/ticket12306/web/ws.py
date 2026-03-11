"""WebSocket 实时推送管理"""

import asyncio
import json

from fastapi import WebSocket

from ticket12306.utils.logger import add_ws_callback, remove_ws_callback, logger


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []
        self._log_queue: asyncio.Queue | None = None
        self._broadcast_task: asyncio.Task | None = None

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)
        logger.info(f"WebSocket 已连接，当前连接数: {len(self._connections)}")

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)
        logger.info(f"WebSocket 已断开，当前连接数: {len(self._connections)}")

    async def broadcast(self, message: dict) -> None:
        """广播消息到所有连接"""
        if not self._connections:
            return

        data = json.dumps(message, ensure_ascii=False)
        disconnected = []

        for ws in self._connections:
            try:
                await ws.send_text(data)
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            self.disconnect(ws)

    async def broadcast_log(self, log_entry: dict) -> None:
        """广播日志消息"""
        await self.broadcast({"type": "log", "data": log_entry})

    async def broadcast_task_update(self, task_data: dict) -> None:
        """广播任务状态更新"""
        await self.broadcast({"type": "task_update", "data": task_data})

    async def broadcast_ticket_found(self, ticket_data: dict) -> None:
        """广播发现车票"""
        await self.broadcast({"type": "ticket_found", "data": ticket_data})

    def start(self) -> None:
        """启动日志广播"""
        self._log_queue = asyncio.Queue()

        def on_log(log_entry: dict) -> None:
            if self._log_queue:
                try:
                    self._log_queue.put_nowait(log_entry)
                except asyncio.QueueFull:
                    pass

        add_ws_callback(on_log)
        self._broadcast_task = asyncio.create_task(self._log_broadcaster())

    async def _log_broadcaster(self) -> None:
        """后台日志广播协程"""
        while True:
            try:
                log_entry = await self._log_queue.get()
                await self.broadcast_log(log_entry)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    def stop(self) -> None:
        if self._broadcast_task:
            self._broadcast_task.cancel()


# 全局单例
ws_manager = ConnectionManager()
