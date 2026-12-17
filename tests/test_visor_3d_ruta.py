"""Ruta /visor-3d de la API AGs-Core (visor 3D PBR adaptable). Autoría: Lázaro López Paz, con asistencia de IA. MIT."""
import pytest
from fastapi.testclient import TestClient
from main import app

pytestmark = pytest.mark.unit
client = TestClient(app, client=("127.0.0.1", 50000))


def test_visor_3d_sirve_html():
    r = client.get("/visor-3d")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert 'id="visor-config"' in r.text and '"preset": "agentes"' in r.text and '"fuente_vivo": "/health"' in r.text


def test_raiz_enlaza_visor_3d():
    assert client.get("/").json()["visor_3d"] == "/visor-3d"
