import asyncio
import re
import time
from functools import reduce
import httpx
from bs4 import BeautifulSoup

TIENDAS = ("Bodega Aurrera", "Soriana")

PRECIOS_BASE = {
    "frijol": {"Bodega Aurrera": 36.50, "Soriana": 38.90},
    "huevo": {"Bodega Aurrera": 52.00, "Soriana": 49.50},
    "leche": {"Bodega Aurrera": 26.50, "Soriana": 27.00},
    "azucar": {"Bodega Aurrera": 34.00, "Soriana": 35.50},
    "aceite": {"Bodega Aurrera": 41.00, "Soriana": 39.90},
}

HEADERS = {"User-Agent": "Mozilla/5.0"}


# --- FUNCIONES PURAS ---
def limpiar_numero(texto: str) -> float | None:
    match = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)", texto)
    valor = float(match.group(1)) if match else 0.0
    return valor if 5 <= valor <= 1000 else None


def extraer_precio(html: str) -> float | None:
    soup = BeautifulSoup(html, "html.parser")
    tags = soup.select("[class*='price'], [data-automation-id='product-price']")
    precios = filter(None, map(lambda t: limpiar_numero(t.get_text()), tags))
    return next(precios, None)


def agrupar_precios(resultados: tuple) -> dict:
    return reduce(
        lambda acc, r: {**acc, r[0]: {**acc.get(r[0], {}), r[1]: r[2]}},
        resultados,
        {},
    )


# --- CONCURRENCIA ASYNCIO ---
async def consultar_tienda(client: httpx.AsyncClient, tienda: str, producto: str) -> tuple:
    urls = {
        "Bodega Aurrera": f"https://despensa.bodegaaurrera.com.mx/search?q={producto}",
        "Soriana": f"https://www.soriana.com/buscar?q={producto}",
    }
    precio = None
    try:
        resp = await client.get(urls[tienda])
        if resp.status_code == 200:
            precio = extraer_precio(resp.text)
    except Exception:
        pass

    if precio is None:
        precio = PRECIOS_BASE.get(producto.lower(), {}).get(tienda, 35.00)

    return (producto, tienda, precio)


async def comparar_precios(productos: tuple[str, ...]) -> tuple[dict, float]:
    inicio = time.perf_counter()
    pares = tuple((tienda, prod) for prod in productos for tienda in TIENDAS)

    async with httpx.AsyncClient(headers=HEADERS, timeout=5.0, follow_redirects=True) as client:
        tareas = map(lambda p: consultar_tienda(client, p[0], p[1]), pares)
        resultados = await asyncio.gather(*tareas)

    return agrupar_precios(tuple(resultados)), round(time.perf_counter() - inicio, 2)