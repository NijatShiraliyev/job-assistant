import socket
from pathlib import Path

import pytest

from jobbot.config import Config, load_config
from jobbot.http import FetchError
from jobbot.models import Job

FIXTURES = Path(__file__).parent / "fixtures"
GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true"
PERSONIO_URL = "https://beispiel.jobs.personio.de/xml?language="


class FakeHttp:
    def __init__(self, pages: dict[str, bytes]) -> None:
        self.pages = pages

    def get(self, url: str) -> bytes:
        if url not in self.pages:
            raise FetchError(f"HTTP 500 for {url}")
        return self.pages[url]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("tests must not use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def config() -> Config:
    return load_config(FIXTURES / "config.yaml")


@pytest.fixture
def pages() -> dict[str, bytes]:
    return {
        GREENHOUSE_URL: (FIXTURES / "greenhouse.json").read_bytes(),
        PERSONIO_URL + "en": (FIXTURES / "personio_en.xml").read_bytes(),
        PERSONIO_URL + "de": (FIXTURES / "personio_de.xml").read_bytes(),
    }


@pytest.fixture
def make_job():
    def make(**fields) -> Job:
        defaults = dict(
            id="1", source="greenhouse", company="Acme", title="Working Student Data", location="Munich",
            description="Some text", url="https://example.com/1", language="en",
        )
        return Job(**defaults | fields)

    return make
