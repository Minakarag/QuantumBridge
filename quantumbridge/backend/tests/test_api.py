"""HTTP-level behaviour of the API."""


def _create(client, name="Demo", template="bank"):
    r = client.post("/api/organizations", json={"name": name, "template": template})
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_catalog(client):
    assert client.get("/api/health").json()["status"] == "ok"
    cat = client.get("/api/catalog").json()
    ids = {a["id"] for a in cat["algorithms"]}
    assert {"RSA", "AES", "ML-KEM-768", "ML-DSA-65", "SLH-DSA-SHA2-128s"} <= ids
    assert "formulas" in cat["methodology"]
    assert {t["id"] for t in client.get("/api/templates").json()} >= {"bank", "hospital"}


def test_organization_crud(client):
    org = _create(client)
    assert org["asset_count"] == 10
    assert client.get("/api/organizations").json()[0]["name"] == "Demo"
    r = client.patch(f"/api/organizations/{org['id']}", json={"name": "Renamed"})
    assert r.status_code == 200 and r.json()["name"] == "Renamed"
    assert client.delete(f"/api/organizations/{org['id']}").status_code == 204
    r = client.get(f"/api/organizations/{org['id']}")
    assert r.status_code == 404
    assert r.json()["error"]["type"] == "not_found"


def test_validation_errors(client):
    assert client.post("/api/organizations", json={"name": ""}).status_code == 422
    assert client.post("/api/organizations", json={"name": "x", "template": "casino"}).status_code == 422
    assert client.post("/api/organizations", json={"name": "x", "bogus": 1}).status_code == 422
    _create(client, "Dup")
    r = client.post("/api/organizations", json={"name": "Dup"})
    assert r.status_code == 409 and r.json()["error"]["type"] == "conflict"


def test_asset_and_usage_lifecycle(client):
    org = _create(client, "Blank", "empty")
    r = client.post(f"/api/organizations/{org['id']}/assets", json={
        "name": "Ledger", "asset_type": "database", "data_sensitivity": "restricted",
        "business_criticality": "critical",
        "usages": [{"purpose": "key_establishment", "algorithm": "RSA", "key_size": 2048}],
    })
    assert r.status_code == 201, r.text
    asset = r.json()
    assert asset["usages"][0]["classification"] == "quantum_vulnerable"

    bad = client.post(f"/api/assets/{asset['id']}/usages",
                      json={"purpose": "digital_signature", "algorithm": "ML-KEM-768"})
    assert bad.status_code == 422 and "cannot be used" in bad.json()["error"]["message"]

    u = client.post(f"/api/assets/{asset['id']}/usages",
                    json={"purpose": "symmetric_encryption", "algorithm": "AES", "key_size": 128}).json()
    assert u["classification"] == "reduced_margin"
    u = client.patch(f"/api/usages/{u['id']}", json={"key_size": 256}).json()
    assert u["classification"] == "quantum_resistant"

    targets = client.get(f"/api/usages/{asset['usages'][0]['id']}/targets").json()
    assert targets["recommended"][0]["algorithm"] == "ML-KEM-768"

    r = client.patch(f"/api/assets/{asset['id']}", json={"business_criticality": "low"})
    assert r.json()["business_criticality"] == "low"
    assert client.delete(f"/api/usages/{u['id']}").status_code == 204
    assert client.delete(f"/api/assets/{asset['id']}").status_code == 204
    assert client.get(f"/api/assets/{asset['id']}").status_code == 404


def test_dependencies_and_graph(client):
    org = _create(client)
    ids = [a["id"] for a in org["assets"]]
    r = client.post(f"/api/organizations/{org['id']}/dependencies",
                    json={"source_asset_id": ids[0], "target_asset_id": ids[0]})
    assert r.status_code == 422
    existing = org["dependencies"][0]
    r = client.post(f"/api/organizations/{org['id']}/dependencies",
                    json={"source_asset_id": existing["source_asset_id"], "target_asset_id": existing["target_asset_id"]})
    assert r.status_code == 409
    graph = client.get(f"/api/organizations/{org['id']}/graph").json()
    assert len(graph["nodes"]) == 10 and len(graph["edges"]) == 14
    assert all("layer" in n and "risk_level" in n for n in graph["nodes"])
    assert client.delete(f"/api/dependencies/{existing['id']}").status_code == 204
    assert len(client.get(f"/api/organizations/{org['id']}/graph").json()["edges"]) == 13


def test_assessment_endpoints(client):
    org = _create(client)
    live = client.get(f"/api/organizations/{org['id']}/assessment").json()
    assert 0 <= live["overall_readiness"] <= 100
    assert "not a validated security measurement" in live["disclaimer"]
    saved = client.post(f"/api/organizations/{org['id']}/assessments", json={"label": "baseline"}).json()
    assert saved["result"]["overall_readiness"] == live["overall_readiness"]
    hist = client.get(f"/api/organizations/{org['id']}/assessments").json()
    assert len(hist) == 1 and "result" not in hist[0]
    assert client.get(f"/api/assessments/{saved['id']}").json()["label"] == "baseline"
    assert client.delete(f"/api/assessments/{saved['id']}").status_code == 204


def test_migration_flow(client):
    org = _create(client)
    usages = [u for a in org["assets"] for u in a["usages"]]
    kex = next(u for u in usages if u["purpose"] == "key_establishment" and u["classification"] == "quantum_vulnerable")
    sig = next(u for u in usages if u["purpose"] == "digital_signature" and u["classification"] == "quantum_vulnerable")
    items = [{"usage_id": kex["id"], "target_algorithm": "ML-KEM-768"},
             {"usage_id": sig["id"], "target_algorithm": "ML-DSA-65"}]

    v = client.post(f"/api/organizations/{org['id']}/migration/validate",
                    json={"items": [{"usage_id": kex["id"], "target_algorithm": "ML-DSA-65"}]}).json()
    assert v["valid"] is False

    r = client.post(f"/api/organizations/{org['id']}/migration/simulate",
                    json={"items": [{"usage_id": kex["id"], "target_algorithm": "ML-DSA-65"}]})
    assert r.status_code == 422 and r.json()["error"]["details"]

    sim = client.post(f"/api/organizations/{org['id']}/migration/simulate", json={"items": items}).json()
    assert sim["readiness_delta"] > 0
    assert sim["after"]["overall_readiness"] > sim["before"]["overall_readiness"]
    # simulation does not change the inventory
    assert client.get(f"/api/organizations/{org['id']}/assessment").json()["overall_readiness"] == sim["before"]["overall_readiness"]

    plan = client.post(f"/api/organizations/{org['id']}/migration-plans",
                       json={"name": "Phase 1", "items": items})
    assert plan.status_code == 201
    plan = plan.json()
    assert client.post(f"/api/migration-plans/{plan['id']}/simulate").status_code == 200
    applied = client.post(f"/api/migration-plans/{plan['id']}/apply").json()
    assert applied["applied_at"]
    assert client.post(f"/api/migration-plans/{plan['id']}/apply").status_code == 409
    after = client.get(f"/api/organizations/{org['id']}/assessment").json()["overall_readiness"]
    assert after == sim["after"]["overall_readiness"]
    assert client.delete(f"/api/migration-plans/{plan['id']}").status_code == 204


def test_empty_migration_items_rejected(client):
    org = _create(client)
    assert client.post(f"/api/organizations/{org['id']}/migration/simulate", json={"items": []}).status_code == 422


def test_export_import(client):
    org = _create(client)
    doc = client.get(f"/api/organizations/{org['id']}/export").json()
    assert doc["format"] == "quantumbridge.organization"
    r = client.post("/api/organizations/import", json=doc)
    assert r.status_code == 409
    r = client.post("/api/organizations/import?name=Imported", json=doc)
    assert r.status_code == 201 and r.json()["asset_count"] == 10
    bad = client.post("/api/organizations/import", json={"format": "nope"})
    assert bad.status_code == 422


def test_example_datasets_import(client):
    import json
    from pathlib import Path
    examples = Path(__file__).resolve().parents[2] / "examples"
    files = sorted(examples.glob("*.json"))
    assert files, "example datasets missing; run scripts/generate_examples.py"
    for f in files:
        r = client.post("/api/organizations/import", json=json.loads(f.read_text()))
        assert r.status_code == 201, (f.name, r.text)
