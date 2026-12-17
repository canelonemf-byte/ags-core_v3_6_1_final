"""UI mínima de estado de AGs-Core v3.6 (Streamlit, solo lectura).

Muestra /health, /supervisor/status, la lista de proyectos con el recuento de hallazgos
de reports/<proyecto>/*.json y reports/SUMMARY.md. La clave X-API-Key se lee en el
servidor desde data/api_key y nunca se envía al navegador.

Arranque: streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8501
"""
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

import httpx
import streamlit as st
try:
    from litellm_estado import litellm_estado_sano  # streamlit run ui/app.py
except ImportError:  # pytest desde la raíz del repo
    from ui.litellm_estado import litellm_estado_sano

ROOT = Path(__file__).resolve().parents[1]
_APP = ROOT / "app"
if str(_APP) not in sys.path:
    sys.path.insert(0, str(_APP))
try:
    from shared.metrics import track_streamlit_visit, render_visit_badge
except ImportError:  # pragma: no cover
    track_streamlit_visit = None
    render_visit_badge = None
API = os.getenv("AGS_BASE_URL", "http://127.0.0.1:8000")
REPORTS = ROOT / "reports"
SEVS = ("high", "medium", "low", "info")


def api_key() -> str:
    p = ROOT / "data" / "api_key"
    return p.read_text().strip() if p.exists() else os.getenv("AGS_API_KEY", "")


def get(path: str, auth: bool = False):
    headers = {"X-API-Key": api_key()} if auth else {}
    try:
        r = httpx.get(API + path, headers=headers, timeout=5)
        r.raise_for_status()
        return r.json(), None
    except Exception as exc:  # se muestra el error tal cual, sin inventar estado
        return None, f"{type(exc).__name__}: {exc}"

def post(path: str, payload: dict, auth: bool = True):
    headers = {"X-API-Key": api_key()} if auth else {}
    try:
        r = httpx.post(API + path, json=payload, headers=headers, timeout=60)
        r.raise_for_status()
        return r.json(), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def report_counts() -> dict:
    out = {}
    for d in sorted(p for p in REPORTS.iterdir() if p.is_dir()) if REPORTS.exists() else []:
        row = {s: 0 for s in SEVS}
        row["generated"] = ""
        for f in d.glob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            for s in SEVS:
                row[s] += int(data.get("summary", {}).get("counts", {}).get(s, 0))
            row["generated"] = max(row["generated"], str(data.get("generated", "")))
        out[d.name] = row
    return out


st.set_page_config(page_title="AGs-Core v3.6 · estado", layout="wide")
APP_NAME = "ags_core_ui"
if track_streamlit_visit is not None:
    track_streamlit_visit(APP_NAME)
if render_visit_badge is not None:
    render_visit_badge(APP_NAME)
st.title("AGs-Core v3.6 · estado del stack")
st.caption("Solo lectura. Los informes son indicios a revisar, no veredictos. "
           "Lo no verificado figura como PENDIENTE DE VERIFICACIÓN.")
nav1, nav2, nav3 = st.columns(3)
with nav1:
    st.link_button("Abrir API", "http://127.0.0.1:8000/docs")
with nav2:
    st.link_button("Abrir UCS", "http://127.0.0.1:8502")
with nav3:
    if st.button("Recargar"):
        st.rerun()

c1, c2 = st.columns(2)
with c1:
    st.subheader("/health")
    h, err = get("/health")
    if err:
        st.error(f"API no disponible en {API}: {err}")
    else:
        st.json(h)
        if not litellm_estado_sano(h.get("litellm")):
            st.warning(f"LiteLLM: {h.get('litellm')}. Los agentes que dependen de un LLM no funcionan.")
with c2:
    st.subheader("/supervisor/status")
    s, err = get("/supervisor/status", auth=True)
    st.error(err) if err else st.json(s)

st.subheader("Proyectos")
projects, err = get("/projects")
counts = report_counts()
if err:
    st.error(err)
else:
    rows = []
    for p in projects.get("projects", []):
        c = counts.get(p["id"], {})
        rows.append({"proyecto": p["id"], "licencia": p.get("license") or "—", "archivos": p.get("files"),
                     **{s: c.get(s, 0) for s in SEVS}, "informe": c.get("generated") or "sin informe"})
    st.write(f"{projects.get('total', len(rows))} proyectos")
    st.dataframe(rows, width="stretch", hide_index=True)

st.subheader("Uso unificado de proyectos")
if projects is not None:
    project_ids = [p["id"] for p in projects.get("projects", [])]
    project_id = st.selectbox("Proyecto", project_ids, index=0)
    task = st.text_area("Pregunta o tarea", placeholder="Ej.: resume los riesgos y las herramientas disponibles")
    col_search, col_run = st.columns(2)
    with col_search:
        search_clicked = st.button("Buscar en todos los proyectos")
    with col_run:
        run_clicked = st.button("Consultar proyecto seleccionado")
    if task.strip() and search_clicked:
        r, search_err = get(f"/projects/search?q={quote(task)}&k=2", auth=True)
        if search_err:
            st.error(search_err)
        elif r:
            st.write(f"{r.get('projects', 0)} proyectos con coincidencias")
            for match in r.get("matches", []):
                with st.expander(match["project"], expanded=True):
                    for hit in match["results"]:
                        st.markdown(f"**{hit['file']}** · score `{hit['score']}`")
                        st.write(hit["text"][:700])
    if task.strip() and run_clicked:
        agent = "proj_" + project_id.replace("-", "_")
        r, run_err = post(f"/run/agent/{agent}", {"task": task, "context": None})
        if run_err:
            st.error(run_err)
        elif r:
            st.markdown(r.get("output", "_Sin respuesta._"))
            if r.get("sources"):
                st.caption("Fuentes: " + ", ".join(r["sources"]))

st.subheader("reports/SUMMARY.md")
summary = REPORTS / "SUMMARY.md"
st.markdown(summary.read_text(encoding="utf-8") if summary.exists() else "_Sin SUMMARY.md todavía._")


# --- Visor 3D PBR adaptable (kit multiescala; Lázaro López Paz, con asistencia de IA; MIT) ---
def visor_3d_html(extra: dict) -> str:
    """Devuelve web/visor_3d.html con la configuración embebida actualizada (datos reales)."""
    import json as _json, re as _re
    ruta = Path(__file__).resolve().parents[1] / "web" / "visor_3d.html"
    html = ruta.read_text(encoding="utf-8")
    fin = "<" + "/script>"
    m = _re.search(r'<script type="application/json" id="visor-config">(.*?)' + fin, html, _re.S)
    cfg = _json.loads(m.group(1))
    cfg.update(extra)
    js = _json.dumps(cfg, ensure_ascii=False).replace("<" + "/", "<" + "\\/")
    return html[:m.start(1)] + js + html[m.end(1):]


st.subheader("🧊 Visor 3D · constelación de agentes")
_salud, _err = get("/health")
if _err:
    st.warning(f"API no disponible para el visor 3D: {_err}")
_n = int((_salud or {}).get("agents", 0) or 0)
import streamlit.components.v1 as _components
_components.html(visor_3d_html({
    "fuente_vivo": "",
    "datos": {"numero_agentes": _n},
    "metricas": [{"etiqueta": "Agentes registrados (en vivo)", "valor": str(_n) if _salud else "NO_CONFIRMADO",
                  "evidencia": "HECHO" if _salud else "NO_CONFIRMADO"}],
}), height=560, scrolling=False)
st.caption("Pantalla completa (móvil o escritorio): " + API + "/visor-3d")
