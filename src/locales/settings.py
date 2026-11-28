MESSAGES = {
    # ---- main menu ----
    "settings.menu": {
        "en": (
            "⚙ <b>Settings</b>\n\n"
            "🌐 Language: <b>{language}</b>\n"
            "🌍 Time zone: <b>{tz}</b>\n"
            "🔄 Auto-reply: {auto_reply} ({mode}, cooldown {cooldown} min)\n"
            "☀ Digest: {digest} ({digest_time})\n"
            "⏰ Reminders: {reminders} ({lead}h ahead; overdue {overdue})\n"
            "📰 News: {news} (window {window}h)\n"
            "🛡 Ignore archive: {archive}\n"
            "🤖 LLM: <b>{provider}</b> · {weight}\n"
            "🎤 Transcription: <b>{transcription}</b>\n"
            "🔑 Keys: OpenAI {openai} · Gemini {gemini}\n\n"
            "<i>Tap a section to open its settings and description.</i>"
        ),
        "ru": (
            "⚙ <b>Настройки</b>\n\n"
            "🌐 Язык: <b>{language}</b>\n"
            "🌍 Часовой пояс: <b>{tz}</b>\n"
            "🔄 Авто-ответ: {auto_reply} ({mode}, кулдаун {cooldown} мин)\n"
            "☀ Дайджест: {digest} ({digest_time})\n"
            "⏰ Напоминания: {reminders} (за {lead}ч; просрочки {overdue})\n"
            "📰 Новости: {news} (окно {window}ч)\n"
            "🛡 Игнорировать архив: {archive}\n"
            "🤖 LLM: <b>{provider}</b> · {weight}\n"
            "🎤 Транскрипция: <b>{transcription}</b>\n"
            "🔑 Ключи: OpenAI {openai} · Gemini {gemini}\n\n"
            "<i>Тапни раздел, чтобы открыть его настройки и описание.</i>"
        ),
        "uk": (
            "⚙ <b>Налаштування</b>\n\n"
            "🌐 Мова: <b>{language}</b>\n"
            "🌍 Часовий пояс: <b>{tz}</b>\n"
            "🔄 Автовідповідь: {auto_reply} ({mode}, кулдаун {cooldown} хв)\n"
            "☀ Дайджест: {digest} ({digest_time})\n"
            "⏰ Нагадування: {reminders} (за {lead}год; прострочення {overdue})\n"
            "📰 Новини: {news} (вікно {window}год)\n"
            "🛡 Ігнорувати архів: {archive}\n"
            "🤖 LLM: <b>{provider}</b> · {weight}\n"
            "🎤 Транскрипція: <b>{transcription}</b>\n"
            "🔑 Ключі: OpenAI {openai} · Gemini {gemini}\n\n"
            "<i>Торкнись розділу, щоб відкрити його налаштування й опис.</i>"
        ),
        "zh": (
            "⚙ <b>设置</b>\n\n"
            "🌐 语言：<b>{language}</b>\n"
            "🌍 时区：<b>{tz}</b>\n"
            "🔄 自动回复：{auto_reply}（{mode}，冷却 {cooldown} 分钟）\n"
            "☀ 摘要：{digest}（{digest_time}）\n"
            "⏰ 提醒：{reminders}（提前 {lead} 小时；逾期提醒 {overdue}）\n"
            "📰 新闻：{news}（时间窗口 {window} 小时）\n"
            "🛡 忽略归档：{archive}\n"
            "🤖 LLM：<b>{provider}</b> · {weight}\n"
            "🎤 转录：<b>{transcription}</b>\n"
            "🔑 密钥：OpenAI {openai} · Gemini {gemini}\n\n"
            "<i>点按某个分区查看其设置和说明。</i>"
        ),
    },
    "settings.btn.language": {"en": "🌐 Language", "ru": "🌐 Язык", "uk": "🌐 Мова", "zh": "🌐 语言"},
    "settings.btn.tz": {"en": "🌍 Time zone", "ru": "🌍 Часовой пояс", "uk": "🌍 Часовий пояс", "zh": "🌍 时区"},
    "settings.btn.auto_reply": {"en": "🔄 Auto-reply", "ru": "🔄 Авто-ответ", "uk": "🔄 Автовідповідь", "zh": "🔄 自动回复"},
    "settings.btn.digest": {"en": "☀ Digest", "ru": "☀ Дайджест", "uk": "☀ Дайджест", "zh": "☀ 摘要"},
    "settings.btn.reminders": {"en": "⏰ Reminders", "ru": "⏰ Напоминания", "uk": "⏰ Нагадування", "zh": "⏰ 提醒"},
    "settings.btn.news": {"en": "📰 News", "ru": "📰 Новости", "uk": "📰 Новини", "zh": "📰 新闻"},
    "settings.btn.privacy": {"en": "🛡 Privacy", "ru": "🛡 Приватность", "uk": "🛡 Приватність", "zh": "🛡 隐私"},
    "settings.btn.llm": {"en": "🤖 LLM", "ru": "🤖 LLM", "uk": "🤖 LLM", "zh": "🤖 LLM"},
    "settings.btn.transcription": {"en": "🎤 Transcription", "ru": "🎤 Транскрипция", "uk": "🎤 Транскрипція", "zh": "🎤 转录"},
    "settings.btn.keys": {"en": "🔑 API keys", "ru": "🔑 API-ключи", "uk": "🔑 API-ключі", "zh": "🔑 API 密钥"},
    "settings.btn.close": {"en": "❌ Close", "ru": "❌ Закрыть", "uk": "❌ Закрити", "zh": "❌ 关闭"},
    "settings.btn.back": {"en": "← Settings menu", "ru": "← Меню настроек", "uk": "← Меню налаштувань", "zh": "← 设置菜单"},
    "settings.weight.heavy": {"en": "heavy", "ru": "тяжёлая", "uk": "важка", "zh": "重型"},
    "settings.weight.light": {"en": "light", "ru": "лёгкая", "uk": "легка", "zh": "轻型"},
    "settings.mode.static": {"en": "template", "ru": "заготовка", "uk": "заготовка", "zh": "固定文本"},
    "settings.mode.smart": {"en": "smart", "ru": "умный", "uk": "розумний", "zh": "智能"},
    "settings.unknown_toggle": {"en": "Unknown toggle", "ru": "Неизвестный переключатель", "uk": "Невідомий перемикач", "zh": "未知开关"},
    "settings.invalid_value": {"en": "Invalid value", "ru": "Невалидное значение", "uk": "Недійсне значення", "zh": "无效的值"},
    "settings.invalid_number": {"en": "Invalid number", "ru": "Невалидное число", "uk": "Недійсне число", "zh": "无效的数字"},
    "settings.unknown_field": {"en": "Unknown field", "ru": "Неизвестное поле", "uk": "Невідоме поле", "zh": "未知字段"},
    "settings.section_missing": {"en": "Section not found.", "ru": "Раздел не найден.", "uk": "Розділ не знайдено.", "zh": "未找到该分区。"},

    # ---- language ----
    "settings.language.section": {
        "en": "🌐 <b>Language</b>\n\nInterface language of the bot: messages, buttons, the command menu and the assistant's replies.\n\nCurrent: <b>{language}</b>",
        "ru": "🌐 <b>Язык</b>\n\nЯзык интерфейса бота: сообщения, кнопки, меню команд и ответы ассистента.\n\nСейчас: <b>{language}</b>",
        "uk": "🌐 <b>Мова</b>\n\nМова інтерфейсу бота: повідомлення, кнопки, меню команд і відповіді асистента.\n\nЗараз: <b>{language}</b>",
        "zh": "🌐 <b>语言</b>\n\n机器人的界面语言：消息、按钮、命令菜单和助手的回复。\n\n当前：<b>{language}</b>",
    },

    # ---- auto-reply ----
    "settings.auto_reply.section": {
        "en": (
            "🔄 <b>Auto-reply</b>\n\n"
            "When I am <b>offline</b> and a private message arrives, the bot answers. "
            "Private chats only, no groups, no bots. One reply per contact per cooldown.\n\n"
            "<b>Modes</b>:\n"
            "• <b>template</b> — the same text (below) is sent. This is the default and the safe choice.\n"
            "• <b>smart</b> — an LLM writes a short reply in your style from the conversation. "
            "Sent only to the people allowed below; everyone else gets the template. "
            "Replies containing links, payment details, money requests or codes are never sent as is: the template goes out instead.\n\n"
            "Status: <b>{status}</b>\n"
            "Mode: <b>{mode}</b>\n"
            "Smart replies go to: <b>{scope}</b>\n"
            "Cooldown: <b>{cooldown} min</b>\n"
            "Template text:\n<i>«{snippet}»</i>"
        ),
        "ru": (
            "🔄 <b>Авто-ответ</b>\n\n"
            "Когда я <b>оффлайн</b> и приходит личное сообщение — бот отправляет ответ. "
            "Только ЛС, не группы и не боты. Один ответ на контакт раз в кулдаун.\n\n"
            "<b>Режимы</b>:\n"
            "• <b>заготовка</b> — отправляется один и тот же текст (ниже). Режим по умолчанию, самый безопасный.\n"
            "• <b>умный</b> — LLM пишет короткий ответ в твоём стиле по контексту переписки. "
            "Только тем, кому разрешено ниже; остальным уходит заготовка. "
            "Ответ со ссылками, реквизитами, просьбами о деньгах или кодами не отправляется как есть: вместо него уходит заготовка.\n\n"
            "Статус: <b>{status}</b>\n"
            "Режим: <b>{mode}</b>\n"
            "Умные ответы получают: <b>{scope}</b>\n"
            "Кулдаун: <b>{cooldown} мин</b>\n"
            "Текст заготовки:\n<i>«{snippet}»</i>"
        ),
        "uk": (
            "🔄 <b>Автовідповідь</b>\n\n"
            "Коли я <b>офлайн</b> і приходить особисте повідомлення — бот відповідає. "
            "Лише особисті чати, не групи й не боти. Одна відповідь на контакт раз на кулдаун.\n\n"
            "<b>Режими</b>:\n"
            "• <b>заготовка</b> — надсилається один і той самий текст (нижче). Режим за замовчуванням, найбезпечніший.\n"
            "• <b>розумний</b> — LLM пише коротку відповідь у твоєму стилі за контекстом переписки. "
            "Лише тим, кому дозволено нижче; решта отримує заготовку. "
            "Відповідь із посиланнями, реквізитами, проханнями про гроші чи кодами не надсилається як є: замість неї йде заготовка.\n\n"
            "Статус: <b>{status}</b>\n"
            "Режим: <b>{mode}</b>\n"
            "Розумні відповіді отримують: <b>{scope}</b>\n"
            "Кулдаун: <b>{cooldown} хв</b>\n"
            "Текст заготовки:\n<i>«{snippet}»</i>"
        ),
        "zh": (
            "🔄 <b>自动回复</b>\n\n"
            "当我<b>离线</b>且收到私信时，机器人会回复。仅限私聊，不含群组和机器人。每个联系人在冷却时间内只回复一次。\n\n"
            "<b>模式</b>：\n"
            "• <b>固定文本</b> — 发送同一段文字（见下）。这是默认且最安全的选择。\n"
            "• <b>智能</b> — 由 LLM 根据对话以你的风格写一句简短回复。"
            "仅发给下方允许的人，其他人收到固定文本。"
            "含链接、收款信息、要钱或验证码的回复不会原样发出，而是改发固定文本。\n\n"
            "状态：<b>{status}</b>\n"
            "模式：<b>{mode}</b>\n"
            "智能回复发给：<b>{scope}</b>\n"
            "冷却：<b>{cooldown} 分钟</b>\n"
            "固定文本：\n<i>「{snippet}」</i>"
        ),
    },
    "settings.auto_reply.limits": {
        "en": "\nLimit for any 24 hours: <b>{per_peer}</b> per contact, <b>{total}</b> overall",
        "ru": "\nЛимит за 24 часа: <b>{per_peer}</b> на контакт, <b>{total}</b> всего",
        "uk": "\nЛіміт за 24 години: <b>{per_peer}</b> на контакт, <b>{total}</b> усього",
        "zh": "\n24 小时内上限：每个联系人 <b>{per_peer}</b> 条，总计 <b>{total}</b> 条",
    },
    "settings.btn.limit_peer": {"en": "{n}/contact/24h", "ru": "{n}/контакт за 24 ч", "uk": "{n}/контакт за 24 год", "zh": "{n}条/人/24小时"},
    "settings.btn.limit_total": {"en": "{n} total/24h", "ru": "{n} всего за 24 ч", "uk": "{n} усього за 24 год", "zh": "共{n}条/24小时"},
    "settings.scope.contacts": {"en": "Telegram contacts", "ru": "контакты Telegram", "uk": "контакти Telegram", "zh": "Telegram 联系人"},
    "settings.scope.allowlist": {"en": "allowlist only (/smart_allow)", "ru": "только список (/smart_allow)", "uk": "лише список (/smart_allow)", "zh": "仅名单（/smart_allow）"},
    "settings.btn.ar_enable": {"en": "Enable auto-reply", "ru": "Включить авто-ответ", "uk": "Увімкнути автовідповідь", "zh": "启用自动回复"},
    "settings.btn.ar_static": {"en": "📝 Template", "ru": "📝 Заготовка", "uk": "📝 Заготовка", "zh": "📝 固定文本"},
    "settings.btn.ar_smart": {"en": "🤖 Smart", "ru": "🤖 Умный", "uk": "🤖 Розумний", "zh": "🤖 智能"},
    "settings.btn.ar_scope_contacts": {"en": "👥 Contacts", "ru": "👥 Контакты", "uk": "👥 Контакти", "zh": "👥 联系人"},
    "settings.btn.ar_scope_allowlist": {"en": "📋 Allowlist only", "ru": "📋 Только список", "uk": "📋 Лише список", "zh": "📋 仅名单"},
    "settings.btn.ar_edit_text": {"en": "✏ Edit template text", "ru": "✏ Изменить текст заготовки", "uk": "✏ Змінити текст заготовки", "zh": "✏ 修改固定文本"},
    "settings.unit.min": {"en": "m", "ru": "м", "uk": "хв", "zh": "分"},
    "settings.unit.hour": {"en": "h", "ru": "ч", "uk": "г", "zh": "时"},

    # ---- digest ----
    "settings.digest.section": {
        "en": "☀ <b>Morning digest</b>\n\nOnce a day at the chosen time I send a summary: what happened overnight, who is waiting for a reply, urgent commitments and how many auto-replies went out.\n\nStatus: <b>{status}</b>\nTime: <b>{time}</b> · {tz}\n\nThe time zone is a separate section in /settings.\nFor a one-off summary use /digest",
        "ru": "☀ <b>Утренний дайджест</b>\n\nРаз в сутки в указанное время получаю сводку: что произошло за ночь, кто ждёт ответа, горящие обещания и сколько было авто-ответов.\n\nСтатус: <b>{status}</b>\nВремя: <b>{time}</b> · {tz}\n\nЧасовой пояс — отдельный раздел в /settings.\nДля разовой сводки — команда /digest",
        "uk": "☀ <b>Ранковий дайджест</b>\n\nРаз на добу у вказаний час надсилаю зведення: що сталося вночі, хто чекає відповіді, гарячі обіцянки та скільки було автовідповідей.\n\nСтатус: <b>{status}</b>\nЧас: <b>{time}</b> · {tz}\n\nЧасовий пояс — окремий розділ у /settings.\nДля разового зведення — команда /digest",
        "zh": "☀ <b>早间摘要</b>\n\n每天在指定时间发送一份摘要：夜间发生的事、谁在等你回复、紧急的承诺以及自动回复的数量。\n\n状态：<b>{status}</b>\n时间：<b>{time}</b> · {tz}\n\n时区是 /settings 中的单独分区。\n需要一次性摘要请用 /digest",
    },
    "settings.btn.digest_enable": {"en": "Enable digest", "ru": "Включить дайджест", "uk": "Увімкнути дайджест", "zh": "启用摘要"},
    "settings.btn.time": {"en": "⏰ Time: {time}", "ru": "⏰ Время: {time}", "uk": "⏰ Час: {time}", "zh": "⏰ 时间：{time}"},

    # ---- reminders ----
    "settings.reminders.section": {
        "en": "⏰ <b>Deadline reminders</b>\n\nThe bot picks up commitments from your chats (see /todos and the \"Tasks\" button in /chat) and pings you when a deadline is close or overdue.\n\nStatus: <b>{status}</b>\nAhead by: <b>{lead} h</b>\nOverdue alert: <b>{overdue}</b>",
        "ru": "⏰ <b>Напоминания о дедлайнах</b>\n\nБот подгружает обещания из переписок (см. /todos и кнопку «Задачи» в /chat) и пинает, когда дедлайн близок или просрочен.\n\nСтатус: <b>{status}</b>\nЗаранее за: <b>{lead} ч</b>\nАлерт о просрочках: <b>{overdue}</b>",
        "uk": "⏰ <b>Нагадування про дедлайни</b>\n\nБот підтягує обіцянки з переписок (див. /todos і кнопку «Завдання» в /chat) і нагадує, коли дедлайн близько або прострочено.\n\nСтатус: <b>{status}</b>\nЗазделегідь за: <b>{lead} год</b>\nСповіщення про прострочення: <b>{overdue}</b>",
        "zh": "⏰ <b>截止日期提醒</b>\n\n机器人会从聊天中提取承诺（见 /todos 和 /chat 中的“任务”按钮），并在截止日期临近或逾期时提醒你。\n\n状态：<b>{status}</b>\n提前：<b>{lead} 小时</b>\n逾期提醒：<b>{overdue}</b>",
    },
    "settings.btn.rem_enable": {"en": "Enable reminders", "ru": "Включить напоминания", "uk": "Увімкнути нагадування", "zh": "启用提醒"},
    "settings.btn.rem_overdue": {"en": "Overdue alert", "ru": "Алерт при просрочке", "uk": "Сповіщення про прострочення", "zh": "逾期提醒"},

    # ---- news ----
    "settings.news.section": {
        "en": "📰 <b>News</b>\n\n<code>/news topic</code> looks for posts in your subscribed channels over the last N hours and builds a structured overview.\n\n<b>Auto-news</b> (this toggle): when on, every morning at the chosen time the bot sends a digest for each topic from <b>/news_topics</b>.\n\nTo limit the sources to specific channels use /news_channels.\n\nAuto-news: <b>{status}</b>\nSend time: <b>{time}</b> · {tz}\nDefault window: <b>{window} h</b>",
        "ru": "📰 <b>Новости</b>\n\nКоманда <code>/news тема</code> ищет посты в твоих подписанных каналах за последние N часов и собирает структурированный обзор.\n\n<b>Авто-новости</b> (этот тогглер): если включено, каждое утро в указанное время бот шлёт дайджест по каждой теме из <b>/news_topics</b>.\n\nЧтобы ограничить выборку конкретными каналами — /news_channels.\n\nАвто-новости: <b>{status}</b>\nВремя отправки: <b>{time}</b> · {tz}\nОкно по умолчанию: <b>{window} ч</b>",
        "uk": "📰 <b>Новини</b>\n\nКоманда <code>/news тема</code> шукає пости у твоїх підписаних каналах за останні N годин і збирає структурований огляд.\n\n<b>Автоновини</b> (цей перемикач): якщо ввімкнено, щоранку у вказаний час бот надсилає дайджест по кожній темі з <b>/news_topics</b>.\n\nЩоб обмежити вибірку конкретними каналами — /news_channels.\n\nАвтоновини: <b>{status}</b>\nЧас надсилання: <b>{time}</b> · {tz}\nВікно за замовчуванням: <b>{window} год</b>",
        "zh": "📰 <b>新闻</b>\n\n<code>/news 主题</code> 会在你订阅的频道中查找最近 N 小时的帖子并生成结构化综述。\n\n<b>自动新闻</b>（此开关）：开启后，每天早上在指定时间，机器人会针对 <b>/news_topics</b> 中的每个主题发送摘要。\n\n如需限定为特定频道，请用 /news_channels。\n\n自动新闻：<b>{status}</b>\n发送时间：<b>{time}</b> · {tz}\n默认时间窗口：<b>{window} 小时</b>",
    },
    "settings.btn.news_enable": {"en": "Enable auto-news", "ru": "Включить авто-новости", "uk": "Увімкнути автоновини", "zh": "启用自动新闻"},
    "settings.btn.news_topics": {"en": "📋 Topics → /news_topics", "ru": "📋 Темы → /news_topics", "uk": "📋 Теми → /news_topics", "zh": "📋 主题 → /news_topics"},
    "settings.news_topics_hint": {"en": "Open /news_topics from the command menu", "ru": "Открой /news_topics в меню команд", "uk": "Відкрий /news_topics у меню команд", "zh": "请在命令菜单中打开 /news_topics"},

    # ---- LLM ----
    "settings.llm.section": {
        "en": "🤖 <b>LLM provider</b>\n\nWho answers requests and writes drafts and summaries. The light model is for routine work, the heavy one for long chats and harder analysis.\n\nProvider: <b>{provider}</b>\nMode: <b>{weight}</b>\nActive model: <code>{model}</code>\n\n<i>Model names can be changed in .env (see README).</i>",
        "ru": "🤖 <b>LLM-провайдер</b>\n\nКто отвечает на запросы и пишет черновики/саммари. Лёгкая модель — для рутины, тяжёлая — для длинных переписок и сложного анализа.\n\nПровайдер: <b>{provider}</b>\nРежим: <b>{weight}</b>\nАктивная модель: <code>{model}</code>\n\n<i>Имена моделей меняются в .env (см. README).</i>",
        "uk": "🤖 <b>LLM-провайдер</b>\n\nХто відповідає на запити й пише чернетки/підсумки. Легка модель — для рутини, важка — для довгих переписок і складного аналізу.\n\nПровайдер: <b>{provider}</b>\nРежим: <b>{weight}</b>\nАктивна модель: <code>{model}</code>\n\n<i>Назви моделей змінюються в .env (див. README).</i>",
        "zh": "🤖 <b>LLM 提供商</b>\n\n负责回答请求、撰写草稿和摘要。轻型模型用于日常任务，重型模型用于长对话和复杂分析。\n\n提供商：<b>{provider}</b>\n模式：<b>{weight}</b>\n当前模型：<code>{model}</code>\n\n<i>模型名称可在 .env 中修改（见 README）。</i>",
    },
    "settings.btn.heavy": {"en": "Heavy model", "ru": "Тяжёлая модель", "uk": "Важка модель", "zh": "重型模型"},

    # ---- transcription ----
    "settings.transcription.section": {
        "en": "🎤 <b>Voice and audio transcription</b>\n\n<b>local</b> — faster-whisper on your machine (free, private, needs resources).\n<b>api</b> — OpenAI Whisper (~$0.006/min, needs an OpenAI key, the audio goes to OpenAI).\n<b>hybrid</b> — local, falling back to the API on error.\n\nCurrent: <b>{mode}</b>",
        "ru": "🎤 <b>Транскрипция голосовых и аудио</b>\n\n<b>local</b> — faster-whisper на твоей машине (бесплатно, приватно, нужны ресурсы).\n<b>api</b> — OpenAI Whisper (~$0.006/мин, нужен OpenAI key, аудио уходит в OpenAI).\n<b>hybrid</b> — local, fallback в API при ошибке.\n\nТекущий: <b>{mode}</b>",
        "uk": "🎤 <b>Транскрипція голосових і аудіо</b>\n\n<b>local</b> — faster-whisper на твоїй машині (безкоштовно, приватно, потрібні ресурси).\n<b>api</b> — OpenAI Whisper (~$0.006/хв, потрібен OpenAI key, аудіо йде в OpenAI).\n<b>hybrid</b> — local, із фолбеком в API при помилці.\n\nПоточний: <b>{mode}</b>",
        "zh": "🎤 <b>语音和音频转录</b>\n\n<b>local</b> — 在你的机器上运行 faster-whisper（免费、私密，需要资源）。\n<b>api</b> — OpenAI Whisper（约 $0.006/分钟，需要 OpenAI 密钥，音频会发送给 OpenAI）。\n<b>hybrid</b> — 优先 local，出错时回退到 API。\n\n当前：<b>{mode}</b>",
    },

    # ---- time zone ----
    "settings.tz.section": {
        "en": "🌍 <b>Time zone</b>\n\nIt drives:\n• the time of the morning digest and auto-news\n• how deadlines are shown in /todos and reminders\n• timestamps in digests\n\nNow: <b>{tz}</b>\n\nTap a preset below or enter your own IANA zone with the \"Other…\" button.",
        "ru": "🌍 <b>Часовой пояс</b>\n\nОт него отталкиваются:\n• время утреннего дайджеста и авто-новостей\n• отображение дедлайнов в /todos и напоминаниях\n• временные метки в дайджестах\n\nСейчас: <b>{tz}</b>\n\nТапни пресет ниже или введи свой IANA-таймзону кнопкой «Другой…».",
        "uk": "🌍 <b>Часовий пояс</b>\n\nВід нього залежать:\n• час ранкового дайджесту й автоновин\n• відображення дедлайнів у /todos і нагадуваннях\n• часові мітки в дайджестах\n\nЗараз: <b>{tz}</b>\n\nТоркнись пресету нижче або введи власний IANA-часовий пояс кнопкою «Інший…».",
        "zh": "🌍 <b>时区</b>\n\n它决定：\n• 早间摘要和自动新闻的发送时间\n• /todos 和提醒中截止日期的显示\n• 摘要中的时间戳\n\n当前：<b>{tz}</b>\n\n点按下方预设，或用“其他…”按钮输入自己的 IANA 时区。",
    },
    "settings.btn.tz_other": {"en": "✏ Other…", "ru": "✏ Другой…", "uk": "✏ Інший…", "zh": "✏ 其他…"},
    "settings.tz.unknown_alert": {"en": "Unknown time zone", "ru": "Неизвестный TZ", "uk": "Невідомий часовий пояс", "zh": "未知时区"},
    "settings.tz.set_alert": {"en": "Time zone: {tz}", "ru": "TZ: {tz}", "uk": "Часовий пояс: {tz}", "zh": "时区：{tz}"},

    # ---- privacy ----
    "settings.privacy.section": {
        "en": "🛡 <b>Privacy and visibility</b>\n\nWhat the bot <b>looks at and processes</b> by default.\n\n<b>Ignore archive</b> — chats in the Telegram archive are not loaded into /chat, /search, /news or auto-reply. On by default.\n\nIgnore archive: <b>{status}</b>\n\n<i>Changes apply to the next requests. The archive status is refreshed on /sync.</i>",
        "ru": "🛡 <b>Приватность и видимость</b>\n\nЧто бот <b>смотрит и обрабатывает</b> по умолчанию.\n\n<b>Игнорировать архив</b> — чаты в архиве Telegram не подгружаются ни в /chat, ни в /search, ни в /news, ни в авто-ответ. Включено по умолчанию.\n\nИгнорировать архив: <b>{status}</b>\n\n<i>Изменения вступают в силу для следующих запросов. Архивный статус подтягивается при /sync.</i>",
        "uk": "🛡 <b>Приватність і видимість</b>\n\nЩо бот <b>переглядає й обробляє</b> за замовчуванням.\n\n<b>Ігнорувати архів</b> — чати в архіві Telegram не підтягуються ні в /chat, ні в /search, ні в /news, ні в автовідповідь. Увімкнено за замовчуванням.\n\nІгнорувати архів: <b>{status}</b>\n\n<i>Зміни діють для наступних запитів. Статус архіву оновлюється при /sync.</i>",
        "zh": "🛡 <b>隐私与可见性</b>\n\n机器人默认<b>查看和处理</b>哪些内容。\n\n<b>忽略归档</b> — Telegram 归档中的聊天不会被载入 /chat、/search、/news 或自动回复。默认开启。\n\n忽略归档：<b>{status}</b>\n\n<i>更改对之后的请求生效。归档状态会在 /sync 时刷新。</i>",
    },
    "settings.btn.ignore_archive": {"en": "Ignore archive", "ru": "Игнорировать архив", "uk": "Ігнорувати архів", "zh": "忽略归档"},

    # ---- API keys ----
    "settings.keys.section": {
        "en": "🔑 <b>API keys</b>\n\nStored encrypted (Fernet). You can overwrite them at any time.\n\nOpenAI: {openai}\nGemini: {gemini}",
        "ru": "🔑 <b>API-ключи</b>\n\nХранятся зашифрованными (Fernet). Можно перезаписать в любой момент.\n\nOpenAI: {openai}\nGemini: {gemini}",
        "uk": "🔑 <b>API-ключі</b>\n\nЗберігаються зашифрованими (Fernet). Можна перезаписати будь-коли.\n\nOpenAI: {openai}\nGemini: {gemini}",
        "zh": "🔑 <b>API 密钥</b>\n\n以加密形式（Fernet）保存，可随时覆盖。\n\nOpenAI：{openai}\nGemini：{gemini}",
    },

    # ---- text input prompts ----
    "settings.input.openai_key": {
        "en": "Send your OpenAI API key (starts with <code>sk-</code>). I will check and save it. /cancel to abort.",
        "ru": "Пришли OpenAI API key (начинается с <code>sk-</code>). Проверю и сохраню. /cancel — отмена.",
        "uk": "Надішли OpenAI API key (починається з <code>sk-</code>). Перевірю й збережу. /cancel — скасувати.",
        "zh": "请发送 OpenAI API 密钥（以 <code>sk-</code> 开头）。我会验证并保存。/cancel 取消。",
    },
    "settings.input.gemini_key": {
        "en": "Send your Gemini API key from <code>aistudio.google.com</code>. I will check and save it. /cancel to abort.",
        "ru": "Пришли Gemini API key с <code>aistudio.google.com</code>. Проверю и сохраню. /cancel — отмена.",
        "uk": "Надішли Gemini API key з <code>aistudio.google.com</code>. Перевірю й збережу. /cancel — скасувати.",
        "zh": "请发送来自 <code>aistudio.google.com</code> 的 Gemini API 密钥。我会验证并保存。/cancel 取消。",
    },
    "settings.input.digest_time": {
        "en": "Enter the time as <code>HH:MM</code> in your time zone. /cancel to abort.",
        "ru": "Введи время в формате <code>HH:MM</code> в твоём часовом поясе. /cancel — отмена.",
        "uk": "Введи час у форматі <code>HH:MM</code> у твоєму часовому поясі. /cancel — скасувати.",
        "zh": "请按你所在时区输入时间，格式 <code>HH:MM</code>。/cancel 取消。",
    },
    "settings.input.news_time": {
        "en": "Enter the morning auto-news time as <code>HH:MM</code> in your time zone. /cancel to abort.",
        "ru": "Введи время утренних авто-новостей в <code>HH:MM</code> в твоём часовом поясе. /cancel — отмена.",
        "uk": "Введи час ранкових автоновин у <code>HH:MM</code> у твоєму часовому поясі. /cancel — скасувати.",
        "zh": "请按你所在时区输入早间自动新闻的时间，格式 <code>HH:MM</code>。/cancel 取消。",
    },
    "settings.input.auto_reply_text": {
        "en": "Send the new auto-reply text. It is sent while you are offline (template mode and as the fallback for smart mode). /cancel to abort.",
        "ru": "Пришли новый текст автоответа. Будет отправляться, когда ты оффлайн (в режиме «заготовка» и как запасной в умном). /cancel — отмена.",
        "uk": "Надішли новий текст автовідповіді. Надсилатиметься, коли ти офлайн (в режимі «заготовка» і як запасний в розумному). /cancel — скасувати.",
        "zh": "请发送新的自动回复文本。你离线时会发送它（固定文本模式，以及智能模式的备用文本）。/cancel 取消。",
    },
    "settings.input.timezone": {
        "en": "Enter an IANA time zone name, e.g. <code>Europe/London</code> or <code>Asia/Tashkent</code>. /cancel to abort.",
        "ru": "Введи название часового пояса в формате IANA, например <code>Europe/Moscow</code> или <code>Asia/Tashkent</code>. /cancel — отмена.",
        "uk": "Введи назву часового поясу у форматі IANA, наприклад <code>Europe/Kyiv</code> або <code>Asia/Tashkent</code>. /cancel — скасувати.",
        "zh": "请输入 IANA 时区名称，例如 <code>Asia/Shanghai</code> 或 <code>Asia/Tashkent</code>。/cancel 取消。",
    },
    "settings.empty_key": {"en": "Empty key. Try again or /cancel.", "ru": "Пустой ключ. Повтори или /cancel.", "uk": "Порожній ключ. Повтори або /cancel.", "zh": "密钥为空。请重试或 /cancel。"},
    "settings.key_invalid": {"en": "❌ The key does not work. Try again or /cancel.", "ru": "❌ Ключ не работает. Повтори или /cancel.", "uk": "❌ Ключ не працює. Повтори або /cancel.", "zh": "❌ 该密钥无效。请重试或 /cancel。"},
    "settings.key_saved": {"en": "✅ {provider} key saved.", "ru": "✅ {provider} key сохранён.", "uk": "✅ {provider} key збережено.", "zh": "✅ {provider} 密钥已保存。"},
    "settings.bad_time": {"en": "Format HH:MM, e.g. <code>06:30</code>. Try again or /cancel.", "ru": "Формат HH:MM, например <code>06:30</code>. Повтори или /cancel.", "uk": "Формат HH:MM, наприклад <code>06:30</code>. Повтори або /cancel.", "zh": "格式为 HH:MM，例如 <code>06:30</code>。请重试或 /cancel。"},
    "settings.digest_time_saved": {"en": "✅ Digest time: <b>{time}</b> · {tz}.", "ru": "✅ Время дайджеста: <b>{time}</b> · {tz}.", "uk": "✅ Час дайджесту: <b>{time}</b> · {tz}.", "zh": "✅ 摘要时间：<b>{time}</b> · {tz}。"},
    "settings.news_time_saved": {"en": "✅ Auto-news time: <b>{time}</b> · {tz}.", "ru": "✅ Время авто-новостей: <b>{time}</b> · {tz}.", "uk": "✅ Час автоновин: <b>{time}</b> · {tz}.", "zh": "✅ 自动新闻时间：<b>{time}</b> · {tz}。"},
    "settings.empty_text": {"en": "Empty text. Try again or /cancel.", "ru": "Пустой текст. Повтори или /cancel.", "uk": "Порожній текст. Повтори або /cancel.", "zh": "文本为空。请重试或 /cancel。"},
    "settings.text_too_long": {"en": "Too long (max 1000 characters). Try again or /cancel.", "ru": "Слишком длинно (макс. 1000 символов). Повтори или /cancel.", "uk": "Занадто довго (макс. 1000 символів). Повтори або /cancel.", "zh": "太长了（最多 1000 个字符）。请重试或 /cancel。"},
    "settings.auto_reply_text_saved": {"en": "✅ Auto-reply text saved:\n<i>«{text}»</i>", "ru": "✅ Текст автоответа сохранён:\n<i>«{text}»</i>", "uk": "✅ Текст автовідповіді збережено:\n<i>«{text}»</i>", "zh": "✅ 自动回复文本已保存：\n<i>「{text}」</i>"},
    "settings.tz_not_found": {
        "en": "I could not find that time zone. Use the IANA format, e.g. <code>Europe/London</code>. List: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones — the \"TZ identifier\" column. /cancel to abort.",
        "ru": "Не нашёл такой TZ. Используй IANA-формат, например <code>Europe/Moscow</code>. Список: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones — колонка «TZ identifier». /cancel — отмена.",
        "uk": "Не знайшов такого часового поясу. Використовуй формат IANA, наприклад <code>Europe/Kyiv</code>. Список: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones — колонка «TZ identifier». /cancel — скасувати.",
        "zh": "找不到该时区。请使用 IANA 格式，例如 <code>Asia/Shanghai</code>。列表：https://en.wikipedia.org/wiki/List_of_tz_database_time_zones 中的“TZ identifier”列。/cancel 取消。",
    },
    "settings.tz_saved": {"en": "✅ Time zone: <b>{tz}</b>", "ru": "✅ Часовой пояс: <b>{tz}</b>", "uk": "✅ Часовий пояс: <b>{tz}</b>", "zh": "✅ 时区：<b>{tz}</b>"},
}
