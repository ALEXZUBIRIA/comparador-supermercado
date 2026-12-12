import asyncio
from functools import reduce
import pandas as pd
import streamlit as st
from scraper import comparar_precios

PRODUCTOS = ("Frijol", "Huevo", "Leche", "Azucar", "Aceite")


# --- FUNCIONES PURAS ---
def calcular_fila(item: tuple[str, int], precios: dict) -> dict:
    prod, cant = item
    aurrera = precios[prod]["Bodega Aurrera"] * cant
    soriana = precios[prod]["Soriana"] * cant
    ganador = "Aurrera" if aurrera < soriana else ("Soriana" if soriana < aurrera else "Igual")
    return {
        "Producto": f"{prod} (x{cant})",
        "Bodega Aurrera": aurrera,
        "Soriana": soriana,
        "Más barato": ganador,
    }


def sumar_totales(filas: tuple[dict, ...]) -> tuple[float, float]:
    return reduce(
        lambda acc, f: (acc[0] + f["Bodega Aurrera"], acc[1] + f["Soriana"]),
        filas,
        (0.0, 0.0),
    )


# --- INTERFAZ STREAMLIT ---
st.set_page_config(page_title="Comparador de Supermercados", page_icon="🛒", layout="centered")
st.title("🛒 Comparador de Precios")

cols = st.columns(2)
cantidades = {
    prod: cols[i % 2].number_input(prod, min_value=0, max_value=30, value=1, step=1)
    for i, prod in enumerate(PRODUCTOS)
}

if st.button("Comparar precios", type="primary", use_container_width=True):
    seleccion = tuple(filter(lambda x: x[1] > 0, cantidades.items()))

    if not seleccion:
        st.warning("Agrega al menos 1 producto.")
        st.stop()

    productos_activos = tuple(map(lambda x: x[0], seleccion))

    with st.spinner("Consultando tiendas..."):
        precios, segundos = asyncio.run(comparar_precios(productos_activos))

    filas = tuple(map(lambda item: calcular_fila(item, precios), seleccion))
    total_aurrera, total_soriana = sumar_totales(filas)

    ahorro = abs(total_aurrera - total_soriana)
    ganador = "Bodega Aurrera" if total_aurrera < total_soriana else ("Soriana" if total_soriana < total_aurrera else "Empate")

    st.success(f"Mejor opción: **{ganador}** — ahorras **${ahorro:.2f}** (en {segundos} s)")

    c1, c2 = st.columns(2)
    c1.metric("Total Bodega Aurrera", f"${total_aurrera:.2f}")
    c2.metric("Total Soriana", f"${total_soriana:.2f}")

    tabla = pd.DataFrame(filas).style.format({"Bodega Aurrera": "${:.2f}", "Soriana": "${:.2f}"})
    st.dataframe(tabla, use_container_width=True, hide_index=True)