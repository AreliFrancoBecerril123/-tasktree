# TaskTree · Explorador y Evaluador de Estructuras No Lineales

Aplicación web interactiva en **Python + NiceGUI** que demuestra el uso real de la
**recursividad** sobre **estructuras de datos no lineales**: un árbol de tareas y
dependencias donde cada nodo puede tener múltiples hijas.

## Ejecutar

```bash
pip install -r requirements.txt
python app.py
```

Abre <http://localhost:8080>. La aplicación inicia con el escenario
*"Desarrollo de un Microservicio"* cargado.

Requiere **Python 3.10+** y **NiceGUI 3.x**.

## Qué incluye

- **Árbol interactivo** con indented hierarchy, estado por colores, horas y costo acumulados por subárbol.
- **Inspector** del nodo seleccionado: valores propios vs. valores recursivos, ruta desde la raíz y acciones de crear/editar/eliminar.
- **Métricas recursivas**: duración total, costo acumulado, número de nodos, profundidad máxima, porcentaje de avance y ruta crítica.
- **Búsqueda recursiva** por nombre o estado.
- **Visor de la traza de recursividad** paso a paso (`entrar`, `evaluar hijo`, `retornar parcial`) con indentación por profundidad de la pila.
- **Exportación recursiva** a árbol ASCII y JSON estructurado, con botones para copiar.
- **Dos escenarios de ejemplo** y creación de un árbol desde cero.
- Casos borde cubiertos: árbol vacío, nodos hoja, valores en cero, nombres duplicados entre hermanas, eliminación de subárboles y confirmación al borrar.

## Estructura

| Archivo | Rol |
|---|---|
| `models.py` | `TaskNode`, `TreeMetrics`, `RecursionTraceStep` y árboles de ejemplo. |
| `recursion_engine.py` | Funciones puras recursivas: métricas, búsqueda, ruta crítica, serialización y navegación. |
| `app.py` | Interfaz NiceGUI, tema visual y conexión de eventos con el motor. |

La lógica de dominio y recursión está separada de la vista.

## Por qué recursividad (caso base y caso recursivo)

| Operación | Caso base | Caso recursivo |
|---|---|---|
| `calculate_tree_metrics` | Nodo hoja: solo suma sus valores propios y cuenta 1 nodo. | Suma lo propio + las métricas que devuelve cada hija; la profundidad es `máx(hija) + 1`. |
| `find_nodes_by_query` | Nodo hoja: se compara y la búsqueda termina en esa rama. | Se repite la búsqueda en cada hija acumulando coincidencias. |
| `calculate_critical_path_duration` | Nodo hoja: su esfuerzo propio. | Horas propias + la mayor ruta crítica entre sus hijas. |
| `render_tree_ascii_or_json` | Nodo hoja: no genera más líneas / lista `children` vacía. | Se dibuja cada hija con un nuevo prefijo o se anidan sus diccionarios. |

La recursividad es natural aquí porque el árbol se define en términos de sí mismo
(un árbol es un nodo con subárboles) y no se conoce de antemano la profundidad.

## Paleta visual

Tema oscuro con fondo azul profundo, degradados índigo/violeta como color
primario y **teal** como acento. Los estados usan colores semánticos:
**gris** (pendiente), **ámbar** (en progreso) y **verde** (completado). La ruta
crítica se resalta en ámbar.
