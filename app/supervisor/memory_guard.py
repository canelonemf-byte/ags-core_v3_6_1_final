"""Memoria con fronteras de aplicabilidad y estrategia 'Memory in the Last Place'.

Autoría y crédito obligatorio:
    Lázaro López Paz, innovador, El Prat de Llobregat, Barcelona, España (con asistencia de IA)
    ORCID: 0000-0001-8601-1963 — Sin afiliación institucional.
Licencia del código: MIT License.

Referencias científicas (implementación 100 % original bajo MIT, cero código copiado):
    - Liang, Y., Meng, L., & Ni, S. (2026). "When Useful Experience Fails Silently:
      Applicability Boundaries and Selective Adaptation of Agent Memory in Evolving
      Environments". arXiv:2612.38409 (licencia arXiv no exclusiva 1.0).
    - Iscan, M. (2026). "Memory in the Last Place: Stored Records for Coding Agents with
      a Bounded Net Loss". arXiv:2612.41406 (licencia arXiv no exclusiva 1.0).
    - CertMem: "CertMem: Towards Reliable Long-Term Memory for LLM Agents via Certain
      Answers". arXiv:2612.24625 (artículo: CC BY 4.0; código referencia: MIT).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


def _parse_version(raw: str) -> tuple[int, ...]:
    parts: list[int] = []
    for token in str(raw).strip().split("."):
        digits = "".join(ch for ch in token if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


@dataclass
class ApplicabilityBoundary:
    """Condiciones explícitas bajo las cuales un registro de memoria sigue siendo válido."""

    required_env: dict[str, Any] = field(default_factory=dict)
    version_ranges: dict[str, tuple[str | None, str | None]] = field(default_factory=dict)
    required_tags: frozenset[str] = field(default_factory=frozenset)
    forbidden_tags: frozenset[str] = field(default_factory=frozenset)
    expires_at: float | None = None

    def evaluate(
        self,
        context: dict[str, Any],
        *,
        now: float | None = None,
    ) -> tuple[bool, list[str]]:
        """Evalúa si la memoria aplica al contexto actual y detalla cualquier ruptura."""
        reasons: list[str] = []
        current_time = time.time() if now is None else float(now)

        if self.expires_at is not None and current_time > self.expires_at:
            reasons.append(f"expired_at:{self.expires_at}")

        env = context.get("env", context)
        for key, expected in self.required_env.items():
            actual = env.get(key)
            if actual != expected:
                reasons.append(f"env_mismatch:{key}:expected={expected!r},actual={actual!r}")

        versions = context.get("versions", {})
        for pkg, (min_v, max_v) in self.version_ranges.items():
            actual_v = versions.get(pkg)
            if actual_v is None:
                reasons.append(f"version_missing:{pkg}")
                continue
            parsed = _parse_version(str(actual_v))
            if min_v is not None and parsed < _parse_version(min_v):
                reasons.append(f"version_below_min:{pkg}:{actual_v}<{min_v}")
            if max_v is not None and parsed > _parse_version(max_v):
                reasons.append(f"version_above_max:{pkg}:{actual_v}>{max_v}")

        tags = frozenset(str(t) for t in context.get("tags", ()))
        missing_tags = self.required_tags - tags
        if missing_tags:
            reasons.append(f"missing_tags:{','.join(sorted(missing_tags))}")
        blocked_tags = self.forbidden_tags & tags
        if blocked_tags:
            reasons.append(f"forbidden_tags:{','.join(sorted(blocked_tags))}")

        return (len(reasons) == 0), reasons


@dataclass
class BoundedMemoryRecord:
    """Registro de memoria con frontera explícita y soporte para adaptación selectiva."""

    record_id: str
    topic: str
    content: str
    boundary: ApplicabilityBoundary = field(default_factory=ApplicabilityBoundary)
    confidence: float = 1.0
    revision: int = 1
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    adaptation_log: list[dict[str, Any]] = field(default_factory=list)

    def is_applicable(
        self,
        context: dict[str, Any],
        *,
        now: float | None = None,
    ) -> tuple[bool, list[str]]:
        return self.boundary.evaluate(context, now=now)

    def adapt_selectively(
        self,
        *,
        new_content: str | None = None,
        env_updates: dict[str, Any] | None = None,
        version_updates: dict[str, tuple[str | None, str | None]] | None = None,
        expires_at: float | None = None,
        reason: str = "selective_adaptation",
    ) -> None:
        """Actualiza solo la parte afectada de la memoria o su frontera sin borrar el resto."""
        changed: dict[str, Any] = {}
        if new_content is not None and new_content != self.content:
            changed["content"] = True
            self.content = new_content
        if env_updates:
            self.boundary.required_env.update(env_updates)
            changed["required_env"] = sorted(env_updates.keys())
        if version_updates:
            self.boundary.version_ranges.update(version_updates)
            changed["version_ranges"] = sorted(version_updates.keys())
        if expires_at is not None:
            self.boundary.expires_at = expires_at
            changed["expires_at"] = expires_at

        self.revision += 1
        self.updated_at = time.time()
        self.adaptation_log.append(
            {
                "revision": self.revision,
                "reason": reason,
                "changed": changed,
                "timestamp": self.updated_at,
            }
        )


@dataclass
class RetrievalReport:
    """Resultado de consulta de memoria separando registros válidos y descartados."""

    applicable: list[BoundedMemoryRecord]
    rejected: dict[str, list[str]]


class BoundedMemoryStore:
    """Almacén de memorias con evaluación obligatoria de fronteras de aplicabilidad."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._records: dict[str, BoundedMemoryRecord] = {}

    def put(self, record: BoundedMemoryRecord) -> BoundedMemoryRecord:
        with self._lock:
            self._records[record.record_id] = record
            return record

    def get(self, record_id: str) -> BoundedMemoryRecord | None:
        with self._lock:
            return self._records.get(record_id)

    def query(
        self,
        *,
        topic: str | None = None,
        context: dict[str, Any] | None = None,
        limit: int = 5,
        now: float | None = None,
    ) -> RetrievalReport:
        ctx = context or {}
        applicable: list[BoundedMemoryRecord] = []
        rejected: dict[str, list[str]] = {}
        with self._lock:
            candidates = list(self._records.values())

        for rec in candidates:
            if topic is not None and rec.topic != topic:
                continue
            ok, reasons = rec.is_applicable(ctx, now=now)
            if ok:
                applicable.append(rec)
            else:
                rejected[rec.record_id] = reasons

        applicable.sort(key=lambda r: (-r.confidence, -r.updated_at, r.record_id))
        return RetrievalReport(applicable=applicable[: max(0, limit)], rejected=rejected)


@dataclass
class ExecutionOutcome(Generic[T]):
    """Resultado auditado de la ejecución 'Memory in the Last Place'."""

    success: bool
    result: T | None
    used_memory: bool
    memory_ids_used: tuple[str, ...]
    rejected_memory_reasons: dict[str, list[str]]
    attempts: int
    spent_loss: float
    max_loss_budget: float
    budget_exhausted: bool
    trace: list[str] = field(default_factory=list)


class MemoryLastPlaceOrchestrator:
    """Ejecuta primero sin memoria y recurre a ella solo si falla la validación, bajo presupuesto.

    Garantiza que una memoria irrelevante o caduca nunca degrade una tarea que el agente ya
    resuelve correctamente por sí solo, y acota la pérdida neta máxima en los reintentos.
    """

    def __init__(
        self,
        store: BoundedMemoryStore,
        *,
        max_loss_budget: float = 2.0,
        memory_attempt_cost: float = 1.0,
        max_memory_retries: int = 2,
    ) -> None:
        if max_loss_budget < 0:
            raise ValueError("max_loss_budget debe ser >= 0")
        if memory_attempt_cost <= 0:
            raise ValueError("memory_attempt_cost debe ser > 0")
        if max_memory_retries < 0:
            raise ValueError("max_memory_retries debe ser >= 0")
        self.store = store
        self.max_loss_budget = float(max_loss_budget)
        self.memory_attempt_cost = float(memory_attempt_cost)
        self.max_memory_retries = int(max_memory_retries)

    def run(
        self,
        *,
        task: str,
        topic: str,
        context: dict[str, Any],
        solver: Callable[[str, tuple[BoundedMemoryRecord, ...]], T],
        validator: Callable[[T], bool],
        memory_limit: int = 3,
        now: float | None = None,
    ) -> ExecutionOutcome[T]:
        trace: list[str] = []

        # 1. Primer intento: SIEMPRE sin memoria.
        trace.append("attempt_0:no_memory")
        baseline_result = solver(task, ())
        if validator(baseline_result):
            trace.append("attempt_0:validated_ok")
            return ExecutionOutcome(
                success=True,
                result=baseline_result,
                used_memory=False,
                memory_ids_used=(),
                rejected_memory_reasons={},
                attempts=1,
                spent_loss=0.0,
                max_loss_budget=self.max_loss_budget,
                budget_exhausted=False,
                trace=trace,
            )

        trace.append("attempt_0:validation_failed")
        report = self.store.query(topic=topic, context=context, limit=memory_limit, now=now)
        if not report.applicable:
            trace.append("memory_fallback:no_applicable_records")
            return ExecutionOutcome(
                success=False,
                result=baseline_result,
                used_memory=False,
                memory_ids_used=(),
                rejected_memory_reasons=report.rejected,
                attempts=1,
                spent_loss=0.0,
                max_loss_budget=self.max_loss_budget,
                budget_exhausted=False,
                trace=trace,
            )

        # 2. Último recurso: reintentar con memoria válida respetando presupuesto acotado.
        attempts = 1
        spent_loss = 0.0
        last_result: T = baseline_result
        used_ids: list[str] = []
        budget_exhausted = False

        for retry_idx in range(1, self.max_memory_retries + 1):
            if spent_loss + self.memory_attempt_cost > self.max_loss_budget + 1e-12:
                budget_exhausted = True
                trace.append(f"retry_{retry_idx}:budget_exhausted")
                break

            batch = tuple(report.applicable[:retry_idx]) if retry_idx < len(report.applicable) else tuple(report.applicable)
            used_ids = [r.record_id for r in batch]
            trace.append(f"retry_{retry_idx}:with_memory:{','.join(used_ids)}")

            attempts += 1
            spent_loss += self.memory_attempt_cost
            last_result = solver(task, batch)
            if validator(last_result):
                trace.append(f"retry_{retry_idx}:validated_ok")
                return ExecutionOutcome(
                    success=True,
                    result=last_result,
                    used_memory=True,
                    memory_ids_used=tuple(used_ids),
                    rejected_memory_reasons=report.rejected,
                    attempts=attempts,
                    spent_loss=spent_loss,
                    max_loss_budget=self.max_loss_budget,
                    budget_exhausted=False,
                    trace=trace,
                )
            trace.append(f"retry_{retry_idx}:validation_failed")
            if retry_idx >= len(report.applicable):
                break

        if not budget_exhausted and spent_loss + self.memory_attempt_cost > self.max_loss_budget + 1e-12:
            budget_exhausted = True

        return ExecutionOutcome(
            success=False,
            result=last_result,
            used_memory=bool(used_ids),
            memory_ids_used=tuple(used_ids),
            rejected_memory_reasons=report.rejected,
            attempts=attempts,
            spent_loss=spent_loss,
            max_loss_budget=self.max_loss_budget,
            budget_exhausted=budget_exhausted,
            trace=trace,
        )
