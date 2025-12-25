"""
Configuración - Settings Page
"""

import streamlit as st
from pathlib import Path
import sys
import os

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Configuración", page_icon="⚙️", layout="wide")

st.title("⚙️ Configuración")
st.markdown("### Configuración global de la aplicación")

# Tabs for different config sections
tab1, tab2, tab3, tab4 = st.tabs(["🔑 API Keys", "🎬 Procesamiento", "💾 Almacenamiento", "📊 Interfaz"])

# Tab 1: API Keys
with tab1:
    st.markdown("## 🔑 Claves API")

    # Roboflow API Key
    st.markdown("### Roboflow")

    current_rf_key = os.environ.get("ROBOFLOW_API_KEY", "")

    rf_key = st.text_input(
        "Roboflow API Key:",
        value=current_rf_key if current_rf_key else "",
        type="password",
        help="Obtén tu API key en: https://app.roboflow.com/settings/api"
    )

    if st.button("💾 Guardar Roboflow API Key"):
        os.environ["ROBOFLOW_API_KEY"] = rf_key

        # Save to .env file
        env_file = Path(".env")
        lines = []

        if env_file.exists():
            with open(env_file, 'r') as f:
                lines = f.readlines()

        # Update or add ROBOFLOW_API_KEY
        found = False
        for i, line in enumerate(lines):
            if line.startswith("ROBOFLOW_API_KEY="):
                lines[i] = f"ROBOFLOW_API_KEY={rf_key}\n"
                found = True

        if not found:
            lines.append(f"ROBOFLOW_API_KEY={rf_key}\n")

        with open(env_file, 'w') as f:
            f.writelines(lines)

        st.success("✅ API Key guardada")

    st.markdown("---")

    # HuggingFace Token (optional)
    st.markdown("### HuggingFace (Opcional)")

    current_hf_token = os.environ.get("HF_TOKEN", "")

    hf_token = st.text_input(
        "HuggingFace Token:",
        value=current_hf_token if current_hf_token else "",
        type="password",
        help="Necesario para descargar modelos de HuggingFace"
    )

    if st.button("💾 Guardar HuggingFace Token"):
        os.environ["HF_TOKEN"] = hf_token

        # Save to .env file
        env_file = Path(".env")
        lines = []

        if env_file.exists():
            with open(env_file, 'r') as f:
                lines = f.readlines()

        found = False
        for i, line in enumerate(lines):
            if line.startswith("HF_TOKEN="):
                lines[i] = f"HF_TOKEN={hf_token}\n"
                found = True

        if not found:
            lines.append(f"HF_TOKEN={hf_token}\n")

        with open(env_file, 'w') as f:
            f.writelines(lines)

        st.success("✅ Token guardado")

# Tab 2: Processing Settings
with tab2:
    st.markdown("## 🎬 Configuración de Procesamiento")

    # GPU settings
    st.markdown("### GPU")

    import torch

    if torch.cuda.is_available():
        st.success(f"✅ GPU disponible: {torch.cuda.get_device_name(0)}")
        gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1e9
        st.metric("VRAM Total", f"{gpu_memory:.1f} GB")

        # GPU utilization
        allocated_memory = torch.cuda.memory_allocated() / 1e9
        st.metric("VRAM en uso", f"{allocated_memory:.2f} GB")

        use_gpu = st.checkbox("Usar GPU para procesamiento", value=True)
    else:
        st.warning("⚠️ GPU no disponible. Usando CPU.")
        use_gpu = False

    st.markdown("---")

    # Default processing parameters
    st.markdown("### Parámetros por Defecto")

    col1, col2 = st.columns(2)

    with col1:
        default_fps = st.slider(
            "FPS procesamiento:",
            min_value=5,
            max_value=30,
            value=10,
            help="Frames por segundo por defecto"
        )

        default_confidence = st.slider(
            "Umbral de confianza:",
            min_value=0.1,
            max_value=0.9,
            value=0.3,
            step=0.05
        )

    with col2:
        default_skip_frames = st.slider(
            "Skip frames (tracking):",
            min_value=1,
            max_value=10,
            value=5
        )

        max_video_size_gb = st.slider(
            "Tamaño máximo vídeo (GB):",
            min_value=1,
            max_value=10,
            value=2
        )

    # Model settings
    st.markdown("### Modelos")

    model_id = st.text_input(
        "Roboflow Model ID:",
        value="basketball-player-detection-3-ycjdo/4",
        help="ID del modelo en Roboflow Universe"
    )

    sam2_checkpoint = st.selectbox(
        "SAM2 Checkpoint:",
        options=[
            "sam2.1_hiera_large.pt",
            "sam2.1_hiera_base_plus.pt",
            "sam2.1_hiera_small.pt",
            "sam2.1_hiera_tiny.pt"
        ],
        index=0,
        help="Modelo SAM2 a usar (large = más preciso, tiny = más rápido)"
    )

    if st.button("💾 Guardar Configuración de Procesamiento"):
        # Save to config file
        config_data = {
            'use_gpu': use_gpu,
            'default_fps': default_fps,
            'default_confidence': default_confidence,
            'default_skip_frames': default_skip_frames,
            'max_video_size_gb': max_video_size_gb,
            'model_id': model_id,
            'sam2_checkpoint': sam2_checkpoint
        }

        import json
        config_file = Path("config.json")

        with open(config_file, 'w') as f:
            json.dump(config_data, f, indent=2)

        st.success("✅ Configuración guardada")

# Tab 3: Storage Settings
with tab3:
    st.markdown("## 💾 Configuración de Almacenamiento")

    # Directory paths
    st.markdown("### Directorios")

    base_dir = Path(".")

    col1, col2 = st.columns(2)

    with col1:
        videos_source_dir = st.text_input(
            "Vídeos de entrada:",
            value="videos/source"
        )

        videos_output_dir = st.text_input(
            "Vídeos procesados:",
            value="videos/output"
        )

        detections_dir = st.text_input(
            "Detecciones (CSV):",
            value="detections"
        )

    with col2:
        results_dir = st.text_input(
            "Resultados:",
            value="results"
        )

        calibration_dir = st.text_input(
            "Calibraciones:",
            value="calibration"
        )

        exports_dir = st.text_input(
            "Exportaciones:",
            value="exports"
        )

    if st.button("📁 Crear Directorios"):
        for dir_path in [videos_source_dir, videos_output_dir, detections_dir,
                         results_dir, calibration_dir, exports_dir]:
            Path(dir_path).mkdir(parents=True, exist_ok=True)

        st.success("✅ Directorios creados")

    st.markdown("---")

    # Storage statistics
    st.markdown("### Estadísticas de Almacenamiento")

    def get_dir_size(path):
        """Calculate directory size in GB."""
        total = 0
        if Path(path).exists():
            for item in Path(path).rglob('*'):
                if item.is_file():
                    total += item.stat().st_size
        return total / (1024 ** 3)

    col1, col2, col3 = st.columns(3)

    with col1:
        videos_size = get_dir_size("videos")
        st.metric("Vídeos", f"{videos_size:.2f} GB")

    with col2:
        detections_size = get_dir_size("detections")
        st.metric("Detecciones", f"{detections_size:.2f} GB")

    with col3:
        results_size = get_dir_size("results")
        st.metric("Resultados", f"{results_size:.2f} GB")

    # Cleanup options
    st.markdown("### Limpieza")

    if st.button("🗑️ Limpiar archivos temporales"):
        # Clean temp files
        import shutil

        temp_dirs = ["videos/uploads", "videos/downloads", "videos/calibration"]

        for temp_dir in temp_dirs:
            if Path(temp_dir).exists():
                shutil.rmtree(temp_dir)
                Path(temp_dir).mkdir(parents=True)

        st.success("✅ Archivos temporales eliminados")

# Tab 4: Interface Settings
with tab4:
    st.markdown("## 📊 Configuración de Interfaz")

    # Theme
    st.markdown("### Tema")

    theme = st.radio(
        "Esquema de colores:",
        options=["Claro", "Oscuro", "Auto (sistema)"],
        index=2
    )

    # Language
    st.markdown("### Idioma")

    language = st.selectbox(
        "Idioma:",
        options=["Español", "English", "Euskera"],
        index=0
    )

    # Dashboard defaults
    st.markdown("### Dashboard")

    default_chart_type = st.selectbox(
        "Gráfico por defecto:",
        options=["Heatmap", "Shot Chart", "Métricas", "Vídeo"],
        index=2
    )

    show_advanced_stats = st.checkbox(
        "Mostrar estadísticas avanzadas por defecto",
        value=False
    )

    # Notifications
    st.markdown("### Notificaciones")

    notify_on_complete = st.checkbox(
        "Notificar al completar procesamiento",
        value=True
    )

    notify_on_error = st.checkbox(
        "Notificar en caso de error",
        value=True
    )

    if st.button("💾 Guardar Configuración de Interfaz"):
        ui_config = {
            'theme': theme,
            'language': language,
            'default_chart_type': default_chart_type,
            'show_advanced_stats': show_advanced_stats,
            'notify_on_complete': notify_on_complete,
            'notify_on_error': notify_on_error
        }

        import json
        ui_config_file = Path("ui_config.json")

        with open(ui_config_file, 'w') as f:
            json.dump(ui_config, f, indent=2)

        st.success("✅ Configuración de interfaz guardada")

st.markdown("---")

if st.button("⬅️ Volver a Home"):
    st.switch_page("app.py")
