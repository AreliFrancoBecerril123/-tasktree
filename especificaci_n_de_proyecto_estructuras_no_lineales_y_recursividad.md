# Especificación del Proyecto: Explorador y Evaluador de Estructuras No Lineales con Recursividad

## 1. Propósito del Proyecto
Desarrollar una aplicación web interactiva en **Python** utilizando **NiceGUI** que ejemplifique el uso real de la **recursividad** sobre **estructuras de datos no lineales** (árboles jerárquicos / árboles de expresión o sistema de archivos y dependencias).

### Aplicación Sugerida: *Gestor Visual de Árbol de Dependencias y Rutas de Tareas (Task & Dependency Tree)*
En proyectos reales (compiladores, gestores de paquetes, sistemas de automatización o planificación de proyectos), las tareas o módulos dependen de subtareas de forma jerárquica. La **recursividad** resulta natural para:
- Calcular el **tiempo total acumulado** o **costo total** de una rama/tarea (post-orden / recorrido en profundidad).
- Detectar **ciclos o dependencias circulares** (si se extiende a grafos/DAGs) o validar **profundidad máxima** del árbol.
- **Buscar, filtrar o expandir/colapsar** nodos y calcular métricas por subárbol.
- **Serializar / exportar** la estructura jerárquica a formato JSON/texto de forma recursiva.

---

## 2. Stack Tecnológico y Arquitectura
- **Lenguaje:** Python 3.10+
- **Interfaz Web:** NiceGUI (`ui`, eventos reactivos, árboles/contenedores visuales, diálogos, notificaciones, gráficos o tarjetas).
- **Arquitectura sugerida (modular por pasos):**
  1. `models.py`: Objetos de dominio y estructura de árbol.
  2. `recursion_engine.py`: Funciones puras recursivas (recorridos, cálculos, búsquedas, validaciones, exportación).
  3. `app.py`: Interfaz gráfica con NiceGUI conectada a las operaciones recursivas.

---

## 3. Objetos y Estructuras de Datos Clave

### Objeto `TaskNode` (Nodo de Estructura No Lineal - Árbol)
Representa una unidad de trabajo o módulo dentro del árbol:
- `id: str` — Identificador único del nodo.
- `name: str` — Nombre descriptivo de la tarea o módulo.
- `own_duration_hours: float` — Horas o esfuerzo propio del nodo.
- `own_cost: float` — Costo directo asociado al nodo.
- `status: Literal["pendiente", "en_progreso", "completado"]` — Estado actual.
- `children: list[TaskNode]` — Lista de nodos hijos (estructura no lineal jerárquica).
- `parent: Optional[TaskNode]` — Referencia opcional al padre para facilitar navegación/eliminación.

### Objeto `RecursionTraceStep` (Traza Didáctica de Recursividad)
Permite visualizar cómo funciona la recursividad en tiempo real:
- `depth: int` — Nivel de profundidad de la llamada recursiva.
- `node_name: str` — Nodo visitado en ese paso.
- `action: str` — Descripción del paso (`"entrar"`, `"evaluar_hijo"`, `"retornar_parcial"`).
- `partial_result: Any` — Valor acumulado o devuelto en ese momento.

### Objeto `TreeMetrics` (Resultado Agregado Recursivo)
Encapsula las métricas calculadas recursivamente sobre un nodo o todo el árbol:
- `total_duration: float`
- `total_cost: float`
- `node_count: int`
- `max_depth: int`
- `completion_ratio: float`

---

## 4. Operaciones Recursivas Requeridas (`recursion_engine.py`)
El agente debe implementar y explicar cada función sin usar bucles donde corresponda la solución recursiva natural:
1. **`calculate_tree_metrics(node, depth=0, trace=None) -> TreeMetrics`**: Calcula duraciones, costos, cantidad de nodos, profundidad máxima y porcentaje de avance recorriendo recursivamente los hijos.
2. **`find_nodes_by_query(node, query, results=None) -> list[TaskNode]`**: Busca nodos de forma recursiva por nombre o estado.
3. **`calculate_critical_path_duration(node) -> float`**: Calcula recursivamente la ruta más larga en tiempo desde el nodo actual hasta las hojas.
4. **`render_tree_ascii_or_json(node, indent=0) -> str`**: Genera una representación textual indentada o estructurada de forma recursiva.

---

## 5. Características de la Interfaz (NiceGUI)
- **Panel izquierdo / superior de control:**
  - Crear nodo raíz o agregar hijo a un nodo seleccionado (nombre, horas, costo, estado).
  - Editar o eliminar nodos (con confirmación si tiene descendientes).
  - Cargar un árbol de ejemplo precargado (ej. *"Desarrollo de un Microservicio"* o *"Organización de un Evento"*).
- **Visualización interactiva del árbol:**
  - Mostrar jerarquía visual clara, nivel/profundidad, métricas acumuladas vs. propias y estado.
  - Seleccionar cualquier nodo para inspeccionar el cálculo recursivo de su subárbol.
- **Visor de Recursividad (Paso a Paso / Traza):**
  - Mostrar el registro de llamadas recursivas (`RecursionTraceStep`) con indentación por profundidad para entender qué ocurre al bajar y al subir en la pila de llamadas.

---

## 6. Instrucciones para el Agente de IA (Modo Desarrollo Paso a Paso)
1. **No entregues todo el código monolítico de golpe:** Trabaja por fases incrementales y espera confirmación o avances del usuario antes de pasar a la siguiente fase.
2. **Orden de desarrollo recomendado:**
   - **Paso 1:** Definir `TaskNode`, `TreeMetrics` y `RecursionTraceStep` + un árbol de ejemplo y pruebas rápidas en consola.
   - **Paso 2:** Implementar las funciones recursivas en `recursion_engine.py` con soporte opcional de traza (`trace`).
   - **Paso 3:** Construir la base de la interfaz en NiceGUI (visualización del árbol y creación/selección de nodos).
   - **Paso 4:** Integrar métricas recursivas, búsqueda/filtrado y el visor de traza de recursividad.
   - **Paso 5:** Pulir UX, validaciones de entrada y manejo de casos borde (árbol vacío, nodo hoja, valores en cero, nombres duplicados).
3. **Claridad didáctica:** En cada paso, explica brevemente *por qué* se usa recursividad ahí, cuál es el **caso base** y cuál es el **caso recursivo**.
4. **Código limpio y tipado:** Usa *type hints* de Python, docstrings claros y separa la lógica de dominio/recursión de los componentes visuales de NiceGUI.
5. **Pregunta antes de avanzar:** Al cerrar cada paso, propone el siguiente paso concreto y pregunta si desea continuar o ajustar algo.