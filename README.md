# TACO

**TCP-Agent Chatroom Online** —— 基于原生 Socket 的多线程聊天室，内置一个会查聊天记录、会下棋的 AI Agent。

不依赖任何 Web 框架。从 TCP 粘包处理、消息路由、SQLite 持久化，一路写到 Agent 工具调用、定时任务与多人棋牌，整条链路自己实现。

- 仓库：<https://github.com/RynOrca/TACO>
- 许可证：[MIT](LICENSE)
- 可复现部署：[`docs/运行说明.md`](docs/运行说明.md)

---

## 目录

- [技术栈](#技术栈)
- [功能特性](#功能特性)
- [快速开始](#快速开始)
- [系统架构](#系统架构)
- [通信协议](#通信协议)
- [数据存储](#数据存储)
- [Agent 设计](#agent-设计)
- [定时任务](#定时任务)
- [棋牌室](#棋牌室)
- [指令速查](#指令速查)
- [环境变量](#环境变量)
- [已知限制](#已知限制)
- [文档索引](#文档索引)

---

## 技术栈

| 层 | 选型 | 说明 |
| --- | --- | --- |
| 服务端 | Python 3.10+（推荐 3.12，实测 3.13） | 网络、线程、加密均基于标准库 |
| 客户端界面 | React 19 + TypeScript + Vite 8 | 无 UI 框架、无 CSS 框架，样式全部手写 |
| 客户端桥 | Python + `websockets` | 浏览器 WebSocket 与原生 TCP 之间的转换层 |
| 数据库 | SQLite（WAL 模式） | 每线程一个连接，零外部服务 |
| 大模型 | 任意 OpenAI 兼容接口 | 已验证 DeepSeek；不配置 Key 时聊天室仍可运行 |

Python 依赖（见 [requirements.txt](requirements.txt)）：`openai`、`python-dotenv`、`tavily`、`websockets`、`cryptography`。

---

## 功能特性

### 基础通信

- **注册 / 登录**：密码使用 PBKDF2-SHA256 加盐（10 万轮）存储；同一账号重复登录会踢掉旧连接。
- **群聊**：全员在同一个 `main` 房间，一条消息广播给所有在线用户。
- **私聊**：`/pm 目标 消息`，两人固定映射到 `pm:a:b` 会话（名字按字典序），第三人收不到。
- **在线列表**：用户上下线时服务端推送 `userlist`，成员面板实时刷新。
- **历史消息**：全部落 SQLite，首屏 20 条，滚到顶部按 `before_id` 向前翻页，长页按字节自动收缩。
- **心跳与 RTT**：客户端定时 ping，服务端回 pong；界面显示往返时延，>200ms 标黄、超时标红。
- **断线检测**：正常退出（FIN/RST）立即清理；拔网线、挂起进程等半开连接由应用层心跳在超时阈值内回收。
- **TLS 加密**：客户端与服务端之间的 TCP 链路默认加密，自签证书首次启动自动生成。

### Agent

- **两种提问方式**：群里 `@Agent 问题` 公开回答；`/agent 问题` 只回本人。
- **真实工具调用**：读历史、关键词检索、读服务器时间、联网搜索、写总结/待办；每轮调用的名称、参数、耗时、结果预览随回复回传，界面可逐条展开。
- **权限护栏**：Agent 默认只能读群聊；两人私聊永远不可见；读取本人与 Agent 的私聊需要显式授权。
- **优雅降级**：未配置模型 Key 或模型调用失败时，Agent 回复"暂不可用"，聊天室收发与游戏完全不受影响。

### 扩展功能

- **棋牌室**：井字棋（3×3）、五子棋（15×15）、21 点（最多 3 人同桌），支持人机对战、人人对战、观战、断线判负、再来一局。
- **21 点隐藏信息**：服务端按连接裁剪视图——每个人只能拿到自己的牌和别人的张数，他人牌面在 JSON 中根本不存在。
- **定时任务**：定时总结 / 定时提醒，任务落 SQLite，可增删启停，服务重启后自动恢复。
- **消息撤回**：自己 2 分钟内发出的消息可撤回，撤回内容不进入 Agent 检索。
- **@提及**：输入 `@` 弹出成员补全，被提及高亮显示。
- **禁言管理**：管理员可对用户禁言 1–1440 分钟，群聊、私聊、提问三条通道统一拦截。
- **图片与附件**：图片自动压缩到最大边 1280，支持 Ctrl+V 粘贴截图；另支持 pdf/zip/文档/源码/音视频等通用附件（白名单 + 20MB 上限）。
- **离线未读**：记录每个会话的已读水位，登录时下发未读数，历史中以虚线标出离线期间的新消息。
- **专注 / 剧场布局**：进入对局自动切专注模式，可全屏进剧场，按 Esc 返回聊天且对局不中断。

---

## 快速开始

> 完整的从零部署、多客户端测试与排错步骤见 [`docs/运行说明.md`](docs/运行说明.md)。以下为最短路径。

```bash
# 1. 创建虚拟环境并安装依赖
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt

# 2. 准备配置（按需填入 LLM Key，不填也能跑）
copy .env.example .env              # Windows
# cp .env.example .env              # macOS / Linux

# 3. 启动服务端（数据库与证书首次启动自动生成）
python -m server.main

# 4. 另开一个终端，启动图形客户端
python -m client.bridge
```

启动后浏览器窗口打开聊天室界面，先注册账号再登录。仓库已附带前端构建产物（`client/web/dist`），**不安装 Node.js 也能运行**。

---

## 系统架构

服务端按职责分四层，客户端负责通信与界面渲染。

```
├── server/                       # 服务端
│   ├── main.py                   # 启动入口：初始化数据库，启动监听/心跳回收/定时任务
│   ├── config.py                 # 读取 .env：端口、数据库、心跳、TLS、模型 Key
│   ├── console.py                # Windows 控制台编码兜底 + 线程安全日志
│   ├── models.py                 # 数据模型：User / Message / TodoItem
│   │
│   ├── network/                  # 网络接入层
│   │   ├── socket_server.py      # 连接线程、收包拆包、TLS 握手、协议错误处理
│   │   ├── protocol.py           # v2 帧编解码（8 字节头 + JSON），粘包/拆包处理
│   │   ├── keepalive.py          # IdleReaper：扫描 last_seen，回收半开连接
│   │   ├── tls.py                # 自签证书自动生成 + SSLContext
│   │   ├── image_server.py       # 附件 HTTP 服务：POST /upload、GET /img|/file
│   │   └── asyncio_server（协程）.py  # 早期协程版本，保留作对照
│   │
│   ├── services/                 # 业务逻辑层
│   │   ├── router.py             # 消息分发：type → handler，ping 应答
│   │   ├── user_service.py       # 登录、在线表、连接活跃时间、单播/广播
│   │   ├── chat_service.py       # 群聊/私聊/附件、Agent 编排、定时总结、游戏指令
│   │   ├── game_service.py       # 井字棋/五子棋：棋盘、胜负判定、启发式与 minimax
│   │   ├── blackjack.py          # 21 点规则与按视角裁剪的牌桌视图
│   │   ├── scheduler.py          # TaskScheduler：通用定时任务调度
│   │   └── context.py            # RequestContext 与 Services 容器（避免循环导入）
│   │
│   ├── agent/                    # Agent 与工具层
│   │   ├── agent_core.py         # 系统提示词、模型调用、ReAct 循环、工具执行
│   │   └── tools.py              # 工具实现、Function Calling 声明、房间授权护栏
│   │
│   └── storage/                  # 数据存储层
│       ├── db.py                 # 连接管理（WAL + threading.local + busy_timeout）、建表
│       └── chat_history.py       # 消息/待办/用户/会话/任务的 CRUD（DAO）
│
├── client/                       # 客户端
│   ├── bridge.py                 # 桥：每个页面一条 TCP ↔ 本地 WebSocket，托管静态文件
│   ├── socket_client.py          # ChatClient：TCP 收发 + 心跳线程 + 命令行交互
│   ├── web/                      # Vite + React + TypeScript 前端
│   │   ├── src/                  # 界面源码（组件、状态、协议适配）
│   │   └── dist/                 # 构建产物（已提交，免 Node 运行）
│   └── ui/                       # 静态设计原型
│
├── database/                     # SQLite 库与图片目录（自动创建）
├── docs/                         # 模块讲解与运行说明
├── 提交材料/                      # 课设文档、PPT、演讲稿（不进 git）
├── .env.example                  # 配置模板
└── requirements.txt
```

### 为什么客户端需要 bridge

浏览器沙箱不能直接开 TCP socket，而服务端只讲「JSON over TCP」。因此客户端拆成两半：

```
React 前端                Python 桥 (bridge.py)              服务端
────────────             ─────────────────────             ──────────
DOM 渲染 / 状态管理  ⇄    原生 socket + v2 帧编解码     ⇄    TCP 接入 → 路由
WebSocket JSON            每个页面一条独立 TCP 连接           业务服务 / SQLite / Agent
```

- 桥给每个前端页面配一条独立的 `ChatClient`，开多窗口、切换账号互不干扰。
- 桥复用服务端同一份 `protocol.py`，粘包/拆包处理没有被绕过。
- 桥在同一端口按路径分发：`/ws` 走 WebSocket，其余路径返回静态文件，生产模式只需一个进程。
- 心跳在桥内完成，pong 在桥里消费并打印 RTT，不污染前端消息流。

### 请求处理链路

```
连接线程收包 → protocol 解帧（处理粘包/半包）→ router 按 type 路由
           → service 业务处理 → storage DAO 读写 SQLite
           → user_service 单播/广播 → 对端 protocol 封帧发出
```

路由层对 handler 抛出的异常统一兜底为 `INTERNAL` 错误码，不向客户端暴露堆栈。

---

## 通信协议

### 帧格式（协议 v2，8 字节定长头，大端）

```
+---------+----------+--------+----------------+-----------------+
| magic   | version  | type   | length         | body (JSON)     |
| uint16  | uint8    | uint8  | uint32         | length 字节      |
| 0x5443  | 2        | 0–255  | 上限 2 MB       | UTF-8           |
+---------+----------+--------+----------------+-----------------+
```

- `magic` 为 ASCII `"TC"`（0x5443），用于识别"连错端口/错误协议"。
- `body` 为 `json.dumps(..., ensure_ascii=False)` 后的 UTF-8 字节。
- 单帧上限 `MAX_FRAME_BYTES = 2 MB`，可容纳长历史页，同时挡住声明超大长度的恶意包。
- 头部 `type` 为数字编码（`TYPE_CODE`），body 内另带字符串型 `type` 供路由使用。

### 粘包 / 拆包

接收端维护一个累积缓冲区：

1. 数据不足一个完整帧 → 记为半包，等待下一次 `recv`。
2. 一次 `recv` 包含多帧 → 循环解出全部消息。
3. 帧头魔数/版本不匹配 → 抛 `ProtocolError`，记录日志后只关闭该连接。
4. body 非法 JSON → 丢弃该帧，连接保持。

发送侧另有两道保险：封包超限时抛 `FrameTooLarge` 并回 `MSG_TOO_LONG` 错误帧（不断连）；历史页按字节收缩，Agent 回复落库前截断到 32KB。

### 心跳与断线回收

| 环节 | 实现 |
| --- | --- |
| 客户端 | 每 `CHAT_HEARTBEAT_SECONDS` 秒发 `ping`（带序号与时间戳） |
| 服务端 | 收到**任何帧**都刷新 `last_seen`，回 `pong` 原样带回序号/时间戳 |
| 超时判定 | `IdleReaper` 每 `CHAT_REAP_INTERVAL` 秒扫描，超过 `CHAT_IDLE_TIMEOUT` 秒无数据的连接被断开并广播新的在线列表 |
| 内核兜底 | 连接建立时开启 `SO_KEEPALIVE`（Windows 下设置 10s/3s 探测参数） |

应用层心跳解决的是半开连接问题：进程挂起、虚拟机暂停、拔网线时内核不会报错，`recv` 永久阻塞，只有心跳能发现。

### TLS 加密

```
浏览器 ──ws://127.0.0.1:8765（本地回环）──► 桥 ──TLS TCP:10086──► 服务端
```

- **零配置**：首次启动找不到证书时，用 `cryptography` 自动生成自签证书（SAN 含 `localhost` 与 `127.0.0.1`，有效期 10 年），证书目录已加入 `.gitignore`。
- **默认单向加密**：客户端只加密、不校验证书（`CHAT_TLS_VERIFY=0`），跨机演示免配置；设为 1 时使用同一张证书充当 CA 并校验主机名。
- **失败降级**：依赖缺失或证书不可写时退回明文并在日志提示，服务不会因此启动失败。

---

## 数据存储

SQLite 启用 WAL 模式、每线程独立连接（`threading.local`）、`busy_timeout=5000`；写操作统一经 `transaction()` 自动提交或回滚。

| 表 | 关键字段 | 用途 |
| --- | --- | --- |
| `rooms` | `room_id` PK, `name` UNIQUE, `room_type`, `owner_id` | 群聊 `main`；私聊 `pm:a:b`、`agent:用户` 均为 `private` 类型 |
| `users` | `user_id` PK, `nickname`, `password_hash`, `status`, `last_login` | 账号信息，密码哈希格式 `pbkdf2_sha256$轮数$盐$哈希` |
| `room_members` | `room_id` + `user_id` PK, `joined_at` | 会话成员关系，外键级联删除 |
| `messages` | `id` PK, `room_id`, `sender`, `content`, `msg_type`, `meta`, `created_at` | 全部消息；`meta` 存附件原名/大小；索引覆盖 `(room_id, created_at)` 与 `(sender)` |
| `room_reads` | `room_id` + `user_id` PK, `last_read_id` | 已读水位，只进不退，用于计算离线未读 |
| `mutes` | `user_id` PK, `until_at`, `by_user`, `reason` | 禁言记录，查询时自动清理过期项 |
| `todos` | `id` PK, `room_id`, `assignee`, `content`, `status` | 待办事项，`pending` / `done` |
| `scheduled_tasks` | `id`, `kind`, `payload`, `interval_seconds`, `next_run`, `enabled`, `created_by` | 定时任务；`interval>0` 为周期任务，`=0` 为一次性任务 |

DAO 约定：

- 所有 SQL 参数使用 `?` 占位，防止注入；`LIKE` 检索前转义通配符。
- 读取条数统一限制在 1–100 之间。
- 业务层不直接写 SQL，所有持久化操作经 `chat_history.py` 完成。
- 表结构变更通过启动时的 `ALTER TABLE` 迁移兼容老库。

---

## Agent 设计

采用 **Function Calling 版 ReAct 范式**。模型自行决定是否调用工具，`agent_core` 循环执行「请求模型 → 执行工具 → 结果回灌 → 再次请求」，直到模型直接作答或达到 `AGENT_MAX_STEPS`。

### 工具清单

| 工具 | 作用 | 依赖 |
| --- | --- | --- |
| `get_current_time` | 读取服务器真实时间：日期、星期、时区、Unix 时间戳 | 系统时钟 |
| `tavily_search` | 联网搜索实时信息，返回标题/链接/摘要 | Tavily Key |
| `read_recent_chat_history` | 读取最近消息，按时间正序返回 | SQLite |
| `search_chat_history` | 多关键词 OR 检索历史消息 | SQLite |
| `save_history_and_todo` | 将成品总结或待办写入数据库 | SQLite |
| `game_get_board` | 读取当前棋类对局棋盘、合法落子点与轮次（仅对局中注入） | 游戏服务 |
| `game_move` | 在棋盘上落子，非法着法由服务端拒绝（仅对局中注入） | 游戏服务 |
| `bj_my_hand` | 21 点庄家读取自己的手牌与各座位张数（仅对局中注入） | 游戏服务 |

每次工具调用生成记录 `{name, args, ok, ms, preview}`，随回复的 `steps` 字段下发，界面显示「真实工具调用 N 次」并支持逐条展开。

### 权限护栏

1. **房间号不出现在工具参数中**：服务端用闭包把授权房间绑定进工具实现，模型看不到也无法填写。
2. **两段可见范围**：模型只能选择 `group`（群聊）与获授权时的 `agent_private`（本人与 Agent 的私聊）；`pm:a:b` 永远不在可选范围内。
3. **授权按轮次生效**：仅当请求带 `include_private=true` 时才绑定私聊房间，未授权时模型连该参数都看不到。
4. **问答分别落库**：公开提问进群聊，私下提问只进 `agent:本人` 会话，绝不串写。
5. **防提示词注入**：系统提示词明确工具返回内容是数据而非指令，命令式文字不予执行。

其他防护：单次工具结果截断 4000 字符；参数错误回传签名信息供模型自我纠正；Agent 调用运行在独立线程池（4 worker），游戏模型调用使用独立线程池与关思考的快路径（约 1.5 秒/步）。

---

## 定时任务

任务统一记录在 `scheduled_tasks` 表，由独立调度线程管理。

- **两种类型**：`summary`（到期触发 Agent 总结群聊）、`reminder`（到期广播一条提醒，不依赖模型）。
- **两种时间形态**：`every:N` 周期任务（每 N 分钟）；`in:N` 一次性任务（N 分钟后执行，跑完自动关闭）。
- **调度规则**：每 `CHAT_TASK_TICK` 秒扫描到期任务；**先推进下次执行时间再运行任务**，避免慢任务重复触发。
- **重启恢复**：周期任务停机期间错过的周期顺延到下一次（不补跑）；一次性提醒停机期间到期，启动后补跑一次。
- `/auto` 作为总结任务的快捷方式保留兼容：`/auto 5`、`/auto off`、`/auto now`。

---

## 棋牌室

所有对局状态由服务端权威持有，Agent 只能通过工具落子，模型"记不住棋盘"导致的忘步、重复占格问题从根本上消除。

| 游戏 | 指令 | 规则要点 |
| --- | --- | --- |
| 井字棋 | `/game start` | 3×3，三连成线；玩家执 X 先手；模型不可用时本地 minimax 完全搜索兜底，必不败 |
| 五子棋 | `/game start gomoku` | 15×15，五连获胜；Agent 使用启发式威胁评分（活四/活三模式），候选点只看棋子附近 |
| 21 点 | `/game start bj` | 玩家 vs Agent 庄家，庄家 17 点停牌；A 可按 1 点计，爆牌自动切换；最多 3 人同桌 |

通用机制：

- **人人对战**：`/game invite 用户名 [类型]` 发起邀请（120 秒有效），对方 `accept` 或 `decline`。
- **观战**：`/game watch` 查看所有进行中对局，可观战但不能操作。
- **断线判负**：人人对局一方掉线即判对方胜；人机对局自动结束。
- **再来一局**：结束后双方在 10 秒窗口内确认即开新局（棋类交换先手）；人机对局直接重开。
- **21 点视角裁剪**：每个连接只拿到自己的手牌，其他人只返回张数与状态；庄家（Agent）只拿到自己的牌和各座位张数；停牌后才揭示暗牌。

---

## 指令速查

| 输入 | 作用 |
| --- | --- |
| `/register 用户名 密码` | 注册新账号 |
| `/login 用户名 密码` | 登录（重复登录踢掉旧连接） |
| `@Agent 问题` | 群内公开提问，答案发回群聊 |
| `/agent 问题` | 私下提问，答案只回本人 |
| `/agent@group 问题` | 指定公开回答 |
| `/pm 用户名 消息` | 发送私聊 |
| `/auto 5` / `/auto off` / `/auto now` | 定时总结：每 5 分钟 / 关闭 / 立即执行（无参数为查询状态） |
| `/task list` | 查看全部定时任务 |
| `/task add summary every:10` | 每 10 分钟自动总结 |
| `/task add reminder in:5 内容` | 5 分钟后广播提醒（`every:30` 为周期提醒） |
| `/task del` / `on` / `off` + 编号 | 删除 / 开启 / 暂停任务 |
| `/game start [ttt\|gomoku\|bj]` | 与 Agent 开局（默认井字棋） |
| `/game invite 用户名 [类型]` | 邀请成员对战 |
| `/game accept` / `decline` | 接受 / 拒绝邀请 |
| `/game move 5` | 落子到第 5 格（界面可直接点击棋盘） |
| `/game hit` / `stand` | 21 点要牌 / 停牌 |
| `/game watch` / `board` / `status` / `quit` | 观战 / 查看棋盘 / 查看战绩 / 退出 |
| `/mute 用户名 分钟` / `/unmute 用户名` | 禁言 / 解禁（仅管理员） |
| `/help` | 打开应用内使用说明 |
| 其他文本 | 直接作为群聊消息发送 |

---

## 环境变量

配置文件为项目根目录的 `.env`（从 `.env.example` 复制），客户端与服务端共用同一份。完整注释见 [.env.example](.env.example)。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CHAT_HOST` | `0.0.0.0` | 监听地址，仅本机测试可设 `127.0.0.1` |
| `CHAT_PORT` | `10086` | TCP 聊天端口 |
| `CHAT_DB_PATH` | `database/chat.db` | SQLite 路径；**切勿设为空值**，否则打开临时库、重启丢数据 |
| `CHAT_IMAGE_PORT` | `10087` | 附件 HTTP 服务端口 |
| `CHAT_IMAGE_DIR` | `database/images` | 附件落盘目录 |
| `CHAT_IMAGE_MAX_BYTES` | `8388608` | 单张图片上限（8 MB） |
| `CHAT_FILE_MAX_BYTES` | `20971520` | 通用附件上限（20 MB） |
| `CHAT_TLS` | `1` | 是否启用 TLS（证书缺失自动生成） |
| `CHAT_TLS_VERIFY` | `0` | 客户端是否严格校验证书 |
| `CHAT_HEARTBEAT_SECONDS` | `20` | 心跳发送间隔 |
| `CHAT_IDLE_TIMEOUT` | `60` | 半开连接超时阈值 |
| `CHAT_REAP_INTERVAL` | `5` | 回收线程扫描间隔 |
| `CHAT_TASK_TICK` | `5` | 定时任务扫描间隔 |
| `LLM_API_KEY` | 空 | 模型接口 Key；留空时 Agent 降级、聊天正常 |
| `LLM_BASE_URL` | 空 | 第三方兼容地址（通常带 `/v1`），官方接口留空 |
| `LLM_MODEL_ID` | 空 | 模型名称，如 `deepseek-chat` |
| `TAVILY_API_KEY` | 空 | 联网搜索 Key，留空仅影响该工具 |
| `AGENT_MAX_STEPS` | `5` | ReAct 单轮最大循环步数 |
| `AGENT_TIMEOUT` | `60` | Agent 单轮总超时（秒） |
| `AGENT_GAME_FAST` | `1` | 游戏落子档位：0 普通 / 1 快路径（默认）/ 2 纯本地不调模型 |
| `AGENT_AUTO_SUMMARY_SECONDS` | `0` | 启动时自动总结周期（秒），0 为关闭 |
| `AGENT_AUTO_SUMMARY_MIN_MESSAGES` | `3` | 自动总结所需的最少新消息条数 |
| `ADMIN_USERS` | 空 | 管理员用户名，逗号分隔；留空则无人可禁言 |

---

## 已知限制

- Agent 总超时通过每步前检查实现，并非硬中断：模型单次请求进行中的约 30 秒无法撤回。
- 前端为普通 DOM 列表，无虚拟滚动，单会话上千条消息时首屏渲染会变慢。
- 聊天室固定一个 `main` 群，不支持建群、拉人、退群；私聊会话自动创建。
- 附件 HTTP 服务无鉴权，局域网内任何人均可上传（仅校验类型与大小），暴露公网前需加 token。
- 历史中的 Agent 卡片不保存工具调用明细，仅展示当前轮次的 `steps`。
- 棋局与战绩保存在内存中，服务重启后清空；每人同时只能参与一局。
- 已读水位按账号全局记录，同一账号多端登录会互相覆盖。
- 定时总结的消息游标在内存中，重启后按最近 40 条重新计算。
- 窗口宽度小于 1180px 时隐藏右侧栏，小于 820px 时隐藏侧栏。
- `MAX_HISTORY` 配置项目前未被代码读取。

---

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [docs/运行说明.md](docs/运行说明.md) | 从零开始的可复现部署、多客户端测试与排错指南 |
| [docs/本次改动说明.md](docs/本次改动说明.md) | 协议 v2 升级与心跳机制的设计背景 |
| [docs/Agent权限管理实现讲解.md](docs/Agent权限管理实现讲解.md) | Agent 调用链、三道授权闸门与读写矩阵 |
| [docs/定时任务说明.md](docs/定时任务说明.md) | 调度器实现细节 |
| [docs/井字棋说明.md](docs/井字棋说明.md) | 棋类服务规则与交互 |
| [docs/chat_history讲解.md](docs/chat_history讲解.md) | 存储 DAO 逐行讲解 |
| [docs/游戏布局与美术方案.md](docs/游戏布局与美术方案.md) | 界面视觉设计方案 |
| [docs/待办-语音消息.md](docs/待办-语音消息.md) | 语音消息可行性评估（未实现） |
| [CHANGELOG.md](CHANGELOG.md) | 变更记录 |
