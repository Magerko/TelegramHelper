MESSAGES = {
    # ---- digest ----
    "digest.no_key": {
        "en": "No LLM key is set, so I cannot build the digest. Open /settings.",
        "ru": "Не задан LLM-ключ — не могу собрать дайджест. Открой /settings.",
        "uk": "LLM-ключ не задано — не можу зібрати дайджест. Відкрий /settings.",
        "zh": "尚未设置 LLM 密钥，无法生成摘要。请打开 /settings。",
    },
    "digest.quiet": {
        "en": "☀ Good morning! It was quiet overnight.",
        "ru": "☀ Доброе утро! За ночь — тишина.",
        "uk": "☀ Доброго ранку! Уночі було тихо.",
        "zh": "☀ 早上好！昨夜很安静。",
    },
    "digest.enabled": {
        "en": "☀ Digest enabled. Time: {time} · {tz}.\nChange it: /digest at HH:MM or /settings → Digest.",
        "ru": "☀ Дайджест включён. Время: {time} · {tz}.\nИзменить: /digest at HH:MM или /settings → Дайджест.",
        "uk": "☀ Дайджест увімкнено. Час: {time} · {tz}.\nЗмінити: /digest at HH:MM або /settings → Дайджест.",
        "zh": "☀ 摘要已开启。时间：{time} · {tz}。\n修改：/digest at HH:MM 或 /settings → 摘要。",
    },
    "digest.disabled": {"en": "Digest disabled.", "ru": "Дайджест выключен.", "uk": "Дайджест вимкнено.", "zh": "摘要已关闭。"},
    "digest.bad_time": {
        "en": "Format: <code>/digest at HH:MM</code> (in your time zone, e.g. <code>06:30</code>)",
        "ru": "Формат: <code>/digest at HH:MM</code> (в твоём TZ, напр. <code>06:30</code>)",
        "uk": "Формат: <code>/digest at HH:MM</code> (у твоєму часовому поясі, напр. <code>06:30</code>)",
        "zh": "格式：<code>/digest at HH:MM</code>（按你所在时区，例如 <code>06:30</code>）",
    },
    "digest.scheduled": {
        "en": "☀ The digest will arrive daily at {time} · {tz}.",
        "ru": "☀ Дайджест будет в {time} ежедневно · {tz}.",
        "uk": "☀ Дайджест надходитиме щодня о {time} · {tz}.",
        "zh": "☀ 摘要将每天 {time} 发送 · {tz}。",
    },
    "digest.usage": {
        "en": "Usage:\n<code>/digest</code> — build now\n<code>/digest on</code> | <code>off</code>\n<code>/digest at HH:MM</code> (in your time zone)",
        "ru": "Использование:\n<code>/digest</code> — собрать сейчас\n<code>/digest on</code> | <code>off</code>\n<code>/digest at HH:MM</code> (в твоём часовом поясе)",
        "uk": "Використання:\n<code>/digest</code> — зібрати зараз\n<code>/digest on</code> | <code>off</code>\n<code>/digest at HH:MM</code> (у твоєму часовому поясі)",
        "zh": "用法：\n<code>/digest</code> — 立即生成\n<code>/digest on</code> | <code>off</code>\n<code>/digest at HH:MM</code>（按你所在时区）",
    },
    # ---- reminders ----
    "reminders.who_me": {"en": "Me", "ru": "Я", "uk": "Я", "zh": "我"},
    "reminders.who_them": {"en": "Them", "ru": "Они", "uk": "Вони", "zh": "对方"},
    "reminders.overdue": {
        "en": "⏰ <b>Overdue</b>\n<b>{who}</b>: {text}\nDeadline was: {deadline}",
        "ru": "⏰ <b>Просрочено</b>\n<b>{who}</b>: {text}\nСрок был: {deadline}",
        "uk": "⏰ <b>Прострочено</b>\n<b>{who}</b>: {text}\nТермін був: {deadline}",
        "zh": "⏰ <b>已逾期</b>\n<b>{who}</b>：{text}\n截止时间：{deadline}",
    },
    "reminders.soon": {
        "en": "⏳ <b>Deadline is close</b>\n<b>{who}</b>: {text}\nBy: {deadline}",
        "ru": "⏳ <b>Скоро дедлайн</b>\n<b>{who}</b>: {text}\nДо: {deadline}",
        "uk": "⏳ <b>Скоро дедлайн</b>\n<b>{who}</b>: {text}\nДо: {deadline}",
        "zh": "⏳ <b>截止日期临近</b>\n<b>{who}</b>：{text}\n截止：{deadline}",
    },
}
