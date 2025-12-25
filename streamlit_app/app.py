"""
SASKI Analytics - Streamlit Application
Basketball Video Analysis Platform

Main entry point for the Streamlit multi-page app.
"""

import streamlit as st
from pathlib import Path
import sys

# Add APP directory to Python path
app_dir = Path(__file__).parent.parent / "APP"
sys.path.insert(0, str(app_dir))

# Page configuration
st.set_page_config(
    page_title="SASKI Analytics",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/your-repo/saski-analytics',
        'Report a bug': 'https://github.com/your-repo/saski-analytics/issues',
        'About': """
        # SASKI Analytics

        Basketball video analysis platform using computer vision.

        **Version:** 1.0.0
        **Technology:** Streamlit + PyTorch + SAM2 + Roboflow
        """
    }
)

# Custom CSS
st.markdown("""
<style>
    /* Main theme colors */
    :root {
        --primary-color: #FF6B35;
        --secondary-color: #004E89;
        --background-color: #F7F7F7;
        --text-color: #1A1A1A;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #1A1A1A;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: white;
    }

    /* Card styling */
    .analysis-card {
        background-color: white;
        padding: 1.5rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }

    /* Button styling */
    .stButton>button {
        border-radius: 0.5rem;
        font-weight: 600;
    }

    /* Metric styling */
    [data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: 700;
    }

    /* Progress bar */
    .stProgress > div > div > div {
        background-color: #FF6B35;
    }

    /* Headers */
    h1 {
        color: var(--secondary-color);
        font-weight: 700;
    }

    h2, h3 {
        color: var(--text-color);
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    st.session_state.current_analysis = None
    st.session_state.processing_status = None
    st.session_state.video_path = None
    st.session_state.config = None

# Sidebar navigation
with st.sidebar:
    st.markdown("# 🏀 SASKI Analytics")
    st.markdown("---")

    # Navigation
    st.page_link("app.py", label="📊 Home", icon="🏠")
    st.page_link("pages/1_nuevo_analisis.py", label="➕ Nuevo Análisis", icon="➕")
    st.page_link("pages/2_dashboard.py", label="📈 Dashboard", icon="📈")
    st.page_link("pages/3_calibracion.py", label="🔧 Calibración", icon="🔧")
    st.page_link("pages/4_configuracion.py", label="⚙️ Configuración", icon="⚙️")
    st.page_link("pages/5_historial.py", label="📚 Historial", icon="📚")

    st.markdown("---")

    # Quick stats
    st.markdown("### 📊 Estadísticas")
    from utils.database import get_analysis_count, get_total_video_size

    analysis_count = get_analysis_count()
    total_size_gb = get_total_video_size()

    st.metric("Análisis totales", analysis_count)
    st.metric("Vídeos procesados", f"{total_size_gb:.1f} GB")

    st.markdown("---")
    st.markdown("**GPU Status**")

    import torch
    if torch.cuda.is_available():
        st.success(f"✅ CUDA: {torch.cuda.get_device_name(0)}")
        memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
        st.caption(f"VRAM: {memory_gb:.1f} GB")
    else:
        st.warning("⚠️ CPU mode")

# Main page - Home
st.title("🏀 SASKI Analytics")
st.markdown("### Plataforma de Análisis de Baloncesto con Visión por Computador")

# Quick actions
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("➕ Nuevo Análisis", use_container_width=True, type="primary"):
        st.switch_page("pages/1_nuevo_analisis.py")

with col2:
    if st.button("📈 Ver Dashboard", use_container_width=True):
        st.switch_page("pages/2_dashboard.py")

with col3:
    if st.button("🔧 Calibración", use_container_width=True):
        st.switch_page("pages/3_calibracion.py")

st.markdown("---")

# Recent analyses section
st.markdown("## 📊 Análisis Recientes")

from utils.database import get_recent_analyses

recent_analyses = get_recent_analyses(limit=5)

if not recent_analyses:
    st.info("📭 No hay análisis todavía. ¡Crea tu primer análisis!")
else:
    for analysis in recent_analyses:
        with st.container():
            st.markdown(f"""
            <div class="analysis-card">
                <h3>📊 {analysis['name']}</h3>
                <p><strong>Fecha:</strong> {analysis['date']} |
                   <strong>Duración:</strong> {analysis['duration']} |
                   <strong>Jugadores:</strong> {analysis['players']} |
                   <strong>Tiros:</strong> {analysis['shots']}</p>
            </div>
            """, unsafe_allow_html=True)

            col1, col2, col3, col4 = st.columns([1, 1, 1, 3])

            with col1:
                if st.button("👁️ Ver", key=f"view_{analysis['id']}"):
                    st.session_state.current_analysis = analysis['id']
                    st.switch_page("pages/2_dashboard.py")

            with col2:
                if st.button("📤 Exportar", key=f"export_{analysis['id']}"):
                    from utils.export import export_analysis
                    export_path = export_analysis(analysis['id'])
                    st.success(f"Exportado a: {export_path}")

            with col3:
                if analysis['status'] == 'error':
                    if st.button("🔄 Reintentar", key=f"retry_{analysis['id']}"):
                        st.info("Reintentando análisis...")
                else:
                    if st.button("🗑️ Eliminar", key=f"delete_{analysis['id']}"):
                        from utils.database import delete_analysis
                        delete_analysis(analysis['id'])
                        st.rerun()

            # Status badge
            status_emoji = {
                'completed': '✅',
                'processing': '🔄',
                'error': '❌',
                'paused': '⏸️'
            }
            st.caption(f"{status_emoji.get(analysis['status'], '❓')} {analysis['status'].title()}")

st.markdown("---")

# Quick stats
st.markdown("## 📈 Estadísticas Rápidas")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Análisis Totales",
        analysis_count,
        delta="+3 esta semana"
    )

with col2:
    st.metric(
        "Vídeos Procesados",
        f"{total_size_gb:.1f} GB",
        delta="+850 MB hoy"
    )

with col3:
    from utils.database import get_total_processing_time
    total_hours = get_total_processing_time()
    st.metric(
        "Tiempo Total Proc.",
        f"{total_hours:.1f} hrs",
        delta="+2.5 hrs esta semana"
    )

with col4:
    from utils.database import get_analyses_this_week
    week_count = get_analyses_this_week()
    st.metric(
        "Última Semana",
        week_count,
        delta=f"+{week_count} análisis"
    )

# Footer
st.markdown("---")
st.caption("SASKI Analytics v1.0 | Powered by Streamlit + PyTorch + SAM2 + Roboflow")
