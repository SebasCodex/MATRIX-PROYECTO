"""Regenera wiki-claude y wiki-deepseek solo desde fixtures sintéticos versionados."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ingesta import (
    actualizar_wiki,
    crear_paginas_simuladas,
    leer_fuentes,
)


def limpiar_markdown(wiki: Path) -> None:
    if not wiki.exists():
        wiki.mkdir(parents=True)
        return
    if "wiki-" not in wiki.name:
        raise ValueError("Solo se permite limpiar directorios llamados wiki-*.")
    for ruta in sorted(wiki.glob("*.md")):
        ruta.unlink()


def regenerar(
    fuentes: Path,
    salida_raiz: Path,
) -> tuple[int, list[str]]:
    partes = {parte.lower() for parte in fuentes.resolve().parts}
    if "datos_sinteticos" not in partes or "fuentes" not in partes:
        raise ValueError(
            "Solo se permiten fuentes bajo pruebas/datos_sinteticos/fuentes/."
        )
    reportes = leer_fuentes(fuentes)
    perfiles = ("claude-sim", "deepseek-sim")
    for perfil in perfiles:
        wiki = salida_raiz / ("wiki-claude" if perfil == "claude-sim" else "wiki-deepseek")
        limpiar_markdown(wiki)
        paginas = crear_paginas_simuladas(reportes, reportes, perfil, "simulado")
        actualizar_wiki(
            wiki,
            perfil,
            "simulado",
            1,
            paginas,
            (
                "simulado; lote 001; perfil "
                f"{perfil}; versión simulado; reportes "
                f"{', '.join(reporte['id'] for reporte in reportes)}"
            ),
            simulado=True,
        )
    print(
        f"Wikis sintéticas regeneradas: {len(reportes)} reportes; "
        f"perfiles={','.join(perfiles)}."
    )
    return len(reportes), list(perfiles)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fuentes",
        type=Path,
        default=Path("pruebas/datos_sinteticos/fuentes"),
    )
    parser.add_argument("--salida-raiz", type=Path, default=Path("."))
    opciones = parser.parse_args(argumentos)
    try:
        cantidad, perfiles = regenerar(opciones.fuentes, opciones.salida_raiz)
        print(
            f"Resultado: reportes={cantidad}; "
            f"perfiles={','.join(perfiles)}; modo=simulado."
        )
        return 0
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
