import asyncio
import pandas as pd
import streamlit as st
from scraper import comparar_precios

st.set_page_config(page_title="Comparador de Supermercados", page_icon="🛒", layout="centered")

st.title("🛒 Comparador de Precios")
st.write("Selecciona las cantidades de tu despensa para ver dónde gastas menos.")

PRODUCTOS = ["Frijol", "Huevo", "Leche", "Azucar", "Aceite"]

# 1. Selector simple de cantidades
cantidades = {}
cols = st.columns(2)
for i, prod in enumerate(PRODUCTOS):
    with cols[i % 2]:
        cantidades[prod] = st.number_input(prod, min_value=0, max_value=30, value=1, step=1)

# 2. Consulta concurrente y cálculo
if st.button("Comparar precios", type="primary", use_container_width=True):
    lista = [p for p, cant in cantidades.items() if cant > 0]

    if not lista:
        st.warning("Agrega al menos 1 producto.")
        st.stop()

    with st.spinner("Consultando tiendas..."):
        precios, segundos = asyncio.run(comparar_precios(lista))

    filas = []
    total_aurrera = 0.0
    total_soriana = 0.0

    for prod in lista:
        cant = cantidades[prod]
        sub_aurrera = precios[prod]["Bodega Aurrera"] * cant
        sub_soriana = precios[prod]["Soriana"] * cant
        total_aurrera += sub_aurrera
        total_soriana += sub_soriana

        mas_barato = "Aurrera" if sub_aurrera < sub_soriana else ("Soriana" if sub_soriana < sub_aurrera else "Igual")
        filas.append({
            "Producto": f"{prod} (x{cant})",
            "Bodega Aurrera": f"${sub_aurrera:.2f}",
            "Soriana": f"${sub_soriana:.2f}",
            "Más barato": mas_barato,
        })

    # 3. Resultados
    ahorro = abs(total_aurrera - total_soriana)
    ganador = "Bodega Aurrera" if total_aurrera < total_soriana else ("Soriana" if total_soriana < total_aurrera else "Empate")

    st.success(f"Mejor opción: **{ganador}** — ahorras **${ahorro:.2f}** (en {segundos} s)")

    c1, c2 = st.columns(2)
    c1.metric("Total Bodega Aurrera", f"${total_aurrera:.2f}")
    c2.metric("Total Soriana", f"${total_soriana:.2f}")

    st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)