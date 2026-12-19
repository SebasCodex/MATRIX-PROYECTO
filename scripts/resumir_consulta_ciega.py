
"""Comprueba la evaluación sintética sin inventar calificaciones ni métricas."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from preparar_consulta_ciega import (
    COLUMNAS_PRESENTACION,
    ids_de_fuentes,
    validar_citas,
)


COLUMNAS_EVALUACION = (
    "calificacion",
    "afirmaciones_inventadas",
    "comentario",
)


def revisar_presentacion(
    presentacion_path: Path,
    fuentes_path: Path,
) -> tuple[int, int]:
    if not presentacion_path.is_file():
        raise ValueError(
            f"No existe el archivo requerido: {presentacion_path}"
        )

    with presentacion_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as archivo:
        lector = csv.DictReader(archivo)

        if lector.fieldnames != COLUMNAS_PRESENTACION:
            raise ValueError(
                f"{presentacion_path}: encabezado incompatible; esperado: "
                f"{', '.join(COLUMNAS_PRESENTACION)}."
            )

        filas = list(lector)

    ids = [fila["id"].strip() for fila in filas]

    if len(filas) != 30 or len(set(ids)) != 30:
        raise ValueError(
            "La presentación debe contener exactamente 30 preguntas únicas."
        )

    fuentes = ids_de_fuentes(fuentes_path)
    total_citas = 0

    for fila in filas:
        pregunta = fila["id"].strip()

        if fila["modo"].strip() != "simulado":
            raise ValueError(
                "Solo se permite revisar una presentación modo=simulado."
            )

        if not pregunta:
            raise ValueError("La presentación contiene una pregunta sin ID.")

        pendientes = [
            columna
            for columna in COLUMNAS_EVALUACION
            if fila[columna].strip()
        ]

        if pendientes:
            raise ValueError(
                f"{pregunta}: la evaluación debe permanecer vacía; "
                "no se calculan calificaciones ni métricas automáticamente."
            )

        total_citas += validar_citas(
            fila["respuesta"],
            fuentes,
            pregunta,
        )

    return len(filas), total_citas


def escribir_informe(
    ruta: Path,
    preguntas: int,
    citas: int,
) -> None:
    lineas = [
        "# Estado de evaluación sintética de Gemini",
        "",
        "Estado: pendiente de evaluación humana.",
        "",
        "La hoja comprobada contiene respuestas sintéticas generadas "
        "mediante reglas deterministas. No fueron generadas por la API "
        "de Gemini ni por otro modelo.",
        "",
        "No se calcularon calificaciones, afirmaciones inventadas, "
        "métricas de calidad ni recomendaciones de modelo.",
        "",
        f"- Preguntas sintéticas comprobadas: {preguntas}",
        f"- Citas con formato y reporte existente: {citas}",
        "- Evaluación humana: pendiente",
        "- Respuestas reales de Gemini: no disponibles",
        "",
    ]

    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(lineas), encoding="utf-8")


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--presentacion",
        type=Path,
        default=Path("resultados_privados/evaluacion_gemini.csv"),
    )

    parser.add_argument(
        "--fuentes",
        type=Path,
        default=Path("pruebas/datos_sinteticos/fuentes"),
    )

    parser.add_argument(
        "--salida",
        type=Path,
        default=Path("resultados_privados/estado_evaluacion_gemini.md"),
    )

    opciones = parser.parse_args(argumentos)

    try:
        if "resultados_privados" not in {
            parte.lower()
            for parte in opciones.salida.resolve().parts
        }:
            raise ValueError(
                "El informe debe guardarse dentro de resultados_privados/."
            )

        preguntas, citas = revisar_presentacion(
            opciones.presentacion,
            opciones.fuentes,
        )

        escribir_informe(
            opciones.salida,
            preguntas,
            citas,
        )

        print(
            f"Presentación comprobada: {preguntas} preguntas sintéticas; "
            f"{citas} citas verificadas."
        )

        print(
            "Evaluación humana pendiente. No se calcularon calificaciones "
            "ni métricas y no se utilizaron modelos."
        )

        return 0

    except (OSError, ValueError, UnicodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
