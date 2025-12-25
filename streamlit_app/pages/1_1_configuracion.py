"""
Configuración del Análisis - Step 2
"""

import streamlit as st
from pathlib import Path
import sys
from datetime import datetime, date

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Configuración", page_icon="⚙️", layout="wide")

st.title("⚙️ Nuevo Análisis - Paso 2 de 3: Configuración")

# Check if video is selected
if 'video_file' not in st.session_state or not st.session_state.video_file:
    st.warning("⚠️ No se ha seleccionado ningún vídeo")
    if st.button("⬅️ Volver a selección de vídeo"):
        st.switch_page("pages/1_nuevo_analisis.py")
    st.stop()

# Information section
st.markdown("## 📋 Información del Partido")

col1, col2 = st.columns(2)

with col1:
    match_name = st.text_input(
        "Nombre del partido:",
        value="Saski vs Visitante",
        placeholder="Ej: Saski vs Real Madrid"
    )

    match_date = st.date_input(
        "Fecha:",
        value=date.today()
    )

    venue = st.selectbox(
        "Pabellón:",
        options=["Saski Baskonia (home)", "Pabellón visitante", "Otro"],
        help="Selecciona el pabellón donde se jugó el partido"
    )

    # Check calibration status
    from streamlit_app.utils.database import get_calibration

    if venue != "Otro":
        calibration = get_calibration(venue)
        if calibration:
            st.success(f"✅ Calibración guardada ({calibration['updated_at'][:10]})")
            if st.button("🔧 Recalibrar"):
                st.session_state.recalibrate = True
                st.switch_page("pages/3_calibracion.py")
        else:
            st.warning("⚠️ No hay calibración para este pabellón")
            if st.button("🔧 Calibrar ahora"):
                st.session_state.calibrate_venue = venue
                st.switch_page("pages/3_calibracion.py")

with col2:
    category = st.selectbox(
        "Categoría:",
        options=["Primer Equipo", "Equipo B", "Juvenil", "Infantil", "Entreno"],
        index=0
    )

    competition = st.selectbox(
        "Competición:",
        options=["Liga ACB", "Eurocup", "Copa del Rey", "Amistoso", "Entreno"],
        index=0
    )

st.markdown("---")

# Processing configuration
st.markdown("## ⚙️ Configuración de Procesamiento")

# Analysis mode presets
st.markdown("### Modo de análisis:")

mode_col1, mode_col2, mode_col3 = st.columns(3)

with mode_col1:
    if st.button("🚀 RÁPIDO\n5-8 min", use_container_width=True, help="5 fps, métricas básicas"):
        st.session_state.analysis_mode = 'fast'
        st.rerun()

with mode_col2:
    if st.button("⚖️ BALANCEADO\n10-15 min\n[Recomendado]", use_container_width=True, type="primary", help="10 fps, tracking optimizado"):
        st.session_state.analysis_mode = 'balanced'
        st.rerun()

with mode_col3:
    if st.button("🎯 PRECISO\n20-30 min", use_container_width=True, help="15 fps, máximo detalle"):
        st.session_state.analysis_mode = 'precise'
        st.rerun()

# Set defaults if not set
if 'analysis_mode' not in st.session_state:
    st.session_state.analysis_mode = 'balanced'

# Show current mode
mode_descriptions = {
    'fast': "🚀 **Modo Rápido**: 5 fps, métricas básicas, sin heatmaps detallados. Para revisión rápida.",
    'balanced': "⚖️ **Modo Balanceado**: 10 fps, tracking optimizado, heatmaps + shot charts, métricas completas. **[Recomendado]**",
    'precise': "🎯 **Modo Preciso**: 15 fps, máximo detalle, tracking avanzado. Para análisis profundo."
}

st.info(mode_descriptions[st.session_state.analysis_mode])

# Advanced options
with st.expander("🔧 Opciones avanzadas", expanded=False):
    col1, col2 = st.columns(2)

    with col1:
        # FPS based on mode
        fps_defaults = {'fast': 5, 'balanced': 10, 'precise': 15}
        processing_fps = st.slider(
            "FPS procesamiento:",
            min_value=5,
            max_value=30,
            value=fps_defaults[st.session_state.analysis_mode],
            help="Frames por segundo a procesar. Más FPS = más detalle pero más tiempo."
        )

        skip_frames = st.slider(
            "Skip frames (tracking):",
            min_value=1,
            max_value=10,
            value=5,
            help="Procesar 1 de cada N frames para tracking. Mayor valor = más rápido pero menos preciso."
        )

        confidence_threshold = st.slider(
            "Umbral de confianza:",
            min_value=0.1,
            max_value=0.9,
            value=0.3,
            step=0.05,
            help="Confianza mínima para detecciones. Mayor valor = menos detecciones pero más precisas."
        )

    with col2:
        use_gpu = st.checkbox("☑️ Usar GPU (Roboflow API)", value=True, help="Acelera el procesamiento usando GPU")
        use_homography_cache = st.checkbox("☑️ Caché de homografía", value=True, help="Reutiliza calibración anterior")
        parallel_tracking = st.checkbox("☐ Tracking paralelo (experimental)", value=False, help="Procesamiento paralelo - puede ser inestable")
        generate_hd_video = st.checkbox("☐ Generar vídeo anotado HD (añade 3-5 min)", value=False, help="Vídeo de salida en alta calidad")

# Store configuration
st.session_state.analysis_config = {
    'match_name': match_name,
    'match_date': str(match_date),
    'venue': venue,
    'category': category,
    'competition': competition,
    'mode': st.session_state.analysis_mode,
    'processing_fps': processing_fps,
    'skip_frames': skip_frames,
    'confidence_threshold': confidence_threshold,
    'use_gpu': use_gpu,
    'use_homography_cache': use_homography_cache,
    'parallel_tracking': parallel_tracking,
    'generate_hd_video': generate_hd_video
}

st.markdown("---")

# Estimation
st.markdown("## ⏱️ Estimación de Procesamiento")

if st.session_state.video_info:
    duration = st.session_state.video_info['duration']
    fps = st.session_state.video_info['fps']
    total_frames = int(duration * fps)
    frames_to_process = int(total_frames / fps * processing_fps)

    # Estimate processing time (rough)
    # Base: 0.1s per frame for detection + 0.05s for tracking
    est_detection_time = frames_to_process * 0.1
    est_tracking_time = frames_to_process * 0.05 / skip_frames
    est_homography_time = 30 if use_homography_cache else 60
    est_metrics_time = 20
    est_video_time = 180 if generate_hd_video else 60

    total_est_time = est_detection_time + est_tracking_time + est_homography_time + est_metrics_time + est_video_time

    # Adjust for GPU
    if use_gpu:
        total_est_time *= 0.6  # 40% faster with GPU

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Vídeo", f"{int(duration // 60)}:{int(duration % 60):02d}")

    with col2:
        st.metric("Frames a procesar", f"~{frames_to_process:,}")

    with col3:
        st.metric("Tiempo estimado", f"~{int(total_est_time // 60)} min {int(total_est_time % 60)} seg")

    # Detailed breakdown
    with st.expander("📊 Desglose detallado"):
        st.markdown(f"""
        - **Detección**: ~{int(est_detection_time // 60)} min
        - **Tracking**: ~{int(est_tracking_time // 60)} min
        - **Homografía**: ~{int(est_homography_time // 60)} min
        - **Métricas**: ~{int(est_metrics_time // 60)} min
        - **Vídeo anotado**: ~{int(est_video_time // 60)} min
        """)

st.markdown("---")

# Navigation
col1, col2, col3 = st.columns([1, 2, 1])

with col1:
    if st.button("⬅️ Atrás: Selección vídeo"):
        st.switch_page("pages/1_nuevo_analisis.py")

with col3:
    if st.button("▶️ INICIAR PROCESAMIENTO", type="primary", use_container_width=True):
        # Create analysis in database
        from streamlit_app.utils.database import create_analysis

        analysis_id = create_analysis(
            name=match_name,
            video_path=st.session_state.video_file,
            date=str(match_date),
            venue=venue,
            category=category,
            competition=competition
        )

        st.session_state.current_analysis_id = analysis_id
        st.session_state.processing_started = True

        # Navigate to processing page
        st.switch_page("pages/1_2_procesamiento.py")
