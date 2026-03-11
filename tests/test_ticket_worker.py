from types import SimpleNamespace

import pytest

from ticket12306.scheduler.models import TaskStatus, TicketTask
from ticket12306.scheduler.ticket_worker import TicketWorker


class FakeRateLimiter:
    def __init__(self) -> None:
        self.success_calls = 0

    async def wait(self) -> None:
        return None

    def report_success(self) -> None:
        self.success_calls += 1


@pytest.fixture
def worker_task():
    return TicketTask(
        task_id="worker-1",
        name="抢票任务",
        from_station="北京",
        to_station="上海",
        train_date="2026-01-28",
        seat_types=["一等座", "二等座"],
        passengers=["张三"],
    )


def test_select_seat_uses_task_priority(worker_task):
    worker = TicketWorker(worker_task)
    train = SimpleNamespace(has_seat=lambda seat: seat == "二等座")

    assert worker._select_seat(train) == "二等座"


def test_select_seat_uses_default_order_when_not_configured(worker_task):
    worker_task.seat_types = []
    worker = TicketWorker(worker_task)
    train = SimpleNamespace(has_seat=lambda seat: seat == "商务座")

    assert worker._select_seat(train) == "商务座"


@pytest.mark.asyncio
async def test_run_marks_task_failed_when_session_refresh_fails(monkeypatch, worker_task):
    worker_task.status = TaskStatus.RUNNING
    worker = TicketWorker(worker_task)
    worker.rate_limiter = FakeRateLimiter()
    broadcasts = []

    class FakeSessionManager:
        def needs_refresh(self) -> bool:
            return True

        async def refresh_session(self) -> bool:
            return False

    async def fake_broadcast(data):
        broadcasts.append(data)

    monkeypatch.setattr("ticket12306.scheduler.ticket_worker.session_manager", FakeSessionManager())
    monkeypatch.setattr(
        "ticket12306.scheduler.ticket_worker.ws_manager",
        SimpleNamespace(broadcast_task_update=fake_broadcast),
    )

    await worker.run()

    assert worker_task.status == TaskStatus.FAILED
    assert worker_task.message == "会话已过期，请重新登录"
    assert broadcasts[-1]["status"] == TaskStatus.FAILED.value


@pytest.mark.asyncio
async def test_run_reports_empty_query_result_and_continues(monkeypatch, worker_task):
    worker_task.status = TaskStatus.RUNNING
    worker = TicketWorker(worker_task)
    worker.rate_limiter = FakeRateLimiter()
    updates = []

    class FakeSessionManager:
        def needs_refresh(self) -> bool:
            return False

    async def fake_query(**kwargs):
        return []

    def fake_filter_trains(trains, train_numbers=None, seat_types=None):
        return trains

    async def fake_broadcast(data):
        updates.append(data)
        worker_task.status = TaskStatus.PAUSED

    monkeypatch.setattr("ticket12306.scheduler.ticket_worker.session_manager", FakeSessionManager())
    monkeypatch.setattr(
        "ticket12306.scheduler.ticket_worker.ticket_query",
        SimpleNamespace(query=fake_query, filter_trains=fake_filter_trains),
    )
    monkeypatch.setattr(
        "ticket12306.scheduler.ticket_worker.ws_manager",
        SimpleNamespace(broadcast_task_update=fake_broadcast, broadcast_ticket_found=None),
    )

    await worker.run()

    assert worker_task.query_count == 1
    assert worker_task.message == "查询返回 0 条结果"
    assert worker.rate_limiter.success_calls == 1
    assert updates[-1]["query_count"] == 1


@pytest.mark.asyncio
async def test_try_candidate_sets_message_on_success(monkeypatch, worker_task):
    worker = TicketWorker(worker_task)
    trains = [
        SimpleNamespace(can_buy=True, train_code="G1", secret_str="ignore"),
        SimpleNamespace(can_buy=False, train_code="G2", secret_str="secret-2"),
    ]

    class FakeCandidateService:
        async def submit(self, secret_str: str, train_date: str) -> dict:
            assert secret_str == "secret-2"
            assert train_date == worker_task.train_date
            return {"success": True}

    monkeypatch.setattr(
        "ticket12306.core.candidate.candidate_service",
        FakeCandidateService(),
    )

    await worker._try_candidate(trains)

    assert worker_task.message == "候补已提交: G2"
