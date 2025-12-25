"""
Historial - Analysis History Page
"""

import streamlit as st
from pathlib import Path
import sys
import pandas as pd
from datetime import datetime, timedelta

# Add APP to path
app_dir = Path(__file__).parent.parent.parent / "APP"
sys.path.insert(0, str(app_dir))

st.set_page_config(page_title="Historial", page_icon="📚", layout="wide")

st.title("📚 Historial de Análisis")
st.markdown("### Todos los análisis realizados")

from streamlit_app.utils.database import load_metadata, get_recent_analyses, delete_analysis

# Filters
st.markdown("## 🔍 Filtros")

col1, col2, col3, col4 = st.columns(4)

with col1:
    status_filter = st.multiselect(
        "Estado:",
        options=["completed", "processing", "error", "cancelled"],
        default=["completed", "processing"]
    )

with col2:
    date_range = st.date_input(
        "Rango de fechas:",
        value=(datetime.now() - timedelta(days=30), datetime.now()),
        max_value=datetime.now()
    )

with col3:
    venue_filter = st.multiselect(
        "Pabellón:",
        options=["Saski Baskonia (home)", "Visitante", "Todos"],
        default=["Todos"]
    )

with col4:
    category_filter = st.multiselect(
        "Categoría:",
        options=["Primer Equipo", "Equipo B", "Juvenil", "Entreno"],
        default=["Primer Equipo"]
    )

if st.button("🔄 Aplicar Filtros"):
    st.rerun()

st.markdown("---")

# Statistics summary
st.markdown("## 📊 Resumen")

all_analyses = load_metadata().get('analyses', [])

# Filter analyses
filtered_analyses = [
    a for a in all_analyses
    if a.get('status', '') in status_filter
]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Análisis", len(filtered_analyses))

with col2:
    completed = len([a for a in filtered_analyses if a.get('status') == 'completed'])
    st.metric("Completados", completed)

with col3:
    processing = len([a for a in filtered_analyses if a.get('status') == 'processing'])
    st.metric("En Proceso", processing)

with col4:
    errors = len([a for a in filtered_analyses if a.get('status') == 'error'])
    st.metric("Errores", errors)

st.markdown("---")

# Analysis table
st.markdown("## 📋 Lista de Análisis")

if filtered_analyses:
    # Convert to DataFrame
    df_data = []

    for analysis in filtered_analyses:
        df_data.append({
            'ID': analysis['id'],
            'Nombre': analysis['name'],
            'Fecha': analysis['date'],
            'Pabellón': analysis.get('venue', 'N/A'),
            'Categoría': analysis.get('category', 'N/A'),
            'Estado': analysis['status'],
            'Jugadores': analysis.get('players', 0),
            'Duración': analysis.get('duration', '00:00:00'),
            'Creado': analysis.get('created_at', '')[:10]
        })

    df = pd.DataFrame(df_data)

    # Sortable table
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            'ID': st.column_config.TextColumn('ID', width='small'),
            'Estado': st.column_config.TextColumn(
                'Estado',
                help="Estado del análisis"
            ),
            'Jugadores': st.column_config.NumberColumn('Jugadores', width='small')
        }
    )

    # Detailed view
    st.markdown("### 🔍 Vista Detallada")

    selected_id = st.selectbox(
        "Seleccionar análisis para ver detalles:",
        options=[a['ID'] for a in df_data],
        format_func=lambda x: f"{x} - {next((a['Nombre'] for a in df_data if a['ID'] == x), 'N/A')}"
    )

    if selected_id:
        selected_analysis = next((a for a in all_analyses if a['id'] == selected_id), None)

        if selected_analysis:
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"## {selected_analysis['name']}")

                st.markdown(f"""
                **Información:**
                - **ID:** {selected_analysis['id']}
                - **Fecha:** {selected_analysis['date']}
                - **Pabellón:** {selected_analysis.get('venue', 'N/A')}
                - **Categoría:** {selected_analysis.get('category', 'N/A')}
                - **Competición:** {selected_analysis.get('competition', 'N/A')}

                **Resultados:**
                - **Duración:** {selected_analysis.get('duration', 'N/A')}
                - **Jugadores detectados:** {selected_analysis.get('players', 0)}
                - **Tiros registrados:** {selected_analysis.get('shots', 0)}
                - **Estado:** {selected_analysis['status']}

                **Tiempos:**
                - **Creado:** {selected_analysis.get('created_at', 'N/A')}
                - **Tiempo de procesamiento:** {selected_analysis.get('processing_time_seconds', 0) // 60:.0f} min
                """)

            with col2:
                st.markdown("### Acciones")

                if st.button("👁️ Ver Dashboard", use_container_width=True):
                    st.session_state.current_analysis = selected_id
                    st.switch_page("pages/2_dashboard.py")

                if st.button("📤 Exportar", use_container_width=True):
                    from streamlit_app.utils.export import export_analysis
                    export_path = export_analysis(selected_id)
                    st.success(f"✅ Exportado: {export_path.name}")

                if st.button("🔄 Reprocesar", use_container_width=True):
                    st.session_state.video_file = selected_analysis['video_path']
                    st.switch_page("pages/1_1_configuracion.py")

                st.markdown("---")

                if st.button("🗑️ Eliminar", use_container_width=True, type="secondary"):
                    if st.session_state.get('confirm_delete', False):
                        delete_analysis(selected_id)
                        st.success("✅ Análisis eliminado")
                        del st.session_state['confirm_delete']
                        st.rerun()
                    else:
                        st.session_state.confirm_delete = True
                        st.warning("⚠️ Click nuevamente para confirmar")

else:
    st.info("📭 No hay análisis que coincidan con los filtros")

st.markdown("---")

# Charts and trends
st.markdown("## 📈 Tendencias")

if all_analyses:
    # Analyses over time
    st.markdown("### Análisis por mes")

    # Group by month
    from collections import defaultdict

    monthly_counts = defaultdict(int)

    for analysis in all_analyses:
        created_at = analysis.get('created_at', '')
        if created_at:
            month = created_at[:7]  # YYYY-MM
            monthly_counts[month] += 1

    # Create chart data
    import matplotlib.pyplot as plt

    months = sorted(monthly_counts.keys())
    counts = [monthly_counts[m] for m in months]

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(months, counts, color='#FF6B35')
    ax.set_xlabel('Mes')
    ax.set_ylabel('Número de Análisis')
    ax.set_title('Análisis por Mes')
    plt.xticks(rotation=45)

    st.pyplot(fig)

    # Success rate
    st.markdown("### Tasa de Éxito")

    completed = len([a for a in all_analyses if a.get('status') == 'completed'])
    total = len(all_analyses)
    success_rate = (completed / total * 100) if total > 0 else 0

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total", total)
    with col2:
        st.metric("Completados", completed)
    with col3:
        st.metric("Tasa de Éxito", f"{success_rate:.1f}%")

    st.progress(success_rate / 100)

st.markdown("---")

if st.button("⬅️ Volver a Home"):
    st.switch_page("app.py")
