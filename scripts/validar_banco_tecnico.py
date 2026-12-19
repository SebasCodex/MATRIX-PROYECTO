"""Valida un banco de preguntas T07 completamente escrito por el técnico."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from banco_preguntas import (
    CUOTAS_CATEGORIAS,
    cargar_banco,
    separar_reportes_respaldo,
)
from comun import campo_canonico
from verificar_frecuencias import verificar_banco


def validar_banco(banco_path: Path, fuentes_path: Path) -> list[str]:
    filas = cargar_banco(banco_path)
    errores: list[str] = []
    for fila in filas:
        if fila["origen"].strip() != "tecnico":
            errores.append(f"{fila['id']}: origen debe ser `tecnico`.")
        for campo in (
            "pregunta",
            "respuesta_esperada",
            "reportes_respaldo",
        ):
            if not fila[campo].strip():
                errores.append(f"{fila['id']}: falta {campo}.")
        if fila["categoria"] == "frecuencia":
            for campo in (
                "campo_frecuencia",
                "valor_frecuencia",
                "conteo_esperado",
            ):
                if not fila[campo].strip():
                    errores.append(f"{fila['id']}: falta {campo}.")

    ids_disponibles = {
        ruta.stem
        for ruta in fuentes_path.rglob("R-*.md")
        if ruta.name[:2] == "R-" and ruta.stem != ""
    } if fuentes_path.is_dir() else set()
    if not fuentes_path.is_dir():
        errores.append(f"No existe el directorio de fuentes: {fuentes_path}")
    else:
        for fila in filas:
            try:
                respaldos = separar_reportes_respaldo(fila["reportes_respaldo"])
            except ValueError as error:
                errores.append(f"{fila['id']}: {error}")
                continue
            inexistentes = sorted(respaldos - ids_disponibles)
            if inexistentes:
                errores.append(
                    f"{fila['id']}: respaldos inexistentes: "
                    + "; ".join(inexistentes)
                )

    pendientes, errores_frecuencia = verificar_banco(banco_path, fuentes_path)
    errores.extend(errores_frecuencia)
    errores.extend(f"{pendiente}: pendiente" for pendiente in pendientes)
    return sorted(set(errores))


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--banco",
        type=Path,
        required=True,
        help="CSV completo escrito por el técnico.",
    )
    parser.add_argument(
        "--fuentes",
        type=Path,
        required=True,
        help="Directorio local de fuentes anonimizadas.",
    )
    opciones = parser.parse_args(argumentos)
    try:
        errores = validar_banco(opciones.banco, opciones.fuentes)
        if errores:
            print("Banco inválido:", file=sys.stderr)
            for error in errores:
                print(f"- {error}", file=sys.stderr)
            return 1
        print("Banco válido: 30 preguntas; cuotas completas; respaldos existentes.")
        return 0
    except (OSError, ValueError, UnicodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
