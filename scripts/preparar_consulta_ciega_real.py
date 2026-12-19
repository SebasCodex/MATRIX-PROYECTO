
"""Prepara una evaluación ciega real con respuestas de Gemini."""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTA_SCRIPTS = RAIZ / "scripts"

if str(RUTA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(RUTA_SCRIPTS))


from banco_preguntas import (
    cargar_banco,
    campos_pendientes,
    separar_reportes_respaldo,
)

from preparar_consulta_ciega import (
    ids_de_fuentes,
    validar_citas,
)


PERFIL_REAL = "gemini"

COLUMNAS_RESPUESTAS = [
    "id",
    "respuesta",
    "modo",
    "perfil",
]

COLUMNAS_PRESENTACION_REAL = [
    "modo",
    "id",
    "categoria",
    "pregunta",
    "respuesta",
    "calificacion",
    "afirmaciones_inventadas",
    "citas_correctas",
    "citas_incorrectas",
    "comentario",
]


def cargar_respuestas(
    ruta: Path,
    ids_preguntas: set[str],
) -> dict[str, dict[str, str]]:
    """Carga y valida las respuestas reales de Gemini."""

    respuestas: dict[str, dict[str, str]] = {}

    with ruta.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as archivo:
        lector = csv.DictReader(archivo)

        if lector.fieldnames != COLUMNAS_RESPUESTAS:
            raise ValueError(
                "El CSV de Gemini debe contener exactamente "
                f"estas columnas: {COLUMNAS_RESPUESTAS}"
            )

        for fila in lector:
            id_pregunta = fila["id"].strip()
            respuesta = fila["respuesta"].strip()
            modo = fila["modo"].strip()
            perfil = fila["perfil"].strip()

            if not id_pregunta:
                raise ValueError(
                    "Se encontró una respuesta sin ID."
                )

            if id_pregunta in respuestas:
                raise ValueError(
                    f"ID de pregunta duplicado: {id_pregunta}"
                )

            if modo != "real":
                raise ValueError(
                    f"La respuesta {id_pregunta} no está en modo real."
                )

            if perfil != PERFIL_REAL:
                raise ValueError(
                    f"La respuesta {id_pregunta} no pertenece "
                    "al perfil gemini."
                )

            if not respuesta:
                raise ValueError(
                    f"La respuesta {id_pregunta} está vacía."
                )

            respuestas[id_pregunta] = fila

    if set(respuestas) != ids_preguntas:
        faltantes = sorted(ids_preguntas - set(respuestas))
        sobrantes = sorted(set(respuestas) - ids_preguntas)

        raise ValueError(
            "Los IDs de las respuestas no coinciden con el banco. "
            f"Faltantes: {faltantes}. "
            f"Sobrantes: {sobrantes}."
        )

    return respuestas


def preparar(
    banco_path: Path,
    gemini_path: Path,
    fuentes_path: Path,
    salida_path: Path,
) -> int:
    """Genera la presentación ciega de las respuestas reales."""

    banco_path = Path(banco_path)
    gemini_path = Path(gemini_path)
    fuentes_path = Path(fuentes_path)
    salida_path = Path(salida_path)

    if "resultados_privados" not in salida_path.parts:
        raise ValueError(
            "La presentación debe guardarse dentro "
            "de la carpeta resultados_privados."
        )

    if salida_path.exists():
        raise FileExistsError(
            f"El archivo ya existe y no será sobrescrito: {salida_path}"
        )

    preguntas = cargar_banco(banco_path)

    if len(preguntas) != 30:
        raise ValueError(
            "El banco debe contener exactamente 30 preguntas."
        )

    pendientes = campos_pendientes(preguntas)

    if pendientes:
        raise ValueError(
            f"El banco contiene campos pendientes: {pendientes}"
        )

    ids = {
        fila["id"]
        for fila in preguntas
    }

    if len(ids) != 30:
        raise ValueError(
            "El banco contiene IDs duplicados."
        )

    fuentes = ids_de_fuentes(fuentes_path)

    for pregunta in preguntas:
        id_pregunta = pregunta["id"]

        validar_citas(
            pregunta["respuesta_esperada"],
            fuentes,
            f"respuesta esperada de {id_pregunta}",
        )

        reportes = separar_reportes_respaldo(
            pregunta["reportes_respaldo"]
        )

        inexistentes = set(reportes) - fuentes

        if inexistentes:
            raise ValueError(
                f"La pregunta {id_pregunta} contiene reportes "
                f"de respaldo inexistentes: {sorted(inexistentes)}"
            )

    respuestas = cargar_respuestas(
        gemini_path,
        ids,
    )

    filas: list[dict[str, str]] = []

    for pregunta in preguntas:
        id_pregunta = pregunta["id"]
        respuesta = respuestas[id_pregunta]["respuesta"]

        validar_citas(
            respuesta,
            fuentes,
            f"Gemini/{id_pregunta}",
        )

        filas.append(
            {
                "modo": "real",
                "id": id_pregunta,
                "categoria": pregunta["categoria"],
                "pregunta": pregunta["pregunta"],
                "respuesta": respuesta,
                "calificacion": "",
                "afirmaciones_inventadas": "",
                "citas_correctas": "",
                "citas_incorrectas": "",
                "comentario": "",
            }
        )

    random.SystemRandom().shuffle(filas)

    salida_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # UTF-8 sin BOM para mantener los encabezados limpios.
    with salida_path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=COLUMNAS_PRESENTACION_REAL,
        )

        escritor.writeheader()
        escritor.writerows(filas)

    print(
        f"Presentación ciega real generada: {len(filas)} preguntas."
    )
    print("Proveedor evaluado: Gemini.")
    print("Las calificaciones humanas permanecen vacías.")
    print(f"Archivo: {salida_path}")

    return len(filas)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Prepara una evaluación ciega de respuestas reales de Gemini."
        )
    )

    parser.add_argument(
        "--banco",
        type=Path,
        default=RAIZ / "datos" / "banco_preguntas.csv",
    )

    parser.add_argument(
        "--gemini",
        type=Path,
        default=RAIZ / "resultados_privados"
        / "respuestas_gemini_real.csv",
    )

    parser.add_argument(
        "--fuentes",
        type=Path,
        default=RAIZ / "fuentes",
    )

    parser.add_argument(
        "--salida",
        type=Path,
        default=RAIZ / "resultados_privados"
        / "presentacion_gemini_real.csv",
    )

    args = parser.parse_args()

    try:
        preparar(
            args.banco,
            args.gemini,
            args.fuentes,
            args.salida,
        )

    except (
        OSError,
        ValueError,
        UnicodeError,
        csv.Error,
    ) as error:
        print(
            f"ERROR: {error}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
