"""FastAPI 应用工厂"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from ticket12306.core.station import station_manager
from ticket12306.utils.logger import logger
from ticket12306.web.ws import ws_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    logger.info("12306 抢票工具启动中...")
    station_manager.ensure_loaded()

    from ticket12306.notify.base import init_notifiers
    init_notifiers()

    ws_manager.start()
    logger.info("服务已就绪")
    yield
    # 关闭
    ws_manager.stop()
    logger.info("服务已关闭")


def create_app() -> FastAPI:
    app = FastAPI(
        title="12306 抢票工具",
        description="自动查票抢票系统",
        version="0.1.0",
        lifespan=lifespan,
    )

    # 注册路由
    from ticket12306.web.routers import auth, query, system, tasks

    app.include_router(auth.router)
    app.include_router(query.router)
    app.include_router(tasks.router)
    app.include_router(system.router)

    # WebSocket 端点
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        await ws_manager.connect(websocket)
        try:
            while True:
                # 保持连接，接收客户端消息（心跳等）
                data = await websocket.receive_text()
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)

    # 静态文件（前端）
    static_dir = Path(__file__).parent.parent / "static"
    if static_dir.exists():
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

    return app
