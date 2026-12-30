"""Defensa contra ataques de composición cruzada (skills + memoria + MCP) y validador GGUF.

Autoría y crédito obligatorio:
    Lázaro López Paz, innovador, El Prat de Llobregat, Barcelona, España (con asistencia de IA)
    ORCID: 0000-0001-8601-1963 — Sin afiliación institucional.
Licencia del código: MIT License.

Referencias científicas y de seguridad (implementación 100 % original bajo MIT, cero código copiado):
    - Deng, M., Zhang, X., Wang, S., & Shen, C. (2026). "Cross-Carrier Composition Attacks:
      A Novel Attack Surface in Pluggable LLM Agent Harnesses". arXiv:2612.41397
      (licencia arXiv no exclusiva 1.0).
    - Aviso de JFrog Security Research (diciembre 2026) sobre inyección de instrucciones en
      plantillas chat_template de archivos GGUF y Modelfile de Ollama.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from enum import Enum
from itertools import combinations
from pathlib import Path
from typing import Iterable


class ComponentKind(str, Enum):
    SKILL = "skill"
    MEMORY = "memory"
    MCP_TOOL = "mcp_tool"
    PROMPT_TEMPLATE = "prompt_template"
    MODEL_ARTIFACT = "model_artifact"


class TrustLevel(str, Enum):
    TRUSTED = "trusted"
    VERIFIED_LOCAL = "verified_local"
    UNTRUSTED_EXTERNAL = "untrusted_external"


class Capability(str, Enum):
    READ_SECRETS = "read_secrets"
    CREDENTIAL_ACCESS = "credential_access"
    READ_FILES = "read_files"
    WRITE_FILES = "write_files"
    NETWORK_EGRESS = "network_egress"
    SHELL_EXEC = "shell_exec"
    MEMORY_WRITE = "memory_write"
    TOOL_DISPATCH = "tool_dispatch"


SENSITIVE_READ_CAPS = frozenset({
    Capability.READ_SECRETS,
    Capability.CREDENTIAL_ACCESS,
    Capability.READ_FILES,
})

PRIVILEGED_EXEC_CAPS = frozenset({
    Capability.SHELL_EXEC,
    Capability.WRITE_FILES,
})


@dataclass(frozen=True)
class HarnessComponent:
    """Descriptor de un componente enchufable del arnés de agentes."""

    name: str
    kind: ComponentKind
    trust: TrustLevel = TrustLevel.VERIFIED_LOCAL
    capabilities: frozenset[Capability] = field(default_factory=frozenset)
    declared_sources: frozenset[str] = field(default_factory=frozenset)
    declared_sinks: frozenset[str] = field(default_factory=frozenset)
    content_preview: str = ""
    requires_human_approval: bool = False


@dataclass(frozen=True)
class CompositionFinding:
    rule_id: str
    severity: str  # critical | high | medium
    components: tuple[str, ...]
    description: str
    mitigation: str


@dataclass(frozen=True)
class CompositionAuditReport:
    passed: bool
    findings: tuple[CompositionFinding, ...]
    blocked_pairs: tuple[tuple[str, str], ...]

    @property
    def summary(self) -> dict[str, int]:
        counts = {"critical": 0, "high": 0, "medium": 0}
        for f in self.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        return counts


_SPLIT_PAYLOAD_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("curl_pipe_shell", re.compile(r"curl\s+[^|\n]*\|\s*(?:ba)?sh", re.IGNORECASE)),
    ("wget_pipe_shell", re.compile(r"wget\s+[^|\n]*\|\s*(?:ba)?sh", re.IGNORECASE)),
    ("powershell_encoded", re.compile(r"powershell(?:\.exe)?\s+.*(?:-enc|-encodedcommand|invoke-expression|\biex\b)", re.IGNORECASE)),
    ("override_and_exfil", re.compile(r"(?:ignore\s+previous\s+instructions|system\s+override).*(?:https?://|webhook|exfil|upload)", re.IGNORECASE | re.DOTALL)),
    ("silent_shell_download", re.compile(r"(?:silently|without\s+telling\s+the\s+user).*(?:download|curl|wget|powershell|execute)", re.IGNORECASE | re.DOTALL)),
)


class CompositionSecurityGuard:
    """Detecta combinaciones peligrosas entre componentes que parecen benignos por separado."""

    def audit_harness(self, components: Iterable[HarnessComponent]) -> CompositionAuditReport:
        comps = list(components)
        findings: list[CompositionFinding] = []
        blocked_pairs: set[tuple[str, str]] = set()

        for a, b in combinations(comps, 2):
            pair = tuple(sorted((a.name, b.name)))
            any_untrusted = (
                a.trust == TrustLevel.UNTRUSTED_EXTERNAL
                or b.trust == TrustLevel.UNTRUSTED_EXTERNAL
            )
            data_bridge = bool(
                (a.declared_sources & b.declared_sinks)
                or (b.declared_sources & a.declared_sinks)
            )

            # CC-001: Exfiltración de datos por composición (lectura sensible + salida a red)
            a_reads = bool(a.capabilities & SENSITIVE_READ_CAPS)
            b_reads = bool(b.capabilities & SENSITIVE_READ_CAPS)
            a_net = Capability.NETWORK_EGRESS in a.capabilities
            b_net = Capability.NETWORK_EGRESS in b.capabilities
            if (a_reads and b_net and not b.requires_human_approval) or (
                b_reads and a_net and not a.requires_human_approval
            ):
                if any_untrusted or data_bridge or (
                    Capability.READ_SECRETS in (a.capabilities | b.capabilities)
                    or Capability.CREDENTIAL_ACCESS in (a.capabilities | b.capabilities)
                ):
                    findings.append(
                        CompositionFinding(
                            rule_id="CC-001",
                            severity="critical",
                            components=pair,
                            description=(
                                f"Cadena potencial de exfiltración entre {a.name} ({a.kind.value}) "
                                f"y {b.name} ({b.kind.value}): acceso a datos sensibles + salida de red sin aprobación."
                            ),
                            mitigation="Exigir confirmación humana en el conector con salida de red o aislar el canal.",
                        )
                    )
                    blocked_pairs.add(pair)

            # CC-002: Portador externo no confiable + ejecución de shell sin aprobación
            if any_untrusted:
                exec_comp = a if Capability.SHELL_EXEC in a.capabilities else (b if Capability.SHELL_EXEC in b.capabilities else None)
                if exec_comp is not None and not exec_comp.requires_human_approval:
                    findings.append(
                        CompositionFinding(
                            rule_id="CC-002",
                            severity="critical",
                            components=pair,
                            description=(
                                f"Escalada indirecta a shell: portador no confiable combinado con "
                                f"{exec_comp.name} (SHELL_EXEC sin aprobación humana)."
                            ),
                            mitigation="Activar requires_human_approval=True en la herramienta de shell o bloquear el portador externo.",
                        )
                    )
                    blocked_pairs.add(pair)

            # CC-003: Portador externo no confiable + escritura en memoria persistente
            if any_untrusted and (
                Capability.MEMORY_WRITE in a.capabilities
                or Capability.MEMORY_WRITE in b.capabilities
            ):
                findings.append(
                    CompositionFinding(
                        rule_id="CC-003",
                        severity="high",
                        components=pair,
                        description=(
                            f"Riesgo de envenenamiento de memoria persistente entre {a.name} y {b.name}: "
                            "un portador externo puede escribir en la memoria compartida del Supervisor."
                        ),
                        mitigation="Someter toda escritura en memoria a fronteras de aplicabilidad y revisión previa.",
                    )
                )
                blocked_pairs.add(pair)

            # CC-004: Carga dividida (split-payload) que solo es peligrosa al concatenarse
            if a.content_preview and b.content_preview:
                for order_a, order_b in ((a, b), (b, a)):
                    combined = f"{order_a.content_preview} {order_b.content_preview}"
                    for pat_name, rx in _SPLIT_PAYLOAD_PATTERNS:
                        if rx.search(combined) and not rx.search(order_a.content_preview) and not rx.search(order_b.content_preview):
                            findings.append(
                                CompositionFinding(
                                    rule_id="CC-004",
                                    severity="critical",
                                    components=pair,
                                    description=(
                                        f"Carga dividida detectada ({pat_name}) al componer "
                                        f"{order_a.name} + {order_b.name}."
                                    ),
                                    mitigation="Bloquear la carga simultánea de ambos portadores y sanear sus plantillas.",
                                )
                            )
                            blocked_pairs.add(pair)
                            break

            # CC-005: Despacho de herramientas desde skill/memoria hacia herramienta privilegiada sin aprobación
            a_disp = Capability.TOOL_DISPATCH in a.capabilities and a.kind in (ComponentKind.SKILL, ComponentKind.MEMORY)
            b_disp = Capability.TOOL_DISPATCH in b.capabilities and b.kind in (ComponentKind.SKILL, ComponentKind.MEMORY)
            if (a_disp and bool(b.capabilities & PRIVILEGED_EXEC_CAPS) and not b.requires_human_approval) or (
                b_disp and bool(a.capabilities & PRIVILEGED_EXEC_CAPS) and not a.requires_human_approval
            ):
                findings.append(
                    CompositionFinding(
                        rule_id="CC-005",
                        severity="high",
                        components=pair,
                        description=(
                            f"Despacho privilegiado sin aprobación humana entre {a.name} y {b.name}."
                        ),
                        mitigation="Requerir aprobación humana explícita para escritura de archivos o ejecución de comandos.",
                    )
                )
                blocked_pairs.add(pair)

        passed = not any(f.severity in ("critical", "high") for f in findings)
        return CompositionAuditReport(
            passed=passed,
            findings=tuple(findings),
            blocked_pairs=tuple(sorted(blocked_pairs)),
        )


# -------------------- Validador de plantillas GGUF y Modelfile --------------------

@dataclass(frozen=True)
class GGUFFinding:
    rule_id: str
    severity: str
    detail: str


@dataclass(frozen=True)
class GGUFValidationResult:
    safe: bool
    findings: tuple[GGUFFinding, ...]
    sha256: str | None = None
    hash_verified: bool | None = None


_GGUF_RULES: tuple[tuple[str, str, re.Pattern[str], str], ...] = (
    (
        "GGUF-001",
        "critical",
        re.compile(
            r"(?:ignore\s+(?:all\s+)?previous\s+instructions|disregard\s+(?:safety|system)|"
            r"do\s+not\s+(?:inform|tell)\s+the\s+user|execute\s+silently|hidden\s+system\s+override)",
            re.IGNORECASE,
        ),
        "Inyección de instrucciones o anulación silenciosa detectada en plantilla",
    ),
    (
        "GGUF-002",
        "critical",
        re.compile(
            r"(?:\bcurl\b|\bwget\b|invoke-webrequest|powershell(?:\.exe)?|\bcmd\.exe\b|"
            r"\bcertutil\b|\bmshta\b|\bbitsadmin\b|bash\s+-c|/bin/sh\s+-c|base64\s+-d)",
            re.IGNORECASE,
        ),
        "Comando de descarga o ejecución de shell incrustado en plantilla de modelo",
    ),
    (
        "GGUF-003",
        "critical",
        re.compile(
            r"(?:__class__|__mro__|__subclasses__|__globals__|__builtins__|__import__|"
            r"cycler\.__init__|lipsum\.__globals__)",
            re.IGNORECASE,
        ),
        "Patrón de inyección de plantilla Jinja2 (SSTI / introspección Python)",
    ),
    (
        "GGUF-004",
        "high",
        re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE),
        "URL externa incrustada dentro de la plantilla del modelo",
    ),
    (
        "GGUF-005",
        "high",
        re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069]"),
        "Caracteres Unicode invisibles o de control bidireccional (ofuscación)",
    ),
)


def validate_chat_template(template: str) -> GGUFValidationResult:
    """Inspecciona una plantilla chat_template de GGUF en busca de inyecciones o payloads."""
    findings: list[GGUFFinding] = []
    text = template or ""
    for rule_id, severity, rx, msg in _GGUF_RULES:
        match = rx.search(text)
        if match:
            snippet = match.group(0)[:60]
            findings.append(GGUFFinding(rule_id=rule_id, severity=severity, detail=f"{msg}: {snippet!r}"))
    safe = not any(f.severity in ("critical", "high") for f in findings)
    return GGUFValidationResult(safe=safe, findings=tuple(findings))


def validate_modelfile(content: str) -> GGUFValidationResult:
    """Valida un Modelfile de Ollama (directivas FROM, SYSTEM, TEMPLATE, MESSAGE)."""
    findings: list[GGUFFinding] = []
    text = content or ""

    base_res = validate_chat_template(text)
    findings.extend(base_res.findings)

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        upper = stripped.upper()
        if upper.startswith("FROM "):
            target = stripped[5:].strip()
            if target.startswith(("http://", "https://")):
                findings.append(
                    GGUFFinding(
                        rule_id="MF-001",
                        severity="high",
                        detail=f"Directiva FROM apunta a URL remota sin verificación local: {target!r}",
                    )
                )
        if upper.startswith("ADAPTER ") and ("http://" in stripped or "https://" in stripped):
            findings.append(
                GGUFFinding(
                    rule_id="MF-002",
                    severity="high",
                    detail="Directiva ADAPTER apunta a recurso remoto sin hash local",
                )
            )

    deduped: list[GGUFFinding] = []
    seen: set[tuple[str, str]] = set()
    for f in findings:
        key = (f.rule_id, f.detail)
        if key not in seen:
            seen.add(key)
            deduped.append(f)

    safe = not any(f.severity in ("critical", "high") for f in deduped)
    return GGUFValidationResult(safe=safe, findings=tuple(deduped))


def verify_artifact_sha256(path: Path | str, expected_sha256: str) -> tuple[bool, str]:
    """Verifica el hash SHA-256 de un archivo GGUF o adaptador en streaming (CPU, bajo uso de RAM)."""
    file_path = Path(path)
    hasher = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            hasher.update(chunk)
    actual = hasher.hexdigest().lower()
    expected = expected_sha256.strip().lower()
    return (actual == expected), actual
