"""Prepara una consulta ciega humana con respuestas reales aportadas por archivos locales."""

from __future__ import annotations

import argparse
import csv
import random
import re
import sys
from pathlib import Path

from banco_preguntas import cargar_banco
from preparar_consulta_ciega import COLUMNAS_CLAVE, COLUMNAS_RESPUESTAS, ids_de_fuentes, validar_citas


COLUMNAS_PRESENTACION_REAL = [
    "modo",
    "id",
    "categoria",
    "pregunta",
    "respuesta_A",
    "respuesta_B",
    "calificacion_A",
    "calificacion_B",
    "afirmaciones_inventadas_A",
    "afirmaciones_inventadas_B",
    "citas_correctas_A",
    "citas_correctas_B",
    "citas_incorrectas_A",
    "citas_incorrectas_B",
    "comentario",
]


def cargar_respuestas(ruta: Path, perfil: str, ids: set[str]) -> dict[str, str]:
    with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != COLUMNAS_RESPUESTAS:
            raise ValueError(f"{ruta}: encabezado incompatible.")
        filas = list(lector)
    resultado: dict[str, str] = {}
    for fila in filas:
        if fila["modo"] != "real" or fila["perfil"] != perfil:
            raise ValueError(f"{ruta}: se requieren modo=real y perfil={perfil}.")
        if fila["id"] in resultado:
            raise ValueError(f"{ruta}: ID duplicado {fila['id']}.")
        if not fila["respuesta"].strip():
            raise ValueError(f"{ruta}/{fila['id']}: respuesta vacía.")
        resultado[fila["id"]] = fila["respuesta"].strip()
    if set(resultado) != ids:
        raise ValueError("Las respuestas no coinciden exactamente con las 30 preguntas.")
    return resultado


def preparar(
    banco_path: Path,
    claude_path: Path,
    deepseek_path: Path,
    fuentes_path: Path,
    salida_path: Path,
    clave_path: Path,
) -> None:
    banco = cargar_banco(banco_path)
    if any(fila["origen"] != "tecnico" for fila in banco):
        raise ValueError("El banco real debe tener origen=tecnico en sus 30 filas.")
    ids = {fila["id"] for fila in banco}
    fuentes = ids_de_fuentes(fuentes_path)
    respuestas = {
        "claude": cargar_respuestas(claude_path, "claude", ids),
        "deepseek": cargar_respuestas(deepseek_path, "deepseek", ids),
    }
    for perfil, por_id in respuestas.items():
        for id_pregunta, respuesta in por_id.items():
            validar_citas(respuesta, fuentes, f"{perfil}/{id_pregunta}")
    if "datos_privados" not in {parte.lower() for parte in clave_path.resolve().parts}:
        raise ValueError("La clave debe quedar dentro de datos_privados/.")
    if "resultados_privados" not in {parte.lower() for parte in salida_path.resolve().parts}:
        raise ValueError("La presentación debe quedar dentro de resultados_privados/.")
    if salida_path.exists() or clave_path.exists():
        raise FileExistsError("La presentación o la clave ya existen.")

    azar = random.SystemRandom()
    orden = list(banco)
    azar.shuffle(orden)
    claude_en_a = [True] * 15 + [False] * 15
    azar.shuffle(claude_en_a)
    presentacion: list[dict[str, str]] = []
    clave: list[dict[str, str]] = []
    for fila, en_a in zip(orden, claude_en_a):
        perfil_a, perfil_b = ("claude", "deepseek") if en_a else ("deepseek", "claude")
        presentacion.append({
            "modo": "real",
            "id": fila["id"],
            "categoria": fila["categoria"],
            "pregunta": fila["pregunta"],
            "respuesta_A": respuestas[perfil_a][fila["id"]],
            "respuesta_B": respuestas[perfil_b][fila["id"]],
            "calificacion_A": "",
            "calificacion_B": "",
            "afirmaciones_inventadas_A": "",
            "afirmaciones_inventadas_B": "",
            "citas_correctas_A": "",
            "citas_correctas_B": "",
            "citas_incorrectas_A": "",
            "citas_incorrectas_B": "",
            "comentario": "",
        })
        clave.append({
            "modo": "real",
            "id": fila["id"],
            "perfil_A": perfil_a,
            "perfil_B": perfil_b,
        })
    salida_path.parent.mkdir(parents=True, exist_ok=True)
    clave_path.parent.mkdir(parents=True, exist_ok=True)
    for ruta, columnas, filas in (
        (salida_path, COLUMNAS_PRESENTACION_REAL, presentacion),
        (clave_path, COLUMNAS_CLAVE, clave),
    ):
        with ruta.open("x", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=columnas)
            escritor.writeheader()
            escritor.writerows(filas)
    print("Presentación real creada: 30 preguntas; clave oculta en datos_privados/.")


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--banco", type=Path, required=True)
    parser.add_argument("--claude", type=Path, required=True)
    parser.add_argument("--deepseek", type=Path, required=True)
    parser.add_argument("--fuentes", type=Path, required=True)
    parser.add_argument("--salida", type=Path, default=Path("resultados_privados/presentacion_real.csv"))
    parser.add_argument("--clave", type=Path, default=Path("datos_privados/asignacion_real.csv"))
    opciones = parser.parse_args(argumentos)
    try:
        preparar(
            opciones.banco,
            opciones.claude,
            opciones.deepseek,
            opciones.fuentes,
            opciones.salida,
            opciones.clave,
        )
        return 0
    except (OSError, ValueError, UnicodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
