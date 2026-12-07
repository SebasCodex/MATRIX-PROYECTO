"""Verifica enlaces Obsidian [[página]] dentro de las wikis."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


REGEX_ENLACE = re.compile(r"\[\[([^\]]+)\]\]")


def resolver_enlace(pagina: Path, wiki: Path, enlace: str) -> Path | None:
    destino = enlace.split("|", 1)[0].split("#", 1)[0].strip()
    if not destino:
        return None
    nombre = destino if destino.lower().endswith(".md") else destino + ".md"
    ruta = (pagina.parent / nombre).resolve()
    try:
        ruta.relative_to(wiki.resolve())
    except ValueError:
        return None
    return ruta


def verificar_wiki(wiki: Path) -> list[str]:
    if not wiki.is_dir():
        raise ValueError(f"No existe la wiki: {wiki}")
    problemas: list[str] = []
    for pagina in sorted(wiki.rglob("*.md")):
        contenido = pagina.read_text(encoding="utf-8")
        for enlace in REGEX_ENLACE.findall(contenido):
            destino = resolver_enlace(pagina, wiki, enlace)
            if destino is None or not destino.is_file():
                problemas.append(f"{pagina.relative_to(wiki).as_posix()}: [[{enlace}]]")
    return sorted(problemas)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--wiki",
        action="append",
        type=Path,
        default=[],
        help="Wiki a comprobar; puede repetirse.",
    )
    opciones = parser.parse_args(argumentos)
    wikis = opciones.wiki or [Path("wiki-claude"), Path("wiki-deepseek")]
    errores: list[str] = []
    try:
        total_enlaces = 0
        for wiki in wikis:
            problemas = verificar_wiki(wiki)
            for pagina in wiki.rglob("*.md"):
                contenido = pagina.read_text(encoding="utf-8")
                total_enlaces += len(REGEX_ENLACE.findall(contenido))
            if problemas:
                print(f"{wiki}: {len(problemas)} enlace(s) roto(s)")
                for problema in problemas:
                    print(f"- {problema}")
                errores.extend(problemas)
            else:
                print(f"{wiki}: 0 enlaces rotos")
        print(f"Enlaces comprobados: {total_enlaces}")
        return 1 if errores else 0
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
