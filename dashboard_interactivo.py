import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import anthropic
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

# ============= CONFIG =============
st.set_page_config(
    page_title="🚀 Dashboard Mega Pro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============= CUSTOM CSS =============
st.markdown("""
<style>
    * {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }

    .main {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
        color: #ffffff;
    }

    .stMetric {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
    }

    .metric-label {
        color: #ffffff;
        font-weight: bold;
        font-size: 14px;
    }

    h1 { color: #00d4ff; text-shadow: 0 0 20px rgba(0, 212, 255, 0.5); }
    h2 { color: #00ff88; text-shadow: 0 0 10px rgba(0, 255, 136, 0.3); }
    h3 { color: #00d4ff; }

    .stPlotlyChart { margin: 20px 0; }

    [data-testid="stChatMessageContent"] {
        background: rgba(51, 102, 204, 0.1);
        border-radius: 10px;
        padding: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ============= FUNCIONES =============
@st.cache_data
def cargar_datos(file_bytes=None):
    """Carga y prepara los datos del Excel (local o desde bytes subidos)"""
    import io

    FILE_LOCAL = "Dashboard_Proyectos_Febrero_2026.xlsx"

    if file_bytes is not None:
        source = io.BytesIO(file_bytes)
    elif os.path.exists(FILE_LOCAL):
        source = FILE_LOCAL
    else:
        return None

    # Leer datos con el header en fila 4 (índice 3)
    df = pd.read_excel(source, sheet_name='Datos Completos', header=3)

    # Limpiar: eliminar la primera columna vacía
    df = df.iloc[:, 1:]

    # Renombrar columnas
    new_cols = {
        'N° Proyecto': 'ID_Proyecto',
        'Sector': 'Sector',
        'Sector Archivo': 'Sector_Archivo',
        'Etapa': 'Etapa',
        'Nombre Proyecto': 'Nombre',
        'Tipo Proyecto': 'Tipo_Proyecto',
        'Estado': 'Estado',
        'Región': 'Region',
        'País': 'Pais',
        'Inversión (MM USD)': 'Inversion_USD',
        'Mandante': 'Mandante',
        'Fecha Actualización': 'Fecha_Actualizacion'
    }

    df = df.rename(columns=new_cols)

    # Limpiar datos
    df['Inversion_USD'] = pd.to_numeric(df['Inversion_USD'], errors='coerce')
    df['Fecha_Actualizacion'] = pd.to_datetime(df['Fecha_Actualizacion'], errors='coerce')

    # Eliminar filas completamente vacías
    df = df.dropna(subset=['ID_Proyecto'])

    return df

def obtener_respuesta_ai(pregunta, contexto_datos):
    """Usa Claude API para responder preguntas sobre los datos"""
    try:
        client = anthropic.Anthropic()

        prompt = f"""Eres un experto en análisis de datos muy detallado.

Analiza la siguiente pregunta sobre un dataset de proyectos de infraestructura y proporciona
una respuesta clara, accionable y detallada.

CONTEXTO DE LOS DATOS:
{contexto_datos}

PREGUNTA: {pregunta}

Proporciona:
1. Respuesta directa y concisa
2. Datos específicos y números
3. Insights clave
4. Recomendaciones si aplica

Sé preciso, utiliza los números del contexto y da respuestas que tengan valor real."""

        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return message.content[0].text
    except Exception as e:
        return f"⚠️ Error al procesar: {str(e)}"

def crear_contexto_datos(df):
    """Crea un contexto resumido para la IA"""
    total_inversion = df['Inversion_USD'].sum()
    num_proyectos = len(df)
    inversion_prom = df['Inversion_USD'].mean()

    top_sectores = df.groupby('Sector')['Inversion_USD'].sum().nlargest(5)
    top_regiones = df.groupby('Region')['Inversion_USD'].sum().nlargest(5)
    top_mandantes = df.groupby('Mandante')['Inversion_USD'].sum().nlargest(5)

    contexto = f"""
RESUMEN DE DATOS:
- Total de Proyectos: {num_proyectos:,.0f}
- Inversión Total: ${total_inversion:,.1f} MM USD
- Inversión Promedio: ${inversion_prom:,.1f} MM USD
- Inversión Máxima: ${df['Inversion_USD'].max():,.1f} MM USD
- Inversión Mínima: ${df['Inversion_USD'].min():,.1f} MM USD

TOP 5 SECTORES:
{top_sectores.to_string()}

TOP 5 REGIONES:
{top_regiones.to_string()}

TOP 5 MANDANTES:
{top_mandantes.to_string()}

DISTRIBUCIÓN POR ESTADO:
{df['Estado'].value_counts().to_string()}

ETAPAS DE LOS PROYECTOS:
{df['Etapa'].value_counts().to_string()}
"""
    return contexto

# ============= CARGAR DATOS =============
FILE_LOCAL = "Dashboard_Proyectos_Febrero_2026.xlsx"

if not os.path.exists(FILE_LOCAL):
    st.sidebar.markdown("### Cargar datos")
    uploaded = st.sidebar.file_uploader(
        "Sube el archivo Excel de proyectos",
        type=["xlsx"],
        help="Dashboard_Proyectos_Febrero_2026.xlsx"
    )
    if uploaded is None:
        st.info("Sube el archivo Excel en el panel lateral para comenzar.")
        st.stop()
    df = cargar_datos(file_bytes=uploaded.read())
else:
    df = cargar_datos()

if df is None:
    st.error("No se pudo cargar el archivo de datos.")
    st.stop()

contexto = crear_contexto_datos(df)

# ============= HEADER =============
col1, col2 = st.columns([3, 1])
with col1:
    st.title("🚀 DASHBOARD MEGA PRO - ANÁLISIS DE PROYECTOS 2026")
    st.markdown("### 📈 Análisis Inteligente en Lenguaje Natural")

with col2:
    st.metric("📊 Total Proyectos", f"{len(df):,.0f}", delta="3,993")

st.markdown("---")

# ============= KPIs PRINCIPALES =============
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    total_inv = df['Inversion_USD'].sum()
    st.metric("💰 Inversión Total", f"${total_inv:,.0f}M", "MM USD")

with col2:
    inv_prom = df['Inversion_USD'].mean()
    st.metric("📊 Inv. Promedio", f"${inv_prom:,.1f}M", "Por Proyecto")

with col3:
    inv_max = df['Inversion_USD'].max()
    st.metric("🔝 Inv. Máxima", f"${inv_max:,.0f}M", "Top Proyecto")

with col4:
    num_sectores = df['Sector'].nunique()
    st.metric("🏭 Sectores", num_sectores, "Diferentes")

with col5:
    num_regiones = df['Region'].nunique()
    st.metric("🗺️ Regiones", num_regiones, "Activas")

st.markdown("---")

# ============= TABS PRINCIPALES =============
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Visualizaciones",
    "💬 Análisis por IA",
    "🔍 Explorador de Datos",
    "📋 Tabla Completa",
    "ℹ️ Información"
])

# ============= TAB 1: VISUALIZACIONES =============
with tab1:
    st.subheader("🎨 Gráficos de Alto Impacto")

    # Row 1: Sunburst y Waterfall
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🌟 Inversión por Sector (Sunburst)")
        sector_data = df.groupby('Sector')['Inversion_USD'].sum().reset_index()
        fig_sunburst = px.sunburst(
            sector_data,
            names='Sector',
            values='Inversion_USD',
            color='Inversion_USD',
            color_continuous_scale='plasma',
            title="Distribución de Inversión",
            hover_data={'Inversion_USD': ':.2f'}
        )
        fig_sunburst.update_layout(height=500, showlegend=False)
        st.plotly_chart(fig_sunburst, use_container_width=True)

    with col2:
        st.markdown("#### 🎯 Top 15 Proyectos (Waterfall)")
        top_projects = df.nlargest(15, 'Inversion_USD')[['Nombre', 'Inversion_USD']].reset_index(drop=True)
        top_projects['Nombre_Short'] = top_projects['Nombre'].str[:30]

        fig_waterfall = go.Figure(data=[go.Bar(
            y=top_projects['Nombre_Short'],
            x=top_projects['Inversion_USD'],
            orientation='h',
            marker={'color': 'rgba(0, 212, 255, 0.7)'},
            text=top_projects['Inversion_USD'].apply(lambda v: f'${v:,.0f}M'),
            textposition='auto'
        )])
        fig_waterfall.update_layout(
            height=500,
            title="Top 15 Proyectos por Inversión",
            showlegend=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_waterfall, use_container_width=True)

    # Row 2: Scatter 3D y Pie
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🔮 Scatter 3D: Etapa vs Estado vs Inversión")
        scatter_data = df.dropna(subset=['Inversion_USD'])
        fig_scatter = px.scatter_3d(
            scatter_data,
            x='Etapa',
            y='Estado',
            z='Inversion_USD',
            color='Sector',
            size='Inversion_USD',
            hover_name='Nombre',
            hover_data={'Inversion_USD': ':.2f'},
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        fig_scatter.update_layout(height=500)
        st.plotly_chart(fig_scatter, use_container_width=True)

    with col2:
        st.markdown("#### 🥧 Distribución por Estado")
        estado_data = df.groupby('Estado')['Inversion_USD'].sum().reset_index()
        fig_pie = px.pie(
            estado_data,
            names='Estado',
            values='Inversion_USD',
            color_discrete_sequence=px.colors.sequential.Rainbow,
            hover_data={'Inversion_USD': ':.2f'}
        )
        fig_pie.update_layout(height=500)
        st.plotly_chart(fig_pie, use_container_width=True)

    # Row 3: Barras Horizontales
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 📍 Top 10 Regiones por Inversión")
        regiones = df.groupby('Region')['Inversion_USD'].sum().nlargest(10).reset_index()
        fig_regiones = px.bar(
            regiones,
            y='Region',
            x='Inversion_USD',
            orientation='h',
            color='Inversion_USD',
            color_continuous_scale='Viridis',
            hover_data={'Inversion_USD': ':.2f'}
        )
        fig_regiones.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig_regiones, use_container_width=True)

    with col2:
        st.markdown("#### 🏢 Top 10 Mandantes por Inversión")
        mandantes = df.groupby('Mandante')['Inversion_USD'].sum().nlargest(10).reset_index()
        fig_mandantes = px.bar(
            mandantes,
            y='Mandante',
            x='Inversion_USD',
            orientation='h',
            color='Inversion_USD',
            color_continuous_scale='Plasma',
            hover_data={'Inversion_USD': ':.2f'}
        )
        fig_mandantes.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig_mandantes, use_container_width=True)

# ============= TAB 2: CHAT CON IA =============
with tab2:
    st.subheader("💬 Asistente de Análisis con IA")
    st.markdown("""
    **Pregunta sobre los datos en lenguaje natural:**
    - ¿Cuál es el sector con mayor inversión?
    - ¿Qué regiones tienen proyectos activos?
    - ¿Cuáles son los proyectos más grandes?
    - ¿Cuál es la inversión promedio por sector?
    - ¿Qué mandantes tienen más proyectos?
    """)

    # Chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Input
    pregunta = st.chat_input("🤔 Haz una pregunta sobre los datos...")

    if pregunta:
        # Agregar pregunta del usuario
        st.session_state.messages.append({"role": "user", "content": pregunta})
        with st.chat_message("user"):
            st.markdown(pregunta)

        # Obtener respuesta de IA
        with st.chat_message("assistant"):
            with st.spinner("🤖 Analizando..."):
                respuesta = obtener_respuesta_ai(pregunta, contexto)
                st.markdown(respuesta)
                st.session_state.messages.append({"role": "assistant", "content": respuesta})

# ============= TAB 3: EXPLORADOR INTERACTIVO =============
with tab3:
    st.subheader("🔍 Explorador Interactivo de Datos")

    col1, col2, col3 = st.columns(3)

    with col1:
        sector_select = st.multiselect(
            "🏭 Filtrar por Sector",
            df['Sector'].unique(),
            default=df['Sector'].unique()[:3]
        )

    with col2:
        estado_select = st.multiselect(
            "📊 Filtrar por Estado",
            df['Estado'].unique(),
            default=df['Estado'].unique()
        )

    with col3:
        inv_range = st.slider(
            "💰 Rango de Inversión (MM USD)",
            float(df['Inversion_USD'].min()),
            float(df['Inversion_USD'].max()),
            (float(df['Inversion_USD'].min()), float(df['Inversion_USD'].quantile(0.75)))
        )

    # Aplicar filtros
    df_filtered = df[
        (df['Sector'].isin(sector_select)) &
        (df['Estado'].isin(estado_select)) &
        (df['Inversion_USD'] >= inv_range[0]) &
        (df['Inversion_USD'] <= inv_range[1])
    ]

    # Mostrar estadísticas filtradas
    st.markdown(f"### 📈 Estadísticas Filtradas ({len(df_filtered)} proyectos)")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Proyectos", f"{len(df_filtered):,.0f}")
    with col2:
        st.metric("Inversión Total", f"${df_filtered['Inversion_USD'].sum():,.0f}M")
    with col3:
        inv_mean = df_filtered['Inversion_USD'].mean()
        st.metric("Inv. Promedio", f"${inv_mean:,.1f}M" if pd.notna(inv_mean) else "N/A")
    with col4:
        inv_max = df_filtered['Inversion_USD'].max()
        st.metric("Inv. Máxima", f"${inv_max:,.0f}M" if pd.notna(inv_max) else "N/A")

    # Gráfico de dispersión interactivo
    st.markdown("#### 🎯 Análisis de Dispersión")
    fig_scatter_filter = px.scatter(
        df_filtered,
        x='Sector',
        y='Inversion_USD',
        size='Inversion_USD',
        color='Estado',
        hover_name='Nombre',
        hover_data={'Inversion_USD': ':.2f', 'Sector': True},
        title="Proyectos por Sector e Inversión",
        height=500
    )
    st.plotly_chart(fig_scatter_filter, use_container_width=True)

# ============= TAB 4: TABLA COMPLETA =============
with tab4:
    st.subheader("📋 Base de Datos Completa")

    # Opciones de visualización
    col1, col2, col3 = st.columns(3)
    with col1:
        num_rows = st.slider("Filas a mostrar", 10, 500, 50)
    with col2:
        sort_col = st.selectbox("Ordenar por", df.columns)
    with col3:
        sort_desc = st.checkbox("Descendente", value=True)

    df_display = df.sort_values(by=sort_col, ascending=not sort_desc).head(num_rows)

    st.dataframe(
        df_display.style.format({'Inversion_USD': '${:,.2f}'}),
        use_container_width=True,
        height=600
    )

    # Descargar CSV
    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Descargar CSV",
        data=csv,
        file_name="proyectos_export.csv",
        mime="text/csv"
    )

# ============= TAB 5: INFORMACIÓN =============
with tab5:
    st.subheader("ℹ️ Información del Dashboard")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        ### 📊 Características
        - ✨ **3,993 Proyectos** analizados
        - 🎨 **Visualizaciones interactivas** con Plotly
        - 🤖 **IA integrada** (Claude Opus 4.6)
        - 🎯 **Filtros dinámicos**
        - 💰 **Análisis financiero** detallado
        - 🌍 **Cobertura geográfica** completa

        ### 📈 Métricas Clave
        - Total Inversión: ${df['Inversion_USD'].sum():,.0f}M USD
        - Sectores: {df['Sector'].nunique()}
        - Regiones: {df['Region'].nunique()}
        - Mandantes: {df['Mandante'].nunique()}
        - Estados: {df['Estado'].nunique()}
        """)

    with col2:
        st.markdown(f"""
        ### 📅 Rango de Datos
        - Última actualización: {df['Fecha_Actualizacion'].max().strftime('%d/%m/%Y') if pd.notna(df['Fecha_Actualizacion'].max()) else 'N/A'}
        - Primera actualización: {df['Fecha_Actualizacion'].min().strftime('%d/%m/%Y') if pd.notna(df['Fecha_Actualizacion'].min()) else 'N/A'}

        ### 🔧 Tecnologías
        - Streamlit
        - Plotly Express & Graph Objects
        - Pandas
        - Claude API (Anthropic)

        ### 💡 Casos de Uso
        - Análisis de inversión
        - Planificación estratégica
        - Identificación de oportunidades
        - Análisis regional
        - Benchmarking sectorial
        """)

    st.markdown("---")
    st.markdown("**Desarrollado con ❤️ para análisis de datos avanzado**")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #999; font-size: 12px;'>
    🚀 Dashboard Interactivo Pro | Análisis de Proyectos 2026 | Powered by Claude & Streamlit
</div>
""", unsafe_allow_html=True)
