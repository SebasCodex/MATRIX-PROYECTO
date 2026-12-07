"""Genera guías reproducibles desde la evidencia de ambas wikis."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from comun import normalizar


LINEAS = ("DTF", "Sublimación", "UV", "Ecosolvente", "Láser")
REGEX_REPORTE = re.compile(r"^R-\d{6}$")
REGEX_EVIDENCIA = re.compile(r"^- (?P<etiqueta>[^:]+):\s*(?P<valor>.*)$")
REGEX_CITA = re.compile(r"\s*\[R-\d{6}\]")
REGEX_CITA_ID = re.compile(r"\[(R-\d{6})\]")
REGEX_CANTIDAD_CASOS = re.compile(
    r"\bcasos?(?:\s+incluidos)?\s*:\s*\d+\b",
    re.IGNORECASE,
)
VALORES_AUSENTES = {"", "no registrado", "n/a", "na", "null", "none"}
CAMPOS_EVIDENCIA = {
    "motivo": "sintoma",
    "motivo observado": "sintoma",
    "sintoma": "sintoma",
    "linea": "linea",
    "causa": "causa",
    "procedimiento": "acciones",
    "acciones": "acciones",
    "resultado": "resultado",
    "conclusion": "resultado",
    "repuestos": "repuestos",
}
CAMPOS_REPORTE = ("sintoma", "linea", "causa", "acciones", "resultado", "repuestos")


def _leer_metadatos(contenido: str) -> dict[str, str]:
    lineas = contenido.splitlines()
    if not lineas or lineas[0].strip() != "---":
        raise ValueError("Una página de falla no tiene encabezado YAML.")
    metadatos: dict[str, str] = {}
    for linea in lineas[1:]:
        if linea.strip() == "---":
            return metadatos
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            metadatos[clave.strip()] = valor.strip().strip("\"'")
    raise ValueError("Una página de falla tiene encabezado YAML incompleto.")


def _identificar_linea(campos: dict[str, str]) -> str | None:
    texto = normalizar(campos.get("linea", ""))
    tokens = set(texto.split())
    if "dtf" in tokens:
        return "DTF"
    if "sublimacion" in tokens or "sublimation" in tokens:
        return "Sublimación"
    if "uv" in tokens:
        return "UV"
    if "ecosolvente" in tokens:
        return "Ecosolvente"
    if "laser" in tokens:
        return "Láser"
    return None


def _cargar_evidencia_wiki(wiki: Path) -> dict[str, dict[str, str]]:
    if not wiki.is_dir():
        raise ValueError(f"No existe la wiki: {wiki}")
    if (wiki / "SIMULADO.md").is_file():
        raise ValueError(f"La wiki {wiki} está marcada como simulada.")
    paginas = sorted(wiki.glob("falla-*.md"))
    if not paginas:
        raise ValueError(f"No hay páginas falla-*.md en {wiki}.")
    reportes: dict[str, dict[str, str]] = {}
    for ruta in paginas:
        contenido = ruta.read_text(encoding="utf-8")
        metadatos = _leer_metadatos(contenido)
        if metadatos.get("tipo") != "falla":
            raise ValueError(f"{ruta}: tipo de página distinto de falla.")
        if metadatos.get("origen") == "simulado":
            raise ValueError(f"La página {ruta} está marcada como simulada.")
        en_evidencia = False
        for linea in contenido.splitlines():
            if linea.startswith("## "):
                en_evidencia = linea.strip() == "## Evidencia"
                continue
            if not en_evidencia:
                continue
            coincidencia = REGEX_EVIDENCIA.match(linea)
            if not coincidencia:
                continue
            campo = CAMPOS_EVIDENCIA.get(normalizar(coincidencia.group("etiqueta")))
            if campo is None:
                continue
            valor_original = coincidencia.group("valor")
            ids = REGEX_CITA_ID.findall(valor_original)
            if not ids:
                raise ValueError(
                    f"{ruta}: evidencia de {coincidencia.group('etiqueta')} "
                    "sin cita a reporte."
                )
            valor = REGEX_CITA.sub("", valor_original).strip().strip("«»\"'")
            if normalizar(valor) in VALORES_AUSENTES:
                continue
            for identificador in ids:
                campos = reportes.setdefault(identificador, {})
                anterior = campos.get(campo)
                if anterior and normalizar(anterior) != normalizar(valor):
                    raise ValueError(
                        f"{identificador}: evidencia contradictoria para {campo} "
                        f"dentro de {wiki}."
                    )
                campos[campo] = valor
    if not reportes:
        raise ValueError(f"No hay evidencia estructurada citada en {wiki}.")
    return reportes


def _combinar_wikis(
    claude: dict[str, dict[str, str]],
    deepseek: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    combinados = []
    for identificador in sorted(set(claude) | set(deepseek)):
        reporte: dict[str, Any] = {"id": identificador}
        for campo in CAMPOS_REPORTE:
            valores = {
                normalizar(campos[campo]): campos[campo]
                for fuente in (claude, deepseek)
                if (campos := fuente.get(identificador, {})).get(campo)
            }
            if len(valores) > 1:
                raise ValueError(
                    f"{identificador}: wikis Claude y DeepSeek discrepan en "
                    f"{campo}; revisar antes de contar."
                )
            reporte[campo] = next(iter(valores.values()), "")
        reporte["linea"] = _identificar_linea(reporte)
        combinados.append(reporte)
    return combinados


def _clave(texto: str) -> str:
    return normalizar(texto)


def _es_resuelto(texto: str) -> bool:
    valor = normalizar(texto)
    if any(frase in valor for frase in (
        "no funciono",
        "sin efecto",
        "no resolvio",
        "no corrigio",
        "no resuelto",
        "no resuelta",
        "fallido",
    )):
        return False
    return any(frase in valor for frase in (
        "funciono",
        "fue efectivo",
        "resolvio la falla",
        "se resolvio con",
        "corrigio la falla",
        "resuelto",
        "resuelta",
    ))


def _es_no_resuelto(texto: str) -> bool:
    valor = normalizar(texto)
    return any(frase in valor for frase in (
        "no funciono",
        "sin efecto",
        "no resolvio la falla",
        "no corrigio la falla",
        "no resuelto",
        "no resuelta",
        "fallido",
    ))


def _agrupar(
    reportes: list[dict[str, Any]],
    campo: str,
) -> list[tuple[str, list[dict[str, Any]]]]:
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    etiquetas: dict[str, str] = {}
    for reporte in reportes:
        valor = reporte[campo].strip()
        valores = valor.split(";") if campo == "repuestos" else [valor]
        for elemento in valores:
            elemento = elemento.strip()
            if not elemento or _clave(elemento) in VALORES_AUSENTES:
                continue
            clave = _clave(elemento)
            if reporte not in grupos[clave]:
                grupos[clave].append(reporte)
            etiquetas.setdefault(clave, elemento)
    return sorted(
        ((etiquetas[clave], casos) for clave, casos in grupos.items()),
        key=lambda elemento: (-len(elemento[1]), _clave(elemento[0]), elemento[0]),
    )


def _citas_ids(identificadores: Iterable[str]) -> str:
    return " ".join(
        f"[{identificador}]"
        for identificador in sorted(set(identificadores))
    )


def _nivel_frecuencia(cantidad: int) -> str:
    if cantidad >= 3:
        return "frecuente"
    if cantidad == 2:
        return "ocasional"
    return "raro"


def contar_datos(linea: str, reportes: list[dict[str, Any]]) -> dict[str, Any]:
    """Produce el único conjunto de conteos que puede consumir un redactor."""
    sintomas = []
    for sintoma, casos in _agrupar(reportes, "sintoma"):
        sintomas.append({
            "nombre": sintoma,
            "cantidad_casos": len(casos),
            "nivel_frecuencia": _nivel_frecuencia(len(casos)),
            "reportes": sorted(reporte["id"] for reporte in casos),
            "causas": [
                {
                    "nombre": nombre,
                    "cantidad_casos": len(grupo),
                    "nivel_frecuencia": _nivel_frecuencia(len(grupo)),
                    "reportes": sorted(reporte["id"] for reporte in grupo),
                }
                for nombre, grupo in _agrupar(casos, "causa")
            ],
            "pasos_que_funcionaron": [
                {
                    "nombre": nombre,
                    "cantidad_casos": len(grupo),
                    "nivel_frecuencia": _nivel_frecuencia(len(grupo)),
                    "reportes": sorted(reporte["id"] for reporte in grupo),
                }
                for nombre, grupo in _agrupar(
                    [reporte for reporte in casos if _es_resuelto(reporte["resultado"])],
                    "acciones",
                )
            ],
            "pasos_que_no_funcionaron": [
                {
                    "nombre": nombre,
                    "cantidad_casos": len(grupo),
                    "nivel_frecuencia": _nivel_frecuencia(len(grupo)),
                    "reportes": sorted(reporte["id"] for reporte in grupo),
                }
                for nombre, grupo in _agrupar(
                    [reporte for reporte in casos if _es_no_resuelto(reporte["resultado"])],
                    "acciones",
                )
            ],
            "repuestos": [
                {
                    "nombre": nombre,
                    "cantidad_casos": len(grupo),
                    "nivel_frecuencia": _nivel_frecuencia(len(grupo)),
                    "reportes": sorted(reporte["id"] for reporte in grupo),
                }
                for nombre, grupo in _agrupar(casos, "repuestos")
            ],
        })
    return {
        "linea": linea,
        "nivel_conocimiento": "frecuente",
        "validacion_tecnica": "pendiente_validacion_tecnica",
        "cantidad_casos": len({reporte["id"] for reporte in reportes}),
        "reportes": sorted(reporte["id"] for reporte in reportes),
        "sintomas": sintomas,
    }


def validar_redaccion_con_evidencia(
    borrador: str,
    reportes_permitidos: set[str],
) -> list[str]:
    """Rechaza afirmaciones sin conteo o citas permitidas para esa guía."""
    errores: list[str] = []
    en_metadatos = False
    for numero, linea in enumerate(borrador.splitlines(), start=1):
        texto = linea.strip()
        if texto == "---":
            en_metadatos = not en_metadatos
            continue
        if en_metadatos or not texto or texto.startswith(">"):
            continue
        if texto.startswith("#") and not REGEX_CANTIDAD_CASOS.search(texto):
            continue
        if not REGEX_CANTIDAD_CASOS.search(texto):
            errores.append(f"Línea {numero}: falta cantidad explícita de casos.")
        citas = REGEX_CITA_ID.findall(texto)
        if not citas:
            errores.append(f"Línea {numero}: falta cita a reporte.")
        elif any(cita not in reportes_permitidos for cita in citas):
            errores.append(f"Línea {numero}: cita fuera de las fuentes de la guía.")
    return errores


def _renderizar_claims(claims: list[dict[str, Any]], evidencia_ids: list[str]) -> list[str]:
    if not claims:
        return [
            f"- no registrado — casos: 0; evidencia revisada: {_citas_ids(evidencia_ids)}"
        ]
    return [
        f"- {claim['nombre']} — frecuencia: {claim['nivel_frecuencia']}; "
        f"casos: {claim['cantidad_casos']} "
        f"{_citas_ids(claim['reportes'])}"
        for claim in claims
    ]


def renderizar_guia(linea: str, reportes: list[dict[str, Any]]) -> tuple[str, int]:
    datos = contar_datos(linea, reportes)
    lineas = [
        "---",
        "tipo: guia_linea",
        f"nivel_conocimiento: {datos['nivel_conocimiento']}",
        f"validacion_tecnica: {datos['validacion_tecnica']}",
        "---",
        f"# Diagnóstico de línea: {linea}",
        "",
        "> Nivel frecuente provisional, pendiente de validación técnica.",
        "",
        (
            f"Casos incluidos: {datos['cantidad_casos']} "
            f"{_citas_ids(datos['reportes'])}."
            if datos["reportes"]
            else "> Sin reportes fuente para esta línea; no se incluyen afirmaciones."
        ),
        "",
        "## Síntomas y causas por frecuencia",
        "",
    ]
    for sintoma in datos["sintomas"]:
        lineas.extend([
            f"### {sintoma['nombre']} — frecuencia: "
            f"{sintoma['nivel_frecuencia']}; casos: {sintoma['cantidad_casos']} "
            f"{_citas_ids(sintoma['reportes'])}",
            "",
            "#### Causas (ordenadas por cantidad de casos)",
            "",
            *_renderizar_claims(sintoma["causas"], sintoma["reportes"]),
            "",
            "#### Pasos que funcionaron",
            "",
            *_renderizar_claims(
                sintoma["pasos_que_funcionaron"], sintoma["reportes"]
            ),
            "",
            "#### Pasos que no funcionaron",
            "",
            *_renderizar_claims(
                sintoma["pasos_que_no_funcionaron"], sintoma["reportes"]
            ),
            "",
            "#### Repuestos",
            "",
            *_renderizar_claims(sintoma["repuestos"], sintoma["reportes"]),
            "",
        ])
    contenido = "\n".join(lineas).rstrip() + "\n"
    errores = validar_redaccion_con_evidencia(
        contenido,
        set(datos["reportes"]),
    )
    if errores:
        raise ValueError(
            "La guía generada no cumple el requisito de citas y cantidades: "
            + "; ".join(errores)
        )
    return contenido, len(datos["sintomas"])


def _cargar_ids_fuente(fuentes: Path) -> set[str]:
    if not fuentes.is_dir():
        raise ValueError(f"No existe el directorio de fuentes: {fuentes}")
    ids = [
        ruta.stem
        for ruta in sorted(fuentes.rglob("R-*.md"))
        if REGEX_REPORTE.fullmatch(ruta.stem)
    ]
    duplicados = sorted(
        identificador
        for identificador, cantidad in Counter(ids).items()
        if cantidad > 1
    )
    if duplicados:
        raise ValueError(
            "IDs de fuentes duplicados: " + ", ".join(duplicados)
        )
    if not ids:
        raise ValueError(f"No hay fuentes R-######.md en {fuentes}.")
    return set(ids)


def generar(
    wiki_claude: Path,
    wiki_deepseek: Path,
    fuentes: Path,
    salida: Path,
    minimo_sintomas: int = 5,
) -> tuple[dict[str, int], list[str]]:
    if minimo_sintomas < 1:
        raise ValueError("--minimo-sintomas debe ser positivo.")
    ids_fuente = _cargar_ids_fuente(fuentes)
    claude = _cargar_evidencia_wiki(wiki_claude)
    deepseek = _cargar_evidencia_wiki(wiki_deepseek)
    reportes_wiki = _combinar_wikis(claude, deepseek)
    citas_inexistentes = sorted(
        reporte["id"]
        for reporte in reportes_wiki
        if reporte["id"] not in ids_fuente
    )
    if citas_inexistentes:
        raise ValueError(
            "Citas de las wikis sin ficha fuente: "
            + ", ".join(citas_inexistentes)
        )
    sin_linea = sorted(
        reporte["id"] for reporte in reportes_wiki if reporte["linea"] is None
    )
    sin_sintoma = sorted(
        reporte["id"] for reporte in reportes_wiki if not reporte["sintoma"]
    )
    reportes = [
        reporte for reporte in reportes_wiki
        if reporte["linea"] is not None and reporte["sintoma"]
    ]
    cantidades: dict[str, int] = {}
    salida.mkdir(parents=True, exist_ok=True)
    enlaces: list[str] = []
    insuficientes: list[str] = []
    for linea in LINEAS:
        de_linea = [reporte for reporte in reportes if reporte["linea"] == linea]
        contenido, cantidad = renderizar_guia(linea, de_linea)
        nombre = f"guia-{_clave(linea).replace(' ', '-')}.md"
        (salida / nombre).write_text(contenido, encoding="utf-8")
        cantidades[linea] = cantidad
        enlaces.append(f"- [[{Path(nombre).stem}]]")
        if cantidad < minimo_sintomas:
            insuficientes.append(linea)
    indice = (
        "---\ntipo: indice_guias\n---\n"
        "# Guías de diagnóstico por línea\n\n"
        + "\n".join(enlaces)
        + "\n"
    )
    (salida / "index.md").write_text(indice, encoding="utf-8")
    if sin_linea:
        print(
            "Reportes omitidos por no tener línea explícita en las wikis: "
            + ", ".join(sin_linea),
            file=sys.stderr,
        )
    if sin_sintoma:
        print(
            "Reportes omitidos por no tener síntoma explícito en las wikis: "
            + ", ".join(sin_sintoma),
            file=sys.stderr,
        )
    return cantidades, insuficientes


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-claude", type=Path, default=Path("wiki-claude"))
    parser.add_argument("--wiki-deepseek", type=Path, default=Path("wiki-deepseek"))
    parser.add_argument("--fuentes", type=Path, default=Path("fuentes"))
    parser.add_argument(
        "--salida",
        type=Path,
        default=Path("wiki-claude/guias-lineas"),
    )
    parser.add_argument("--minimo-sintomas", type=int, default=5)
    opciones = parser.parse_args(argumentos)
    try:
        cantidades, insuficientes = generar(
            opciones.wiki_claude,
            opciones.wiki_deepseek,
            opciones.fuentes,
            opciones.salida,
            opciones.minimo_sintomas,
        )
        for linea in LINEAS:
            print(f"{linea}: síntomas={cantidades[linea]}")
        if insuficientes:
            print(
                "Datos insuficientes para alcanzar el mínimo de "
                f"{opciones.minimo_sintomas} síntomas en: "
                + ", ".join(insuficientes),
                file=sys.stderr,
            )
            return 1
        print(f"Guías escritas en {opciones.salida}.")
        return 0
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
