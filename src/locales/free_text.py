MESSAGES = {
    # ---- setting value errors ----
    "ft.err.bool": {"en": "expected true/false", "ru": "ожидаю true/false", "uk": "очікую true/false", "zh": "需要 true/false"},
    "ft.err.int": {"en": "expected an integer", "ru": "ожидаю целое число", "uk": "очікую ціле число", "zh": "需要整数"},
    "ft.err.str": {"en": "expected a string", "ru": "ожидаю строку", "uk": "очікую рядок", "zh": "需要字符串"},
    "ft.err.hm": {"en": "expected a time as HH:MM", "ru": "ожидаю время в формате HH:MM", "uk": "очікую час у форматі HH:MM", "zh": "需要 HH:MM 格式的时间"},
    "ft.err.tz": {"en": "no such IANA time zone", "ru": "не нашёл такой IANA timezone", "uk": "не знайшов такого IANA-часового поясу", "zh": "找不到该 IANA 时区"},
    "ft.err.choice": {"en": "allowed values: {options}", "ru": "допустимые значения: {options}", "uk": "допустимі значення: {options}", "zh": "可用的值：{options}"},
    "ft.err.range": {"en": "allowed range: {options}", "ru": "допустимый диапазон: {options}", "uk": "допустимий діапазон: {options}", "zh": "允许范围：{options}"},
    "ft.err.type": {"en": "unknown type", "ru": "неизвестный тип", "uk": "невідомий тип", "zh": "未知类型"},
    "ft.set_unknown_key": {"en": "I cannot change “{key}”.", "ru": "Не умею менять «{key}».", "uk": "Не вмію змінювати «{key}».", "zh": "我无法修改“{key}”。"},
    "ft.set_bad_value": {
        "en": "I did not understand the value for <b>{key}</b>: {error}.",
        "ru": "Не понял значение для <b>{key}</b>: {error}.",
        "uk": "Не зрозумів значення для <b>{key}</b>: {error}.",
        "zh": "没有理解 <b>{key}</b> 的值：{error}。",
    },
    "ft.set_tz": {"en": "✅ Time zone: <b>{tz}</b>", "ru": "✅ Часовой пояс: <b>{tz}</b>", "uk": "✅ Часовий пояс: <b>{tz}</b>", "zh": "✅ 时区：<b>{tz}</b>"},
    "ft.set_bool": {"en": "✅ <b>{key}</b>: {value}", "ru": "✅ <b>{key}</b>: {value}", "uk": "✅ <b>{key}</b>: {value}", "zh": "✅ <b>{key}</b>：{value}"},
    "ft.set_value": {"en": "✅ <b>{key}</b> = <code>{value}</code>", "ru": "✅ <b>{key}</b> = <code>{value}</code>", "uk": "✅ <b>{key}</b> = <code>{value}</code>", "zh": "✅ <b>{key}</b> = <code>{value}</code>"},
    "ft.set_language": {"en": "✅ Interface language: <b>{language}</b>", "ru": "✅ Язык интерфейса: <b>{language}</b>", "uk": "✅ Мова інтерфейсу: <b>{language}</b>", "zh": "✅ 界面语言：<b>{language}</b>"},

    # ---- intents ----
    "ft.chat_default": {"en": "Happy to help. Could you clarify?", "ru": "Готов помочь. Уточни, пожалуйста.", "uk": "Готовий допомогти. Уточни, будь ласка.", "zh": "乐意帮忙。请再具体说明一下。"},
    "ft.unknown": {
        "en": "I did not understand what to do. I can: write messages to people, summarize chats, extract tasks, catch you up on where you left off, search your messages, build a news digest on a topic, and show your commitments. Try rephrasing or open /help.",
        "ru": "Не понял, что нужно сделать. Я умею: писать сообщения людям, делать саммари переписок, извлекать задачи, ловить «где мы остановились», искать по сообщениям, собирать новостной дайджест по теме, показывать обещания. Попробуй сформулировать иначе или открой /help.",
        "uk": "Не зрозумів, що потрібно зробити. Я вмію: писати повідомлення людям, робити підсумки переписок, виділяти завдання, нагадувати «на чому зупинились», шукати по повідомленнях, збирати новинний дайджест за темою, показувати обіцянки. Спробуй сформулювати інакше або відкрий /help.",
        "zh": "我没明白要做什么。我可以：给别人发消息、总结聊天、提取任务、告诉你“聊到哪了”、搜索消息、按主题生成新闻摘要、显示你的承诺。请换种说法，或打开 /help。",
    },
    "ft.todo_line": {
        "en": "• <b>{who}</b>: {text} (until {deadline})",
        "ru": "• <b>{who}</b>: {text} (до {deadline})",
        "uk": "• <b>{who}</b>: {text} (до {deadline})",
        "zh": "• <b>{who}</b>：{text}（截止 {deadline}）",
    },
    "ft.send_missing": {"en": "I need both a recipient and a text. Please clarify.", "ru": "Не хватает кому/что отправить. Уточни.", "uk": "Бракує кому/що надіслати. Уточни.", "zh": "缺少收件人或内容。请补充。"},
    "ft.searching": {"en": "🔎 Searching: <i>{query}</i>…", "ru": "🔎 Ищу: <i>{query}</i>…", "uk": "🔎 Шукаю: <i>{query}</i>…", "zh": "🔎 正在搜索：<i>{query}</i>…"},
    "ft.finding": {"en": "🔎 Looking through my chats: “<i>{query}</i>”…", "ru": "🔎 Ищу по моим чатам: «<i>{query}</i>»…", "uk": "🔎 Шукаю по моїх чатах: «<i>{query}</i>»…", "zh": "🔎 正在我的聊天中查找：“<i>{query}</i>”…"},
    "ft.no_topic": {"en": "I did not get what topic to search for.", "ru": "Не понял, по какой теме искать.", "uk": "Не зрозумів, за якою темою шукати.", "zh": "没明白要搜索什么主题。"},
    "ft.news_need_topic": {"en": "Please give a topic for the news.", "ru": "Уточни тему для новостей.", "uk": "Уточни тему для новин.", "zh": "请说明新闻的主题。"},
    "ft.news_preparing": {"en": "📰 Preparing a digest: <i>{topic}</i> · window {hours} h…", "ru": "📰 Готовлю дайджест: <i>{topic}</i> · окно {hours}ч…", "uk": "📰 Готую дайджест: <i>{topic}</i> · вікно {hours} год…", "zh": "📰 正在准备摘要：<i>{topic}</i> · 窗口 {hours} 小时…"},
    "ft.no_contact": {"en": "I did not get which contact to work with. Please give a name.", "ru": "Не понял, с каким контактом работать. Уточни имя.", "uk": "Не зрозумів, з яким контактом працювати. Уточни ім'я.", "zh": "没明白要处理哪个联系人。请给出名称。"},
    "ft.which_contact": {"en": "Which one exactly? (action: <b>{action}</b>)", "ru": "С кем именно? (действие: <b>{action}</b>)", "uk": "З ким саме? (дія: <b>{action}</b>)", "zh": "具体是哪位？（操作：<b>{action}</b>）"},
    "ft.unknown_action": {"en": "Unknown action.", "ru": "Неизвестное действие.", "uk": "Невідома дія.", "zh": "未知操作。"},
    "ft.loading_chat": {"en": "⏳ Loading the chat with <b>{name}</b>…", "ru": "⏳ Подгружаю чат с <b>{name}</b>…", "uk": "⏳ Підтягую чат з <b>{name}</b>…", "zh": "⏳ 正在加载与 <b>{name}</b> 的聊天…"},
    "ft.context_failed": {"en": "I could not prepare the context.", "ru": "Не удалось подготовить контекст.", "uk": "Не вдалося підготувати контекст.", "zh": "无法准备上下文。"},

    # ---- find in chats ----
    "ft.find_failed": {"en": "❌ The search failed. Try again or refine the request.", "ru": "❌ Поиск не удался. Попробуй ещё раз или уточни запрос.", "uk": "❌ Пошук не вдався. Спробуй ще раз або уточни запит.", "zh": "❌ 搜索失败。请重试或细化请求。"},
    "ft.find_nothing": {
        "en": "I found nothing for “{query}” — neither in message text nor in contact names. Try describing it more specifically or name the contact.",
        "ru": "Ничего не нашёл по «{query}» — ни по тексту, ни по именам контактов. Попробуй описать чуть конкретнее или назови сам контакт.",
        "uk": "Нічого не знайшов за «{query}» — ні за текстом, ні за іменами контактів. Спробуй описати конкретніше або назви сам контакт.",
        "zh": "没有找到与“{query}”相关的内容——消息文本和联系人名称里都没有。请描述得更具体些，或直接说出联系人。",
    },
    "ft.find_hits": {"en": "{n} matches", "ru": "{n} совп.", "uk": "{n} збігів", "zh": "{n} 处匹配"},
    "ft.find_name": {"en": "name {n}/5", "ru": "имя {n}/5", "uk": "ім'я {n}/5", "zh": "名称 {n}/5"},
    "ft.find_pick": {"en": "I found suitable chats. Pick one and I will prepare {action}:", "ru": "Нашёл подходящие чаты. Выбери — соберу {action}:", "uk": "Знайшов відповідні чати. Обери — підготую {action}:", "zh": "找到了合适的聊天。选择一个，我来准备{action}："},
    "ft.action.catchup": {"en": "“where we left off”", "ru": "«где остановились»", "uk": "«на чому зупинились»", "zh": "“聊到哪了”"},
    "ft.action.summary": {"en": "a summary", "ru": "саммари", "uk": "підсумок", "zh": "摘要"},
    "ft.action.tasks": {"en": "tasks/promises", "ru": "задачи/обещания", "uk": "завдання/обіцянки", "zh": "任务/承诺"},
    "ft.action.draft": {"en": "a reply draft", "ru": "черновик ответа", "uk": "чернетку відповіді", "zh": "回复草稿"},

    # ---- topics ----
    "ft.topic_missing": {"en": "I did not get which topic to add.", "ru": "Не понял какую тему добавить.", "uk": "Не зрозумів яку тему додати.", "zh": "没明白要添加哪个主题。"},
    "ft.topic_remove_which": {"en": "Which topic should I remove?", "ru": "Какую тему удалить?", "uk": "Яку тему видалити?", "zh": "要删除哪个主题？"},
    "ft.topic_remove_none": {"en": "I found no topics matching “{needle}”.", "ru": "Тем по «{needle}» не нашёл.", "uk": "Тем за «{needle}» не знайшов.", "zh": "没有找到匹配“{needle}”的主题。"},
    "ft.topic_removed": {"en": "🗑 Removed: {names}", "ru": "🗑 Удалил: {names}", "uk": "🗑 Видалив: {names}", "zh": "🗑 已删除：{names}"},

    # ---- text processing ----
    "ft.need_key_for_text": {
        "en": "To understand free text I need an LLM key: add one in /settings → 🔑 API keys.",
        "ru": "Чтобы я мог понимать свободный текст — добавь LLM-ключ в /settings → 🔑 API-ключи.",
        "uk": "Щоб я міг розуміти вільний текст — додай LLM-ключ у /settings → 🔑 API-ключі.",
        "zh": "要理解自由文本，我需要 LLM 密钥：请在 /settings → 🔑 API 密钥 中添加。",
    },
    "ft.route_failed": {"en": "I could not parse the request (the LLM got it wrong).", "ru": "Не получилось разобрать запрос (LLM ошибся).", "uk": "Не вдалося розібрати запит (LLM помилився).", "zh": "无法解析请求（LLM 出错了）。"},
    "ft.multi_empty": {"en": "I did not understand what to do.", "ru": "Не понял, что сделать.", "uk": "Не зрозумів, що зробити.", "zh": "没明白要做什么。"},

    # ---- voice ----
    "ft.listening": {"en": "🎙 Listening… (transcribing)", "ru": "🎙 Слушаю… (транскрибирую)", "uk": "🎙 Слухаю… (транскрибую)", "zh": "🎙 正在听…（转录中）"},
    "ft.voice_failed": {"en": "❌ Could not recognize the voice message.", "ru": "❌ Не удалось распознать голосовое.", "uk": "❌ Не вдалося розпізнати голосове.", "zh": "❌ 无法识别这条语音。"},
    "ft.voice_empty": {"en": "I heard no speech in this message.", "ru": "Не услышал текста в этом сообщении.", "uk": "Не почув тексту в цьому повідомленні.", "zh": "这条消息里没有听到语音内容。"},
    "ft.heard": {"en": "🎙 <i>Heard:</i> {text}", "ru": "🎙 <i>Услышал:</i> {text}", "uk": "🎙 <i>Почув:</i> {text}", "zh": "🎙 <i>听到：</i>{text}"},

    # ---- reminders ----
    "ft.rem_missing_text": {"en": "I did not get what to remind about. Please clarify.", "ru": "Не понял, о чём напомнить. Уточни.", "uk": "Не зрозумів, про що нагадати. Уточни.", "zh": "没明白要提醒什么。请补充。"},
    "ft.rem_no_deadline": {"en": "no deadline", "ru": "без срока", "uk": "без терміну", "zh": "无截止时间"},
    "ft.rem_contact": {"en": " (contact: {name})", "ru": " (контакт: {name})", "uk": " (контакт: {name})", "zh": "（联系人：{name}）"},
    "ft.rem_disabled_note": {
        "en": "\n\n⚠ Reminders are off — turn them on in /settings → ⏰.",
        "ru": "\n\n⚠ Напоминания выключены — включи в /settings → ⏰.",
        "uk": "\n\n⚠ Нагадування вимкнено — увімкни в /settings → ⏰.",
        "zh": "\n\n⚠ 提醒已关闭——请在 /settings → ⏰ 中开启。",
    },
    "ft.rem_added": {
        "en": "⏰ Reminder added: <b>{text}</b>\nWhen: {when}{extra}{note}",
        "ru": "⏰ Напоминание добавлено: <b>{text}</b>\nКогда: {when}{extra}{note}",
        "uk": "⏰ Нагадування додано: <b>{text}</b>\nКоли: {when}{extra}{note}",
        "zh": "⏰ 已添加提醒：<b>{text}</b>\n时间：{when}{extra}{note}",
    },
    "ft.rem_which": {"en": "Which reminder should I remove?", "ru": "Какое напоминание убрать?", "uk": "Яке нагадування прибрати?", "zh": "要移除哪条提醒？"},
    "ft.rem_none": {"en": "I found no reminders matching “{needle}”.", "ru": "Не нашёл напоминаний по «{needle}».", "uk": "Не знайшов нагадувань за «{needle}».", "zh": "没有找到匹配“{needle}”的提醒。"},
    "ft.rem_removed": {"en": "🗑 Removed ({n}):\n{names}", "ru": "🗑 Снял ({n}):\n{names}", "uk": "🗑 Зняв ({n}):\n{names}", "zh": "🗑 已移除（{n}）：\n{names}"},
    "ft.rem_chat_which": {"en": "Which contact should I extract promises from?", "ru": "С каким контактом извлечь обещания?", "uk": "З яким контактом виділити обіцянки?", "zh": "要从哪个联系人的聊天中提取承诺？"},
    "ft.rem_contact_missing": {"en": "Contact “{query}” not found.", "ru": "Контакт «{query}» не найден.", "uk": "Контакт «{query}» не знайдено.", "zh": "未找到联系人“{query}”。"},
    "ft.rem_loading": {"en": "⏳ Loading the chat with <b>{name}</b> and extracting promises…", "ru": "⏳ Подгружаю чат с <b>{name}</b> и извлекаю обещания…", "uk": "⏳ Підтягую чат з <b>{name}</b> і виділяю обіцянки…", "zh": "⏳ 正在加载与 <b>{name}</b> 的聊天并提取承诺…"},
    "ft.rem_no_promises": {"en": "I found no clear promises in this chat.", "ru": "Явных обещаний в этом чате не нашёл.", "uk": "Явних обіцянок у цьому чаті не знайшов.", "zh": "这个聊天里没有发现明确的承诺。"},
    "ft.rem_set": {
        "en": "⏰ Set {n} reminders from the chat with {name}:\n\n{lines}",
        "ru": "⏰ Поставил {n} напоминаний из чата с {name}:\n\n{lines}",
        "uk": "⏰ Поставив {n} нагадувань із чату з {name}:\n\n{lines}",
        "zh": "⏰ 已根据与 {name} 的聊天设置 {n} 条提醒：\n\n{lines}",
    },
}
