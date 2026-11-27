"""Comprueba que las instrucciones de ingesta de ambos proveedores sean idénticas."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def verificar(esquema: Path) -> int:
    claude = esquema / "CLAUDE.md"
    agents = esquema / "AGENTS.md"
    faltantes = [ruta.name for ruta in (claude, agents) if not ruta.is_file()]
    if faltantes:
        print(
            "Faltan archivos de esquema: " + ", ".join(faltantes),
            file=sys.stderr,
        )
        return 1
    contenido_claude = claude.read_bytes()
    contenido_agents = agents.read_bytes()
    if contenido_claude != contenido_agents:
        print("Error: CLAUDE.md y AGENTS.md no son idénticos.", file=sys.stderr)
        return 1
    print("Esquema válido: CLAUDE.md y AGENTS.md son idénticos.")
    return 0


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--esquema", type=Path, default=Path("esquema"))
    opciones = parser.parse_args(argumentos)
    try:
        return verificar(opciones.esquema)
    except OSError as error:
        print(f"Error al leer el esquema: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
