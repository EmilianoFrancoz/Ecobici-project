# app.py

import streamlit as st
import pandas as pd
import requests
import plotly.express as px


# Función para obtener los datos de Ecobici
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
# INTERFAZ STREAMLIT
# -------------------------------

st.set_page_config(
    page_title="Dashboard Ecobici CDMX",
    page_icon="🚲",
    layout="wide",
)

st.title("🚲 Dashboard Ecobici CDMX")

st.write(
    "Visualización de las estaciones y disponibilidad de bicicletas en tiempo real."
)

df_ecobici = obtener_datos_ecobici()

# Checkbox para filtrar estaciones
mostrar_solo_con_bicis = st.checkbox(
    "Mostrar solo estaciones con bicicletas disponibles",
    value=False,
)

if mostrar_solo_con_bicis:
    df_mapa = df_ecobici[df_ecobici["Bicis_Disponibles"] > 0]
else:
    df_mapa = df_ecobici

st.metric(
    "Estaciones visualizadas",
    len(df_mapa),
)

st.subheader("Primeras 10 estaciones")
st.dataframe(df_mapa.head(10), use_container_width=True)

# ---------------------------------
# MAPA DE ESTACIONES ECOBICI
# ---------------------------------

st.subheader("📍 Mapa de estaciones Ecobici")

fig = px.scatter_mapbox(
    df_mapa,
    lat="Latitud",
    lon="Longitud",
    hover_name="Nombre",
    hover_data={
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

st.plotly_chart(fig, use_container_width=True)
