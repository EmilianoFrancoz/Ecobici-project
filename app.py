# app.py

import streamlit as st
import pandas as pd
import requests
import plotly.express as px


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


st.set_page_config(
    page_title="Dashboard Ecobici CDMX",
    page_icon="🚲",
    layout="wide",
)

st.title("🚲 Dashboard Ecobici CDMX")

st.write(
    "Visualización de estaciones, disponibilidad de bicicletas y puertos libres en tiempo real."
)

df_ecobici = obtener_datos_ecobici()

df_ecobici["Porcentaje_Bicis"] = (
    df_ecobici["Bicis_Disponibles"] / df_ecobici["Capacidad_Total"] * 100
).round(1)


# -------------------------------
# SIDEBAR / WIDGETS
# -------------------------------

st.sidebar.title("⚙️ Filtros del dashboard")

if st.sidebar.button("🔄 Actualizar datos"):
    st.cache_data.clear()
    st.rerun()

with st.sidebar.expander("Filtros principales", expanded=True):
    solo_con_bicis = st.toggle(
        "Mostrar solo estaciones con bicicletas",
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

with st.sidebar.expander("Visualización", expanded=True):
    paleta_colores = st.radio(
        "Paleta del mapa",
        ["Viridis", "Plasma", "Inferno", "Cividis"],
        index=0,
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

if mostrar_sin_puertos:
    df_mapa = df_mapa[df_mapa["Puertos_Libres"] == 0]

df_mapa = df_mapa[df_mapa["Porcentaje_Bicis"] >= porcentaje_minimo]
df_mapa = df_mapa[df_mapa["Capacidad_Total"] >= capacidad_minima]

if busqueda:
    df_mapa = df_mapa[
        df_mapa["Nombre"].str.contains(busqueda, case=False, na=False)
    ]

df_mapa = df_mapa.sort_values(by=ordenar_por, ascending=False)


# -------------------------------
# MÉTRICAS
# -------------------------------

col1, col2, col3, col4 = st.columns(4)

col1.metric("Estaciones visualizadas", len(df_mapa))
col2.metric("Bicis disponibles", int(df_mapa["Bicis_Disponibles"].sum()))
col3.metric("Puertos libres", int(df_mapa["Puertos_Libres"].sum()))
col4.metric("Promedio disponibilidad", f"{df_mapa['Porcentaje_Bicis'].mean():.1f}%")


# -------------------------------
# TABLA
# -------------------------------

if mostrar_tabla:
    st.subheader("📋 Tabla de estaciones")

    st.dataframe(
        df_mapa[columnas_seleccionadas],
        use_container_width=True,
    )


# -------------------------------
# MAPA
# -------------------------------

st.subheader("📍 Mapa de estaciones Ecobici")

fig = px.scatter_mapbox(
    df_mapa,
    lat="Latitud",
    lon="Longitud",
    hover_name="Nombre",
    color="Porcentaje_Bicis",
    color_continuous_scale=paleta_colores,
    range_color=(0, 100),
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
    mapbox_style="open-street-map",
    margin={"r": 0, "t": 0, "l": 0, "b": 0},
)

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

st.plotly_chart(fig, use_container_width=True)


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
