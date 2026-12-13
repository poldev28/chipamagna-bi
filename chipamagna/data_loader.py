"""Carga de pedidos y leads desde Supabase REST o desde CSV demo."""

import json
import logging

import pandas as pd
import requests

from chipamagna.config import (
    ARCHIVO_DEMO_LEADS,
    ARCHIVO_DEMO_ORDERS,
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

COLUMNAS_FECHA_ORDERS = (
    "paid_at",
    "owner_notified_at",
    "created_at",
    "updated_at",
)

COLUMNAS_TEXTO_ORDERS = (
    "lead_id",
    "barrio",
    "note",
    "customer_name",
    "customer_lastname",
    "business_name",
    "business_type",
    "mp_payment_status",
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


def parsear_items_pedido(valor):
    """Convierte el campo items (JSONB o texto JSON) en una lista segura."""
    if isinstance(valor, list):
        return valor
    if not isinstance(valor, str) or not valor.strip():
        return []

    try:
        resultado = json.loads(valor)
    except json.JSONDecodeError:
        logger.warning("No se pudo parsear el JSON de items en un pedido.")
        return []

    return resultado if isinstance(resultado, list) else []


def normalizar_pedidos(df_orders):
    """Estandariza tipos, fechas, textos e items del DataFrame de pedidos."""
    df = df_orders.copy()
    for columna in COLUMNAS_ORDERS:
        if columna not in df.columns:
            df[columna] = None

    df = df[list(COLUMNAS_ORDERS)].copy()

    for columna in COLUMNAS_TEXTO_ORDERS:
        df[columna] = df[columna].fillna("").astype(str).str.strip()

    for columna in ("total_ars", "total_units"):
        df[columna] = pd.to_numeric(df[columna], errors="coerce").fillna(0)
        df[columna] = df[columna].astype(int)

    for columna in COLUMNAS_FECHA_ORDERS:
        df[columna] = pd.to_datetime(df[columna], utc=True, errors="coerce")

    df["items"] = df["items"].apply(parsear_items_pedido)
    return df


def normalizar_leads(df_leads):
    """Estandariza columnas y fechas del DataFrame de leads mayoristas."""
    df = df_leads.copy()
    for columna in COLUMNAS_LEADS:
        if columna not in df.columns:
            df[columna] = None

    df = df[list(COLUMNAS_LEADS)].copy()
    for columna in ("first_name", "last_name", "business_name",
                    "business_type", "barrio"):
        df[columna] = df[columna].fillna("").astype(str).str.strip()

    df["created_at"] = pd.to_datetime(
        df["created_at"], utc=True, errors="coerce"
    )
    return df


def cargar_desde_csv_demo():
    """Carga los archivos CSV de respaldo desde la carpeta data/."""
    try:
        df_orders = pd.read_csv(ARCHIVO_DEMO_ORDERS, encoding="utf-8")
        df_leads = pd.read_csv(ARCHIVO_DEMO_LEADS, encoding="utf-8")
    except FileNotFoundError as error:
        logger.error("No se encontro el archivo demo: %s", error)
        raise
    except pd.errors.EmptyDataError as error:
        logger.error("Un archivo CSV demo esta vacio: %s", error)
        raise

    logger.info(
        "Datos demo cargados (%d pedidos, %d leads).",
        len(df_orders),
        len(df_leads),
    )
    return df_orders, df_leads


def cargar_datos(forzar_demo=False):
    """Carga datos desde Supabase en vivo o usa CSV demo como respaldo."""
    origen = "demo_csv"

    if not forzar_demo:
        config_sb = obtener_config_supabase()
        if config_sb:
            try:
                df_orders, df_leads = cargar_desde_supabase(config_sb)
                origen = "supabase"
                return {
                    "orders": normalizar_pedidos(df_orders),
                    "leads": normalizar_leads(df_leads),
                    "origen": origen,
                }
            except (requests.RequestException, ValueError) as error:
                logger.warning(
                    "Fallo la conexion a Supabase (%s). Usando CSV demo.",
                    error,
                )
        else:
            logger.info("Sin credenciales en .env. Usando CSV demo.")

    df_orders, df_leads = cargar_desde_csv_demo()
    return {
        "orders": normalizar_pedidos(df_orders),
        "leads": normalizar_leads(df_leads),
        "origen": origen,
    }
