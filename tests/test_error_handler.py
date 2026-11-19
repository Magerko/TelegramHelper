from datetime import datetime

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Chat, Message, Update, User

from src.bot.errors import router as errors_router
from src.bot.middleware import LanguageMiddleware
from src.llm.errors import ModelUnavailableError


async def test_unavailable_model_is_explained_to_the_owner_in_their_language(db, monkeypatch):
    sent: list[str] = []

    async def fake_answer(self, text, **kwargs):
        sent.append(text)

    monkeypatch.setattr(Message, "answer", fake_answer)

    boom = Router()

    @boom.message(Command("boom"))
    async def handler(message: Message, lang: str):
        raise ModelUnavailableError("gemini", "gemini-embedding-001", "GEMINI_EMBED")

    dp = Dispatcher()
    dp.message.outer_middleware(LanguageMiddleware())
    dp.include_router(errors_router)
    dp.include_router(boom)

    owner = User(id=1, is_bot=False, first_name="O", language_code="uk")
    msg = Message(message_id=1, date=datetime.now(), chat=Chat(id=1, type="private"), from_user=owner, text="/boom")
    bot = Bot(token="1:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
    await dp.feed_update(bot, Update(update_id=1, message=msg))
    await bot.session.close()

    assert len(sent) == 1
    assert "GEMINI_EMBED" in sent[0] and "gemini-embedding-001" in sent[0]
    assert "недоступна" in sent[0]  # Ukrainian text, taken from the language_code of the first message
