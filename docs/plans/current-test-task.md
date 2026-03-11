# Current Test Task Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为 12306 项目的 Web API 和调度器建立最小回归测试护栏，确保后续可靠性改造有明确边界。

**Architecture:** 测试优先覆盖对用户可见且最容易回归的边界：认证 API、任务 API、系统状态 API、任务调度状态机。通过 monkeypatch 和依赖替换隔离 Scrapling、12306 网络请求和真实通知器。

**Tech Stack:** pytest, pytest-asyncio, FastAPI TestClient, monkeypatch

### Task 1: 认证 API 测试

**Files:**
- Create: `tests/test_web_auth.py`
- Modify: `tests/conftest.py`
- Test: `tests/test_web_auth.py`

**Step 1: Write the failing test**

覆盖场景：
- `POST /api/auth/qr/create` 成功返回 `uuid` 和 `image`
- `POST /api/auth/qr/create` 网络错误时返回用户可读错误
- `GET /api/auth/status` 在 `is_logged_in=True` 且 `check_login()` 失败时返回 `logged_in=false`
- `POST /api/auth/logout` 返回成功

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_web_auth.py -q`
Expected: FAIL，因为当前没有 Web 路由测试基线。

**Step 3: Write minimal implementation**

- 在 `conftest.py` 增加 `TestClient` fixture。
- 使用 monkeypatch 替换 `AuthService` 和 `SessionManager` 的方法，避免真实网络请求。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_web_auth.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/conftest.py tests/test_web_auth.py
git commit -m "test: add auth api coverage"
```

### Task 2: 任务 API 与状态机测试

**Files:**
- Create: `tests/test_web_tasks.py`
- Create: `tests/test_task_manager.py`
- Test: `tests/test_web_tasks.py`
- Test: `tests/test_task_manager.py`

**Step 1: Write the failing test**

覆盖场景：
- `POST /api/tasks` 创建任务后 `GET /api/tasks` 能返回该任务
- `POST /api/tasks/{id}/start` 会把任务状态推进到 `running`
- `POST /api/tasks/{id}/pause` 后状态变为 `paused`
- `DELETE /api/tasks/{id}` 会移除任务并停止 worker
- `TaskManager._on_worker_done()` 在运行态异常退出时把任务置为 `failed`

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_web_tasks.py tests/test_task_manager.py -q`
Expected: FAIL，因为当前没有 API/状态机测试。

**Step 3: Write minimal implementation**

- 通过 monkeypatch 替换 `TicketWorker.run()` 为可控协程。
- 为测试隔离全局 `task_manager` 状态，确保不同 case 间互不污染。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_web_tasks.py tests/test_task_manager.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_web_tasks.py tests/test_task_manager.py
git commit -m "test: cover task api and manager lifecycle"
```

### Task 3: 系统状态 API 测试

**Files:**
- Create: `tests/test_system_status.py`
- Test: `tests/test_system_status.py`

**Step 1: Write the failing test**

覆盖场景：
- `GET /api/system/health` 返回 `{"status": "ok"}`
- `GET /api/system/status` 返回 uptime 字符串
- 当存在运行中任务和 WebSocket 连接数时，状态接口返回正确聚合值

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_system_status.py -q`
Expected: FAIL，因为当前缺少该测试文件，且接口字段还不完整。

**Step 3: Write minimal implementation**

- 使用 monkeypatch 注入 `task_manager.active_count`、`task_manager.total_count`、`ws_manager.connection_count`、`session_manager.is_logged_in`。
- 保证测试不依赖真实应用 uptime 起始时间。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_system_status.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_system_status.py
git commit -m "test: add system status coverage"
```

### Task 4: Worker 关键分支测试

**Files:**
- Create: `tests/test_ticket_worker.py`
- Test: `tests/test_ticket_worker.py`

**Step 1: Write the failing test**

覆盖场景：
- 会话续期失败时，任务置为 `failed` 且 message 包含重新登录提示
- 查到票但未设置乘客时，不触发下单，任务保持 `running`
- 下单成功时，任务置为 `success`
- 下单失败时，任务 message 保留失败原因并继续运行下一轮前广播状态

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_ticket_worker.py -q`
Expected: FAIL，因为当前没有 worker 行为测试。

**Step 3: Write minimal implementation**

- monkeypatch `RateLimiter.wait`、`ticket_query.query`、`ticket_query.filter_trains`、`order_service.submit_order`、`notify_all`、`ws_manager.broadcast_*`。
- 使用单次循环或伪造状态切换，让测试在可控时间内结束。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_ticket_worker.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add tests/test_ticket_worker.py
git commit -m "test: cover ticket worker critical branches"
```

### 验收

- Run: `pytest tests/test_web_auth.py tests/test_web_tasks.py tests/test_task_manager.py tests/test_system_status.py tests/test_ticket_worker.py -q`
- Run: `pytest tests -q`
- 预期行为：
  - 所有测试都不访问真实 12306 网络。
  - 测试之间不会共享残留任务和 WebSocket 状态。
  - 后续改动若破坏 API 响应结构或调度状态机，应有明确失败用例。
