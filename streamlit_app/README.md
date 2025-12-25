# 🏀 SASKI Analytics - Streamlit Web Application

**Interfaz web** para el pipeline de análisis de baloncesto con visión por computador.

---

## 🚀 Inicio Rápido

### 1. Instalación

```bash
# Instalar dependencias
pip install -r streamlit_app/requirements.txt

# Configurar API keys
cp .env.example .env
# Editar .env y añadir tu ROBOFLOW_API_KEY
```

### 2. Ejecutar la Aplicación

```bash
# Desde el directorio raíz del proyecto
streamlit run streamlit_app/app.py

# La aplicación se abrirá en: http://localhost:8501
```

---

## 📁 Estructura de la Aplicación

```
streamlit_app/
├── app.py                      # Página principal (Home)
├── pages/                      # Páginas multi-página
│   ├── 1_nuevo_analisis.py    # Carga de vídeo
│   ├── 1_1_configuracion.py   # Configuración de análisis
│   ├── 1_2_procesamiento.py   # Monitor en tiempo real
│   ├── 2_dashboard.py         # Visualización de resultados
│   ├── 3_calibracion.py       # Calibración de homografía
│   ├── 4_configuracion.py     # Configuración global
│   └── 5_historial.py         # Historial de análisis
├── components/                 # Componentes reutilizables
├── utils/                      # Utilidades
│   ├── database.py            # Gestión de datos (JSON)
│   └── export.py              # Exportación de resultados
└── assets/                     # Recursos estáticos
```

---

## 🎯 Funcionalidades

### 🏠 **Home**
- Vista general de análisis recientes
- Estadísticas rápidas
- Acceso rápido a nuevos análisis

### ➕ **Nuevo Análisis**
- **Paso 1**: Carga de vídeo (local o YouTube)
- **Paso 2**: Configuración de procesamiento
- **Paso 3**: Monitor en tiempo real con:
  - Métricas FPS, frames procesados, detecciones
  - Vista previa en vivo
  - Estadísticas parciales
  - Control de pausa/cancelación

### 📈 **Dashboard**
- **Métricas**: Estadísticas por jugador, top performers
- **Vídeo Anotado**: Reproductor con tracking visual
- **Heatmaps**: Mapa de calor de posiciones en cancha
- **Shot Charts**: Gráfico de tiros con ubicaciones

### 🔧 **Calibración**
- Selección interactiva de puntos de referencia
- Cálculo automático de matriz de homografía
- Validación con errores de reproyección
- Gestión de calibraciones por pabellón

### ⚙️ **Configuración**
- **API Keys**: Roboflow, HuggingFace
- **Procesamiento**: GPU, FPS, modelos
- **Almacenamiento**: Directorios, limpieza
- **Interfaz**: Tema, idioma, notificaciones

### 📚 **Historial**
- Lista completa de análisis
- Filtros por estado, fecha, pabellón
- Vista detallada por análisis
- Gráficos de tendencias

---

## 🎬 Flujo de Uso

```
1. Home
   ↓
2. Nuevo Análisis → Subir vídeo (local/YouTube)
   ↓
3. Configuración → Ajustar parámetros (modo rápido/balanceado/preciso)
   ↓
4. Procesamiento → Monitor en tiempo real
   ↓
5. Dashboard → Ver resultados (métricas, heatmaps, shot charts)
   ↓
6. Exportar → Descargar ZIP con CSVs y gráficos
```

---

## ⚙️ Configuración

### Variables de Entorno (.env)

```bash
# Roboflow API Key (requerido)
ROBOFLOW_API_KEY=your_api_key_here

# HuggingFace Token (opcional)
HF_TOKEN=your_token_here
```

### Configuración por Defecto (config.json)

La aplicación crea automáticamente `config.json` con:

```json
{
  "use_gpu": true,
  "default_fps": 10,
  "default_confidence": 0.3,
  "default_skip_frames": 5,
  "max_video_size_gb": 2,
  "model_id": "basketball-player-detection-3-ycjdo/4",
  "sam2_checkpoint": "sam2.1_hiera_large.pt"
}
```

---

## 📊 Integración con APP/

La aplicación Streamlit utiliza el pipeline Python en `APP/`:

```python
# Ejemplo de integración
from APP.pipeline import create_pipeline

# Crear pipeline con API key
pipeline = create_pipeline(roboflow_api_key="...")

# Ejecutar análisis completo
results = pipeline.run_full_pipeline("video.mp4")

# Acceder a resultados
print(results.player_stats)
```

---

## 🎨 Personalización

### Tema y Estilos

Edita el CSS en `app.py`:

```python
st.markdown("""
<style>
    :root {
        --primary-color: #FF6B35;
        --secondary-color: #004E89;
    }
</style>
""", unsafe_allow_html=True)
```

### Añadir Nueva Página

1. Crear archivo en `pages/`:

```python
# pages/6_nueva_pagina.py
import streamlit as st

st.title("Nueva Página")
```

2. Añadir link en sidebar (`app.py`):

```python
st.page_link("pages/6_nueva_pagina.py", label="Nueva Página", icon="🆕")
```

---

## 🔧 Solución de Problemas

### Error: "CUDA out of memory"

- Reducir FPS de procesamiento (5-10 fps)
- Usar SAM2 checkpoint más pequeño (`tiny` o `small`)
- Aumentar `skip_frames` a 7-10

### Error: "Roboflow API Key not found"

- Verificar que `.env` existe con `ROBOFLOW_API_KEY`
- O configurar en: Configuración → API Keys

### Vídeo de YouTube no descarga

- Verificar que `yt-dlp` está actualizado: `pip install -U yt-dlp`
- Verificar que el vídeo es público

---

## 📝 Comandos Útiles

```bash
# Ejecutar en modo desarrollo (con hot reload)
streamlit run streamlit_app/app.py

# Ejecutar en puerto específico
streamlit run streamlit_app/app.py --server.port 8502

# Ejecutar en modo headless (sin abrir navegador)
streamlit run streamlit_app/app.py --server.headless true

# Ver logs detallados
streamlit run streamlit_app/app.py --logger.level=debug

# Limpiar caché
streamlit cache clear
```

---

## 📚 Recursos

- **Streamlit Docs**: https://docs.streamlit.io
- **Roboflow Universe**: https://universe.roboflow.com
- **SAM2 GitHub**: https://github.com/facebookresearch/segment-anything-2

---

## 🚧 Próximas Mejoras

- [ ] Autenticación multi-usuario
- [ ] API REST para automatización
- [ ] Procesamiento batch de múltiples vídeos
- [ ] Comparación de partidos (vs histórico)
- [ ] Exportación a formatos profesionales (PDF, PowerPoint)
- [ ] Integración con Notion/Google Sheets
- [ ] Notificaciones por email/Slack al completar

---

## 📧 Soporte

Para reportar bugs o solicitar funcionalidades:
- GitHub Issues: https://github.com/your-repo/saski-analytics/issues
- Email: support@saski-analytics.com

---

**SASKI Analytics v1.0** | Powered by Streamlit + PyTorch + SAM2 + Roboflow
