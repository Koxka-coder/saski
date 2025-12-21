# CLAUDE CONTEXT - Proyecto Saski Analytics

**Archivo de contexto para Claude Code | Última actualización: 2025-12-19**

---

## 📋 Resumen Ejecutivo

**Saski Analytics** es un pipeline de análisis de baloncesto basado en visión por computador que procesa vídeo de una sola cámara lateral fija para:

- Detectar jugadores, balón y acciones (tiros, layups, etc.)
- Seguir jugadores mediante tracking para obtener trayectorias
- Mapear posiciones a un plano canónico de pista (homografía)
- Generar heatmaps y shot charts profesionales
- (Opcional) OCR de dorsales para identificar jugadores

**Entorno de ejecución:** Inicialmente Google Colab, actualmente adaptado a entorno local Windows.

**Stack tecnológico:**
- Roboflow SDK (modelos pre-entrenados RF-DETR)
- SAM2 (Segment Anything Model 2) para tracking robusto
- OpenCV para homografía y procesamiento de vídeo
- Python (numpy, pandas, matplotlib, seaborn)

---

## 🎯 Objetivo del Proyecto

Crear un sistema reproducible que permita al staff técnico de baloncesto analizar partidos mediante:
1. Métricas automáticas (tiempo en pista, intentos de tiro, posesiones)
2. Visualizaciones profesionales (heatmaps de ocupación, shot charts)
3. Identificación de jugadores (mediante tracking + OCR de dorsales)

Todo ejecutado desde un notebook parametrizable sin necesidad de hardware especializado.

---

## 📂 Estructura del Proyecto

```
saski/
├── README.md                    # Especificación técnica completa
├── PoC-Roadmap.md              # Roadmap detallado por sprints
├── CLAUDE_CONTEXT.md           # ESTE ARCHIVO - contexto rápido
├── SPRINT2_SETUP.md            # Guía de setup Sprint 2
├── PoC/
│   └── PoC1.ipynb              # ⭐ NOTEBOOK PRINCIPAL (Sprint 1 + Sprint 2)
├── basket_pipeline.py          # Módulo Python (futuro - Sprint 3)
├── videos/
│   ├── source/                 # Vídeos de entrada
│   └── output/                 # Vídeos procesados
├── detections/                 # CSVs con detecciones y tracking
├── results/                    # Heatmaps, shot charts, estadísticas
└── calibration/                # Datos de homografía por pabellón
    └── README_CALIBRATION.md   # Guía de calibración
```

---

## 🚀 Estado Actual del Proyecto

### ✅ Sprint 1 - MVP Básico [COMPLETADO]

**Objetivo:** Notebook funcional que detecta, trackea y genera estadísticas básicas.

#### Todas las Tareas Completadas

**Tarea 1.1 - Setup Entorno:**
- ✅ Adaptado notebook base de Roboflow a entorno local Windows
- ✅ Configuradas rutas locales (`videos/source/`, `videos/output/`)
- ✅ API key Roboflow configurada
- ✅ Vídeo de prueba NBA cargado y validado

**Tarea 1.2 - Detección RF-DETR:**
- ✅ Modelo "Basketball Player Detection" integrado
- ✅ Inferencia funcionando a 10 fps
- ✅ CSV `detections_raw.csv` generado con esquema correcto
- ✅ Visualización de frames con bounding boxes validada

**Tarea 1.3 - Tracking SAM2:**
- ✅ SAM2 integrado para tracking robusto con segmentación
- ✅ CSV `detections_tracked.csv` generado con `track_id`
- ✅ Vídeo de salida con IDs generado (MP4/H.264)
- ✅ Tracking 100% cobertura sin saltos de IDs

**Tarea 1.4 - Métricas Básicas:**
- ✅ CSV `stats_sprint1.csv` generado con métricas completas
- ✅ Gráfica de barras por track_id exportada a PNG
- ✅ Métricas: tiempo visible, tiempo posesión, tiros_3, layups

**Estado:** Sprint 1 COMPLETADO. Listo para Sprint 2.

---

### ⏳ Sprint 2 - Homografía + Visualizaciones [EN PROGRESO]

**Objetivo:** Mapear posiciones a pista real y generar heatmaps + shot charts profesionales.

#### Tareas Completadas

**Preparación Sprint 2:**
- ✅ Sprint 2 integrado en `PoC/PoC1.ipynb` (celdas 62-99)
- ✅ Herramienta interactiva de selección de puntos implementada
- ✅ Sistema de validación de calibración implementado
- ✅ Carpeta `calibration/` creada
- ✅ Documentación `README_CALIBRATION.md` completa
- ✅ Guía `SPRINT2_SETUP.md` creada

**Tarea 2.1 - Calibración Manual de Homografía:**
- ⏳ Ejecutar notebook con vídeo propio
- [ ] Identificar 4-8 puntos de referencia visibles en la pista
- [ ] Seleccionar puntos interactivamente
- [ ] Generar fichero `homography_calibration.json`
- [ ] Validar error de reproyección < 1.0m

---

## 📊 Esquema de Datos

### Detecciones Base (`detections_raw.csv`)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `video_id` | string | Identificador del vídeo |
| `frame_idx` | int | Número de frame (0-based) |
| `timestamp_s` | float | Marca temporal en segundos |
| `class_name` | string | player, ball, player_jump_shot, player_layup_dunk, ball_in_basket, etc. |
| `x1, y1, x2, y2` | float | Bounding box en píxeles |
| `confidence` | float | Confianza del modelo |

### Detecciones con Tracking (`detections_tracked.csv`)

Añade a lo anterior:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `track_id` | int | ID único del track (jugador) |
| `team_id` | int | Reservado para clustering de equipos |
| `jersey_number` | string | Reservado para OCR |

### Métricas por Jugador (`stats_sprint1.csv`)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `track_id` | int | ID del jugador |
| `tiempo_visible_s` | float | Tiempo total en pista |
| `tiempo_posesion_s` | float | Tiempo con balón |
| `tiros_3` | int | Intentos de tiro jump shot |
| `layups` | int | Intentos layup/dunk |

---

## 🔧 Configuración Técnica

### Dependencias Clave

```python
roboflow          # SDK de Roboflow para modelos
opencv-python     # Procesamiento de vídeo y homografía
numpy             # Operaciones numéricas
pandas            # DataFrames
matplotlib        # Visualización
seaborn           # Gráficas avanzadas
Pillow            # Procesamiento de imágenes
sam2              # Tracking con Segment Anything Model 2
```

### Parámetros Configurables

- **FPS procesado:** 10 fps (configurable 5-30)
- **Resolución mínima:** 1080p recomendado
- **Modelo Roboflow:** Basketball Player Detection (RF-DETR)
- **Tracker:** SAM2 (segmentación + tracking)

---

## 🗺️ Roadmap Completo

### Sprint 1 - MVP Básico (1-2 semanas) [EN PROGRESO]
- Detección + tracking + métricas básicas
- **Entregable:** Vídeo anotado con IDs y estadísticas

### Sprint 2 - Homografía + Visualizaciones (2-3 semanas) [PENDIENTE]
- Calibración manual de homografía (4-8 puntos de referencia)
- Transformación de posiciones a plano de pista
- Generación de heatmaps por jugador
- Generación de shot charts
- **Entregable:** Heatmaps y shot charts profesionales

### Sprint 3 - Refactor + App Demo (2-3 semanas) [PENDIENTE]
- Refactorizar a módulo `basket_pipeline.py`
- Notebook `APP_DEMO.ipynb` limpio y parametrizado
- Interfaz con widgets (sliders, dropdowns)
- Documentación completa (`USER_GUIDE.md`, `TECHNICAL_README.md`)
- **Entregable:** App producción-ready con exportaciones automáticas

---

## 🎬 Próximos Pasos Inmediatos

### 🎯 INICIAR Sprint 2 - Homografía + Visualizaciones

**Prioridad Alta:**

1. **Tarea 2.1 - Calibración de Homografía:**
   - Seleccionar un frame claro del vídeo procesado
   - Identificar 4-8 puntos de referencia en la pista (esquinas, centro, líneas)
   - Crear `homography_calibration.json` con coordenadas
   - Documentar el proceso

2. **Tarea 2.2 - Calcular Matriz H:**
   - Crear notebook `Sprint2_01_homography.ipynb`
   - Implementar cálculo con OpenCV (`cv2.findHomography`)
   - Guardar matriz en `.npy`
   - Validar transformación visualmente

3. **Tarea 2.3 - Transformar Posiciones:**
   - Cargar `detections_tracked.csv` del Sprint 1
   - Extraer punto base de jugadores (centro inferior bbox)
   - Transformar a coordenadas de pista
   - Generar `positions_on_court.csv`

**Opcional (si necesario):**
- Ejecutar pipeline Sprint 1 con vídeo propio local
- Validar resultados Sprint 1 con staff técnico

---

## 💡 Notas Clave para Claude

### Al Comenzar una Nueva Conversación:

1. **Leer este archivo primero** para entender el estado actual
2. **Consultar `PoC-Roadmap.md`** para tareas específicas del sprint
3. **Revisar `README.md`** para especificaciones técnicas detalladas

### Principios de Desarrollo:

- **Reutilizar al máximo:** Notebooks de Roboflow ya hacen 80% del trabajo
- **Validación cualitativa:** Mostrar resultados al staff técnico frecuentemente
- **Calibración crítica:** Sprint 2 depende de buena homografía inicial
- **Modularidad:** Sprint 3 prepara migración a servidor propio
- **No sobeingenierizar:** SORT/ByteTrack es suficiente; SAM2 ya implementado
- **OCR no crítico en MVP:** Postergar fine-tuning hasta pipeline estable

### Comandos Útiles:

```python
# Leer vídeo
cap = cv2.VideoCapture("videos/source/video.mp4")

# Ejecutar detección
from roboflow import Roboflow
rf = Roboflow(api_key="YOUR_KEY")
model = rf.workspace().project("basketball-player-detection").version(1).model

# Aplicar tracking (SAM2 ya integrado)
# Ver PoC1.ipynb para implementación

# Generar estadísticas
stats_df = detections_df.groupby('track_id').agg({...})
```

### Archivos Críticos:

- **`PoC/PoC1.ipynb`:** ⭐ NOTEBOOK PRINCIPAL con Sprint 1 (celdas 1-61) y Sprint 2 (celdas 62-99)
- **`detections_tracked.csv`:** Salida clave del Sprint 1 para métricas
- **`stats_sprint1.csv`:** Métricas finales por jugador (Sprint 1)
- **`calibration/homography_calibration.json`:** Puntos de calibración (Sprint 2)
- **`calibration/homography_matrix.npy`:** Matriz de transformación (Sprint 2)

### Limitaciones Conocidas:

- **Tiempo de procesamiento:** 5-15 min por partido de 40 min (no tiempo real)
- **Precisión OCR:** Experimental en Sprint 4 (opcional)
- **Homografía fija:** Calibración manual por pabellón
- **Ángulo de cámara:** Lateral alto, vista completa o media pista

---

## 📚 Referencias Rápidas

- **Roboflow Universe:** https://universe.roboflow.com/
- **Tutorial oficial:** https://blog.roboflow.com/identify-basketball-players/
- **SAM2 GitHub:** https://github.com/facebookresearch/segment-anything-2
- **OpenCV Homography:** https://docs.opencv.org/master/d9/dab/tutorial_homography.html

---

## ✅ Checklist de Validación

### Sprint 1 - MVP Básico [COMPLETADO ✅]
- [X] Modelo RF-DETR funcionando
- [X] SAM2 tracking integrado
- [X] CSV de detecciones + tracking generados
- [X] Métricas básicas calculadas
- [X] Vídeo anotado exportado
- [X] Gráficas de estadísticas generadas

### Sprint 2 - Homografía + Visualizaciones [PENDIENTE ⏳]
- [ ] 4-8 puntos de referencia identificados
- [ ] Fichero `homography_calibration.json` creado
- [ ] Matriz H calculada y guardada
- [ ] Validación visual de transformación exitosa
- [ ] CSV `positions_on_court.csv` generado
- [ ] Heatmaps por jugador generados
- [ ] Shot chart profesional creado
- [ ] Notebook `Sprint2_DEMO.ipynb` unificado

---

**ÚLTIMA ACTUALIZACIÓN: 2025-12-19**

**Estado:** Sprint 1 COMPLETADO ✅ | Sprint 2 PENDIENTE ⏳

**Próximo hito:** Calibración de homografía (Tarea 2.1)

---

**FIN DEL CONTEXTO - Actualizar este archivo al finalizar cada sprint**
