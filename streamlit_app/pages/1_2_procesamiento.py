"""
Procesamiento - Real-time Monitor Page
"""

import streamlit as st
from pathlib import Path
import sys
import time
import threading

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Procesando", page_icon="⚡", layout="wide")

# Check if analysis is initialized
if 'current_analysis_id' not in st.session_state:
    st.error("❌ No hay análisis en curso")
    if st.button("⬅️ Volver a Home"):
        st.switch_page("app.py")
    st.stop()

from streamlit_app.utils.database import get_analysis_by_id, update_analysis

analysis = get_analysis_by_id(st.session_state.current_analysis_id)

st.title(f"⚡ Procesando: {analysis['name']}")
st.caption(f"ID: {analysis['id']} | Fecha: {analysis['date']}")

# Initialize processing state
if 'processing_state' not in st.session_state:
    st.session_state.processing_state = {
        'stage': 'detection',
        'progress': 0,
        'fps': 0,
        'frames_processed': 0,
        'total_frames': 1000,
        'detections_count': 0,
        'active_tracks': 0,
        'time_remaining': 0,
        'current_frame': None,
        'paused': False,
        'error': None,
        'start_time': time.time()
    }

state = st.session_state.processing_state

# Real-time metrics
st.markdown("## 📊 Métricas en Tiempo Real")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("FPS Proc.", f"{state['fps']:.1f}")
with col2:
    st.metric("Frames", f"{state['frames_processed']}/{state['total_frames']}")
with col3:
    st.metric("Detec. Totales", f"{state['detections_count']:,}")
with col4:
    st.metric("Tracks Activos", state['active_tracks'])
with col5:
    mins = int(state['time_remaining'] // 60)
    secs = int(state['time_remaining'] % 60)
    st.metric("Tiempo Restante", f"{mins}:{secs:02d}")

st.markdown("---")

# Pipeline progress
st.markdown("## 🔄 Progreso del Pipeline")

stages = [
    {'name': 'Extracción frames', 'key': 'extraction', 'emoji': '1️⃣'},
    {'name': 'Detección jugadores', 'key': 'detection', 'emoji': '2️⃣'},
    {'name': 'Tracking', 'key': 'tracking', 'emoji': '3️⃣'},
    {'name': 'Mapeo homografía', 'key': 'homography', 'emoji': '4️⃣'},
    {'name': 'Cálculo métricas', 'key': 'metrics', 'emoji': '5️⃣'}
]

for stage in stages:
    if state['stage'] == stage['key']:
        # Currently processing
        st.markdown(f"**{stage['emoji']} {stage['name']}** 🔄")
        progress_bar = st.progress(state['progress'] / 100.0)
        elapsed = time.time() - state.get('stage_start_time', time.time())
        st.caption(f"Procesando... ({int(elapsed // 60)}:{int(elapsed % 60):02d} transcurridos)")
    elif stages.index(stage) < stages.index([s for s in stages if s['key'] == state['stage']][0]):
        # Completed
        st.markdown(f"**{stage['emoji']} {stage['name']}** ✅")
        st.progress(1.0)
        st.caption("Completado")
    else:
        # Pending
        st.markdown(f"**{stage['emoji']} {stage['name']}**")
        st.progress(0.0)
        st.caption("En cola...")

st.markdown("---")

# Live preview
st.markdown("## 👁️ Vista Previa en Vivo")

if state['current_frame'] is not None:
    col1, col2 = st.columns([3, 1])

    with col1:
        st.image(state['current_frame'], channels="BGR", use_container_width=True)

    with col2:
        st.markdown(f"""
        **Frame #{state['frames_processed']}**

        Timestamp: {state['frames_processed'] / 30:.2f}s

        **Detecciones:**
        - Jugadores: {state.get('players_detected', 0)}
        - Balón: {'✅' if state.get('ball_detected', False) else '❌'}
        - Aro: {'✅' if state.get('rim_detected', False) else '❌'}
        """)
else:
    st.info("📭 Esperando frames...")

st.markdown("---")

# Partial statistics
st.markdown("## 📈 Estadísticas Parciales")

col1, col2 = st.columns(2)

with col1:
    st.markdown(f"""
    **Hasta el momento:**
    - Jugadores únicos (tracks): {state['active_tracks']}
    - Detecciones totales: {state['detections_count']:,}
    - Frames procesados: {state['frames_processed']}/{state['total_frames']}
    """)

with col2:
    st.markdown(f"""
    **Acciones detectadas:**
    - Intentos de tiro (3 pts): {state.get('shots_3pt', 0)}
    - Intentos de layup/mate: {state.get('layups', 0)}
    - Confidence promedio: {state.get('avg_confidence', 0):.1f}%
    """)

st.markdown("---")

# Control buttons
col1, col2, col3, col4 = st.columns([1, 1, 1, 2])

with col1:
    if st.button("❚❚ PAUSAR" if not state['paused'] else "▶️ REANUDAR"):
        state['paused'] = not state['paused']
        st.rerun()

with col2:
    if st.button("✖️ CANCELAR"):
        if st.session_state.get('confirm_cancel', False):
            # Actually cancel
            update_analysis(analysis['id'], {'status': 'cancelled'})
            st.error("❌ Procesamiento cancelado")
            time.sleep(2)
            st.switch_page("app.py")
        else:
            st.session_state.confirm_cancel = True
            st.warning("⚠️ Click nuevamente para confirmar")

with col3:
    with st.expander("📊 Ver log"):
        st.code("""
[2024-12-18 10:30:15] INFO: Iniciando pipeline
[2024-12-18 10:30:20] INFO: GPU detectada: NVIDIA RTX 3080
[2024-12-18 10:30:25] INFO: Modelo RF-DETR cargado
[2024-12-18 10:30:30] INFO: Procesando frame 100/980
[2024-12-18 10:30:35] INFO: Detecciones: 12 jugadores, 1 balón
[2024-12-18 10:30:40] INFO: Tracking inicializado con 10 tracks
        """, language="log")

# Auto-refresh for real-time updates
if not state['paused'] and state['progress'] < 100:
    # Simulate processing (in real implementation, this would read from actual pipeline)
    time.sleep(0.5)

    # Update state (mock data)
    state['frames_processed'] = min(state['frames_processed'] + 10, state['total_frames'])
    state['progress'] = int((state['frames_processed'] / state['total_frames']) * 100)
    state['detections_count'] += 15
    state['fps'] = 10.3
    state['active_tracks'] = 10

    elapsed = time.time() - state['start_time']
    if state['frames_processed'] > 0:
        time_per_frame = elapsed / state['frames_processed']
        remaining_frames = state['total_frames'] - state['frames_processed']
        state['time_remaining'] = int(remaining_frames * time_per_frame)

    st.rerun()

# Check if completed
if state['progress'] >= 100:
    st.success("✅ ¡Procesamiento completado!")

    # Update analysis status
    update_analysis(analysis['id'], {
        'status': 'completed',
        'players': state['active_tracks'],
        'shots': state.get('shots_3pt', 0) + state.get('layups', 0),
        'processing_time_seconds': int(time.time() - state['start_time'])
    })

    st.balloons()

    if st.button("📈 Ver Dashboard de Resultados", type="primary"):
        st.session_state.current_analysis = analysis['id']
        st.switch_page("pages/2_dashboard.py")
