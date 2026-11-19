# TelegramHelper

[English](README.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · **简体中文**

面向 Telegram 账号的个人 AI 助手，一个进程内包含两部分：

- **Userbot**（Telethon）— 通过 MTProto 连接你的账号。把所有收发的消息镜像到本地数据库，离线时自动回复，并以你的名义发送消息。
- **Control Bot**（aiogram）— 你用来管理一切的 Telegram 机器人。通过 LLM 智能体理解命令以及**自由文本或语音**。

只有所有者（`OWNER_TELEGRAM_ID`）可以使用。Telethon 会话、API 密钥和 api_hash 保存在本地 SQLite 中，并用 Fernet 加密。

机器人支持**英语、俄语、乌克兰语和简体中文**：在 `/settings → 语言` 中选择（默认跟随你的 Telegram 语言，否则使用英语）。

---

## 特色：像对人说话一样使用

用日常语言对机器人说话或打字，智能体会自己判断该做什么。

| 所有者的话 | 执行的操作 |
|---|---|
| “告诉小奥通话在 8 点” | 草稿 → 确认 → 发送 |
| “给他发个你好”（在谈到某个联系人之后） | 记得对话中的上一个联系人 |
| “我在某个聊天里谈过家具——聊到哪了？” | 按文本和联系人名称搜索 → 选择 → catchup |
| “给我一份和阿尔乔姆聊天的摘要” | 摘要 |
| “和老板的聊天里有哪些任务” | 提取并保存承诺 |
| “给我最近 48 小时关于 AI 智能体的新闻” | 来自已订阅频道的摘要 |
| “添加主题 AI”，“删除主题监管” | 管理自动新闻 |
| “早上 9 点发摘要”，“关闭新闻”，“时区 Asia/Shanghai” | 通过对话修改设置 |
| “提醒我明天 18:00 给妈妈打电话” | 创建提醒（智能体知道你的时区） |
| “根据和阿尔乔姆的聊天设置提醒” | 提取承诺并放入 /todos |
| “开启新闻和 7 点的摘要，添加主题 AI” | 一次执行多个操作 |
| 语音消息 | 转录 → 智能体 → 操作 |

你可以用四种语言中的任意一种与智能体交流；它用你在设置中选择的语言回答。凡是会被他人看到的操作（发送消息）都需要用内联按钮确认。

---

## 命令

**账号**
- `/login` — 逐步完成：api_id → api_hash → 用**验证码（Telegram/短信）或二维码**登录 → 如已开启则输入 2FA
- `/logout` — 删除已保存的会话
- `/sync` — 刷新联系人，并在后台预加载最活跃 30 个聊天的最新消息

**设置**
- `/settings` — 分区主菜单（语言、时区、自动回复、摘要、提醒、新闻、隐私、LLM、转录、API 密钥）

**聊天**
- `/chat <名称>` — 选择联系人 → 摘要 / 任务 / 草稿 / catchup
- `/catchup <名称>` — 直接看“聊到哪了”
- `/send <指令>` — “告诉小奥通话在 8 点”（需确认）
- `/search <文本>` — 搜索消息（见下文）
- `/index <名称>` — 为语义搜索建立聊天索引
- `/smart_allow <名称>` / `/smart_deny <名称>` — 除 Telegram 联系人外，还允许谁收到*智能*自动回复

**记忆**
- `/todos` — 未完成的承诺（我的和对我的），带完成/取消按钮
- `/style <名称>` — 重新生成我与该联系人的沟通风格档案
- `/digest [now|on|off|at HH:MM]` — 早间摘要

**新闻**
- `/news <主题> [--hours=24]` — 来自已订阅频道的一次性摘要
- `/news_channels` — 标记来源频道
- `/news_topics` — 早间自动新闻的主题

命令列表也已注册到机器人的“/”菜单，并按语言提供说明。

### 搜索如何工作

`/search` 始终使用镜像持续更新的 **SQLite FTS5** 全文索引：立即可用，不需要 LLM 密钥，也不需要建立索引。分词器不做词干提取，因此较长的词按前缀搜索（简单但有效：“мебель”/“мебелью”、“meeting”/“meetings”）。中文没有空格，所以中文查询还会额外做子串匹配。

如果你添加了 LLM 密钥，并对某个聊天执行了 `/index <名称>`，还会同时进行**语义（向量）搜索**，两份结果通过 reciprocal rank fusion 合并。两种方式都命中的消息排在最前。

---

## 工作原理

```
┌──────────────────────────────────────────────────┐
│  Control Bot (aiogram)                           │
│  命令、FSM、内联菜单，                              │
│  自由文本 + 语音 → 智能体，i18n (en/ru/uk/zh)       │
└────────────┬─────────────────────────────────────┘
             │
┌────────────▼─────────────────────────────────────┐
│  Core                                            │
│  • Agent (LLM intent router)                     │
│  • LLM router (OpenAI ↔ Gemini)                  │
│  • ChatService, Summarizer, Style profile        │
│  • Commitments, Reminders, Digest, News          │
│  • 混合搜索 (FTS5 + 向量)                          │
└────────────┬───────────────────────┬─────────────┘
             │ MTProto                │ embeddings/LLM
┌────────────▼─────────┐     ┌────────▼──────────┐
│ Userbot (Telethon)   │     │ Storage           │
│ • 验证码/二维码, 2FA   │     │ • SQLite + FTS5   │
│ • NewMessage mirror  │     │ • Qdrant embedded │
│ • UpdateFolderPeers  │     │ • Fernet secrets  │
│ • Auto-reply offline │     │                   │
└──────────────────────┘     └───────────────────┘
```

**后台任务**在同一个事件循环中由监督器看护：崩溃的任务会被记录，并在逐渐增长的停顿后重启，而不是悄无声息地死掉。
- `digest-scheduler` — 在所有者时区的指定时间发送早间摘要
- `news-scheduler` — 按常用主题发送自动摘要
- `reminders-loop` — 截止日期临近/逾期提醒
- `auto-sync` — 每小时刷新联系人和归档状态

**实时镜像。** 每条收发的消息都会立即写入 `messages` 表；FTS5 索引通过触发器同步，因此搜索在本地以毫秒级完成。SQLite 以 WAL 模式运行并设置了 busy timeout，机器人、镜像和调度器不会互相阻塞。

**惰性转录。** 镜像时语音消息不带转录保存；转录在分析该聊天时才执行（本地 faster-whisper 或 OpenAI Whisper API）。自动回复从不等待转录。

**`/sync` 时预加载。** 对最活跃的前 N 个聊天一次性加载最近约 50 条消息以预热缓存；之后由镜像保持最新。

---

## 技术栈

- Python 3.12
- **aiogram 3.x** — control bot
- **Telethon 1.36+** — userbot (MTProto)
- **SQLAlchemy 2** + **aiosqlite** + **SQLite FTS5** — 数据库与全文搜索
- **Qdrant**（嵌入式）— 向量搜索
- **OpenAI SDK** + **google-genai** — LLM
- **faster-whisper** + OpenAI Whisper API — 语音转录（local / api / hybrid）
- **pypdf**、**python-docx** — 文档
- **rapidfuzz** — 联系人模糊匹配
- **cryptography (Fernet)** — 机密加密
- **segno** — 登录用二维码（纯 Python）

### 模型

默认模型名称位于 `src/config.py`（`LLMDefaults`），可在 `.env` 中覆盖，无需改代码：

| 变量 | 默认值 |
|---|---|
| `OPENAI_CHAT_LIGHT` / `OPENAI_CHAT_HEAVY` | `gpt-6.1-terra` / `gpt-5.5` |
| `OPENAI_EMBED` | `text-embedding-3-small` |
| `GEMINI_CHAT_LIGHT` / `GEMINI_CHAT_HEAVY` | `gemini-3.6-flash` / `gemini-3.1-pro-preview` |
| `GEMINI_EMBED` | `gemini-embedding-001` |

如果提供商拒绝某个模型名称（已下线、已改名、未对你的密钥开放），机器人会在聊天中告诉你该修改哪个变量。更换嵌入模型（或向量维度）会重建向量索引：请对需要的聊天重新执行 `/index`。

---

## 快速开始（Docker）

### 1. 准备

| 内容 | 获取方式 |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) → `/newbot` |
| `OWNER_TELEGRAM_ID` | [@userinfobot](https://t.me/userinfobot) 会发给你 `id` |
| `api_id` 和 `api_hash` | https://my.telegram.org → API development tools（稍后在机器人中输入） |

**无需自己生成加密密钥：**首次启动时机器人会自动创建并保存到 `data/encryption.key`。请将该文件与 `data/app.db` 一起备份：没有它，已保存的会话和 API 密钥将无法读取。如果 `.env` 中已有 `ENCRYPTION_KEY`，则照旧使用。

### 2. `.env`

```env
BOT_TOKEN=123456:AA...
OWNER_TELEGRAM_ID=987654321
```

（`.env.example` 列出了可选变量：数据库路径、模型名称。）

### 3. 启动

```bash
docker compose up -d --build
docker compose logs -f assistant
```

首次构建需要 3–5 分钟（Python + ffmpeg + 依赖），镜像会被缓存。

`./data/` 作为 volume 挂载，其中包含：
- `app.db` — 带 FTS5 索引的 SQLite
- `encryption.key` — 自动生成的加密密钥（如果你没有设置自己的）
- `qdrant/` — 向量存储
- `media/` — 下载的语音/音频/文档
- `cache/` — `faster-whisper` 模型缓存（首次转录后约 500 MB）

不使用 Docker：先 `pip install -r requirements.txt`，再 `python main.py`。

### 4. 在机器人中登录

在与 control bot 的聊天中：

1. `/start` — 问候与帮助
2. `/login` — 逐步完成：
   - `api_id`（数字）
   - `api_hash`（32 位十六进制）
   - 选择登录方式：
     - **验证码** — 输入手机号，然后输入来自 Telegram/短信的验证码，**数字之间加空格**（`1 2 3 4 5`），否则 Telegram 一旦在聊天中看到明文验证码就会使其失效
     - **二维码** — 机器人会发送一张图片；用手机上的 Telegram 扫描（设置 → 设备 → 链接桌面设备）。无需输入手机号和验证码
   - 如已开启，输入 2FA 密码（登录成功后含密码的消息会立即被删除）
3. `/settings → 🔑 API 密钥` — OpenAI 或 Gemini 密钥（保存前会验证）
4. `/settings → 🌐 语言` 和 `🌍 时区`
5. `/sync` — 加载联系人和消息

之后就可以用文字或语音直接对机器人说话了。

---

## 设置

`/settings` 是主菜单。每个功能都是带说明和开关的独立分区：

- **🌐 语言** — 界面语言（en、ru、uk、zh）。
- **🌍 时区** — 调度器和时间显示都以此为准。
- **🔄 自动回复** — 见下文。冷却 5/15/30/60 分钟（机器人使用你所选的值）。仅限私聊，不含群组和机器人，仅在你离线时。
- **☀ 摘要** — 早间汇总：谁在等你回复、紧急承诺、自动回复情况。
- **⏰ 提醒** — 截止日期提醒。提前 1/2/4/12/24 小时；逾期提醒。
- **📰 新闻** — 按 `/news_topics` 中的主题自动发送摘要。
- **🛡 隐私** — 忽略归档（默认开启）：归档聊天不会被加载到任何地方。
- **🤖 LLM** — OpenAI ↔ Gemini，轻型 ↔ 重型模型。
- **🎤 转录** — `local` / `api` / `hybrid`。
- **🔑 API 密钥** — 加密保存。

任何设置也都可以**通过对话**修改：“早上 7 点发摘要”、“关闭新闻”、“界面语言改成中文”。

### 自动回复

- **固定文本模式（默认）。** 你离线时发送同一段你自己写的文字。这是最安全的选择。
- **智能模式。** 由 LLM 以你的风格写一句简短回复。它**只**发给你的 Telegram 联系人（或只发给你用 `/smart_allow` 允许的人，取决于设置）；其他人收到固定文本。对方写的内容只作为标记之间的数据传给模型，回复在发送前会被检查：含链接、@提及、银行卡或账号、验证码、要钱内容的回复不会原样发出，而是改发固定文本。

---

## 安全与隐私

- 每个路由器上只有 `OWNER_TELEGRAM_ID` 能通过 `OwnerOnly` 过滤器。
- Fernet 加密 session-string、api_hash 和所有 LLM 密钥。密钥来自 `ENCRYPTION_KEY` 或 `data/encryption.key`，不会进入数据库。
- 含 2FA 密码和 API 密钥的消息在成功后会立即从聊天中删除。
- `.env` 和 `data/` 已从 git 中排除。
- 镜像把消息写入**你机器上的本地数据库**，不会发送到别处（除了你选择的 LLM 提供商，且仅限你调用的功能）。
- 归档聊天默认不可见。
- 所有外发消息都要经过两步确认（`PendingAction`）。

---

## 从旧版本升级

- 数据库在启动时自动升级（添加新列，你的数据保持不变）。现有用户在 `/settings` 中更改之前仍使用俄语界面。
- 向量索引的格式变了（点 ID 现在是由用户、聊天和消息生成的 UUID）。首次启动时旧的 Qdrant 集合会被删除，“已索引”标记会被重置；请对需要语义搜索的聊天重新执行 `/index <名称>`。全文搜索不受影响。
- 自动回复保持原有模式，但*智能*回复现在只发给 Telegram 联系人和 `/smart_allow` 中的人；其他人收到固定文本。
- `/settings` 中的自动回复冷却现在真正生效了（以前固定为 30 分钟）。

---

## 项目结构

```
src/
├── main.py                  # 启动：init_db → 向量索引检查 → userbots → 受监督的调度器 → bot
├── config.py                # pydantic-settings + LLMDefaults（模型名称，可由 .env 覆盖）
├── crypto.py                # Fernet，密钥来自 .env 或 data/encryption.key
├── i18n.py                  # t(key, lang)，语言判定
├── locales/                 # 翻译表（每个键对应 en、ru、uk、zh）
├── bot/
│   ├── app.py               # 路由器注册（free_text 最后），命令菜单
│   ├── commands.py          # 按语言 set_my_commands
│   ├── middleware.py        # 把界面语言传给处理器
│   ├── errors.py            # 全局错误处理（模型不可用 → 提示所有者）
│   ├── filters.py           # OwnerOnly
│   ├── states.py            # FSM 状态
│   └── handlers/            # start, login（验证码/二维码）, settings, chat, catchup, send, search,
│                            # todos, digest, style, news, news_topics, smart_reply, free_text
├── core/
│   ├── agent.py             # LLM intent router
│   ├── search_service.py    # FTS5 + 向量，reciprocal rank fusion
│   ├── vector_store.py      # Qdrant embedded，UUID5 点 ID，索引模式版本
│   ├── indexer.py           # 批量索引 → embeddings
│   ├── reply_guard.py       # 自动回复的输出过滤和数据隔离
│   ├── supervisor.py        # 重启崩溃的后台循环
│   ├── chat_finder.py, chat_service.py, summarizer.py, style_profile.py, commitment_extractor.py,
│   ├── digest.py, news.py, reminders.py, auto_sync.py, transcription.py, documents.py, ...
├── userbot/                 # manager, dialogs, auto_reply, dialog_events, mirror
├── llm/                     # base, openai_provider, gemini_provider, router, errors
└── db/                      # models, session（WAL、FTS5、启动迁移）, repo
tests/                       # pytest：ID、迁移、冷却、输出过滤、搜索、批处理、密钥、i18n
```

---

## 已知限制

- **Telegram ToS**：带自动回复的 userbot 属于灰色地带。自动回复默认关闭，使用中性的固定文本，并在两次回复之间设有冷却。
- **单实例**：嵌入式 Qdrant 会锁定 `data/qdrant/`，不能用同一份数据运行两个机器人。
- **单租户**：`OwnerOnly` 过滤器按单一所有者设计。
- **迁移**：内置迁移会补充缺失的列并重建向量索引。更大的变更不在覆盖范围内；升级前请备份 `data/`。
- 中文和乌克兰语界面文本未经母语者审校，欢迎提出修改建议。

---

## 速查

```bash
# 日志
docker compose logs -f assistant

# 进入容器
docker compose exec assistant sh

# 完全重置数据库（Telethon 会话、密钥、联系人——全部）
docker compose down
rm -f data/app.db data/app.db-journal data/app.db-shm data/app.db-wal
docker compose up -d

# 更改模型名称：.env → OPENAI_CHAT_LIGHT=...（见“模型”）

# 测试
pip install -r requirements-dev.txt
python -m pytest -q
```

---

## 反馈

发现了 bug 或有想法？请提交 [issue](https://github.com/Magerko/TelegramHelper/issues)：有 bug 报告和功能建议的模板。报告 bug 时请附上相关日志行（去掉令牌和个人数据）。另见 [CONTRIBUTING.md](CONTRIBUTING.md)。

---

## 许可证

MIT。
