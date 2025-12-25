"""
Nuevo Análisis - Video Upload and Configuration Page
"""

import streamlit as st
from pathlib import Path
import sys
from datetime import datetime

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Nuevo Análisis", page_icon="➕", layout="wide")

st.title("➕ Nuevo Análisis")
st.markdown("### Paso 1 de 3: Seleccionar Vídeo")

# Initialize session state
if 'step' not in st.session_state:
    st.session_state.step = 1
    st.session_state.video_source = 'local'
    st.session_state.video_file = None
    st.session_state.video_info = None
    st.session_state.analysis_config = {}

# Source selection
col1, col2 = st.columns(2)

with col1:
    if st.button("📁 ARCHIVO LOCAL", use_container_width=True, type="primary" if st.session_state.video_source == 'local' else "secondary"):
        st.session_state.video_source = 'local'
        st.rerun()

with col2:
    if st.button("🎬 DESDE YOUTUBE", use_container_width=True, type="primary" if st.session_state.video_source == 'youtube' else "secondary"):
        st.session_state.video_source = 'youtube'
        st.rerun()

st.markdown("---")

# Local file upload
if st.session_state.video_source == 'local':
    st.markdown("### 📁 Cargar archivo local")

    uploaded_file = st.file_uploader(
        "Arrastra el archivo aquí o click para seleccionar",
        type=['mp4', 'avi', 'mov'],
        help="Formatos soportados: MP4, AVI, MOV. Tamaño máximo: 2 GB"
    )

    if uploaded_file is not None:
        # Save uploaded file
        upload_dir = Path("videos/uploads")
        upload_dir.mkdir(parents=True, exist_ok=True)

        video_path = upload_dir / uploaded_file.name

        with open(video_path, 'wb') as f:
            f.write(uploaded_file.getvalue())

        st.success(f"✅ Archivo cargado: {uploaded_file.name}")

        # Get video info
        from APP.utils.video import VideoInfo

        try:
            video_info = VideoInfo.from_path(video_path)
            st.session_state.video_file = str(video_path)
            st.session_state.video_info = {
                'path': str(video_path),
                'duration': video_info.duration_seconds,
                'fps': video_info.fps,
                'width': video_info.width,
                'height': video_info.height,
                'total_frames': video_info.total_frames
            }

            # Display video info
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Duración", f"{video_info.duration_seconds // 60:.0f}:{video_info.duration_seconds % 60:.0f}")
            with col2:
                st.metric("Resolución", f"{video_info.width}x{video_info.height}")
            with col3:
                st.metric("FPS", f"{video_info.fps:.1f}")

            # Preview first frame
            st.markdown("### Vista previa")
            import cv2
            cap = cv2.VideoCapture(str(video_path))
            ret, frame = cap.read()
            cap.release()

            if ret:
                st.image(frame, channels="BGR", use_container_width=True)

        except Exception as e:
            st.error(f"❌ Error al leer el vídeo: {e}")

    # Demo video option
    st.markdown("---")
    st.markdown("### O usar vídeo de ejemplo:")

    demo_video = Path("videos/source/demo.mp4")
    if demo_video.exists():
        if st.button("📥 Usar vídeo demo", use_container_width=True):
            st.session_state.video_file = str(demo_video)
            from APP.utils.video import VideoInfo
            video_info = VideoInfo.from_path(demo_video)
            st.session_state.video_info = {
                'path': str(demo_video),
                'duration': video_info.duration_seconds,
                'fps': video_info.fps,
                'width': video_info.width,
                'height': video_info.height
            }
            st.success("✅ Vídeo demo seleccionado")
            st.rerun()
    else:
        st.info("No hay vídeo demo disponible")

# YouTube download
elif st.session_state.video_source == 'youtube':
    st.markdown("### 🎬 Descargar desde YouTube")

    youtube_url = st.text_input(
        "URL del vídeo:",
        placeholder="https://youtube.com/watch?v=..."
    )

    if youtube_url and st.button("🔍 Cargar información"):
        with st.spinner("Obteniendo información del vídeo..."):
            try:
                import yt_dlp

                ydl_opts = {
                    'quiet': True,
                    'no_warnings': True,
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(youtube_url, download=False)

                    st.success("✅ Vídeo encontrado")

                    # Display video info
                    col1, col2 = st.columns([1, 3])

                    with col1:
                        if 'thumbnail' in info:
                            st.image(info['thumbnail'])

                    with col2:
                        st.markdown(f"**{info.get('title', 'Sin título')}**")
                        st.caption(f"📊 Duración: {info.get('duration', 0) // 60}:{info.get('duration', 0) % 60:02d}")
                        st.caption(f"📅 Subido: {info.get('upload_date', 'N/A')}")
                        st.caption(f"👁️ {info.get('view_count', 0):,} vistas")
                        st.caption(f"📺 Canal: {info.get('uploader', 'N/A')}")

                    # Download options
                    st.markdown("### Opciones de descarga")

                    quality = st.selectbox(
                        "Calidad vídeo:",
                        options=['360p', '480p', '720p', '1080p'],
                        index=2
                    )

                    use_segment = st.checkbox("⏱️ Procesar solo un segmento")

                    if use_segment:
                        col1, col2 = st.columns(2)
                        duration = info.get('duration', 3600)

                        with col1:
                            start_time = st.time_input("Inicio:", value=None)
                        with col2:
                            end_time = st.time_input("Fin:", value=None)

                    st.info(f"💾 Espacio necesario: ~{info.get('filesize_approx', 1e9) / 1e9:.1f} GB")
                    st.info("⏱️ Tiempo descarga estimado: ~2-3 min")

                    if st.button("⬇️ DESCARGAR Y CONTINUAR", type="primary"):
                        with st.spinner("Descargando vídeo..."):
                            download_dir = Path("videos/downloads")
                            download_dir.mkdir(parents=True, exist_ok=True)

                            ydl_opts = {
                                'format': f'bestvideo[height<={quality[:-1]}]+bestaudio/best',
                                'outtmpl': str(download_dir / '%(title)s.%(ext)s'),
                                'progress_hooks': [lambda d: st.write(f"📥 {d.get('status', 'downloading')}")],
                            }

                            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                                ydl.download([youtube_url])

                            st.success("✅ Vídeo descargado exitosamente")
                            # Update session state with downloaded video path
                            # (implementation continues...)

            except Exception as e:
                st.error(f"❌ Error al obtener información: {e}")
                st.info("💡 Verifica que la URL sea correcta y que el vídeo sea público")

# Navigation buttons
st.markdown("---")

col1, col2, col3 = st.columns([1, 2, 1])

with col1:
    if st.button("⬅️ Volver a Home"):
        st.switch_page("app.py")

with col3:
    if st.session_state.video_file:
        if st.button("Siguiente: Configuración ➡️", type="primary"):
            st.session_state.step = 2
            st.switch_page("pages/1_1_configuracion.py")
    else:
        st.button("Siguiente: Configuración ➡️", disabled=True)
        st.caption("⚠️ Selecciona un vídeo primero")
