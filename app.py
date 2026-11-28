"""TaskTree · Explorador y evaluador recursivo de estructuras no lineales.

Interfaz web construida con NiceGUI. La lógica de dominio vive en ``models.py``
y el motor recursivo en ``recursion_engine.py``; aquí solo se compone la vista y
se conectan los eventos con esas funciones puras.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from html import escape
import os
from typing import Callable

from nicegui import ui

import recursion_engine as engine
from models import SAMPLES, STATUS_META, STATUS_OPTIONS, TaskNode

# ----------------------------------------------------------------------
# Paleta: fondo profundo, índigo/violeta como primario y teal como acento.
# Los estados usan gris (pendiente), ámbar (en progreso) y verde (completado).
# ----------------------------------------------------------------------
CSS = r"""
:root {
  --tt-bg: #070b16;
  --tt-surface: #111b30;
  --tt-border: rgba(99, 102, 241, .16);
  --tt-primary: #6366f1;
  --tt-accent: #2dd4bf;
  --tt-text: #e2e8f0;
  --tt-muted: #7c8aa5;
}

html, body {
  background: var(--tt-bg);
}

body {
  background:
    radial-gradient(1100px 520px at 10% -8%, rgba(79, 70, 229, .30), transparent 62%),
    radial-gradient(900px 480px at 94% -6%, rgba(13, 148, 136, .22), transparent 58%),
    radial-gradient(760px 520px at 50% 112%, rgba(244, 114, 182, .07), transparent 60%),
    var(--tt-bg) !important;
  background-attachment: fixed !important;
  color: var(--tt-text);
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

.nicegui-content { padding: 0 !important; }

.tt-page {
  max-width: 1480px;
  margin: 0 auto;
  padding: 28px 24px 44px;
  display: flex;
  flex-direction: column;
  gap: 22px;
}

/* ---------------- Cabecera ---------------- */
.tt-header { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; width: 100%; }
.tt-logo {
  width: 56px; height: 56px; border-radius: 17px; display: grid; place-items: center;
  background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 55%, #2dd4bf 100%);
  box-shadow: 0 16px 38px -14px rgba(99, 102, 241, .85);
}
.tt-logo .q-icon { font-size: 30px; color: #fff; }
.tt-header-text { gap: 2px; }
.tt-title {
  font-size: 30px; font-weight: 800; letter-spacing: -.025em; line-height: 1.08;
  background: linear-gradient(90deg, #eef2ff, #c7d2fe 45%, #5eead4);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.tt-subtitle { font-size: 13px; color: #94a3b8; }
.tt-tech-badges { display: flex; gap: 8px; flex-wrap: wrap; }
.tt-tech-badge {
  display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px;
  border-radius: 999px; font-size: 11px; font-weight: 600; color: #c7d2fe;
  background: rgba(99, 102, 241, .10); border: 1px solid rgba(99, 102, 241, .22);
}
.tt-tech-badge .q-icon { font-size: 13px; color: #a5b4fc; }
.tt-tech-badge.is-teal { color: #99f6e4; background: rgba(45, 212, 191, .08); border-color: rgba(45, 212, 191, .22); }
.tt-tech-badge.is-teal .q-icon { color: #5eead4; }

/* ---------------- Métricas globales ---------------- */
.tt-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; width: 100%; }
.tt-stat {
  position: relative; overflow: hidden; padding: 16px 18px; border-radius: 16px;
  background: linear-gradient(160deg, rgba(20, 30, 52, .94), rgba(10, 16, 30, .94));
  border: 1px solid rgba(148, 163, 184, .10);
  box-shadow: 0 24px 50px -40px #000;
}
.tt-stat::before {
  content: ""; position: absolute; top: 14px; bottom: 14px; left: 0; width: 3px;
  background: var(--accent); border-radius: 0 4px 4px 0; box-shadow: 0 0 16px var(--accent);
}
.tt-stat::after {
  content: ""; position: absolute; width: 110px; height: 110px; right: -44px; top: -46px;
  border-radius: 50%; background: var(--accent); opacity: .11; filter: blur(8px);
}
.tt-stat-top { display: flex; align-items: center; gap: 10px; }
.tt-stat-icon {
  width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center;
  background: color-mix(in srgb, var(--accent) 14%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 28%, transparent);
  color: var(--accent);
}
.tt-stat-icon .q-icon { font-size: 17px; }
.tt-stat-value { font-size: 23px; font-weight: 800; letter-spacing: -.02em; color: #f1f5f9; line-height: 1.1; }
.tt-stat-label { font-size: 10.5px; text-transform: uppercase; letter-spacing: .07em; color: #7c8aa5; font-weight: 600; margin-top: 8px; }

/* ---------------- Layout ---------------- */
.tt-main { display: flex; gap: 20px; width: 100%; align-items: flex-start; }
.tt-sidebar { width: 360px; flex: 0 0 360px; display: flex; flex-direction: column; gap: 20px; }
.tt-content { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 20px; }

/* ---------------- Paneles ---------------- */
.tt-panel {
  width: 100%; padding: 20px; border-radius: 20px;
  background: linear-gradient(165deg, rgba(17, 27, 48, .94), rgba(9, 14, 26, .96));
  border: 1px solid var(--tt-border);
  box-shadow: 0 26px 62px -46px rgba(0, 0, 0, .95);
}
.tt-panel-head { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.tt-panel-icon {
  width: 38px; height: 38px; border-radius: 11px; display: grid; place-items: center;
  background: rgba(99, 102, 241, .13); border: 1px solid rgba(99, 102, 241, .22); color: #a5b4fc;
  flex: 0 0 38px;
}
.tt-panel-icon .q-icon { font-size: 20px; }
.tt-panel-titles { gap: 1px; min-width: 0; }
.tt-panel-title { font-size: 15.5px; font-weight: 700; color: #e2e8f0; letter-spacing: .01em; }
.tt-panel-sub { font-size: 11.5px; color: #7c8aa5; }
.tt-panel-badge {
  font-size: 10px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
  color: #a5b4fc; background: rgba(99, 102, 241, .12); border: 1px solid rgba(99, 102, 241, .25);
  border-radius: 999px; padding: 3px 9px;
}

/* ---------------- Árbol ---------------- */
.tt-tree { display: flex; flex-direction: column; gap: 4px; width: 100%; }
.tt-node-wrap { width: 100%; }
.tt-node-row {
  display: flex; align-items: center; gap: 12px; padding: 9px 12px; width: 100%;
  border-radius: 12px; border: 1px solid transparent; cursor: pointer;
  transition: background .15s ease, border-color .15s ease;
}
.tt-node-row:hover { background: rgba(99, 102, 241, .09); border-color: rgba(99, 102, 241, .22); }
.tt-node-row.is-selected {
  background: linear-gradient(90deg, rgba(99, 102, 241, .21), rgba(45, 212, 191, .05));
  border-color: rgba(99, 102, 241, .48);
}
.tt-node-bar { width: 4px; height: 40px; border-radius: 99px; flex: 0 0 4px; }
.tt-node-body { gap: 2px; min-width: 0; }
.tt-node-line { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.tt-node-name { font-weight: 600; font-size: 13.5px; color: #e2e8f0; line-height: 1.3; }
.tt-node-sub { font-size: 10.5px; color: #6f7d96; letter-spacing: .02em; }
.tt-node-metrics { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.tt-node-metric {
  display: inline-flex; align-items: center; gap: 4px; font-size: 11.5px; color: #94a3b8;
  background: rgba(148, 163, 184, .07); border: 1px solid rgba(148, 163, 184, .10);
  border-radius: 8px; padding: 3px 8px; white-space: nowrap;
}
.tt-node-metric .q-icon { font-size: 13px; color: #64748b; }
.tt-chip {
  display: inline-flex; align-items: center; gap: 4px; font-size: 9.5px; font-weight: 700;
  padding: 2px 8px; border-radius: 999px; border: 1px solid; text-transform: uppercase;
  letter-spacing: .05em; line-height: 1.7; white-space: nowrap;
}
.tt-chip .q-icon { font-size: 11px; }
.tt-progress-pill {
  font-size: 10.5px; font-weight: 700; color: #99f6e4; background: rgba(45, 212, 191, .10);
  border: 1px solid rgba(45, 212, 191, .24); border-radius: 999px; padding: 3px 8px;
}
.tt-legend {
  display: flex; gap: 16px; flex-wrap: wrap; padding-top: 14px; margin-top: 10px;
  border-top: 1px solid rgba(148, 163, 184, .09);
}
.tt-legend-item { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; color: #94a3b8; }
.tt-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.tt-empty { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 28px 12px; width: 100%; text-align: center; }
.tt-empty-icon {
  width: 58px; height: 58px; border-radius: 17px; display: grid; place-items: center;
  background: rgba(99, 102, 241, .10); border: 1px dashed rgba(99, 102, 241, .38); color: #818cf8;
  margin-bottom: 6px;
}
.tt-empty-icon .q-icon { font-size: 28px; }
.tt-empty-title { font-size: 15px; font-weight: 700; color: #e2e8f0; }
.tt-empty-hint { font-size: 11.5px; color: #7c8aa5; line-height: 1.55; }

/* ---------------- Búsqueda ---------------- */
.tt-results { display: flex; flex-direction: column; gap: 5px; width: 100%; margin-top: 10px; }
.tt-result-row {
  display: flex; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 9px;
  cursor: pointer; border: 1px solid transparent; width: 100%;
}
.tt-result-row:hover { background: rgba(99, 102, 241, .10); border-color: rgba(99, 102, 241, .24); }
.tt-result-name { font-size: 12px; color: #e2e8f0; }
.tt-result-status { font-size: 9.5px; text-transform: uppercase; letter-spacing: .05em; color: #64748b; }
.tt-result-count { font-size: 10px; text-transform: uppercase; letter-spacing: .06em; color: #64748b; font-weight: 700; }

/* ---------------- Inspector ---------------- */
.tt-inspector-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; width: 100%; }
.tt-inspector-name { font-size: 16px; font-weight: 700; color: #e2e8f0; line-height: 1.3; }
.tt-breadcrumb { font-size: 10.5px; color: #818cf8; word-break: break-word; line-height: 1.55; margin: 4px 0 12px; }
.tt-kv { display: flex; justify-content: space-between; gap: 12px; font-size: 12px; padding: 6px 0; border-bottom: 1px dashed rgba(148, 163, 184, .09); }
.tt-kv:last-of-type { border-bottom: none; }
.tt-kv-label { color: #7c8aa5; }
.tt-kv-value { color: #e2e8f0; font-weight: 600; text-align: right; }
.tt-actions { display: flex; gap: 8px; flex-wrap: wrap; width: 100%; margin-top: 14px; }

/* ---------------- Métricas del subárbol ---------------- */
.tt-tiles { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; width: 100%; }
.tt-tile { background: rgba(148, 163, 184, .055); border: 1px solid rgba(148, 163, 184, .10); border-radius: 12px; padding: 11px 12px; }
.tt-tile-label { font-size: 9.5px; text-transform: uppercase; letter-spacing: .06em; color: #7c8aa5; font-weight: 700; }
.tt-tile-value { font-size: 19px; font-weight: 800; margin-top: 3px; letter-spacing: -.02em; }
.tt-meter { height: 7px; border-radius: 99px; background: rgba(148, 163, 184, .13); overflow: hidden; width: 100%; margin-top: 16px; }
.tt-meter-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #6366f1, #2dd4bf); transition: width .4s ease; }
.tt-meter-caption { display: flex; justify-content: space-between; font-size: 10.5px; color: #7c8aa5; margin-top: 6px; }
.tt-callout { margin-top: 16px; padding: 14px 16px; border-radius: 14px; background: rgba(245, 158, 11, .07); border: 1px solid rgba(245, 158, 11, .22); }
.tt-callout-head { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 13px; color: #fcd34d; }
.tt-callout-path { font-size: 12px; color: #cbd5e1; margin-top: 6px; line-height: 1.55; }
.tt-note { font-size: 11px; color: #7c8aa5; margin-top: 6px; line-height: 1.55; }
.tt-muted { font-size: 12px; color: #7c8aa5; line-height: 1.55; }

/* ---------------- Traza recursiva ---------------- */
.tt-scroll { width: 100%; max-height: 310px; margin-top: 10px; }
.tt-trace-list { display: flex; flex-direction: column; gap: 5px; width: 100%; }
.tt-trace-row {
  display: flex; align-items: center; gap: 8px; padding: 6px 10px; border-radius: 9px;
  background: rgba(148, 163, 184, .04); border: 1px solid rgba(148, 163, 184, .07);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; width: 100%;
}
.tt-depth-pill { font-size: 9.5px; color: #94a3b8; background: rgba(148, 163, 184, .10); border-radius: 5px; padding: 1px 5px; }
.tt-trace-icon { font-size: 14px; }
.tt-trace-action { font-size: 9.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .05em; }
.tt-trace-node { font-size: 11.5px; color: #e2e8f0; }
.tt-trace-result { font-size: 10.5px; color: #94a3b8; text-align: right; }
.tt-trace-intro { font-size: 11.5px; color: #94a3b8; line-height: 1.6; }

/* ---------------- Botones ---------------- */
.tt-btn-primary {
  background: linear-gradient(135deg, #6366f1, #7c3aed) !important; color: #fff !important;
  border-radius: 10px !important; font-weight: 600; letter-spacing: .01em;
  box-shadow: 0 12px 26px -14px rgba(99, 102, 241, .95);
}
.tt-btn-ghost {
  background: rgba(148, 163, 184, .08) !important; color: #cbd5e1 !important;
  border: 1px solid rgba(148, 163, 184, .18) !important; border-radius: 10px !important; font-weight: 500;
}
.tt-btn-danger {
  background: rgba(244, 63, 94, .13) !important; color: #fda4af !important;
  border: 1px solid rgba(244, 63, 94, .32) !important; border-radius: 10px !important; font-weight: 600;
}

/* ---------------- Diálogos ---------------- */
.tt-dialog {
  width: 460px; max-width: 94vw; padding: 24px !important;
  background: linear-gradient(165deg, #111b30, #0a1220) !important;
  border: 1px solid rgba(99, 102, 241, .30) !important; border-radius: 20px !important;
  box-shadow: 0 34px 100px -34px #000 !important;
}
.tt-dialog-wide { width: 840px; }
.tt-dialog-title { font-size: 19px; font-weight: 700; color: #eef2ff; }
.tt-dialog-text { font-size: 12.5px; color: #94a3b8; margin-top: 2px; margin-bottom: 6px; line-height: 1.55; }
.tt-dialog-actions { display: flex; justify-content: flex-end; gap: 8px; width: 100%; margin-top: 18px; }
.tt-error { color: #fda4af; font-size: 11.5px; min-height: 16px; line-height: 1.4; }
.tt-export-scroll { width: 100%; max-height: 60vh; overflow: auto; display: flex; flex-direction: column; gap: 14px; }
.tt-pre {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 11.5px;
  color: #cbd5e1; background: rgba(2, 6, 18, .78); border: 1px solid rgba(148, 163, 184, .12);
  border-radius: 12px; padding: 14px; white-space: pre; overflow: auto; margin: 0; line-height: 1.55;
}
.tt-export-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; width: 100%; }

/* ---------------- Varios ---------------- */
.q-field--outlined .q-field__control { border-radius: 10px; }
.q-field__native, .q-field__input { color: #e2e8f0 !important; }
.tt-footer { text-align: center; font-size: 10.5px; color: #475569; letter-spacing: .04em; }

@media (max-width: 980px) {
  .tt-main { flex-direction: column; }
  .tt-sidebar { width: 100%; flex: 1 1 auto; }
  .tt-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tt-tiles { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 620px) {
  .tt-page { padding: 18px 14px 32px; }
  .tt-title { font-size: 24px; }
  .tt-tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tt-node-metrics { display: none; }
}
"""

TRACE_STYLE = {
    "entrar": ("login", "#818cf8", "Entrar"),
    "evaluar_hijo": ("subdirectory_arrow_right", "#38bdf8", "Evaluar hijo"),
    "retornar_parcial": ("keyboard_return", "#34d399", "Retornar"),
}


@contextmanager
def panel(
    title: str,
    subtitle: str = "",
    icon: str = "insights",
    actions: Callable[[], None] | None = None,
):
    """Contenedor visual reutilizable para los paneles de la interfaz."""
    with ui.element("div").classes("tt-panel"):
        with ui.row().classes("tt-panel-head"):
            with ui.element("div").classes("tt-panel-icon"):
                ui.icon(icon)
            with ui.column().classes("tt-panel-titles"):
                ui.label(title).classes("tt-panel-title")
                if subtitle:
                    ui.label(subtitle).classes("tt-panel-sub")
            if actions is not None:
                ui.space()
                actions()
        yield


@dataclass
class UIState:
    """Estado de la vista para un cliente (una página = un estado)."""

    root: TaskNode | None = None
    selected_id: str | None = None
    query: str = ""


def format_partial(value: object) -> str:
    """Resume el resultado parcial de un paso de la traza para mostrarlo."""
    if isinstance(value, dict):
        if "total_duration" in value:
            return (
                f"{value['total_duration']:g} h · ${value['total_cost']:,.0f} · "
                f"{value['node_count']} nodos · prof {value['max_depth']}"
            )
        if "horas_propias" in value:
            return f"{value['horas_propias']:g} h propias"
    return str(value)


def clip(text: str, length: int = 70) -> str:
    return text if len(text) <= length else text[: length - 1] + "…"


@ui.page("/")
def index() -> None:
    ui.dark_mode().enable()
    ui.add_css(CSS)

    state = UIState()
    state.root = SAMPLES["microservicio"].builder()
    state.selected_id = state.root.id

    # ------------------------------------------------------------------
    # Utilidades de estado / selección
    # ------------------------------------------------------------------
    def selected_node() -> TaskNode | None:
        if state.root is None:
            return None
        return engine.find_node(state.root, state.selected_id) if state.selected_id else None

    def select_node(node: TaskNode) -> None:
        state.selected_id = node.id
        tree_panel.refresh()
        inspector_panel.refresh()
        metrics_panel.refresh()
        trace_panel.refresh()

    def update_query(value: str | None) -> None:
        state.query = value or ""
        search_results.refresh()

    # ------------------------------------------------------------------
    # Paneles (refreshables)
    # ------------------------------------------------------------------
    @ui.refreshable
    def stats_panel() -> None:
        root = state.root
        metrics = engine.calculate_tree_metrics(root) if root else None
        critical = engine.calculate_critical_path_duration(root) if root else 0.0
        items = [
            ("Tareas en el árbol", str(metrics.node_count) if metrics else "0", "account_tree", "#818cf8"),
            ("Horas acumuladas", f"{metrics.total_duration:g} h" if metrics else "0 h", "schedule", "#2dd4bf"),
            ("Costo total", f"${metrics.total_cost:,.0f}" if metrics else "$0", "payments", "#f59e0b"),
            ("Ruta crítica", f"{critical:g} h", "route", "#f472b6"),
        ]
        with ui.element("div").classes("tt-stats"):
            for label, value, icon, color in items:
                with ui.element("div").classes("tt-stat").style(f"--accent: {color}"):
                    with ui.element("div").classes("tt-stat-top"):
                        with ui.element("div").classes("tt-stat-icon"):
                            ui.icon(icon)
                        ui.label(value).classes("tt-stat-value")
                    ui.label(label).classes("tt-stat-label")

    @ui.refreshable
    def search_results() -> None:
        query = state.query.strip()
        with ui.column().classes("tt-results"):
            if not query:
                ui.label("Escribe un nombre o un estado para buscar en todo el árbol.").classes("tt-empty-hint")
                return
            if state.root is None:
                ui.label("No hay un árbol cargado.").classes("tt-empty-hint")
                return
            matches = engine.find_nodes_by_query(state.root, query)
            ui.label(f"{len(matches)} coincidencia(s)").classes("tt-result-count")
            if not matches:
                ui.label('Sin coincidencias. Prueba con "pendiente" o "webhooks".').classes("tt-empty-hint")
                return
            for node in matches[:12]:
                color = STATUS_META[node.status].color
                with ui.row().classes("tt-result-row") as row:
                    ui.element("span").classes("tt-dot").style(f"background: {color}")
                    ui.label(clip(node.name, 42)).classes("tt-result-name")
                    ui.space()
                    ui.label(STATUS_META[node.status].label).classes("tt-result-status")
                row.on("click", lambda n=node: select_node(n))
            if len(matches) > 12:
                ui.label(f"+{len(matches) - 12} coincidencias más…").classes("tt-empty-hint")

    @ui.refreshable
    def inspector_panel() -> None:
        node = selected_node()
        with panel("Inspector", "Detalle del nodo seleccionado", "tune"):
            if node is None:
                ui.label("Selecciona un nodo del árbol para ver su detalle.").classes("tt-empty-hint")
                return

            metrics = engine.calculate_tree_metrics(node)
            color = STATUS_META[node.status].color
            path = engine.find_path(state.root, node.id)

            with ui.element("div").classes("tt-inspector-top"):
                with ui.column().classes("gap-0"):
                    ui.label(node.name).classes("tt-inspector-name")
                    ui.label(" / ".join(n.name for n in path)).classes("tt-breadcrumb")
                with ui.element("span").classes("tt-chip").style(
                    f"color:{color}; background:{color}1a; border-color:{color}44"
                ):
                    ui.icon(STATUS_META[node.status].icon)
                    ui.label(STATUS_META[node.status].label)

            for label, value in (
                ("Horas propias", f"{node.own_duration_hours:g} h"),
                ("Costo propio", f"${node.own_cost:,.0f}"),
                ("Horas del subárbol", f"{metrics.total_duration:g} h"),
                ("Costo del subárbol", f"${metrics.total_cost:,.0f}"),
                ("Hijas directas", str(len(node.children))),
                ("Descendientes", str(engine.count_nodes(node) - 1)),
            ):
                with ui.element("div").classes("tt-kv"):
                    ui.label(label).classes("tt-kv-label")
                    ui.label(value).classes("tt-kv-value")

            with ui.row().classes("tt-actions"):
                ui.button("Agregar subárea", icon="add", on_click=lambda: open_form_dialog(node)).classes(
                    "tt-btn-primary"
                )
                ui.button("Editar", icon="edit", on_click=lambda: open_form_dialog(node, editing=node)).classes(
                    "tt-btn-ghost"
                )
                ui.button("Eliminar", icon="delete", on_click=lambda: open_delete_dialog(node)).classes(
                    "tt-btn-danger"
                )

    @ui.refreshable
    def tree_panel() -> None:
        actions = None
        if state.root is not None:
            actions = lambda: ui.button("Exportar", icon="download", on_click=open_export_dialog).props(
                "flat dense"
            ).classes("tt-btn-ghost")

        with panel(
            "Estructura del árbol",
            "Haz clic en una tarea para inspeccionar su subárbol",
            "account_tree",
            actions=actions,
        ):
            if state.root is None:
                with ui.element("div").classes("tt-empty"):
                    with ui.element("div").classes("tt-empty-icon"):
                        ui.icon("park")
                    ui.label("El árbol está vacío").classes("tt-empty-title")
                    ui.label(
                        "Crea una tarea raíz o carga uno de los escenarios de ejemplo para empezar."
                    ).classes("tt-empty-hint")
                    with ui.row().classes("gap-2 mt-3"):
                        ui.button("Crear tarea raíz", icon="add", on_click=lambda: open_form_dialog(None)).classes(
                            "tt-btn-primary"
                        )
                        ui.button(
                            "Cargar ejemplo",
                            icon="auto_awesome",
                            on_click=lambda: load_sample("microservicio"),
                        ).classes("tt-btn-ghost")
                return

            def render_node(node: TaskNode, depth: int) -> None:
                metrics = engine.calculate_tree_metrics(node)
                color = STATUS_META[node.status].color
                is_selected = node.id == state.selected_id

                with ui.element("div").classes("tt-node-wrap").style(f"padding-left: {min(depth, 14) * 20}px"):
                    with ui.row().classes("tt-node-row" + (" is-selected" if is_selected else "")) as row:
                        ui.element("div").classes("tt-node-bar").style(
                            f"background:{color}; box-shadow: 0 0 14px {color}66"
                        )
                        with ui.column().classes("tt-node-body"):
                            with ui.row().classes("tt-node-line"):
                                ui.label(node.name).classes("tt-node-name")
                                with ui.element("span").classes("tt-chip").style(
                                    f"color:{color}; background:{color}1a; border-color:{color}44"
                                ):
                                    ui.icon(STATUS_META[node.status].icon)
                                    ui.label(STATUS_META[node.status].label)
                            level = "raíz" if depth == 0 else f"nivel {depth}"
                            plural = "s" if metrics.node_count != 1 else ""
                            ui.label(
                                f"{level} · {metrics.node_count} nodo{plural} · prof. {metrics.max_depth}"
                            ).classes("tt-node-sub")
                        ui.space()
                        with ui.row().classes("tt-node-metrics"):
                            with ui.element("div").classes("tt-node-metric"):
                                ui.icon("schedule")
                                ui.label(f"{metrics.total_duration:g} h")
                            with ui.element("div").classes("tt-node-metric"):
                                ui.icon("payments")
                                ui.label(f"${metrics.total_cost:,.0f}")
                            ui.label(f"{metrics.completion_ratio * 100:.0f}%").classes("tt-progress-pill")
                    row.on("click", lambda n=node: select_node(n))

                for child in node.children:
                    render_node(child, depth + 1)

            with ui.column().classes("tt-tree"):
                render_node(state.root, 0)

            with ui.row().classes("tt-legend"):
                for meta in STATUS_META.values():
                    with ui.row().classes("tt-legend-item"):
                        ui.element("span").classes("tt-dot").style(f"background: {meta.color}")
                        ui.label(meta.label)

    @ui.refreshable
    def metrics_panel() -> None:
        node = selected_node()
        with panel("Métricas recursivas", "Cálculo post-orden del subárbol seleccionado", "analytics"):
            if node is None:
                ui.label("Selecciona un nodo para calcular sus métricas acumuladas.").classes("tt-muted")
                return

            metrics = engine.calculate_tree_metrics(node)
            tiles = [
                ("Duración total", f"{metrics.total_duration:g} h", "#2dd4bf"),
                ("Costo acumulado", f"${metrics.total_cost:,.0f}", "#f59e0b"),
                ("Nodos", str(metrics.node_count), "#818cf8"),
                ("Profundidad", str(metrics.max_depth), "#f472b6"),
                ("Avance", f"{metrics.completion_ratio * 100:.0f}%", "#34d399"),
            ]
            with ui.element("div").classes("tt-tiles"):
                for label, value, color in tiles:
                    with ui.element("div").classes("tt-tile"):
                        ui.label(label).classes("tt-tile-label")
                        ui.label(value).classes("tt-tile-value").style(f"color:{color}")

            pct = metrics.completion_ratio * 100
            with ui.element("div").classes("tt-meter"):
                ui.element("div").classes("tt-meter-fill").style(f"width: {pct:.1f}%")
            with ui.element("div").classes("tt-meter-caption"):
                ui.label(f"{metrics.status_counts.get('completado', 0)} completadas de {metrics.node_count}")
                ui.label(f"{pct:.1f}% de avance")

            path = engine.critical_path(node)
            duration = engine.calculate_critical_path_duration(node)
            with ui.element("div").classes("tt-callout"):
                with ui.row().classes("tt-callout-head"):
                    ui.icon("route")
                    ui.label(f"Ruta crítica: {duration:g} h")
                ui.label(" → ".join(n.name for n in path)).classes("tt-callout-path")
                ui.label(
                    "Caso base: una hoja solo suma sus horas propias. "
                    "Caso recursivo: horas propias + la ruta más larga entre las hijas."
                ).classes("tt-note")

    @ui.refreshable
    def trace_panel() -> None:
        node = selected_node()
        trace = []
        if node is not None:
            engine.calculate_tree_metrics(node, trace=trace)

        def action_badge() -> None:
            ui.label(f"{len(trace)} pasos").classes("tt-panel-badge")

        with panel(
            "Visor de recursividad",
            "Traza de calculate_tree_metrics() · post-orden",
            "all_inclusive",
            actions=action_badge,
        ):
            if node is None:
                ui.label("Selecciona un nodo para registrar la traza de llamadas.").classes("tt-muted")
                return

            ui.label(
                "La función entra al nodo, evalúa cada hija de forma recursiva y, al retornar, "
                "combina los parciales. La indentación refleja la profundidad de la pila."
            ).classes("tt-trace-intro")

            with ui.scroll_area().classes("tt-scroll"):
                with ui.column().classes("tt-trace-list"):
                    for step in trace:
                        icon, color, label = TRACE_STYLE.get(step.action, ("code", "#94a3b8", step.action))
                        with ui.row().classes("tt-trace-row").style(
                            f"padding-left: {10 + step.depth * 16}px"
                        ):
                            ui.label(str(step.depth)).classes("tt-depth-pill")
                            ui.icon(icon).classes("tt-trace-icon").style(f"color:{color}")
                            ui.label(label).classes("tt-trace-action").style(f"color:{color}")
                            ui.label(clip(step.node_name, 34)).classes("tt-trace-node")
                            ui.space()
                            ui.label(clip(format_partial(step.partial_result), 62)).classes("tt-trace-result")

    # ------------------------------------------------------------------
    # Acciones y diálogos
    # ------------------------------------------------------------------
    def refresh_all() -> None:
        stats_panel.refresh()
        search_results.refresh()
        inspector_panel.refresh()
        tree_panel.refresh()
        metrics_panel.refresh()
        trace_panel.refresh()

    def load_sample(key: str) -> None:
        sample = SAMPLES[key]
        state.root = sample.builder()
        state.selected_id = state.root.id
        refresh_all()
        ui.notify(f'Árbol cargado: {sample.label}', type="positive")

    def open_form_dialog(parent: TaskNode | None, editing: TaskNode | None = None) -> None:
        is_edit = editing is not None
        if is_edit:
            title = "Editar tarea"
            subtitle = f"Actualiza los datos de «{editing.name}»."
        elif parent is None:
            title = "Nueva tarea raíz"
            subtitle = "La tarea raíz es el punto de partida del árbol."
        else:
            title = "Nueva subárea"
            subtitle = f"Se agregará dentro de «{parent.name}»."

        with ui.dialog() as dialog, ui.card().classes("tt-dialog"):
            ui.label(title).classes("tt-dialog-title")
            ui.label(subtitle).classes("tt-dialog-text")

            name_input = ui.input(
                "Nombre de la tarea",
                value=editing.name if editing else "",
                placeholder="Ej. Pruebas de integración",
            ).props("outlined dense dark").classes("w-full")

            with ui.row().classes("w-full gap-3"):
                hours_input = ui.number(
                    "Horas propias",
                    value=editing.own_duration_hours if editing else 0,
                    min=0,
                    step=0.5,
                    precision=1,
                ).props("outlined dense dark").classes("flex-1")
                cost_input = ui.number(
                    "Costo directo",
                    value=editing.own_cost if editing else 0,
                    min=0,
                    step=10,
                    precision=0,
                    prefix="$",
                ).props("outlined dense dark").classes("flex-1")

            status_input = ui.select(
                STATUS_OPTIONS,
                value=editing.status if editing else "pendiente",
                label="Estado",
            ).props("outlined dense dark").classes("w-full")

            error_label = ui.label("").classes("tt-error")

            def save() -> None:
                name = (name_input.value or "").strip()
                if not name:
                    error_label.set_text("El nombre es obligatorio.")
                    return
                if len(name) > 80:
                    error_label.set_text("Usa un nombre de 80 caracteres o menos.")
                    return

                siblings: list[TaskNode] = []
                if editing is not None and editing.parent is not None:
                    siblings = editing.parent.children
                elif parent is not None:
                    siblings = parent.children
                elif state.root is not None:
                    siblings = [state.root]
                duplicates = [
                    sibling
                    for sibling in siblings
                    if sibling is not editing and sibling.name.casefold() == name.casefold()
                ]
                if duplicates:
                    error_label.set_text("Ya existe una tarea hermana con ese nombre.")
                    return

                hours = float(hours_input.value or 0)
                cost = float(cost_input.value or 0)
                status = status_input.value or "pendiente"

                if is_edit:
                    editing.name = name
                    editing.own_duration_hours = hours
                    editing.own_cost = cost
                    editing.status = status
                    message = f"«{name}» actualizada"
                else:
                    node = TaskNode(name=name, own_duration_hours=hours, own_cost=cost, status=status)
                    if parent is None:
                        state.root = node
                    else:
                        parent.add_child(node)
                    state.selected_id = node.id
                    message = f"«{name}» agregada"

                dialog.close()
                refresh_all()
                ui.notify(message, type="positive")

            with ui.row().classes("tt-dialog-actions"):
                ui.button("Cancelar", on_click=dialog.close).classes("tt-btn-ghost")
                ui.button("Guardar", icon="save", on_click=save).classes("tt-btn-primary")

        dialog.open()

    def open_delete_dialog(node: TaskNode) -> None:
        descendants = engine.count_nodes(node) - 1
        with ui.dialog() as dialog, ui.card().classes("tt-dialog"):
            ui.label("Eliminar tarea").classes("tt-dialog-title")
            if node.parent is None:
                message = "Es la tarea raíz: se vaciará todo el árbol."
            elif descendants:
                message = (
                    f"«{node.name}» tiene {descendants} descendiente(s). "
                    "Se eliminará todo el subárbol junto con sus métricas."
                )
            else:
                message = f"«{node.name}» no tiene descendientes. Esta acción no se puede deshacer."
            ui.label(message).classes("tt-dialog-text")

            def confirm() -> None:
                name = node.name
                if node.parent is None:
                    state.root = None
                    state.selected_id = None
                else:
                    state.selected_id = node.parent.id
                    node.parent.remove_child(node)
                dialog.close()
                refresh_all()
                ui.notify(f"«{name}» eliminada", type="warning")

            with ui.row().classes("tt-dialog-actions"):
                ui.button("Cancelar", on_click=dialog.close).classes("tt-btn-ghost")
                ui.button("Eliminar", icon="delete", on_click=confirm).classes("tt-btn-danger")

        dialog.open()

    def open_export_dialog() -> None:
        if state.root is None:
            return

        ascii_text = engine.render_tree_ascii_or_json(state.root)
        json_text = engine.render_tree_ascii_or_json(state.root, as_json=True)

        with ui.dialog() as dialog, ui.card().classes("tt-dialog tt-dialog-wide"):
            with ui.row().classes("w-full items-start justify-between"):
                with ui.column().classes("gap-0"):
                    ui.label("Exportar estructura").classes("tt-dialog-title")
                    ui.label(
                        "Serialización recursiva del árbol: texto indentado y JSON anidado."
                    ).classes("tt-dialog-text")
                ui.button(icon="close", on_click=dialog.close).props("flat round dense color=grey-5")

            async def copy_text(text: str, label: str) -> None:
                try:
                    await ui.clipboard.write(text)
                    ui.notify(f"{label} copiado", type="positive")
                except Exception:
                    ui.notify(
                        "El navegador no permitió copiar; selecciona el texto manualmente.",
                        type="warning",
                    )

            with ui.element("div").classes("tt-export-scroll"):
                with ui.element("div").classes("tt-export-head"):
                    ui.label("Árbol ASCII").classes("tt-panel-title")

                    async def copy_ascii() -> None:
                        await copy_text(ascii_text, "Árbol ASCII")

                    ui.button("Copiar", icon="content_copy", on_click=copy_ascii).classes("tt-btn-ghost")
                ui.html(f'<pre class="tt-pre">{escape(ascii_text)}</pre>').classes("w-full")

                with ui.element("div").classes("tt-export-head"):
                    ui.label("JSON estructurado").classes("tt-panel-title")

                    async def copy_json() -> None:
                        await copy_text(json_text, "JSON")

                    ui.button("Copiar", icon="content_copy", on_click=copy_json).classes("tt-btn-ghost")
                ui.html(f'<pre class="tt-pre">{escape(json_text)}</pre>').classes("w-full")

        dialog.open()

    # ------------------------------------------------------------------
    # Composición de la página
    # ------------------------------------------------------------------
    with ui.element("div").classes("tt-page"):
        # Cabecera
        with ui.element("div").classes("tt-header"):
            with ui.element("div").classes("tt-logo"):
                ui.icon("account_tree")
            with ui.column().classes("tt-header-text"):
                ui.label("TaskTree").classes("tt-title")
                ui.label("Explorador y evaluador recursivo de estructuras no lineales").classes(
                    "tt-subtitle"
                )
            ui.space()
            with ui.row().classes("tt-tech-badges"):
                for icon, text, extra in (
                    ("terminal", "Python 3.10+", ""),
                    ("web", "NiceGUI", ""),
                    ("all_inclusive", "Recursividad", "is-teal"),
                ):
                    with ui.element("span").classes(f"tt-tech-badge {extra}".strip()):
                        ui.icon(icon)
                        ui.label(text)

        stats_panel()

        with ui.element("div").classes("tt-main"):
            # Barra lateral
            with ui.column().classes("tt-sidebar"):
                with panel("Buscar nodos", "find_nodes_by_query() · recorrido recursivo", "search"):
                    ui.input(
                        placeholder="Nombre o estado (ej. pendiente)…",
                        value=state.query,
                        on_change=lambda e: update_query(e.value),
                    ).props("outlined dense dark clearable").classes("w-full")
                    search_results()

                inspector_panel()

                with panel("Árboles de ejemplo", "Escenarios precargados para explorar", "auto_awesome"):
                    def load_selected() -> None:
                        load_sample(example_select.value)

                    example_select = ui.select(
                        {key: sample.label for key, sample in SAMPLES.items()},
                        value="microservicio",
                        label="Escenario",
                    ).props("outlined dense dark").classes("w-full")
                    example_desc = ui.label(SAMPLES["microservicio"].description).classes("tt-empty-hint")
                    example_select.on_value_change(
                        lambda e: example_desc.set_text(SAMPLES[e.value].description)
                    )
                    ui.button("Cargar escenario", icon="auto_awesome", on_click=load_selected).classes(
                        "tt-btn-primary w-full mt-2"
                    )

            # Contenido principal
            with ui.column().classes("tt-content"):
                tree_panel()
                metrics_panel()
                trace_panel()

        ui.label("Python · NiceGUI · Recursividad sobre estructuras no lineales").classes("tt-footer")


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="TaskTree · Explorador recursivo",
        favicon="🌳",
        dark=True,
        reload=False,
        port=int(os.environ.get("PORT", 8080))
    )
