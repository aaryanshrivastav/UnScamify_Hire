from pathlib import Path

from app.main import FRONTEND_DIR, app, frontend_app


def test_frontend_app_route_points_to_html():
    route_paths = {route.path for route in app.routes}
    html_path = frontend_app()

    assert "/app" in route_paths
    assert html_path == FRONTEND_DIR / "index.html"
    assert html_path.exists()
    assert "Job fraud review" in html_path.read_text(encoding="utf-8")


def test_frontend_static_assets_are_available():
    route_paths = {getattr(route, "path", "") for route in app.routes}
    js_path = Path(FRONTEND_DIR / "app.js")
    css_path = Path(FRONTEND_DIR / "styles.css")

    assert "/frontend" in route_paths
    assert js_path.exists()
    assert "POST" in js_path.read_text(encoding="utf-8")
    assert css_path.exists()
    assert ".workspace" in css_path.read_text(encoding="utf-8")
