"""Verifica conteos de preguntas de frecuencia contra fuentes Markdown anonimizadas."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from banco_preguntas import (
    cargar_banco,
    campos_pendientes,
    separar_reportes_respaldo,
)
from comun import campo_canonico, leer_markdown, normalizar


CAMPOS_FRECUENCIA = {"motivo", "causa", "modelo", "repuestos"}


def leer_fuentes(fuentes: Path) -> dict[str, dict[str, str]]:
    if not fuentes.is_dir():
        raise ValueError(f"No existe el directorio de fuentes: {fuentes}")
    if "fuentes" not in {parte.lower() for parte in fuentes.resolve().parts}:
        raise ValueError("Solo se permite leer fuentes dentro de una carpeta llamada fuentes/.")
    rutas = sorted(fuentes.rglob("R-*.md"))
    if not rutas:
        raise ValueError(f"No hay reportes R-*.md en {fuentes}.")
    registros: dict[str, dict[str, str]] = {}
    for ruta in rutas:
        if not re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9-]*\.md", ruta.name):
            continue
        campos: dict[str, str] = {}
        for etiqueta, valor in leer_markdown(ruta):
            campos[campo_canonico(etiqueta)] = valor.strip()
        registros[ruta.stem] = campos
    if not registros:
        raise ValueError("No se encontraron fuentes con nombre R-*.md.")
    return registros


def verificar_banco(
    banco: Path,
    fuentes: Path,
) -> tuple[list[str], list[str]]:
    filas = cargar_banco(banco)
    registros = leer_fuentes(fuentes)
    pendientes = campos_pendientes(filas)
    errores: list[str] = []
    incompletas = {item.split(".", 1)[0] for item in pendientes}
    for fila in filas:
        if fila["categoria"] != "frecuencia":
            continue
        pregunta = fila["id"]
        if pregunta in incompletas:
            continue
        campo = campo_canonico(fila["campo_frecuencia"])
        if campo not in CAMPOS_FRECUENCIA:
            errores.append(
                f"{pregunta}: campo_frecuencia debe ser uno de "
                f"{', '.join(sorted(CAMPOS_FRECUENCIA))}."
            )
            continue
        valor = normalizar(fila["valor_frecuencia"])
        encontrados = {
            reporte
            for reporte, campos in registros.items()
            if normalizar(campos.get(campo, "")) == valor
        }
        try:
            esperado = int(fila["conteo_esperado"])
        except ValueError:
            errores.append(f"{pregunta}: conteo_esperado debe ser un entero.")
            continue
        if esperado < 0:
            errores.append(f"{pregunta}: conteo_esperado no puede ser negativo.")
            continue
        if esperado != len(encontrados):
            errores.append(
                f"{pregunta}: conteo declarado {esperado}, conteo en fuentes "
                f"{len(encontrados)}."
            )
        try:
            respaldos = separar_reportes_respaldo(fila["reportes_respaldo"])
        except ValueError as error:
            errores.append(f"{pregunta}: {error}")
            continue
        inexistentes = respaldos - registros.keys()
        if inexistentes:
            errores.append(
                f"{pregunta}: reportes de respaldo inexistentes: "
                f"{', '.join(sorted(inexistentes))}."
            )
        if respaldos != encontrados:
            errores.append(
                f"{pregunta}: los reportes de respaldo no coinciden con los "
                f"{len(encontrados)} reportes contados."
            )
    return pendientes, errores


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--banco", type=Path, default=Path("pruebas/banco_preguntas.csv"))
    parser.add_argument("--fuentes", type=Path, default=Path("fuentes"))
    opciones = parser.parse_args(argumentos)
    try:
        pendientes, errores = verificar_banco(opciones.banco, opciones.fuentes)
        if pendientes:
            print(f"Banco incompleto: {len(pendientes)} campos pendientes.")
            for campo in pendientes:
                print(f"- {campo}")
        if errores:
            print(f"Errores de verificación: {len(errores)}.")
            for error in errores:
                print(f"- {error}")
            return 1
        if pendientes:
            print("No se validaron frecuencias incompletas; no es una aceptación.")
            return 2
        print("Banco completo; las 5 frecuencias coinciden con fuentes anonimizadas.")
        return 0
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
