"""任务路由 /api/tasks/*"""

from fastapi import APIRouter

from ticket12306.scheduler.models import TicketTask
from ticket12306.scheduler.task_manager import task_manager
from ticket12306.web.schemas import ApiResponse, TaskCreateRequest

router = APIRouter(prefix="/api/tasks", tags=["任务"])


@router.get("", response_model=ApiResponse)
async def list_tasks():
    """获取所有任务"""
    return ApiResponse(data=[t.to_response() for t in task_manager.tasks])


@router.post("", response_model=ApiResponse)
async def create_task(req: TaskCreateRequest):
    """创建抢票任务"""
    task = TicketTask(
        name=req.name,
        from_station=req.from_station,
        to_station=req.to_station,
        train_date=req.train_date,
        train_numbers=req.train_numbers,
        seat_types=req.seat_types,
        passengers=req.passengers,
        candidate_enabled=req.candidate_enabled,
    )
    task_manager.create(task)
    return ApiResponse(data=task.to_response(), message="任务创建成功")


@router.get("/{task_id}", response_model=ApiResponse)
async def get_task(task_id: str):
    """获取任务详情"""
    task = task_manager.get(task_id)
    if not task:
        return ApiResponse(success=False, message="任务不存在")
    return ApiResponse(data=task.to_response())


@router.delete("/{task_id}", response_model=ApiResponse)
async def delete_task(task_id: str):
    """删除任务"""
    if task_manager.delete(task_id):
        return ApiResponse(message="任务已删除")
    return ApiResponse(success=False, message="任务不存在")


@router.post("/{task_id}/start", response_model=ApiResponse)
async def start_task(task_id: str):
    """启动任务"""
    if await task_manager.start(task_id):
        return ApiResponse(message="任务已启动")
    return ApiResponse(success=False, message="任务不存在或状态异常")


@router.post("/{task_id}/pause", response_model=ApiResponse)
async def pause_task(task_id: str):
    """暂停任务"""
    if await task_manager.pause(task_id):
        return ApiResponse(message="任务已暂停")
    return ApiResponse(success=False, message="任务不存在或未在运行")


@router.post("/{task_id}/resume", response_model=ApiResponse)
async def resume_task(task_id: str):
    """恢复任务"""
    if await task_manager.resume(task_id):
        return ApiResponse(message="任务已恢复")
    return ApiResponse(success=False, message="任务不存在或未暂停")
