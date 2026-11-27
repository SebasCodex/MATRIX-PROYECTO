"""Revela la asignación y resume calificaciones humanas tras completar toda la hoja."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from preparar_consulta_ciega import (
    COLUMNAS_CLAVE,
    COLUMNAS_PRESENTACION,
    MODELOS,
    ids_de_fuentes,
    validar_citas,
)


CALIFICACIONES = {"Acierto", "Sirve", "No sirve"}
COLUMNAS_RESUMEN = [
    "modelo",
    "Acierto",
    "Sirve",
    "No sirve",
    "afirmaciones_inventadas",
    "citas_validas",
]


def leer_csv(ruta: Path, columnas: list[str]) -> list[dict[str, str]]:
    if not ruta.is_file():
        raise ValueError(f"No existe el archivo requerido: {ruta}")
    with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != columnas:
            raise ValueError(
                f"{ruta}: encabezado incompatible; esperado: {', '.join(columnas)}."
            )
        return list(lector)


def resumir(
    presentacion_path: Path,
    clave_path: Path,
    fuentes_path: Path,
) -> tuple[list[dict[str, str]], dict[str, Counter[str]]]:
    presentacion = leer_csv(presentacion_path, COLUMNAS_PRESENTACION)
    clave = leer_csv(clave_path, COLUMNAS_CLAVE)
    preguntas = {fila["id"] for fila in presentacion}
    if len(presentacion) != 30 or len(preguntas) != 30:
        raise ValueError("La presentación debe contener exactamente 30 preguntas únicas.")
    if {fila["id"] for fila in clave} != preguntas or len(clave) != len(presentacion):
        raise ValueError("La clave de asignación no coincide con la presentación.")
    mapa = {fila["id"]: fila for fila in clave}
    fuentes = ids_de_fuentes(fuentes_path)
    conteos: dict[str, Counter[str]] = {
        modelo: Counter({
            "Acierto": 0,
            "Sirve": 0,
            "No sirve": 0,
            "afirmaciones_inventadas": 0,
            "citas_validas": 0,
        })
        for modelo in MODELOS
    }
    for fila in presentacion:
        id_pregunta = fila["id"]
        asignacion = mapa[id_pregunta]
        if {asignacion["modelo_A"], asignacion["modelo_B"]} != set(MODELOS):
            raise ValueError(f"{id_pregunta}: asignación de modelos inválida.")
        for lado in ("A", "B"):
            modelo = asignacion[f"modelo_{lado}"]
            calificacion = fila[f"calificacion_{lado}"].strip()
            if calificacion not in CALIFICACIONES:
                raise ValueError(
                    f"{id_pregunta}: calificacion_{lado} debe ser "
                    f"Acierto, Sirve o No sirve."
                )
            try:
                inventadas = int(fila[f"afirmaciones_inventadas_{lado}"])
            except ValueError as error:
                raise ValueError(
                    f"{id_pregunta}: complete el conteo de afirmaciones inventadas "
                    f"para {lado}."
                ) from error
            if inventadas < 0:
                raise ValueError("El conteo de afirmaciones inventadas no puede ser negativo.")
            citas = validar_citas(
                fila[f"respuesta_{lado}"],
                fuentes,
                f"{id_pregunta}/{lado}",
            )
            conteos[modelo][calificacion] += 1
            conteos[modelo]["afirmaciones_inventadas"] += inventadas
            conteos[modelo]["citas_validas"] += citas
    resumen = [
        {
            "modelo": modelo,
            **{
                campo: str(conteos[modelo][campo])
                for campo in COLUMNAS_RESUMEN[1:]
            },
        }
        for modelo in MODELOS
    ]
    return resumen, conteos


def escribir_informe(ruta: Path, filas: list[dict[str, str]]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    lineas = [
        "# Resumen de consulta ciega",
        "",
        "Asignación revelada después de completar las calificaciones humanas.",
        "Las calificaciones e invenciones son conteos ingresados por el evaluador; "
        "no se generan inferencias automáticas de calidad.",
        "",
        "| Modelo | Acierto | Sirve | No sirve | Afirmaciones inventadas (evaluador) | Citas verificadas |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    lineas.extend(
        "| {modelo} | {Acierto} | {Sirve} | {No sirve} | "
        "{afirmaciones_inventadas} | {citas_validas} |".format(**fila)
        for fila in filas
    )
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--presentacion",
        type=Path,
        default=Path("resultados_privados/presentacion_ciega.csv"),
    )
    parser.add_argument(
        "--clave",
        type=Path,
        default=Path("datos_privados/asignacion_ciega.csv"),
    )
    parser.add_argument("--fuentes", type=Path, default=Path("fuentes"))
    parser.add_argument(
        "--salida",
        type=Path,
        default=Path("resultados_privados/resumen_ciego.md"),
    )
    opciones = parser.parse_args(argumentos)
    try:
        if "resultados_privados" not in {
            parte.lower() for parte in opciones.salida.resolve().parts
        }:
            raise ValueError("El resumen debe guardarse dentro de resultados_privados/.")
        filas, _ = resumir(opciones.presentacion, opciones.clave, opciones.fuentes)
        escribir_informe(opciones.salida, filas)
        print(f"Resumen posterior a calificación guardado en: {opciones.salida}")
        for fila in filas:
            print(
                f"{fila['modelo']}: Acierto={fila['Acierto']}, Sirve={fila['Sirve']}, "
                f"No sirve={fila['No sirve']}, inventadas="
                f"{fila['afirmaciones_inventadas']}, citas={fila['citas_validas']}."
            )
        return 0
    except (OSError, ValueError, UnicodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
