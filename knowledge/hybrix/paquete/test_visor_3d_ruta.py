"""Ruta /visor-3d de HYBRIX (visor 3D PBR adaptable). Autoría: Lázaro López Paz, con asistencia de IA. MIT."""
from fastapi.testclient import TestClient
import main


def test_visor_3d_hybrix_sirve_html():
    with TestClient(main.app, client=("127.0.0.1", 12345)) as c:
        r = c.get("/visor-3d")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert '"preset": "hybrix"' in r.text and "/api/v1/hybrix/status" in r.text
