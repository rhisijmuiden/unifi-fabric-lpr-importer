"""Security hardening and UniFi Access status handling (2026-12 review)."""

import hashlib

import httpx
import pytest

from app.models import User
from app.routers import backup as backup_router
from app.services import access_mock, remote
from app.services.access import AccessClient, AccessError


class _Ssl:
    def __init__(self, der: bytes):
        self.der = der

    def getpeercert(self, binary_form=False):
        return self.der


class _Stream:
    def __init__(self, der: bytes):
        self.ssl = _Ssl(der)

    def get_extra_info(self, name):
        return self.ssl if name == "ssl_object" else None


def _client(der: bytes, pin: str = "") -> AccessClient:
    def handler(request):
        return httpx.Response(200, json={"code": "SUCCESS", "msg": "ok", "data": [], "pagination": {"total": 0}}, extensions={"network_stream": _Stream(der)})

    return AccessClient("https://console:12445", "token", transport=httpx.MockTransport(handler), cert_pin=pin)


def test_certificate_is_recorded_and_pinned():
    c = _client(b"cert-a")
    c.list_users()
    assert c.cert_sha256 == hashlib.sha256(b"cert-a").hexdigest()
    _client(b"cert-a", pin=c.cert_sha256).list_users()  # same certificate: fine
    with pytest.raises(AccessError) as err:
        _client(b"cert-b", pin=c.cert_sha256).list_users()
    assert err.value.code == "certificate_changed"


def test_deactivated_plate_and_user_are_shown_as_inactive(admin_client):
    fake = access_mock.fake_for("wognum.local")
    fake.add_user("Netwerktransport", "12-BDF-3", ["12-BDF-3"])
    uid = fake.add_user("Netwerktransport", "VZ-482-K", ["VZ-482-K"])
    fake.users[uid]["status"] = "DEACTIVATED"
    other = fake.add_user("Distributie", "98-BKL-1", ["98-BKL-1"])
    fake.users[other]["license_plates"][0]["credential_status"] = "deactivate"
    r = admin_client.post("/api/consoles", json={"name": "Wognum", "location": "Wognum", "host": "wognum.local", "api_token": "t"})
    cid = str(r.json()["id"])
    for plate in ("12-BDF-3", "VZ-482-K", "98-BKL-1"):
        admin_client.post("/api/vehicles", json={"plate": plate, "department": "Netwerktransport", "location": "Wognum"})
    assert admin_client.post("/api/consoles/scan", json={}).json()["status"] == "done"
    items = {v["plate"]: v["presence"][cid]["active"] for v in admin_client.get("/api/vehicles").json()["items"]}
    assert items == {"12-BDF-3": True, "VZ-482-K": False, "98-BKL-1": False}


def test_backup_target_test_never_sends_stored_password_elsewhere(admin_client, monkeypatch):
    body = {"name": "NAS", "protocol": "ftp", "host": "nas.local", "port": 21, "username": "u", "password": "secret-pass", "verify_tls": False}
    tid = admin_client.post("/api/backup/targets", json=body).json()["id"]
    seen = []

    def fake_connect(cfg):
        seen.append((cfg.host, cfg.password))
        raise remote.RemoteError("login_failed")

    monkeypatch.setattr(backup_router.remote, "connect", fake_connect)
    admin_client.post("/api/backup/targets/test", json={**body, "password": None, "target_id": tid})
    admin_client.post("/api/backup/targets/test", json={**body, "host": "attacker.example", "password": None, "target_id": tid})
    assert seen == [("nas.local", "secret-pass"), ("attacker.example", "")]
    # Saving a new host without a new password drops the stored one.
    r = admin_client.put(f"/api/backup/targets/{tid}", json={**body, "host": "other.local", "password": None})
    assert r.status_code == 200 and r.json()["password_set"] is False


def test_login_rejects_huge_password(client):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "x" * 5000})
    assert r.status_code == 422


def test_sso_never_reuses_other_entra_identity_by_name(client, db, monkeypatch):
    from app.services import entra
    from app.settings_store import update_section

    db.add(User(username="jan@example.com", role="viewer", auth_source="entra", entra_oid="old-oid"))
    db.commit()
    update_section(db, "sso", {"enabled": True, "tenant_id": "t", "client_id": "c", "client_secret": "s"})
    monkeypatch.setattr(entra, "finish", lambda cfg, key, params: {"oid": "new-oid", "preferred_username": "jan@example.com", "name": "Jan"})
    monkeypatch.setattr(entra, "role_for_claims", lambda cfg, claims: "viewer")
    r = client.get("/api/auth/sso/callback?code=x", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "/"
    db.expire_all()
    from sqlalchemy import select

    users = {u.username: u.entra_oid for u in db.scalars(select(User).where(User.auth_source == "entra"))}
    assert users == {"jan@example.com": "old-oid", "jan@example.com (entra)": "new-oid"}
