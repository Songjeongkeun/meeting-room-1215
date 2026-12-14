def test_health_returns_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_version_returns_git_sha(client, monkeypatch):
    monkeypatch.setenv("GIT_SHA", "sha-123")
    res = client.get("/version")
    assert res.status_code == 200
    assert res.json() == {"sha": "sha-123"}


def test_root_does_not_404_even_without_build(client):
    # 화면이 빌드되지 않았어도 /는 404가 아니라 안내를 돌려준다.
    assert client.get("/").status_code != 404
