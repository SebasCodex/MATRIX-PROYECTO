"""Descarga reportes anonimizados de Supabase en modo de solo lectura."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

RAIZ = Path(__file__).resolve().parents[1]
TABLA = "reportes_matrix"
TAMANO_PAGINA = 500


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--salida",
        type=Path,
        default=Path("pruebas/entrada_supabase_real"),
    )
    opciones = parser.parse_args()

    try:
        load_dotenv(RAIZ / ".env", override=True)

        url = os.getenv("SUPABASE_URL")
        clave = os.getenv("SUPABASE_SECRET_KEY")

        if not url or not clave:
            raise ValueError("Faltan las credenciales de Supabase en .env.")

        cliente = create_client(url, clave)
        reportes = []
        inicio = 0

        while True:
            respuesta = (
                cliente.table(TABLA)
                .select("reporte_id,origen,contenido")
                .order("reporte_id")
                .range(inicio, inicio + TAMANO_PAGINA - 1)
                .execute()
            )

            filas = respuesta.data or []
            reportes.extend(filas)

            print(f"Leídos: {len(reportes)} reportes")

            if len(filas) < TAMANO_PAGINA:
                break

            inicio += TAMANO_PAGINA

        if not reportes:
            raise ValueError("Supabase no devolvió reportes.")

        ids = set()
        opciones.salida.mkdir(parents=True, exist_ok=True)

        for reporte in reportes:
            identificador = str(reporte.get("reporte_id", "")).strip()
            contenido = reporte.get("contenido")

            if not re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9_-]*", identificador):
                raise ValueError(f"ID de reporte inválido: {identificador}")

            if identificador in ids:
                raise ValueError(f"ID duplicado: {identificador}")

            if not isinstance(contenido, str) or not contenido.strip():
                raise ValueError(f"Contenido vacío: {identificador}")

            ids.add(identificador)

        for reporte in reportes:
            identificador = reporte["reporte_id"]
            ruta = opciones.salida / f"{identificador}.md"
            ruta.write_text(reporte["contenido"].strip() + "\n", encoding="utf-8")

        print("\nDESCARGA COMPLETADA")
        print(f"Reportes descargados: {len(reportes)}")
        print(f"Directorio: {opciones.salida.resolve()}")
        print("Supabase: solo lectura.")

        return 0

    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
