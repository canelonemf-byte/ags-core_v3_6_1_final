"""UI Streamlit del Unified Cognitive Stack.

Arranque:  streamlit run ui_streamlit.py
API:       variable de entorno API_URL (por defecto http://localhost:8000)
"""
import os
import sys
from pathlib import Path

import requests
import streamlit as st

_APP = Path(__file__).resolve().parents[1] / "app"
if str(_APP) not in sys.path:
    sys.path.insert(0, str(_APP))
try:
    from shared.metrics import track_streamlit_visit, render_visit_badge
except ImportError:  # pragma: no cover
    track_streamlit_visit = None
    render_visit_badge = None

API_URL = os.getenv("API_URL", "http://localhost:8000")
TOP_K = 5
TIMEOUT_CHAT = 60      # segundos; el LLM puede tardar
TIMEOUT_INGEST = 15    # segundos
try:  # fuente única: memory_decay.py
    from memory_decay import PIN_IMPORTANCE
except ImportError:
    PIN_IMPORTANCE = 0.95
API_KEY = os.getenv("UCS_API_KEY") or os.getenv("AGS_API_KEY") or ""  # cabecera X-API-Key opcional

st.set_page_config(page_title="Cognitive Stack UI", layout="wide")
APP_NAME = "ucs_ui"
if track_streamlit_visit is not None:
    track_streamlit_visit(APP_NAME)
if render_visit_badge is not None:
    render_visit_badge(APP_NAME)
st.title("🧠 Unified Cognitive Stack")


class ApiError(Exception):
    """Error de la API con un mensaje listo para mostrar al usuario."""


def api_request(method: str, path: str, timeout: int, payload: dict | None = None) -> requests.Response:
    url = f"{API_URL}{path}"
    try:
        res = requests.request(method, url, json=payload, timeout=timeout,
                               headers={"X-API-Key": API_KEY} if API_KEY else None)
        res.raise_for_status()
        return res
    except requests.Timeout:
        raise ApiError(f"La API no respondió en {timeout} s. "
                       "Inténtalo de nuevo o revisa el servidor.") from None
    except requests.ConnectionError:
        raise ApiError(f"No se pudo conectar con la API en {API_URL}. "
                       "Arranca el servidor o ajusta API_URL.") from None
    except requests.HTTPError as e:
        raise ApiError(f"La API rechazó la petición ({e.response.status_code}): "
                       f"{e.response.text[:300]}") from None


def api_post(path: str, payload: dict, timeout: int) -> requests.Response:
    return api_request("POST", path, timeout, payload)


def render_message(msg: dict) -> None:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("memorias"):
            st.caption(f"Memorias utilizadas: {msg['memorias']}")


tab_chat, tab_ingest, tab_status = st.tabs(["Chat con Memoria", "Ingesta Manual", "Estado de Memoria"])

with tab_chat:
    st.session_state.setdefault("messages", [])
    for msg in st.session_state.messages:
        render_message(msg)

    if prompt := st.chat_input("Escribe tu mensaje..."):
        user_msg = {"role": "user", "content": prompt}
        st.session_state.messages.append(user_msg)
        render_message(user_msg)

        try:
            with st.spinner("Consultando memoria..."):
                data = api_post("/chat", {"message": prompt, "top_k": TOP_K}, TIMEOUT_CHAT).json()
            answer = data.get("answer") if isinstance(data, dict) else None
            if not answer:
                raise ApiError("La respuesta de la API no incluye 'answer'.")
        except ValueError:
            st.error("La API respondió, pero no con JSON válido.")
        except ApiError as e:
            st.error(str(e))
        else:
            reply = {"role": "assistant", "content": answer,
                     "memorias": len(data.get("used_memory_ids") or [])}
            st.session_state.messages.append(reply)
            render_message(reply)

with tab_ingest:
    with st.form("ingest_form"):
        subject = st.text_input("Sujeto (Ej. Proyecto CERO-A)")
        fact = st.text_area("Contenido / Hecho")
        keywords = st.text_input("Palabras clave (separadas por coma)")
        importance = st.slider("Importancia", 0.0, 1.0, 0.8, 0.05,
                               help=f"Desde {PIN_IMPORTANCE} la memoria queda fijada y no se olvida.")
        pin = st.checkbox("Fijar (no olvidar nunca)")
        submitted = st.form_submit_button("Guardar en Memoria")

    if submitted:
        if not subject.strip() or not fact.strip():
            st.warning("Rellena Sujeto y Contenido para guardar la memoria.")
        else:
            score = 1.0 if pin else round(importance, 2)
            payload = {
                "action": "ADD",
                "memory_note": {
                    "subject": subject.strip(),
                    "fact_contents": fact.strip(),
                    "keywords": [k.strip() for k in keywords.split(",") if k.strip()],
                    "importance_score": score,
                },
            }
            try:
                api_post("/ingest", payload, TIMEOUT_INGEST)
            except ApiError as e:
                st.error(str(e))
            else:
                st.success("Memoria guardada y fijada." if score >= PIN_IMPORTANCE
                           else "Memoria guardada.")

with tab_status:
    col1, col2 = st.columns([1, 1])
    with col1:
        st.button("Actualizar estado")
    with col2:
        prune = st.button("Purgar memorias olvidadas")

    if prune:
        try:
            res = api_request("POST", "/prune", TIMEOUT_INGEST).json()
            st.info(f"Memorias eliminadas: {res.get('deleted_count', 0)}")
        except ApiError as e:
            st.error(str(e))

    try:
        memories = api_request("GET", "/memories", TIMEOUT_INGEST).json()
        if not memories:
            st.info("No hay memorias almacenadas todavía.")
        else:
            for item in memories:
                dl = item.get("days_left", "")
                if dl in ("", None):
                    item["days_left"] = "∞ (fijada)"
                elif isinstance(dl, (int, float)):
                    item["days_left"] = f"{dl:.1f}"
            st.dataframe(memories, use_container_width=True)
    except ApiError as e:
        st.error(str(e))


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


with st.expander("🧊 Visor 3D · constelación de agentes AGs-Core", expanded=False):
    try:
        _salud = requests.get(f"{API_URL}/health", timeout=5).json()
    except Exception as _exc:  # sin inventar estado
        _salud = None
        st.warning(f"API no disponible para el visor 3D: {type(_exc).__name__}")
    _n = int((_salud or {}).get("agents", 0) or 0)
    import streamlit.components.v1 as _components
    _components.html(visor_3d_html({
        "fuente_vivo": "",
        "datos": {"numero_agentes": _n},
        "metricas": [{"etiqueta": "Agentes registrados (en vivo)", "valor": str(_n) if _salud else "NO_CONFIRMADO",
                      "evidencia": "HECHO" if _salud else "NO_CONFIRMADO"}],
    }), height=520, scrolling=False)
    st.caption(f"Pantalla completa: {API_URL}/visor-3d")
