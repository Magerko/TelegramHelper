MESSAGES = {
    "auto_reply.notify": {
        "en": "🤖 <b>Auto-reply</b> to <b>{name}</b>\n\n<i>Them:</i> {incoming}\n<i>Me:</i> {reply}{note}",
        "ru": "🤖 <b>Авто-ответ</b> для <b>{name}</b>\n\n<i>Им:</i> {incoming}\n<i>Я:</i> {reply}{note}",
        "uk": "🤖 <b>Автовідповідь</b> для <b>{name}</b>\n\n<i>Їм:</i> {incoming}\n<i>Я:</i> {reply}{note}",
        "zh": "🤖 给 <b>{name}</b> 的<b>自动回复</b>\n\n<i>对方：</i>{incoming}\n<i>我：</i>{reply}{note}",
    },
    "auto_reply.default_text": {
        "en": "I am away from my phone right now and will reply as soon as I can.",
        "ru": "Сейчас не у телефона, отвечу как только смогу.",
        "uk": "Зараз не біля телефону, відповім, щойно зможу.",
        "zh": "我现在不在手机旁，有空会尽快回复。",
    },
    "auto_reply.filtered_note": {
        "en": "\n\n<i>The LLM reply was held back by the safety filter; the template was sent instead.</i>",
        "ru": "\n\n<i>Ответ LLM задержан фильтром безопасности; вместо него отправлена заготовка.</i>",
        "uk": "\n\n<i>Відповідь LLM затримано фільтром безпеки; замість неї надіслано заготовку.</i>",
        "zh": "\n\n<i>LLM 的回复被安全过滤器拦下，已改发固定文本。</i>",
    },
    "smart.usage_allow": {
        "en": "Usage: <code>/smart_allow contact name</code> — smart auto-replies will also go to this person.",
        "ru": "Использование: <code>/smart_allow имя контакта</code> — умные авто-ответы будут уходить и этому человеку.",
        "uk": "Використання: <code>/smart_allow ім'я контакту</code> — розумні автовідповіді надходитимуть і цій людині.",
        "zh": "用法：<code>/smart_allow 联系人名称</code> — 智能自动回复也会发给此人。",
    },
    "smart.usage_deny": {
        "en": "Usage: <code>/smart_deny contact name</code>",
        "ru": "Использование: <code>/smart_deny имя контакта</code>",
        "uk": "Використання: <code>/smart_deny ім'я контакту</code>",
        "zh": "用法：<code>/smart_deny 联系人名称</code>",
    },
    "smart.not_found": {
        "en": "Contact not found. Try /sync.",
        "ru": "Контакт не найден. Попробуй /sync.",
        "uk": "Контакт не знайдено. Спробуй /sync.",
        "zh": "未找到联系人。请先试试 /sync。",
    },
    "smart.confirm_allow": {
        "en": "Did you mean <b>{name}</b>? Smart auto-replies will go to the person you pick. Choose:",
        "ru": "Ты имел в виду <b>{name}</b>? Умные авто-ответы будут уходить выбранному человеку. Выбери:",
        "uk": "Ти мав на увазі <b>{name}</b>? Розумні автовідповіді надходитимуть вибраній людині. Обери:",
        "zh": "你指的是 <b>{name}</b> 吗？智能自动回复会发给你选择的人。请选择：",
    },
    "smart.confirm_deny": {
        "en": "Did you mean <b>{name}</b>? Pick the person to remove from the smart auto-reply list:",
        "ru": "Ты имел в виду <b>{name}</b>? Выбери, кого убрать из списка умного авто-ответа:",
        "uk": "Ти мав на увазі <b>{name}</b>? Обери, кого прибрати зі списку розумної автовідповіді:",
        "zh": "你指的是 <b>{name}</b> 吗？请选择要从智能自动回复名单中移除的人：",
    },
    "smart.allowed": {
        "en": "✅ <b>{name}</b> is on the smart auto-reply list.",
        "ru": "✅ <b>{name}</b> добавлен(а) в список умного авто-ответа.",
        "uk": "✅ <b>{name}</b> додано до списку розумної автовідповіді.",
        "zh": "✅ <b>{name}</b> 已加入智能自动回复名单。",
    },
    "smart.denied": {
        "en": "✅ <b>{name}</b> removed from the smart auto-reply list.",
        "ru": "✅ <b>{name}</b> убран(а) из списка умного авто-ответа.",
        "uk": "✅ <b>{name}</b> прибрано зі списку розумної автовідповіді.",
        "zh": "✅ <b>{name}</b> 已从智能自动回复名单中移除。",
    },
}
