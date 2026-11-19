from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FILES = ["README.md", "README.ru.md", "README.uk.md", "README.zh.md"]


@pytest.mark.parametrize("name", FILES)
def test_every_readme_has_the_install_update_and_data_flow_essentials(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    for needle in (
        "git clone https://github.com/Magerko/TelegramHelper.git",
        "cd TelegramHelper",
        "cp .env.example .env",
        "app.db-wal",
        "git pull",
        "encryption.key",
        "chown",
        "https://developers.openai.com/api/docs/guides/your-data",
        "https://aistudio.google.com/docs/terms",
        "https://github.com/Magerko/TelegramHelper/issues",
    ):
        assert needle in text, f"{name}: {needle}"


@pytest.mark.parametrize("name", FILES)
def test_language_switcher_links_to_all_four_files(name):
    head = "\n".join((ROOT / name).read_text(encoding="utf-8").splitlines()[:4])
    for other in FILES:
        if other != name:
            assert other in head
