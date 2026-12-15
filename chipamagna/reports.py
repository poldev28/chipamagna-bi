"""Exportacion de reportes ejecutivos en TXT, CSV y JSON."""

from datetime import datetime
import json
import logging
from pathlib import Path

from chipamagna.config import (
    RUTA_OUTPUT,
    asegurar_directorios,
    obtener_info_entorno,
)

logger = logging.getLogger("chipamagna")


def formatear_ars(monto, incluir_decimales=False):
    """Formatea un numero en pesos argentinos con separador de miles."""
    valor = float(monto or 0)
    if incluir_decimales:
        texto = f"{valor:,.2f}"
        texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
        return "$" + texto
    return "$" + f"{valor:,.0f}".replace(",", ".")


def _sello_fecha():
    """Devuelve la fecha actual en formato YYYYMMDD para nombres de archivo."""
    return datetime.now().strftime("%Y%m%d")


def _armar_lineas_resumen(resultados, origen):
    """Construye las lineas de texto del reporte ejecutivo."""
    kpis = resultados["kpis"]
    resumen_b2b = resultados["resumen_b2b"]
    df_productos = resultados["productos"]
    df_plan = resultados["plan_produccion"]
    df_barrios = resultados["barrios"]
    entorno = obtener_info_entorno()
    ahora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    fuente = "Supabase (en vivo)" if origen == "supabase" else "CSV Demo"

    lineas = [
        "=" * 68,
        "CHIPA MAGNA ARTESANAL - REPORTE EJECUTIVO DE GESTION Y BI",
        "=" * 68,
        f"Fecha de emision : {ahora}",
        f"Fuente de datos  : {fuente}",
        (
            f"Entorno          : Python {entorno['python']} "
            f"({entorno['sistema']} {entorno['version_so']})"
        ),
        "",
        "1. INDICADORES GENERALES Y MERCADO PAGO",
        "-" * 68,
        f"Total de pedidos registrados : {kpis['total_pedidos']}",
        (
            f"Pedidos pagos confirmados    : {kpis['pedidos_pagos']} "
            f"({kpis['tasa_conversion_pago_pct']:.2f}% conversion)"
        ),
        f"Pedidos pendientes           : {kpis['pedidos_pendientes']}",
        f"Pedidos rechazados           : {kpis['pedidos_rechazados']}",
        (
            "Facturacion total confirmada : "
            f"{formatear_ars(kpis['facturacion_total_ars'])}"
        ),
        (
            "  - Canal minorista          : "
            f"{formatear_ars(kpis['facturacion_retail_ars'])} "
            f"({kpis['pedidos_pagos_retail']} pedidos | ticket prom. "
            f"{formatear_ars(kpis['ticket_promedio_retail_ars'])})"
        ),
        (
            "  - Canal mayorista          : "
            f"{formatear_ars(kpis['facturacion_mayorista_ars'])} "
            f"({kpis['pedidos_pagos_mayorista']} pedidos | ticket prom. "
            f"{formatear_ars(kpis['ticket_promedio_mayorista_ars'])})"
        ),
        (
            f"Volumen vendido              : "
            f"{kpis['total_kilos_vendidos']} kg "
            f"(~{kpis['total_unidades_chipa']} chipas)"
        ),
        (
            "Pagos pendientes de coord.   : "
            f"{kpis['pedidos_pendientes_notificar']}"
        ),
        "",
        "2. RANKING DE PRODUCTOS (PEDIDOS PAGOS)",
        "-" * 68,
    ]

    if df_productos.empty:
        lineas.append("Sin ventas confirmadas para mostrar.")
    else:
        for _, fila in df_productos.iterrows():
            lineas.append(
                f"- {fila['pack_nombre']} [{fila['canal']}]: "
                f"{int(fila['packs_vendidos'])} packs | "
                f"{fila['kg_totales']} kg | "
                f"{formatear_ars(fila['facturacion_ars'])} "
                f"({fila['participacion_pct']:.2f}%)"
            )

    lineas.extend(
        [
            "",
            "3. PLAN DE PRODUCCION (PAGOS PENDIENTES DE COORDINAR)",
            "-" * 68,
        ]
    )

    if df_plan.empty:
        lineas.append("No hay pedidos pagos pendientes de producir.")
    else:
        kg_pendientes = round(float(df_plan["kg_masa_necesarios"].sum()), 2)
        lineas.append(f"Total de masa a elaborar: {kg_pendientes} kg")
        for _, fila in df_plan.iterrows():
            lineas.append(
                f"- [{fila['format']}] {fila['pack_nombre']}: "
                f"{int(fila['packs_a_preparar'])} packs "
                f"({fila['kg_masa_necesarios']} kg)"
            )

    lineas.extend(
        [
            "",
            "4. DEMANDA POR BARRIO DE CABA Y RETIROS",
            "-" * 68,
        ]
    )

    if df_barrios.empty:
        lineas.append("Sin datos geograficos disponibles.")
    else:
        for _, fila in df_barrios.iterrows():
            lineas.append(
                f"- {fila['zona']}: {int(fila['pedidos'])} pedidos | "
                f"{formatear_ars(fila['facturacion_ars'])} "
                f"(ticket prom. {formatear_ars(fila['ticket_promedio_ars'])})"
            )

    lineas.extend(
        [
            "",
            "5. EMBUDO DE COMERCIOS MAYORISTAS (B2B)",
            "-" * 68,
            f"Comercios registrados : {resumen_b2b['total_leads']}",
            (
                f"Comercios con compra  : {resumen_b2b['leads_convertidos']} "
                f"({resumen_b2b['tasa_conversion_b2b_pct']:.2f}% conversion)"
            ),
            (
                "Facturacion B2B paga  : "
                f"{formatear_ars(resumen_b2b['facturacion_b2b_ars'])} "
                f"({resumen_b2b['pedidos_b2b_pagos']} pedidos)"
            ),
            "=" * 68,
        ]
    )
    return lineas


def exportar_resumen_txt(resultados, origen, ruta_salida=RUTA_OUTPUT):
    """Guarda el reporte ejecutivo en texto plano UTF-8."""
    asegurar_directorios()
    destino = Path(ruta_salida) / f"reporte_ejecutivo_{_sello_fecha()}.txt"
    contenido = "\n".join(_armar_lineas_resumen(resultados, origen)) + "\n"

    try:
        with open(destino, "w", encoding="utf-8") as archivo:
            archivo.write(contenido)
    except OSError as error:
        logger.error("No se pudo guardar el reporte TXT: %s", error)
        raise

    logger.info("Reporte TXT generado en %s", destino)
    return destino


def exportar_plan_produccion_csv(df_plan, ruta_salida=RUTA_OUTPUT):
    """Exporta la planilla operativa de produccion en formato CSV."""
    asegurar_directorios()
    destino = Path(ruta_salida) / f"plan_produccion_{_sello_fecha()}.csv"

    try:
        # utf-8-sig facilita la apertura directa en Excel con tildes
        df_plan.to_csv(destino, index=False, encoding="utf-8-sig")
    except OSError as error:
        logger.error("No se pudo guardar el CSV de produccion: %s", error)
        raise

    logger.info("Plan de produccion CSV generado en %s", destino)
    return destino


def exportar_metricas_json(resultados, origen, ruta_salida=RUTA_OUTPUT):
    """Exporta todas las metricas calculadas en un archivo JSON."""
    asegurar_directorios()
    destino = Path(ruta_salida) / f"metricas_bi_{_sello_fecha()}.json"

    payload = {
        "generado_en": datetime.now().isoformat(timespec="seconds"),
        "origen_datos": origen,
        "entorno": obtener_info_entorno(),
        "kpis": resultados["kpis"],
        "resumen_b2b": resultados["resumen_b2b"],
        "productos": resultados["productos"].to_dict(orient="records"),
        "plan_produccion": resultados["plan_produccion"].to_dict(
            orient="records"
        ),
        "barrios": resultados["barrios"].to_dict(orient="records"),
        "rubros_b2b": resultados["rubros_b2b"].to_dict(orient="records"),
    }

    try:
        with open(destino, "w", encoding="utf-8") as archivo:
            json.dump(payload, archivo, indent=2, ensure_ascii=False)
    except OSError as error:
        logger.error("No se pudo guardar el JSON de metricas: %s", error)
        raise

    logger.info("Metricas JSON generadas en %s", destino)
    return destino


def exportar_todos_los_reportes(resultados, origen, ruta_salida=RUTA_OUTPUT):
    """Genera los tres archivos de reporte (TXT, CSV y JSON)."""
    return {
        "txt": exportar_resumen_txt(resultados, origen, ruta_salida),
        "csv": exportar_plan_produccion_csv(
            resultados["plan_produccion"], ruta_salida
        ),
        "json": exportar_metricas_json(resultados, origen, ruta_salida),
    }
