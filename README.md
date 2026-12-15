# Chipá Magna Artesanal - Sistema de Reportes, Producción y BI

Trabajo Final de Programación 1 (ISTEA - Tecnicatura Superior en Ciencia de Datos, Comisión Martes, 2do Cuatrimestre 2026).

- Docente: Juan Pablo Andrés Sosa
- Alumno: Rubén Norberto Lacoste (`poldev28`)
- Repositorio: `https://github.com/poldev28/chipamagna-bi`

## Descripción del proyecto

Programa modular en Python orientado a producción para la gestión operativa y el análisis comercial de **Chipá Magna Artesanal**. Se conecta en vivo a la base PostgreSQL de Supabase del comercio mediante su API REST (PostgREST) y, si se ejecuta sin archivo `.env` o sin conexión, activa un fallback automático a datasets demo en `data/` con el mismo esquema de tablas (`orders` y `wholesale_leads`).

A partir de esos datos el sistema permite:
- Consultar KPIs generales de ventas, facturación confirmada por canal (minorista vs. mayorista), ticket promedio y tasa de conversión de pagos de Mercado Pago.
- Obtener el ranking de presentaciones por facturación, cantidad de packs y kilos vendidos.
- Generar la planilla diaria de producción en kilos y packs para pedidos pagos pendientes de coordinar, diferenciando formato congelado y recién horneado.
- Analizar la demanda por barrio de CABA (envíos vs. retiros) y el embudo de conversión de comercios mayoristas por rubro.
- Exportar reportes ejecutivos (`TXT`, `CSV` y `JSON`) y cuatro gráficos estadísticos en `PNG` dentro de `output/`.

## Estructura del proyecto

```text
chipamagna-bi/
├── main.py                        # Punto de entrada CLI (menu interactivo y modo --auto)
├── chipamagna/
│   ├── __init__.py                # Metadatos y version del paquete
│   ├── config.py                  # Carga de .env, rutas, logging y catalogo de referencia
│   ├── data_loader.py             # Conexion REST a Supabase + fallback automatico a CSV demo
│   ├── analytics.py               # KPIs, productos, plan de produccion, barrios y embudo B2B
│   ├── reports.py                 # Exportacion de resumen TXT, planilla CSV y metricas JSON
│   └── charts.py                  # Generacion de 4 graficos PNG con matplotlib
├── data/
│   ├── demo_orders.csv            # Dataset demo de pedidos (esquema compatible con Supabase)
│   └── demo_wholesale_leads.csv   # Dataset demo de comercios mayoristas
├── output/                        # Reportes y graficos generados (ignorado en Git)
├── logs/                          # Registro de ejecucion chipamagna.log (ignorado en Git)
├── .env.example                   # Plantilla de variables de entorno (sin claves reales)
├── .gitignore                     # Exclusion de venv, .env, cache, logs y archivos generados
├── requirements.txt               # Dependencias externas del proyecto
└── README.md                      # Documentacion de instalacion y uso
```

## Requisitos e instalación

Se requiere Python 3.10 o superior.

### 1. Clonar el repositorio

```bash
git clone https://github.com/poldev28/chipamagna-bi.git
cd chipamagna-bi
```

### 2. Crear y activar el entorno virtual (`venv`)

En Windows (PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

En Linux / macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

Librerías externas declaradas en `requirements.txt`:
- `requests`: consultas HTTP contra la API REST de Supabase.
- `python-dotenv`: lectura segura de variables de entorno desde `.env`.
- `pandas`: normalización, agrupación y análisis tabular de pedidos y leads.
- `matplotlib`: generación de gráficos ejecutivos en formato PNG (backend `Agg`).

## Configuración de Supabase y modo fallback

El programa soporta dos modos de trabajo sin cambiar código:

1. **Modo demo automático (sin configuración extra):** si no existe `.env`, el sistema avisa en el log y carga automáticamente `data/demo_orders.csv` y `data/demo_wholesale_leads.csv`. Esto permite probar todas las funciones apenas se clona el repositorio.
2. **Modo producción conectado a Supabase:** copiar `.env.example` como `.env` y completar la clave privada (soporta tanto claves `sb_secret_...` como `service_role` JWT):

```env
SUPABASE_URL=https://bmjloosuzlarihxlowud.supabase.co
SUPABASE_SERVICE_ROLE_KEY=tu_clave_privada_aqui
```

Por privacidad y seguridad, el archivo `.env` está excluido en `.gitignore`, las credenciales nunca se imprimen en consola ni en logs, y la consulta REST selecciona solo columnas analíticas (excluyendo `status_token` y datos de contacto personales).

## Modo de uso

### Menú interactivo (recomendado para consulta diaria)

```bash
python main.py
```

Opciones disponibles:
1. Ver tablero de KPIs y pagos de Mercado Pago.
2. Ver ranking de productos y plan de producción.
3. Ver demanda por barrio CABA y embudo mayorista.
4. Generar reportes (`TXT`, `CSV`, `JSON`) y gráficos `PNG` en `output/`.
5. Cambiar fuente de datos entre Supabase y CSV demo.
0. Salir.

### Ejecución automática por línea de comandos

Para generar todo el paquete de reportes y gráficos de una sola vez:

```bash
python main.py --auto
```

Para forzar el uso del dataset demo aunque exista un `.env` local:

```bash
python main.py --auto --demo
```

## Salidas generadas

Al ejecutar la opción 4 o `--auto`, el programa crea dentro de `output/`:
- `reporte_ejecutivo_YYYYMMDD.txt`: resumen completo en texto plano UTF-8.
- `plan_produccion_YYYYMMDD.csv`: planilla lista para Excel (`utf-8-sig`) con packs y kilos a elaborar.
- `metricas_bi_YYYYMMDD.json`: indicadores y tablas en formato JSON estructurado.
- `grafico_ventas_productos.png`: facturación y kilos por pack.
- `grafico_estados_canal.png`: estados de Mercado Pago y facturación por canal.
- `grafico_barrios_caba.png`: demanda por barrio de CABA y retiros.
- `grafico_embudo_mayorista.png`: comercios registrados vs. convertidos por rubro.

## Estándares de calidad aplicados

- **PEP 8:** indentación de 4 espacios, líneas de hasta 79 caracteres, nombres en `snake_case`, constantes en mayúsculas e imports ordenados por bloques.
- **PEP 257:** docstrings claros en todos los módulos y funciones.
- **Manejo de errores y logs:** bloques `try/except/finally` con excepciones específicas (`RequestException`, `JSONDecodeError`, `FileNotFoundError`, `OSError`) registrados en `logs/chipamagna.log`.
