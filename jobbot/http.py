from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

USER_AGENT = "jobbot/0.1"
TIMEOUT = 30


class FetchError(Exception):
    pass


class RobotsDisallowed(FetchError):
    pass


class Http:
    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers["User-Agent"] = USER_AGENT
        self._robots: dict[str, RobotFileParser] = {}

    def get(self, url: str) -> bytes:
        if not self._robots_for(url).can_fetch(USER_AGENT, url):
            raise RobotsDisallowed(f"robots.txt disallows {url}")
        response = self._request(url)
        if response.status_code != 200:
            raise FetchError(f"HTTP {response.status_code} for {url}")
        return response.content

    def _robots_for(self, url: str) -> RobotFileParser:
        host = "{0.scheme}://{0.netloc}".format(urlsplit(url))
        if host not in self._robots:
            response = self._request(f"{host}/robots.txt")
            if response.status_code >= 500:
                raise FetchError(f"robots.txt of {host} is unavailable (HTTP {response.status_code})")
            parser = RobotFileParser()
            # A missing robots.txt means no restrictions
            parser.parse(response.text.splitlines() if response.status_code == 200 else [])
            self._robots[host] = parser
        return self._robots[host]

    def _request(self, url: str) -> requests.Response:
        try:
            return self._session.get(url, timeout=TIMEOUT)
        except requests.RequestException as error:
            raise FetchError(f"{type(error).__name__} for {url}") from error
