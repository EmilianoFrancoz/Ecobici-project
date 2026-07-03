# app.py

import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime


@st.cache_data(ttl=300)
def obtener_datos_ecobici():
    url_info = "https://gbfs.mex.lyftbikes.com/gbfs/en/station_information.json"
    url_status = "https://gbfs.mex.lyftbikes.com/gbfs/en/station_status.json"

    try:
        resp_info = requests.get(url_info).json()
        df_info = pd.DataFrame(resp_info["data"]["stations"])

        resp_status = requests.get(url_status).json()
        df_status = pd.DataFrame(resp_status["data"]["stations"])

        tabla_final = pd.merge(
            df_info[["station_id", "name", "lat", "lon", "capacity"]],
            df_status[
                [
                    "station_id",
                    "num_bikes_available",
                    "num_docks_available",
                    "is_renting",
                ]
            ],
            on="station_id",
        )

        tabla_final.columns = [
            "ID",
            "Nombre",
            "Latitud",
            "Longitud",
            "Capacidad_Total",
            "Bicis_Disponibles",
            "Puertos_Libres",
            "¿Operativa?",
        ]

        tabla_final["¿Operativa?"] = tabla_final["¿Operativa?"].map(
            {1: "SÍ", 0: "NO"}
        )

        return tabla_final

    except Exception as e:
        return pd.DataFrame({"Error": [str(e)]})


# -------------------------------
# CONFIGURACIÓN
# -------------------------------

st.set_page_config(
    page_title="Dashboard Ecobici CDMX",
    page_icon="🚲",
    layout="wide",
)

st.title("🚲 Dashboard Ecobici CDMX")

st.write(
    "Visualización de estaciones, disponibilidad de bicicletas y puertos libres en tiempo real."
)


# -------------------------------
# CARGAR DATOS
# -------------------------------

df_ecobici = obtener_datos_ecobici()

df_ecobici["Porcentaje_Bicis"] = (
    df_ecobici["Bicis_Disponibles"] / df_ecobici["Capacidad_Total"] * 100
).round(1)

ultima_actualizacion = datetime.now().strftime("%H:%M:%S")


# -------------------------------
# SIDEBAR / WIDGETS
# -------------------------------

st.sidebar.title("⚙️ Filtros del dashboard")

st.sidebar.info(f"⏰ Última actualización: {ultima_actualizacion}")

if st.sidebar.button("🔄 Actualizar datos"):
    st.cache_data.clear()
    st.rerun()

with st.sidebar.expander("Filtros principales", expanded=True):
    solo_con_bicis = st.toggle(
        "Mostrar solo estaciones con bicicletas",
        value=False,
    )

    solo_estaciones_criticas = st.toggle(
        "🚨 Mostrar estaciones críticas",
        value=False,
    )

    mostrar_sin_puertos = st.checkbox(
        "Mostrar estaciones sin puertos libres",
        value=False,
    )

    porcentaje_minimo = st.slider(
        "Porcentaje mínimo de bicicletas disponibles",
        min_value=0,
        max_value=100,
        value=0,
        step=5,
    )

    capacidad_minima = st.slider(
        "Capacidad mínima de la estación",
        min_value=0,
        max_value=int(df_ecobici["Capacidad_Total"].max()),
        value=0,
        step=1,
    )

    busqueda = st.text_input(
        "Buscar estación por nombre",
        "",
    )

    busqueda_id = st.text_input(
        "Buscar estación por ID",
        "",
    )

with st.sidebar.expander("Estación específica", expanded=False):
    estacion_seleccionada = st.selectbox(
        "Selecciona una estación",
        ["Todas"] + sorted(df_ecobici["Nombre"].unique().tolist()),
    )

with st.sidebar.expander("Favoritas", expanded=False):
    estaciones_favoritas = st.multiselect(
        "Selecciona estaciones favoritas",
        sorted(df_ecobici["Nombre"].unique().tolist()),
    )

with st.sidebar.expander("Visualización", expanded=True):
    variable_color = st.selectbox(
        "Color del mapa según",
        [
            "Porcentaje_Bicis",
            "Bicis_Disponibles",
            "Puertos_Libres",
            "Capacidad_Total",
        ],
    )

    paleta_colores = st.radio(
        "Paleta del mapa",
        ["Viridis", "Plasma", "Inferno", "Cividis"],
        index=0,
    )

    estilo_mapa = st.selectbox(
        "Estilo del mapa",
        [
            "open-street-map",
            "carto-positron",
            "carto-darkmatter",
        ],
    )

    tamaño_marcador = st.slider(
        "Tamaño de los marcadores",
        min_value=5,
        max_value=25,
        value=12,
        step=1,
    )

    mostrar_tabla = st.checkbox(
        "Mostrar tabla",
        value=True,
    )

    mostrar_grafica = st.checkbox(
        "Mostrar gráfica adicional",
        value=True,
    )

with st.sidebar.expander("Tabla", expanded=True):
    ordenar_por = st.selectbox(
        "Ordenar tabla por",
        [
            "Bicis_Disponibles",
            "Porcentaje_Bicis",
            "Puertos_Libres",
            "Capacidad_Total",
            "Nombre",
        ],
    )

    orden_tabla = st.radio(
        "Orden",
        ["Descendente", "Ascendente"],
        horizontal=True,
    )

    top_n = st.slider(
        "Número de estaciones en la tabla",
        min_value=10,
        max_value=len(df_ecobici),
        value=50,
        step=10,
    )

    columnas_disponibles = [
        "ID",
        "Nombre",
        "Capacidad_Total",
        "Bicis_Disponibles",
        "Puertos_Libres",
        "Porcentaje_Bicis",
        "¿Operativa?",
    ]

    columnas_seleccionadas = st.multiselect(
        "Columnas a mostrar",
        columnas_disponibles,
        default=[
            "Nombre",
            "Bicis_Disponibles",
            "Puertos_Libres",
            "Capacidad_Total",
            "Porcentaje_Bicis",
            "¿Operativa?",
        ],
    )


# -------------------------------
# APLICAR FILTROS
# -------------------------------

df_mapa = df_ecobici.copy()

if solo_con_bicis:
    df_mapa = df_mapa[df_mapa["Bicis_Disponibles"] > 0]

if solo_estaciones_criticas:
    df_mapa = df_mapa[df_mapa["Porcentaje_Bicis"] <= 10]

if mostrar_sin_puertos:
    df_mapa = df_mapa[df_mapa["Puertos_Libres"] == 0]

df_mapa = df_mapa[df_mapa["Porcentaje_Bicis"] >= porcentaje_minimo]

df_mapa = df_mapa[df_mapa["Capacidad_Total"] >= capacidad_minima]

if busqueda:
    df_mapa = df_mapa[
        df_mapa["Nombre"].str.contains(busqueda, case=False, na=False)
    ]

if busqueda_id:
    df_mapa = df_mapa[
        df_mapa["ID"].astype(str).str.contains(busqueda_id, case=False, na=False)
    ]

if estacion_seleccionada != "Todas":
    df_mapa = df_mapa[df_mapa["Nombre"] == estacion_seleccionada]

if estaciones_favoritas:
    df_mapa = df_mapa[df_mapa["Nombre"].isin(estaciones_favoritas)]

ascendente = True if orden_tabla == "Ascendente" else False

df_mapa = df_mapa.sort_values(by=ordenar_por, ascending=ascendente)


# -------------------------------
# MÉTRICAS
# -------------------------------

col1, col2, col3, col4 = st.columns(4)

col1.metric("Estaciones visualizadas", len(df_mapa))
col2.metric("Bicis disponibles", int(df_mapa["Bicis_Disponibles"].sum()))
col3.metric("Puertos libres", int(df_mapa["Puertos_Libres"].sum()))

if len(df_mapa) > 0:
    col4.metric("Promedio disponibilidad", f"{df_mapa['Porcentaje_Bicis'].mean():.1f}%")
else:
    col4.metric("Promedio disponibilidad", "0%")


# -------------------------------
# RESUMEN RÁPIDO
# -------------------------------

with st.expander("📊 Resumen rápido", expanded=True):
    estaciones_vacias = len(df_mapa[df_mapa["Bicis_Disponibles"] == 0])
    estaciones_llenas = len(df_mapa[df_mapa["Puertos_Libres"] == 0])
    estaciones_operativas = len(df_mapa[df_mapa["¿Operativa?"] == "SÍ"])

    st.write(
        f"""
        Actualmente se están visualizando **{len(df_mapa)} estaciones**.

        - 🚲 Bicicletas disponibles: **{int(df_mapa["Bicis_Disponibles"].sum())}**
        - 🅿️ Puertos libres: **{int(df_mapa["Puertos_Libres"].sum())}**
        - 🟢 Estaciones operativas: **{estaciones_operativas}**
        - ⚠️ Estaciones sin bicicletas: **{estaciones_vacias}**
        - 🔴 Estaciones sin puertos libres: **{estaciones_llenas}**
        """
    )


# -------------------------------
# INFORMACIÓN DE ESTACIÓN SELECCIONADA
# -------------------------------

if estacion_seleccionada != "Todas":
    st.subheader("📍 Información de la estación seleccionada")

    estacion = df_ecobici[df_ecobici["Nombre"] == estacion_seleccionada].iloc[0]

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Bicis", int(estacion["Bicis_Disponibles"]))
    c2.metric("Puertos libres", int(estacion["Puertos_Libres"]))
    c3.metric("Capacidad", int(estacion["Capacidad_Total"]))
    c4.metric("Disponibilidad", f"{estacion['Porcentaje_Bicis']:.1f}%")
    c5.metric("Operativa", estacion["¿Operativa?"])


# -------------------------------
# TABLA
# -------------------------------

if mostrar_tabla:
    st.subheader("📋 Tabla de estaciones")

    st.dataframe(
        df_mapa[columnas_seleccionadas].head(top_n),
        use_container_width=True,
    )


# -------------------------------
# BOTÓN DE DESCARGA
# -------------------------------

csv = df_mapa.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Descargar datos filtrados en CSV",
    data=csv,
    file_name="ecobici_datos_filtrados.csv",
    mime="text/csv",
)


# -------------------------------
# GRÁFICA ADICIONAL
# -------------------------------

if mostrar_grafica and len(df_mapa) > 0:
    st.subheader("📊 Top estaciones por disponibilidad")

    df_top = df_mapa.sort_values(
        by="Porcentaje_Bicis",
        ascending=False,
    ).head(10)

    fig_bar = px.bar(
        df_top,
        x="Porcentaje_Bicis",
        y="Nombre",
        orientation="h",
        text="Porcentaje_Bicis",
        title="Top 10 estaciones con mayor porcentaje de bicicletas",
    )

    fig_bar.update_layout(
        yaxis={"categoryorder": "total ascending"},
        xaxis_title="% Bicis disponibles",
        yaxis_title="Estación",
    )

    st.plotly_chart(fig_bar, use_container_width=True)


# -------------------------------
# MAPA
# -------------------------------

st.subheader("📍 Mapa de estaciones Ecobici")

if len(df_mapa) > 0:
    fig = px.scatter_mapbox(
        df_mapa,
        lat="Latitud",
        lon="Longitud",
        hover_name="Nombre",
        color=variable_color,
        color_continuous_scale=paleta_colores,
        range_color=(0, 100) if variable_color == "Porcentaje_Bicis" else None,
        size=[tamaño_marcador] * len(df_mapa),
        size_max=tamaño_marcador,
        hover_data={
            "Porcentaje_Bicis": ":.1f",
            "Bicis_Disponibles": True,
            "Puertos_Libres": True,
            "Capacidad_Total": True,
            "Latitud": False,
            "Longitud": False,
        },
        zoom=11,
        height=700,
    )

    fig.update_layout(
        mapbox_style=estilo_mapa,
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
    )

    if variable_color == "Porcentaje_Bicis":
        fig.update_coloraxes(
            colorbar_title="% Bicis",
            colorbar_tickvals=[0, 20, 40, 60, 80, 100],
            colorbar_ticktext=[
                "0%",
                "20%",
                "40%",
                "60%",
                "80%",
                "100%",
            ],
        )
    else:
        fig.update_coloraxes(
            colorbar_title=variable_color,
        )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.warning("No hay estaciones que cumplan con los filtros seleccionados.")


# -------------------------------
# SIMBOLOGÍA DE COLORES
# -------------------------------

st.markdown("### 🎨 Interpretación de los colores")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown("🟣 **0–20%**")
    st.caption("Muy baja disponibilidad")

with col2:
    st.markdown("🔵 **20–40%**")
    st.caption("Baja disponibilidad")

with col3:
    st.markdown("🟢 **40–60%**")
    st.caption("Disponibilidad media")

with col4:
    st.markdown("🟡 **60–80%**")
    st.caption("Buena disponibilidad")

with col5:
    st.markdown("🟨 **80–100%**")
    st.caption("Alta disponibilidad")


# -------------------------------
# INFORMACIÓN DE LA API
# -------------------------------

with st.expander("ℹ️ Información de la fuente de datos"):
    st.write(
        """
        Los datos provienen del sistema GBFS de Ecobici CDMX.

        - `station_information.json`: contiene la información general de las estaciones.
        - `station_status.json`: contiene la disponibilidad actual de bicicletas y puertos.
        - Los datos se almacenan en caché durante 5 minutos usando `st.cache_data(ttl=300)`.
        """
    )
