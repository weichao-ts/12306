from types import SimpleNamespace

import pytest

from ticket12306.web.routers.auth import create_qr, login_status
from ticket12306.web.routers.query import search_stations
from ticket12306.web.routers.tasks import delete_task, get_task, pause_task, resume_task, start_task


@pytest.mark.asyncio
async def test_create_qr_maps_network_errors_to_friendly_message():
    class FakeAuth:
        async def create_qr(self):
            raise RuntimeError("connect timeout to upstream")

    response = await create_qr(auth=FakeAuth())

    assert response.success is False
    assert response.message == "连接 12306 服务器失败，请检查网络后重试"


@pytest.mark.asyncio
async def test_login_status_checks_remote_session_only_when_logged_in():
    called = False

    class FakeSession:
        is_logged_in = True

        async def check_login(self):
            nonlocal called
            called = True
            return False

    response = await login_status(session=FakeSession())

    assert called is True
    assert response.data == {"logged_in": False}


@pytest.mark.asyncio
async def test_login_status_skips_remote_check_when_not_logged_in():
    class FakeSession:
        is_logged_in = False

        async def check_login(self):
            raise AssertionError("should not be called")

    response = await login_status(session=FakeSession())

    assert response.data == {"logged_in": False}


@pytest.mark.asyncio
async def test_search_stations_returns_empty_for_blank_keyword():
    response = await search_stations(keyword="")

    assert response.data == []


@pytest.mark.asyncio
async def test_task_routes_return_not_found_messages(monkeypatch):
    async def return_false(task_id):
        return False

    fake_manager = SimpleNamespace(
        get=lambda task_id: None,
        delete=lambda task_id: False,
        start=return_false,
        pause=return_false,
        resume=return_false,
    )
    monkeypatch.setattr("ticket12306.web.routers.tasks.task_manager", fake_manager)

    detail = await get_task("missing")
    deleted = await delete_task("missing")
    started = await start_task("missing")
    paused = await pause_task("missing")
    resumed = await resume_task("missing")

    assert detail.success is False
    assert detail.message == "任务不存在"
    assert deleted.message == "任务不存在"
    assert started.message == "任务不存在或状态异常"
    assert paused.message == "任务不存在或未在运行"
    assert resumed.message == "任务不存在或未暂停"
