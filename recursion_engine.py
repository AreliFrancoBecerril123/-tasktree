"""Motor de operaciones recursivas sobre el árbol de tareas.

Todas las funciones de este módulo trabajan sobre una estructura no lineal
(``TaskNode``). Cada una sigue el mismo patrón:

* **Caso base**: el nodo es una hoja (``node.is_leaf``). No hay nada más que
  recorrer y se devuelve un valor concreto.
* **Caso recursivo**: el nodo tiene hijos. Se delega el mismo problema a cada
  hijo y se combinan los resultados al regresar de la pila de llamadas.

Las funciones son puras: no modifican el árbol salvo ``remove_node``, que se
incluye como utilidad estructural.
"""

from __future__ import annotations

import json
from typing import Any

from models import STATUS_META, RecursionTraceStep, TaskNode, TreeMetrics

TRACE_ACTION_LABELS = {
    "entrar": "entrar",
    "evaluar_hijo": "evaluar hijo",
    "retornar_parcial": "retornar parcial",
}


# ----------------------------------------------------------------------
# 1. Métricas agregadas del subárbol (post-orden con traza opcional)
# ----------------------------------------------------------------------
def calculate_tree_metrics(
    node: TaskNode,
    depth: int = 0,
    trace: list[RecursionTraceStep] | None = None,
) -> TreeMetrics:
    """Calcula duración, costo, nodos, profundidad y avance del subárbol.

    Se recorre en **post-orden**: primero se entra al nodo, luego se evalúa
    cada hijo de forma recursiva y, cuando los hijos ya devolvieron sus
    métricas, se combinan con los valores propios del nodo.

    Args:
        node: Raíz del subárbol a evaluar.
        depth: Profundidad de la llamada actual (solo para la traza).
        trace: Lista opcional donde se registran los pasos recursivos.

    Returns:
        ``TreeMetrics`` con los totales acumulados de todo el subárbol.
    """
    if trace is not None:
        trace.append(
            RecursionTraceStep(
                depth=depth,
                node_name=node.name,
                action="entrar",
                partial_result={"horas_propias": node.own_duration_hours},
            )
        )

    # Caso base: no hay hijos; los totales son los valores propios del nodo.
    total_duration = node.own_duration_hours
    total_cost = node.own_cost
    node_count = 1
    max_depth = 0
    completed = 1 if node.status == "completado" else 0
    status_counts: dict[str, int] = {node.status: 1}

    # Caso recursivo: cada hijo resuelve el mismo problema en su subárbol.
    for child in node.children:
        if trace is not None:
            trace.append(
                RecursionTraceStep(
                    depth=depth,
                    node_name=node.name,
                    action="evaluar_hijo",
                    partial_result=child.name,
                )
            )

        child_metrics = calculate_tree_metrics(child, depth + 1, trace)

        total_duration += child_metrics.total_duration
        total_cost += child_metrics.total_cost
        node_count += child_metrics.node_count
        max_depth = max(max_depth, child_metrics.max_depth + 1)
        completed += round(child_metrics.completion_ratio * child_metrics.node_count)
        for status, count in child_metrics.status_counts.items():
            status_counts[status] = status_counts.get(status, 0) + count

    metrics = TreeMetrics(
        total_duration=round(total_duration, 2),
        total_cost=round(total_cost, 2),
        node_count=node_count,
        max_depth=max_depth,
        completion_ratio=completed / node_count if node_count else 0.0,
        status_counts=status_counts,
    )

    if trace is not None:
        trace.append(
            RecursionTraceStep(
                depth=depth,
                node_name=node.name,
                action="retornar_parcial",
                partial_result={
                    "total_duration": metrics.total_duration,
                    "total_cost": metrics.total_cost,
                    "node_count": metrics.node_count,
                    "max_depth": metrics.max_depth,
                },
            )
        )

    return metrics


# ----------------------------------------------------------------------
# 2. Búsqueda recursiva por nombre o estado
# ----------------------------------------------------------------------
def find_nodes_by_query(
    node: TaskNode,
    query: str,
    results: list[TaskNode] | None = None,
) -> list[TaskNode]:
    """Busca nodos cuyo nombre o estado contenga ``query`` (sin distinguir mayúsculas).

    Caso base: el nodo puede coincidir o no; en cualquier caso se detiene si es
    hoja. Caso recursivo: se repite la búsqueda en cada hijo acumulando
    coincidencias en la misma lista.

    Args:
        node: Raíz del subárbol donde buscar.
        query: Texto libre (nombre o estado, por ejemplo ``"pendiente"``).
        results: Acumulador opcional usado por las llamadas recursivas.

    Returns:
        Lista de nodos coincidentes en orden de recorrido en profundidad.
    """
    if results is None:
        results = []

    normalized = query.strip().casefold()
    if not normalized:
        return results

    status_label = STATUS_META[node.status].label.casefold()
    haystack = f"{node.name.casefold()} {node.status} {status_label}"
    if normalized in haystack:
        results.append(node)

    for child in node.children:
        find_nodes_by_query(child, query, results)

    return results


# ----------------------------------------------------------------------
# 3. Ruta crítica (camino más largo en horas)
# ----------------------------------------------------------------------
def calculate_critical_path_duration(node: TaskNode) -> float:
    """Duración de la ruta más larga desde ``node`` hasta una hoja.

    Caso base: una hoja tarda solo su esfuerzo propio. Caso recursivo: el nodo
    tarda lo propio más el máximo de las rutas críticas de sus hijos.
    """
    if node.is_leaf:
        return node.own_duration_hours

    return node.own_duration_hours + max(
        calculate_critical_path_duration(child) for child in node.children
    )


def critical_path(node: TaskNode) -> list[TaskNode]:
    """Devuelve los nodos que forman la ruta crítica de ``node``."""
    if node.is_leaf:
        return [node]

    heaviest_child = max(node.children, key=calculate_critical_path_duration)
    return [node, *critical_path(heaviest_child)]


# ----------------------------------------------------------------------
# 4. Serialización recursiva (texto / JSON)
# ----------------------------------------------------------------------
def node_to_dict(node: TaskNode) -> dict[str, Any]:
    """Convierte el subárbol en diccionarios anidados de forma recursiva."""
    return {
        "id": node.id,
        "name": node.name,
        "own_duration_hours": node.own_duration_hours,
        "own_cost": node.own_cost,
        "status": node.status,
        "children": [node_to_dict(child) for child in node.children],
    }


def render_tree_ascii_or_json(
    node: TaskNode,
    indent: int = 0,
    as_json: bool = False,
) -> str:
    """Representa el árbol como texto indentado o como JSON estructurado.

    La versión textual usa conectores de caja y baja un nivel por cada hijo;
    la versión JSON refleja la jerarquía con listas anidadas.
    """
    if as_json:
        return json.dumps(node_to_dict(node), ensure_ascii=False, indent=indent or 2)

    lines: list[str] = []
    pad = " " * indent

    def describe(current: TaskNode) -> str:
        status = STATUS_META[current.status].label
        return (
            f"{current.name}  ·  {current.own_duration_hours:g} h propias  ·  "
            f"${current.own_cost:,.0f}  ·  {status}"
        )

    lines.append(pad + describe(node))

    def walk(current: TaskNode, prefix: str) -> None:
        # Caso base: una hoja no genera más líneas.
        for index, child in enumerate(current.children):
            is_last = index == len(current.children) - 1
            connector = "└─ " if is_last else "├─ "
            lines.append(prefix + connector + describe(child))
            child_prefix = prefix + ("   " if is_last else "│  ")
            walk(child, child_prefix)

    walk(node, pad)
    return "\n".join(lines)


# ----------------------------------------------------------------------
# Utilidades recursivas de navegación
# ----------------------------------------------------------------------
def find_node(node: TaskNode | None, node_id: str) -> TaskNode | None:
    """Busca un nodo por id de forma recursiva."""
    if node is None:
        return None
    if node.id == node_id:
        return node
    for child in node.children:
        found = find_node(child, node_id)
        if found is not None:
            return found
    return None


def find_path(
    node: TaskNode | None,
    target_id: str,
    trail: list[TaskNode] | None = None,
) -> list[TaskNode]:
    """Devuelve la ruta desde la raíz hasta el nodo indicado (o ``[]``)."""
    if node is None:
        return []
    trail = [*(trail or []), node]
    if node.id == target_id:
        return trail
    for child in node.children:
        found = find_path(child, target_id, trail)
        if found:
            return found
    return []


def count_nodes(node: TaskNode | None) -> int:
    """Cuenta nodos del subárbol (recursivo)."""
    if node is None:
        return 0
    return 1 + sum(count_nodes(child) for child in node.children)


def remove_node(root: TaskNode | None, target: TaskNode) -> TaskNode | None:
    """Elimina ``target`` del árbol y devuelve la nueva raíz.

    Si el nodo es la raíz, devuelve ``None`` (árbol vacío).
    """
    if target.parent is None:
        return None
    target.parent.remove_child(target)
    return root
