"""Tests unitarios para app.supervisor.memory_guard (fronteras + Memory in the Last Place).

Crédito: Lázaro López Paz, innovador, El Prat de Llobregat, Barcelona, España (con asistencia de IA)
ORCID: 0000-0001-8601-1963 — Licencia: MIT.
"""

import pytest

from app.supervisor.memory_guard import (
    ApplicabilityBoundary,
    BoundedMemoryRecord,
    BoundedMemoryStore,
    MemoryLastPlaceOrchestrator,
)


def test_applicability_boundary_detects_env_version_tags_and_expiry():
    boundary = ApplicabilityBoundary(
        required_env={"api_schema": "v2", "mode": "cpu"},
        version_ranges={"pydantic": ("2.0", "2.99")},
        required_tags=frozenset({"sqlite"}),
        forbidden_tags=frozenset({"deprecated"}),
        expires_at=2000.0,
    )

    valid_ctx = {
        "env": {"api_schema": "v2", "mode": "cpu"},
        "versions": {"pydantic": "2.10"},
        "tags": ["sqlite", "local"],
    }
    ok, reasons = boundary.evaluate(valid_ctx, now=1500.0)
    assert ok is True
    assert reasons == []

    # Cambio de una sola regla/versión: falla explícitamente (no en silencio)
    drifted_ctx = {
        "env": {"api_schema": "v3", "mode": "cpu"},
        "versions": {"pydantic": "3.0"},
        "tags": ["deprecated"],
    }
    ok2, reasons2 = boundary.evaluate(drifted_ctx, now=2500.0)
    assert ok2 is False
    assert any("env_mismatch:api_schema" in r for r in reasons2)
    assert any("version_above_max:pydantic" in r for r in reasons2)
    assert any("missing_tags:sqlite" in r for r in reasons2)
    assert any("forbidden_tags:deprecated" in r for r in reasons2)
    assert any("expired_at" in r for r in reasons2)


def test_selective_adaptation_updates_only_affected_boundary():
    rec = BoundedMemoryRecord(
        record_id="M-1",
        topic="sqlite_cleanup",
        content="Usar PRAGMA journal_mode=WAL",
        boundary=ApplicabilityBoundary(
            required_env={"api_schema": "v2", "os": "linux"},
            version_ranges={"python": ("3.10", "3.13")},
        ),
    )
    rec.adapt_selectively(
        env_updates={"api_schema": "v3"},
        reason="api_schema_migrated_to_v3",
    )
    assert rec.revision == 2
    assert rec.boundary.required_env == {"api_schema": "v3", "os": "linux"}
    assert rec.content == "Usar PRAGMA journal_mode=WAL"
    assert rec.adaptation_log[-1]["changed"] == {"required_env": ["api_schema"]}


def test_memory_in_the_last_place_skips_memory_when_baseline_passes():
    store = BoundedMemoryStore()
    store.put(
        BoundedMemoryRecord(
            record_id="M-bad",
            topic="coding",
            content="Consejo que rompería la solución",
            boundary=ApplicabilityBoundary(),
        )
    )
    orch = MemoryLastPlaceOrchestrator(store, max_loss_budget=2.0, memory_attempt_cost=1.0)

    def solver(task: str, memories):
        # Si recibiera la memoria mala fallaría; sin memoria resuelve bien
        return "BAD" if memories else "OK"

    outcome = orch.run(
        task="fix_parser",
        topic="coding",
        context={},
        solver=solver,
        validator=lambda r: r == "OK",
    )
    assert outcome.success is True
    assert outcome.used_memory is False
    assert outcome.attempts == 1
    assert outcome.spent_loss == 0.0
    assert outcome.result == "OK"


def test_memory_in_the_last_place_uses_only_valid_memory_and_bounds_loss():
    store = BoundedMemoryStore()
    store.put(
        BoundedMemoryRecord(
            record_id="M-stale",
            topic="api_fix",
            content="Usar argumento viejo legacy=True",
            boundary=ApplicabilityBoundary(required_env={"api_v": "1"}),
            confidence=0.99,
        )
    )
    store.put(
        BoundedMemoryRecord(
            record_id="M-valid",
            topic="api_fix",
            content="Usar argumento nuevo strict=True",
            boundary=ApplicabilityBoundary(required_env={"api_v": "2"}),
            confidence=0.80,
        )
    )

    orch = MemoryLastPlaceOrchestrator(store, max_loss_budget=2.0, memory_attempt_cost=1.0, max_memory_retries=2)

    def solver(task: str, memories):
        if any("strict=True" in m.content for m in memories):
            return "FIXED_V2"
        return "FAIL"

    outcome = orch.run(
        task="update_endpoint",
        topic="api_fix",
        context={"env": {"api_v": "2"}},
        solver=solver,
        validator=lambda r: r == "FIXED_V2",
    )
    assert outcome.success is True
    assert outcome.used_memory is True
    assert outcome.memory_ids_used == ("M-valid",)
    assert "M-stale" in outcome.rejected_memory_reasons
    assert outcome.attempts == 2
    assert outcome.spent_loss == 1.0


def test_memory_in_the_last_place_respects_max_loss_budget():
    store = BoundedMemoryStore()
    for idx in range(5):
        store.put(
            BoundedMemoryRecord(
                record_id=f"M-{idx}",
                topic="hard",
                content=f"hint {idx}",
                boundary=ApplicabilityBoundary(),
            )
        )

    orch = MemoryLastPlaceOrchestrator(store, max_loss_budget=1.5, memory_attempt_cost=0.75, max_memory_retries=5)
    outcome = orch.run(
        task="unsolvable",
        topic="hard",
        context={},
        solver=lambda t, m: "STILL_FAIL",
        validator=lambda r: r == "PASS",
    )
    assert outcome.success is False
    assert outcome.spent_loss == pytest.approx(1.5)
    assert outcome.attempts == 3  # 1 baseline + 2 memory retries (2 * 0.75 = 1.5)
    assert outcome.budget_exhausted is True
