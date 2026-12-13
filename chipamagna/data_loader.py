"""Carga de pedidos y leads mayoristas desde Supabase REST."""

import logging

import pandas as pd
import requests

from chipamagna.config import (
    TIMEOUT_HTTP_SEGUNDOS,
    obtener_config_supabase,
)

logger = logging.getLogger("chipamagna")

# Se excluyen status_token y datos de contacto sensibles por privacidad
COLUMNAS_ORDERS = (
    "id",
    "order_type",
    "lead_id",
    "status",
    "items",
    "total_ars",
    "total_units",
    "has_wholesale",
    "delivery_mode",
    "barrio",
    "format",
    "note",
    "customer_name",
    "customer_lastname",
    "business_name",
    "business_type",
    "mp_payment_id",
    "mp_payment_status",
    "paid_at",
    "owner_notified_at",
    "created_at",
    "updated_at",
)

COLUMNAS_LEADS = (
    "id",
    "first_name",
    "last_name",
    "business_name",
    "business_type",
    "barrio",
    "created_at",
)


def construir_headers_supabase(clave):
    """Arma headers compatibles con claves sb_secret_ y service_role JWT."""
    headers = {
        "apikey": clave,
        "Accept": "application/json",
    }
    if not clave.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {clave}"
    return headers


def consultar_tabla_supabase(config_sb, tabla, columnas):
    """Consulta una tabla de Supabase por REST y devuelve una lista."""
    url = f"{config_sb['url']}/rest/v1/{tabla}"
    headers = construir_headers_supabase(config_sb["clave"])
    params = {
        "select": ",".join(columnas),
        "order": "created_at.desc",
    }

    respuesta = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=TIMEOUT_HTTP_SEGUNDOS,
    )
    respuesta.raise_for_status()
    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError(f"Respuesta inesperada de Supabase para {tabla}.")

    logger.info("Tabla %s leida desde Supabase (%d filas).", tabla, len(datos))
    return datos


def cargar_desde_supabase(config_sb=None):
    """Descarga orders y wholesale_leads desde Supabase como DataFrames."""
    credenciales = config_sb or obtener_config_supabase()
    if not credenciales:
        raise ValueError("No se encontraron credenciales de Supabase en .env.")

    filas_orders = consultar_tabla_supabase(
        credenciales, "orders", COLUMNAS_ORDERS
    )
    filas_leads = consultar_tabla_supabase(
        credenciales, "wholesale_leads", COLUMNAS_LEADS
    )

    df_orders = pd.DataFrame(filas_orders, columns=list(COLUMNAS_ORDERS))
    df_leads = pd.DataFrame(filas_leads, columns=list(COLUMNAS_LEADS))
    return df_orders, df_leads
