# TelegramHelper

**English** · [Русский](README.ru.md) · [Українська](README.uk.md) · [简体中文](README.zh.md)

A personal AI assistant for a Telegram account. Two parts in one process:

- **Userbot** (Telethon) connects to your account over MTProto. It mirrors every incoming and outgoing message into a local database, auto-replies while you are offline and sends messages in your name.
- **Control bot** (aiogram) is the Telegram bot you manage everything through. It understands commands and **free text or voice** through an LLM agent.

Only the owner (`OWNER_TELEGRAM_ID`) can use it. The Telethon session, API keys and `api_hash` are stored in a local SQLite database, encrypted with Fernet.

The bot speaks **English, Russian, Ukrainian and Simplified Chinese**: pick the language in `/settings → Language` (by default it follows your Telegram language, falling back to English).

---

## The idea: talk to it like to a person

Say or write to the bot in plain language and the agent works out what to do.

| What the owner says | What happens |
|---|---|
| "Tell Olya the call is at 8" | Draft → confirmation → sent |
| "Write him hi" (after talking about a contact) | Remembers the last contact from the conversation |
| "In one of my chats I was discussing furniture — where did we stop?" | Search by text and by contact names → choose → catch-up |
| "Give me an excerpt of the chat with Artem" | Summary |
| "What are the tasks in the chat with the boss" | Extracts and stores commitments |
| "Give me news on AI agents for the last 48 hours" | Digest from the subscribed channels |
| "Add the topic AI", "remove the topic regulation" | Manages the morning auto-news |
| "Digest at 9 am", "turn news off", "time zone Europe/London" | Changes settings in conversation |
| "Remind me tomorrow at 18:00 to call mum" | Creates a reminder (the agent knows your time zone) |
| "Set reminders from the chat with Artem" | Extracts promises and puts them into /todos |
| "Turn on news and the digest at 7, add the topic AI" | Several actions at once |
| A voice message | Transcription → agent → action |

You can write to the agent in any of the four languages; it answers in the language you picked in the settings. Anything visible to other people (sending a message) is always confirmed with an inline button.

---

## Commands

**Account**
- `/login`: api_id → api_hash → sign in with a **code (Telegram/SMS) or a QR code** → 2FA if enabled
- `/logout`: delete the saved session
- `/sync`: refresh contacts and prefetch recent messages of the 30 most active chats in the background

**Settings**
- `/settings`: main menu with sections (language, time zone, auto-reply, digest, reminders, news, privacy, LLM, transcription, API keys)

**Chats**
- `/chat <name>`: pick a contact → summary / tasks / reply draft / catch-up
- `/catchup <name>`: straight to "where we left off"
- `/send <instruction>`: "tell Olya the call is at 8" (with confirmation)
- `/search <text>`: search your messages (see below)
- `/index <name>`: index a chat for semantic search
- `/smart_allow <name>` / `/smart_deny <name>`: who may receive *smart* auto-replies besides your Telegram contacts

**Memory**
- `/todos`: open commitments (mine and to me) with done/cancel buttons
- `/style <name>`: rebuild my communication style profile for this contact
- `/digest [now|on|off|at HH:MM]`: morning digest

**News**
- `/news <topic> [--hours=24]`: one-off digest from the subscribed channels
- `/news_channels`: mark source channels
- `/news_topics`: topics for the morning auto-news

The command list is also registered in the bot's "/" menu, localized per language.

### How search works

`/search` always uses the **SQLite FTS5** full-text index that the mirror keeps up to date: it works immediately, needs no LLM key and no indexing. The tokenizer does no stemming, so each longer word is searched by its prefix (a crude but effective way to match "мебель"/"мебелью" or "meeting"/"meetings"). Chinese has no spaces, so Chinese queries additionally use a substring match.

If you added an LLM key and ran `/index <name>` for a chat, a **semantic (vector) search** runs as well, and both result lists are merged by reciprocal rank fusion. A message found by both ranks first.

---

## How it works

```
┌──────────────────────────────────────────────────┐
│  Control Bot (aiogram)                           │
│  commands, FSM, inline menus,                    │
│  free text + voice → agent, i18n (en/ru/uk/zh)   │
└────────────┬─────────────────────────────────────┘
             │
┌────────────▼─────────────────────────────────────┐
│  Core                                            │
│  • Agent (LLM intent router)                     │
│  • LLM router (OpenAI ↔ Gemini)                  │
│  • ChatService, Summarizer, Style profile        │
│  • Commitments, Reminders, Digest, News          │
│  • Hybrid search (FTS5 + vectors)                │
└────────────┬───────────────────────┬─────────────┘
             │ MTProto                │ embeddings/LLM
┌────────────▼─────────┐     ┌────────▼──────────┐
│ Userbot (Telethon)   │     │ Storage           │
│ • Code/QR login, 2FA │     │ • SQLite + FTS5   │
│ • NewMessage mirror  │     │ • Qdrant embedded │
│ • UpdateFolderPeers  │     │ • Fernet secrets  │
│ • Auto-reply offline │     │                   │
└──────────────────────┘     └───────────────────┘
```

**Background tasks** run in one event loop under a supervisor: a crashed task is logged and restarted after a growing pause instead of dying silently.
- `digest-scheduler`: morning digest at the chosen time in the owner's time zone
- `news-scheduler`: auto-digest by favourite topics
- `reminders-loop`: pings about approaching and overdue deadlines
- `auto-sync`: refreshes contacts and the archive status every hour

**Real-time mirror.** Every incoming and outgoing message is written to the `messages` table at once; the FTS5 index follows via triggers, so search is local and takes milliseconds. SQLite runs in WAL mode with a busy timeout, so the bot, the mirror and the schedulers do not block each other.

**Lazy transcription.** Voice messages are saved without a transcript when mirrored; it runs when you analyse that chat (faster-whisper locally or the OpenAI Whisper API). Auto-replies never wait for it.

**Prefetch on `/sync`.** Once, for the top-N active chats, the last ~50 messages are loaded to warm the cache; after that the mirror keeps it fresh.

---

## Stack

- Python 3.12
- **aiogram 3.x**: control bot
- **Telethon 1.36+**: userbot (MTProto)
- **SQLAlchemy 2** + **aiosqlite** + **SQLite FTS5**: database and full-text search
- **Qdrant** (embedded): vector search
- **OpenAI SDK** + **google-genai**: LLM
- **faster-whisper** + OpenAI Whisper API: voice transcription (local / api / hybrid)
- **pypdf**, **python-docx**: documents
- **rapidfuzz**: fuzzy contact resolver
- **cryptography (Fernet)**: secret encryption
- **segno**: QR code for login (pure Python)

### Models

Default model names live in `src/config.py` (`LLMDefaults`) and can be overridden in `.env` without touching the code:

| Variable | Default |
|---|---|
| `OPENAI_CHAT_LIGHT` / `OPENAI_CHAT_HEAVY` | `gpt-6.1-terra` / `gpt-5.5` |
| `OPENAI_EMBED` | `text-embedding-3-small` |
| `GEMINI_CHAT_LIGHT` / `GEMINI_CHAT_HEAVY` | `gemini-3.6-flash` / `gemini-3.1-pro-preview` |
| `GEMINI_EMBED` | `gemini-embedding-001` |

If a provider rejects a model name (retired, renamed, not enabled for your key), the bot writes to your chat which variable to change. Changing the embedding model (or its vector size) rebuilds the vector index: run `/index` again per chat.

---

## Quick start (Docker)

### 0. Get the code

```bash
git clone https://github.com/Magerko/TelegramHelper.git
cd TelegramHelper
cp .env.example .env        # Windows (cmd): copy .env.example .env
```

### 1. Prepare

| What | Where to get it |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) → `/newbot` |
| `OWNER_TELEGRAM_ID` | [@userinfobot](https://t.me/userinfobot) sends your `id` |
| `api_id` and `api_hash` | https://my.telegram.org → API development tools (entered later in the bot) |

There is **no need to generate an encryption key**: on first start the bot creates one and keeps it in `data/encryption.key`. Back that file up together with `data/app.db`: without it saved sessions and API keys cannot be read. If you already have `ENCRYPTION_KEY` in `.env`, it is used as before.

### 2. `.env`

The file was created in step 0 from `.env.example`; open it and fill in the two required lines:

```env
BOT_TOKEN=123456:AA...
OWNER_TELEGRAM_ID=987654321
```

(`.env.example` lists the optional variables: database path, model names.)

### 3. Start

```bash
docker compose up -d --build
docker compose logs -f assistant
```

The first build takes 3–5 minutes (Python + ffmpeg + dependencies); the image is cached.

`./data/` is mounted as a volume and holds:
- `app.db`: SQLite with the FTS5 index
- `encryption.key`: the generated encryption key (if you did not set one)
- `qdrant/`: the vector store
- `media/`: downloaded voice/audio/documents
- `cache/`: `faster-whisper` model cache (~500 MB after the first transcription)

Without Docker: `pip install -r requirements.txt`, then `python main.py`.

### 4. Sign in through the bot

In the chat with the control bot:

1. `/start`: greeting and help
2. `/login`, step by step:
   - `api_id` (a number)
   - `api_hash` (32 hex characters)
   - choose how to sign in:
     - **Code**: your phone number, then the code from Telegram/SMS **with spaces between the digits** (`1 2 3 4 5`), otherwise Telegram invalidates a code it sees in plain text
     - **QR code**: the bot sends a QR image; scan it in Telegram on your phone (Settings → Devices → Link Desktop Device). No phone number and no code to type
   - the 2FA password if enabled (the message is deleted right after a successful sign-in)
3. `/settings → 🔑 API keys`: an OpenAI or Gemini key (checked before saving)
4. `/settings → 🌐 Language` and `🌍 Time zone`
5. `/sync`: load contacts and prefetch messages

After that you can write to the bot in plain text or by voice.

---

## Settings

`/settings` is the main menu. Each feature is a section with a description and toggles:

- **🌐 Language**: interface language (en, ru, uk, zh).
- **🌍 Time zone**: the base for schedulers and for how times are shown.
- **🔄 Auto-reply**: see below. Cooldown 5/15/30/60 min (the value you choose is what the bot uses). Private chats only, no groups or bots, only while you are offline.
- **☀ Digest**: morning summary: who waits for a reply, hot commitments, auto-replies.
- **⏰ Reminders**: deadline pings. Lead 1/2/4/12/24 h; overdue alert.
- **📰 News**: auto-digest on the topics from `/news_topics`.
- **🛡 Privacy**: ignore the archive (on by default): archived chats are not loaded anywhere.
- **🤖 LLM**: OpenAI ↔ Gemini, light ↔ heavy model.
- **🎤 Transcription**: `local` / `api` / `hybrid`.
- **🔑 API keys**: stored encrypted.

Any setting can also be changed in conversation: "digest at 7 am", "turn the news off", "interface language Ukrainian".

### Auto-reply

- **Template mode (default).** The same text, written by you, is sent while you are offline. This is the safe choice.
- **Smart mode.** An LLM writes a short reply in your style. It is sent **only** to your Telegram contacts (or only to people you allowed with `/smart_allow`, depending on the setting); everybody else gets the template. What the other person writes is passed to the model strictly as data between markers, and the reply is checked before sending: replies containing links, @mentions, card or account numbers, codes, or money requests are never sent as is; the template goes out instead.
- **Limits and confirmations.** There is a cooldown per contact (1 minute to 7 days) and a cap for any 24 hours (a sliding window, not a calendar day), per contact and overall (defaults: 3 and 30; both in `/settings`). Smart replies must not promise, agree or confirm anything in your name; they may only say that you are not available now. A change of a sensitive setting (auto-reply on/off, mode, text, scope; LLM provider; transcription mode; archive) requested through the chat with the agent is applied only after you press a button, and a template containing a link or payment details asks for an extra confirmation.
- A message **forwarded** to the bot is only retold, never executed as a command.

---

## Where your data goes

- **Stays on your machine:** the SQLite database (all mirrored messages, contacts, commitments, settings), the vector store, downloaded media (voice files and documents are deleted right after recognition) and the encryption key. Secrets (Telethon session, `api_hash`, API keys) are encrypted in the database with Fernet; message texts are **not** encrypted, so protect the disk and the backups.
- **Goes to the LLM provider you chose (OpenAI or Gemini)** whenever a feature needs the model: the text of the chats you analyse (`/chat`, `/catchup`, `/send` parsing, free-text commands), the **messages of other people** in them, the morning digest (waiting messages, commitments, auto-replies), news posts from your channels, the texts sent for embeddings when you run `/index` and for each `/search` query, and, in smart auto-reply mode, the incoming message and the last messages of that chat. With `api` or `hybrid` transcription the voice file goes to OpenAI.
- **Auto-replies go out without your confirmation.** That is their purpose; only the sending of messages you request is confirmed by a button. Keep the mode on "template" if you do not want an LLM to write in your name.
- Check how each provider uses API data before you rely on it: OpenAI: https://developers.openai.com/api/docs/guides/your-data; Gemini API: https://aistudio.google.com/docs/terms. These terms change; read the current versions.
- Your contacts have not agreed to their messages being processed by a third party. Whether that is acceptable for your chats and in your country is your decision.

---

## Security and privacy

- Only `OWNER_TELEGRAM_ID` passes the `OwnerOnly` filter on every router.
- Fernet encrypts the session string, `api_hash` and all LLM keys. The key comes from `ENCRYPTION_KEY` or `data/encryption.key` and never enters the database.
- Messages with the 2FA password and API keys are deleted from the chat right after success.
- `.env` and `data/` are excluded from git.
- The mirror writes messages to a **local database on your machine** and sends them nowhere (except to the LLM provider you choose, for the features you invoke).
- Archived chats are excluded by default.
- Every outgoing message goes through a two-step confirmation (`PendingAction`).
- The mirror does not store your chat with the control bot (API keys and 2FA passwords typed there); older copies are removed from the database at the first start.
- File names chosen by other people never become paths: media is saved as `<chat>_<message>.<whitelisted suffix>`, size and duration are limited, and the file is deleted after recognition.
- LLM output shown to you is sanitized: links stay clickable only when they point to the posts that were passed to the model, others are printed as text with the real address.
- The container drops every Linux capability except the three needed to write to `./data` (`CHOWN`, `DAC_OVERRIDE`, `FOWNER`), cannot gain new privileges and can optionally run without root (see "Updating").

---

## Updating from an older version

**Before updating, copy the encryption key to a safe place that is NOT next to the database copy** (a password manager, for example): the `ENCRYPTION_KEY` line of `.env` or the file `data/encryption.key`. Without that key a restored `app.db` cannot be read: the Telegram session and API keys in it are lost. The bot refuses to start if the database holds secrets and the key is missing, and it never invents a new key in that case.

```bash
docker compose down                 # stop the bot first so the files are consistent
cp -a data data-backup              # the whole folder: app.db AND app.db-wal / app.db-shm, qdrant/, encryption.key
git pull
docker compose up -d --build
```

Copy `app.db` together with its `app.db-wal` and `app.db-shm` files (SQLite runs in WAL mode; a copy of `app.db` alone can miss the latest messages). `cp -a data data-backup` does that, and so does stopping the bot first.

**Running the container without root (optional).** By default the container runs as root, as older versions did, so an existing `./data` keeps working after `git pull` with no extra steps. It still drops every Linux capability except `CHOWN`, `DAC_OVERRIDE` and `FOWNER` and runs with `no-new-privileges`. To run it as the unprivileged user uid 10001 instead (Linux host):

```bash
docker compose down
mkdir -p data                        # a fresh install: otherwise Docker creates the folder owned by root
sudo chown -R 10001:10001 data       # on the host
echo 'APP_UID=10001' >> .env
echo 'APP_GID=10001' >> .env
docker compose up -d --build
```

With `APP_UID` set, the `cap_add` block in `docker-compose.yml` is not needed and can be deleted; keep `cap_drop: ALL`. To run as your own user instead of 10001, use the output of `id -u` and `id -g` for `APP_UID`, `APP_GID` and the `chown`. To go back to root, remove the two lines from `.env`. If the bot exits at start with `Cannot write to the data directory ...` in `docker compose logs`, the `chown` step was skipped: the message names the directory, the uid the process runs as and the owner of the folder, and gives the exact `chown` command.

What changes for you:


- The database is upgraded automatically at start-up (new columns are added, your data stays). Existing users keep Russian as the interface language until they change it in `/settings`.
- The vector index layout changed (point ids are now UUIDs derived from the user, chat and message). On the first start the old Qdrant collection is dropped and the "indexed" flags are reset; run `/index <name>` again for the chats you want in semantic search. Full-text search is not affected.
- Auto-reply stays in the mode you had, but *smart* replies now go only to your Telegram contacts or to people from `/smart_allow`; for others the template is sent.
- The auto-reply cooldown from `/settings` is now actually used (it used to be fixed at 30 minutes).
- Auto-replies are now also capped for any 24 hours (3 per contact, 30 overall by default), and the default template follows the interface language.
- Changes to sensitive settings that come from the chat with the agent now need a button press; forwarded messages are only retold.
- Search now treats "е" and "ё" alike and no longer fails on hyphens; the full-text index is rebuilt once at the first start (it can take a moment on a large database).
- Messages of your chat with the control bot, saved by older versions, are deleted from the database at the first start.
- If the database holds secrets and no encryption key can be found, the bot stops with an explanation instead of creating a new key.

---

## Project structure

```
src/
├── main.py                  # bootstrap: init_db → vector index check → userbots → supervised schedulers → bot
├── config.py                # pydantic-settings + LLMDefaults (model names, overridable from .env)
├── crypto.py                # Fernet, key from .env or data/encryption.key
├── i18n.py                  # t(key, lang), language resolution
├── locales/                 # translation tables (en, ru, uk, zh per key)
├── bot/
│   ├── app.py               # router registration (free_text last), commands menu
│   ├── commands.py          # set_my_commands per language
│   ├── middleware.py        # puts the interface language into handlers
│   ├── errors.py            # global error handler (unavailable model → hint to the owner)
│   ├── filters.py           # OwnerOnly
│   ├── states.py            # FSM states
│   └── handlers/            # start, login (code/QR), settings, chat, catchup, send, search,
│                            # todos, digest, style, news, news_topics, smart_reply, free_text
├── core/
│   ├── agent.py             # LLM intent router
│   ├── search_service.py    # FTS5 + vectors, reciprocal rank fusion
│   ├── vector_store.py      # Qdrant embedded, UUID5 point ids, index schema version
│   ├── indexer.py           # batched indexing → embeddings
│   ├── reply_guard.py       # output filter and data fencing for auto-reply
│   ├── supervisor.py        # restarts crashed background loops
│   ├── chat_finder.py, chat_service.py, summarizer.py, style_profile.py, commitment_extractor.py,
│   ├── digest.py, news.py, reminders.py, auto_sync.py, transcription.py, documents.py, ...
├── userbot/                 # manager, dialogs, auto_reply, dialog_events, mirror
├── llm/                     # base, openai_provider, gemini_provider, router, errors
└── db/                      # models, session (WAL, FTS5, startup migrations), repo
tests/                       # pytest: ids, migration, cooldown, output filter, search, batching, keys, i18n
```

---

## Known limitations

- **Telegram ToS**: a userbot with auto-reply is a grey area. Auto-reply is off by default and uses a neutral template with a cooldown between replies.
- **Single instance**: embedded Qdrant locks `data/qdrant/`, so you cannot run two bots on the same data.
- **Single tenant**: the `OwnerOnly` filter is built for one owner.
- **Migrations**: the built-in ones add missing columns and rebuild the vector index. Anything bigger is not covered; back up `data/` before updating.
- Chinese and Ukrainian interface texts were not reviewed by native speakers; corrections are welcome.

---

## Cheat sheet

```bash
# logs
docker compose logs -f assistant

# shell in the container
docker compose exec assistant sh

# full database reset (Telethon session, keys, contacts, everything)
docker compose down
rm -f data/app.db data/app.db-journal data/app.db-shm data/app.db-wal
docker compose up -d

# change model names: .env → OPENAI_CHAT_LIGHT=... (see "Models")

# tests
pip install -r requirements-dev.txt
python -m pytest -q
```

---

## Feedback

Found a bug or have an idea? Open an [issue](https://github.com/Magerko/TelegramHelper/issues): there are templates for bug reports and feature requests. For a bug please attach the relevant log lines (remove tokens and personal data). See also [CONTRIBUTING.md](CONTRIBUTING.md).

---

## License

MIT.
