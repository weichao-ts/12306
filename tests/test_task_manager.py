import asyncio

import pytest

from ticket12306.scheduler.models import TaskStatus, TicketTask
from ticket12306.scheduler.task_manager import TaskManager


class DummyAsyncTask:
    def __init__(self) -> None:
        self.cancel_called = False
        self.callbacks = []

    def add_done_callback(self, callback) -> None:
        self.callbacks.append(callback)

    def cancel(self) -> None:
        self.cancel_called = True

    def done(self) -> bool:
        return False


@pytest.fixture
def ticket_task():
    return TicketTask(
        task_id="task-1",
        name="测试任务",
        from_station="北京",
        to_station="上海",
        train_date="2026-01-28",
    )


@pytest.mark.asyncio
async def test_start_sets_running_state_and_schedules_worker(monkeypatch, ticket_task):
    manager = TaskManager()
    events = []
    created_tasks = []

    class FakeWorker:
        def __init__(self, task) -> None:
            self.task = task

        async def run(self) -> None:
            return None

    async def fake_broadcast(self, task):
        events.append(task.task_id)

    def fake_create_task(coro):
        created_tasks.append(coro)
        return DummyAsyncTask()

    monkeypatch.setattr("ticket12306.scheduler.task_manager.TaskManager._broadcast_update", fake_broadcast)
    monkeypatch.setattr("ticket12306.scheduler.ticket_worker.TicketWorker", FakeWorker)
    monkeypatch.setattr("ticket12306.scheduler.task_manager.asyncio.create_task", fake_create_task)

    manager.create(ticket_task)
    result = await manager.start(ticket_task.task_id)

    assert result is True
    assert ticket_task.status == TaskStatus.RUNNING
    assert ticket_task.message == "运行中"
    assert ticket_task.task_id in manager._workers
    assert events == [ticket_task.task_id]
    assert len(created_tasks) == 1
    created_tasks[0].close()


@pytest.mark.asyncio
async def test_pause_updates_state_cancels_worker_and_broadcasts(monkeypatch, ticket_task):
    manager = TaskManager()
    events = []
    worker_task = DummyAsyncTask()

    async def fake_broadcast(self, task):
        events.append(task.status)

    monkeypatch.setattr("ticket12306.scheduler.task_manager.TaskManager._broadcast_update", fake_broadcast)

    ticket_task.status = TaskStatus.RUNNING
    manager.create(ticket_task)
    manager._workers[ticket_task.task_id] = worker_task

    result = await manager.pause(ticket_task.task_id)

    assert result is True
    assert ticket_task.status == TaskStatus.PAUSED
    assert ticket_task.message == "已暂停"
    assert worker_task.cancel_called is True
    assert ticket_task.task_id not in manager._workers
    assert events == [TaskStatus.PAUSED]


def test_delete_stops_worker_and_removes_task(ticket_task):
    manager = TaskManager()
    worker_task = DummyAsyncTask()
    manager.create(ticket_task)
    manager._workers[ticket_task.task_id] = worker_task

    result = manager.delete(ticket_task.task_id)

    assert result is True
    assert worker_task.cancel_called is True
    assert manager.get(ticket_task.task_id) is None


def test_on_worker_done_marks_running_task_failed(ticket_task):
    manager = TaskManager()
    ticket_task.status = TaskStatus.RUNNING
    manager.create(ticket_task)
    manager._workers[ticket_task.task_id] = DummyAsyncTask()

    manager._on_worker_done(ticket_task.task_id)

    assert ticket_task.status == TaskStatus.FAILED
    assert ticket_task.message == "工作协程异常退出"
    assert ticket_task.task_id not in manager._workers


def test_on_worker_done_keeps_non_running_task_unchanged(ticket_task):
    manager = TaskManager()
    ticket_task.status = TaskStatus.SUCCESS
    ticket_task.message = "已完成"
    manager.create(ticket_task)
    manager._workers[ticket_task.task_id] = DummyAsyncTask()

    manager._on_worker_done(ticket_task.task_id)

    assert ticket_task.status == TaskStatus.SUCCESS
    assert ticket_task.message == "已完成"
