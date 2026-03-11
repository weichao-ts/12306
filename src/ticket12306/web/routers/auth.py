"""登录路由 /api/auth/*"""

from fastapi import APIRouter, Depends

from ticket12306.core.auth import AuthService
from ticket12306.core.session_mgr import SessionManager
from ticket12306.web.deps import get_auth_service, get_session_manager
from ticket12306.web.schemas import ApiResponse, QrCheckRequest, QrCheckResponse, QrCreateResponse

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/qr/create", response_model=ApiResponse)
async def create_qr(auth: AuthService = Depends(get_auth_service)):
    """生成登录二维码"""
    try:
        result = await auth.create_qr()
        return ApiResponse(data=result)
    except Exception as e:
        msg = str(e)
        if "connect" in msg.lower() or "timeout" in msg.lower():
            msg = "连接 12306 服务器失败，请检查网络后重试"
        return ApiResponse(success=False, message=msg)


@router.post("/qr/status", response_model=ApiResponse)
async def check_qr_status(
    req: QrCheckRequest,
    auth: AuthService = Depends(get_auth_service),
):
    """检查二维码扫描状态"""
    try:
        result = await auth.check_qr(req.uuid)
        return ApiResponse(data=result)
    except Exception as e:
        return ApiResponse(success=False, message=str(e))


@router.get("/status", response_model=ApiResponse)
async def login_status(session: SessionManager = Depends(get_session_manager)):
    """获取当前登录状态"""
    is_logged_in = session.is_logged_in
    if is_logged_in:
        # 顺便检查会话是否真的有效
        is_logged_in = await session.check_login()
    return ApiResponse(data={"logged_in": is_logged_in})


@router.post("/logout", response_model=ApiResponse)
async def logout(auth: AuthService = Depends(get_auth_service)):
    """登出"""
    await auth.logout()
    return ApiResponse(message="已登出")
