"""系统状态路由 /api/system/*"""

import time

from fastapi import APIRouter

from ticket12306.core.session_mgr import session_manager
from ticket12306.web.schemas import ApiResponse

router = APIRouter(prefix="/api/system", tags=["系统"])

_start_time = time.time()


@router.get("/status", response_model=ApiResponse)
async def system_status():
    """获取系统状态"""
    uptime_seconds = int(time.time() - _start_time)
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return ApiResponse(
        data={
            "logged_in": session_manager.is_logged_in,
            "uptime": f"{hours}h {minutes}m {seconds}s",
        }
    )


@router.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}
