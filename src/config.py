from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


# Network calls to providers must never hang a handler forever.
LLM_TIMEOUT_SECONDS = 90
WHISPER_API_TIMEOUT_SECONDS = 180
LOCAL_TRANSCRIBE_TIMEOUT_SECONDS = 600


class LLMDefaults:
    # Defaults only; every one can be overridden from .env (see Settings below).
    # Checked against the provider docs in 2026-11:
    #   OpenAI: gpt-5-mini is scheduled to shut down on 2026-12-11, replacement gpt-6.1-terra
    #           https://developers.openai.com/api/docs/deprecations
    #   Gemini: text-embedding-004 was shut down on 2026-01-14 (https://aistudio.google.com/docs/deprecations);
    #           the documented replacement is gemini-embedding-2 (multimodal, needs task prefixes in the text);
    #           gemini-embedding-001 is the text-only model that "remains available" and is used here
    #           (https://aistudio.google.com/docs/embeddings)
    OPENAI_CHAT_LIGHT = "gpt-6.1-terra"
    OPENAI_CHAT_HEAVY = "gpt-5.5"
    OPENAI_EMBED = "text-embedding-3-small"

    GEMINI_CHAT_LIGHT = "gemini-3.6-flash"
    GEMINI_CHAT_HEAVY = "gemini-3.1-pro-preview"
    GEMINI_EMBED = "gemini-embedding-001"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str = Field(..., description="Токен control-бота из @BotFather")
    owner_telegram_id: int = Field(..., description="Telegram user_id единственного владельца")
    encryption_key: str = Field("", description="Fernet-ключ (base64); пусто — сгенерируется в data/encryption.key")
    database_url: str = Field("sqlite+aiosqlite:///data/app.db")
    data_path: str = Field("", validation_alias="DATA_DIR")

    openai_chat_light: str = LLMDefaults.OPENAI_CHAT_LIGHT
    openai_chat_heavy: str = LLMDefaults.OPENAI_CHAT_HEAVY
    openai_embed: str = LLMDefaults.OPENAI_EMBED
    gemini_chat_light: str = LLMDefaults.GEMINI_CHAT_LIGHT
    gemini_chat_heavy: str = LLMDefaults.GEMINI_CHAT_HEAVY
    gemini_embed: str = LLMDefaults.GEMINI_EMBED
    # the API default is 3072; 768 is a documented size and needs a quarter of the memory in Qdrant
    gemini_embed_dim: int = 768

    def chat_model(self, provider: str, heavy: bool) -> str:
        return getattr(self, f"{provider}_chat_{'heavy' if heavy else 'light'}")

    def chat_model_env(self, provider: str, heavy: bool) -> str:
        return f"{provider}_chat_{'heavy' if heavy else 'light'}".upper()

    def embed_model(self, provider: str) -> str:
        return getattr(self, f"{provider}_embed")

    @property
    def data_dir(self) -> Path:
        path = Path(self.data_path) if self.data_path else PROJECT_ROOT / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
