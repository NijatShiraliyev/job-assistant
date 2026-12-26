import re
import unicodedata
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

Result = Literal["match", "uncertain", "rejected"]

GENDER_TAG = re.compile(r"\(\s*[mwfdxi](\s*[/|*]\s*[mwfdxi]){1,3}\s*\)", re.IGNORECASE)


def normalize(text: str) -> str:
    text = GENDER_TAG.sub(" ", unicodedata.normalize("NFKC", text))
    return " ".join(re.findall(r"\w+", text.casefold()))


class Job(BaseModel):
    id: str
    source: str
    company: str
    title: str
    location: str = ""
    employment_type: str = ""
    description: str = ""
    url: str = ""
    published_at: str | None = None
    language: str | None = None

    @property
    def uid(self) -> tuple[str, str, str]:
        return self.source, self.company, self.id

    @property
    def key(self) -> tuple[str, str, str]:
        return self.company, normalize(self.title), normalize(self.location)


class StoredJob(Job):
    result: Result
    reason: str
    first_seen: datetime
    last_seen: date
    notified: bool = False
