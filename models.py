"""Modelos de dominio del explorador de árboles de tareas.

La estructura central es ``TaskNode``: un árbol jerárquico en el que cada nodo
conoce a sus hijos (``children``) y, de forma opcional, a su padre
(``parent``). Esa forma no lineal es la que hace que casi todas las
operaciones del proyecto se resuelvan de manera natural con recursividad.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal
import uuid

Status = Literal["pendiente", "en_progreso", "completado"]


@dataclass(frozen=True)
class StatusStyle:
    """Presentación asociada a cada estado de una tarea."""

    label: str
    color: str
    icon: str


STATUS_META: dict[str, StatusStyle] = {
    "pendiente": StatusStyle("Pendiente", "#94a3b8", "radio_button_unchecked"),
    "en_progreso": StatusStyle("En progreso", "#f59e0b", "autorenew"),
    "completado": StatusStyle("Completado", "#10b981", "check_circle"),
}

STATUS_OPTIONS: dict[str, str] = {key: meta.label for key, meta in STATUS_META.items()}


def new_id() -> str:
    """Identificador corto y único para un nodo."""
    return uuid.uuid4().hex[:8]


@dataclass
class TaskNode:
    """Nodo de un árbol de tareas o dependencias.

    Attributes:
        name: Nombre descriptivo de la tarea o módulo.
        own_duration_hours: Esfuerzo propio del nodo, sin contar sus hijos.
        own_cost: Costo directo del nodo, sin contar sus hijos.
        status: Estado actual dentro del flujo de trabajo.
        id: Identificador único.
        children: Nodos hijos. Es la arista que convierte al nodo en un árbol.
        parent: Referencia al padre (se excluye de la comparación y del repr).
    """

    name: str
    own_duration_hours: float = 0.0
    own_cost: float = 0.0
    status: Status = "pendiente"
    id: str = field(default_factory=new_id)
    children: list["TaskNode"] = field(default_factory=list)
    parent: "TaskNode | None" = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        self.own_duration_hours = max(0.0, float(self.own_duration_hours))
        self.own_cost = max(0.0, float(self.own_cost))
        if self.status not in STATUS_META:
            self.status = "pendiente"

    # ------------------------------------------------------------------
    # Operaciones estructurales (no recursivas: un solo nivel)
    # ------------------------------------------------------------------
    def add_child(self, child: "TaskNode") -> "TaskNode":
        """Enlaza un hijo al nodo actual y devuelve el hijo."""
        child.parent = self
        self.children.append(child)
        return child

    def remove_child(self, child: "TaskNode") -> None:
        """Desenlaza un hijo del nodo actual, si existe."""
        if child in self.children:
            self.children.remove(child)
            child.parent = None

    @property
    def is_leaf(self) -> bool:
        """``True`` si el nodo no tiene descendientes (caso base de la recursión)."""
        return not self.children


@dataclass
class TreeMetrics:
    """Resultado agregado de recorrer un subárbol de forma recursiva.

    Los valores se calculan para el nodo y todos sus descendientes, no solo
    para el nodo en sí.
    """

    total_duration: float
    total_cost: float
    node_count: int
    max_depth: int
    completion_ratio: float
    status_counts: dict[str, int] = field(default_factory=dict)


@dataclass
class RecursionTraceStep:
    """Un paso de la traza didáctica de una llamada recursiva."""

    depth: int
    node_name: str
    action: str  # "entrar" | "evaluar_hijo" | "retornar_parcial"
    partial_result: Any = None


# ----------------------------------------------------------------------
# Árboles de ejemplo precargados
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class SampleTree:
    """Metadatos de un árbol de demostración."""

    label: str
    description: str
    builder: Callable[[], TaskNode]


def _node(
    name: str,
    hours: float,
    cost: float,
    status: Status,
    children: tuple[TaskNode, ...] = (),
) -> TaskNode:
    node = TaskNode(name=name, own_duration_hours=hours, own_cost=cost, status=status)
    for child in children:
        node.add_child(child)
    return node


def build_microservice_tree() -> TaskNode:
    """Árbol de ejemplo: desarrollo de un microservicio de pagos."""
    return _node(
        "Microservicio de Pagos",
        12,
        1800,
        "en_progreso",
        (
            _node(
                "Diseño de API",
                6,
                900,
                "completado",
                (
                    _node("Contratos OpenAPI", 3, 450, "completado"),
                    _node("Versionado y errores", 3, 450, "completado"),
                ),
            ),
            _node(
                "Implementación",
                18,
                2400,
                "en_progreso",
                (
                    _node(
                        "Módulo de cobros",
                        10,
                        1500,
                        "en_progreso",
                        (_node("Integración con pasarela", 6, 900, "pendiente"),),
                    ),
                    _node("Webhooks", 5, 750, "completado"),
                    _node("Reintentos idempotentes", 3, 450, "pendiente"),
                ),
            ),
            _node(
                "Calidad",
                9,
                1200,
                "pendiente",
                (
                    _node("Pruebas de integración", 5, 650, "pendiente"),
                    _node("Carga y estrés", 4, 550, "pendiente"),
                ),
            ),
            _node(
                "Despliegue",
                4,
                600,
                "pendiente",
                (_node("Pipeline CI/CD", 4, 600, "pendiente"),),
            ),
        ),
    )


def build_event_tree() -> TaskNode:
    """Árbol de ejemplo: organización de un lanzamiento de producto."""
    return _node(
        "Lanzamiento de Producto",
        10,
        2500,
        "en_progreso",
        (
            _node(
                "Logística",
                16,
                2100,
                "completado",
                (
                    _node("Reserva del venue", 4, 900, "completado"),
                    _node("Equipamiento audiovisual", 6, 700, "completado"),
                    _node("Acreditaciones", 6, 500, "completado"),
                ),
            ),
            _node(
                "Marketing",
                22,
                3400,
                "en_progreso",
                (
                    _node("Campaña en redes", 8, 1200, "en_progreso"),
                    _node("Kit de prensa", 6, 800, "completado"),
                    _node("Landing de registro", 8, 1400, "en_progreso"),
                ),
            ),
            _node(
                "Contenido",
                14,
                1800,
                "pendiente",
                (
                    _node("Guion de la presentación", 6, 700, "pendiente"),
                    _node("Demostración en vivo", 8, 1100, "pendiente"),
                ),
            ),
            _node(
                "Operación del evento",
                12,
                1600,
                "pendiente",
                (
                    _node("Ensayo general", 5, 600, "pendiente"),
                    _node("Soporte en sitio", 7, 1000, "pendiente"),
                ),
            ),
        ),
    )


SAMPLES: dict[str, SampleTree] = {
    "microservicio": SampleTree(
        "Desarrollo de un Microservicio",
        "API de pagos con diseño, implementación, calidad y despliegue.",
        build_microservice_tree,
    ),
    "evento": SampleTree(
        "Lanzamiento de Producto",
        "Evento presencial con logística, marketing, contenido y operación.",
        build_event_tree,
    ),
}
