import asyncio
import pandas as pd
import streamlit as st

from scraper import comparar_canasta_async

st.set_page_config(
    page_title="Comparador de Canasta Básica",
    page_icon="🛒",
    layout="centered",
)

st.title("🛒 Comparador Local de Precios")
st.caption("Consulta concurrente en Bodega Aurrera y Soriana mediante `asyncio`")


@st.cache_data(ttl=1800, show_spinner=False)
def obtener_precios_cacheados(productos: tuple[str, ...]):
    """Puente síncrono-asíncrono cacheado por 30 minutos."""
    return asyncio.run(comparar_canasta_async(list(productos)))


# --- 1. Configuración de la lista de compras ---
st.subheader("1. Tu lista de compras del mes")

canasta_default = [
    {"Producto": "Frijol", "Cantidad": 2, "Incluir": True},
    {"Producto": "Huevo", "Cantidad": 2, "Incluir": True},
    {"Producto": "Leche", "Cantidad": 6, "Incluir": True},
    {"Producto": "Azucar", "Cantidad": 1, "Incluir": True},
    {"Producto": "Aceite", "Cantidad": 2, "Incluir": True},
]

df_lista = st.data_editor(
    pd.DataFrame(canasta_default),
    num_rows="dynamic",
    use_container_width=True,
    hide_index=True,
    column_config={
        "Producto": st.column_config.TextColumn("Producto", required=True),
        "Cantidad": st.column_config.NumberColumn("Cantidad", min_value=1, max_value=50, step=1, default=1),
        "Incluir": st.column_config.CheckboxColumn("Comprar", default=True),
    },
)

seleccionados = df_lista[df_lista["Incluir"] & df_lista["Producto"].notna()].copy()

# --- 2. Ejecución y resultados ---
if st.button("🔍 Comparar precios ahora", type="primary", use_container_width=True):
    if seleccionados.empty:
        st.warning("Selecciona al menos un producto de tu lista.")
        st.stop()

    nombres_productos = tuple(seleccionados["Producto"].str.strip().tolist())

    with st.spinner("Consultando tiendas en paralelo..."):
        resultados, tiempo_seg = obtener_precios_cacheados(nombres_productos)

    # Transformar resultados a tabla comparativa
    df_raw = pd.DataFrame([r.__dict__ for r in resultados])
    tabla_precios = df_raw.pivot(index="producto", columns="tienda", values="precio").reset_index()

    # Unir con cantidades del usuario
    comparativa = pd.merge(
        seleccionados[["Producto", "Cantidad"]],
        tabla_precios,
        left_on="Producto",
        right_on="producto",
        how="left",
    ).drop(columns=["producto"])

    comparativa["Subtotal Aurrera"] = comparativa["Bodega Aurrera"] * comparativa["Cantidad"]
    comparativa["Subtotal Soriana"] = comparativa["Soriana"] * comparativa["Cantidad"]
    comparativa["Más barato en"] = comparativa.apply(
        lambda row: "Bodega Aurrera"
        if row["Subtotal Aurrera"] < row["Subtotal Soriana"]
        else ("Soriana" if row["Subtotal Soriana"] < row["Subtotal Aurrera"] else "Empate"),
        axis=1,
    )

    total_aurrera = comparativa["Subtotal Aurrera"].sum()
    total_soriana = comparativa["Subtotal Soriana"].sum()
    diferencia = abs(total_aurrera - total_soriana)

    ganador = "Bodega Aurrera" if total_aurrera < total_soriana else "Soriana"
    if total_aurrera == total_soriana:
        ganador = "Empate"

    # --- 3. Tarjetas de decisión rápida ---
    st.divider()
    st.subheader("2. Veredicto de ahorro")

    col1, col2, col3 = st.columns(3)
    col1.metric("Mejor opción", ganador, f"Ahorras ${diferencia:,.2f} MXN")
    col2.metric("Total Bodega Aurrera", f"${total_aurrera:,.2f}")
    col3.metric("Total Soriana", f"${total_soriana:,.2f}")

    st.success(
        f"Conviene comprar en **{ganador}** (ahorro de **${diferencia:,.2f} MXN**). "
        f"Búsqueda concurrente completada en **{tiempo_seg} s**."
    )

    # --- 4. Tabla detallada ---
    st.subheader("3. Desglose por producto")
    columnas_mostrar = [
        "Producto",
        "Cantidad",
        "Bodega Aurrera",
        "Soriana",
        "Subtotal Aurrera",
        "Subtotal Soriana",
        "Más barato en",
    ]

    st.dataframe(
        comparativa[columnas_mostrar].style.format(
            {
                "Bodega Aurrera": "${:,.2f}",
                "Soriana": "${:,.2f}",
                "Subtotal Aurrera": "${:,.2f}",
                "Subtotal Soriana": "${:,.2f}",
            }
        ).highlight_min(subset=["Subtotal Aurrera", "Subtotal Soriana"], color="#1e4620", axis=1),
        use_container_width=True,
        hide_index=True,
    )

    # Indicador transparente de origen de datos
    fuentes = df_raw["origen"].value_counts().to_dict()
    st.caption(f"Estado de extracción: {fuentes}")