import time

import requests

API_URL = "https://api.telegram.org/bot{token}/{method}"
TIMEOUT = 30
MAX_WAIT = 60


class TelegramError(Exception):
    pass


class Telegram:
    def __init__(self, token: str, chat_id: str = "") -> None:
        self._token = token
        self._chat_id = chat_id

    def send(self, text: str) -> None:
        self._call("sendMessage", chat_id=self._chat_id, text=text, link_preview_options={"is_disabled": True})

    def chats(self) -> dict[int, str]:
        """Returns the chats that recently wrote to the bot."""
        chats = [u["message"]["chat"] for u in self._call("getUpdates") if "message" in u]
        return {c["id"]: c.get("title") or c.get("first_name") or c.get("username") or "" for c in chats}

    def _call(self, method: str, retry: bool = True, **payload):
        try:
            response = requests.post(API_URL.format(token=self._token, method=method), json=payload, timeout=TIMEOUT)
            body = response.json()
        except (requests.RequestException, ValueError) as error:
            # The original error text contains the token
            raise TelegramError(f"{method} failed: {type(error).__name__}") from None
        if response.status_code == 429 and retry:
            time.sleep(min(body.get("parameters", {}).get("retry_after", 1), MAX_WAIT))
            return self._call(method, retry=False, **payload)
        if not body.get("ok"):
            raise TelegramError(f"{method} failed: {body.get('description')}")
        return body["result"]
