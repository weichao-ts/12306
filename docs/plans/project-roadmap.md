# 12306 Project Roadmap

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 把当前可演示的 12306 抢票工具推进到可持续运行、可诊断、可回归验证的工程化版本。

**Architecture:** 当前系统由 FastAPI Web 层、内存态任务调度器、12306 会话与查票/下单核心模块组成。接下来三个里程碑优先补足状态持久化、链路可靠性、可观测性和测试护栏，再考虑扩展能力。

**Tech Stack:** Python 3.11+, FastAPI, asyncio, loguru, Scrapling/curl-cffi, pytest, Pydantic Settings, Vue3 CDN SPA

## 当前状态

- 产品能力：已具备扫码登录、手动查票、创建抢票任务、基础通知、WebSocket 日志推送和候补尝试。
- 架构成熟度：早期原型阶段。核心状态主要存在内存中，任务和会话只做了局部持久化，服务重启恢复能力弱。
- 测试成熟度：`pytest tests -q` 在 2026-03-09 通过，18 个测试全部通过；但大多是常量或纯逻辑复制测试，未覆盖 API、调度器、会话续期、WebSocket、配置加载。
- 运维成熟度：仅有文件日志和 `/api/system/health`，没有结构化指标、告警、失败分类和任务级诊断字段。

## 假设

- 假设 1：当前仓库仍以单机部署为主，不要求多实例共享任务状态。
- 假设 2：用户仍接受使用 12306 App 扫码登录，不需要用户名密码登录。
- 假设 3：短期内优先保证“登录稳定 + 查票/下单链路可靠 + 可恢复 + 可测试”，暂不引入数据库或消息队列。

## 主要问题

1. 任务生命周期不可靠：[`src/ticket12306/scheduler/task_manager.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/task_manager.py) 只保存内存态任务，服务重启后任务全部丢失，工作协程退出后也只有笼统失败信息。
2. YAML 任务配置未接入启动流程：[`src/ticket12306/scheduler/yaml_loader.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/yaml_loader.py) 存在但未被 [`src/ticket12306/main.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/main.py) 或 [`src/ticket12306/web/app.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/app.py) 调用，文档能力与运行事实不一致。
3. 认证稳定性脆弱：[`src/ticket12306/core/auth.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/auth.py) 和 [`src/ticket12306/core/session_mgr.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/session_mgr.py) 只做了最小 happy path，缺少二维码过期、cookie 恢复、续期失败分类、启动时会话恢复。
4. 查票/下单链路可诊断性不足：[`src/ticket12306/core/query.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/order.py) 和 [`src/ticket12306/core/candidate.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/candidate.py) 大量吞异常后返回通用错误，难以定位是网络、风控、参数、乘客信息还是票务状态问题。
5. 前端可用性和状态同步不足：[`src/ticket12306/static/app.js`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/static/app.js) 依赖轮询和全量刷新，缺少表单校验、错误状态回显、任务恢复展示和关键操作的禁用态。
6. 配置与可观测性不足：[`src/ticket12306/settings.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/settings.py) 只有基础 env 配置，缺少任务恢复策略、日志级别、超时/重试开关、通知开关粒度；[`src/ticket12306/web/routers/system.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/routers/system.py) 未暴露 active tasks、最近失败、session age 等关键信息。
7. 测试护栏严重不足：现有测试未直接调用 [`src/ticket12306/web/app.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/app.py)、[`src/ticket12306/scheduler/ticket_worker.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/ticket_worker.py) 或 [`src/ticket12306/core/session_mgr.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/session_mgr.py)，回归风险高。

## 接下来 3 个里程碑

### Milestone 1: 稳住认证和任务基础设施

**目标**

- 服务重启后可以恢复会话与任务定义。
- 启动阶段能明确加载配置、恢复状态并暴露真实系统状态。
- 为实现 agent 划出最小安全改造范围，不直接碰下单细节。

**可执行任务**

1. 接入 YAML 任务加载到应用启动链路。
   文件：
   [`src/ticket12306/web/app.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/app.py)
   [`src/ticket12306/scheduler/yaml_loader.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/yaml_loader.py)
   风险：重复创建任务、重启后任务 ID 不稳定。
   验证：启动应用后，`GET /api/tasks` 返回 YAML 中的任务；重复启动不会产生重复任务。

2. 增加任务持久化最小方案。
   文件：
   [`src/ticket12306/scheduler/task_manager.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/task_manager.py)
   [`src/ticket12306/scheduler/models.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/models.py)
   [`src/ticket12306/settings.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/settings.py)
   风险：把运行态字段和配置态字段混在一起，导致恢复逻辑难以维护。
   验证：创建任务后重启服务，任务定义仍存在，运行态字段按设计重置或恢复。

3. 增加启动时 Cookie 恢复和登录状态探测。
   文件：
   [`src/ticket12306/core/session_mgr.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/session_mgr.py)
   [`src/ticket12306/web/app.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/app.py)
   风险：加载历史 cookie 但实际已失效，前端错误显示为已登录。
   验证：有 cookie 时启动应用会主动校验会话并刷新 `/api/auth/status` 返回值。

4. 扩展系统状态接口，输出 active tasks、session 状态、最近错误摘要。
   文件：
   [`src/ticket12306/web/routers/system.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/routers/system.py)
   [`src/ticket12306/scheduler/task_manager.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/task_manager.py)
   风险：状态统计散落在多个单例中，接口值不一致。
   验证：`GET /api/system/status` 返回字段稳定，前端刷新后能看到一致的系统状态。

### Milestone 2: 加固查票/下单可靠性和失败分类

**目标**

- 让“无票”“网络异常”“风控/会话过期”“乘客信息错误”“下单失败”可区分。
- 收敛 worker 的失败语义，避免 silent failure 或无限重试。

**可执行任务**

1. 为查票、下单、候补定义统一错误模型和错误码。
   文件：
   [`src/ticket12306/core/query.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/query.py)
   [`src/ticket12306/core/order.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/order.py)
   [`src/ticket12306/core/candidate.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/core/candidate.py)
   风险：调用方改造不完整，导致旧逻辑假定字典字段始终存在。
   验证：worker 日志和任务 message 可区分至少 5 类失败原因。

2. 为 `TicketWorker` 增加失败计数、最近异常、终止条件和退避原因。
   文件：
   [`src/ticket12306/scheduler/ticket_worker.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/ticket_worker.py)
   [`src/ticket12306/scheduler/models.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/scheduler/models.py)
   风险：状态字段过多但没有清晰语义，前端无法消费。
   验证：连续失败时任务状态和 message 符合预期，不会无限静默运行。

3. 为 API 层补输入校验和错误透传边界。
   文件：
   [`src/ticket12306/web/schemas.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/schemas.py)
   [`src/ticket12306/web/routers/auth.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/routers/query.py)
   [`src/ticket12306/web/routers/tasks.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/routers/tasks.py)
   风险：过早做复杂校验，和 12306 实际容忍范围不一致。
   验证：非法日期、空站名、重复乘客名、空任务名能返回明确错误。

4. 前端展示链路状态和失败原因。
   文件：
   [`src/ticket12306/static/app.js`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/static/app.js)
   [`src/ticket12306/static/index.html`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/static/index.html)
   风险：仅显示 message 文本，结构化信息仍然丢失。
   验证：用户能从 UI 直接区分“未登录”“无票”“下单失败”“已暂停”“已成功”。

### Milestone 3: 建立测试和可观测性护栏

**目标**

- 关键模块具备最小回归测试闭环。
- 服务可暴露基本运行指标，便于故障定位和后续告警。

**可执行任务**

1. 为 API 路由建立集成测试基线。
   文件：
   [`tests/test_web_auth.py`](/Users/weichao/workspace/ai-develops/12306/tests/test_web_auth.py)
   [`tests/test_web_tasks.py`](/Users/weichao/workspace/ai-develops/12306/tests/test_web_tasks.py)
   [`tests/test_web_query.py`](/Users/weichao/workspace/ai-develops/12306/tests/test_web_query.py)
   风险：直接触发 Scrapling 真实依赖，导致测试不稳定。
   验证：通过依赖替换或 monkeypatch，`pytest tests/test_web_* -q` 稳定通过。

2. 为调度器和 worker 建立状态机测试。
   文件：
   [`tests/test_task_manager.py`](/Users/weichao/workspace/ai-develops/12306/tests/test_task_manager.py)
   [`tests/test_ticket_worker.py`](/Users/weichao/workspace/ai-develops/12306/tests/test_ticket_worker.py)
   风险：异步任务测试互相污染全局单例。
   验证：覆盖 start/pause/resume/delete、成功下单、会话失效、连续失败退避。

3. 为系统状态和日志引入最小指标输出。
   文件：
   [`src/ticket12306/web/routers/system.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/web/routers/system.py)
   [`src/ticket12306/utils/logger.py`](/Users/weichao/workspace/ai-develops/12306/src/ticket12306/utils/logger.py)
   风险：指标和日志字段不稳定，后续无法持续消费。
   验证：系统接口可返回 total tasks、active tasks、last task error、session age、ws connection count。

4. 更新 README 和运行手册。
   文件：
   [`README.md`](/Users/weichao/workspace/ai-develops/12306/README.md)
   [`docs/plans/project-roadmap.md`](/Users/weichao/workspace/ai-develops/12306/docs/plans/project-roadmap.md)
   风险：文档继续描述未接入或未验证能力。
   验证：README 中的启动、任务加载、恢复与测试说明和代码行为一致。

## 优先级结论

- P0：认证恢复、YAML 任务接入、任务持久化、系统状态接口补强。
- P1：错误模型、worker 失败语义、前端状态展示。
- P2：API/调度器测试、指标输出、README 对齐。

## 当前建议派发顺序

1. 先给实现 agent 做 Milestone 1 的最小闭环，确保“重启不丢配置，状态可观测”。
2. 再给测试 agent 为 Web/API 与调度器补基线，防止 Milestone 2 改坏现有行为。
3. 最后推进错误分类和前端状态展示，把诊断成本降下来。
