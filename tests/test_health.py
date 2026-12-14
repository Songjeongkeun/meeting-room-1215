from fastapi.testclient import TestClient

from app.main import create_app


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_version_returns_git_sha(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc123")
    res = client.get("/version")
    assert res.status_code == 200
    assert res.json() == {"sha": "abc123"}


def test_root_serves_index_html_and_assets(db_path, tmp_path):
    static = tmp_path / "dist"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<html><body>hello-root</body></html>", encoding="utf-8")
    (static / "assets" / "app.js").write_text("console.log('x')", encoding="utf-8")
    app = create_app(db_path=db_path, static_dir=str(static))
    with TestClient(app) as c:
        root = c.get("/")
        assert root.status_code == 200
        assert "hello-root" in root.text
        js = c.get("/assets/app.js")
        assert js.status_code == 200
        assert "console.log" in js.text
