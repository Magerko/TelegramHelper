class ModelUnavailableError(RuntimeError):
    """The provider rejected the configured model name (retired, renamed or not enabled for the key)."""

    def __init__(self, provider: str, model: str, env_var: str) -> None:
        super().__init__(f"{provider} model {model!r} is unavailable")
        self.provider = provider
        self.model = model
        self.env_var = env_var
