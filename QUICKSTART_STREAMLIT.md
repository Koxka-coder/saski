# 🚀 SASKI Analytics - Guía de Inicio Rápido (Streamlit UI)

## ✅ ¿Qué se ha implementado?

Se ha creado una **interfaz web completa** con Streamlit que incluye:

### 📱 Páginas Implementadas

1. **🏠 Home** (`app.py`)
   - Dashboard principal con análisis recientes
   - Estadísticas rápidas (análisis totales, vídeos procesados)
   - Estado de GPU
   - Accesos rápidos

2. **➕ Nuevo Análisis** (3 pasos)
   - `1_nuevo_analisis.py`: Carga de vídeo (local o YouTube)
   - `1_1_configuracion.py`: Configuración de parámetros
   - `1_2_procesamiento.py`: Monitor en tiempo real

3. **📈 Dashboard** (`2_dashboard.py`)
   - 4 tabs: Métricas, Vídeo Anotado, Heatmaps, Shot Charts
   - Filtros por jugador, periodo, acciones
   - Visualizaciones interactivas con matplotlib

4. **🔧 Calibración** (`3_calibracion.py`)
   - Selección de pabellón
   - Carga de frame de referencia
   - Selección de puntos (manual)
   - Cálculo de homografía
   - Validación y guardado

5. **⚙️ Configuración** (`4_configuracion.py`)
   - 4 tabs: API Keys, Procesamiento, Almacenamiento, Interfaz
   - Gestión de Roboflow API key
   - Configuración de GPU y modelos
   - Directorios y limpieza

6. **📚 Historial** (`5_historial.py`)
   - Lista completa de análisis
   - Filtros avanzados
   - Vista detallada por análisis
   - Gráficos de tendencias

### 🛠️ Utilidades Implementadas

- **`utils/database.py`**: Gestión de datos con JSON
  - CRUD de análisis
  - Calibraciones por pabellón
  - Estadísticas agregadas

- **`utils/export.py`**: Exportación de resultados
  - ZIP con CSVs, PNGs y metadata

### 📦 Archivos de Configuración

- `requirements.txt`: Dependencias de Streamlit
- `README.md`: Documentación completa
- `.env.example`: Template de variables de entorno
- `run.sh` / `run.bat`: Scripts de inicio rápido

---

## 🚀 Cómo Ejecutar

### Opción 1: Script Automático (Recomendado)

#### Linux/Mac:
```bash
cd /home/user/saski
./streamlit_app/run.sh
```

#### Windows:
```cmd
cd C:\path\to\saski
streamlit_app\run.bat
```

El script automáticamente:
- ✅ Crea virtual environment si no existe
- ✅ Instala dependencias
- ✅ Crea directorios necesarios
- ✅ Verifica GPU
- ✅ Lanza Streamlit

### Opción 2: Manual

```bash
# 1. Crear virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o: venv\Scripts\activate  # Windows

# 2. Instalar dependencias
pip install -r streamlit_app/requirements.txt

# 3. Configurar API key
cp .env.example .env
# Editar .env y añadir ROBOFLOW_API_KEY

# 4. Ejecutar
streamlit run streamlit_app/app.py
```

La aplicación se abrirá en: **http://localhost:8501**

---

## 📋 Flujo de Uso Completo

### 1️⃣ **Configuración Inicial** (primera vez)

1. Ir a **⚙️ Configuración** → **API Keys**
2. Pegar tu `ROBOFLOW_API_KEY`
3. Guardar

### 2️⃣ **Calibrar Pabellón** (una vez por pabellón)

1. Ir a **🔧 Calibración**
2. Crear nuevo pabellón (ej: "Saski Baskonia Home")
3. Subir vídeo de referencia
4. Seleccionar frame claro (ej: frame 100)
5. Añadir 4-8 puntos de referencia manualmente:
   - Esquinas de la cancha
   - Centro
   - Líneas de tiro libre
6. **Calcular Homografía**
7. Verificar error < 1.0m
8. **Guardar Calibración**

### 3️⃣ **Analizar Partido**

#### Paso 1: Cargar Vídeo

1. Ir a **➕ Nuevo Análisis**
2. Opción A: Subir vídeo local (MP4/AVI/MOV)
   - Drag & drop o click para seleccionar
3. Opción B: Desde YouTube
   - Pegar URL
   - Seleccionar calidad (720p recomendado)
   - Opcionalmente, definir segmento temporal
   - Descargar

#### Paso 2: Configurar Análisis

1. Rellenar información del partido:
   - Nombre: "Saski vs Real Madrid"
   - Fecha
   - Pabellón (debe tener calibración)
   - Categoría y competición

2. Seleccionar modo de análisis:
   - **🚀 Rápido** (5-8 min): Para revisión rápida
   - **⚖️ Balanceado** (10-15 min): Recomendado
   - **🎯 Preciso** (20-30 min): Máximo detalle

3. (Opcional) Expandir "Opciones avanzadas":
   - Ajustar FPS, skip frames, confidence
   - Activar/desactivar GPU, caché, vídeo HD

4. Click **▶️ INICIAR PROCESAMIENTO**

#### Paso 3: Monitor en Tiempo Real

Se abrirá la página de procesamiento con:

- **Métricas en tiempo real**:
  - FPS de procesamiento
  - Frames procesados / totales
  - Detecciones totales
  - Tracks activos
  - Tiempo restante

- **Progreso del pipeline**:
  1. Extracción frames ✅
  2. Detección jugadores 🔄
  3. Tracking
  4. Mapeo homografía
  5. Cálculo métricas

- **Vista previa en vivo**: Frame actual con detecciones
- **Estadísticas parciales**: Jugadores, tiros, confidence

Control:
- **❚❚ PAUSAR**: Pausa el procesamiento
- **✖️ CANCELAR**: Cancela (requiere confirmación)
- **📊 Ver log**: Log técnico detallado

Cuando termine (100%):
- 🎊 Confetti animation
- Botón **📈 Ver Dashboard de Resultados**

### 4️⃣ **Visualizar Resultados**

En el **Dashboard** verás 4 tabs:

#### 📊 **Métricas**
- Métricas globales: duración, jugadores, tiros, efectividad
- Tabla de estadísticas por jugador:
  - Tiempo en pista
  - Tiros 3, layups, posesiones
  - Efectividad %
- Top performers:
  - Más tiempo
  - Más tiros
  - Mayor efectividad

#### 🎬 **Vídeo Anotado**
- Reproductor de vídeo con tracking visual
- Controles de velocidad (0.25x - 2x)
- Opciones: mostrar trayectorias, estadísticas
- Navegación frame por frame

#### 🗺️ **Heatmaps**
- Seleccionar jugador (o todos)
- Mapa de calor de posiciones en cancha FIBA
- Estadísticas por zona:
  - % en zona de 3 puntos
  - % en zona pintada
  - Zonas más frecuentadas

#### 📈 **Shot Charts**
- Gráfico de tiros en media cancha
- Opciones:
  - Por resultado (make/miss)
  - Por tipo de tiro
  - Mapa de calor
- Estadísticas de tiros:
  - Total, encestados, fallados
  - Efectividad general
  - Distribución (3pts, 2pts, layups)

### 5️⃣ **Exportar Resultados**

1. En el Dashboard, click **📤 Exportar**
2. Se genera un ZIP con:
   - `csv/`: CSVs de detecciones, tracking, estadísticas
   - `charts/`: PNGs de heatmaps, shot charts
   - `metadata.json`: Información del análisis

3. Descarga el ZIP desde `exports/`

---

## 🗂️ **Otras Funciones**

### 📚 **Historial**

- Ver todos los análisis realizados
- Filtrar por:
  - Estado (completado, procesando, error)
  - Rango de fechas
  - Pabellón
  - Categoría
- Vista detallada de cada análisis
- Acciones: Ver, Exportar, Reprocesar, Eliminar
- Gráficos de tendencias:
  - Análisis por mes
  - Tasa de éxito

### ⚙️ **Configuración Avanzada**

**Tab Procesamiento:**
- Ver estado de GPU
- Configurar parámetros por defecto
- Cambiar modelo Roboflow
- Seleccionar checkpoint SAM2 (large/small/tiny)

**Tab Almacenamiento:**
- Ver directorios usados
- Estadísticas de espacio (GB)
- Limpiar archivos temporales

**Tab Interfaz:**
- Cambiar tema (claro/oscuro)
- Idioma (español/english/euskera) - próximamente
- Configurar notificaciones

---

## 📊 Estructura de Datos

### Análisis Guardados

Los análisis se guardan en `data/analyses/metadata.json`:

```json
{
  "analyses": [
    {
      "id": "abc12345",
      "name": "Saski vs Real Madrid",
      "date": "2024-12-18",
      "venue": "Saski Baskonia (home)",
      "status": "completed",
      "players": 10,
      "shots": 47,
      "duration": "01:38:24",
      "processing_time_seconds": 840,
      "created_at": "2024-12-18T10:30:00"
    }
  ],
  "calibrations": {
    "Saski Baskonia (home)": {
      "points_image": [[100, 50], [920, 50], ...],
      "points_court": [[0, 0], [28, 0], ...],
      "matrix_H": [[...], [...], [...]],
      "updated_at": "2024-11-20T15:00:00"
    }
  }
}
```

### Directorios

```
videos/
  source/        # Vídeos de entrada
  output/        # Vídeos procesados
  uploads/       # Uploads temporales
  downloads/     # Descargas de YouTube

detections/      # CSVs de detecciones
results/         # CSVs de estadísticas y gráficos
calibration/     # Calibraciones por pabellón
exports/         # ZIPs exportados
data/analyses/   # Metadata JSON
```

---

## 🎨 Personalización

### Cambiar Colores

Editar `streamlit_app/app.py`:

```python
st.markdown("""
<style>
    :root {
        --primary-color: #FF6B35;    # Naranja Saski
        --secondary-color: #004E89;  # Azul oscuro
    }
</style>
""", unsafe_allow_html=True)
```

### Añadir Nueva Página

1. Crear `streamlit_app/pages/6_nueva_pagina.py`
2. Añadir en sidebar de `app.py`:
   ```python
   st.page_link("pages/6_nueva_pagina.py", label="Nueva", icon="🆕")
   ```

---

## 🐛 Troubleshooting

### "No module named 'streamlit'"
```bash
pip install -r streamlit_app/requirements.txt
```

### "ROBOFLOW_API_KEY not found"
1. Copiar `.env.example` a `.env`
2. Editar `.env` y añadir tu API key
3. Reiniciar Streamlit

### "CUDA out of memory"
- Reducir FPS a 5
- Usar SAM2 checkpoint `tiny` en Configuración
- Aumentar skip_frames a 7-10

### Vídeo de YouTube no descarga
```bash
pip install -U yt-dlp
```

### Puerto 8501 en uso
```bash
streamlit run streamlit_app/app.py --server.port 8502
```

---

## 🔄 Integración con CLI

La aplicación Streamlit usa el mismo pipeline que CLI:

```bash
# CLI (desde terminal)
python -m APP.main analyze video.mp4

# Streamlit (interfaz web)
streamlit run streamlit_app/app.py
```

Ambos generan los mismos outputs en:
- `detections/`
- `results/`
- `videos/output/`

---

## 📈 Próximas Mejoras

- [ ] Asignación de tracks a jugadores reales (plantilla)
- [ ] Comparación de partidos (vs histórico)
- [ ] Procesamiento batch (múltiples vídeos)
- [ ] Exportación a PDF/PowerPoint
- [ ] Integración con Notion/Google Sheets
- [ ] Autenticación multi-usuario
- [ ] API REST para automatización
- [ ] Notificaciones por email/Slack

---

## 📚 Recursos

- **Streamlit Docs**: https://docs.streamlit.io
- **Roboflow API**: https://docs.roboflow.com/api-reference
- **SAM2**: https://github.com/facebookresearch/segment-anything-2

---

## ✅ Checklist de Primera Ejecución

- [ ] Instalar dependencias: `pip install -r streamlit_app/requirements.txt`
- [ ] Crear `.env` y añadir `ROBOFLOW_API_KEY`
- [ ] Ejecutar: `streamlit run streamlit_app/app.py`
- [ ] Configurar API key en la app (⚙️ Configuración)
- [ ] Calibrar pabellón (🔧 Calibración)
- [ ] Analizar primer vídeo (➕ Nuevo Análisis)
- [ ] Ver resultados (📈 Dashboard)
- [ ] Exportar (📤 botón en Dashboard)

---

**¡Listo para analizar partidos! 🏀🎉**
