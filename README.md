# 12306 抢票工具

24 小时自动查票抢票工具，支持多任务并发监控、Web 实时界面、钉钉/飞书通知和声音提醒。

## 功能特性

- **扫码登录** - 使用 12306 官方 APP 扫码，安全可靠
- **自动查票** - 循环查询余票，发现有票自动下单
- **多任务并发** - 同时监控多个车次/日期/区间
- **候补购票** - 无票时自动提交候补订单
- **实时推送** - WebSocket 实时日志、任务状态推送
- **多渠道通知** - 钉钉/飞书 Webhook + macOS 声音提醒
- **防封策略** - TLS 指纹伪装、随机间隔、指数退避
- **Web 界面** - Vue3 + TailwindCSS 单页应用，无需构建

## 技术栈

| 组件 | 选型 |
|------|------|
| 爬虫 | Scrapling (curl-cffi TLS 指纹伪装) |
| Web 后端 | FastAPI + WebSocket |
| 前端 | Vue3 CDN + TailwindCSS CDN |
| 异步 | asyncio |
| 日志 | loguru |
| 通知 | httpx (钉钉/飞书) + afplay (macOS) |

## 快速开始

### 1. 安装依赖

```bash
# 推荐使用 uv
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# 安装浏览器（扫码登录需要）
python -m playwright install chromium
```

### 2. 配置

```bash
cp .env.example .env
# 编辑 .env 配置通知 Webhook 等
```

### 3. 获取车站数据

```bash
python scripts/fetch_stations.py
```

### 4. 启动服务

```bash
# 方式一：直接运行
python -m ticket12306.main

# 方式二：使用命令行入口
ticket12306

# 方式三：开发模式（自动重载）
DEBUG=true python -m ticket12306.main
```

访问 http://localhost:8000 进入 Web 界面。

### 5. 使用

1. 在「登录」页面扫码登录
2. 在「查票」页面手动查询验证
3. 在「抢票任务」页面创建自动抢票任务
4. 在「日志」页面查看实时运行日志

## YAML 任务配置

支持通过 YAML 文件预配置抢票任务：

```bash
cp config/tasks.example.yaml config/tasks.yaml
# 编辑 tasks.yaml 配置你的抢票任务
```

配置格式参见 `config/tasks.example.yaml`。

## 项目结构

```
src/ticket12306/
├── main.py               # 入口
├── settings.py            # 配置
├── core/                  # 核心业务
│   ├── auth.py            # 扫码登录
│   ├── query.py           # 余票查询
│   ├── order.py           # 下单流程
│   ├── candidate.py       # 候补下单
│   └── station.py         # 车站映射
├── scheduler/             # 任务调度
│   ├── models.py          # 数据模型
│   ├── task_manager.py    # 任务管理
│   └── ticket_worker.py   # 抢票协程
├── notify/                # 通知
│   ├── dingtalk.py        # 钉钉
│   ├── feishu.py          # 飞书
│   └── sound.py           # 声音
├── web/                   # Web 层
│   ├── app.py             # FastAPI 应用
│   ├── ws.py              # WebSocket
│   └── routers/           # API 路由
└── static/                # 前端
    └── index.html         # 单页应用
```

## 开发

```bash
# 运行测试
pytest tests/

# 代码检查
ruff check src/
black --check src/
```

## 注意事项

- 本工具仅供学习研究使用
- 请遵守 12306 的使用条款
- 过于频繁的请求可能导致 IP 被封禁
- 建议查票间隔不低于 3 秒
