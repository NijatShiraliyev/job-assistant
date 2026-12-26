import pytest
import requests

from jobbot.http import FetchError, Http, RobotsDisallowed


def make_http(monkeypatch, robots_status: int, robots: str = "") -> Http:
    def get(self, url, **kwargs):
        response = requests.Response()
        is_robots = url.endswith("/robots.txt")
        response.status_code = robots_status if is_robots else 200
        response._content = robots.encode() if is_robots else b"feed"
        return response

    monkeypatch.setattr(requests.Session, "get", get)
    return Http()


def test_skips_url_disallowed_by_robots(monkeypatch):
    http = make_http(monkeypatch, 200, "User-agent: *\nDisallow: /xml\n")
    with pytest.raises(RobotsDisallowed, match="robots.txt"):
        http.get("https://example.com/xml?language=en")
    assert http.get("https://example.com/other") == b"feed"


def test_missing_robots_allows_access(monkeypatch):
    assert make_http(monkeypatch, 404).get("https://example.com/xml") == b"feed"


def test_unavailable_robots_blocks_access(monkeypatch):
    with pytest.raises(FetchError, match="robots.txt"):
        make_http(monkeypatch, 503).get("https://example.com/xml")
