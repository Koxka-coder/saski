"""
Dashboard - Results Visualization Page
"""

import streamlit as st
from pathlib import Path
import sys
import pandas as pd
import numpy as np

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Dashboard", page_icon="📈", layout="wide")

# Check if analysis is selected
if 'current_analysis' not in st.session_state:
    st.warning("⚠️ No hay análisis seleccionado")
    if st.button("⬅️ Volver a Home"):
        st.switch_page("app.py")
    st.stop()

from streamlit_app.utils.database import get_analysis_by_id

analysis = get_analysis_by_id(st.session_state.current_analysis)

if not analysis:
    st.error("❌ Análisis no encontrado")
    st.stop()

# Header
col1, col2, col3 = st.columns([3, 1, 1])

with col1:
    st.title(f"🏀 {analysis['name']}")
    st.caption(f"📅 {analysis['date']} | 📍 {analysis.get('venue', 'N/A')}")

with col2:
    if st.button("📤 Exportar"):
        from streamlit_app.utils.export import export_analysis
        export_path = export_analysis(analysis['id'])
        st.success(f"✅ Exportado: {export_path.name}")

with col3:
    if st.button("🔄 Reprocesar"):
        st.session_state.video_file = analysis['video_path']
        st.switch_page("pages/1_1_configuracion.py")

st.markdown("---")

# Sidebar filters
with st.sidebar:
    st.markdown("## 🎯 Filtros")

    # Track ID filter
    st.markdown("### Track ID")
    all_tracks = st.checkbox("Todos", value=True)

    if not all_tracks:
        # Mock track IDs
        selected_tracks = st.multiselect(
            "Seleccionar jugadores:",
            options=[f"Track {i}" for i in range(1, 11)],
            default=[f"Track {i}" for i in range(1, 11)]
        )
    else:
        selected_tracks = [f"Track {i}" for i in range(1, 11)]

    st.markdown("---")

    # Period filter
    st.markdown("### Periodo")
    q1 = st.checkbox("1Q", value=True)
    q2 = st.checkbox("2Q", value=True)
    q3 = st.checkbox("3Q", value=True)
    q4 = st.checkbox("4Q", value=True)

    st.markdown("---")

    # Action filter
    st.markdown("### Acciones")
    show_shots_3 = st.checkbox("Tiros 3", value=True)
    show_layups = st.checkbox("Layups", value=True)
    show_possessions = st.checkbox("Posesiones", value=True)

    st.markdown("---")

    if st.button("🔄 Aplicar Filtros"):
        st.rerun()

# Main content area
tab1, tab2, tab3, tab4 = st.tabs(["📊 Métricas", "🎬 Vídeo Anotado", "🗺️ Heatmaps", "📈 Shot Charts"])

# Tab 1: Metrics
with tab1:
    st.markdown("## 📊 Métricas Globales del Partido")

    # Load stats for global metrics
    results_path_for_metrics = Path(analysis.get('results_path', ''))
    stats_csv_for_metrics = results_path_for_metrics / f"{Path(analysis.get('video_path', '')).stem}_stats.csv"

    if stats_csv_for_metrics.exists():
        stats_data = pd.read_csv(stats_csv_for_metrics)

        # Calculate team totals
        total_points = stats_data['points'].sum() if 'points' in stats_data.columns else 0
        total_3pa = stats_data['3pa'].sum() if '3pa' in stats_data.columns else 0
        total_3pm = stats_data['3pm'].sum() if '3pm' in stats_data.columns else 0
        total_layup_a = stats_data['layup_a'].sum() if 'layup_a' in stats_data.columns else 0
        total_layup_m = stats_data['layup_m'].sum() if 'layup_m' in stats_data.columns else 0
        total_fga = stats_data['fga'].sum() if 'fga' in stats_data.columns else 0
        total_fgm = stats_data['fgm'].sum() if 'fgm' in stats_data.columns else 0
        num_players = len(stats_data)

        # Calculate percentages
        three_pct = (total_3pm / total_3pa * 100) if total_3pa > 0 else 0
        layup_pct = (total_layup_m / total_layup_a * 100) if total_layup_a > 0 else 0
        fg_pct = (total_fgm / total_fga * 100) if total_fga > 0 else 0

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Duración", analysis.get('duration', 'N/A'))
        with col2:
            st.metric("Jugadores", num_players)
        with col3:
            st.metric("Puntos Totales", int(total_points))
        with col4:
            st.metric("FG% del Equipo", f"{fg_pct:.1f}%")

        st.markdown("### Efectividad global")
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Tiros de 3", f"{int(total_3pm)}/{int(total_3pa)} ({three_pct:.1f}%)")
        with col2:
            st.metric("Layups/Mates", f"{int(total_layup_m)}/{int(total_layup_a)} ({layup_pct:.1f}%)")
        with col3:
            st.metric("Total FG", f"{int(total_fgm)}/{int(total_fga)} ({fg_pct:.1f}%)")
    else:
        # Fallback to mock data
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Duración", analysis.get('duration', '01:38:24'))
        with col2:
            st.metric("Jugadores", analysis.get('players', 10))
        with col3:
            st.metric("Tiros 3", "47 (66% FG)")
        with col4:
            st.metric("Layups", "28 (79% FG)")

    st.markdown("---")

    # Player statistics table
    st.markdown("## 👥 Estadísticas por Jugador")

    # Load actual stats from CSV
    results_path = Path(analysis.get('results_path', ''))
    stats_csv = results_path / f"{Path(analysis.get('video_path', '')).stem}_stats.csv"

    if stats_csv.exists():
        player_stats = pd.read_csv(stats_csv)

        # Rename columns for display
        display_df = player_stats.copy()

        # Convert time to minutes
        if 'time_on_court_s' in display_df.columns:
            display_df['Tiempo (min)'] = (display_df['time_on_court_s'] / 60).round(1)

        # Create display columns
        display_columns = {
            'track_id': 'Jugador',
            'Tiempo (min)': 'Tiempo (min)',
            'fga': 'FGA',
            'fgm': 'FGM',
            'fg_pct': 'FG%',
            '3pa': '3PA',
            '3pm': '3PM',
            '3p_pct': '3P%',
            'layup_a': 'Layup A',
            'layup_m': 'Layup M',
            'layup_pct': 'Layup%',
            'points': 'Puntos',
            'blocks': 'Bloqueos',
            'possession_count': 'Posesiones',
            'per': 'PER',
            'ts_pct': 'TS%',
            'usage_rate': 'Usage%'
        }

        # Select available columns
        available_cols = [col for col in display_columns.keys() if col in display_df.columns or col == 'Tiempo (min)']
        display_df = display_df[[col for col in available_cols]]
        display_df.columns = [display_columns[col] for col in available_cols]

        # Display dataframe
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                'Jugador': st.column_config.TextColumn('Jugador', width='small'),
                'Tiempo (min)': st.column_config.NumberColumn('Tiempo (min)', format="%.1f"),
                'FG%': st.column_config.ProgressColumn(
                    'FG%',
                    min_value=0,
                    max_value=100,
                    format="%.1f%%"
                ),
                '3P%': st.column_config.ProgressColumn(
                    '3P%',
                    min_value=0,
                    max_value=100,
                    format="%.1f%%"
                ),
                'Layup%': st.column_config.ProgressColumn(
                    'Layup%',
                    min_value=0,
                    max_value=100,
                    format="%.1f%%"
                ),
                'TS%': st.column_config.ProgressColumn(
                    'TS%',
                    min_value=0,
                    max_value=100,
                    format="%.1f%%"
                ),
                'PER': st.column_config.NumberColumn('PER', format="%.1f"),
                'Usage%': st.column_config.NumberColumn('Usage%', format="%.1f%%"),
                'Puntos': st.column_config.NumberColumn('Puntos', format="%d")
            }
        )
    else:
        st.warning("⚠️ No se encontró el archivo de estadísticas")
        # Fallback to mock data
        player_stats = pd.DataFrame({
            'Jugador': [f"Track {i}" for i in range(1, 11)],
            'Tiempo (min)': [32.5, 28.3, 25.7, 24.1, 22.8, 18.5, 15.2, 12.8, 8.5, 5.3],
            'Puntos': [24, 18, 15, 21, 12, 9, 15, 6, 12, 9]
        })
        st.dataframe(player_stats, use_container_width=True, hide_index=True)

    # Top performers
    st.markdown("### 🏆 Mejores Rendimientos")

    col1, col2, col3, col4 = st.columns(4)

    if stats_csv.exists():
        with col1:
            st.markdown("**🎯 Máximo Anotador**")
            if 'points' in player_stats.columns:
                top_scorers = player_stats.nlargest(3, 'points')[['track_id', 'points']]
                for i, (_, row) in enumerate(top_scorers.iterrows(), 1):
                    st.markdown(f"{i}. {row['track_id']} ({int(row['points'])} pts)")
            else:
                st.markdown("_No disponible_")

        with col2:
            st.markdown("**🎯 Mejor 3P%**")
            if '3p_pct' in player_stats.columns and '3pa' in player_stats.columns:
                # Filter players with at least 3 attempts
                qualified = player_stats[player_stats['3pa'] >= 3]
                if len(qualified) > 0:
                    top_3p = qualified.nlargest(3, '3p_pct')[['track_id', '3pm', '3pa', '3p_pct']]
                    for i, (_, row) in enumerate(top_3p.iterrows(), 1):
                        st.markdown(f"{i}. {row['track_id']} ({int(row['3pm'])}/{int(row['3pa'])}, {row['3p_pct']:.1f}%)")
                else:
                    st.markdown("_No disponible_")
            else:
                st.markdown("_No disponible_")

        with col3:
            st.markdown("**⚡ Mayor PER**")
            if 'per' in player_stats.columns:
                top_per = player_stats.nlargest(3, 'per')[['track_id', 'per']]
                for i, (_, row) in enumerate(top_per.iterrows(), 1):
                    st.markdown(f"{i}. {row['track_id']} (PER: {row['per']:.1f})")
            else:
                st.markdown("_No disponible_")

        with col4:
            st.markdown("**🛡️ Mejor Defensor**")
            if 'blocks' in player_stats.columns:
                top_defenders = player_stats.nlargest(3, 'blocks')[['track_id', 'blocks']]
                for i, (_, row) in enumerate(top_defenders.iterrows(), 1):
                    st.markdown(f"{i}. {row['track_id']} ({int(row['blocks'])} bloqueos)")
            else:
                st.markdown("_No disponible_")
    else:
        # Fallback for mock data
        with col1:
            st.markdown("**⏱️ Más tiempo**")
            st.markdown("1. Track 1 (32.5 min)")
            st.markdown("2. Track 2 (28.3 min)")

        with col2:
            st.markdown("**🎯 Más puntos**")
            st.markdown("1. Track 1 (24 pts)")
            st.markdown("2. Track 4 (21 pts)")

        with col3:
            st.markdown("**📊 Mayor efectividad**")
            st.markdown("_No disponible_")

        with col4:
            st.markdown("**🛡️ Mejor defensor**")
            st.markdown("_No disponible_")

# Tab 2: Annotated Video
with tab2:
    st.markdown("## 🎬 Vídeo Anotado")

    # Video player placeholder
    st.info("📹 Reproductor de vídeo (requiere archivo de vídeo procesado)")

    # Mock video path
    video_path = Path(analysis.get('video_path', ''))

    if video_path.exists():
        # Display video
        st.video(str(video_path))

        # Playback controls
        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            playback_speed = st.select_slider(
                "Velocidad:",
                options=[0.25, 0.5, 0.75, 1.0, 1.5, 2.0],
                value=1.0
            )

        with col2:
            show_trajectories = st.checkbox("☑️ Mostrar trayectorias", value=True)

        with col3:
            show_stats = st.checkbox("☑️ Mostrar estadísticas", value=False)

    else:
        st.warning("⚠️ Vídeo anotado no disponible")
        st.caption("El vídeo se generará al finalizar el procesamiento")

    # Frame-by-frame navigation
    st.markdown("### 🎞️ Navegación Frame")

    frame_number = st.slider(
        "Frame:",
        min_value=0,
        max_value=1000,
        value=0
    )

    # Display frame (mock)
    st.info(f"Frame #{frame_number} - Timestamp: {frame_number / 30:.2f}s")

# Tab 3: Heatmaps
with tab3:
    st.markdown("## 🗺️ Heatmaps de Posición")

    # Player selection for heatmap
    heatmap_player = st.selectbox(
        "Seleccionar jugador:",
        options=["Todos los jugadores"] + [f"Track {i}" for i in range(1, 11)]
    )

    # Display heatmap (mock image)
    st.info("🗺️ Heatmap de ocupación de cancha")

    # Mock heatmap - would be actual image in production
    col1, col2 = st.columns([2, 1])

    with col1:
        # Placeholder for heatmap image
        import matplotlib.pyplot as plt
        import matplotlib.patches as patches

        fig, ax = plt.subplots(figsize=(10, 6))

        # Draw court
        court = patches.Rectangle((0, 0), 28, 15, linewidth=2, edgecolor='black', facecolor='lightgreen', alpha=0.3)
        ax.add_patch(court)

        # Mock heatmap data
        x = np.random.rand(100) * 28
        y = np.random.rand(100) * 15

        heatmap = ax.hexbin(x, y, gridsize=20, cmap='YlOrRd', alpha=0.7)

        ax.set_xlim(0, 28)
        ax.set_ylim(0, 15)
        ax.set_xlabel('Longitud (m)')
        ax.set_ylabel('Ancho (m)')
        ax.set_title(f'Heatmap - {heatmap_player}')

        plt.colorbar(heatmap, label='Densidad')

        st.pyplot(fig)

    with col2:
        st.markdown("### 📊 Estadísticas")
        st.metric("Tiempo total", "32.5 min")
        st.metric("Posiciones registradas", "1,247")
        st.metric("Zona más frecuente", "Perímetro (3pts)")
        st.metric("% en zona de 3", "68%")
        st.metric("% en zona pintada", "32%")

    # Zone analysis
    st.markdown("### 📍 Análisis por Zonas")

    zone_col1, zone_col2, zone_col3, zone_col4 = st.columns(4)

    with zone_col1:
        st.metric("Zona 3 Derecha", "28%")
    with zone_col2:
        st.metric("Zona 3 Centro", "22%")
    with zone_col3:
        st.metric("Zona 3 Izquierda", "18%")
    with zone_col4:
        st.metric("Zona Pintada", "32%")

# Tab 4: Shot Charts
with tab4:
    st.markdown("## 📈 Shot Charts")

    # Shot chart options
    col1, col2 = st.columns([3, 1])

    with col1:
        chart_type = st.radio(
            "Tipo de gráfico:",
            options=["Por resultado (make/miss)", "Por tipo de tiro", "Mapa de calor"],
            horizontal=True
        )

    with col2:
        show_makes_only = st.checkbox("Solo encestados", value=False)

    # Display shot chart (mock)
    fig, ax = plt.subplots(figsize=(12, 7))

    # Draw half court
    from matplotlib.patches import Arc, Circle, Rectangle

    # Court dimensions (half court)
    court_length = 14  # meters (half court)
    court_width = 15

    # Draw court outline
    ax.add_patch(Rectangle((0, 0), court_length, court_width, fill=False, edgecolor='black', linewidth=2))

    # Draw 3-point line (arc)
    three_point_arc = Arc((0, court_width/2), 12.5, 12.5, theta1=-67.5, theta2=67.5, edgecolor='black', linewidth=2, fill=False)
    ax.add_patch(three_point_arc)

    # Draw free throw circle
    free_throw_circle = Circle((5.8, court_width/2), 1.8, edgecolor='black', linewidth=2, fill=False)
    ax.add_patch(free_throw_circle)

    # Draw basket
    basket = Circle((0, court_width/2), 0.23, color='orange', zorder=10)
    ax.add_patch(basket)

    # Mock shot data
    np.random.seed(42)
    n_shots = 50

    shot_x = np.random.uniform(1, 13, n_shots)
    shot_y = np.random.uniform(1, 14, n_shots)
    shot_made = np.random.choice([True, False], n_shots, p=[0.65, 0.35])

    # Plot shots
    for x, y, made in zip(shot_x, shot_y, shot_made):
        if show_makes_only and not made:
            continue

        color = 'green' if made else 'red'
        marker = 'o' if made else 'x'
        ax.scatter(x, y, c=color, marker=marker, s=100, alpha=0.6, edgecolors='black', linewidth=1)

    ax.set_xlim(-1, 15)
    ax.set_ylim(-1, 16)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Shot Chart - Todos los jugadores', fontsize=16, fontweight='bold')

    # Legend
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', markerfacecolor='green', markersize=10, label='Encestado'),
        Line2D([0], [0], marker='x', color='w', markerfacecolor='red', markersize=10, label='Fallado')
    ]
    ax.legend(handles=legend_elements, loc='upper right')

    st.pyplot(fig)

    # Shot statistics
    st.markdown("### 📊 Estadísticas de Tiros")

    col1, col2, col3, col4 = st.columns(4)

    made_shots = np.sum(shot_made)
    total_shots = len(shot_made)

    with col1:
        st.metric("Total tiros", total_shots)
    with col2:
        st.metric("Encestados", made_shots)
    with col3:
        st.metric("Fallados", total_shots - made_shots)
    with col4:
        st.metric("Efectividad", f"{100 * made_shots / total_shots:.1f}%")

    # Shot distribution
    st.markdown("### 📍 Distribución de Tiros")

    dist_col1, dist_col2, dist_col3 = st.columns(3)

    with dist_col1:
        st.metric("Tiros de 3 puntos", 32, delta="+5 vs promedio")
        st.progress(0.64)  # 64%

    with dist_col2:
        st.metric("Tiros de 2 puntos", 13, delta="-2 vs promedio")
        st.progress(0.26)

    with dist_col3:
        st.metric("Layups/Mates", 5, delta="+1 vs promedio")
        st.progress(0.10)

# Footer
st.markdown("---")

col1, col2 = st.columns([3, 1])

with col1:
    st.caption(f"Análisis generado: {analysis.get('created_at', 'N/A')}")

with col2:
    if st.button("⬅️ Volver a Home"):
        st.switch_page("app.py")
