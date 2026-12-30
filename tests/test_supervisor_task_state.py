"""Tests unitarios para app.supervisor.task_state (estado estructurado determinista).

Crédito: Lázaro López Paz, innovador, El Prat de Llobregat, Barcelona, España (con asistencia de IA)
ORCID: 0000-0001-8601-1963 — Licencia: MIT.
"""

import pytest

from app.supervisor.task_state import (
    StateTransitionError,
    StructuredTaskState,
    TaskStateRegistry,
    TaskStatus,
)


def test_valid_lifecycle_and_deterministic_trace():
    st = StructuredTaskState(
        task_id="T-001",
        kind="review_claims",
        project="ags-core",
        goal="Verificar afirmaciones sin respaldo",
        constraints=("solo_cpu", "sin_red"),
        created_at=1700000000.0,
    )
    assert st.status == TaskStatus.PENDING
    assert st.version == 1
    assert st.verify_trace() is True

    r1 = st.transition(TaskStatus.RUNNING, reason="worker_claimed", actor="w1", timestamp=1700000001.0)
    r2 = st.transition(TaskStatus.VALIDATING, reason="checks_complete", actor="w1", timestamp=1700000002.0)
    r3 = st.transition(
        TaskStatus.DONE,
        reason="validation_passed",
        actor="supervisor",
        artifact="reports/T-001.json",
        timestamp=1700000003.0,
    )

    assert r1.prev_hash == st.history[0].event_hash
    assert r2.prev_hash == r1.event_hash
    assert r3.prev_hash == r2.event_hash
    assert st.status == TaskStatus.DONE
    assert st.version == 4
    assert "reports/T-001.json" in st.artifacts
    assert st.verify_trace() is True

    # Reproducibilidad determinista con los mismos parámetros
    st_clone = StructuredTaskState(
        task_id="T-001",
        kind="review_claims",
        project="ags-core",
        goal="Verificar afirmaciones sin respaldo",
        constraints=("solo_cpu", "sin_red"),
        created_at=1700000000.0,
    )
    st_clone.transition(TaskStatus.RUNNING, reason="worker_claimed", actor="w1", timestamp=1700000001.0)
    st_clone.transition(TaskStatus.VALIDATING, reason="checks_complete", actor="w1", timestamp=1700000002.0)
    st_clone.transition(
        TaskStatus.DONE,
        reason="validation_passed",
        actor="supervisor",
        artifact="reports/T-001.json",
        timestamp=1700000003.0,
    )
    assert st_clone.head_hash == st.head_hash


def test_illegal_transitions_and_missing_reason_rejected():
    st = StructuredTaskState(task_id="T-002", kind="license_check", goal="Auditar licencias")
    assert st.can_transition(TaskStatus.DONE) is False
    with pytest.raises(StateTransitionError):
        st.transition(TaskStatus.DONE, reason="skip_running")

    with pytest.raises(StateTransitionError):
        st.transition(TaskStatus.RUNNING, reason="   ")

    st.transition(TaskStatus.RUNNING, reason="start")
    st.transition(TaskStatus.DONE, reason="ok")
    # DONE es terminal
    with pytest.raises(StateTransitionError):
        st.transition(TaskStatus.PENDING, reason="reopen_terminal")


def test_serialization_and_tamper_detection():
    st = StructuredTaskState(task_id="T-003", kind="missing_pieces", goal="Revisar piezas", created_at=100.0)
    st.transition(TaskStatus.RUNNING, reason="start", timestamp=101.0)
    st.transition(TaskStatus.ERROR, reason="io_error", timestamp=102.0)
    st.transition(TaskStatus.PENDING, reason="retry_scheduled", timestamp=103.0)

    payload = st.to_dict()
    restored = StructuredTaskState.from_dict(payload)
    assert restored.head_hash == st.head_hash
    assert restored.verify_trace() is True

    # Alterar un motivo en el historial rompe la cadena SHA-256
    tampered = st.to_dict()
    tampered["history"][1]["reason"] = "forged_reason"
    with pytest.raises(StateTransitionError):
        StructuredTaskState.from_dict(tampered)


def test_task_state_registry():
    reg = TaskStateRegistry()
    reg.create(task_id="A1", kind="review_claims", goal="G1")
    reg.create(task_id="A2", kind="license_check", goal="G2")
    with pytest.raises(StateTransitionError):
        reg.create(task_id="A1", kind="review_claims", goal="dup")

    reg.transition("A1", TaskStatus.RUNNING, reason="run")
    assert len(reg.list_by_status(TaskStatus.RUNNING)) == 1
    assert len(reg.list_by_status(TaskStatus.PENDING)) == 1
    assert reg.verify_all() == {"A1": True, "A2": True}
