MESSAGES = {
    # ---- core news digest ----
    "news.no_key": {
        "en": "No LLM key is set. Add one in /settings → API keys.",
        "ru": "Не задан LLM-ключ. Настрой в /settings → LLM.",
        "uk": "LLM-ключ не задано. Налаштуй у /settings → LLM.",
        "zh": "尚未设置 LLM 密钥。请在 /settings → LLM 中设置。",
    },
    "news.no_channels": {
        "en": "I found no channels. Run /sync first, then mark the ones you need with /news_channels.",
        "ru": "Не нашёл каналов. Сначала /sync, потом помечь нужные через /news_channels.",
        "uk": "Не знайшов каналів. Спершу /sync, потім познач потрібні через /news_channels.",
        "zh": "没有找到频道。请先 /sync，然后用 /news_channels 标记需要的频道。",
    },
    "news.no_posts": {
        "en": "I found no posts in your channels for the last {hours} h.",
        "ru": "За последние {hours}ч в твоих каналах постов не нашёл.",
        "uk": "За останні {hours} год у твоїх каналах постів не знайшов.",
        "zh": "最近 {hours} 小时内你的频道里没有找到帖子。",
    },
    "news.auto_start": {
        "en": "📰 <b>Auto-news</b> · {n} topic(s)…",
        "ru": "📰 <b>Авто-новости</b> · {n} тем(ы)…",
        "uk": "📰 <b>Автоновини</b> · тем: {n}…",
        "zh": "📰 <b>自动新闻</b> · {n} 个主题…",
    },
    # ---- /news ----
    "news.usage": {
        "en": "Usage: <code>/news topic [--hours=24]</code>\nFor example: <code>/news AI and regulation --hours=48</code>",
        "ru": "Использование: <code>/news тема [--hours=24]</code>\nНапример: <code>/news AI и регулирование --hours=48</code>",
        "uk": "Використання: <code>/news тема [--hours=24]</code>\nНаприклад: <code>/news AI і регулювання --hours=48</code>",
        "zh": "用法：<code>/news 主题 [--hours=24]</code>\n例如：<code>/news AI 与监管 --hours=48</code>",
    },
    "news.need_topic": {"en": "Give a topic after the command.", "ru": "Укажи тему после команды.", "uk": "Вкажи тему після команди.", "zh": "请在命令后写上主题。"},
    "news.preparing": {
        "en": "📰 Preparing a digest on «<i>{topic}</i>» for the last {hours} h…",
        "ru": "📰 Готовлю дайджест по «<i>{topic}</i>» за последние {hours}ч…",
        "uk": "📰 Готую дайджест за темою «<i>{topic}</i>» за останні {hours} год…",
        "zh": "📰 正在准备关于「<i>{topic}</i>」的最近 {hours} 小时摘要…",
    },
    "news.channels_empty": {"en": "There are no channels in the database. Run /sync.", "ru": "Каналов в БД нет. Запусти /sync.", "uk": "Каналів у БД немає. Запусти /sync.", "zh": "数据库中没有频道。请运行 /sync。"},
    "news.channels_header": {
        "en": "📰 <b>Channels for /news</b>\n\nTotal channels: {total}\nMarked as sources: <b>{marked}</b>\n\nTap a channel to toggle it. If none is marked, /news uses all of them.",
        "ru": "📰 <b>Каналы для /news</b>\n\nВсего каналов: {total}\nПомечено как источники: <b>{marked}</b>\n\nТапни по каналу, чтобы переключить статус. Если ни один не помечен — /news берёт все.",
        "uk": "📰 <b>Канали для /news</b>\n\nУсього каналів: {total}\nПозначено як джерела: <b>{marked}</b>\n\nТоркнись каналу, щоб перемкнути статус. Якщо жоден не позначено — /news бере всі.",
        "zh": "📰 <b>/news 的频道</b>\n\n频道总数：{total}\n已标记为来源：<b>{marked}</b>\n\n点按频道切换状态。若一个都没标记，/news 会使用全部频道。",
    },
    "news.channels_list": {"en": "List ({first}–{last}):", "ru": "Список ({first}–{last}):", "uk": "Список ({first}–{last}):", "zh": "列表（{first}–{last}）："},
    "news.channel_missing": {"en": "Channel not found", "ru": "Канал не найден", "uk": "Канал не знайдено", "zh": "未找到频道"},
    "news.on": {"en": "Enabled", "ru": "Включено", "uk": "Увімкнено", "zh": "已开启"},
    "news.off": {"en": "Disabled", "ru": "Выключено", "uk": "Вимкнено", "zh": "已关闭"},
    # ---- /news_topics ----
    "topics.title": {
        "en": "📰 <b>Auto-news topics</b>\n\nAuto-news: <b>{status}</b> · daily at <b>{time}</b> · {tz}\n\n{body}\n\n<i>Tap a topic to switch it on/off. Enabling auto-news and the time are in /settings → News.</i>",
        "ru": "📰 <b>Темы для авто-новостей</b>\n\nАвто-новости: <b>{status}</b> · ежедневно в <b>{time}</b> · {tz}\n\n{body}\n\n<i>Тапни тему, чтобы вкл/выкл. Включить авто-новости и время — в /settings → Новости.</i>",
        "uk": "📰 <b>Теми для автоновин</b>\n\nАвтоновини: <b>{status}</b> · щодня о <b>{time}</b> · {tz}\n\n{body}\n\n<i>Торкнись теми, щоб увімк/вимк. Увімкнути автоновини й час — у /settings → Новини.</i>",
        "zh": "📰 <b>自动新闻主题</b>\n\n自动新闻：<b>{status}</b> · 每天 <b>{time}</b> · {tz}\n\n{body}\n\n<i>点按主题可开关。启用自动新闻和设置时间请到 /settings → 新闻。</i>",
    },
    "topics.empty": {"en": "<i>No topics yet. Tap “➕ Add topic”.</i>", "ru": "<i>Тем пока нет. Нажми «➕ Добавить тему».</i>", "uk": "<i>Тем поки немає. Натисни «➕ Додати тему».</i>", "zh": "<i>还没有主题。点“➕ 添加主题”。</i>"},
    "topics.line": {"en": "{mark} <b>{topic}</b> · window {hours} h", "ru": "{mark} <b>{topic}</b> · окно {hours}ч", "uk": "{mark} <b>{topic}</b> · вікно {hours} год", "zh": "{mark} <b>{topic}</b> · 窗口 {hours} 小时"},
    "topics.btn.add": {"en": "➕ Add topic", "ru": "➕ Добавить тему", "uk": "➕ Додати тему", "zh": "➕ 添加主题"},
    "topics.ask": {
        "en": "Enter a topic in one phrase (you may add the window: “AI and regulation 48”).\nA number at the end is the window in hours (24 by default).\n/cancel to abort.",
        "ru": "Введи тему одной фразой (можно с указанием окна — «AI и регулирование 48»).\nЕсли число в конце есть — это окно в часах (по умолчанию 24).\n/cancel — отмена.",
        "uk": "Введи тему одним реченням (можна з вікном — «AI і регулювання 48»).\nЧисло в кінці — це вікно в годинах (за замовчуванням 24).\n/cancel — скасувати.",
        "zh": "请用一句话输入主题（可附带时间窗口，如“AI 与监管 48”）。\n末尾的数字表示窗口小时数（默认 24）。\n/cancel 取消。",
    },
    "topics.empty_input": {"en": "Empty topic. Try again or /cancel.", "ru": "Пустая тема. Повтори или /cancel.", "uk": "Порожня тема. Повтори або /cancel.", "zh": "主题为空。请重试或 /cancel。"},
    "topics.bad_input": {"en": "That does not look like a topic. Try again or /cancel.", "ru": "Не похоже на тему. Повтори или /cancel.", "uk": "Не схоже на тему. Повтори або /cancel.", "zh": "这不像主题。请重试或 /cancel。"},
    "topics.added": {"en": "✅ Added: <b>{topic}</b> (window {hours} h)", "ru": "✅ Добавил: <b>{topic}</b> (окно {hours}ч)", "uk": "✅ Додано: <b>{topic}</b> (вікно {hours} год)", "zh": "✅ 已添加：<b>{topic}</b>（窗口 {hours} 小时）"},
    "topics.not_found": {"en": "Topic not found", "ru": "Тема не найдена", "uk": "Тему не знайдено", "zh": "未找到主题"},
    "topics.not_found_short": {"en": "Not found", "ru": "Не найдена", "uk": "Не знайдено", "zh": "未找到"},
    "topics.deleted": {"en": "Deleted", "ru": "Удалена", "uk": "Видалено", "zh": "已删除"},
}
