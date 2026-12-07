"""Revisa citas, enlaces, páginas huérfanas y cobertura de reportes de una wiki."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from catalogos import (
    cargar_catalogo,
    clasificar_texto,
    nombre_archivo_motivo,
)
from comun import campo_canonico, leer_markdown, normalizar


RAIZ = Path(__file__).resolve().parents[1]
RUTA_CATALOGO_MOTIVOS = RAIZ / "config" / "catalogos" / "motivos.json"
REGEX_CITA = re.compile(r"\[(R-[A-Za-z0-9][A-Za-z0-9-]*)\]")
REGEX_ENLACE = re.compile(r"\[\[([^\]]+)\]\]")
ARCHIVOS_INFRAESTRUCTURA = {"index.md", "log.md", "SIMULADO.md"}
VALORES_AUSENTES = {"", "no registrado", "n/a", "na", "null", "none"}


def extraer_destino(enlace: str) -> str:
    destino = enlace.split("|", 1)[0].split("#", 1)[0].strip()
    if not destino:
        return ""
    return destino if destino.lower().endswith(".md") else destino + ".md"


def cargar_fuentes(fuentes: Path) -> tuple[set[str], dict[str, dict[str, str]]]:
    if not fuentes.is_dir():
        raise ValueError(f"No existe la carpeta de fuentes anonimizadas: {fuentes}")
    rutas = sorted(fuentes.rglob("R-*.md"))
    if not rutas:
        raise ValueError(f"No hay reportes R-*.md en {fuentes}.")
    existentes: set[str] = set()
    campos_por_reporte: dict[str, dict[str, str]] = {}
    for ruta in rutas:
        if not re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9-]*\.md", ruta.name):
            continue
        existentes.add(ruta.stem)
        campos: dict[str, str] = {}
        for etiqueta, valor in leer_markdown(ruta):
            campos[campo_canonico(etiqueta)] = valor.strip()
        campos_por_reporte[ruta.stem] = campos
    return existentes, campos_por_reporte


def leer_metadatos(contenido: str) -> dict[str, str]:
    lineas = contenido.splitlines()
    if not lineas or lineas[0].strip() != "---":
        return {}
    metadatos: dict[str, str] = {}
    for linea in lineas[1:]:
        if linea.strip() == "---":
            return metadatos
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            metadatos[clave.strip()] = valor.strip().strip("\"'")
    return {}


def analizar_mapeo_motivos(
    wiki: Path,
    rutas: list[Path],
    campos_por_reporte: dict[str, dict[str, str]],
    catalogo_motivos: dict[str, Any],
) -> dict[str, list[Any]]:
    esperadas: dict[str, dict[str, set[str]]] = {
        "falla": {},
        "frecuencia": {},
    }
    ids_por_archivo: dict[tuple[str, str], set[str]] = {}
    for reporte, campos in campos_por_reporte.items():
        motivo_original = campos.get("motivo", "").strip()
        if normalizar(motivo_original) in VALORES_AUSENTES:
            continue
        clasificacion = clasificar_texto(motivo_original, catalogo_motivos)
        motivo_id = clasificacion["motivo_id"]
        for tipo in esperadas:
            nombre_archivo = nombre_archivo_motivo(
                motivo_id,
                clasificacion["nombre"],
                tipo,
            )
            esperadas[tipo].setdefault(nombre_archivo, set()).add(reporte)
            ids_por_archivo.setdefault((tipo, nombre_archivo), set()).add(motivo_id)

    colisiones = sorted(
        (tipo, archivo, sorted(ids))
        for (tipo, archivo), ids in ids_por_archivo.items()
        if len(ids) > 1
    )
    paginas_faltantes: list[str] = []
    mapeos_invalidos: list[str] = []
    paginas_por_entidad: dict[tuple[str, str], list[str]] = {}
    catalogo_por_id = {
        item["id"]: item
        for item in catalogo_motivos["motivos"]
    }
    for tipo, paginas in esperadas.items():
        for nombre_archivo, reportes in paginas.items():
            ruta_relativa = nombre_archivo
            ruta = wiki / nombre_archivo
            if not ruta.is_file():
                paginas_faltantes.append(
                    f"{ruta_relativa} ({len(reportes)} reportes)"
                )
                continue
            contenido = ruta.read_text(encoding="utf-8")
            metadatos = leer_metadatos(contenido)
            motivo_id = metadatos.get("catalogo_id", "")
            esperado_id = sorted(ids_por_archivo[(tipo, nombre_archivo)])[0]
            if (
                metadatos.get("tipo") != tipo
                or motivo_id != esperado_id
                or motivo_id not in catalogo_por_id
            ):
                mapeos_invalidos.append(
                    f"{ruta_relativa}: tipo o catalogo_id no coincide con el "
                    "mapeo de las fuentes."
                )
            paginas_por_entidad.setdefault((tipo, esperado_id), []).append(
                ruta_relativa
            )

    for ruta in rutas:
        relativo = ruta.relative_to(wiki).as_posix()
        if not ruta.name.startswith(("falla-", "frecuencia-")):
            continue
        tipo = "falla" if ruta.name.startswith("falla-") else "frecuencia"
        contenido = ruta.read_text(encoding="utf-8")
        metadatos = leer_metadatos(contenido)
        motivo_id = metadatos.get("catalogo_id", "")
        motivo = catalogo_por_id.get(motivo_id)
        if motivo is None:
            mapeos_invalidos.append(
                f"{relativo}: catalogo_id ausente o inexistente."
            )
            continue
        esperado = nombre_archivo_motivo(
            motivo_id,
            motivo["nombre"],
            tipo,
        )
        if ruta.name != esperado:
            mapeos_invalidos.append(
                f"{relativo}: nombre no corresponde al ID canónico {motivo_id}."
            )
        paginas_por_entidad.setdefault((tipo, motivo_id), []).append(relativo)

    duplicadas = sorted(
        (tipo, motivo_id, sorted(set(nombres)))
        for (tipo, motivo_id), nombres in paginas_por_entidad.items()
        if len(set(nombres)) > 1
    )
    mapeos_invalidos.extend(
        f"{tipo}: catálogo {motivo_id} tiene varias páginas: {', '.join(nombres)}"
        for tipo, motivo_id, nombres in duplicadas
    )
    return {
        "colisiones_motivos": colisiones,
        "paginas_motivo_faltantes": sorted(set(paginas_faltantes)),
        "mapeos_motivos_invalidos": sorted(set(mapeos_invalidos)),
    }


def analizar_wiki(
    wiki: Path,
    fuentes: Path,
    catalogo_path: Path = RUTA_CATALOGO_MOTIVOS,
) -> dict[str, Any]:
    if not wiki.is_dir():
        raise ValueError(f"No existe la wiki: {wiki}")
    rutas = sorted(wiki.rglob("*.md"))
    if not rutas:
        raise ValueError(f"No hay páginas Markdown en {wiki}.")
    ids_fuente, campos_por_reporte = cargar_fuentes(fuentes)
    catalogo_motivos = cargar_catalogo(catalogo_path)
    enlaces_rotos: set[tuple[str, str]] = set()
    citas_inexistentes: set[tuple[str, str]] = set()
    paginas_sin_citas: set[str] = set()
    destinos_enlazados: set[str] = set()
    paginas_contenido: set[str] = set()

    for ruta in rutas:
        relativo = ruta.relative_to(wiki).as_posix()
        contenido = ruta.read_text(encoding="utf-8")
        for cita in REGEX_CITA.findall(contenido):
            if cita not in ids_fuente:
                citas_inexistentes.add((relativo, cita))
        if ruta.name not in ARCHIVOS_INFRAESTRUCTURA:
            paginas_contenido.add(relativo)
            if not REGEX_CITA.search(contenido):
                paginas_sin_citas.add(relativo)
        for enlace in REGEX_ENLACE.findall(contenido):
            destino = extraer_destino(enlace)
            if not destino:
                continue
            destino_resuelto = (ruta.parent / destino).resolve()
            raiz_resuelta = wiki.resolve()
            try:
                destino_relativo = destino_resuelto.relative_to(raiz_resuelta).as_posix()
            except ValueError:
                enlaces_rotos.add((relativo, enlace))
                continue
            if not destino_resuelto.is_file():
                enlaces_rotos.add((relativo, enlace))
            else:
                destinos_enlazados.add(destino_relativo)

    huerfanas = {
        pagina for pagina in paginas_contenido
        if pagina not in destinos_enlazados
    }
    reportes_sin_causa = sorted(
        reporte
        for reporte, campos in campos_por_reporte.items()
        if normalizar(campos.get("causa", "")) in VALORES_AUSENTES
    )
    reportes_sin_solucion = sorted(
        reporte
        for reporte, campos in campos_por_reporte.items()
        if all(
            normalizar(campos.get(clave, "")) in VALORES_AUSENTES
            for clave in ("procedimiento", "conclusion")
        )
    )
    mapeo_motivos = analizar_mapeo_motivos(
        wiki,
        rutas,
        campos_por_reporte,
        catalogo_motivos,
    )

    return {
        "wiki": wiki,
        "total_paginas": len(rutas),
        "enlaces_rotos": sorted(enlaces_rotos),
        "citas_inexistentes": sorted(citas_inexistentes),
        "paginas_sin_citas": sorted(paginas_sin_citas),
        "paginas_huerfanas": sorted(huerfanas),
        "reportes_sin_causa": reportes_sin_causa,
        "reportes_sin_solucion": reportes_sin_solucion,
        "simulada": (wiki / "SIMULADO.md").is_file(),
        **mapeo_motivos,
    }


def renderizar_informe(resultado: dict[str, Any]) -> str:
    lineas = [
        f"# Revisión de {resultado['wiki'].name}",
        "",
        f"- Modo: {'simulado' if resultado['simulada'] else 'no identificado'}",
        f"- Páginas Markdown revisadas: {resultado['total_paginas']}",
        f"- Enlaces rotos: {len(resultado['enlaces_rotos'])}",
        f"- Páginas sin citas: {len(resultado['paginas_sin_citas'])}",
        f"- Citas a reportes inexistentes: {len(resultado['citas_inexistentes'])}",
        f"- Páginas huérfanas: {len(resultado['paginas_huerfanas'])}",
        f"- Colisiones de motivos: {len(resultado['colisiones_motivos'])}",
        f"- Páginas canónicas de motivos faltantes: "
        f"{len(resultado['paginas_motivo_faltantes'])}",
        f"- Mapeos de motivos inválidos: "
        f"{len(resultado['mapeos_motivos_invalidos'])}",
        f"- Reportes sin causa explícita: {len(resultado['reportes_sin_causa'])}",
        f"- Reportes sin solución registrada: {len(resultado['reportes_sin_solucion'])}",
        "",
        "## Problemas estructurales",
        "",
    ]
    problemas = False
    for etiqueta, clave in (
        ("Enlaces rotos", "enlaces_rotos"),
        ("Páginas sin citas", "paginas_sin_citas"),
        ("Citas a reportes inexistentes", "citas_inexistentes"),
        ("Páginas huérfanas", "paginas_huerfanas"),
        ("Colisiones de motivos", "colisiones_motivos"),
        ("Páginas canónicas de motivos faltantes", "paginas_motivo_faltantes"),
        ("Mapeos de motivos inválidos", "mapeos_motivos_invalidos"),
    ):
        valores = resultado[clave]
        if valores:
            problemas = True
            lineas.append(f"### {etiqueta}")
            lineas.extend(f"- {valor}" for valor in valores)
            lineas.append("")
    if not problemas:
        lineas.append("Sin problemas estructurales detectados.")
        lineas.append("")
    lineas.extend([
        "## Reportes incompletos",
        "",
        "La causa se cuenta solo cuando existe un campo explícito `Causa`; no se infiere "
        "a partir de observaciones ni conclusiones.",
        "",
        "### Sin causa explícita",
        "",
    ])
    lineas.extend(
        f"- [{reporte}]" for reporte in resultado["reportes_sin_causa"]
    )
    if not resultado["reportes_sin_causa"]:
        lineas.append("- Ninguno.")
    lineas.extend(["", "### Sin procedimiento ni conclusión", ""])
    lineas.extend(
        f"- [{reporte}]" for reporte in resultado["reportes_sin_solucion"]
    )
    if not resultado["reportes_sin_solucion"]:
        lineas.append("- Ninguno.")
    lineas.append("")
    return "\n".join(lineas)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki", type=Path, required=True)
    parser.add_argument("--fuentes", type=Path, default=Path("fuentes"))
    parser.add_argument(
        "--catalogo-motivos",
        type=Path,
        default=RUTA_CATALOGO_MOTIVOS,
    )
    parser.add_argument("--informe", type=Path)
    opciones = parser.parse_args(argumentos)
    try:
        resultado = analizar_wiki(
            opciones.wiki,
            opciones.fuentes,
            opciones.catalogo_motivos,
        )
        informe = renderizar_informe(resultado)
        destino_informe = (
            opciones.informe
            if opciones.informe
            else Path("docs/revision") / f"{opciones.wiki.name}.md"
        )
        destino_informe.parent.mkdir(parents=True, exist_ok=True)
        destino_informe.write_text(informe, encoding="utf-8")
        print(informe, end="")
        problemas = (
            resultado["enlaces_rotos"]
            or resultado["citas_inexistentes"]
            or resultado["paginas_sin_citas"]
            or resultado["paginas_huerfanas"]
            or resultado["colisiones_motivos"]
            or resultado["paginas_motivo_faltantes"]
            or resultado["mapeos_motivos_invalidos"]
        )
        return 1 if problemas else 0
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
