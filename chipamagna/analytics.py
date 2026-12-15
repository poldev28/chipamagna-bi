"""Calculos de indicadores de negocio, ventas y produccion."""

import pandas as pd

from chipamagna.config import CATALOGO_PACKS, ESTADOS_PEDIDO


def filtrar_pedidos_pagos(df_orders):
    """Devuelve solo los pedidos confirmados como pagos."""
    if df_orders.empty:
        return df_orders.copy()
    return df_orders[df_orders["status"] == "paid"].copy()


def expandir_items(df_orders):
    """Desglosa la lista de items de cada pedido en un DataFrame plano."""
    columnas = [
        "order_id",
        "order_type",
        "status",
        "format",
        "owner_notified",
        "pack_id",
        "pack_nombre",
        "cantidad",
        "precio_unitario_ars",
        "subtotal_ars",
        "unidades_chipa",
        "peso_unitario_kg",
        "kg_totales",
    ]
    filas = []

    for _, pedido in df_orders.iterrows():
        notificado = pd.notna(pedido["owner_notified_at"])
        for item in pedido["items"]:
            pack_id = str(item.get("id", "")).strip()
            ref_catalogo = CATALOGO_PACKS.get(pack_id, {})
            cantidad = int(item.get("qty", 0))
            peso_unit = float(ref_catalogo.get("peso_kg", 0.0))
            nombre = ref_catalogo.get("nombre") or item.get("name", pack_id)

            filas.append(
                {
                    "order_id": pedido["id"],
                    "order_type": pedido["order_type"],
                    "status": pedido["status"],
                    "format": pedido["format"],
                    "owner_notified": notificado,
                    "pack_id": pack_id,
                    "pack_nombre": nombre,
                    "cantidad": cantidad,
                    "precio_unitario_ars": int(item.get("unit_price", 0)),
                    "subtotal_ars": int(item.get("subtotal", 0)),
                    "unidades_chipa": int(item.get("yield_units", 0)),
                    "peso_unitario_kg": peso_unit,
                    "kg_totales": round(cantidad * peso_unit, 2),
                }
            )

    return pd.DataFrame(filas, columns=columnas)


def _calcular_promedio(total, cantidad):
    """Calcula un promedio evitando division por cero."""
    if cantidad == 0:
        return 0.0
    return round(total / cantidad, 2)


def calcular_kpis_generales(df_orders, df_leads):
    """Calcula los indicadores principales de ventas, pagos y volumen."""
    total_pedidos = len(df_orders)
    df_pagos = filtrar_pedidos_pagos(df_orders)
    pedidos_pagos = len(df_pagos)

    estados_conteo = {
        estado: int((df_orders["status"] == estado).sum())
        for estado in ESTADOS_PEDIDO
    }

    pedidos_pendientes = (
        estados_conteo["pending"] + estados_conteo["pending_payment"]
    )
    tasa_conversion = _calcular_promedio(pedidos_pagos * 100, total_pedidos)

    df_retail = df_pagos[df_pagos["order_type"] == "retail"]
    df_mayorista = df_pagos[df_pagos["order_type"] == "wholesale"]

    facturacion_total = int(df_pagos["total_ars"].sum())
    facturacion_retail = int(df_retail["total_ars"].sum())
    facturacion_mayorista = int(df_mayorista["total_ars"].sum())

    df_items_pagos = expandir_items(df_pagos)
    total_kilos = round(float(df_items_pagos["kg_totales"].sum()), 2)
    total_unidades = int(df_pagos["total_units"].sum())

    pendientes_notificar = int(df_pagos["owner_notified_at"].isna().sum())

    return {
        "total_pedidos": total_pedidos,
        "pedidos_pagos": pedidos_pagos,
        "pedidos_pendientes": pedidos_pendientes,
        "pedidos_rechazados": estados_conteo["rejected"],
        "tasa_conversion_pago_pct": tasa_conversion,
        "facturacion_total_ars": facturacion_total,
        "facturacion_retail_ars": facturacion_retail,
        "facturacion_mayorista_ars": facturacion_mayorista,
        "ticket_promedio_ars": _calcular_promedio(
            facturacion_total, pedidos_pagos
        ),
        "ticket_promedio_retail_ars": _calcular_promedio(
            facturacion_retail, len(df_retail)
        ),
        "ticket_promedio_mayorista_ars": _calcular_promedio(
            facturacion_mayorista, len(df_mayorista)
        ),
        "pedidos_pagos_retail": len(df_retail),
        "pedidos_pagos_mayorista": len(df_mayorista),
        "total_kilos_vendidos": total_kilos,
        "total_unidades_chipa": total_unidades,
        "pedidos_pendientes_notificar": pendientes_notificar,
        "total_leads_mayoristas": len(df_leads),
        "estados_conteo": estados_conteo,
    }


def analizar_productos(df_orders):
    """Genera el ranking de packs por facturacion, cantidad y kilos."""
    columnas = [
        "pack_id",
        "pack_nombre",
        "canal",
        "pedidos_incluidos",
        "packs_vendidos",
        "kg_totales",
        "unidades_chipa",
        "facturacion_ars",
        "participacion_pct",
    ]
    df_items = expandir_items(filtrar_pedidos_pagos(df_orders))
    if df_items.empty:
        return pd.DataFrame(columns=columnas)

    resumen = (
        df_items.groupby(
            ["pack_id", "pack_nombre", "order_type"], as_index=False
        )
        .agg(
            pedidos_incluidos=("order_id", "nunique"),
            packs_vendidos=("cantidad", "sum"),
            kg_totales=("kg_totales", "sum"),
            unidades_chipa=("unidades_chipa", "sum"),
            facturacion_ars=("subtotal_ars", "sum"),
        )
        .rename(columns={"order_type": "canal"})
    )

    total_facturado = resumen["facturacion_ars"].sum()
    if total_facturado > 0:
        resumen["participacion_pct"] = (
            resumen["facturacion_ars"] * 100 / total_facturado
        ).round(2)
    else:
        resumen["participacion_pct"] = 0.0

    resumen["kg_totales"] = resumen["kg_totales"].round(2)
    resumen = resumen.sort_values(
        by=["facturacion_ars", "kg_totales"], ascending=[False, False]
    ).reset_index(drop=True)
    return resumen[columnas]


def generar_plan_produccion(df_orders, solo_pendientes=True):
    """Calcula packs y kilos a elaborar agrupados por producto y formato."""
    columnas = [
        "format",
        "pack_nombre",
        "packs_a_preparar",
        "kg_masa_necesarios",
        "unidades_chipa",
        "pedidos_asociados",
    ]
    df_pagos = filtrar_pedidos_pagos(df_orders)
    if solo_pendientes and not df_pagos.empty:
        df_pagos = df_pagos[df_pagos["owner_notified_at"].isna()].copy()

    df_items = expandir_items(df_pagos)
    if df_items.empty:
        return pd.DataFrame(columns=columnas)

    plan = (
        df_items.groupby(["format", "pack_nombre"], as_index=False)
        .agg(
            packs_a_preparar=("cantidad", "sum"),
            kg_masa_necesarios=("kg_totales", "sum"),
            unidades_chipa=("unidades_chipa", "sum"),
            pedidos_asociados=("order_id", "nunique"),
        )
        .sort_values(
            by=["format", "kg_masa_necesarios"], ascending=[True, False]
        )
        .reset_index(drop=True)
    )
    plan["kg_masa_necesarios"] = plan["kg_masa_necesarios"].round(2)
    return plan[columnas]


def analizar_barrios(df_orders):
    """Resume pedidos pagos y facturacion por barrio de CABA y retiros."""
    columnas = [
        "zona",
        "pedidos",
        "envios",
        "retiros",
        "facturacion_ars",
        "ticket_promedio_ars",
    ]
    df_pagos = filtrar_pedidos_pagos(df_orders)
    if df_pagos.empty:
        return pd.DataFrame(columns=columnas)

    df_pagos["zona"] = df_pagos.apply(
        lambda fila: (
            "Retiro en punto CABA"
            if fila["delivery_mode"] == "retiro"
            else (fila["barrio"] or "Sin barrio")
        ),
        axis=1,
    )
    df_pagos["es_envio"] = (df_pagos["delivery_mode"] == "envio").astype(int)
    df_pagos["es_retiro"] = (df_pagos["delivery_mode"] == "retiro").astype(int)

    resumen = (
        df_pagos.groupby("zona", as_index=False)
        .agg(
            pedidos=("id", "count"),
            envios=("es_envio", "sum"),
            retiros=("es_retiro", "sum"),
            facturacion_ars=("total_ars", "sum"),
        )
        .sort_values(
            by=["facturacion_ars", "pedidos"], ascending=[False, False]
        )
        .reset_index(drop=True)
    )
    resumen["ticket_promedio_ars"] = (
        resumen["facturacion_ars"] / resumen["pedidos"]
    ).round(2)
    return resumen[columnas]


def analizar_embudo_mayorista(df_orders, df_leads):
    """Cruza leads mayoristas con pedidos pagos por rubro comercial."""
    columnas_rubro = [
        "business_type",
        "leads_registrados",
        "leads_convertidos",
        "tasa_conversion_pct",
        "facturacion_ars",
    ]
    df_pagos = filtrar_pedidos_pagos(df_orders)
    df_b2b = df_pagos[df_pagos["order_type"] == "wholesale"].copy()

    # Conjunto de leads que concretaron al menos un pedido pago
    leads_pagos = {
        lead_id for lead_id in df_b2b["lead_id"] if isinstance(lead_id, str)
        and lead_id.strip()
    }

    total_leads = len(df_leads)
    if total_leads == 0:
        resumen_vacio = {
            "total_leads": 0,
            "leads_convertidos": 0,
            "tasa_conversion_b2b_pct": 0.0,
            "pedidos_b2b_pagos": len(df_b2b),
            "facturacion_b2b_ars": int(df_b2b["total_ars"].sum()),
        }
        return resumen_vacio, pd.DataFrame(columns=columnas_rubro)

    leads_con_estado = df_leads.copy()
    leads_con_estado["convertido"] = (
        leads_con_estado["id"].isin(leads_pagos).astype(int)
    )

    fact_por_lead = (
        df_b2b.groupby("lead_id", as_index=False)["total_ars"]
        .sum()
        .rename(columns={"lead_id": "id", "total_ars": "facturacion_ars"})
    )
    leads_con_estado = leads_con_estado.merge(
        fact_por_lead, on="id", how="left"
    )
    leads_con_estado["facturacion_ars"] = (
        leads_con_estado["facturacion_ars"].fillna(0).astype(int)
    )

    por_rubro = (
        leads_con_estado.groupby("business_type", as_index=False)
        .agg(
            leads_registrados=("id", "count"),
            leads_convertidos=("convertido", "sum"),
            facturacion_ars=("facturacion_ars", "sum"),
        )
        .sort_values(
            by=["facturacion_ars", "leads_registrados"],
            ascending=[False, False],
        )
        .reset_index(drop=True)
    )
    por_rubro["tasa_conversion_pct"] = (
        por_rubro["leads_convertidos"] * 100 / por_rubro["leads_registrados"]
    ).round(2)

    convertidos_total = int(leads_con_estado["convertido"].sum())
    resumen_b2b = {
        "total_leads": total_leads,
        "leads_convertidos": convertidos_total,
        "tasa_conversion_b2b_pct": _calcular_promedio(
            convertidos_total * 100, total_leads
        ),
        "pedidos_b2b_pagos": len(df_b2b),
        "facturacion_b2b_ars": int(df_b2b["total_ars"].sum()),
    }
    return resumen_b2b, por_rubro[columnas_rubro]


