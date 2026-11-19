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
    # ---- encryption key ----
    "key.missing_with_secrets": {
        "en": "STOP: the database already holds encrypted secrets (Telegram session, API keys), but there is no encryption key: neither ENCRYPTION_KEY in .env nor the file {path}. A new key cannot read them, so I will not create one. Put the original key back (the ENCRYPTION_KEY line of the old .env or the old encryption.key file) and start again. If the key is lost for good, move app.db aside, start fresh and sign in again.",
        "ru": "СТОП: в базе уже есть зашифрованные секреты (сессия Telegram, API-ключи), а ключа шифрования нет ни в ENCRYPTION_KEY в .env, ни в файле {path}. Новый ключ их не прочитает, поэтому я его не создаю. Верни исходный ключ (строку ENCRYPTION_KEY из старого .env или старый файл encryption.key) и запусти снова. Если ключ потерян безвозвратно — отложи app.db в сторону, начни с чистой базы и войди заново.",
        "uk": "СТОП: у базі вже є зашифровані секрети (сесія Telegram, API-ключі), а ключа шифрування немає ні в ENCRYPTION_KEY у .env, ні у файлі {path}. Новий ключ їх не прочитає, тож я його не створюю. Поверни початковий ключ (рядок ENCRYPTION_KEY зі старого .env або старий файл encryption.key) і запусти знову. Якщо ключ втрачено остаточно — відклади app.db убік, почни з чистої бази й увійди знову.",
        "zh": "停止：数据库中已有加密的机密数据（Telegram 会话、API 密钥），但既没有 .env 中的 ENCRYPTION_KEY，也没有文件 {path}。新密钥无法读取它们，所以我不会创建新密钥。请恢复原来的密钥（旧 .env 中的 ENCRYPTION_KEY 行或旧的 encryption.key 文件）后重新启动。如果密钥已彻底丢失，请把 app.db 移开，从空数据库重新开始并重新登录。",
    },
    "key.invalid": {
        "en": "{source} is not a valid Fernet key (32 url-safe base64 bytes). Remove it to let the bot generate one, or create a key with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"",
        "ru": "{source} не является корректным ключом Fernet (32 байта в url-safe base64). Удали его, чтобы бот сгенерировал новый, или создай ключ командой: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"",
        "uk": "{source} не є коректним ключем Fernet (32 байти в url-safe base64). Видали його, щоб бот згенерував новий, або створи ключ командою: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"",
        "zh": "{source} 不是有效的 Fernet 密钥（32 字节 url-safe base64）。删除它让机器人自动生成，或用以下命令生成：python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"",
    },
    "key.invalid_with_secrets": {
        "en": "{source} is damaged or is not a valid Fernet key, and the database already holds encrypted secrets. Do NOT delete it: a new key would make them unreadable. Restore the original key from your backup (the ENCRYPTION_KEY line or the encryption.key file). If it is lost for good, move app.db aside and start fresh.",
        "ru": "{source} повреждён или не является ключом Fernet, а в базе уже есть зашифрованные секреты. НЕ удаляй его: новый ключ сделает их нечитаемыми. Верни исходный ключ из резервной копии (строка ENCRYPTION_KEY или файл encryption.key). Если он потерян безвозвратно — отложи app.db и начни с чистой базы.",
        "uk": "{source} пошкоджено або це не ключ Fernet, а в базі вже є зашифровані секрети. НЕ видаляй його: новий ключ зробить їх нечитабельними. Поверни початковий ключ із резервної копії (рядок ENCRYPTION_KEY або файл encryption.key). Якщо його втрачено остаточно — відклади app.db і почни з чистої бази.",
        "zh": "{source} 已损坏或不是有效的 Fernet 密钥，而数据库中已有加密的机密数据。请不要删除它：新密钥会使这些数据无法读取。请从备份中恢复原密钥（ENCRYPTION_KEY 行或 encryption.key 文件）。如果已彻底丢失，请把 app.db 移开并从头开始。",
    },
    "key.cannot_decrypt": {
        "en": "❌ Saved secrets cannot be decrypted with the current encryption key (wrong or replaced key). Restore the original ENCRYPTION_KEY / data/encryption.key and restart the bot. Until then the userbot stays disconnected.",
        "ru": "❌ Сохранённые секреты не расшифровываются текущим ключом шифрования (ключ неверный или заменён). Верни исходный ENCRYPTION_KEY / data/encryption.key и перезапусти бота. До тех пор userbot остаётся отключённым.",
        "uk": "❌ Збережені секрети не розшифровуються поточним ключем шифрування (ключ неправильний або замінений). Поверни початковий ENCRYPTION_KEY / data/encryption.key і перезапусти бота. До того userbot лишається відключеним.",
        "zh": "❌ 当前加密密钥无法解密已保存的机密数据（密钥错误或被替换）。请恢复原来的 ENCRYPTION_KEY / data/encryption.key 并重启机器人。在此之前 userbot 将保持断开。",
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
