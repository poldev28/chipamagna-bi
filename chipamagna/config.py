"""Configuracion general, rutas, logging y catalogo de Chipa Magna."""

import logging
import os
from pathlib import Path
import platform

from dotenv import load_dotenv

# Rutas principales del proyecto
RUTA_BASE = Path(__file__).resolve().parent.parent
RUTA_DATA = RUTA_BASE / "data"
RUTA_OUTPUT = RUTA_BASE / "output"
RUTA_LOGS = RUTA_BASE / "logs"

ARCHIVO_DEMO_ORDERS = RUTA_DATA / "demo_orders.csv"
ARCHIVO_DEMO_LEADS = RUTA_DATA / "demo_wholesale_leads.csv"
ARCHIVO_LOG = RUTA_LOGS / "chipamagna.log"

TIMEOUT_HTTP_SEGUNDOS = 15

ESTADOS_PEDIDO = ("pending", "pending_payment", "paid", "rejected")
MODALIDADES_ENTREGA = ("envio", "retiro")
FORMATOS_VALIDOS = (
    "Congeladas para hornear",
    "Recien horneadas (a coordinar)",
)

# Espejo del catalogo oficial (lib/catalog.js) para calcular kilos y unidades
CATALOGO_PACKS = {
    "clasica-500": {
        "nombre": "Pack Clasicas (500 g)",
        "peso_kg": 0.5,
        "unidades": 17,
        "precio_ars": 8500,
        "canal": "retail",
    },
    "clasica-1kg": {
        "nombre": "Pack Familiar (1 kg)",
        "peso_kg": 1.0,
        "unidades": 34,
        "precio_ars": 15800,
        "canal": "retail",
    },
    "doble-queso-500": {
        "nombre": "Extra Queso / Intensas (500 g)",
        "peso_kg": 0.5,
        "unidades": 16,
        "precio_ars": 9600,
        "canal": "retail",
    },
    "saborizadas-500": {
        "nombre": "Edicion Saborizada (500 g)",
        "peso_kg": 0.5,
        "unidades": 16,
        "precio_ars": 9200,
        "canal": "retail",
    },
    "juntada-2kg": {
        "nombre": "Combo Juntada / Freezer (2 kg)",
        "peso_kg": 2.0,
        "unidades": 68,
        "precio_ars": 29800,
        "canal": "retail",
    },
    "mayorista-10kg": {
        "nombre": "Caja Clasica Comercios (10 kg)",
        "peso_kg": 10.0,
        "unidades": 340,
        "precio_ars": 128000,
        "canal": "wholesale",
    },
    "mayorista-20kg": {
        "nombre": "Caja Barra Intensiva (20 kg)",
        "peso_kg": 20.0,
        "unidades": 680,
        "precio_ars": 244000,
        "canal": "wholesale",
    },
    "mayorista-extra-10kg": {
        "nombre": "Caja Extra Queso Comercios (10 kg)",
        "peso_kg": 10.0,
        "unidades": 320,
        "precio_ars": 142000,
        "canal": "wholesale",
    },
}


def asegurar_directorios():
    """Crea las carpetas de salida y logs si todavia no existen."""
    RUTA_OUTPUT.mkdir(parents=True, exist_ok=True)
    RUTA_LOGS.mkdir(parents=True, exist_ok=True)


def configurar_logging(nivel=logging.INFO):
    """Configura el registro de eventos en archivo y en consola."""
    asegurar_directorios()
    logger = logging.getLogger("chipamagna")
    logger.setLevel(nivel)

    if logger.handlers:
        return logger

    formato = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    archivo_handler = logging.FileHandler(ARCHIVO_LOG, encoding="utf-8")
    archivo_handler.setFormatter(formato)

    consola_handler = logging.StreamHandler()
    consola_handler.setLevel(logging.WARNING)
    consola_handler.setFormatter(formato)

    logger.addHandler(archivo_handler)
    logger.addHandler(consola_handler)
    return logger


def obtener_config_supabase():
    """Lee URL y clave de Supabase desde .env; devuelve None si faltan."""
    load_dotenv(RUTA_BASE / ".env")

    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    clave = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not url or not clave:
        return None

    return {"url": url, "clave": clave}


def obtener_info_entorno():
    """Devuelve datos basicos del sistema operativo y la version de Python."""
    return {
        "sistema": platform.system(),
        "version_so": platform.release(),
        "python": platform.python_version(),
    }
