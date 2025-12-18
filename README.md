# Pipeline de Análisis de Baloncesto con Una Sola Cámara

Especificación de proyecto para construir un sistema de visión por computador reutilizando modelos y notebooks de Roboflow, ejecutado en Google Colab.

---

## 1. Objetivo y alcance

Desarrollar un pipeline reproducible de visión por computador que, a partir de vídeo de una sola cámara lateral fija en un pabellón, permita:

- **Detectar** jugadores, balón y acciones básicas usando modelos pre-entrenados de Roboflow[1]
- **Seguir** jugadores mediante tracking de bounding boxes para obtener trayectorias y tiempo en pista
- **Mapear** posiciones a un plano canónico de pista mediante homografía "ligera" para generar heatmaps y shot charts
- **Opcionalmente**, experimentar con OCR de dorsales para asociar métricas a jugadores concretos

El proyecto se ejecutará inicialmente en **Google Colab**, usando la infraestructura de Roboflow (modelos y notebooks) para minimizar dependencia de hardware local[1][2].

---

## 2. Entorno e infraestructura

### 2.1 Hardware y grabación

- Una cámara lateral fija (mínimo 1080p), situada en lateral alto del pabellón, que vea todo el campo o al menos medio campo
- Iluminación razonablemente uniforme; evitar contraluces extremos
- Vídeos grabados en formato estándar (MP4/H.264) subidos a Google Drive para su uso en Colab[3]

### 2.2 Entorno de ejecución

- **Google Colab / Colab Pro** como entorno principal de prototipado y ejecución
- Almacenamiento de datos (vídeos de entrada, resultados intermedios, salidas) en Google Drive
- SDK de Roboflow (Python) para cargar modelos y ejecutar inferencia desde Colab[1][2]

### 2.3 Dependencias software

roboflow          # SDK de Roboflow
opencv-python     # Visión por computador y homografía
numpy             # Operaciones numéricas
pandas            # Gestión de datos y DataFrames
matplotlib        # Visualización estática
seaborn           # Gráficas avanzadas
Pillow            # Procesamiento de imágenes

Opcionalmente, tracker de cajas: implementación de SORT/ByteTrack en Python[4].

---

## 3. Diseño de datos

### 3.1 Estructura de detecciones (DataFrame base)

Formato de salida en CSV/Parquet para todas las detecciones:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `video_id` | string | Identificador único del vídeo |
| `frame_idx` | int | Número de frame (0-based) |
| `timestamp_s` | float | Marca temporal en segundos |
| `class_name` | string | Clase detectada: player, ball, rim, player_jump_shot, player_layup_dunk, ball_in_basket, etc.[1] |
| `x1, y1, x2, y2` | float | Bounding box en coordenadas de imagen (píxeles) |
| `confidence` | float | Puntuación de confianza del modelo |

### 3.2 Estructura tras tracking

Campos adicionales tras aplicar tracker de cajas:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `track_id` | int | ID único del track (jugador, balón, etc.) |
| `team_id` | int | Reservado para futuras extensiones (clustering de equipos) |
| `jersey_number` | string | Reservado para OCR de dorsales |

### 3.3 Estructura de métricas y salidas

Para cada `video_id` y `track_id`:

- Tiempo total visible (frames × 1/fps)
- Número de intentos de tiro por tipo (jump shot, layup/dunk)[1]
- Número de tiros make/miss (si se implementa clasificación)[5]
- Coordenadas sobre la pista (si hay homografía): trayectorias, posiciones de tiro
- Heatmap: matriz de ocupación/densidad en la pista

---

## 4. Fases del proyecto

### Fase 0 – Preparación y entorno

**Objetivo:** Establecer el entorno de trabajo y validar que el vídeo de entrada es adecuado.

#### Tareas

1. Definir cámara y ángulo "oficiales" del pabellón (posición, altura, zoom) para usar configuración estable a lo largo del proyecto
2. Grabar 1–2 partidos o entrenos de prueba y subir al Drive de trabajo
3. Crear un notebook "maestro" en Colab que:
   - Monte Google Drive
   - Lea los vídeos desde rutas configurables
   - Configure la API key de Roboflow en `secrets` de Colab[1]

#### Entregables

- Notebook `00_setup.ipynb` funcional
- Vídeos de prueba en Drive
- Documento de configuración: posición/altura de cámara, resolución, fps

#### Checklist

- [ ] Cuenta de Roboflow activa con API key
- [ ] Google Drive conectado a Colab
- [ ] Variables de entorno configuradas
- [ ] Lectura de vídeos de prueba exitosa

---

### Fase 1 – Detección con modelos Roboflow

**Objetivo:** Detectar jugadores, balón y acciones básicas en cada frame usando un modelo pre-entrenado.

#### Tareas

1. Seleccionar modelo de Roboflow Universe, preferentemente RF-DETR para baloncesto o plantilla "Basketball Player Detection"[1][6]
2. Crear notebook `01_detection.ipynb` basado en los Colab oficiales de Roboflow (ej: `basketball-ai-how-to-detect-track-and-identify-basketball-players.ipynb`)[2]
3. Implementar bucle que:
   - Lea frames del vídeo a frecuencia configurable (10–15 fps)
   - Ejecute inferencia con el modelo
   - Guarde detecciones en formato CSV definido en sección 3.1
4. Visualizar frames anotados en el notebook para validar resultados en tu ángulo/iluminación

#### Entregables

- CSV/Parquet `detections_raw_<video_id>.csv`
- Notebook `01_detection.ipynb` documentado
- Vídeo anotado de ejemplo (frames procesados)

#### Checklist

- [ ] Modelo de Roboflow cargado exitosamente
- [ ] Inferencia funcionando en frames de prueba
- [ ] CSV de detecciones generado con esquema correcto
- [ ] Visualización de resultados validada cualitativamente

---

### Fase 2 – Tracking y métricas iniciales

**Objetivo:** Añadir tracking de bounding boxes para obtener trayectorias y primeras estadísticas sin homografía.

#### Tareas

1. Elegir tracker de cajas (SORT / ByteTrack / simple IOU tracker) e integrarlo en `02_tracking.ipynb`[4]
2. Cargar `detections_raw_<video_id>.csv` y aplicar tracker para asignar `track_id`, usando solo clases relevantes (player, player_*)
3. Generar y guardar `detections_tracked_<video_id>.csv` con estructura ampliada (sección 3.2)
4. Implementar métricas básicas:
   - Tiempo visible por `track_id`
   - Conteo de acciones (jump shot, layup/dunk) por `track_id` y por vídeo[1][5]
5. Visualizar frames con bboxes + `track_id` superpuestos para validar estabilidad de IDs

#### Entregables

- CSV/Parquet `detections_tracked_<video_id>.csv`
- Gráficas (barras) de acciones por `track_id`
- Notebook `02_tracking.ipynb`
- Vídeo anotado con IDs de jugadores

#### Checklist

- [ ] Tracker funcionando sin "saltos" extremos de IDs
- [ ] Métricas básicas computadas correctamente
- [ ] Formato de datos consistente con Fase 1
- [ ] Visualizaciones validadas por el staff técnico

---

### Fase 3 – Homografía ligera y analytics de pista

**Objetivo:** Mapear posiciones de jugadores y tiros a un plano de pista canónico mediante homografía fija.

#### Tareas

1. Seleccionar 4–8 puntos de referencia visibles en la imagen (esquinas, centro, línea de tiros libres)[7]
2. Definir sus coordenadas correspondientes en diagrama 2D de pista "ideal" (coordenadas FIBA o simplificadas)[7][8]
3. Implementar en `03_homography.ipynb` el cálculo de homografía con OpenCV (`cv2.findHomography`)[7]
4. Para cada detección de clase "player_*":
   - Obtener punto base del jugador (centro inferior de caja)
   - Transformarlo a coordenadas de pista con matriz de homografía[8]
5. Generar:
   - Heatmaps de presencia por `track_id` en la pista
   - Shot chart básico: posición de cada detección de tiro, coloreada por tipo[5][8]

#### Entregables

- Función/módulo `apply_homography()` con homografía paramétrica por pabellón
- Imágenes de heatmaps (PNG/SVG) por jugador
- Imágenes de shot charts (PNG/SVG)
- Notebook `03_homography.ipynb`
- Documento de calibración: puntos de referencia y sus coordenadas

#### Checklist

- [ ] Homografía calibrada correctamente (visualizar algunos puntos transformados)
- [ ] Heatmaps generados sin artefactos extremos
- [ ] Shot charts alineados razonablemente con la pista
- [ ] Exportación de gráficas en formato listo para staff

---

### Fase 4 – OCR de dorsales (opcional)

**Objetivo:** Prototipar OCR de dorsales para asociar métricas a jugadores concretos, sin entrenamiento pesado inicial.

#### Tareas

1. Reutilizar cajas de clase "jersey number" o definir clase adicional en Roboflow si es necesario[1][9]
2. Crear `04_ocr_jerseys.ipynb` que:
   - Recorte regiones de dorsal a partir de `detections_tracked_<video_id>.csv`
   - Pase recortes por modelo OCR (SmolVLM2 de Roboflow u OCR genérico)[1][2]
   - Consolide dorsal por `track_id` combinando información de muchos frames[9]
3. Evaluar cualitativamente la calidad; si es baja, marcar como "experimental"
4. Mantener fichero `roster.csv` donde mapear `team_id + jersey_number → player_name` manualmente[1][9]

#### Entregables

- Prototipo OCR con resultados por `track_id`
- `roster.csv` editable por el staff
- Notebook `04_ocr_jerseys.ipynb`
- Documento de limitaciones y precisión observada

#### Checklist

- [ ] OCR ejecutado sobre vídeos de prueba
- [ ] Consolidación de dorsales por track funcional
- [ ] Evaluación cualitativa documentada
- [ ] `roster.csv` preparado para correcciones manuales (si es necesario)

---

### Fase 5 – Librería interna y orquestación

**Objetivo:** Extraer la lógica estable a una librería Python y dejar Colab como orquestador y UI ligera.

#### Tareas

1. Crear módulo `basket_pipeline.py` con funciones:
   - `run_detection(video_path, model_id) -> detections_raw_df`[1]
   - `run_tracking(detections_raw_df) -> detections_tracked_df`[4]
   - `compute_homography(points_image, points_court) -> H`[7]
   - `apply_homography(detections_tracked_df, H) -> positions_on_court_df`[8]
   - `compute_basic_stats(detections_tracked_df, positions_on_court_df) -> stats_dict / DataFrame`
   - `generate_heatmap(positions_on_court_df, track_id) -> image`
   - `generate_shot_chart(detections_tracked_df, positions_on_court_df) -> image`

2. Refactorizar notebooks (`01`–`04`) para llamar a estas funciones en lugar de contener toda la lógica inline
3. Añadir scripts de exportación de resultados (CSV con métricas, PNG de heatmaps/shot charts) para consumo por staff

#### Entregables

- Módulo `basket_pipeline.py` versionado en repositorio (GitHub o Drive)
- Notebooks simplificados actuando como "front-end"
- Script `export_results.py` para generar reportes
- `requirements.txt` con todas las dependencias
- Documentación de API de `basket_pipeline.py`

#### Checklist

- [ ] Módulo importable sin errores
- [ ] Interfaz de funciones clara y documentada
- [ ] Notebooks simplificados funcionando
- [ ] Exportaciones (CSV, PNG, etc.) completadas
- [ ] Código versionado y accesible

---

## 5. Estrategia de uso de IA

Durante el desarrollo:

- **Pair programming**: Usar IA para adaptar código de los notebooks oficiales de Roboflow a este pipeline específico, pegando fragmentos como contexto[2]
- **Generación de código auxiliar**: Funciones de lectura de vídeo, trackers, visualización y refactorización a módulos Python limpios
- **Revisión arquitectónica**: Emplear IA para validar interfaces entre fases (esquema de DataFrame, funciones de entrada/salida) antes de fijarlas
- **Documentación**: Generar docstrings y README basados en el código implementado

---

## 6. Criterios de éxito

### Mínimo viable (MVP)

- ✅ Fase 2 completada: generación de vídeo anotado con jugadores, IDs y métricas de acciones por "jugador" (track) sin homografía[4]
- ✅ Tiempo de procesamiento aceptable en Colab (<2–3 h de computación para un partido a fps reducido)

### Fase 3 completada

- ✅ Heatmaps y shot charts razonables en plano de pista
- ✅ Verificación cualitativa por cuerpo técnico
- ✅ Concordancia visual entre posiciones detectadas y ubicación real en pista

### Fase 4 completada (optativo)

- ✅ OCR prototipado y evaluado
- ✅ Precisión documentada (incluso si experimental)

### Fase 5 completada

- ✅ Pipeline consolidado en librería Python reutilizable
- ✅ Exportaciones automáticas de reportes funcionales
- ✅ Posibilidad de migración posterior a servidor propio sin cambios de lógica

---

## 7. Roadmap temporal indicativo

| Fase | Duración estimada | Milestones |
|------|-------------------|-----------|
| 0 – Preparación | 1–2 días | Entorno funcionando, vídeos de prueba |
| 1 – Detección | 2–3 días | Detecciones en CSV, validación visual |
| 2 – Tracking | 3–4 días | Tracking estable, métricas básicas |
| 3 – Homografía | 4–5 días | Shot charts y heatmaps, calibración validada |
| 4 – OCR (opcional) | 3–5 días | Prototipo OCR, evaluación de precisión |
| 5 – Librería | 2–3 días | Módulo consolidado, exportaciones automáticas |

**Total estimado: 15–22 días** de trabajo efectivo (no lineal; depende de familiaridad con Colab y visión por computador).

---

## 8. Infraestructura de versión y documentación

- **Repositorio**: GitHub o GitLab (preferible si utilizas internamente con el equipo)
- **Documentación**: README.md en raíz, docstrings en código Python, Markdown con notas de calibración por pabellón
- **Versionado de datos**: Mantener estructura clara de carpetas Drive con `raw_videos/`, `detections/`, `results/`
- **CI/CD optativo**: Integración con GitHub Actions o equivalente para validación de código

---

## 9. Notas de implementación clave

- **No sobeingenierizar SAM2**: Un tracker de cajas simple es suficiente para este caso de uso; SAM2 queda como extensión futura si la precisión de tracking no es suficiente
- **Homografía fija al inicio**: Calibración manual de 4–8 puntos clave es mucho más rápido que entrenar un modelo de keypoints de pista; se puede mejorar más adelante
- **OCR no crítico en MVP**: Postergar fine-tuning de SmolVLM2; usar OCR genérico o manual hasta que el resto del pipeline esté estable
- **Formato de datos único**: Mantener un DataFrame estándar a lo largo de todas las fases; cada nueva fase solo añade columnas, nunca redefine las existentes
- **Reproducibilidad**: Documentar versiones de librerías, parámetros de modelo, y puntos de calibración de homografía para poder replicar en nuevos vídeos/pabellones

---

## Referencias

[1] Roboflow Basketball Player Detection Blog. (2025). How to Detect, Track, and Identify Basketball Players with Computer Vision. https://blog.roboflow.com/identify-basketball-players/

[2] Skalski, P. (2025). Basketball AI with RF-DETR, SAM2, and SmolVLM2. YouTube Channel. https://www.youtube.com/watch?v=yGQb9KkvQ1Q

[3] ARwall. (2025). Best Auto Tracking Camera for Basketball Guide. https://arwall.co/blogs/arwall-blogs/auto-tracking-camera-for-basketball

[4] Computer Vision Tracking. Sort, ByteTrack, and DeepSort implementations. GitHub Repositories.

[5] Roboflow. (2025). Detect NBA 3 Second Violations with AI. https://blog.roboflow.com/detect-3-second-violation-ai-basketball/

[6] Roboflow Universe. Basketball Player Detection Dataset. https://universe.roboflow.com/basketball-tracking

[7] Roboflow Blog. (2025). Camera Calibration in Sports with Keypoints. https://blog.roboflow.com/camera-calibration-sports-computer-vision/

[8] Computer Vision Enabled Basketball Analytics. Towards AI. https://pub.towardsai.net/computer-vision-enabled-basketball-analytics-c00c68217e35

[9] Roboflow Basketball Jersey Number OCR Dataset. https://universe.roboflow.com/roboflow-jvuqo/basketball-jersey-numbers-ocr
