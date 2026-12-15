"""Punto de entrada CLI para reportes, produccion y BI de Chipa Magna."""

import argparse
import sys
import time

from chipamagna import analytics, charts, config, data_loader, reports

LINEA = "=" * 62
SUBLINEA = "-" * 62


def leer_argumentos():
    """Lee las opciones de linea de comandos del programa."""
    parser = argparse.ArgumentParser(
        description="Sistema de reportes, produccion y BI para Chipa Magna."
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Genera todos los reportes y graficos sin abrir el menu.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Fuerza el uso de los CSV demo en lugar de Supabase.",
    )
    return parser.parse_args()


def ejecutar_analisis(forzar_demo=False):
    """Carga los datos y calcula todos los bloques analiticos."""
    datos = data_loader.cargar_datos(forzar_demo=forzar_demo)
    df_orders = datos["orders"]
    df_leads = datos["leads"]

    resumen_b2b, df_rubros = analytics.analizar_embudo_mayorista(
        df_orders, df_leads
    )
    resultados = {
        "kpis": analytics.calcular_kpis_generales(df_orders, df_leads),
        "productos": analytics.analizar_productos(df_orders),
        "plan_produccion": analytics.generar_plan_produccion(df_orders),
        "barrios": analytics.analizar_barrios(df_orders),
        "resumen_b2b": resumen_b2b,
        "rubros_b2b": df_rubros,
    }
    return resultados, datos["origen"]


def _nombre_fuente(origen):
    """Devuelve una etiqueta legible para el origen de datos activo."""
    return "Supabase (en vivo)" if origen == "supabase" else "CSV Demo (data/)"


def mostrar_kpis(kpis, origen):
    """Imprime en consola el tablero principal de KPIs y Mercado Pago."""
    print(f"\n{LINEA}")
    print(f"TABLERO DE KPIs | Fuente: {_nombre_fuente(origen)}")
    print(LINEA)
    print(f"Pedidos totales            : {kpis['total_pedidos']}")
    print(
        f"Pedidos pagos confirmados  : {kpis['pedidos_pagos']} "
        f"({kpis['tasa_conversion_pago_pct']:.2f}% conversion)"
    )
    print(f"Pedidos pendientes         : {kpis['pedidos_pendientes']}")
    print(f"Pedidos rechazados         : {kpis['pedidos_rechazados']}")
    print(SUBLINEA)
    print(
        "Facturacion total paga     : "
        f"{reports.formatear_ars(kpis['facturacion_total_ars'])}"
    )
    print(
        "  - Minorista              : "
        f"{reports.formatear_ars(kpis['facturacion_retail_ars'])} "
        f"({kpis['pedidos_pagos_retail']} pedidos | prom. "
        f"{reports.formatear_ars(kpis['ticket_promedio_retail_ars'])})"
    )
    print(
        "  - Mayorista              : "
        f"{reports.formatear_ars(kpis['facturacion_mayorista_ars'])} "
        f"({kpis['pedidos_pagos_mayorista']} pedidos | prom. "
        f"{reports.formatear_ars(kpis['ticket_promedio_mayorista_ars'])})"
    )
    print(
        f"Volumen vendido            : {kpis['total_kilos_vendidos']} kg "
        f"(~{kpis['total_unidades_chipa']} chipas)"
    )
    print(
        "Pagos pendientes de coord. : "
        f"{kpis['pedidos_pendientes_notificar']}"
    )


def mostrar_productos_y_produccion(df_productos, df_plan):
    """Muestra el ranking de packs vendidos y la planilla de cocina."""
    print(f"\n{LINEA}")
    print("RANKING DE PRODUCTOS (PEDIDOS PAGOS)")
    print(LINEA)
    if df_productos.empty:
        print("No hay ventas confirmadas para mostrar.")
    else:
        for _, fila in df_productos.iterrows():
            print(
                f"- {fila['pack_nombre']} [{fila['canal']}]: "
                f"{int(fila['packs_vendidos'])} packs | "
                f"{fila['kg_totales']} kg | "
                f"{reports.formatear_ars(fila['facturacion_ars'])} "
                f"({fila['participacion_pct']:.2f}%)"
            )

    print(f"\n{SUBLINEA}")
    print("PLAN DE PRODUCCION (PAGOS PENDIENTES DE COORDINAR)")
    print(SUBLINEA)
    if df_plan.empty:
        print("No hay pedidos pagos pendientes de elaborar.")
    else:
        total_kg = round(float(df_plan["kg_masa_necesarios"].sum()), 2)
        print(f"Total de masa necesaria: {total_kg} kg")
        for _, fila in df_plan.iterrows():
            print(
                f"- [{fila['format']}] {fila['pack_nombre']}: "
                f"{int(fila['packs_a_preparar'])} packs "
                f"({fila['kg_masa_necesarios']} kg)"
            )


def mostrar_barrios_y_b2b(df_barrios, resumen_b2b, df_rubros):
    """Muestra la demanda por barrio CABA y el embudo mayorista B2B."""
    print(f"\n{LINEA}")
    print("DEMANDA POR BARRIO DE CABA Y RETIROS")
    print(LINEA)
    if df_barrios.empty:
        print("No hay pedidos pagos con informacion geografica.")
    else:
        for _, fila in df_barrios.iterrows():
            print(
                f"- {fila['zona']}: {int(fila['pedidos'])} pedidos | "
                f"{reports.formatear_ars(fila['facturacion_ars'])} "
                f"(prom. {reports.formatear_ars(fila['ticket_promedio_ars'])})"
            )

    print(f"\n{SUBLINEA}")
    print("EMBUDO MAYORISTA (B2B)")
    print(SUBLINEA)
    print(f"Comercios registrados : {resumen_b2b['total_leads']}")
    print(
        f"Comercios convertidos : {resumen_b2b['leads_convertidos']} "
        f"({resumen_b2b['tasa_conversion_b2b_pct']:.2f}%)"
    )
    print(
        "Facturacion B2B paga  : "
        f"{reports.formatear_ars(resumen_b2b['facturacion_b2b_ars'])} "
        f"({resumen_b2b['pedidos_b2b_pagos']} pedidos)"
    )
    if not df_rubros.empty:
        print("\nDetalle por rubro:")
        for _, fila in df_rubros.iterrows():
            print(
                f"- {fila['business_type']}: "
                f"{int(fila['leads_convertidos'])}/"
                f"{int(fila['leads_registrados'])} convertidos "
                f"({fila['tasa_conversion_pct']:.2f}%) | "
                f"{reports.formatear_ars(fila['facturacion_ars'])}"
            )


def generar_paquete_completo(resultados, origen):
    """Exporta reportes TXT, CSV, JSON y graficos PNG en output/."""
    inicio = time.perf_counter()
    rutas_rep = reports.exportar_todos_los_reportes(resultados, origen)
    rutas_graf = charts.generar_todos_los_graficos(resultados)
    duracion = time.perf_counter() - inicio

    print(f"\n{LINEA}")
    print(f"PAQUETE GENERADO EN output/ ({duracion:.2f} s)")
    print(LINEA)
    for tipo, ruta in rutas_rep.items():
        print(f"- Reporte {tipo.upper():<4}: {ruta.name}")
    for nombre, ruta in rutas_graf.items():
        print(f"- Grafico {nombre:<16}: {ruta.name}")


def mostrar_menu(origen):
    """Muestra las opciones del menu interactivo por consola."""
    print(f"\n{LINEA}")
    print("  CHIPA MAGNA ARTESANAL - GESTION, PRODUCCION Y BI")
    print(LINEA)
    print(f"Fuente activa: {_nombre_fuente(origen)}")
    print("1. Ver tablero de KPIs y pagos de Mercado Pago")
    print("2. Ver ranking de productos y plan de produccion")
    print("3. Ver demanda por barrio CABA y embudo mayorista")
    print("4. Generar reportes (TXT, CSV, JSON) y graficos PNG")
    print("5. Cambiar fuente de datos (Supabase / CSV demo)")
    print("0. Salir")


def ejecutar_menu(forzar_demo=False):
    """Ejecuta el ciclo principal del menu interactivo."""
    resultados, origen = ejecutar_analisis(forzar_demo=forzar_demo)
    usando_demo = origen == "demo_csv"

    while True:
        mostrar_menu(origen)
        opcion = input("\nElegi una opcion: ").strip()

        if opcion == "1":
            mostrar_kpis(resultados["kpis"], origen)
        elif opcion == "2":
            mostrar_productos_y_produccion(
                resultados["productos"], resultados["plan_produccion"]
            )
        elif opcion == "3":
            mostrar_barrios_y_b2b(
                resultados["barrios"],
                resultados["resumen_b2b"],
                resultados["rubros_b2b"],
            )
        elif opcion == "4":
            generar_paquete_completo(resultados, origen)
        elif opcion == "5":
            usando_demo = not usando_demo
            resultados, origen = ejecutar_analisis(forzar_demo=usando_demo)
            usando_demo = origen == "demo_csv"
            print(f"\nFuente actualizada: {_nombre_fuente(origen)}")
        elif opcion == "0":
            print("\nHasta luego.")
            break
        else:
            print("\nOpcion no valida. Ingresa un numero del 0 al 5.")


def main():
    """Inicializa el sistema y ejecuta el modo automatico o interactivo."""
    logger = config.configurar_logging()
    args = leer_argumentos()
    logger.info(
        "Inicio de ejecucion (auto=%s, demo=%s).", args.auto, args.demo
    )

    try:
        if args.auto:
            resultados, origen = ejecutar_analisis(forzar_demo=args.demo)
            mostrar_kpis(resultados["kpis"], origen)
            generar_paquete_completo(resultados, origen)
        else:
            ejecutar_menu(forzar_demo=args.demo)
    except KeyboardInterrupt:
        print("\nEjecucion cancelada por el usuario.")
        return 0
    except Exception as error:
        logger.exception("Error inesperado en la ejecucion: %s", error)
        print(f"\nOcurrio un error durante la ejecucion: {error}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
