
"""Resume una evaluación humana real de respuestas de Gemini."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTA_SCRIPTS = RAIZ / "scripts"

if str(RUTA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(RUTA_SCRIPTS))


from preparar_consulta_ciega_real import COLUMNAS_PRESENTACION_REAL


CALIFICACIONES = {"Acierto", "Sirve", "No sirve"}
REGEX_CITA = re.compile(r"\[(R-\d{6})\]")


def entero_no_negativo(valor: str, campo: str) -> int:
    try:
        numero = int(valor)
    except (ValueError, TypeError) as error:
        raise ValueError(
            f"{campo}: debe ser un entero."
        ) from error

    if numero < 0:
        raise ValueError(
            f"{campo}: no puede ser negativo."
        )

    return numero


def resumir(
    presentacion_path: Path,
    fuentes_path: Path,
) -> list[dict[str, str | int]]:
    """Valida y resume las calificaciones humanas de Gemini."""

    presentacion_path = Path(presentacion_path)
    fuentes_path = Path(fuentes_path)

    with presentacion_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as archivo:
        lector = csv.DictReader(archivo)

        if lector.fieldnames != COLUMNAS_PRESENTACION_REAL:
            raise ValueError(
                "Encabezado de presentación real incompatible."
            )

        filas = list(lector)

    if len(filas) != 30:
        raise ValueError(
            "Se requieren exactamente 30 preguntas calificadas."
        )

    ids = [fila["id"] for fila in filas]

    if len(set(ids)) != 30:
        raise ValueError(
            "La presentación contiene IDs duplicados."
        )

    ids_fuente = {
        ruta.stem
        for ruta in fuentes_path.rglob("R-*.md")
        if re.fullmatch(r"R-\d{6}\.md", ruta.name)
    }

    # Primera pasada: comprobar los conteos de citas
    # cuando el evaluador ya haya rellenado esos campos.
    conteos_citas: dict[str, tuple[int, int]] = {}

    for fila in filas:
        id_pregunta = fila["id"]

        if fila["modo"] != "real":
            raise ValueError(
                f"{id_pregunta}: se requiere modo=real."
            )

        campo_correctas = fila["citas_correctas"].strip()
        campo_incorrectas = fila["citas_incorrectas"].strip()

        # Si ambos están vacíos, la fila aún no fue revisada.
        if not campo_correctas and not campo_incorrectas:
            continue

        citas = REGEX_CITA.findall(fila["respuesta"])

        correctas = len({
            cita
            for cita in citas
            if cita in ids_fuente
        })

        incorrectas = len({
            cita
            for cita in citas
            if cita not in ids_fuente
        })

        valor_correctas = entero_no_negativo(
            campo_correctas,
            f"{id_pregunta}.citas_correctas",
        )

        valor_incorrectas = entero_no_negativo(
            campo_incorrectas,
            f"{id_pregunta}.citas_incorrectas",
        )

        if (
            valor_correctas != correctas
            or valor_incorrectas != incorrectas
        ):
            raise ValueError(
                f"{id_pregunta}: conteo humano de citas no coincide "
                "con las citas detectadas en la respuesta."
            )

        conteos_citas[id_pregunta] = (
            correctas,
            incorrectas,
        )

    # Segunda pasada: exigir la evaluación humana completa.
    conteos = {
        "Acierto": 0,
        "Sirve": 0,
        "No sirve": 0,
        "inventadas": 0,
        "correctas": 0,
        "incorrectas": 0,
    }

    for fila in filas:
        id_pregunta = fila["id"]

        calificacion = fila["calificacion"].strip()

        if calificacion not in CALIFICACIONES:
            raise ValueError(
                f"{id_pregunta}: calificacion debe ser "
                "Acierto, Sirve o No sirve."
            )

        inventadas = entero_no_negativo(
            fila["afirmaciones_inventadas"],
            f"{id_pregunta}.afirmaciones_inventadas",
        )

        if id_pregunta not in conteos_citas:
            raise ValueError(
                f"{id_pregunta}: faltan los conteos humanos de citas."
            )

        correctas, incorrectas = conteos_citas[id_pregunta]

        conteos[calificacion] += 1
        conteos["inventadas"] += inventadas
        conteos["correctas"] += correctas
        conteos["incorrectas"] += incorrectas

    return [
        {
            "perfil": "gemini",
            **conteos,
        }
    ]


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--presentacion",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--fuentes",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--salida",
        type=Path,
        required=True,
    )

    opciones = parser.parse_args(argumentos)

    try:
        filas = resumir(
            opciones.presentacion,
            opciones.fuentes,
        )

        opciones.salida.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        lineas = [
            "# Resultado de evaluación real de Gemini",
            "",
            "| Perfil | Acierto | Sirve | No sirve | Inventadas | Citas correctas | Citas incorrectas |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]

        lineas.extend(
            f"| {fila['perfil']} | {fila['Acierto']} | "
            f"{fila['Sirve']} | {fila['No sirve']} | "
            f"{fila['inventadas']} | {fila['correctas']} | "
            f"{fila['incorrectas']} |"
            for fila in filas
        )

        opciones.salida.write_text(
            "\n".join(lineas) + "\n",
            encoding="utf-8",
        )

        print(
            f"Resumen humano guardado en: {opciones.salida}"
        )

        return 0

    except (
        OSError,
        ValueError,
        UnicodeError,
        csv.Error,
    ) as error:
        print(
            f"Error: {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
