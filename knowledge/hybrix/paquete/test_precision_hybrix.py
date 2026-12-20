"""Pruebas de precisión, seguridad y alertas batch para la API HYBRIX.

Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España (ORCID 0000-0001-8601-1963), con asistencia de IA.
Licencia: MIT.
"""
from __future__ import annotations

import csv
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main

KEY = "hybrix-precision-test-key"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("HYBRIX_AUTO_EXPORT_DIR", str(tmp_path / "auto_exports"))
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "estado.json")
    monkeypatch.setattr(main, "API_KEY", KEY)
    with TestClient(main.app) as c:
        main.app.state.db = {"projects_meta": {}, "telemetry": [], "predictions": []}
        yield c


def test_cabeceras_seguridad_y_validacion_node_id(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Referrer-Policy"] == "no-referrer"

    bad = client.post("/api/v1/hybrix/telemetry", json={
        "trial_id": 1, "node_id": "   ", "viability": 0.9, "active_electrodes": 16,
    }, headers={"X-API-Key": KEY})
    assert bad.status_code == 422

    bad_pred = client.post("/api/v1/hybrix/predictions", json={
        "trial_id": 1, "node_id": "   ", "label": 1, "prediction": 1, "probability": 0.8,
    }, headers={"X-API-Key": KEY})
    assert bad_pred.status_code == 422


def test_telemetry_batch_dispara_alerta_critica_y_csv_escapado(client):
    r = client.post("/api/v1/hybrix/telemetry/batch", json={
        "items": [
            {"trial_id": 10, "node_id": "nodo,especial", "viability": 0.85, "active_electrodes": 20},
            {"trial_id": 11, "node_id": 'nodo"critico', "viability": 0.55, "active_electrodes": 8},
        ]
    }, headers={"X-API-Key": KEY})
    assert r.status_code == 201
    body = r.json()
    assert body["inserted"] == 2
    assert body["alert"] == "CRITICAL_LOW_VIABILITY"
    assert len(body["critical_alerts"]) == 1
    assert body["critical_alerts"][0]["trial_id"] == 11

    export_path = Path(body["auto_export_file"])
    assert export_path.is_file()
    with export_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert len(rows) == 3  # cabecera + 2 filas
    assert rows[1][1] == "nodo,especial"
    assert rows[2][1] == 'nodo"critico'
