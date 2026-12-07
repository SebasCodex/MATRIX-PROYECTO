"""Genera un informe de calidad de datos por tipo de problema y reportes afectados."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from comun import ANIO_FECHA_MAX, ANIO_FECHA_MIN
from limpieza import ReporteProcesado, analizar_exportacion


DESCRIPCIONES_PROBLEMA = {
    "fecha_imposible": "Fecha fuera de rango válido o inexistente en el calendario",
    "sin_fecha": "Reporte sin fecha registrada",
    "sin_talonario": "Reporte sin número de talonario",
    "hora_sin_am_pm": "Hora en rango 1-12 sin indicador AM/PM (ambigua)",
    "hora_invalida": "Hora con formato o valor no interpretable",
    "campo_repetido": "Campo repetido con contenido en el mismo reporte",
    "campo_discrepante": "Mismo campo con valores distintos entre raíz y OCR (se conserva el primero)",
    "campo_no_mapeado": "Campo con contenido sin alias en comun.ALIAS (conservado sin pérdida)",
    "texto_null": "Valor textual 'null' o equivalente convertido en vacío real",
}

ORDEN_PROBLEMAS = (
    "fecha_imposible",
    "sin_fecha",
    "sin_talonario",
    "hora_sin_am_pm",
    "hora_invalida",
    "campo_repetido",
    "campo_discrepante",
    "campo_no_mapeado",
    "texto_null",
)


def construir_resumen_calidad(
    reportes: list[ReporteProcesado],
    origen: str,
    anio_min: int = ANIO_FECHA_MIN,
    anio_max: int = ANIO_FECHA_MAX,
) -> dict[str, Any]:
    por_tipo_reportes: dict[str, set[str]] = defaultdict(set)
    por_tipo_ocurrencias: dict[str, int] = defaultdict(int)
    detalles_por_tipo: dict[str, list[dict[str, str]]] = defaultdict(list)
    reportes_con_problemas: set[str] = set()
    total_campos_null = 0

    for reporte in reportes:
        tiene_problema_sustantivo = bool(reporte.marcas_calidad)
        if tiene_problema_sustantivo:
            reportes_con_problemas.add(reporte.reporte_id)
        total_campos_null += len(reporte.campos_null_texto)
        for problema in reporte.problemas:
            tipo = problema["tipo"]
            por_tipo_reportes[tipo].add(reporte.reporte_id)
            por_tipo_ocurrencias[tipo] += 1
            detalles_por_tipo[tipo].append({
                "reporte": reporte.reporte_id,
                "campo": problema["campo"],
                "detalle": problema["detalle"],
            })

    problemas_ordenados: dict[str, dict[str, Any]] = {}
    for tipo in ORDEN_PROBLEMAS:
        ids = sorted(por_tipo_reportes.get(tipo, set()))
        problemas_ordenados[tipo] = {
            "descripcion": DESCRIPCIONES_PROBLEMA[tipo],
            "reportes_afectados": len(ids),
            "ocurrencias": por_tipo_ocurrencias.get(tipo, 0),
            "ids": ids,
            "detalles": sorted(
                detalles_por_tipo.get(tipo, []),
                key=lambda item: (item["reporte"], item["campo"], item["detalle"]),
            ),
        }

    return {
        "origen": origen,
        "rango_anios_valido": [anio_min, anio_max],
        "total_reportes": len(reportes),
        "reportes_sin_alertas": len(reportes) - len(reportes_con_problemas),
        "reportes_con_alertas": len(reportes_con_problemas),
        "total_campos_null_limpiados": total_campos_null,
        "problemas": problemas_ordenados,
    }


def renderizar_informe_markdown(resumen: dict[str, Any]) -> str:
    anio_min, anio_max = resumen["rango_anios_valido"]
    lineas = [
        "# Informe de calidad de datos",
        "",
        f"- **Origen analizado**: `{resumen['origen']}`",
        f"- **Rango de años válido**: {anio_min}–{anio_max}",
        f"- **Reportes analizados**: {resumen['total_reportes']}",
        f"- **Reportes sin alertas de calidad**: {resumen['reportes_sin_alertas']}",
        f"- **Reportes con al menos una alerta**: {resumen['reportes_con_alertas']}",
        f"- **Valores textuales `null` convertidos a vacío**: {resumen['total_campos_null_limpiados']}",
        "",
        "## Conteo por tipo de problema",
        "",
        "| Problema | Descripción | Reportes afectados | Ocurrencias | Números de reporte afectados |",
        "|---|---|---:|---:|---|",
    ]

    for tipo in ORDEN_PROBLEMAS:
        info = resumen["problemas"][tipo]
        ids_texto = ", ".join(f"`{rid}`" for rid in info["ids"]) if info["ids"] else "Ninguno"
        lineas.append(
            f"| `{tipo}` | {info['descripcion']} | "
            f"{info['reportes_afectados']} | {info['ocurrencias']} | {ids_texto} |"
        )

    lineas.extend([
        "",
        "## Detalle técnico por tipo de problema",
        "",
        "Este informe registra únicamente identificadores de reporte, nombres de campo y valores "
        "de fecha/hora o diagnósticos estructurales; no incluye nombres de clientes, técnicos ni "
        "datos personales.",
        "",
    ])

    for tipo in ORDEN_PROBLEMAS:
        info = resumen["problemas"][tipo]
        if not info["detalles"]:
            continue
        lineas.append(f"### `{tipo}` ({info['reportes_afectados']} reportes, {info['ocurrencias']} ocurrencias)")
        lineas.append("")
        lineas.append("| Reporte | Campo | Detalle |")
        lineas.append("|---|---|---|")
        for detalle in info["detalles"]:
            lineas.append(
                f"| `{detalle['reporte']}` | {detalle['campo']} | `{detalle['detalle']}` |"
            )
        lineas.append("")

    return "\n".join(lineas).rstrip() + "\n"


def generar_informe(
    entrada: Path,
    salida: Path | None = None,
    json_salida: Path | None = None,
    maximo: int | None = None,
    anio_min: int = ANIO_FECHA_MIN,
    anio_max: int = ANIO_FECHA_MAX,
) -> dict[str, Any]:
    reportes = analizar_exportacion(
        entrada,
        maximo=maximo,
        anio_min=anio_min,
        anio_max=anio_max,
    )
    resumen = construir_resumen_calidad(
        reportes,
        origen=entrada.name,
        anio_min=anio_min,
        anio_max=anio_max,
    )
    markdown = renderizar_informe_markdown(resumen)
    if salida is not None:
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(markdown, encoding="utf-8")
    if json_salida is not None:
        json_salida.parent.mkdir(parents=True, exist_ok=True)
        json_salida.write_text(
            json.dumps(resumen, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return resumen


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "entrada",
        type=Path,
        help="Exportación .json, .jsonl, .csv, .xlsx o .xls",
    )
    parser.add_argument("--salida", type=Path, help="Ruta opcional para guardar el informe Markdown")
    parser.add_argument("--json-salida", type=Path, help="Ruta opcional para guardar el resumen JSON")
    parser.add_argument("--max", dest="maximo", type=int)
    parser.add_argument("--anio-min", type=int, default=ANIO_FECHA_MIN)
    parser.add_argument("--anio-max", type=int, default=ANIO_FECHA_MAX)
    opciones = parser.parse_args(argumentos)
    if opciones.maximo is not None and opciones.maximo < 1:
        parser.error("--max debe ser un entero positivo.")
    if not opciones.entrada.is_file():
        parser.error(f"No existe el archivo de entrada: {opciones.entrada}")
    try:
        resumen = generar_informe(
            opciones.entrada,
            salida=opciones.salida,
            json_salida=opciones.json_salida,
            maximo=opciones.maximo,
            anio_min=opciones.anio_min,
            anio_max=opciones.anio_max,
        )
    except (OSError, ValueError, ImportError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(renderizar_informe_markdown(resumen), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
