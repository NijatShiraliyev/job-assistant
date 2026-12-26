import argparse
import logging
import os
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from jobbot.config import Config, ConfigError, load_config
from jobbot.filters import evaluate
from jobbot.http import Http, RobotsDisallowed
from jobbot.models import Job, StoredJob
from jobbot.sources import fetch_jobs
from jobbot.storage import Store, StoreError
from jobbot.telegram import Telegram, TelegramError

log = logging.getLogger("jobbot")

MAX_MESSAGE = 4000


def run(config: Config, store: Store, http: Http, telegram: Telegram | None, now: datetime, dry_run: bool) -> bool:
    """Returns False if all companies or a Telegram message failed."""
    jobs, loaded = _fetch_all(config, http)
    current = store.merge(jobs, lambda job: evaluate(job, config), now)
    if dry_run:
        _print_results(current)
        return loaded
    if not loaded:
        return False

    store.save()
    favorites = {company.name for company in config.companies if company.favorite}
    try:
        return _notify(store, telegram, favorites)
    finally:
        store.save()


def _fetch_all(config: Config, http: Http) -> tuple[list[Job], bool]:
    jobs, loaded = [], False
    for company in config.companies:
        try:
            found = fetch_jobs(company, http)
        except RobotsDisallowed as error:
            log.warning("%s skipped: %s", company.name, error)
        except Exception as error:
            log.error("%s failed: %s: %s", company.name, type(error).__name__, error)
        else:
            log.info("%s: %d jobs", company.name, len(found))
            jobs += found
            loaded = True
    return jobs, loaded


def _notify(store: Store, telegram: Telegram, favorites: set[str]) -> bool:
    pending = [job for job in store.jobs if job.result == "match" and not job.notified]
    if not store.state.summary_sent:
        try:
            telegram.send(_summary(store.jobs, pending, favorites))
        except TelegramError as error:
            log.error("Summary not sent: %s", error)
            return False
        store.state.summary_sent = True
        for job in pending:
            job.notified = True
        return True

    success = True
    for job in pending:
        try:
            telegram.send(_message(job, favorites))
            job.notified = True
        except TelegramError as error:
            log.error("Message for %s job %s not sent: %s", job.company, job.id, error)
            success = False
    return success


def _message(job: StoredJob, favorites: set[str]) -> str:
    star = "⭐ " if job.company in favorites else ""
    return f"{star}{job.title}\n{job.company} · {job.location}\n{job.url}"


def _summary(jobs: list[StoredJob], matches: list[StoredJob], favorites: set[str]) -> str:
    counts = Counter(job.result for job in jobs)
    text = f"First run: {len(jobs)} jobs saved, {counts['match']} match, {counts['uncertain']} uncertain"
    for index, job in enumerate(matches):
        entry = "\n\n" + _message(job, favorites)
        if len(text) + len(entry) > MAX_MESSAGE - 50:
            return f"{text}\n\n… and {len(matches) - index} more in jobs.json"
        text += entry
    return text


def _print_results(jobs: list[StoredJob]) -> None:
    for result in ("match", "uncertain"):
        selected = [job for job in jobs if job.result == result]
        print(f"\n{result.upper()} ({len(selected)})")
        for job in selected:
            print(f"- {job.title} | {job.company} | {job.location or '-'}\n  {job.reason}\n  {job.url}")
    print(f"\nREJECTED ({sum(job.result == 'rejected' for job in jobs)})")


def _print_chats(telegram: Telegram) -> None:
    chats = telegram.chats()
    for chat_id, name in chats.items():
        print(f"{chat_id}  {name}")
    if not chats:
        print("No chat found. Send any message to your bot in Telegram, then run this command again.")


def _secret(name: str) -> str:
    if value := os.environ.get(name):
        return value
    raise ConfigError(f"Environment variable {name} is not set")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jobbot")
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="read feeds, filter jobs and send matches")
    run_parser.add_argument("--dry-run", action="store_true", help="print results, send and save nothing")
    chat_parser = commands.add_parser("chat-id", help="show your Telegram chat ID")
    for command in (run_parser, chat_parser):
        command.add_argument("data", type=Path, help="path to the data folder")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    # Windows consoles may not support every character
    sys.stdout.reconfigure(errors="replace")
    load_dotenv(args.data / ".env")
    try:
        if args.command == "chat-id":
            _print_chats(Telegram(_secret("TELEGRAM_BOT_TOKEN")))
            return 0
        config = load_config(args.data / "config.yaml")
        telegram = None
        if not args.dry_run:
            telegram = Telegram(_secret("TELEGRAM_BOT_TOKEN"), _secret("TELEGRAM_CHAT_ID"))
        store = Store(args.data / "jobs.json")
        return 0 if run(config, store, Http(), telegram, datetime.now(UTC), args.dry_run) else 1
    except (ConfigError, StoreError, TelegramError) as error:
        log.error("%s", error)
        return 2


if __name__ == "__main__":
    sys.exit(main())
