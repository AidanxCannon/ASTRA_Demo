from core.tools import ToolResult
from core.tools.web import WebTool


class StubHTTP:
    def __init__(self, text: str):
        self._text = text

    def run(self, _payload):
        return ToolResult(ok=True, data={"text": self._text, "status": 200})


def test_web_tool_search_parses_results():
    html = '<a class="result__a" href="https://example.com">Example</a>'
    tool = WebTool(http_tool=StubHTTP(html))
    result = tool.run({"action": "search", "query": "example", "limit": 1})
    assert result.ok
    assert result.data["results"][0]["url"] == "https://example.com"


def test_web_tool_extracts_text():
    tool = WebTool(http_tool=StubHTTP(""))
    result = tool.run({"action": "extract", "html": "<p>Hello <b>World</b></p>"})
    assert result.ok
    assert "Hello World" in result.data["content"]
