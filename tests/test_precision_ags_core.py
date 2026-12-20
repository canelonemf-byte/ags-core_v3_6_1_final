"""Pruebas de seguridad, validaciones de API y precisión matemática para AGs-Core v3.6.

Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España (ORCID 0000-0001-8601-1963), con asistencia de IA.
Licencia: MIT.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "app") not in sys.path:
    sys.path.insert(0, str(ROOT / "app"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main as app_main  # noqa: E402
from config import settings  # noqa: E402
from ucs import memory_decay as md  # noqa: E402


def test_cabeceras_seguridad_y_saneamiento_request_id():
    client = TestClient(app_main.app)
    r_ok = client.get("/health", headers={"X-Request-ID": "req-test-123_ok"})
    assert r_ok.status_code == 200
    assert r_ok.headers["X-Request-ID"] == "req-test-123_ok"
    assert r_ok.headers["X-Content-Type-Options"] == "nosniff"
    assert r_ok.headers["Referrer-Policy"] == "no-referrer"

    # Un X-Request-ID malicioso o excesivamente largo debe reemplazarse por un UUID nuevo
    malo = "x" * 100
    r_san = client.get("/health", headers={"X-Request-ID": malo})
    assert r_san.status_code == 200
    assert r_san.headers["X-Request-ID"] != malo
    assert len(r_san.headers["X-Request-ID"]) == 36


def test_validacion_campos_en_blanco_422(monkeypatch):
    monkeypatch.setattr(settings, "AGS_API_KEY", "test-key-precision")
    client = TestClient(app_main.app)
    h = {"X-API-Key": "test-key-precision"}

    assert client.post("/tasks", json={"task": "   "}, headers=h).status_code == 422
    assert client.post("/chat", json={"message": "   "}, headers=h).status_code == 422
    assert client.post("/ingest", json={
        "action": "ADD",
        "memory_note": {"subject": "   ", "fact_contents": "contenido"},
    }, headers=h).status_code == 422
    assert client.get("/projects/search", params={"q": ""}, headers=h).status_code == 422


def test_auth_compare_digest_rechaza_ausente_e_invalida(monkeypatch):
    monkeypatch.setattr(settings, "AGS_API_KEY", "secret-val-123")
    client = TestClient(app_main.app)
    assert client.get("/integrations").status_code == 401
    assert client.get("/integrations", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/integrations", headers={"X-API-Key": "secret-val-123"}).status_code == 200


def test_memory_decay_validaciones_estrictas():
    with pytest.raises(ValueError):
        md.calculate_decay(float("nan"), 0, 10.0)
    with pytest.raises(ValueError):
        md.calculate_decay(0.5, 0, float("inf"))
    with pytest.raises(ValueError):
        md.days_until_forgotten(0.5, 0, threshold=0.0)
    with pytest.raises(ValueError):
        md.days_until_forgotten(0.5, 0, threshold=1.0)
    with pytest.raises(ValueError):
        md.days_until_forgotten(0.5, 0, threshold=-0.2)

    d = md.days_until_forgotten(0.5, 3, threshold=0.15)
    assert math.isfinite(d) and d > 0
    s = md.calculate_decay(0.5, 3, d)
    assert pytest.approx(s, rel=1e-9) == 0.15
