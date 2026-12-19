
"""Prepara una hoja de evaluación individual con respuestas existentes, sin llamar modelos."""

from __future__ import annotations

import argparse
import csv
import random
import re
import sys
from pathlib import Path

from banco_preguntas import (
    cargar_banco,
    campos_pendientes,
    separar_reportes_respaldo,
)


COLUMNAS_RESPUESTAS = ["id", "respuesta", "modo", "perfil"]

COLUMNAS_PRESENTACION = [
    "modo",
    "id",
    "categoria",
    "pregunta",
    "respuesta",
    "calificacion",
    "afirmaciones_inventadas",
    "comentario",
]

REGEX_CITA = re.compile(r"\[(R-\d{6})\]")
REGEX_PROVEEDOR = re.compile(
    r"\b(?:gemini|gemini-sim|claude|deepseek)(?:-[\w.-]+)?\b",
    re.IGNORECASE,
)

PERFIL = "gemini-sim"


def ids_de_fuentes(directorio: Path) -> set[str]:
    if not directorio.is_dir():
        raise ValueError(
            f"No existe el directorio de fuentes anonimizadas: {directorio}"
        )

    if "fuentes" not in {
        parte.lower() for parte in directorio.resolve().parts
    }:
        raise ValueError(
            "Solo se permite leer fuentes dentro de una carpeta llamada fuentes/."
        )

    ids = {
        ruta.stem
        for ruta in directorio.rglob("R-*.md")
        if re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9-]*\.md", ruta.name)
    }

    if not ids:
        raise ValueError(f"No hay fuentes R-*.md en {directorio}.")

    return ids


def cargar_respuestas(
    ruta: Path,
    ids_esperados: set[str],
    perfil_esperado: str = PERFIL,
) -> dict[str, str]:
    if not ruta.is_file():
        raise ValueError(f"No existe archivo de respuestas: {ruta}")

    with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)

        if lector.fieldnames != COLUMNAS_RESPUESTAS:
            raise ValueError(
                f"{ruta}: columnas esperadas: "
                f"{', '.join(COLUMNAS_RESPUESTAS)}."
            )

        filas = list(lector)

    respuestas: dict[str, str] = {}

    for fila in filas:
        pregunta = fila["id"].strip()

        if not pregunta:
            raise ValueError(f"{ruta}: existe una fila sin ID.")

        if pregunta in respuestas:
            raise ValueError(f"{ruta}: ID duplicado {pregunta}.")

        respuesta = fila["respuesta"].strip()

        if not respuesta:
            raise ValueError(f"{ruta}: falta respuesta para {pregunta}.")

        if fila["modo"].strip() != "simulado":
            raise ValueError(
                f"{ruta}/{pregunta}: solo se aceptan respuestas modo=simulado."
            )

        if fila["perfil"].strip() != perfil_esperado:
            raise ValueError(
                f"{ruta}/{pregunta}: se esperaba perfil={perfil_esperado}."
            )

        respuestas[pregunta] = respuesta

    if set(respuestas) != ids_esperados:
        faltantes = sorted(ids_esperados - respuestas.keys())
        extras = sorted(respuestas.keys() - ids_esperados)

        raise ValueError(
            f"{ruta}: conjunto de preguntas distinto; "
            f"faltantes={faltantes}, extras={extras}."
        )

    return respuestas


def validar_citas(
    respuesta: str,
    ids_fuente: set[str],
    etiqueta: str,
) -> int:
    citas = REGEX_CITA.findall(respuesta)

    if not citas:
        raise ValueError(
            f"{etiqueta}: la respuesta no incluye citas [R-######]."
        )

    inexistentes = sorted(set(citas) - ids_fuente)

    if inexistentes:
        raise ValueError(
            f"{etiqueta}: citas a reportes inexistentes: "
            f"{', '.join(inexistentes)}."
        )

    return len(citas)


def escribir_csv_nuevo(
    ruta: Path,
    columnas: list[str],
    filas: list[dict[str, str]],
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)

    with ruta.open("x", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)


def preparar(
    banco_path: Path,
    respuestas_gemini_path: Path,
    fuentes_path: Path,
    salida_path: Path,
    generador: random.Random | random.SystemRandom | None = None,
) -> tuple[int, int]:
    banco = cargar_banco(banco_path)

    if any(fila["origen"] != "sintetico" for fila in banco):
        raise ValueError(
            "La evaluación simulada requiere un banco separado "
            "con origen=sintetico."
        )

    pendientes = campos_pendientes(banco)

    if pendientes:
        raise ValueError(
            "El banco requiere contenido del técnico antes de la evaluación: "
            + ", ".join(pendientes)
        )

    ids_preguntas = {fila["id"] for fila in banco}

    if len(ids_preguntas) != len(banco):
        raise ValueError("El banco contiene IDs de preguntas duplicados.")

    ids_fuente = ids_de_fuentes(fuentes_path)

    for fila in banco:
        respaldos = separar_reportes_respaldo(
            fila["reportes_respaldo"]
        )

        if respaldos - ids_fuente:
            raise ValueError(
                f"{fila['id']}: reportes de respaldo inexistentes: "
                + ", ".join(sorted(respaldos - ids_fuente))
            )

    respuestas = cargar_respuestas(
        respuestas_gemini_path,
        ids_preguntas,
        PERFIL,
    )

    total_citas = 0

    for pregunta, respuesta in respuestas.items():
        if REGEX_PROVEEDOR.search(respuesta):
            raise ValueError(
                f"{PERFIL}/{pregunta}: la respuesta identifica un proveedor "
                "y rompe el cegamiento."
            )

        total_citas += validar_citas(
            respuesta,
            ids_fuente,
            f"{PERFIL}/{pregunta}",
        )

    if "resultados_privados" not in {
        parte.lower() for parte in salida_path.resolve().parts
    }:
        raise ValueError(
            "La presentación debe guardarse dentro de resultados_privados/."
        )

    if salida_path.exists():
        raise FileExistsError(
            "La presentación ya existe; use una ruta nueva para "
            "no reemplazar una evaluación anterior."
        )

    azar = generador or random.SystemRandom()
    orden = list(banco)
    azar.shuffle(orden)

    presentacion: list[dict[str, str]] = []

    for fila in orden:
        id_pregunta = fila["id"]

        presentacion.append({
            "modo": "simulado",
            "id": id_pregunta,
            "categoria": fila["categoria"],
            "pregunta": fila["pregunta"],
            "respuesta": respuestas[id_pregunta],
            "calificacion": "",
            "afirmaciones_inventadas": "",
            "comentario": "",
        })

    try:
        escribir_csv_nuevo(
            salida_path,
            COLUMNAS_PRESENTACION,
            presentacion,
        )
    except Exception:
        if salida_path.is_file():
            salida_path.unlink()
        raise

    print(
        f"Hoja de evaluación creada: {len(presentacion)} preguntas; "
        f"{total_citas} citas con formato válido y reportes existentes."
    )
    print("Se utilizó una única respuesta por pregunta.")
    print("Las respuestas son sintéticas por reglas; no fueron generadas "
          "por la API de Gemini ni se llamó a modelos.")

    return len(presentacion), total_citas


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--banco",
        type=Path,
        default=Path("pruebas/banco_preguntas.csv"),
    )

    parser.add_argument(
        "--gemini-sim",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--fuentes",
        type=Path,
        default=Path("pruebas/datos_sinteticos/fuentes"),
    )

    parser.add_argument(
        "--salida",
        type=Path,
        default=Path("resultados_privados/evaluacion_gemini.csv"),
    )

    opciones = parser.parse_args(argumentos)

    try:
        preparar(
            opciones.banco,
            opciones.gemini_sim,
            opciones.fuentes,
            opciones.salida,
        )
        return 0

    except (OSError, ValueError, UnicodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
