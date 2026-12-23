import re
import uuid
import secrets
import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Security
from fastapi.security import APIKeyHeader
from fastapi.responses import HTMLResponse, RedirectResponse
import sys
from pathlib import Path
_APP_DIR = str(Path(__file__).resolve().parent)
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)
from pydantic import BaseModel, Field, field_validator
import agents  # noqa: F401
from config import settings
from registry import all_agents, get_agent, agents_by_domain
from orchestrator import orchestrator
import asyncio
from ags_local import get_engine
from supervisor import get_supervisor
from projects import load_manifest, get_index

VERSION = "3.6.1"
app = FastAPI(title="AGs-Core", version=VERSION)

from metrics_api import router as metrics_router
app.include_router(metrics_router)

class TrainRequest(BaseModel):
    steps: int = Field(default=40, ge=1, le=200)
    text: str = Field(default="", max_length=200000)

_REQ_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

def _non_blank(v: str) -> str:
    s = v.strip()
    if not s:
        raise ValueError("el campo no puede estar vacío ni contener solo espacios")
    return s

class SupervisorTask(BaseModel):
    task: str = Field(min_length=1, max_length=5000)
    projects: list[str] | None = Field(default=None, max_length=100)
    kinds: list[str] | None = Field(default=None, max_length=10)
    run_now: bool = False

    @field_validator("task")
    @classmethod
    def _v_task(cls, v: str) -> str:
        return _non_blank(v)

class TaskRequest(BaseModel):
    task: str = Field(min_length=1, max_length=20000)
    context: dict | None = None

    @field_validator("task")
    @classmethod
    def _v_task(cls, v: str) -> str:
        return _non_blank(v)

@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    raw_rid = (request.headers.get("X-Request-ID") or "").strip()
    rid = raw_rid if _REQ_ID_RE.fullmatch(raw_rid) else str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response

# Esquema de seguridad declarado en OpenAPI (auditoría REA M08). auto_error=False:
# la comprobación real la hacen auth() y require_read_access().
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False,
                              description="Clave AGS_API_KEY. Obligatoria en escrituras y lecturas sensibles.")
LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}

def auth(x_api_key: str | None):
    if not settings.AGS_API_KEY:
        raise HTTPException(503, "AGS_API_KEY no configurada")
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.AGS_API_KEY):
        raise HTTPException(401, "API key invalida")

def require_read_access(request: Request, x_api_key: str | None = Security(api_key_header)) -> None:
    """Lecturas de inventario (/agents, /projects): con clave válida desde cualquier origen;
    sin clave, solo desde localhost (mismo patrón que HYBRIX). La UI, el autopilot y los
    scripts locales siguen funcionando sin clave."""
    key = settings.AGS_API_KEY
    if key and x_api_key and secrets.compare_digest(x_api_key, key):
        return
    client_host = request.client.host if request.client else ""
    if client_host in LOCAL_HOSTS:
        return
    raise HTTPException(403, "Acceso restringido a localhost sin X-API-Key valida")

async def litellm_state():
    try:
        async with httpx.AsyncClient(base_url=settings.LITELLM_BASE_URL, timeout=settings.HEALTH_TIMEOUT) as client:
            r = await client.get("/health/readiness")
        return "ready" if r.status_code == 200 else f"http_{r.status_code}"
    except httpx.HTTPError:
        return "unreachable"

@app.get("/", include_in_schema=False)
async def root():
    return {
        "status": "ok",
        "name": "AGs-Core",
        "version": VERSION,
        "ui": "http://127.0.0.1:8501",
        "ucs": "http://127.0.0.1:8502",
        "docs": "/docs",
        "health": "/health",
        "visor_3d": "/visor-3d",
    }

@app.get("/ui", include_in_schema=False)
async def unified_ui():
    return RedirectResponse("http://127.0.0.1:8501", status_code=302)

VISOR_3D = Path(__file__).resolve().parents[1] / "web" / "visor_3d.html"


@app.get("/visor-3d", include_in_schema=False, response_class=HTMLResponse)
async def visor_3d():
    """Visor 3D PBR adaptable (móvil/escritorio): constelación de agentes con datos en vivo de /health."""
    if not VISOR_3D.exists():
        raise HTTPException(404, "web/visor_3d.html no encontrado")
    return HTMLResponse(VISOR_3D.read_text(encoding="utf-8"))


@app.get("/health")
async def health():
    return {"status": "ok", "agents": len(all_agents()), "version": VERSION, "litellm": await litellm_state()}

@app.get("/agents", dependencies=[Depends(require_read_access)])
def list_agents():
    return {"total": len(all_agents()), "agents": [{"name": a.name, "domain": a.domain, "description": a.description, "model": a.preferred_model} for a in all_agents().values()]}

@app.get("/models")
async def models(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    try:
        async with httpx.AsyncClient(base_url=settings.LITELLM_BASE_URL, headers={"Authorization": f"Bearer {settings.LITELLM_API_KEY}"}, timeout=15) as client:
            r = await client.get("/v1/models")
            r.raise_for_status()
            return r.json()
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"LiteLLM no disponible: {type(exc).__name__}")

@app.get("/integrations")
def integrations(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return {"integrations": {k: ("configured" if v else "not_configured") for k, v in settings.INTEGRATIONS.items()}}

@app.get("/agents/domain/{domain}", dependencies=[Depends(require_read_access)])
def by_domain(domain: str):
    xs = agents_by_domain(domain)
    if not xs:
        raise HTTPException(404, f"Sin agentes en {domain}")
    return {"domain": domain, "agents": [a.name for a in xs]}

@app.post("/run/agent/{name}")
async def run_single(name: str, req: TaskRequest, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    try:
        agent = get_agent(name)
    except KeyError:
        raise HTTPException(404, f"Agente {name} no existe")
    try:
        return await agent.run(req.task, req.context)
    except RuntimeError as exc:
        raise HTTPException(502, str(exc)[:300])

@app.post("/run/orchestrated")
async def run_orch(req: TaskRequest, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return await orchestrator.execute(req.task)

@app.post("/run/tool/{project}")
async def run_tool(project: str, req: TaskRequest, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    try:
        return await asyncio.to_thread(get_engine().run_tool, project, req.task)
    except KeyError:
        raise HTTPException(404, f"Proyecto {project} no existe")

@app.get("/agsgpt/status")
def agsgpt_status(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return get_engine().status()

@app.post("/agsgpt/train")
async def agsgpt_train(req: TrainRequest, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    try:
        return await asyncio.to_thread(get_engine().train, req.steps, req.text)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))


# ---------------- v3.6: proyectos, supervisor y cola de tareas ----------------
@app.get("/projects", dependencies=[Depends(require_read_access)])
def list_projects():
    ps = load_manifest()["projects"]
    return {"total": len(ps), "projects": [{"id": p["id"], "agent": "proj_" + p["id"].replace("-", "_"), "url": p.get("url"),
            "tools": p.get("tools", []), "license": p.get("license"), "files": p.get("files")} for p in ps]}

@app.get("/projects/{pid}/search")
def project_search(pid: str, q: str = Query(min_length=1, max_length=500), k: int = 4, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    if pid not in {p["id"] for p in load_manifest()["projects"]}:
        raise HTTPException(404, f"Proyecto {pid} no existe")
    return {"project": pid, "results": get_index().search(pid, q, max(1, min(k, 20)))}

@app.get("/projects/search")
def projects_search(q: str = Query(min_length=1, max_length=500), k: int = 3, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    results = []
    per_project = max(1, min(k, 10))
    for project in load_manifest()["projects"]:
        pid = project["id"]
        hits = get_index().search(pid, q, per_project)
        if hits:
            results.append({"project": pid, "results": hits})
    return {"query": q, "projects": len(results), "matches": results}

@app.post("/tasks", status_code=201)
async def create_task(req: SupervisorTask, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    sup = get_supervisor()
    try:
        res = sup.submit(req.task, req.projects, req.kinds)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if req.run_now:
        res["cycle"] = await asyncio.to_thread(sup.run_cycle, res["subtasks"])
    return res

@app.get("/tasks")
def get_tasks(status: str | None = None, project: str | None = None, parent_id: int | None = None, limit: int = 50,
              x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    q = get_supervisor().queue
    return {"counts": q.counts(), "tasks": q.list_tasks(status, project, max(1, min(limit, 500)), parent_id)}

@app.get("/tasks/{tid}")
def get_task(tid: int, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    t = get_supervisor().queue.get(tid)
    if not t:
        raise HTTPException(404, f"Tarea {tid} no existe")
    return t

@app.get("/supervisor/status")
def supervisor_status(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return get_supervisor().status()


# ---------------- Unified Cognitive Stack: memoria ----------------
import memory_store

class MemoryNote(BaseModel):
    subject: str = Field(min_length=1, max_length=500)
    fact_contents: str = Field(min_length=1, max_length=20000)
    keywords: list[str] = Field(default_factory=list, max_length=50)
    importance_score: float = Field(default=0.6, ge=0.0, le=1.0)
    pinned: bool = False

    @field_validator("subject", "fact_contents")
    @classmethod
    def _v_text(cls, v: str) -> str:
        return _non_blank(v)

class IngestRequest(BaseModel):
    action: str = "ADD"
    memory_note: MemoryNote

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    top_k: int = Field(default=5, ge=1, le=50)

    @field_validator("message")
    @classmethod
    def _v_msg(cls, v: str) -> str:
        return _non_blank(v)

@app.post("/ingest", status_code=201)
def ingest(req: IngestRequest, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    if req.action.upper() != "ADD":
        raise HTTPException(400, "solo se admite action=ADD")
    n = req.memory_note
    mid = memory_store.add(n.subject, n.fact_contents, n.keywords, n.importance_score, n.pinned)
    return {"id": mid, "status": "added"}

@app.post("/chat")
def chat(req: ChatRequest, x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    hits = memory_store.search(req.message, req.top_k)
    if not hits:
        answer = "No hay memorias relevantes. (Sin LLM: LiteLLM PENDIENTE de configurar.)"
    else:
        answer = "Memorias recuperadas (sin LLM; LiteLLM PENDIENTE):\n" + "\n".join(
            f"- [{m.subject}] (S={s:.2f}) {m.fact_contents[:300]}" for m, _, s in hits)
    return {"answer": answer, "used_memory_ids": [m.id for m, _, _ in hits]}

@app.get("/memories")
def memories(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return memory_store.list_memories()

@app.post("/prune")
def prune(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return memory_store.prune()

@app.get("/memory/stats")
def memory_stats(x_api_key: str | None = Security(api_key_header)):
    auth(x_api_key)
    return memory_store.stats()
