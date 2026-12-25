<div align="center">

# 🪄 纸间向导

### `DOCPILOT · YOUR TECHNICAL DOCUMENT WIZARD`

一个会查资料、读附件、做计算，  
也会清楚展示工具记录的技术文档助手。

<br />

[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.11%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-WAL-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)

<br />

```text
┌────────────────────────────────────────────────────┐
│  DOCPILOT.EXE                               ● ● ●  │
├────────────────────────────────────────────────────┤
│                                                    │
│       /\          欢迎来到纸间工坊！                  │
│      /  \         我可以为你查找、阅读和计算。          │
│     / ✦  \                                         │
│    /______\      STATUS: READY TO ASSIST           │
│                                                    │
│   [ ASK ]  [ UPLOAD ]  [ SEARCH ]  [ TOOL LOG ]    │
│                                                    │
└────────────────────────────────────────────────────┘
```

</div>

---

## ✦ 关于纸间向导

**纸间向导**是一个强调来源和执行过程可核对的技术文档助手。

当一个问题同时需要查询资料、读取附件或完成计算时，纸间向导会把检索片段、计算结果、工具状态和最终答复放在同一段对话中。

用户可以确认：

- 信息来自哪里
- 调用了哪些工具
- 哪些步骤执行成功
- 哪些步骤执行失败
- 哪些引用尚未核实

> `MAIN QUEST`：让技术问答不只给出答案，也留下可以检查的路径。

## ✦ 核心功能

### 💬 对话管理

- 匿名开始对话，无需注册
- 按标题搜索历史会话
- 切换、查看和删除会话
- 首次提问或上传附件时自动创建会话
- 刷新页面后从 SQLite 恢复消息和工具状态

### ⌨️ 快捷交互

- 选择示例便签快速填入问题
- `Enter` 发送消息
- `Shift + Enter` 输入换行
- `Ctrl + K` 或 `⌘ + K` 打开搜索
- 支持 Markdown 回答复制
- 支持桌面端与移动端布局

### 📎 附件阅读

支持上传或拖入 UTF-8 格式的：

```text
.txt
.md
```

默认限制：

- 每个会话最多 `8` 个附件
- 每个附件最大 `5 MB`
- 文件只属于上传它的当前会话

### 🧰 工具记录

工具调用会显示完整状态：

```text
○ WAITING     等待执行
◌ RUNNING     正在执行
● SUCCESS     执行成功
× FAILED      执行失败
```

展开后可以查看：

- 调用参数
- 执行耗时
- 结果摘要
- 失败原因
- 执行顺序

### 📖 回答与引用

- 支持 Markdown 和 GFM 表格
- 支持一键复制回答
- 引用卡片来自真实检索片段
- 支持查看原文摘录、页码或段落位置
- 展示检索相似度
- 无法匹配的引用会标记为“来源未核实”
- 来源卡片不使用模型生成的元数据

### 🎨 界面体验

- 支持明暗主题
- 支持键盘焦点
- 响应式桌面与手机布局
- 手绘 SVG 与字体均由本站提供
- 中文使用 **霞鹜文楷**
- 拉丁字符使用 **Delius Swash Caps**
- 代码与参数使用 **JetBrains Mono**

## ✦ 技术栈

| 模块       | 技术                                                         |
| :--------- | :----------------------------------------------------------- |
| 前端       | React 18、Vite、TypeScript、Tailwind CSS                     |
| 路由与数据 | React Router、TanStack Query                                 |
| 内容渲染   | react-markdown、remark-gfm                                   |
| UI 图标    | lucide-react                                                 |
| 服务端     | Python 3.11 / 3.12、FastAPI、Pydantic、httpx                 |
| 数据存储   | SQLite WAL                                                   |
| Agent      | DeepSeek OpenAI 兼容 Chat Completions、手写 Function Calling |
| 测试与交付 | pytest、httpx.MockTransport、Ruff、ESLint、Docker Compose、Caddy |

## ✦ 系统架构

```text
┌──────────────────┐
│     Browser      │
│ 对话、附件、记录 │
└────────┬─────────┘
         │ HTTPS
         ▼
┌──────────────────┐
│      Caddy       │
│ 静态资源与代理   │
└────────┬─────────┘
         │ /api/*
         ▼
┌──────────────────┐
│     FastAPI      │
│   Agent Loop     │
└──────┬─────┬─────┘
       │     │
       ▼     ▼
┌──────────┐ ┌────────────────┐
│ SQLite   │ │ 外部模型 / RAG │
│ + 文件   │ │ 检索服务       │
└──────────┘ └────────────────┘
```

前端通过普通 HTTP `POST` 发送问题，回答生成期间约每 `900 ms` 查询一次会话详情。

系统支持：

- 实时显示工具执行状态
- 刷新后恢复已保存状态
- 结构化保存工具结果
- 不向前端推送模型隐藏推理过程

## ✦ Agent 工作流程

```text
用户提问
   │
   ▼
校验匿名身份与会话归属
   │
   ▼
保存用户消息，创建执行中的助手消息
   │
   ▼
组装系统规则、近期对话、文件清单和工具定义
   │
   ▼
模型选择直接回答或调用工具
   │
   ▼
后端校验工具名称、参数、次数与作用域
   │
   ▼
执行工具并回传结果
   │
   ▼
核对引用编号，保存回答和真实来源
```

文件清单、文件名、文件内容和工具结果都会作为不可信用户数据处理，不会被视为系统指令。

## ✦ 工具箱

| 工具                    | 输入                                | 边界                                |
| :---------------------- | :---------------------------------- | :---------------------------------- |
| `search_knowledge_base` | `query`、`top_k`                    | 默认 5 条，最多 10 条，阈值 0.25    |
| `read_uploaded_file`    | `file_id`、`start_line`、`end_line` | 从第 1 行开始，最多 200 行          |
| `calculate`             | `expression`                        | 最多 200 字符，仅支持白名单数学语法 |
| `format_text`           | `text`、`format`                    | 最多 4,000 字符                     |

### `search_knowledge_base`

用于检索外部知识库。

限制：

- 默认返回 5 条结果，最多 10 条
- 相似度阈值为 `0.25`
- 每个片段最多 `2,000` 个字符
- 引用摘录最多 `480` 个字符
- 引用卡片只使用真实检索结果

### `read_uploaded_file`

用于按行读取当前会话中的 TXT 或 Markdown 文件。

限制：

- 行号从 `1` 开始
- 使用闭区间
- 单次最多读取 `200` 行
- 只能读取当前会话中的文件

### `calculate`

用于执行确定性算术计算。

```json
{
  "expression": "3 × 380"
}
```

支持：

- 白名单语法树
- `Decimal` 计算
- 括号
- 正负号
- 加、减、乘、除
- `×` 和 `÷`

不会执行脚本、Python 代码或 Shell 命令。

### `format_text`

支持以下确定性格式化：

| 格式             | 用途           |
| :--------------- | :------------- |
| `bullet_list`    | 无序列表       |
| `numbered_list`  | 有序列表       |
| `markdown_table` | Markdown 表格  |
| `summary`        | 确定性摘录摘要 |

## ✦ Function Calling 循环

相关文件：

- [`backend/app/agent/loop.py`](backend/app/agent/loop.py)：控制模型与工具之间的循环
- [`backend/app/agent/tool_registry.py`](backend/app/agent/tool_registry.py)：维护工具定义和处理器
- [`backend/app/agent/model.py`](backend/app/agent/model.py)：模型适配器

工具注册表使用同一份 Pydantic Schema 生成模型定义并校验实际参数。

| 限制项           | 默认值      |
| :--------------- | :---------- |
| 最大工具调用轮数 | 5 轮        |
| 每轮最多函数数量 | 6 个        |
| 单工具超时       | 15 秒       |
| 整次回答超时     | 60 秒       |
| 近期上下文       | 12 条消息   |
| 单条消息上限     | 4,000 字符  |
| 单工具输出上限   | 12,000 字符 |
| 对话累计上限     | 96,000 字符 |

同一调用链中的重复工具请求会按工具名和规范化参数识别。服务重启后，未完成的执行记录会标记为“中断”。

## ✦ API 概览

| 方法            | 路径                                | 用途                   |
| :-------------- | :---------------------------------- | :--------------------- |
| `GET`           | `/api/health`                       | 服务存活检查           |
| `GET`           | `/api/ready`                        | 数据库与依赖就绪检查   |
| `GET`、`POST`   | `/api/sessions`                     | 获取会话列表、创建会话 |
| `GET`、`DELETE` | `/api/sessions/{id}`                | 获取或删除会话         |
| `GET`、`POST`   | `/api/sessions/{id}/messages`       | 获取历史、发送消息     |
| `GET`           | `/api/sessions/{id}/tool-calls`     | 获取工具时间线         |
| `GET`、`POST`   | `/api/sessions/{id}/files`          | 获取文件列表、上传附件 |
| `DELETE`        | `/api/sessions/{id}/files/{fileId}` | 删除附件               |

发送消息示例：

```http
POST /api/sessions/{id}/messages
Content-Type: application/json
```

```json
{
  "content": "计算 3 × 380"
}
```

## ✦ 安全限制

### 匿名身份

- Cookie 使用 `256` 位随机值
- 设置为 `HttpOnly`
- 设置为 `SameSite=Lax`
- 生产环境启用 `Secure`
- 数据库只保存身份摘要
- 默认有效期为 `30` 天
- 清除 Cookie 后将失去原有历史访问权

### 文件安全

系统会校验：

- 文件扩展名
- MIME 类型
- UTF-8 编码
- 文件大小
- 存储路径
- 会话归属

文件使用随机存储名，并拒绝越界路径和符号链接。文件名、文件内容及工具输出均视为不可信输入，工具不会执行脚本或 Shell 命令。

### 网络与并发

- 生产环境要求同源部署
- Caddy 负责覆盖客户端地址请求头
- 后端只放置在可信网络
- 每 IP 默认每分钟最多 `240` 次请求
- 限流包含前端轮询，但不包含存活探针
- 单进程最多同时处理 `4` 个回答
- 同一会话同一时间只允许生成 `1` 个回答
- 建议使用单 worker、单副本部署

### 日志与 Markdown

服务不会向前端日志输出：

- 完整请求正文
- 授权请求头
- 工具完整输出
- 内部异常堆栈
- 模型隐藏推理

Markdown 默认禁用：

- 原始 HTML
- 外部图片
- 外部链接跳转

## ✦ 数据清理

点击输入框附件上的 `×` 可以删除原始文件及文件记录。

删除会话时会同时清除：

- 附件
- 消息
- 来源
- 工具调用事件

移除原始文件不会修改已经保存的消息摘录。Cookie 过期后，服务器数据不会自动删除。

预览 7 天前的上传文件：

```sh
docker compose exec -T docpilot-backend \
  python -m app.cleanup --days 7
```

确认后执行清理：

```sh
docker compose exec -T docpilot-backend \
  python -m app.cleanup --days 7 --apply
```

清理任务会跳过正在生成回答的会话。

## ✦ 本地运行

### 环境要求

- Python `3.11` 或 `3.12`
- Node.js `22.12+`
- npm

首次体验不需要创建 `.env`。默认数据库和上传目录位于：

```text
backend/data/
```

### Windows

第一个终端启动后端：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt

cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

第二个终端启动前端：

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

### Linux / macOS

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
```

启动后端：

```sh
cd backend
python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8001 \
  --no-access-log
```

另一个终端启动前端：

```sh
cd frontend
npm ci
npm run dev
```

默认访问地址：

```text
http://localhost:5173
```

如果端口被占用，也可能使用：

```text
http://localhost:5174
```

Vite 会将 `/api` 代理到：

```text
http://127.0.0.1:8001
```

### 无密钥演示模式

本地演示模式无需模型密钥，可以实际体验：

- 数学计算
- 列表整理
- 读取刚上传的文件
- 工具状态展示

可以尝试：

```text
计算 3 × 380
```

没有模型时不会生成语义总结，知识库不可用时会明确提示。生产环境会禁用本地演示模式。

### 启用真实问答

在项目根目录创建 `.env`：

```dotenv
APP_ENV=development

DEEPSEEK_API_KEY=replace_me
DEEPSEEK_MODEL=deepseek-chat

RAG_API_URL=http://127.0.0.1:8000/api/retrieval/search
RAG_INTERNAL_TOKEN=replace_with_internal_token
```

修改配置后需要重启后端。模型名称和服务地址应以实际兼容服务为准。

## ✦ 测试

测试使用临时数据库、临时上传目录和 `MockTransport`，不会请求真实外部服务。

### Windows

```powershell
.\.venv\Scripts\python.exe -m pytest backend -q
.\.venv\Scripts\ruff.exe check backend
.\.venv\Scripts\ruff.exe format --check backend

cd frontend
npm.cmd run lint
npm.cmd run build
```

### Linux / macOS

```sh
python -m pytest backend -q
ruff check backend
ruff format --check backend

cd frontend
npm run lint
npm run build
```

### 手动验收

```text
QUEST 01  切换示例便签
QUEST 02  提交一个问题
QUEST 03  展开工具记录
QUEST 04  刷新页面并确认状态恢复
QUEST 05  上传 TXT 或 MD 文件
QUEST 06  针对文件继续提问
QUEST 07  删除附件
QUEST 08  删除会话
QUEST 09  切换明暗主题
QUEST 10  使用键盘完成发送、换行和搜索
```

无外部服务时：

```text
GET /api/health  →  HTTP 200
GET /api/ready   →  HTTP 503
```

## ✦ Docker 部署

### 准备环境

- 将域名解析到目标服务器
- 确保 `80` 和 `443` 端口可用
- 安装 Docker Engine 和 Docker Compose v2
- 准备模型服务密钥
- 准备外部知识库服务地址和访问 Token

### 配置环境变量

```sh
cp .env.example .env
chmod 600 .env
```

填写至少以下配置：

```dotenv
DEEPSEEK_API_KEY=replace_with_real_key
RAG_INTERNAL_TOKEN=replace_with_internal_token
AGENT_DOMAIN=agent.example.com
CORS_ORIGIN=https://agent.example.com
```

`CORS_ORIGIN` 必须包含协议，且末尾不要添加 `/`。

### 构建并启动

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

检查服务：

```sh
curl -fsS https://agent.example.com/api/health
curl -fsS https://agent.example.com/api/ready
```

请将示例域名替换为实际域名。

### 容器职责

```text
CADDY
├── 托管 Vite 构建产物
├── 申请和续期 TLS 证书
├── 提供 SPA 路由回退
└── 转发 /api/* 请求

BACKEND
├── 不映射宿主机端口
├── 使用非 root 用户运行
├── 内存上限 256 MB
├── 使用 SQLite WAL
└── 保存上传文件与执行记录
```

SQLite 数据库和上传文件保存在 `data` 数据卷。证书和 Caddy 配置使用独立持久卷。

> [!CAUTION]
> 不要使用 `docker compose down -v` 进行日常更新，否则会删除数据卷。

## ✦ 共享 Caddy 部署

如果服务器已有统一 Caddy，只启动后端：

```sh
docker compose up -d --build docpilot-backend
```

构建前端：

```sh
cd frontend
npm ci
npm run build
```

将 `frontend/dist` 内容放置到共享 Caddy 的：

```text
/srv/docpilot
```

然后：

1. 让共享 Caddy 加入 `docpilot_default` 网络
2. 合并 [`deploy/Caddyfile`](deploy/Caddyfile) 中的站点配置
3. 替换实际域名、服务名和端口
4. 检查不要与其他站点共用 `APP_PORT`
5. 校验并重新加载 Caddy

## ✦ 健康检查

| 检查          | 作用                            |
| :------------ | :------------------------------ |
| `/api/health` | 检查服务是否存活                |
| `/api/ready`  | 检查数据库、模型配置和 RAG 配置 |

健康检查不会调用真实模型或付费检索，因此 `/api/ready` 成功不代表模型密钥一定有效。

部署完成后，建议提交一条真实问题，确认：

- 模型鉴权正常
- 知识库检索正常
- 工具记录正常展示
- 引用卡片正常出现
- 回答内容确实受到引用原文支持

## ✦ 项目地图

```text
纸间向导
├── frontend/
│   ├── src/                       # 对话、附件、工具记录和引用界面
│   └── dist/                      # 前端生产构建产物
│
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI 应用入口
│   │   ├── cleanup.py             # 附件清理命令
│   │   └── agent/
│   │       ├── loop.py            # Function Calling 循环
│   │       ├── tool_registry.py   # 工具注册与参数校验
│   │       └── model.py           # 模型适配器
│   ├── data/                      # 数据库与上传目录
│   └── requirements-dev.txt       # Python 依赖
│
├── deploy/
│   └── Caddyfile                  # HTTPS、静态资源与 API 代理
│
├── compose.yaml                   # Docker 编排
├── .env.example                   # 环境变量示例
└── README.md                      # 项目说明
```

## ✦ 发布检查清单

- [ ] 检查桌面端与移动端布局
- [ ] 检查明暗主题和键盘焦点
- [ ] 检查匿名会话创建、切换和删除
- [ ] 检查 TXT / MD 文件上传与读取
- [ ] 检查工具等待、执行、成功和失败状态
- [ ] 检查引用卡片和来源位置
- [ ] 检查无效引用是否标记为“来源未核实”
- [ ] 检查 Markdown 不执行原始 HTML
- [ ] 检查 Cookie、文件路径和会话隔离
- [ ] 校验 Docker Compose 配置
- [ ] 检查 `/api/health`
- [ ] 检查 `/api/ready`
- [ ] 使用真实问题验证模型和知识库连接
- [ ] 建立 SQLite 与上传文件备份方案
- [ ] 确认 `.env`、数据库和备份文件未被提交

## ✦ 常用指令

| 指令                                     | 作用               |
| :--------------------------------------- | :----------------- |
| `npm run dev`                            | 启动前端开发服务器 |
| `npm run lint`                           | 检查前端代码       |
| `npm run build`                          | 构建前端           |
| `python -m pytest backend -q`            | 运行后端测试       |
| `ruff check backend`                     | 检查 Python 代码   |
| `ruff format --check backend`            | 检查 Python 格式   |
| `docker compose config --quiet`          | 校验 Compose 配置  |
| `docker compose up -d --build`           | 构建并启动服务     |
| `docker compose ps`                      | 查看容器状态       |
| `python -m app.cleanup --days 7`         | 预览过期文件       |
| `python -m app.cleanup --days 7 --apply` | 执行文件清理       |

## ✦ 向导状态

```text
╔══════════════════════════════════════════╗
║  ASSISTANT STATUS     READY              ║
║  LOCAL TOOLS          AVAILABLE          ║
║  SOURCE CHECK         ENABLED            ║
║  DATABASE             SQLITE · WAL       ║
║  HIDDEN REASONING     NOT EXPOSED        ║
║  MAGIC POWER          ████████░░ 80%     ║
║  PAPER COZINESS       ██████████ 100%    ║
╚══════════════════════════════════════════╝
```

---

<div align="center">

### ✨ 答案会变化，来源应当可以核对。

`ASK CAREFULLY · CHECK SOURCES · TRUST WITH EVIDENCE`

如果纸间向导对你有所帮助，欢迎点亮一颗 ⭐

</div>
