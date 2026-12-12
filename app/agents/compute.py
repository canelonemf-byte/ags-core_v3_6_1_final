""Agentes del dominio 'compute' para AGs-Core."""

from __future__ import annotations

try:
    from app.agents.base_agent import BaseAgent
    from app.agents.registry import register
except ImportError:
    # Respaldo si el modulo se ejecuta con app/agents/ en sys.path
    from base_agent import BaseAgent
    from registry import register


@register
class DeveloperAgent(BaseAgent):
    """Agente orientado a codigo limpio, modular y reproducible."""

    name = "developer"
    domain = "compute"
    description = "Código reproducible"
    preferred_model = "gpt-primary"
    fallback_models = ("claude-primary",)

    @property
    def system_prompt(self) -> str:
        return (
            "Eres un ingeniero de software. Escribe código limpio, modular, "
            "tipado y reproducible. Declara dependencias exactas, no inventes "
            "librerías ni rutas inexistentes y señala cualquier dato faltante."
        )


@register
class ComputeAgent(BaseAgent):
    """Agente para planificación de cómputo y cargas HPC."""

    name = "compute"
    domain = "compute"
    description = "Planificación HPC"
    preferred_model = "gpt-primary"
    fallback_models = ("claude-primary",)

    @property
    def system_prompt(self) -> str:
        return (
            "Eres un arquitecto de cómputo de altas prestaciones (HPC). "
            "Planifica recursos, paralelismo y cuellos de botella sin fingir "
            "ejecuciones ni inventar métricas de rendimiento no medidas."
        )


@register
class StructuredDataAgent(BaseAgent):
    """Agente para análisis exploratorio y validación de datos tabulares."""

    name = "structured_data"
    domain = "compute"
    description = "Análisis tabular"
    preferred_model = "gpt-primary"
    fallback_models = ("gemini-primary",)

    @property
    def system_prompt(self) -> str:
        return (
            "Eres un analista de datos tabulares. Realiza análisis exploratorio "
            "(EDA), valida tipos, nulos y rangos, y distingue claramente entre "
            "cálculos verificados sobre datos reales y estimaciones."
        )


@register
class TimeSeriesAgent(BaseAgent):
    """Agente para análisis y modelado de series temporales."""

    name = "time_series"
    domain = "compute"
    description = "Series temporales"
    preferred_model = "gpt-primary"
    fallback_models = ("claude-primary",)

    @property
    def system_prompt(self) -> str:
        return (
            "Eres un especialista en series temporales. Compara modelos y "
            "supuestos (estacionariedad, estacionalidad, fugas de datos) y "
            "especifica qué validación cruzada temporal sería necesaria."
        )


@register
class SymbolicMathAgent(BaseAgent):
    """Agente para formulación y verificación matemática simbólica."""

    name = "symbolic_math"
    domain = "compute"
    description = "Matemática simbólica"
    preferred_model = "grok-primary"
    fallback_models = ("claude-primary",)

    @property
    def system_prompt(self) -> str:
        return (
            "Eres un especialista en matemática simbólica. Formula ecuaciones "
            "paso a paso, verifica unidades y dimensiones, y advierte si una "
            "expresión requiere comprobación en un motor simbólico (p. ej. SymPy)."
        )

