# Current Build Task Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在不引入数据库的前提下，补齐任务加载、任务持久化和启动恢复，让 12306 服务具备最小可恢复能力。

**Architecture:** 继续沿用单机单进程架构，把“任务定义持久化”和“YAML 启动加载”放在调度器与应用启动阶段完成。运行态字段与配置态字段分离，避免重启后误恢复运行中的协程状态。

**Tech Stack:** FastAPI lifespan, Pydantic models, JSON/YAML file persistence, pytest, monkeypatch

### Task 1: 接入 YAML 任务启动加载

**Files:**
- Modify: `src/ticket12306/web/app.py`
- Modify: `src/ticket12306/scheduler/yaml_loader.py`
- Test: `tests/test_yaml_loader.py`

**Step 1: Write the failing test**

写一个应用启动测试，构造临时 `tasks.yaml`，断言应用生命周期启动后 `task_manager.tasks` 包含配置中的任务，重复启动不会重复创建。

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_yaml_loader.py -q`
Expected: FAIL，因为当前启动流程没有调用 `load_tasks_from_yaml()`。

**Step 3: Write minimal implementation**

- 在 `lifespan()` 启动阶段调用 `load_tasks_from_yaml()`。
- 在 `yaml_loader.py` 中增加去重策略，避免同名/同参数任务在重复启动时重复导入。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_yaml_loader.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/ticket12306/web/app.py src/ticket12306/scheduler/yaml_loader.py tests/test_yaml_loader.py
git commit -m "feat: load startup tasks from yaml"
```

### Task 2: 增加任务定义持久化

**Files:**
- Modify: `src/ticket12306/scheduler/models.py`
- Modify: `src/ticket12306/scheduler/task_manager.py`
- Modify: `src/ticket12306/settings.py`
- Test: `tests/test_task_persistence.py`

**Step 1: Write the failing test**

写测试覆盖：
- `create()` 后任务定义写入持久化文件。
- 新建 `TaskManager` 实例可从持久化文件恢复任务。
- 恢复后 `status` 回到 `pending`，`query_count` 和 `last_query_time` 按设计重置。

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_task_persistence.py -q`
Expected: FAIL，因为当前 `TaskManager` 没有持久化逻辑。

**Step 3: Write minimal implementation**

- 在 `Settings` 中增加任务状态文件路径，例如 `task_state_path`。
- 为 `TicketTask` 增加“配置态导出”方法，例如 `to_persisted_dict()`。
- 在 `TaskManager.create/delete` 和必要生命周期节点触发保存。
- 增加 `TaskManager.load_persisted_tasks()`，只恢复配置态字段。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_task_persistence.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/ticket12306/scheduler/models.py src/ticket12306/scheduler/task_manager.py src/ticket12306/settings.py tests/test_task_persistence.py
git commit -m "feat: persist task definitions across restarts"
```

### Task 3: 启动时恢复 Cookie 并校验登录状态

**Files:**
- Modify: `src/ticket12306/core/session_mgr.py`
- Modify: `src/ticket12306/web/app.py`
- Test: `tests/test_session_bootstrap.py`

**Step 1: Write the failing test**

写测试覆盖：
- 本地存在 cookie 文件时，启动流程会调用 `load_cookies()`。
- `load_cookies()` 成功后会执行一次 `check_login()`。
- 校验失败时，`session_manager.is_logged_in` 为 `False`。

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_session_bootstrap.py -q`
Expected: FAIL，因为当前启动流程不恢复 cookie，也不做启动校验。

**Step 3: Write minimal implementation**

- 在应用启动阶段调用 `session_manager.load_cookies()`。
- 加载成功时执行 `check_login()`，并记录成功/失败日志。
- 不要在启动阶段抛出未处理异常，避免因为会话问题阻塞服务启动。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_session_bootstrap.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/ticket12306/core/session_mgr.py src/ticket12306/web/app.py tests/test_session_bootstrap.py
git commit -m "feat: restore session cookies on startup"
```

### Task 4: 扩展系统状态接口

**Files:**
- Modify: `src/ticket12306/web/routers/system.py`
- Modify: `src/ticket12306/scheduler/task_manager.py`
- Test: `tests/test_system_status.py`

**Step 1: Write the failing test**

写测试覆盖 `/api/system/status` 返回：
- `logged_in`
- `active_tasks`
- `total_tasks`
- `ws_connections`
- `uptime`

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_system_status.py -q`
Expected: FAIL，因为当前接口只返回 `logged_in` 和 `uptime`。

**Step 3: Write minimal implementation**

- 为 `TaskManager` 增加 `total_count` 等只读统计属性。
- 在 `system.py` 组合 `session_manager`、`task_manager`、`ws_manager` 的状态。
- 保持响应字段可被前端直接消费。

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_system_status.py -q`
Expected: PASS

**Step 5: Commit**

```bash
git add src/ticket12306/web/routers/system.py src/ticket12306/scheduler/task_manager.py tests/test_system_status.py
git commit -m "feat: expose richer system status"
```

### 验收

- Run: `pytest tests/test_yaml_loader.py tests/test_task_persistence.py tests/test_session_bootstrap.py tests/test_system_status.py -q`
- Run: `pytest tests -q`
- 手工验证：
  - 准备 `config/tasks.yaml` 后启动服务，`GET /api/tasks` 可见预加载任务。
  - 创建任务后重启服务，任务定义仍存在。
  - 存在 cookie 文件时启动服务，`GET /api/auth/status` 与真实会话一致。
  - `GET /api/system/status` 字段完整且数值合理。
