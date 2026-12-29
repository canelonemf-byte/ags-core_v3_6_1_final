# Mejoras de Estado Estructurado, Memoria y Seguridad del Supervisor AGs-Core

**Autoría y crédito:** Lázaro López Paz, innovador, El Prat de Llobregat, Barcelona, España (con asistencia de IA)  
**ORCID:** `0000-0001-8601-1963` (trabajo independiente, sin afiliación institucional)  
**Licencia de este documento:** CC BY 4.0  
**Licencia del código asociado (`app/supervisor/*.py`):** MIT License  

## Resumen de módulos incorporados

1. **Estado estructurado de tareas (`app/supervisor/task_state.py`)**
   - Máquina de estados finita (`TaskStatus`, `ALLOWED_TRANSITIONS`) con esquema validado (`StructuredTaskState`) y registro seguro entre hilos (`TaskStateRegistry`).
   - Cada transición exige motivo explícito y queda encadenada con SHA-256 determinista (`TransitionRecord`, `verify_trace()`).
2. **Memoria con fronteras de aplicabilidad y *Memory in the Last Place* (`app/supervisor/memory_guard.py`)**
   - `ApplicabilityBoundary` y `BoundedMemoryRecord` adjuntan condiciones explícitas de validez (entorno, rangos de versiones, etiquetas obligatorias/prohibidas y expiración) y soportan adaptación selectiva (`adapt_selectively()`) sin fallos silenciosos.
   - `MemoryLastPlaceOrchestrator` ejecuta siempre primero sin memoria; solo consulta memorias válidas si la validación falla, respetando un presupuesto acotado de pérdida neta (`max_loss_budget`).
3. **Defensa contra composición cruzada y validador GGUF (`app/supervisor/composition_security.py`)**
   - `CompositionSecurityGuard` audita pares de componentes (`skill`, `memory`, `mcp_tool`, `prompt_template`, `model_artifact`) frente a 5 reglas (`CC-001` a `CC-005`): exfiltración, escalada a shell, envenenamiento de memoria persistente, cargas divididas (*split-payload*) y despacho privilegiado sin aprobación humana.
   - `validate_chat_template()`, `validate_modelfile()` y `verify_artifact_sha256()` inspeccionan plantillas GGUF y `Modelfile` de Ollama en CPU antes de cargar artefactos externos.

## Referencias verificadas y licencias

- Turjo, A. B., Paul, S., & Haider, C. M. R. (2026). *State Tracking and Decision Reliability in Small Language Models: Evidence from Multi-Turn Graph Tasks*. [arXiv:2612.21021](https://arxiv.org/abs/2612.21021) — Licencia del artículo: **CC BY 4.0**.
- AgentEcho (2026). *More Agents, More Echo: Why LLM Multi-Agent Systems Overlook What Only One Agent Knows*. [arXiv:2612.24280](https://arxiv.org/abs/2612.24280) — Artículo: **CC BY 4.0**; repositorio `EonHao/AgentEcho`: **MIT License**.
- CertMem (2026). *CertMem: Towards Reliable Long-Term Memory for LLM Agents via Certain Answers*. [arXiv:2612.24625](https://arxiv.org/abs/2612.24625) — Artículo: **CC BY 4.0**; repositorio `EonHao/CertMem`: **MIT License**.
- Liang, Y., Meng, L., & Ni, S. (2026). *When Useful Experience Fails Silently: Applicability Boundaries and Selective Adaptation of Agent Memory in Evolving Environments*. [arXiv:2612.38409](https://arxiv.org/abs/2612.38409) — Licencia del artículo: **arXiv non-exclusive license to distribute 1.0** (solo referencia bibliográfica; implementación 100 % propia bajo MIT).
- Iscan, M. (2026). *Memory in the Last Place: Stored Records for Coding Agents with a Bounded Net Loss*. [arXiv:2612.41406](https://arxiv.org/abs/2612.41406) — Licencia del artículo: **arXiv non-exclusive license to distribute 1.0** (solo referencia bibliográfica; implementación 100 % propia bajo MIT).
- Deng, M., Zhang, X., Wang, S., & Shen, C. (2026). *Cross-Carrier Composition Attacks: A Novel Attack Surface in Pluggable LLM Agent Harnesses*. [arXiv:2612.41397](https://arxiv.org/abs/2612.41397) — Licencia del artículo: **arXiv non-exclusive license to distribute 1.0** (solo referencia bibliográfica; implementación 100 % propia bajo MIT).
- JFrog Security Research (diciembre 2026). Aviso de seguridad sobre inyección en `chat_template` de GGUF y `Modelfile` de Ollama.
