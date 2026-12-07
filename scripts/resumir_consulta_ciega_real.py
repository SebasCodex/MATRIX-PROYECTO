"""Resume una consulta ciega real solo después de la calificación humana completa."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from preparar_consulta_ciega import COLUMNAS_CLAVE
from preparar_consulta_ciega_real import COLUMNAS_PRESENTACION_REAL


CALIFICACIONES = {"Acierto", "Sirve", "No sirve"}
REGEX_CITA = re.compile(r"\[(R-\d{6})\]")


def entero_no_negativo(valor: str, campo: str) -> int:
    try:
        numero = int(valor)
    except ValueError as error:
        raise ValueError(f"{campo}: debe ser un entero.") from error
    if numero < 0:
        raise ValueError(f"{campo}: no puede ser negativo.")
    return numero


def resumir(presentacion_path: Path, clave_path: Path, fuentes_path: Path) -> list[dict[str, str]]:
    with presentacion_path.open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != COLUMNAS_PRESENTACION_REAL:
            raise ValueError("Encabezado de presentación real incompatible.")
        filas = list(lector)
    with clave_path.open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != COLUMNAS_CLAVE:
            raise ValueError("Encabezado de clave incompatible.")
        clave = list(lector)
    if len(filas) != 30 or len(clave) != 30:
        raise ValueError("Se requieren exactamente 30 filas calificadas.")
    mapa = {fila["id"]: fila for fila in clave}
    ids_fuente = {
        ruta.stem
        for ruta in fuentes_path.rglob("R-*.md")
        if re.fullmatch(r"R-\d{6}\.md", ruta.name)
    }
    conteos = {
        "claude": {"Acierto": 0, "Sirve": 0, "No sirve": 0, "inventadas": 0, "correctas": 0, "incorrectas": 0},
        "deepseek": {"Acierto": 0, "Sirve": 0, "No sirve": 0, "inventadas": 0, "correctas": 0, "incorrectas": 0},
    }
    for fila in filas:
        asignacion = mapa.get(fila["id"])
        if asignacion is None:
            raise ValueError(f"Falta asignación para {fila['id']}.")
        for lado in ("A", "B"):
            calificacion = fila[f"calificacion_{lado}"].strip()
            if calificacion not in CALIFICACIONES:
                raise ValueError(
                    f"{fila['id']}: calificacion_{lado} debe ser Acierto, Sirve o No sirve."
                )
            inventadas = entero_no_negativo(
                fila[f"afirmaciones_inventadas_{lado}"],
                f"{fila['id']}.afirmaciones_inventadas_{lado}",
            )
            citas = REGEX_CITA.findall(fila[f"respuesta_{lado}"])
            correctas = len({cita for cita in citas if cita in ids_fuente})
            incorrectas = len({cita for cita in citas if cita not in ids_fuente})
            perfil = asignacion[f"perfil_{lado}"]
            conteos[perfil][calificacion] += 1
            conteos[perfil]["inventadas"] += inventadas
            conteos[perfil]["correctas"] += correctas
            conteos[perfil]["incorrectas"] += incorrectas
            campo_correctas = entero_no_negativo(
                fila[f"citas_correctas_{lado}"],
                f"{fila['id']}.citas_correctas_{lado}",
            )
            campo_incorrectas = entero_no_negativo(
                fila[f"citas_incorrectas_{lado}"],
                f"{fila['id']}.citas_incorrectas_{lado}",
            )
            if campo_correctas != correctas or campo_incorrectas != incorrectas:
                raise ValueError(
                    f"{fila['id']}: conteo humano de citas no coincide con las citas "
                    "detectadas en la respuesta."
                )
    return [
        {"perfil": perfil, **conteos[perfil]}
        for perfil in ("claude", "deepseek")
    ]


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--presentacion", type=Path, required=True)
    parser.add_argument("--clave", type=Path, required=True)
    parser.add_argument("--fuentes", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    opciones = parser.parse_args(argumentos)
    try:
        filas = resumir(opciones.presentacion, opciones.clave, opciones.fuentes)
        opciones.salida.parent.mkdir(parents=True, exist_ok=True)
        lineas = [
            "# Resultado de consulta ciega real",
            "",
            "| Perfil | Acierto | Sirve | No sirve | Inventadas | Citas correctas | Citas incorrectas |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        lineas.extend(
            f"| {fila['perfil']} | {fila['Acierto']} | {fila['Sirve']} | "
            f"{fila['No sirve']} | {fila['inventadas']} | {fila['correctas']} | "
            f"{fila['incorrectas']} |"
            for fila in filas
        )
        opciones.salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"Resumen humano guardado en: {opciones.salida}")
        return 0
    except (OSError, ValueError, UnicodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
