# app.py

import streamlit as st
import pandas as pd
import requests


# Función para obtener los datos de Ecobici
@st.cache_data(ttl=300)
def obtener_datos_ecobici():
    url_info = "https://gbfs.mex.lyftbikes.com/gbfs/en/station_information.json"
    url_status = "https://gbfs.mex.lyftbikes.com/gbfs/en/station_status.json"

    try:
        # Información de las estaciones
        resp_info = requests.get(url_info).json()
        df_info = pd.DataFrame(resp_info['data']['stations'])

        # Estado de las estaciones
        resp_status = requests.get(url_status).json()
        df_status = pd.DataFrame(resp_status['data']['stations'])

        # Unión de ambos DataFrames
        tabla_final = pd.merge(
            df_info[['station_id', 'name', 'lat', 'lon', 'capacity']],
            df_status[['station_id', 'num_bikes_available',
                       'num_docks_available', 'is_renting']],
            on='station_id'
        )

        # Renombrar columnas
        tabla_final.columns = [
            'ID',
            'Nombre',
            'Latitud',
            'Longitud',
            'Capacidad_Total',
            'Bicis_Disponibles',
            'Puertos_Libres',
            '¿Operativa?'
        ]

        # Convertir valores 1 y 0
        tabla_final['¿Operativa?'] = (
            tabla_final['¿Operativa?']
            .map({1: 'SÍ', 0: 'NO'})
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
    layout="wide"
)

st.title("🚲 Dashboard Ecobici CDMX")

st.write(
    "Visualización de las estaciones y disponibilidad de bicicletas en tiempo real."
)

# Cargar datos
df_ecobici = obtener_datos_ecobici()

# Mostrar cantidad de estaciones
st.metric(
    "Número de estaciones",
    len(df_ecobici)
)

# Mostrar las primeras 10 filas
st.subheader("Primeras 10 estaciones")
st.dataframe(df_ecobici.head(10), use_container_width=True)
import plotly.express as px

# ---------------------------------
# MAPA DE ESTACIONES ECObici
# ---------------------------------

st.subheader("📍 Mapa de estaciones Ecobici")

fig = px.scatter_mapbox(
    df_ecobici,
    lat="Latitud",
    lon="Longitud",
    hover_name="Nombre",
    hover_data={
        "Bicis_Disponibles": True,
        "Puertos_Libres": True,
        "Capacidad_Total": True,
        "Latitud": False,
        "Longitud": False
    },
    zoom=11,
    height=700
)

fig.update_layout(
    mapbox_style="open-street-map",
    margin={"r": 0, "t": 0, "l": 0, "b": 0}
)

# Mostrar el mapa en Streamlit
st.plotly_chart(fig, use_container_width=True)
