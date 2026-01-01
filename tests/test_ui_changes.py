from core.ui_changes.planner import UIChangePlanner
from core.ui_changes.diff import DiffEngine


def test_ui_planner_generates_palette():
    planner = UIChangePlanner()
    plan = planner.propose("Restyle UI to neon glass theme")
    assert "palette" in plan.__dict__
    assert plan.palette["accent"].startswith("#")


def test_diff_engine_renders_qss(tmp_path, monkeypatch):
    engine = DiffEngine(themes_dir=tmp_path)
    plan = {
        "theme_name": "spec-test",
        "palette": {"primary": "#111", "secondary": "#222", "accent": "#ff00ff", "background": "#000"},
        "spacing": {"padding": 12, "gap": 10, "radius": 16},
        "typography": {"font_family": "Inter", "weight": "500"},
    }
    qss_path = engine.write_theme(plan)
    assert qss_path.exists()
    diff = engine.diff(plan)
    assert "spec-test" in diff or diff == ""
