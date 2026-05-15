import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Configuración de la página
st.set_page_config(page_title="Dashboard SuperTienda", layout="wide")
st.title("Dashboard de Actividad - SuperTienda")

# 1. CARGA DE DATOS
try:
    df = pd.read_excel("BD_Supertienda.xlsx", sheet_name="Compras")
except FileNotFoundError:
    uploaded_file = st.file_uploader("'BD_Supertienda.xlsx'", type=["xlsx"])
    if uploaded_file:
        df = pd.read_excel(uploaded_file, sheet_name="Compras")
    else:
        st.stop()

# 2. ACTIVIDADES PREVIAS
# a) Cambiar formatos de fecha a aaaa-mm-dd
df['Fecha del pedido'] = pd.to_datetime(df['Fecha del pedido']).dt.strftime('%Y-%m-%d')
df['Fecha de envío'] = pd.to_datetime(df['Fecha de envío']).dt.strftime('%Y-%m-%d')

# b) Calcular tiempo transcurrido entre el envío y el pedido en días
fecha_ped = pd.to_datetime(df['Fecha del pedido'])
fecha_env = pd.to_datetime(df['Fecha de envío'])
df['Dias Calculados'] = (fecha_env - fecha_ped).dt.days

# c) Crear columna para calcular el valor unitario
df['Valor Unitario'] = df['Ventas'] / df['Cantidad']

st.subheader("✅ Actividades Previas Completadas")
st.markdown("""
- 📅 Formatos de fecha actualizados a `YYYY-MM-DD`.
- ⏱️ Tiempo transcurrido calculado en la columna `Dias Calculados`.
- 💰 Valor unitario calculado en la columna `Valor Unitario`.
""")

with st.expander("👀 Ver Muestra de Datos Procesados"):
    st.dataframe(df[['Id. de la fila', 'Fecha del pedido', 'Fecha de envío', 'Dias Calculados', 'Ventas', 'Cantidad', 'Valor Unitario']].head(10))

# 3. CONFIGURACIÓN DE DIMENSIONES Y FUNCIONES AUXILIARES
group_cols = ['Método de envío', 'Segmento', 'Ciudad', 'Provincia/Estado/Departamento', 'País/Región', 'Región']

def plot_count(df, col, title, top_n=20):
    """Gráfico de barras para conteo de filas + ventas totales."""
    agg = df.groupby(col).agg(
        Total=(col, 'count'),
        Ventas_Total=('Ventas', 'sum')
    ).reset_index()
    agg = agg.sort_values(by='Total', ascending=False).head(top_n)
    fig = px.bar(agg, x=col, y='Total', title=title, color='Total', color_continuous_scale='Blues')
    fig.update_layout(xaxis_title=col, yaxis_title='Cantidad de Registros')
    return fig, agg

def plot_nunique(df, col, val_col, title, top_n=20):
    """Gráfico de barras para conteo de valores únicos + ventas totales."""
    agg = df.groupby(col).agg(
        Total_Unicos=(val_col, 'nunique'),
        Ventas_Total=('Ventas', 'sum')
    ).reset_index()
    agg = agg.rename(columns={'Total_Unicos': 'Total Únicos'})
    agg = agg.sort_values(by='Total Únicos', ascending=False).head(top_n)
    fig = px.bar(agg, x=col, y='Total Únicos', title=title, color='Total Únicos', color_continuous_scale='Greens')
    fig.update_layout(xaxis_title=col, yaxis_title='Cantidad Única')
    return fig, agg

def show_table(agg, col):
    """Muestra tabla resumen con formato de moneda en Ventas_Total."""
    display = agg.copy()
    display['Ventas_Total'] = display['Ventas_Total'].apply(lambda x: f"${x:,.2f}")
    display = display.rename(columns={'Ventas_Total': 'Ventas Totales ($)'})
    with st.expander(f"📋 Ver tabla: {col}"):
        st.dataframe(display, use_container_width=True, hide_index=True)

# 4. DASHBOARD CON PESTAÑAS
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📦 Ventas", "🔄 Devoluciones", "🏷️ Categorías", "📱 Productos", "🗺️ Mapas"])

with tab1:
    st.header("📦 Cantidad de Ventas por Dimensión")
    for col in group_cols:
        fig, agg = plot_count(df, col, f"Ventas creadas por {col}")
        st.plotly_chart(fig, use_container_width=True)
        show_table(agg, col)

with tab2:
    st.header("🔄 Cantidad de Devoluciones por Dimensión")
    df_dev = df[df['Devuelto Si/NO'].astype(str).str.strip().str.lower() == 'sí']

    if not df_dev.empty:
        for col in group_cols:
            fig, agg = plot_count(df_dev, col, f"Devoluciones creadas por {col}")
            st.plotly_chart(fig, use_container_width=True)
            show_table(agg, col)
    else:
        st.info("ℹ️ No se encontraron registros marcados como devueltos en este conjunto de datos.")

with tab3:
    st.header("🏷️ Cantidad de Categorías Únicas por Dimensión")
    for col in group_cols:
        fig, agg = plot_nunique(df, col, 'Categoría', f"Categorías únicas por {col}")
        st.plotly_chart(fig, use_container_width=True)
        show_table(agg, col)

with tab4:
    st.header("📱 Cantidad de Productos Únicos por Dimensión")
    for col in group_cols:
        fig, agg = plot_nunique(df, col, 'Nombre del producto', f"Productos únicos por {col}")
        st.plotly_chart(fig, use_container_width=True)
        show_table(agg, col)

# ─────────────────────────────────────────────
# PESTAÑA 5: MAPAS
# ─────────────────────────────────────────────
with tab5:
    st.header("🗺️ Análisis Geográfico")

    # Selector de métrica
    metrica = st.selectbox(
        "Selecciona la métrica a visualizar:",
        ["Ventas (suma)", "Cantidad de pedidos", "Ganancia (suma)", "Devoluciones"],
        key="metrica_mapa"
    )

    def get_metrica_df(df_base, nivel, metrica):
        """Agrega el dataframe según la métrica y nivel geográfico elegidos."""
        if metrica == "Ventas (suma)":
            agg = df_base.groupby(nivel)['Ventas'].sum().reset_index(name='Valor')
            label = "Ventas ($)"
        elif metrica == "Cantidad de pedidos":
            agg = df_base.groupby(nivel).size().reset_index(name='Valor')
            label = "Pedidos"
        elif metrica == "Ganancia (suma)":
            if 'Ganancia' in df_base.columns:
                agg = df_base.groupby(nivel)['Ganancia'].sum().reset_index(name='Valor')
            else:
                agg = df_base.groupby(nivel)['Ventas'].sum().reset_index(name='Valor')
            label = "Ganancia ($)"
        else:  # Devoluciones
            df_dev2 = df_base[df_base['Devuelto Si/NO'].astype(str).str.strip().str.lower() == 'sí']
            agg = df_dev2.groupby(nivel).size().reset_index(name='Valor')
            label = "Devoluciones"
        return agg, label

    # ── 1. MAPA DE CALOR POR PAÍS (Choropleth mundial) ──────────────────────
    st.subheader("🌍 Mapa de Calor por País")
    df_pais, label_pais = get_metrica_df(df, 'País/Región', metrica)

    fig_choropleth = px.choropleth(
        df_pais,
        locations='País/Región',
        locationmode='country names',
        color='Valor',
        hover_name='País/Región',
        color_continuous_scale='YlOrRd',
        title=f"{label_pais} por País",
        labels={'Valor': label_pais}
    )
    fig_choropleth.update_layout(
        geo=dict(showframe=False, showcoastlines=True, projection_type='natural earth'),
        margin=dict(l=0, r=0, t=40, b=0),
        height=500
    )
    st.plotly_chart(fig_choropleth, use_container_width=True)

    # ── 2. MAPA DE CALOR POR REGIÓN ──────────────────────────────────────────
    st.subheader("🗾 Distribución por Región")
    df_region, label_region = get_metrica_df(df, 'Región', metrica)
    df_region_sorted = df_region.sort_values('Valor', ascending=False)

    fig_region = px.bar(
        df_region_sorted,
        x='Región',
        y='Valor',
        color='Valor',
        color_continuous_scale='Viridis',
        title=f"{label_region} por Región",
        labels={'Valor': label_region},
        text_auto='.2s'
    )
    fig_region.update_traces(textposition='outside')
    fig_region.update_layout(xaxis_title="Región", yaxis_title=label_region)
    st.plotly_chart(fig_region, use_container_width=True)

    # ── 3. MAPA DE BURBUJAS POR CIUDAD ───────────────────────────────────────
    st.subheader("🏙️ Mapa de Burbujas por Ciudad")

    # Coordenadas aproximadas por ciudad usando geocoding de Plotly (nombres en español/inglés)
    # Usamos scatter_geo con nombres de ciudad — Plotly intentará ubicarlas
    df_ciudad, label_ciudad = get_metrica_df(df, 'Ciudad', metrica)

    # Agregar país para mejor geocodificación
    df_ciudad_pais = df.groupby(['Ciudad', 'País/Región']).agg(
        Ventas=('Ventas', 'sum'),
        Pedidos=('Ventas', 'count')
    ).reset_index()

    if metrica == "Ventas (suma)":
        df_ciudad_pais['Valor'] = df_ciudad_pais['Ventas']
    elif metrica == "Cantidad de pedidos":
        df_ciudad_pais['Valor'] = df_ciudad_pais['Pedidos']
    elif metrica == "Ganancia (suma)":
        if 'Ganancia' in df.columns:
            df_ciudad_pais2 = df.groupby(['Ciudad', 'País/Región'])['Ganancia'].sum().reset_index(name='Valor')
            df_ciudad_pais = df_ciudad_pais.merge(df_ciudad_pais2, on=['Ciudad', 'País/Región'])
        else:
            df_ciudad_pais['Valor'] = df_ciudad_pais['Ventas']
    else:
        df_dev3 = df[df['Devuelto Si/NO'].astype(str).str.strip().str.lower() == 'sí']
        df_ciudad_pais2 = df_dev3.groupby(['Ciudad', 'País/Región']).size().reset_index(name='Valor')
        df_ciudad_pais = df_ciudad_pais.merge(df_ciudad_pais2, on=['Ciudad', 'País/Región'], how='left').fillna(0)

    top_n_ciudades = st.slider("Top N ciudades a mostrar:", min_value=10, max_value=100, value=30, step=5)
    df_ciudad_top = df_ciudad_pais.nlargest(top_n_ciudades, 'Valor')

    fig_bubble = px.scatter_geo(
        df_ciudad_top,
        locations='País/Región',
        locationmode='country names',
        size='Valor',
        color='Valor',
        hover_name='Ciudad',
        hover_data={'País/Región': True, 'Valor': ':,.0f'},
        color_continuous_scale='Blues',
        size_max=50,
        title=f"Top {top_n_ciudades} ciudades — {label_ciudad}",
        labels={'Valor': label_ciudad}
    )
    fig_bubble.update_layout(
        geo=dict(showframe=False, showcoastlines=True, projection_type='natural earth'),
        margin=dict(l=0, r=0, t=40, b=0),
        height=500
    )
    st.plotly_chart(fig_bubble, use_container_width=True)

    # ── 4. TREEMAP GEOGRÁFICO ─────────────────────────────────────────────────
    st.subheader("🌐 Treemap Geográfico (Región → País → Ciudad)")

    if metrica == "Ventas (suma)":
        df_tree = df.groupby(['Región', 'País/Región', 'Ciudad'])['Ventas'].sum().reset_index(name='Valor')
    elif metrica == "Cantidad de pedidos":
        df_tree = df.groupby(['Región', 'País/Región', 'Ciudad']).size().reset_index(name='Valor')
    elif metrica == "Ganancia (suma)":
        col_g = 'Ganancia' if 'Ganancia' in df.columns else 'Ventas'
        df_tree = df.groupby(['Región', 'País/Región', 'Ciudad'])[col_g].sum().reset_index(name='Valor')
    else:
        df_dev4 = df[df['Devuelto Si/NO'].astype(str).str.strip().str.lower() == 'sí']
        df_tree = df_dev4.groupby(['Región', 'País/Región', 'Ciudad']).size().reset_index(name='Valor')

    fig_tree = px.treemap(
        df_tree,
        path=[px.Constant("Mundo"), 'Región', 'País/Región', 'Ciudad'],
        values='Valor',
        color='Valor',
        color_continuous_scale='RdYlGn',
        title=f"Treemap Geográfico — {label_pais}",
        labels={'Valor': label_pais}
    )
    fig_tree.update_traces(textinfo="label+value+percent parent")
    fig_tree.update_layout(margin=dict(l=0, r=0, t=40, b=0), height=600)
    st.plotly_chart(fig_tree, use_container_width=True)

    # ── 5. HEATMAP DE VENTAS POR REGIÓN Y CATEGORÍA ───────────────────────────
    st.subheader("🔥 Mapa de Calor: Región × Categoría")

    if 'Categoría' in df.columns:
        if metrica == "Ventas (suma)":
            pivot = df.pivot_table(index='Región', columns='Categoría', values='Ventas', aggfunc='sum', fill_value=0)
        elif metrica == "Cantidad de pedidos":
            pivot = df.pivot_table(index='Región', columns='Categoría', values='Ventas', aggfunc='count', fill_value=0)
        elif metrica == "Ganancia (suma)":
            col_g = 'Ganancia' if 'Ganancia' in df.columns else 'Ventas'
            pivot = df.pivot_table(index='Región', columns='Categoría', values=col_g, aggfunc='sum', fill_value=0)
        else:
            df_dev5 = df[df['Devuelto Si/NO'].astype(str).str.strip().str.lower() == 'sí']
            pivot = df_dev5.pivot_table(index='Región', columns='Categoría', values='Ventas', aggfunc='count', fill_value=0)

        fig_heatmap = go.Figure(data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            colorscale='YlOrRd',
            text=pivot.values,
            texttemplate="%{text:,.0f}",
            hoverongaps=False
        ))
        fig_heatmap.update_layout(
            title=f"Mapa de Calor — {label_pais} por Región y Categoría",
            xaxis_title="Categoría",
            yaxis_title="Región",
            height=400,
            margin=dict(l=0, r=0, t=40, b=0)
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)
    else:
        st.info("ℹ️ No se encontró la columna 'Categoría' para el mapa de calor.")