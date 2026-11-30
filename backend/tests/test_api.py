from fastapi.testclient import TestClient
from app.main import create_app


def client(store, mailer):
    return TestClient(create_app(store, mailer))


def test_execute_y_devices(store, mailer):
    c = client(store, mailer)
    r = c.post("/api/execute", json={"source": "ENCENDER led1"})
    assert r.status_code == 200 and r.json()["ok"]
    devs = {d["id"]: d["estado"] for d in c.get("/api/devices").json()}
    assert devs["led1"] == "ENCENDIDO"


def test_error_via_api(store, mailer):
    r = client(store, mailer).post("/api/execute", json={"source": "ENCENDER led1@"}).json()
    assert not r["ok"] and r["errors"][0]["phase"] == "léxico"


def test_historial_y_reset(store, mailer):
    c = client(store, mailer)
    c.post("/api/execute", json={"source": "ENCENDER led1"})
    assert len(c.get("/api/history").json()) == 1
    c.post("/api/reset")
    assert c.get("/api/history").json() == []
    assert {d["id"]: d["estado"] for d in c.get("/api/devices").json()}["led1"] == "APAGADO"
