"""Importa reportes Markdown anonimizados a Supabase."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
TABLA = "reportes_matrix"
ORIGEN = "real_anonimizado"
TAMANO_LOTE = 100


def cargar_reportes(directorio: Path) -> list[dict[str, str]]:
    if not directorio.is_dir():
        raise ValueError(f"No existe el directorio de fuentes: {directorio}")

    reportes = []
    ids_vistos = set()

    for archivo in sorted(directorio.glob("R-*.md")):
        reporte_id = archivo.stem

        if not re.fullmatch(r"R-[A-Za-z0-9_-]+", reporte_id):
            raise ValueError(f"Nombre de reporte no válido: {archivo.name}")

        if reporte_id in ids_vistos:
            raise ValueError(f"ID repetido: {reporte_id}")

        contenido = archivo.read_text(encoding="utf-8").strip()

        if not contenido:
            raise ValueError(f"Reporte vacío: {archivo.name}")

        ids_vistos.add(reporte_id)
        reportes.append({
            "reporte_id": reporte_id,
            "origen": ORIGEN,
            "contenido": contenido,
        })

    if not reportes:
        raise ValueError("No se encontraron archivos R-*.md.")

    return reportes


def obtener_ids_existentes(cliente) -> set[str]:
    existentes = set()
    inicio = 0

    while True:
        respuesta = (
            cliente.table(TABLA)
            .select("reporte_id")
            .range(inicio, inicio + 999)
            .execute()
        )

        filas = respuesta.data or []
        existentes.update(fila["reporte_id"] for fila in filas)

        if len(filas) < 1000:
            break

        inicio += 1000

    return existentes


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Importa reportes anonimizados a Supabase."
    )
    parser.add_argument(
        "--fuentes",
        type=Path,
        default=Path("fuentes"),
        help="Directorio con los Markdown anonimizados.",
    )
    parser.add_argument(
        "--confirmar",
        action="store_true",
        help="Confirma la inserción real en Supabase.",
    )
    opciones = parser.parse_args()

    try:
        dotenv_path = RAIZ_PROYECTO / ".env"
        load_dotenv(dotenv_path=dotenv_path, override=True)

        url = os.getenv("SUPABASE_URL")
        clave = os.getenv("SUPABASE_SECRET_KEY")

        if not url or not clave:
            raise ValueError(
                "Faltan SUPABASE_URL o SUPABASE_SECRET_KEY en el .env."
            )

        reportes = cargar_reportes(opciones.fuentes)
        print(f"Reportes anonimizados encontrados: {len(reportes)}")

        cliente = create_client(url, clave)
        existentes = obtener_ids_existentes(cliente)

        pendientes = [
            reporte for reporte in reportes
            if reporte["reporte_id"] not in existentes
        ]

        print(f"Reportes que ya existen: {len(reportes) - len(pendientes)}")
        print(f"Reportes pendientes de insertar: {len(pendientes)}")

        if not opciones.confirmar:
            print("MODO PRUEBA: no se insertó ningún registro.")
            print("Para importar, vuelve a ejecutar con --confirmar.")
            return 0

        insertados = 0

        for inicio in range(0, len(pendientes), TAMANO_LOTE):
            lote = pendientes[inicio:inicio + TAMANO_LOTE]
            cliente.table(TABLA).insert(lote).execute()
            insertados += len(lote)
            print(f"Lote completado: {insertados}/{len(pendientes)}")

        print(f"Importación terminada. Nuevos registros: {insertados}")
        print(f"Registros omitidos por existir previamente: {len(reportes) - len(pendientes)}")
        return 0

    except Exception as error:
        print(f"Error durante la importación: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
