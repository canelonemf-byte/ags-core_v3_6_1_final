"""Estado estructurado de tareas y trazabilidad determinista para el Supervisor AGs-Core.

Autoría y crédito obligatorio:
    Lázaro López Paz, innovador, El Prat de Llobregat, Barcelona, España (con asistencia de IA)
    ORCID: 0000-0001-8601-1963 — Sin afiliación institucional.
Licencia del código: MIT License.

Referencias científicas (implementación 100 % original bajo MIT, cero código copiado):
    - Turjo, A. B., Paul, S., & Haider, C. M. R. (2026). "State Tracking and Decision
      Reliability in Small Language Models: Evidence from Multi-Turn Graph Tasks".
      arXiv:2612.21021 (licencia del artículo: CC BY 4.0).
    - AgentEcho: "More Agents, More Echo: Why LLM Multi-Agent Systems Overlook What Only
      One Agent Knows". arXiv:2612.24280 (artículo: CC BY 4.0; código referencia: MIT).
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskStatus(str, Enum):
    """Estados canónicos válidos para una tarea supervisada."""

    PENDING = "pending"
    SPLIT = "split"
    RUNNING = "running"
    VALIDATING = "validating"
    BLOCKED = "blocked"
    DONE = "done"
    ERROR = "error"
    CANCELLED = "cancelled"


ALLOWED_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.PENDING: frozenset({
        TaskStatus.RUNNING,
        TaskStatus.SPLIT,
        TaskStatus.BLOCKED,
        TaskStatus.CANCELLED,
    }),
    TaskStatus.SPLIT: frozenset({
        TaskStatus.DONE,
        TaskStatus.ERROR,
        TaskStatus.CANCELLED,
    }),
    TaskStatus.RUNNING: frozenset({
        TaskStatus.VALIDATING,
        TaskStatus.DONE,
        TaskStatus.ERROR,
        TaskStatus.BLOCKED,
        TaskStatus.PENDING,
    }),
    TaskStatus.VALIDATING: frozenset({
        TaskStatus.DONE,
        TaskStatus.ERROR,
        TaskStatus.PENDING,
    }),
    TaskStatus.BLOCKED: frozenset({
        TaskStatus.PENDING,
        TaskStatus.ERROR,
        TaskStatus.CANCELLED,
    }),
    TaskStatus.ERROR: frozenset({
        TaskStatus.PENDING,
        TaskStatus.CANCELLED,
    }),
    TaskStatus.DONE: frozenset(),
    TaskStatus.CANCELLED: frozenset(),
}

GENESIS_HASH = "0" * 64


class StateTransitionError(ValueError):
    """Se lanza cuando se intenta una transición de estado ilegal o un esquema inválido."""


def _canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_transition_hash(
    *,
    task_id: str,
    step_index: int,
    from_status: str | None,
    to_status: str,
    reason: str,
    actor: str,
    timestamp: float,
    prev_hash: str,
    metadata_patch: dict[str, Any],
) -> str:
    """Calcula un hash SHA-256 determinista para encadenar la traza de transiciones."""
    body = _canonical_json(
        {
            "task_id": task_id,
            "step_index": step_index,
            "from_status": from_status,
            "to_status": to_status,
            "reason": reason,
            "actor": actor,
            "timestamp": round(float(timestamp), 6),
            "prev_hash": prev_hash,
            "metadata_patch": metadata_patch,
        }
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class TransitionRecord:
    """Registro inmutable de una transición de estado encadenado por SHA-256."""

    step_index: int
    from_status: TaskStatus | None
    to_status: TaskStatus
    reason: str
    actor: str
    timestamp: float
    prev_hash: str
    event_hash: str
    metadata_patch: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "from_status": self.from_status.value if self.from_status else None,
            "to_status": self.to_status.value,
            "reason": self.reason,
            "actor": self.actor,
            "timestamp": self.timestamp,
            "prev_hash": self.prev_hash,
            "event_hash": self.event_hash,
            "metadata_patch": dict(self.metadata_patch),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TransitionRecord":
        from_raw = data.get("from_status")
        return cls(
            step_index=int(data["step_index"]),
            from_status=TaskStatus(from_raw) if from_raw is not None else None,
            to_status=TaskStatus(data["to_status"]),
            reason=str(data["reason"]),
            actor=str(data["actor"]),
            timestamp=float(data["timestamp"]),
            prev_hash=str(data["prev_hash"]),
            event_hash=str(data["event_hash"]),
            metadata_patch=dict(data.get("metadata_patch") or {}),
        )


class StructuredTaskState:
    """Esquema validado de estado de tarea con máquina de estados y traza verificable."""

    def __init__(
        self,
        *,
        task_id: str,
        kind: str,
        goal: str,
        project: str | None = None,
        initial_status: TaskStatus = TaskStatus.PENDING,
        constraints: tuple[str, ...] | list[str] = (),
        metadata: dict[str, Any] | None = None,
        actor: str = "supervisor",
        created_at: float | None = None,
    ) -> None:
        if not task_id or not isinstance(task_id, str):
            raise StateTransitionError("task_id debe ser una cadena no vacía")
        if not kind or not isinstance(kind, str):
            raise StateTransitionError("kind debe ser una cadena no vacía")
        if not goal or not isinstance(goal, str):
            raise StateTransitionError("goal debe ser una cadena no vacía")
        if not isinstance(initial_status, TaskStatus):
            initial_status = TaskStatus(initial_status)

        ts = round(float(created_at if created_at is not None else time.time()), 6)
        self.task_id: str = task_id
        self.kind: str = kind
        self.project: str | None = project
        self.goal: str = goal
        self.constraints: tuple[str, ...] = tuple(str(c) for c in constraints)
        self.artifacts: list[str] = []
        self.metadata: dict[str, Any] = dict(metadata or {})
        self.status: TaskStatus = initial_status
        self.version: int = 1

        genesis_event_hash = compute_transition_hash(
            task_id=self.task_id,
            step_index=0,
            from_status=None,
            to_status=initial_status.value,
            reason="init",
            actor=actor,
            timestamp=ts,
            prev_hash=GENESIS_HASH,
            metadata_patch=dict(self.metadata),
        )
        self._history: list[TransitionRecord] = [
            TransitionRecord(
                step_index=0,
                from_status=None,
                to_status=initial_status,
                reason="init",
                actor=actor,
                timestamp=ts,
                prev_hash=GENESIS_HASH,
                event_hash=genesis_event_hash,
                metadata_patch=dict(self.metadata),
            )
        ]

    @property
    def history(self) -> tuple[TransitionRecord, ...]:
        return tuple(self._history)

    @property
    def head_hash(self) -> str:
        return self._history[-1].event_hash

    def can_transition(self, to_status: TaskStatus | str) -> bool:
        target = to_status if isinstance(to_status, TaskStatus) else TaskStatus(to_status)
        return target in ALLOWED_TRANSITIONS[self.status]

    def transition(
        self,
        to_status: TaskStatus | str,
        *,
        reason: str,
        actor: str = "supervisor",
        metadata_patch: dict[str, Any] | None = None,
        artifact: str | None = None,
        timestamp: float | None = None,
    ) -> TransitionRecord:
        """Ejecuta una transición validada y añade un eslabón determinista a la traza."""
        if not reason or not reason.strip():
            raise StateTransitionError("Toda transición requiere un motivo explícito (reason)")
        target = to_status if isinstance(to_status, TaskStatus) else TaskStatus(to_status)
        if target not in ALLOWED_TRANSITIONS[self.status]:
            raise StateTransitionError(
                f"Transición no permitida para tarea {self.task_id}: "
                f"{self.status.value} -> {target.value}"
            )

        patch = dict(metadata_patch or {})
        if artifact:
            self.artifacts.append(str(artifact))
            patch.setdefault("artifact", str(artifact))

        ts = round(float(timestamp if timestamp is not None else time.time()), 6)
        prev = self._history[-1]
        step_idx = prev.step_index + 1
        event_hash = compute_transition_hash(
            task_id=self.task_id,
            step_index=step_idx,
            from_status=self.status.value,
            to_status=target.value,
            reason=reason.strip(),
            actor=actor,
            timestamp=ts,
            prev_hash=prev.event_hash,
            metadata_patch=patch,
        )
        record = TransitionRecord(
            step_index=step_idx,
            from_status=self.status,
            to_status=target,
            reason=reason.strip(),
            actor=actor,
            timestamp=ts,
            prev_hash=prev.event_hash,
            event_hash=event_hash,
            metadata_patch=patch,
        )
        self.status = target
        self.version += 1
        self.metadata.update(patch)
        self._history.append(record)
        return record

    def verify_trace(self) -> bool:
        """Verifica la cadena SHA-256 completa y la legalidad de cada transición."""
        if not self._history:
            return False
        expected_prev = GENESIS_HASH
        for idx, rec in enumerate(self._history):
            if rec.step_index != idx:
                return False
            if rec.prev_hash != expected_prev:
                return False
            if idx == 0:
                if rec.from_status is not None:
                    return False
            else:
                prev_status = self._history[idx - 1].to_status
                if rec.from_status != prev_status:
                    return False
                if rec.to_status not in ALLOWED_TRANSITIONS[prev_status]:
                    return False
            recomputed = compute_transition_hash(
                task_id=self.task_id,
                step_index=rec.step_index,
                from_status=rec.from_status.value if rec.from_status else None,
                to_status=rec.to_status.value,
                reason=rec.reason,
                actor=rec.actor,
                timestamp=rec.timestamp,
                prev_hash=rec.prev_hash,
                metadata_patch=rec.metadata_patch,
            )
            if recomputed != rec.event_hash:
                return False
            expected_prev = rec.event_hash
        return self._history[-1].to_status == self.status and len(self._history) == self.version

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "kind": self.kind,
            "project": self.project,
            "goal": self.goal,
            "constraints": list(self.constraints),
            "artifacts": list(self.artifacts),
            "metadata": dict(self.metadata),
            "status": self.status.value,
            "version": self.version,
            "head_hash": self.head_hash,
            "history": [rec.to_dict() for rec in self._history],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StructuredTaskState":
        history = [TransitionRecord.from_dict(item) for item in data["history"]]
        if not history:
            raise StateTransitionError("El historial de estado no puede estar vacío")
        obj = cls.__new__(cls)
        obj.task_id = str(data["task_id"])
        obj.kind = str(data["kind"])
        obj.project = data.get("project")
        obj.goal = str(data["goal"])
        obj.constraints = tuple(str(c) for c in data.get("constraints", ()))
        obj.artifacts = [str(a) for a in data.get("artifacts", ())]
        obj.metadata = dict(data.get("metadata") or {})
        obj.status = TaskStatus(data["status"])
        obj.version = int(data["version"])
        obj._history = history
        if not obj.verify_trace():
            raise StateTransitionError(f"Traza corrupta o inválida al restaurar tarea {obj.task_id}")
        return obj


class TaskStateRegistry:
    """Registro seguro entre hilos de estados estructurados de tareas del Supervisor."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._states: dict[str, StructuredTaskState] = {}

    def register(self, state: StructuredTaskState) -> StructuredTaskState:
        with self._lock:
            if state.task_id in self._states:
                raise StateTransitionError(f"La tarea {state.task_id} ya está registrada")
            self._states[state.task_id] = state
            return state

    def create(self, **kwargs: Any) -> StructuredTaskState:
        state = StructuredTaskState(**kwargs)
        return self.register(state)

    def get(self, task_id: str) -> StructuredTaskState | None:
        with self._lock:
            return self._states.get(task_id)

    def transition(self, task_id: str, to_status: TaskStatus | str, **kwargs: Any) -> TransitionRecord:
        with self._lock:
            state = self._states.get(task_id)
            if state is None:
                raise StateTransitionError(f"Tarea desconocida: {task_id}")
            return state.transition(to_status, **kwargs)

    def list_by_status(self, status: TaskStatus | str) -> list[StructuredTaskState]:
        target = status if isinstance(status, TaskStatus) else TaskStatus(status)
        with self._lock:
            return [s for s in self._states.values() if s.status == target]

    def verify_all(self) -> dict[str, bool]:
        with self._lock:
            return {tid: st.verify_trace() for tid, st in self._states.items()}
