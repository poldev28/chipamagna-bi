"""Generacion de graficos ejecutivos en PNG con matplotlib."""

import logging
from pathlib import Path

import matplotlib

# Backend sin ventana para ejecutar en consola o servidor sin bloquear
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from chipamagna.config import RUTA_OUTPUT, asegurar_directorios  # noqa: E402
from chipamagna.reports import formatear_ars  # noqa: E402

logger = logging.getLogger("chipamagna")

COLOR_MAYORISTA = "#B45309"
COLOR_MINORISTA = "#F59E0B"
COLOR_PAGADO = "#15803D"
COLOR_PENDIENTE = "#D97706"
COLOR_RECHAZADO = "#DC2626"
COLOR_LEADS = "#64748B"


def _guardar_figura(fig, destino):
    """Guarda una figura PNG y libera memoria aunque ocurra un error."""
    try:
        fig.tight_layout()
        fig.savefig(destino, dpi=150, bbox_inches="tight")
        logger.info("Grafico generado en %s", destino)
        return destino
    except OSError as error:
        logger.error("No se pudo guardar el grafico %s: %s", destino, error)
        raise
    finally:
        plt.close(fig)


def graficar_ventas_por_producto(df_productos, ruta_salida=RUTA_OUTPUT):
    """Genera grafico horizontal de facturacion y kilos por pack."""
    if df_productos.empty:
        return None

    asegurar_directorios()
    datos = df_productos.sort_values("facturacion_ars", ascending=True)
    colores = [
        COLOR_MAYORISTA if canal == "wholesale" else COLOR_MINORISTA
        for canal in datos["canal"]
    ]

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    barras = ax.barh(
        datos["pack_nombre"], datos["facturacion_ars"], color=colores
    )
    ax.set_title("Facturacion confirmada por pack (ARS y kilos)", pad=12)
    ax.set_xlabel("Facturacion confirmada (ARS)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    max_val = float(datos["facturacion_ars"].max())
    ax.set_xlim(0, max_val * 1.28 if max_val > 0 else 1)

    for barra, (_, fila) in zip(barras, datos.iterrows()):
        etiqueta = (
            f" {formatear_ars(fila['facturacion_ars'])} "
            f"({fila['kg_totales']} kg)"
        )
        ax.text(
            barra.get_width(),
            barra.get_y() + barra.get_height() / 2,
            etiqueta,
            va="center",
            fontsize=8.5,
        )

    destino = Path(ruta_salida) / "grafico_ventas_productos.png"
    return _guardar_figura(fig, destino)


def graficar_estados_y_canal(kpis, ruta_salida=RUTA_OUTPUT):
    """Grafica estados de pago de Mercado Pago y facturacion por canal."""
    if kpis["total_pedidos"] == 0:
        return None

    asegurar_directorios()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))

    estados = kpis["estados_conteo"]
    etiquetas_est = ["Pagos", "Pendientes", "En proceso", "Rechazados"]
    valores_est = [
        estados.get("paid", 0),
        estados.get("pending", 0),
        estados.get("pending_payment", 0),
        estados.get("rejected", 0),
    ]
    colores_est = [
        COLOR_PAGADO,
        COLOR_PENDIENTE,
        COLOR_MINORISTA,
        COLOR_RECHAZADO,
    ]

    barras_est = ax1.bar(etiquetas_est, valores_est, color=colores_est)
    ax1.set_title("Pedidos por estado (Mercado Pago)")
    ax1.set_ylabel("Cantidad de pedidos")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for barra in barras_est:
        altura = int(barra.get_height())
        ax1.text(
            barra.get_x() + barra.get_width() / 2,
            altura + 0.2,
            str(altura),
            ha="center",
            fontsize=9,
        )

    canales = ["Minorista", "Mayorista"]
    montos = [
        kpis["facturacion_retail_ars"],
        kpis["facturacion_mayorista_ars"],
    ]
    barras_can = ax2.bar(
        canales, montos, color=[COLOR_MINORISTA, COLOR_MAYORISTA]
    )
    ax2.set_title("Facturacion confirmada por canal (ARS)")
    ax2.set_ylabel("Pesos argentinos (ARS)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    max_monto = max(montos) if montos else 0
    ax2.set_ylim(0, max_monto * 1.18 if max_monto > 0 else 1)
    for barra, monto in zip(barras_can, montos):
        ax2.text(
            barra.get_x() + barra.get_width() / 2,
            monto,
            formatear_ars(monto),
            ha="center",
            va="bottom",
            fontsize=9,
        )

    destino = Path(ruta_salida) / "grafico_estados_canal.png"
    return _guardar_figura(fig, destino)


def graficar_demanda_barrios(df_barrios, ruta_salida=RUTA_OUTPUT):
    """Genera grafico de facturacion y pedidos por barrio de CABA."""
    if df_barrios.empty:
        return None

    asegurar_directorios()
    datos = df_barrios.head(10).sort_values("facturacion_ars", ascending=True)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    barras = ax.barh(
        datos["zona"], datos["facturacion_ars"], color=COLOR_MAYORISTA
    )
    ax.set_title("Demanda confirmada por barrio de CABA y retiros", pad=12)
    ax.set_xlabel("Facturacion confirmada (ARS)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    max_val = float(datos["facturacion_ars"].max())
    ax.set_xlim(0, max_val * 1.28 if max_val > 0 else 1)

    for barra, (_, fila) in zip(barras, datos.iterrows()):
        etiqueta = (
            f" {formatear_ars(fila['facturacion_ars'])} "
            f"({int(fila['pedidos'])} ped.)"
        )
        ax.text(
            barra.get_width(),
            barra.get_y() + barra.get_height() / 2,
            etiqueta,
            va="center",
            fontsize=8.5,
        )

    destino = Path(ruta_salida) / "grafico_barrios_caba.png"
    return _guardar_figura(fig, destino)


def graficar_embudo_mayorista(df_rubros, ruta_salida=RUTA_OUTPUT):
    """Compara comercios registrados vs convertidos por rubro B2B."""
    if df_rubros.empty:
        return None

    asegurar_directorios()
    posiciones = list(range(len(df_rubros)))
    ancho = 0.36

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.bar(
        [p - ancho / 2 for p in posiciones],
        df_rubros["leads_registrados"],
        width=ancho,
        label="Comercios registrados",
        color=COLOR_LEADS,
    )
    ax.bar(
        [p + ancho / 2 for p in posiciones],
        df_rubros["leads_convertidos"],
        width=ancho,
        label="Con compra paga",
        color=COLOR_PAGADO,
    )

    ax.set_title("Embudo mayorista B2B por rubro comercial", pad=12)
    ax.set_ylabel("Cantidad de comercios")
    ax.set_xticks(posiciones)
    ax.set_xticklabels(df_rubros["business_type"], rotation=18, ha="right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend()

    destino = Path(ruta_salida) / "grafico_embudo_mayorista.png"
    return _guardar_figura(fig, destino)


def generar_todos_los_graficos(resultados, ruta_salida=RUTA_OUTPUT):
    """Genera todos los graficos disponibles y devuelve sus rutas."""
    generados = {
        "productos": graficar_ventas_por_producto(
            resultados["productos"], ruta_salida
        ),
        "estados_canal": graficar_estados_y_canal(
            resultados["kpis"], ruta_salida
        ),
        "barrios": graficar_demanda_barrios(
            resultados["barrios"], ruta_salida
        ),
        "embudo_mayorista": graficar_embudo_mayorista(
            resultados["rubros_b2b"], ruta_salida
        ),
    }
    return {clave: ruta for clave, ruta in generados.items() if ruta}
