"""Pruebas de solo lectura: merge_pares.py debe bloquear los pares de data/retirados.jsonl.
Autor: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA. Licencia MIT."""
import json, subprocess, sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / "scripts"))
import merge_pares as mp  # noqa: E402

RET = mp.load("retirados")
GRAV_WS = Path("/workspace/knowledge/gravedad/lora_pares.jsonl")


def _hit(instruction, response, rid="nuevo", fuente="/otra/ruta.md"):
    r = {"instruction": instruction, "response": response, "id": rid, "fuente": fuente}
    return mp.check_retirado(r, "pid", mp.nhash(instruction, response), mp.shingles(instruction, response), mp.load_retirados())


def test_hay_retirados():
    assert len(RET) >= 7


@pytest.mark.parametrize("x", RET, ids=[x.get("id_origen", "?") for x in RET])
def test_bloquea_por_hash_aunque_cambie_la_fuente(x):
    p = x["par"]
    h = _hit(p["instruction"], p["response"])
    assert h and h[0] == "hash_normalizado" and h[1] == x["id_origen"]


@pytest.mark.parametrize("x", RET, ids=[x.get("id_origen", "?") for x in RET])
def test_bloquea_por_id_y_por_normalizacion(x):
    p = x["par"]
    assert _hit("x", "y", rid=p["id"])[0] == "id"
    # 2026-12-11: mayúsculas solo en caracteres cuyo lower(upper(c)) == lower(c) (p. ej. «ı» -> «I» -> «i» no es reversible)
    sube = "".join(c.upper() if c.upper().lower() == c.lower() else c for c in p["instruction"])
    assert _hit("  " + sube + " ", p["response"])[0] == "hash_normalizado"


def test_no_bloquea_par_ajeno():
    assert _hit("pregunta sin relación alguna", "respuesta sin relación alguna") is None


def _dry(*extra):
    out = subprocess.run([sys.executable, "-B", str(HERE / "scripts" / "merge_pares.py"), "--dry-run", *extra],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def test_dry_run_por_defecto_no_acepta_nada():
    d = _dry()
    assert d["aceptarian_por_split"] == {"train": 0, "val": 0, "test": 0}


@pytest.mark.skipif(not GRAV_WS.exists(), reason="no existe /workspace/knowledge/gravedad/lora_pares.jsonl")
def test_dry_run_gravedad_workspace_bloquea_los_5_retirados():
    d = _dry("--input", str(GRAV_WS))
    assert d["aceptarian_por_split"] == {"train": 0, "val": 0, "test": 0}
    bloq = [r for r in d["rechazos"] if r["motivo"] == "retirado_bloqueado"]
    assert len(bloq) == 5
    assert {r["id_retirado"] for r in bloq} == {x["id_origen"] for x in RET if x["motivo"] == "version_antigua_gravedad"}
