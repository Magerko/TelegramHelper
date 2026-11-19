MESSAGES = {
    "common.cancelled": {"en": "Cancelled.", "ru": "Отменено.", "uk": "Скасовано.", "zh": "已取消。"},
    "common.nothing_to_cancel": {"en": "Nothing to cancel.", "ru": "Нечего отменять.", "uk": "Нічого скасовувати.", "zh": "没有可取消的操作。"},
    "common.on": {"en": "ON", "ru": "ВКЛ", "uk": "УВІМК", "zh": "开"},
    "common.off": {"en": "OFF", "ru": "ВЫКЛ", "uk": "ВИМК", "zh": "关"},
    "common.done": {"en": "Done", "ru": "Готово", "uk": "Готово", "zh": "完成"},
    "common.no_llm_key": {
        "en": "No LLM key is set. Add one in /settings → API keys.",
        "ru": "Не задан LLM-ключ. Добавь его в /settings → API-ключи.",
        "uk": "LLM-ключ не задано. Додай його в /settings → API-ключі.",
        "zh": "尚未设置 LLM 密钥。请在 /settings → API 密钥 中添加。",
    },
    "common.need_login": {
        "en": "Connect your account first with /login.",
        "ru": "Сначала подключи аккаунт через /login.",
        "uk": "Спершу підключи акаунт через /login.",
        "zh": "请先用 /login 连接账号。",
    },
    "error.model_unavailable": {
        "en": "❌ The model <code>{model}</code> ({provider}) is not available: it may have been retired or is not enabled for your key.\nSet a working model name in <code>.env</code> as <code>{env_var}=...</code> and restart the bot. Current model names are listed in the provider's documentation.",
        "ru": "❌ Модель <code>{model}</code> ({provider}) недоступна: возможно, она снята с поддержки или не включена для твоего ключа.\nУкажи рабочее имя модели в <code>.env</code>: <code>{env_var}=...</code> и перезапусти бота. Актуальные имена — в документации провайдера.",
        "uk": "❌ Модель <code>{model}</code> ({provider}) недоступна: можливо, її знято з підтримки або не ввімкнено для твого ключа.\nВкажи робочу назву моделі в <code>.env</code>: <code>{env_var}=...</code> і перезапусти бота. Актуальні назви — в документації провайдера.",
        "zh": "❌ 模型 <code>{model}</code>（{provider}）不可用：可能已下线，或未对你的密钥开放。\n请在 <code>.env</code> 中设置可用的模型名称：<code>{env_var}=...</code>，然后重启机器人。最新的模型名称见提供商文档。",
    },
    "error.generic": {
        "en": "⚠ Something went wrong. Details are in the bot log.",
        "ru": "⚠ Что-то пошло не так. Подробности — в логе бота.",
        "uk": "⚠ Щось пішло не так. Подробиці — в лозі бота.",
        "zh": "⚠ 出了点问题。详情见机器人日志。",
    },
}
