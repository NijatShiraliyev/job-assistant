import json
import os
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ValidationError

from jobbot.models import Job, Result, StoredJob

REPOST_AFTER = timedelta(days=60)

Evaluate = Callable[[Job], tuple[Result, str]]


class StoreError(Exception):
    pass


class _State(BaseModel):
    summary_sent: bool = False
    jobs: list[StoredJob] = []


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        try:
            self._saved = path.read_text(encoding="utf-8") if path.exists() else ""
            self.state = _State.model_validate_json(self._saved) if self._saved else _State()
        except (UnicodeDecodeError, ValidationError) as error:
            raise StoreError(f"{path} is damaged, fix or restore it: {error}") from None

    @property
    def jobs(self) -> list[StoredJob]:
        return self.state.jobs

    def merge(self, jobs: list[Job], evaluate: Evaluate, now: datetime) -> list[StoredJob]:
        """Adds or updates the jobs of this run and returns their stored entries."""
        today = now.date()
        by_uid = {stored.uid: stored for stored in self.jobs}
        seen: dict[int, StoredJob] = {}
        new: list[Job] = []

        for job in jobs:
            if stored := by_uid.get(job.uid):
                _update(stored, job, evaluate, now)
                seen[id(stored)] = stored
            else:
                new.append(job)

        by_key = {stored.key: stored for stored in sorted(self.jobs, key=lambda j: j.last_seen)}
        for job in new:
            stored = by_key.get(job.key)
            if stored and id(stored) in seen:
                continue
            if stored and today - stored.last_seen < REPOST_AFTER:
                _update(stored, job, evaluate, now)
            else:
                stored = StoredJob(**job.model_dump(), result="rejected", reason="", first_seen=now, last_seen=today)
                _update(stored, job, evaluate, now)
                self.jobs.append(stored)
                by_key[job.key] = stored
            seen[id(stored)] = stored
        return list(seen.values())

    def save(self) -> bool:
        """Writes the file only if its content changed."""
        content = json.dumps(self.state.model_dump(mode="json"), ensure_ascii=False, indent=1) + "\n"
        if content == self._saved:
            return False
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(content, encoding="utf-8", newline="\n")
        os.replace(temporary, self.path)
        self._saved = content
        return True


def _update(stored: StoredJob, job: Job, evaluate: Evaluate, now: datetime) -> None:
    for name, value in job:
        setattr(stored, name, value)
    stored.result, stored.reason = evaluate(job)
    stored.last_seen = now.date()
    if stored.result == "rejected":
        stored.description = ""
