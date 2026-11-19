MESSAGES = {
    "start.welcome": {
        "en": (
            "👋 I'm your AI assistant for Telegram.\n\n"
            "<b>Account</b>\n"
            "/login — connect your Telegram account (SMS/Telegram code or QR, 2FA)\n"
            "/logout — delete the saved session\n"
            "/sync — refresh the contact list from your dialogs\n\n"
            "<b>Settings</b>\n"
            "/settings — auto-reply, language, LLM choice, API keys\n\n"
            "<b>Working with chats</b>\n"
            "/chat &lt;name&gt; — summary, tasks, reply draft, \"where we left off\"\n"
            "/catchup &lt;name&gt; — where we left off + a reply draft\n"
            "/search &lt;text&gt; — search your messages (full-text, plus semantic once indexed)\n"
            "/index &lt;name&gt; — index a chat for semantic search\n"
            "/send &lt;instruction&gt; — \"tell Olya the call is at 8\" (asks for confirmation)\n\n"
            "<b>News</b>\n"
            "/news &lt;topic&gt; [--hours=24] — digest from your subscribed channels\n"
            "/news_channels — choose source channels\n"
            "/news_topics — topics for the morning auto-news\n\n"
            "<b>Memory and extras</b>\n"
            "/todos — open commitments (mine and to me)\n"
            "/digest [now|on|off|at HH:MM] — morning digest\n"
            "/style &lt;name&gt; — rebuild my communication style profile for this contact\n"
            "/smart_allow &lt;name&gt; — allow smart auto-replies for a non-contact\n"
            "/smart_deny &lt;name&gt; — remove from that list\n\n"
            "/help — this help"
        ),
        "ru": (
            "👋 Я твой AI-ассистент для Telegram.\n\n"
            "<b>Аккаунт</b>\n"
            "/login — подключить Telegram-аккаунт (код из SMS/Telegram или QR, 2FA)\n"
            "/logout — удалить сохранённую сессию\n"
            "/sync — обновить список контактов из диалогов\n\n"
            "<b>Настройки</b>\n"
            "/settings — авто-ответ, язык, выбор LLM, API-ключи\n\n"
            "<b>Работа с чатами</b>\n"
            "/chat &lt;имя&gt; — саммари, задачи, черновик ответа, «где остановились»\n"
            "/catchup &lt;имя&gt; — где мы остановились + черновик ответа\n"
            "/search &lt;текст&gt; — поиск по сообщениям (полнотекстовый, плюс семантический после индексации)\n"
            "/index &lt;имя&gt; — проиндексировать чат для семантического поиска\n"
            "/send &lt;инструкция&gt; — «скажи Оле, что созвон в 8» (с подтверждением)\n\n"
            "<b>Новости</b>\n"
            "/news &lt;тема&gt; [--hours=24] — дайджест из подписанных каналов\n"
            "/news_channels — отметить каналы-источники\n"
            "/news_topics — темы для утренних авто-новостей\n\n"
            "<b>Память и фичи</b>\n"
            "/todos — открытые обещания (мои и мне)\n"
            "/digest [now|on|off|at HH:MM] — утренний дайджест\n"
            "/style &lt;имя&gt; — пересчитать профиль моего стиля общения с этим контактом\n"
            "/smart_allow &lt;имя&gt; — разрешить умный авто-ответ не-контакту\n"
            "/smart_deny &lt;имя&gt; — убрать из этого списка\n\n"
            "/help — эта подсказка"
        ),
        "uk": (
            "👋 Я твій AI-асистент для Telegram.\n\n"
            "<b>Акаунт</b>\n"
            "/login — підключити Telegram-акаунт (код із SMS/Telegram або QR, 2FA)\n"
            "/logout — видалити збережену сесію\n"
            "/sync — оновити список контактів з діалогів\n\n"
            "<b>Налаштування</b>\n"
            "/settings — автовідповідь, мова, вибір LLM, API-ключі\n\n"
            "<b>Робота з чатами</b>\n"
            "/chat &lt;ім'я&gt; — підсумок, завдання, чернетка відповіді, «на чому зупинились»\n"
            "/catchup &lt;ім'я&gt; — на чому ми зупинились + чернетка відповіді\n"
            "/search &lt;текст&gt; — пошук по повідомленнях (повнотекстовий, плюс семантичний після індексації)\n"
            "/index &lt;ім'я&gt; — проіндексувати чат для семантичного пошуку\n"
            "/send &lt;інструкція&gt; — «скажи Олі, що дзвінок о 8» (з підтвердженням)\n\n"
            "<b>Новини</b>\n"
            "/news &lt;тема&gt; [--hours=24] — дайджест із підписаних каналів\n"
            "/news_channels — позначити канали-джерела\n"
            "/news_topics — теми для ранкових автоновин\n\n"
            "<b>Пам'ять і додатково</b>\n"
            "/todos — відкриті обіцянки (мої й мені)\n"
            "/digest [now|on|off|at HH:MM] — ранковий дайджест\n"
            "/style &lt;ім'я&gt; — перерахувати профіль мого стилю спілкування з цим контактом\n"
            "/smart_allow &lt;ім'я&gt; — дозволити розумну автовідповідь не-контакту\n"
            "/smart_deny &lt;ім'я&gt; — прибрати з цього списку\n\n"
            "/help — ця підказка"
        ),
        "zh": (
            "👋 我是你的 Telegram AI 助手。\n\n"
            "<b>账号</b>\n"
            "/login — 连接 Telegram 账号（短信/Telegram 验证码或二维码，支持两步验证）\n"
            "/logout — 删除已保存的会话\n"
            "/sync — 从对话中刷新联系人列表\n\n"
            "<b>设置</b>\n"
            "/settings — 自动回复、语言、LLM 选择、API 密钥\n\n"
            "<b>聊天相关</b>\n"
            "/chat &lt;名称&gt; — 摘要、任务、回复草稿、“聊到哪了”\n"
            "/catchup &lt;名称&gt; — 聊到哪了 + 回复草稿\n"
            "/search &lt;文本&gt; — 搜索消息（全文搜索，建立索引后加上语义搜索）\n"
            "/index &lt;名称&gt; — 为语义搜索建立聊天索引\n"
            "/send &lt;指令&gt; — “告诉小奥通话在 8 点”（需要确认）\n\n"
            "<b>新闻</b>\n"
            "/news &lt;主题&gt; [--hours=24] — 来自已订阅频道的摘要\n"
            "/news_channels — 选择来源频道\n"
            "/news_topics — 早间自动新闻的主题\n\n"
            "<b>记忆与其他</b>\n"
            "/todos — 未完成的承诺（我的和对我的）\n"
            "/digest [now|on|off|at HH:MM] — 早间摘要\n"
            "/style &lt;名称&gt; — 重新生成我与该联系人的沟通风格档案\n"
            "/smart_allow &lt;名称&gt; — 允许对非联系人使用智能自动回复\n"
            "/smart_deny &lt;名称&gt; — 从该名单中移除\n\n"
            "/help — 本帮助"
        ),
    },
    "cmd.start": {"en": "Start and help", "ru": "Старт и справка", "uk": "Старт і довідка", "zh": "开始与帮助"},
    "cmd.help": {"en": "Show help", "ru": "Справка", "uk": "Довідка", "zh": "显示帮助"},
    "cmd.login": {"en": "Connect your Telegram account", "ru": "Подключить Telegram-аккаунт", "uk": "Підключити Telegram-акаунт", "zh": "连接 Telegram 账号"},
    "cmd.logout": {"en": "Delete the saved session", "ru": "Удалить сохранённую сессию", "uk": "Видалити збережену сесію", "zh": "删除已保存的会话"},
    "cmd.cancel": {"en": "Cancel the current step", "ru": "Отменить текущий шаг", "uk": "Скасувати поточний крок", "zh": "取消当前步骤"},
    "cmd.sync": {"en": "Refresh contacts", "ru": "Обновить контакты", "uk": "Оновити контакти", "zh": "刷新联系人"},
    "cmd.settings": {"en": "Settings", "ru": "Настройки", "uk": "Налаштування", "zh": "设置"},
    "cmd.chat": {"en": "Summary, tasks, draft for a chat", "ru": "Саммари, задачи, черновик по чату", "uk": "Підсумок, завдання, чернетка по чату", "zh": "聊天摘要、任务、草稿"},
    "cmd.catchup": {"en": "Where we left off in a chat", "ru": "Где мы остановились в чате", "uk": "На чому зупинились у чаті", "zh": "聊到哪了"},
    "cmd.send": {"en": "Send a message (with confirmation)", "ru": "Отправить сообщение (с подтверждением)", "uk": "Надіслати повідомлення (з підтвердженням)", "zh": "发送消息（需确认）"},
    "cmd.search": {"en": "Search your messages", "ru": "Поиск по сообщениям", "uk": "Пошук по повідомленнях", "zh": "搜索消息"},
    "cmd.index": {"en": "Index a chat for semantic search", "ru": "Проиндексировать чат", "uk": "Проіндексувати чат", "zh": "为聊天建立索引"},
    "cmd.todos": {"en": "Open commitments", "ru": "Открытые обещания", "uk": "Відкриті обіцянки", "zh": "未完成的承诺"},
    "cmd.digest": {"en": "Morning digest", "ru": "Утренний дайджест", "uk": "Ранковий дайджест", "zh": "早间摘要"},
    "cmd.style": {"en": "Rebuild style profile for a contact", "ru": "Профиль стиля для контакта", "uk": "Профіль стилю для контакту", "zh": "重建联系人风格档案"},
    "cmd.news": {"en": "News digest on a topic", "ru": "Новостной дайджест по теме", "uk": "Новинний дайджест за темою", "zh": "主题新闻摘要"},
    "cmd.news_channels": {"en": "Choose news source channels", "ru": "Выбрать каналы-источники", "uk": "Обрати канали-джерела", "zh": "选择新闻来源频道"},
    "cmd.news_topics": {"en": "Morning auto-news topics", "ru": "Темы утренних авто-новостей", "uk": "Теми ранкових автоновин", "zh": "早间自动新闻主题"},
    "cmd.smart_allow": {"en": "Allow smart auto-reply for someone", "ru": "Разрешить умный авто-ответ человеку", "uk": "Дозволити розумну автовідповідь людині", "zh": "允许对某人智能自动回复"},
    "cmd.smart_deny": {"en": "Remove someone from the smart auto-reply list", "ru": "Убрать человека из списка умного авто-ответа", "uk": "Прибрати людину зі списку розумної автовідповіді", "zh": "将某人移出智能自动回复名单"},
}
