from datetime import UTC, datetime

import pytest

from conftest import FIXTURES, GREENHOUSE_URL, FakeHttp
from jobbot.__main__ import MAX_MESSAGE, main, run
from jobbot.storage import Store
from jobbot.telegram import TelegramError

NOW = datetime(2026, 1, 1, 10, tzinfo=UTC)


class FakeTelegram:
    def __init__(self, working: bool = True) -> None:
        self.working, self.messages = working, []

    def send(self, text: str) -> None:
        if not self.working:
            raise TelegramError("down")
        self.messages.append(text)


@pytest.fixture
def bot(tmp_path, config, pages):
    def start(telegram, now=NOW, dry_run=False) -> bool:
        return run(config, Store(tmp_path / "jobs.json"), FakeHttp(pages), telegram, now, dry_run)

    start.saved = lambda: {j.id: j for j in Store(tmp_path / "jobs.json").jobs}
    start.path = tmp_path / "jobs.json"
    return start


def add_job(pages, id: int, title: str = "AI Intern") -> None:
    new = f'{{"id": {id}, "title": "{title}", "location": {{"name": "Munich"}}, "absolute_url": "https://example.com/{id}"}}'
    pages[GREENHOUSE_URL] = pages[GREENHOUSE_URL].replace(b'{"jobs": [', b'{"jobs": [' + new.encode() + b",")


def test_first_run_saves_all_and_sends_one_summary(bot):
    telegram = FakeTelegram()
    assert bot(telegram)
    assert {i: j.result for i, j in bot.saved().items()} == {
        "101": "match", "102": "rejected", "103": "rejected", "201": "match", "202": "rejected"}
    [summary] = telegram.messages
    assert "https://example.com/jobs/101" in summary and "https://beispiel.jobs.personio.de/job/201" in summary
    assert bot.saved()["101"].notified
    assert bot(telegram)
    assert len(telegram.messages) == 1


def test_failed_summary_is_retried_as_summary(bot):
    assert not bot(FakeTelegram(working=False))
    assert not bot.saved()["101"].notified
    telegram = FakeTelegram()
    assert bot(telegram)
    assert len(telegram.messages) == 1


def test_long_summary_fits_into_one_message(bot, pages):
    for i in range(1000, 1100):
        add_job(pages, i, f"AI Intern {i}")
    telegram = FakeTelegram()
    bot(telegram)
    [summary] = telegram.messages
    assert len(summary) <= MAX_MESSAGE
    assert "more" in summary


def test_new_match_is_sent_with_details_and_favorite_mark(bot, pages):
    telegram = FakeTelegram()
    bot(telegram)
    add_job(pages, 105)
    bot(telegram)
    message = telegram.messages[1]
    assert all(part in message for part in ("AI Intern", "Acme", "Munich", "https://example.com/105", "⭐"))


def test_failed_message_is_retried(bot, pages):
    bot(FakeTelegram())
    add_job(pages, 105)
    assert not bot(FakeTelegram(working=False))
    assert not bot.saved()["105"].notified
    telegram = FakeTelegram()
    assert bot(telegram)
    assert len(telegram.messages) == 1 and bot.saved()["105"].notified


def test_one_failing_company_does_not_stop_the_others(bot, pages, caplog):
    pages[GREENHOUSE_URL] = b"not json"
    assert bot(FakeTelegram())
    assert set(bot.saved()) == {"201", "202"}
    assert "Acme" in caplog.text


def test_first_run_is_repeated_if_all_companies_failed(bot, pages):
    backup = dict(pages)
    pages.clear()
    telegram = FakeTelegram()
    assert not bot(telegram)
    assert telegram.messages == []
    pages.update(backup)
    bot(telegram)
    assert len(telegram.messages) == 1


def test_dry_run_prints_results_and_saves_nothing(bot, capsys):
    assert bot(None, dry_run=True)
    output = capsys.readouterr().out
    assert "Working Student - Machine Learning" in output and "role in title" in output
    assert not bot.path.exists()


def test_missing_secrets_are_reported_before_any_work(tmp_path, monkeypatch, caplog):
    (tmp_path / "config.yaml").write_bytes((FIXTURES / "config.yaml").read_bytes())
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "")
    assert main(["run", str(tmp_path)]) == 2
    assert "TELEGRAM_BOT_TOKEN" in caplog.text
