import pytest
import requests

from jobbot.telegram import Telegram, TelegramError


def respond(monkeypatch, *replies):
    queue, sent = list(replies), []

    def post(url, json=None, **kwargs):
        sent.append(json)
        reply = queue.pop(0)
        if isinstance(reply, Exception):
            raise reply
        response = requests.Response()
        response.status_code, body = reply
        response._content = body.encode()
        return response

    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    return sent


def test_sends_to_the_configured_chat(monkeypatch):
    sent = respond(monkeypatch, (200, '{"ok": true, "result": {}}'))
    Telegram("SECRET", "42").send("hello")
    assert (sent[0]["chat_id"], sent[0]["text"]) == ("42", "hello")


@pytest.mark.parametrize("reply", [
    requests.ConnectionError("failed: https://api.telegram.org/botSECRET/sendMessage"),
    (401, '{"ok": false, "description": "Unauthorized"}'),
    (502, "<html>bad gateway</html>"),
])
def test_failure_raises_without_leaking_the_token(monkeypatch, reply):
    respond(monkeypatch, reply)
    with pytest.raises(TelegramError) as error:
        Telegram("SECRET", "42").send("hello")
    assert "SECRET" not in str(error.value)
    assert error.value.__context__ is None or error.value.__suppress_context__


def test_retries_once_when_rate_limited(monkeypatch):
    limited = (429, '{"ok": false, "description": "Too Many Requests", "parameters": {"retry_after": 3}}')
    sent = respond(monkeypatch, limited, (200, '{"ok": true, "result": {}}'))
    Telegram("SECRET", "42").send("hello")
    assert len(sent) == 2


def test_lists_chats_once(monkeypatch):
    chat = '{"message": {"chat": {"id": 42, "first_name": "Ada"}}}'
    respond(monkeypatch, (200, f'{{"ok": true, "result": [{chat}, {chat}, {{"poll": {{}}}}]}}'))
    assert Telegram("SECRET").chats() == {42: "Ada"}
