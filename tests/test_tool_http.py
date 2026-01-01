import requests

from core.tools.http import HTTPTool


class DummySession:
    def __init__(self):
        self.calls = 0

    def request(self, *_, **__):
        self.calls += 1
        if self.calls == 1:
            raise requests.ConnectionError("boom")

        class Resp:
            status_code = 200
            headers = {"X-Test": "1"}

            @property
            def text(self):
                return "ok"

            def json(self):
                return {"hello": "world"}

        return Resp()


def test_http_tool_retries():
    tool = HTTPTool(session=DummySession(), max_attempts=2, backoff_factor=0)
    result = tool.run({"method": "GET", "url": "https://example.com"})
    assert result.ok
    assert result.data["status"] == 200
    assert len(result.logs) >= 1
