
Roadmap Saski


# Roadmap de Desarrollo – Saski Analytics Pipeline

Aplicación funcional para análisis de baloncesto con una sola cámara lateral en Google Colab.

---

## Visión general

Tres sprints (aproximadamente 3–5 semanas), cada uno con entregable enseñable. La estrategia es "de mínimo viable a pulido", reutilizando al máximo los recursos de Roboflow.

---

## 🎯 Sprint 1 – MVP Básico (1–2 semanas)

**Objetivo**: Notebook funcional que carga un vídeo, ejecuta detección + tracking y devuelve un vídeo anotado + métricas iniciales.

**Resultado enseñable**: "Con una cámara lateral y un Colab saco un vídeo anotado con jugadores identificados y estadísticas automáticas".

### Tarea 1.1 – Clonar y adaptar notebook base de Roboflow

- [X] Acceder a la página oficial: `basketball-ai-how-to-detect-track-and-identify-basketball-players.ipynb` (GitHub Roboflow)[1]
- [X] Crear un nuevo notebook en Colab: `MVP_01_detection_tracking.ipynb` → Adaptado a `PoC1.ipynb` para entorno local
- [X] Copiar las celdas de setup (imports, API key Roboflow, montaje Drive)
- [X] Adaptar rutas: cambiar paths de vídeos de ejemplo → Adaptado para Windows local (`videos/source/`, `videos/output/`)
- [X] Ejecutar con un vídeo de prueba del repo de NBA (partido/entreno pequeño, máximo 5 minutos)
- [ ] Ejecutar con un vídeo de prueba propio (partido/entreno pequeño, máximo 5 minutos)
- [X] Validar que se cargan frames correctamente

**Checklist**:
- [X] API key Roboflow funcional
- [X] Entorno local configurado (en lugar de Drive montado)
- [X] Vídeo de prueba legible
- [X] Primeros frames mostrados en notebook

---

### Tarea 1.2 – Integrar detección RF-DETR desde Roboflow

- [X] En el notebook, usar el modelo "Basketball Player Detection" publicado en Roboflow Universe[2]
- [X] Cargar el modelo con `roboflow.get_model("basketball-player-detection/...")`
- [X] Implementar un bucle que:
  - Lee frames cada 0.1 segundos (aproximadamente 10 fps)
  - Ejecuta inferencia
  - Guarda detecciones en una lista Python: `[frame_idx, class_name, x1, y1, x2, y2, confidence]`
- [X] Generar un CSV temporal con las detecciones: `detections_raw.csv`
- [X] Visualizar 3–5 frames anotados para validar que el modelo funciona en tu ángulo de cámara

**Checklist**:
- [X] Modelo cargado sin errores
- [X] Inferencia ejecutada en frames de prueba
- [X] CSV con esquema correcto generado
- [X] Visualización de frames con bboxes correcta

---

### Tarea 1.3 – Integrar tracking básico

- [X] Añadir librería de tracking: usar SAM2 (Segment Anything Model 2) para tracking robusto con segmentación
- [X] Cargar `detections_raw.csv` generado en 1.2
- [X] Aplicar tracker sobre las detecciones, asignando `track_id` a cada jugador
- [X] Filtrar solo clase `player` y subclases (`player_jump_shot`, `player_layup_dunk`, etc.)
- [X] Guardar detecciones + track_id en nuevo CSV: `detections_tracked.csv`
- [X] Visualizar frames con bboxes + track_id superpuestos (usar colores distintos por ID)
- [X] Generar vídeo de salida: 30–60 segundos anotado con IDs (para demo)

**Checklist**:
- [X] Tracking ejecutado sin saltos extremos de IDs (100% cobertura con SAM2)
- [X] CSV con track_id generado correctamente
- [X] Frames visualizados con colores/IDs legibles
- [X] Vídeo de salida generado (MP4, comprimido con H.264 para compatibilidad web)

---

### Tarea 1.4 – Calcular métricas básicas

- [X] Cargar `detections_tracked.csv`
- [X] Calcular por `track_id`:
  - Primer frame donde aparece – último frame: **tiempo visible** (en segundos)
  - Contar detecciones de clase `player_jump_shot`: **intentos de tiro (tiro de 3)**
  - Contar detecciones de clase `player_layup_dunk`: **intentos de layup/mate**
  - Calcular tiempo con `player-in-possession`: **tiempo con balón en posesión** (en segundos)
- [X] Generar tabla resumen: `stats_sprint1.csv` con columnas `track_id, tiempo_visible_s, tiempo_posesion_s, tiros_3, layups`
- [X] Generar gráfica simple (barras): nº de intentos por track_id, coloreada por tipo de acción
- [X] Exportar gráfica como PNG

**Checklist**:
- [X] Métricas calculadas correctamente
- [X] CSV de stats generado
- [X] Gráfica visible y comprensible
- [X] PNG exportado con resolución legible

---

### Tarea 1.5 – Documentar y empaquetar Sprint 1

- [ ] Crear un README pequeño en el notebook: "Cómo usar Sprint 1"
  - Instrucciones de carga de vídeo
  - Parámetros configurables (fps, duración máxima)
  - Resultados esperados
- [ ] Colocar todo en una carpeta: `sprint_1_mvp/`
  - Notebook `MVP_01_detection_tracking.ipynb`
  - Vídeo de salida anotado
  - CSV de stats
  - PNG de gráfica
- [ ] Grabar un vídeo de demostración (5 minutos): "Aquí subo un vídeo, aquí espero, aquí veo los resultados"
- [ ] Preparar un pequeño pitch: "Esto es lo que hemos conseguido con una cámara y un notebook"

**Checklist**:
- [ ] README redactado
- [ ] Carpeta Sprint 1 organizada
- [ ] Vídeo demo grabado
- [ ] Pitch escrito (2–3 párrafos)
- [ ] Compartido con stakeholders (staff técnico)

---

## 🎯 Sprint 2 – Homografía + Visualizaciones "WOW" (2–3 semanas)

**Objetivo**: Mapear posiciones a la pista real y generar heatmaps + shot charts que se ven "profesionales".

**Resultado enseñable**: "Aquí ves dónde estaban los jugadores en la pista en tiempo real, y dónde lanzaron tiros".

### Tarea 2.1 – Calibración manual de homografía

- [ ] En un frame cualquiera del vídeo, identificar **4–8 puntos de referencia visibles** en la pista:
  - Esquinas del rectángulo de juego (4 puntos mínimos)
  - Centro de la pista
  - Intersección de línea de fondo y línea de tiros libres (si es visible)
- [ ] Para cada punto, anotar sus coordenadas en píxeles en el frame: `(x_pixel, y_pixel)`
- [ ] Crear un fichero de referencia `homography_calibration.txt` o `.json`:
  points_image = [
    (100, 50),    # esquina superior izquierda
    (920, 50),    # esquina superior derecha
    (920, 470),   # esquina inferior derecha
    (100, 470),   # esquina inferior izquierda
    ...
  ]
  points_court = [
    (0, 0),       # esquina superior izquierda (coordenadas normalizadas 0–1 o píxeles de pista)
    (94, 0),      # (en pies o unidades de pista, p.ej. FIBA: 94 pies de ancho)
    (94, 50),
    (0, 50),
    ...
  ]
- [ ] Documentar la fecha, vídeo utilizado y puntos seleccionados

**Checklist**:
- [ ] 4–8 puntos identificados en un frame claro
- [ ] Coordenadas anotadas correctamente
- [ ] Fichero de calibración creado y guardado
- [ ] Comentarios/notas sobre cada punto (para validaciones futuras)

---

### Tarea 2.2 – Calcular matriz de homografía con OpenCV

- [ ] Crear notebook `Sprint2_01_homography.ipynb`
- [ ] Cargar fichero de calibración de 2.1
- [ ] Usar OpenCV para calcular la matriz de homografía:
  import cv2
  points_image = np.array([...], dtype=np.float32)
  points_court = np.array([...], dtype=np.float32)
  H, status = cv2.findHomography(points_image, points_court)
- [ ] Guardar matriz H en un fichero `.npy` para reutilizar
- [ ] Validar transformación: tomar algunos puntos origen, transformarlos y visualizar sobre una imagen de pista canónica
- [ ] Si las posiciones transformadas están "razonablemente cerca" de lo esperado, la calibración es buena; si no, iterar 2.1

**Checklist**:
- [ ] Matriz H calculada exitosamente
- [ ] H guardada en fichero `.npy`
- [ ] Validación visual completada
- [ ] Notas de precisión documentadas (ej: "±5 píxeles de error visual")

---

### Tarea 2.3 – Transformar posiciones de jugadores a plano de pista

- [ ] Continuar en notebook `Sprint2_01_homography.ipynb` o crear nuevo `Sprint2_02_positions_on_court.ipynb`
- [ ] Cargar `detections_tracked.csv` del Sprint 1
- [ ] Para cada detección de clase `player` o `player_*`:
  - Extraer el punto base: centro inferior del bbox = `(x_center, y_bottom)` donde `x_center = (x1 + x2) / 2`, `y_bottom = y2`
  - Transformar con H: `point_court = cv2.perspectiveTransform(point_image, H)`
  - Guardar en nuevo DataFrame: `positions_on_court.csv` con columnas `frame_idx, track_id, x_court, y_court, class_name`
- [ ] Visualizar algunos frames: dibujar puntos transformados sobre una imagen de pista canónica FIBA (puede ser PNG descargado de internet)
- [ ] Generar vídeo pequeño (30–60 seg) mostrando los puntos moviéndose sobre la pista

**Checklist**:
- [ ] Transformación de puntos ejecutada
- [ ] CSV `positions_on_court.csv` generado
- [ ] Visualización sobre pista canónica correcta
- [ ] Vídeo pequeño de posiciones generado

---

### Tarea 2.4 – Generar heatmaps por jugador

- [ ] Crear notebook `Sprint2_03_heatmaps.ipynb`
- [ ] Cargar `positions_on_court.csv`
- [ ] Para cada `track_id` único:
  - Recolectar todos los puntos (x_court, y_court) del jugador a lo largo del vídeo
  - Crear una matriz 2D que represente la pista: `heatmap = np.zeros((altura, ancho))`
  - Para cada punto, incrementar el valor en la celda correspondiente (ej: sumar 1)
  - Normalizar a [0, 1] para visualización
  - Generar imagen con colormap (ej: matplotlib `plt.imshow(heatmap, cmap='hot')`)
  - Superponer sobre imagen de pista canónica para contexto visual
  - Guardar PNG: `heatmap_track_{track_id}.png`
- [ ] Opcionalmente, generar un único heatmap "promedio" de todo el equipo (sumando todos los tracks)

**Checklist**:
- [ ] Bucle heatmap por track_id completado
- [ ] PNGs generados con buena resolución (mínimo 800×600)
- [ ] Colormaps legibles (contraste claro entre zonas frías y calientes)
- [ ] Superposición con pista visible

---

### Tarea 2.5 – Generar shot chart

- [ ] Crear o continuar en notebook `Sprint2_03_heatmaps.ipynb`
- [ ] Cargar `positions_on_court.csv` y `detections_tracked.csv`
- [ ] Filtrar detecciones donde `class_name` es `player_jump_shot` o `player_layup_dunk` (intentos de tiro)
- [ ] Para cada intento:
  - Obtener su posición transformada desde `positions_on_court.csv` (buscar frame + track_id correspondiente)
  - Dibujar como punto en la pista canónica
  - Color: rojo si es tiro de 3 (detección `player_jump_shot`), naranja si layup/dunk
- [ ] Opcionalmente, si hay información de resultado (make/miss), usar colores: verde para encestado, rojo para fallo
- [ ] Generar PNG: `shot_chart_team.png` o `shot_chart_track_{track_id}.png`
- [ ] Superponer sobre imagen de pista

**Checklist**:
- [ ] Detecciones de tiros filtradas correctamente
- [ ] Puntos dibujados en posiciones correctas
- [ ] Colores diferenciados legibles
- [ ] PNG generado con pista de fondo
- [ ] Se ve "profesional" (tipo NBA/EuroBasket)

---

### Tarea 2.6 – Integración en un único notebook "demo"

- [ ] Crear notebook `Sprint2_DEMO.ipynb` que consolide todo:
  1. Cargar vídeo
  2. Ejecutar detección + tracking (reutilizar del Sprint 1)
  3. Cargar/aplicar homografía
  4. Generar heatmaps
  5. Generar shot charts
  6. Mostrar visualizaciones finales
- [ ] Parametrizar: permitir cambiar vídeo de entrada sin tocar código
- [ ] Añadir comentarios y secciones claras
- [ ] Medir tiempo total de ejecución y anotar

**Checklist**:
- [ ] Notebook funciona end-to-end en un único run
- [ ] Tiempo de ejecución <15 minutos en Colab (con GPU)
- [ ] Salidas (heatmaps, shot charts) visibles dentro del notebook
- [ ] Fácil de seguir para alguien ajeno al proyecto

---

### Tarea 2.7 – Documentación y demostración Sprint 2

- [ ] Actualizar README con instrucciones para Sprint 2
- [ ] Crear carpeta Drive: `sprint_2_homography/`
  - Notebook `Sprint2_DEMO.ipynb`
  - Fichero `homography_calibration.json`
  - Matriz H (fichero `.npy`)
  - PNGs de heatmaps y shot charts de ejemplo
- [ ] Grabar vídeo demo (10 minutos máximo):
  - Mostrar cómo se sube un vídeo
  - Ejecutar el pipeline completo
  - Mostrar resultados finales (heatmaps, shot charts)
  - Explicar qué significan los colores/formas
- [ ] Redactar un párrafo sobre precisión observada y limitaciones

**Checklist**:
- [ ] README actualizado
- [ ] Carpeta Sprint 2 organizada
- [ ] Vídeo demo grabado y compartido
- [ ] Métricas de precisión documentadas (ej: "heatmaps ±10% de exactitud visual")
- [ ] Feedback inicial del staff técnico recogido

---

## 🎯 Sprint 3 – Refactor + "App Demo" (2–3 semanas)

**Objetivo**: Convertir los notebooks en algo que parezca "aplicación", aunque siga siendo Colab "por debajo". Agregar módulo reutilizable.

**Resultado enseñable**: Un único notebook que se ve limpio, parametrizado, y con un flujo visual claro (carga vídeo → ejecuta → visualiza resultados).

### Tarea 3.1 – Refactorizar a módulo Python reutilizable

- [ ] Crear archivo Python `basket_pipeline.py` (guardarlo en Drive o en repo)
- [ ] Extraer funciones principales:
  def run_detection(video_path: str, model_id: str) -> pd.DataFrame:
      """Ejecuta detección y devuelve DataFrame con detecciones"""
      ...
      return detections_df

  def run_tracking(detections_df: pd.DataFrame) -> pd.DataFrame:
      """Aplica tracking a detecciones"""
      ...
      return detections_tracked_df

  def compute_homography(calib_file: str) -> np.ndarray:
      """Carga/calcula matriz de homografía"""
      ...
      return H

  def transform_positions(detections_df: pd.DataFrame, H: np.ndarray) -> pd.DataFrame:
      """Transforma posiciones a plano de pista"""
      ...
      return positions_on_court_df

  def generate_heatmap(positions_df: pd.DataFrame, track_id: int) -> Image:
      """Genera heatmap para un jugador"""
      ...
      return heatmap_image

  def generate_shot_chart(positions_df: pd.DataFrame, detections_df: pd.DataFrame) -> Image:
      """Genera shot chart del equipo"""
      ...
      return shot_chart_image
- [ ] Añadir docstrings a cada función (qué reciben, qué devuelven)
- [ ] Crear fichero `requirements.txt` con todas las librerías necesarias

**Checklist**:
- [ ] `basket_pipeline.py` sin errores de sintaxis
- [ ] Cada función testeable independientemente
- [ ] Docstrings completos
- [ ] `requirements.txt` actualizado
- [ ] Guardado en Drive/repo accesible

---

### Tarea 3.2 – Crear notebook "APP DEMO" único y limpio

- [ ] Crear notebook `APP_DEMO.ipynb` (el que mostrarás a stakeholders)
- [ ] Estructura del notebook (claro y ordenado):
  # Saski Analytics – Aplicación Demo

  ## 1. Setup (setup cells, sin output, colapsables)
     - Imports
     - Montaje Drive
     - Carga de `basket_pipeline.py`

  ## 2. Configuración de entrada (celdas parametrizables)
     - Seleccionar vídeo desde Drive
     - Parámetros: fps, duración máxima, modelo Roboflow

  ## 3. Ejecución del pipeline
     - Botón virtual (o comentario claro: "Ejecuta la siguiente celda")
     - Llamar a funciones de `basket_pipeline.py`
     - Mostrar barras de progreso

  ## 4. Visualización de resultados
     - Video anotado (incrustado)
     - Heatmaps (grid de imágenes si hay múltiples tracks)
     - Shot chart (imagen grande, destacada)
     - Tabla de estadísticas (tiempo, intentos, etc.)

  ## 5. Exportación de resultados
     - Botón para descargar CSV, PNGs
     - Instrucciones claras
- [ ] Usar estilos Markdown claros (títulos grandes, colores, emojis si es apropiado)
- [ ] Probar end-to-end en un vídeo nuevo (no el de entrenamiento)

**Checklist**:
- [ ] Notebook estructurado y fácil de leer
- [ ] Cada sección con propósito claro
- [ ] Tiempo total <10 minutos en Colab Pro
- [ ] Sin celdas de "debug" visibles (colapsadas o removidas)
- [ ] Funcionalmente correcto

---

### Tarea 3.3 – Añadir interfaz de configuración básica

- [ ] En la sección "2. Configuración" del notebook:
  - Slider para seleccionar fps (5–30 fps, por defecto 10)
  - Slider para duración máxima (10–300 segundos, por defecto 60)
  - Dropdown (o text input) para elegir vídeo desde Drive
- [ ] Mostrar vista previa del primer frame del vídeo seleccionado
- [ ] Opcional: checkbox para "generar solo heatmaps", "solo shot chart", etc.
- [ ] Guardar parámetros en una variable `config` que pasa a las funciones

**Checklist**:
- [ ] Widgets funcionales (sliders, dropdowns)
- [ ] Valores por defecto razonables
- [ ] Vista previa del vídeo funcionando
- [ ] Config correctamente pasada al pipeline

---

### Tarea 3.4 – Mejorar visualizaciones para "demostración"

- [ ] Heatmaps:
  - Aumentar tamaño (mínimo 800×600)
  - Añadir leyenda con escala de colores
  - Superponer nombre del jugador (track_id) en grande
- [ ] Shot chart:
  - Aumentar tamaño (mínimo 1000×600)
  - Añadir leyenda: "Rojo = Tiro de 3", "Naranja = Layup/Dunk"
  - Opcional: diferentes símbolos para make/miss
- [ ] Tabla de estadísticas:
  - Formato limpio (bordes, colores alternados)
  - Ordenada por métrica interesante (tiempo visible, intentos, etc.)
  - Top 3 destacados visualmente
- [ ] Vídeo anotado:
  - Resolución mínima 720p para que se vea bien
  - Sobreimpresos claros (IDs en números grandes, borde de colors por equipo)

**Checklist**:
- [ ] Visualizaciones se ven "profesionales"
- [ ] Legibles incluso en presentación (proyector)
- [ ] Colores contrastados
- [ ] Se distingue fácilmente qué es cada visualización

---

### Tarea 3.5 – Documentación final y guía de usuario

- [ ] Redactar documento `USER_GUIDE.md`:
  - Instrucciones de inicio rápido (3 pasos)
  - Qué necesitas (Colab, Drive, API key Roboflow)
  - Cómo preparar un vídeo
  - Interpretación de resultados
  - Limitaciones conocidas
- [ ] Crear documento `TECHNICAL_README.md`:
  - Estructura del código (`basket_pipeline.py`)
  - Cómo extender (agregar nuevas métricas, cambiar tracker)
  - Calibración de homografía
  - Troubleshooting común
- [ ] Grabar vídeo final de demostración (15–20 minutos):
  - Explicar qué es el proyecto (contexto)
  - Mostrar vídeo de entrada
  - Ejecutar APP_DEMO.ipynb completo
  - Explicar cada resultado
  - Casos de uso prácticos para el club

**Checklist**:
- [ ] `USER_GUIDE.md` claro y conciso
- [ ] `TECHNICAL_README.md` para desarrolladores
- [ ] Vídeo demo completo grabado
- [ ] Imágenes/screenshots incluidos en documentación
- [ ] Compartido con stakeholders

---

### Tarea 3.6 – Preparación para producción (opcional)

- [ ] Si quieres llegar más allá, script de exportación automática:
  # export_results.py
  def export_all_results(video_id: str, output_dir: str):
      """Exporta CSV, PNGs, JSON con todos los resultados"""
      # Guardar stats en CSV
      # Guardar heatmaps en PNG
      # Guardar shot chart en PNG
      # Crear fichero JSON con metadata
- [ ] Crear archivo `config.yaml` para parámetros globales (rutas, modelos, etc.)
- [ ] Script de validación básica: comprobar que entrada es vídeo válido, que API key es válida, etc.

**Checklist**:
- [ ] `export_results.py` funcional
- [ ] `config.yaml` con parámetros clave
- [ ] Script de validación creado
- [ ] (Opcional pero recomendado)

---

### Tarea 3.7 – Empaquetado y cierre

- [ ] Crear carpeta final en Drive: `basketball_ai_app/`
  - `APP_DEMO.ipynb` (el notebook principal)
  - `basket_pipeline.py`
  - `homography_calibration.json`
  - `USER_GUIDE.md`
  - `TECHNICAL_README.md`
  - `requirements.txt`
  - Subcarpeta `examples/`: vídeos de ejemplo y resultados esperados
  - Subcarpeta `calibration_data/`: puntos de calibración por pabellón (si aplica)
- [ ] Crear un GitHub repo (si quieres versionado público):
  - Push de todo el código
  - README.md apuntando a documentación
  - Badge de "Proyecto de IA" / "Computer Vision"
- [ ] Redactar un documento de "Lecciones aprendidas" para referencia futura:
  - Qué funcionó bien
  - Qué fue difícil
  - Próximos pasos / mejoras

**Checklist**:
- [ ] Carpeta final organizada
- [ ] Repo GitHub creado (si aplica)
- [ ] Todos los ficheros presentes
- [ ] Documentación completa
- [ ] Lecciones aprendidas documentadas

---

## 📊 Tabla resumen: Sprints y Tareas

| Sprint | Tarea | Duración est. | Entregable |
|--------|-------|---------------|-----------|
| **1** | 1.1 – Setup Colab | 1–2 h | Notebook base funcionando |
| | 1.2 – Detección | 2–3 h | CSV de detecciones |
| | 1.3 – Tracking | 3–4 h | Vídeo anotado con IDs |
| | 1.4 – Métricas | 2–3 h | CSV stats, gráfica PNG |
| | 1.5 – Documentación | 2–3 h | README, vídeo demo, pitch |
| **Total Sprint 1** | **5 tareas** | **10–16 h** | **MVP enseñable** |
| | | | |
| **2** | 2.1 – Calibración homografía | 2–3 h | Fichero calibración |
| | 2.2 – Calcular H | 1–2 h | Matriz H guardada |
| | 2.3 – Transformar posiciones | 2–3 h | CSV positions_on_court |
| | 2.4 – Heatmaps | 3–4 h | PNGs de heatmaps |
| | 2.5 – Shot chart | 2–3 h | PNG shot chart |
| | 2.6 – Integración demo | 2–3 h | Notebook unificado |
| | 2.7 – Documentación | 2–3 h | README actualizado, vídeo demo |
| **Total Sprint 2** | **7 tareas** | **15–22 h** | **App visualización profesional** |
| | | | |
| **3** | 3.1 – Refactorizar módulo | 4–5 h | `basket_pipeline.py` |
| | 3.2 – Notebook APP DEMO | 3–4 h | Notebook limpio |
| | 3.3 – Interfaz configuración | 2–3 h | Widgets funcionando |
| | 3.4 – Mejorar visualizaciones | 2–3 h | Assets profesionales |
| | 3.5 – Documentación final | 3–4 h | Guías completas + vídeo |
| | 3.6 – Exportación (opt.) | 2–3 h | Scripts export |
| | 3.7 – Empaquetado | 2–3 h | Carpeta/repo final |
| **Total Sprint 3** | **7 tareas** | **18–25 h** | **App producción-ready** |
| | | | |
| **TOTAL PROYECTO** | **19 tareas** | **43–63 h** | **Aplicación funcional y enseñable** |

---

## 🎬 Hitos clave (Milestones)

### Fin de Sprint 1 (semana 1–2)
- ✅ Vídeo anotado con jugadores identificados
- ✅ Primeras métricas (tiempo en pista, intentos)
- ✅ Demo grabado mostrando flujo completo

### Fin de Sprint 2 (semana 3–4)
- ✅ Heatmaps por jugador en plano de pista
- ✅ Shot chart visualmente atractivo
- ✅ Calibración de homografía validada
- ✅ Notebook unificado ejecutable

### Fin de Sprint 3 (semana 5)
- ✅ Código refactorizado y modular
- ✅ APP_DEMO.ipynb listo para mostrar a stakeholders
- ✅ Documentación completa
- ✅ Repositorio versionado (GitHub opcional)
- ✅ Video de demostración final (15–20 min)

---

## 💡 Consejos prácticos

1. **Tiempo real vs. post-process**: Todo este pipeline es para análisis post-partido. No esperes tiempo real; Colab tarda 5–15 minutos por partido de 40 min.

2. **Reutiliza lo máximo**: Los Colab oficiales de Roboflow ya hacen 80% del trabajo. Tu esfuerzo principal es **adaptación + integración + visualización**.

3. **Valida cualitativamente**: Al final de cada sprint, muestra resultados al cuerpo técnico. Su feedback es oro para prioridades.

4. **Calibración es crítica**: La homografía en Sprint 2 será tan buena como tus 4–8 puntos iniciales. Invierte tiempo en esto.

5. **Modularidad**: El refactor de Sprint 3 te permitirá migrar luego a un servidor propio, añadir nuevas métricas, o entrenar modelos específicos sin reescribir todo.

6. **IA como pair programmer**: Usa Claude/ChatGPT durante todo esto. Pega fragmentos de notebooks de Roboflow y pide "adaptaciones", no reescrituras.

---

## 📚 Referencias clave

[1] Roboflow Basketball AI Notebooks. https://github.com/roboflow-ai/notebooks

[2] Basketball Player Detection Model. Roboflow Universe. https://universe.roboflow.com/

[3] Supervision Library for Tracking. https://github.com/roboflow/supervision

[4] OpenCV Homography & Perspective Transform. https://docs.opencv.org/master/d9/dab/tutorial_homography.html

[5] SkalskiP Basketball AI Tutorial (Referencia arquitectónica). https://www.youtube.com/watch?v=yGQb9KkvQ1Q
