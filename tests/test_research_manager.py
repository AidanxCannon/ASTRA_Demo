from core.research import ResearchManager
from core.tools import ToolResult, ToolError


class StubWeb:
    def run(self, payload):
        action = payload.get("action")
        if action == "search":
            return ToolResult(
                ok=True,
                data={
                    "results": [
                        {"title": "Alpha", "url": "https://alpha.test/doc", "snippet": "alpha snippet", "provider": "duckduckgo"},
                        {"title": "Beta", "url": "https://beta.test/info", "snippet": "beta snippet", "provider": "duckduckgo"},
                    ]
                },
            )
        if action == "scrape":
            return ToolResult(
                ok=True,
                data={
                    "url": payload["url"],
                    "title": "Doc",
                    "author": "Tester",
                    "published": "2024-01-01",
                    "clean_text": "This is a demo sentence with relevant facts and citations.",
                    "links": [],
                },
            )
        return ToolResult(ok=False, error=ToolError("stub", "unsupported"))


def test_research_manager_generates_sources(tmp_path):
    manager = ResearchManager(web_tool=StubWeb(), data_dir=tmp_path)
    result = manager.run("Explain demo data pipelines", top_sources=2)
    assert result["sources"]
    assert result["notes"]
    md = manager.render_markdown(result)
    assert "Research Brief" in md
