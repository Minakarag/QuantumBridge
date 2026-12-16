from fastapi.testclient import TestClient

from quantumbridge import main


def test_spa_serving_and_api_404(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>QB</html>")
    (dist / "favicon.svg").write_text("<svg/>")
    (tmp_path / "secret.txt").write_text("nope")
    monkeypatch.setattr(main, "FRONTEND_DIST", dist)
    with TestClient(main.create_app("sqlite://")) as c:
        assert c.get("/").text == "<html>QB</html>"
        assert c.get("/some/client/route").text == "<html>QB</html>"
        assert c.get("/favicon.svg").text == "<svg/>"
        assert "nope" not in c.get("/../secret.txt").text
        r = c.get("/api/does-not-exist")
        assert r.status_code == 404 and r.json()["error"]["type"] == "not_found"
        assert c.get("/api/health").json()["status"] == "ok"
