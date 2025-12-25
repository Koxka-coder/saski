"""
Calibración - Homography Calibration Page
"""

import streamlit as st
from pathlib import Path
import sys
import cv2
import numpy as np

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Calibración", page_icon="🔧", layout="wide")

st.title("🔧 Calibración de Homografía")
st.markdown("### Configurar transformación de coordenadas para cada pabellón")

# Initialize session state
if 'calibration_state' not in st.session_state:
    st.session_state.calibration_state = {
        'venue': None,
        'video_path': None,
        'frame_number': 100,
        'reference_frame': None,
        'points_image': [],
        'points_court': [],
        'matrix_H': None,
        'step': 1
    }

cal_state = st.session_state.calibration_state

# Venue selection
st.markdown("## 📍 Seleccionar Pabellón")

from streamlit_app.utils.database import list_venues, get_calibration, save_calibration

existing_venues = list_venues()

col1, col2 = st.columns([2, 1])

with col1:
    venue_option = st.radio(
        "Opción:",
        options=["Nuevo pabellón", "Recalibrar existente"],
        horizontal=True
    )

    if venue_option == "Nuevo pabellón":
        venue_name = st.text_input("Nombre del pabellón:", placeholder="Ej: Saski Baskonia (home)")
    else:
        if existing_venues:
            venue_name = st.selectbox("Seleccionar pabellón:", options=existing_venues)
        else:
            st.warning("⚠️ No hay pabellones calibrados todavía")
            venue_name = None

    cal_state['venue'] = venue_name

with col2:
    if venue_name and venue_name in existing_venues:
        calibration = get_calibration(venue_name)
        if calibration:
            st.success(f"✅ Calibración existente")
            st.caption(f"Actualizada: {calibration['updated_at'][:10]}")
            st.caption(f"Puntos: {len(calibration.get('points_image', []))}")

st.markdown("---")

# Video and frame selection
st.markdown("## 🎬 Seleccionar Frame de Referencia")

col1, col2 = st.columns([2, 1])

with col1:
    # Video source
    video_source = st.radio(
        "Fuente de vídeo:",
        options=["Subir nuevo vídeo", "Usar vídeo existente"],
        horizontal=True
    )

    if video_source == "Subir nuevo vídeo":
        uploaded_file = st.file_uploader(
            "Seleccionar vídeo:",
            type=['mp4', 'avi', 'mov']
        )

        if uploaded_file:
            # Save temporarily
            temp_path = Path("videos/calibration") / uploaded_file.name
            temp_path.parent.mkdir(parents=True, exist_ok=True)

            with open(temp_path, 'wb') as f:
                f.write(uploaded_file.getvalue())

            cal_state['video_path'] = str(temp_path)

    else:
        # List existing videos
        video_dir = Path("videos/source")
        if video_dir.exists():
            video_files = list(video_dir.glob("*.mp4"))
            if video_files:
                selected_video = st.selectbox(
                    "Seleccionar vídeo:",
                    options=[v.name for v in video_files]
                )
                cal_state['video_path'] = str(video_dir / selected_video)
            else:
                st.warning("⚠️ No hay vídeos disponibles")
        else:
            st.warning("⚠️ Directorio de vídeos no encontrado")

with col2:
    # Frame selection
    if cal_state['video_path']:
        st.markdown("**Frame a usar:**")

        frame_number = st.number_input(
            "Número de frame:",
            min_value=0,
            max_value=10000,
            value=100,
            help="Frame claro donde se vea toda la cancha"
        )

        cal_state['frame_number'] = frame_number

        if st.button("📸 Cargar Frame"):
            # Extract frame
            cap = cv2.VideoCapture(cal_state['video_path'])
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
            ret, frame = cap.read()
            cap.release()

            if ret:
                cal_state['reference_frame'] = frame
                st.success("✅ Frame cargado")
            else:
                st.error("❌ Error al cargar frame")

# Display reference frame and point selection
if cal_state['reference_frame'] is not None:
    st.markdown("---")
    st.markdown("## 📍 Selección de Puntos de Referencia")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("**Frame de referencia:**")

        # Display frame
        display_frame = cal_state['reference_frame'].copy()

        # Draw existing points
        for i, point in enumerate(cal_state['points_image']):
            cv2.circle(display_frame, (int(point[0]), int(point[1])), 5, (0, 255, 0), -1)
            cv2.putText(display_frame, str(i+1), (int(point[0])+10, int(point[1])-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        st.image(display_frame, channels="BGR", use_container_width=True)

        st.caption("💡 Click en la imagen para añadir puntos (requiere implementación interactiva)")

    with col2:
        st.markdown("**Instrucciones:**")

        st.markdown("""
        Selecciona **4-8 puntos** de referencia visibles en la cancha:

        1. **Esquinas del rectángulo de juego** (mínimo 4)
        2. **Centro de la cancha**
        3. **Línea de tiros libres**
        4. **Línea de 3 puntos**

        **Orden recomendado:**
        1. Esquina superior izquierda
        2. Esquina superior derecha
        3. Esquina inferior derecha
        4. Esquina inferior izquierda
        5. Centro de cancha
        6. ...más puntos si es necesario
        """)

        st.markdown("---")

        # Manual point input (alternative to clicking)
        st.markdown("**Añadir punto manualmente:**")

        col_x, col_y = st.columns(2)
        with col_x:
            point_x = st.number_input("X (píxeles):", min_value=0, max_value=1920, value=0, key="point_x")
        with col_y:
            point_y = st.number_input("Y (píxeles):", min_value=0, max_value=1080, value=0, key="point_y")

        if st.button("➕ Añadir Punto"):
            cal_state['points_image'].append([point_x, point_y])
            st.success(f"✅ Punto {len(cal_state['points_image'])} añadido")
            st.rerun()

        # Show current points
        if cal_state['points_image']:
            st.markdown(f"**Puntos seleccionados:** {len(cal_state['points_image'])}")

            for i, point in enumerate(cal_state['points_image']):
                col_num, col_coords, col_del = st.columns([1, 3, 1])
                with col_num:
                    st.text(f"{i+1}.")
                with col_coords:
                    st.text(f"({point[0]:.0f}, {point[1]:.0f})")
                with col_del:
                    if st.button("🗑️", key=f"del_{i}"):
                        cal_state['points_image'].pop(i)
                        st.rerun()

        if st.button("🔄 Limpiar todos"):
            cal_state['points_image'] = []
            st.rerun()

    # Calculate homography
    if len(cal_state['points_image']) >= 4:
        st.markdown("---")
        st.markdown("## 🧮 Calcular Homografía")

        # Define court points (FIBA standard)
        court_length = 28.0  # meters
        court_width = 15.0

        # Default court points (can be customized)
        default_court_points = [
            [0, 0],                    # Top-left
            [court_length, 0],         # Top-right
            [court_length, court_width], # Bottom-right
            [0, court_width],          # Bottom-left
            [court_length/2, court_width/2],  # Center
            [5.8, court_width/2],      # Free throw line left
            [court_length-5.8, court_width/2],  # Free throw line right
            [court_length/2, 0],       # Top center
        ]

        # Select corresponding court points
        cal_state['points_court'] = default_court_points[:len(cal_state['points_image'])]

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Puntos en imagen (píxeles):**")
            for i, p in enumerate(cal_state['points_image']):
                st.text(f"{i+1}. ({p[0]:.0f}, {p[1]:.0f})")

        with col2:
            st.markdown("**Puntos en cancha (metros):**")
            for i, p in enumerate(cal_state['points_court']):
                st.text(f"{i+1}. ({p[0]:.1f}, {p[1]:.1f})")

        if st.button("🧮 CALCULAR HOMOGRAFÍA", type="primary"):
            try:
                # Convert to numpy arrays
                points_img = np.array(cal_state['points_image'], dtype=np.float32)
                points_court = np.array(cal_state['points_court'], dtype=np.float32)

                # Calculate homography
                H, status = cv2.findHomography(points_img, points_court)

                cal_state['matrix_H'] = H

                st.success("✅ Matriz de homografía calculada")

                # Show matrix
                st.markdown("**Matriz H:**")
                st.code(str(H))

                # Validation
                st.markdown("### 📊 Validación")

                errors = []
                for img_pt, court_pt in zip(points_img, points_court):
                    # Transform point
                    img_pt_h = np.array([[img_pt[0], img_pt[1]]], dtype=np.float32)
                    transformed = cv2.perspectiveTransform(np.array([img_pt_h]), H)

                    # Calculate error
                    error = np.linalg.norm(transformed[0][0] - court_pt)
                    errors.append(error)

                mean_error = np.mean(errors)
                max_error = np.max(errors)

                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Error medio", f"{mean_error:.4f} m")
                with col2:
                    st.metric("Error máximo", f"{max_error:.4f} m")

                if mean_error < 1.0:
                    st.success("✅ Calibración aceptable (error < 1.0m)")
                else:
                    st.warning("⚠️ Error alto. Considera añadir más puntos o revisar la selección.")

                # Save calibration
                st.markdown("---")

                if st.button("💾 GUARDAR CALIBRACIÓN", type="primary"):
                    calibration_data = {
                        'points_image': [[float(x), float(y)] for x, y in cal_state['points_image']],
                        'points_court': [[float(x), float(y)] for x, y in cal_state['points_court']],
                        'matrix_H': H.tolist(),
                        'video_path': cal_state['video_path'],
                        'frame_number': cal_state['frame_number'],
                        'mean_error': float(mean_error),
                        'max_error': float(max_error)
                    }

                    save_calibration(cal_state['venue'], calibration_data)

                    st.success(f"✅ Calibración guardada para: {cal_state['venue']}")
                    st.balloons()

                    # Also save to calibration directory
                    calib_dir = Path("calibration")
                    calib_dir.mkdir(parents=True, exist_ok=True)

                    np.save(calib_dir / f"{cal_state['venue']}_matrix.npy", H)

                    import json
                    with open(calib_dir / f"{cal_state['venue']}_calibration.json", 'w') as f:
                        json.dump(calibration_data, f, indent=2)

                    st.info(f"📁 Archivos guardados en: calibration/")

            except Exception as e:
                st.error(f"❌ Error al calcular homografía: {e}")

st.markdown("---")

if st.button("⬅️ Volver a Home"):
    st.switch_page("app.py")
