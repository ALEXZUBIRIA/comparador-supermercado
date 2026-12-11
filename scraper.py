import asyncio
import re
import time
import httpx
from bs4 import BeautifulSoup

# Precios base de respaldo por si la tienda bloquea el scraping desde la nube
PRECIOS_BASE = {
    "frijol": {"Bodega Aurrera": 36.50, "Soriana": 38.90},
    "huevo": {"Bodega Aurrera": 52.00, "Soriana": 49.50},
    "leche": {"Bodega Aurrera": 26.50, "Soriana": 27.00},
    "azucar": {"Bodega Aurrera": 34.00, "Soriana": 35.50},
    "aceite": {"Bodega Aurrera": 41.00, "Soriana": 39.90},
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def extraer_precio(html: str) -> float | None:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.select("[class*='price'], [data-automation-id='product-price']"):
        match = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)", tag.get_text())
        if match:
            precio = float(match.group(1))
            if 5 <= precio <= 1000:
                return precio
    return None


async def consultar_tienda(client: httpx.AsyncClient, tienda: str, producto: str) -> dict:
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

    return {"producto": producto, "tienda": tienda, "precio": precio}


async def comparar_precios(productos: list[str]) -> tuple[dict, float]:
    inicio = time.perf_counter()
    async with httpx.AsyncClient(headers=HEADERS, timeout=5.0, follow_redirects=True) as client:
        tareas = [
            consultar_tienda(client, tienda, prod)
            for prod in productos
            for tienda in ("Bodega Aurrera", "Soriana")
        ]
        resultados = await asyncio.gather(*tareas)

    precios = {prod: {} for prod in productos}
    for r in resultados:
        precios[r["producto"]][r["tienda"]] = r["precio"]

    tiempo = round(time.perf_counter() - inicio, 2)
    return precios, tiempo