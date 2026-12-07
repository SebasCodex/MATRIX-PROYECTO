"""Genera la guía de diagnóstico por línea a partir de fichas y fuentes reales."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from .comun import campo_canonico, leer_markdown, normalizar
except ImportError:
    from comun import campo_canonico, leer_markdown, normalizar


LINEAS = (
    ("Ecosolvente", ("ecosolvente", "eco solvente")),
    ("Sublimación", ("subli", "sublim")),
    ("Láser", ("laser", "láser")),
    ("UV", ("uv",)),
    ("DTF", ("dtf",)),
)

REGLAS_CAUSA = (
    ("CAU-01", ("cabezal seco", "cabezal reseco", "sin tinta por desuso")),
    ("CAU-02", ("damper", "filtro")),
    (
        "CAU-03",
        ("tinta de terceros", "tinta no original", "tinta contaminada", "tinta con sedimento"),
    ),
    (
        "CAU-04",
        ("falla electrica", "falla eléctrica", "voltaje", "corto circuito", "problema electrico"),
    ),
    ("CAU-05", ("operador", "manipulacion", "manipulación")),
    ("CAU-06", ("desgaste",)),
    ("CAU-07", ("fabrica", "fábrica")),
)

RESULTADOS_OK = {"Resuelto"}
RESULTADOS_NO = {"No resuelto"}


@dataclass
class Caso:
    reporte: str
    linea: str
    motivo_id: str
    causa_id: str
    resultado: str
    acciones: str
    conclusion: str
    repuestos: str


def _campo(texto: str, nombre: str) -> str:
    match = re.search(rf"- {re.escape(nombre)}: (.*)", texto)
    return match.group(1).strip() if match else ""


def leer_ficha(ruta: Path) -> dict[str, str]:
    texto = ruta.read_text(encoding="utf-8")
    return {
        "reporte": _campo(texto, "reporte_id") or ruta.stem,
        "motivo_id": _campo(texto, "motivo_id"),
        "causa_id": _campo(texto, "causa_id"),
        "acciones": _campo(texto, "acciones"),
        "resultado": _campo(texto, "resultado"),
        "repuestos": _campo(texto, "repuestos_usados"),
    }


def leer_fuente(ruta: Path) -> dict[str, str]:
    campos: dict[str, str] = {}
    for etiqueta, valor in leer_markdown(ruta):
        campos[campo_canonico(etiqueta)] = valor.strip()
    return campos


def linea_de_modelo(modelo: str) -> str | None:
    texto = normalizar(modelo)
    if not texto:
        return None
    for linea, claves in LINEAS:
        if any(clave in texto for clave in claves):
            return linea
    return None


def inferir_causa(acciones: str, conclusion: str) -> str:
    texto = normalizar(f"{acciones} {conclusion}")
    for causa_id, claves in REGLAS_CAUSA:
        if any(re.search(r"(?<!\w)" + re.escape(clave) + r"(?!\w)", texto) for clave in claves):
            return causa_id
    return "no registrado"


def cargar_casos(fichas: Path, fuentes: Path) -> tuple[list[Caso], Counter[str]]:
    casos: list[Caso] = []
    descartes: Counter[str] = Counter()
    for ruta in sorted(fichas.glob("*.md")):
        ficha = leer_ficha(ruta)
        fuente = fuentes / f"{ruta.stem}.md"
        if not fuente.is_file():
            descartes["sin_fuente"] += 1
            continue
        campos = leer_fuente(fuente)
        linea = linea_de_modelo(campos.get("modelo", ""))
        if linea is None:
            descartes["sin_linea"] += 1
            continue
        causa = ficha["causa_id"]
        if causa == "no registrado":
            causa = inferir_causa(ficha["acciones"], campos.get("conclusion", ""))
        casos.append(Caso(
            reporte=ficha["reporte"],
            linea=linea,
            motivo_id=ficha["motivo_id"],
            causa_id=causa,
            resultado=ficha["resultado"],
            acciones=ficha["acciones"],
            conclusion=campos.get("conclusion", ""),
            repuestos=ficha["repuestos"],
        ))
    return casos, descartes


def _etiqueta_motivo(motivo_id: str, nombres: dict[str, str]) -> str:
    if motivo_id == "no registrado":
        return "Sin motivo registrado"
    if motivo_id == "MOT-31":
        return "Otro (sin clasificar)"
    return nombres.get(motivo_id, motivo_id)


def _agrupar(casos: list[Caso], clave) -> dict[str, list[Caso]]:
    grupos: dict[str, list[Caso]] = defaultdict(list)
    for caso in casos:
        valor = clave(caso)
        if valor:
            grupos[valor].append(caso)
    return grupos


def _citas(casos: list[Caso]) -> str:
    return ", ".join(f"[{caso.reporte}]" for caso in casos)


def _top_grupos(
    casos: list[Caso],
    clave,
    limite: int = 5,
) -> list[tuple[str, list[Caso]]]:
    grupos = _agrupar(casos, clave)
    ordenados = sorted(
        grupos.items(),
        key=lambda item: (-len(item[1]), item[0]),
    )
    return ordenados[:limite]


def _pasos(casos: list[Caso], resultados: set[str], limite: int = 5) -> list[tuple[str, list[Caso]]]:
    filtrados = [caso for caso in casos if caso.resultado in resultados and caso.acciones != "no registrado"]
    grupos: dict[str, list[Caso]] = defaultdict(list)
    for caso in filtrados:
        grupos[normalizar(caso.acciones)].append(caso)
    ordenados = sorted(grupos.items(), key=lambda item: (-len(item[1]), item[0]))
    return [(grupo[0].acciones, grupo) for _, grupo in ordenados[:limite]]


def agrupar_por_linea(casos: list[Caso], nombres: dict[str, str]) -> dict[str, Any]:
    por_linea: dict[str, Any] = {}
    for linea, _ in LINEAS:
        del_linea = [caso for caso in casos if caso.linea == linea]
        sintomas = [
            (
                _etiqueta_motivo(motivo_id, nombres),
                grupo,
            )
            for motivo_id, grupo in _top_grupos(
                del_linea,
                lambda caso: caso.motivo_id,
            )
        ]
        causas = [
            (causa_id, grupo)
            for causa_id, grupo in _top_grupos(
                [caso for caso in del_linea if caso.causa_id != "no registrado"],
                lambda caso: caso.causa_id,
            )
        ]
        repuestos = [
            (grupo[0].repuestos, grupo)
            for _, grupo in _top_grupos(
                [caso for caso in del_linea if caso.repuestos != "no registrado"],
                lambda caso: normalizar(caso.repuestos),
            )
        ]
        por_linea[linea] = {
            "casos": len(del_linea),
            "sintomas": sintomas,
            "causas": causas,
            "pasos_ok": _pasos(del_linea, RESULTADOS_OK),
            "pasos_no": _pasos(del_linea, RESULTADOS_NO),
            "repuestos": repuestos,
        }
    return por_linea


def renderizar(resumen: dict[str, Any], descartes: Counter[str]) -> str:
    lineas = [
        "# Guía de diagnóstico por línea",
        "",
        "> Nivel: **frecuente**. Cada afirmación sale de fichas reales anonimizadas y se cita con su reporte.",
        "> Las páginas pasan a nivel **estándar** solo después de la validación de Héctor.",
        "",
        "## Método",
        "",
        "- Los síntomas y las frecuencias se calculan desde las fichas y sus motivos.",
        "- Las causas se toman de la ficha o de una mención explícita en la conclusión; si no hay evidencia, quedan como `no registrado`.",
        "- Los pasos se separan por resultado: `Resuelto` y `No resuelto`.",
        "- Ningún número se escribe a mano: se regenera con `scripts/guia_lineas.py`.",
        "",
    ]
    if descartes:
        detalle = ", ".join(f"{clave}={valor}" for clave, valor in sorted(descartes.items()))
        lineas.append(f"Reportes fuera de la guía: {detalle}.")
        lineas.append("")

    for linea, _ in LINEAS:
        datos = resumen[linea]
        lineas.extend([f"## {linea}", ""])
        lineas.append(f"Casos en la línea: **{datos['casos']}**.")
        lineas.append("")

        lineas.append("### Síntomas más frecuentes")
        lineas.append("")
        if not datos["sintomas"]:
            lineas.append("Sin síntomas registrados.")
        for etiqueta, grupo in datos["sintomas"]:
            lineas.append(f"- **{etiqueta}**: {len(grupo)} caso(s). {_citas(grupo)}")
        lineas.append("")

        lineas.append("### Causas ordenadas por frecuencia")
        lineas.append("")
        if not datos["causas"]:
            lineas.append("No registrado: los reportes de esta línea no declaran una causa verificable.")
        for causa_id, grupo in datos["causas"]:
            lineas.append(f"- **{causa_id}**: {len(grupo)} caso(s). {_citas(grupo)}")
        lineas.append("")

        lineas.append("### Pasos que funcionaron")
        lineas.append("")
        if not datos["pasos_ok"]:
            lineas.append("Sin pasos con resultado `Resuelto`.")
        for paso, grupo in datos["pasos_ok"]:
            lineas.append(f"- {paso} ({len(grupo)} caso(s)). {_citas(grupo)}")
        lineas.append("")

        lineas.append("### Pasos que no funcionaron")
        lineas.append("")
        if not datos["pasos_no"]:
            lineas.append("Sin pasos con resultado `No resuelto`.")
        for paso, grupo in datos["pasos_no"]:
            lineas.append(f"- {paso} ({len(grupo)} caso(s)). {_citas(grupo)}")
        lineas.append("")

        lineas.append("### Repuestos")
        lineas.append("")
        if not datos["repuestos"]:
            lineas.append("No registrado.")
        for repuesto, grupo in datos["repuestos"]:
            lineas.append(f"- {repuesto} ({len(grupo)} caso(s)). {_citas(grupo)}")
        lineas.append("")

    return "\n".join(lineas) + "\n"


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera la guía por línea desde fichas reales.")
    parser.add_argument("--fichas", type=Path, required=True)
    parser.add_argument("--fuentes", type=Path, required=True)
    parser.add_argument("--catalogo", type=Path, default=Path("config/catalogos/motivos.json"))
    parser.add_argument("--salida", type=Path, default=Path("docs/guia-lineas.md"))
    opciones = parser.parse_args(argumentos)

    try:
        catalogo = json.loads(opciones.catalogo.read_text(encoding="utf-8"))
        nombres = {item["id"]: item["nombre"] for item in catalogo["motivos"]}
        casos, descartes = cargar_casos(opciones.fichas, opciones.fuentes)
        resumen = agrupar_por_linea(casos, nombres)
        contenido = renderizar(resumen, descartes)
        opciones.salida.parent.mkdir(parents=True, exist_ok=True)
        opciones.salida.write_text(contenido, encoding="utf-8")
        print(f"Guía generada: {opciones.salida} casos={len(casos)}")
        for linea, datos in resumen.items():
            print(f"{linea}: casos={datos['casos']} sintomas={len(datos['sintomas'])}")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
