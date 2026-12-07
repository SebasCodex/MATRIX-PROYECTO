"""Compare MATRIX profile run records and render a deterministic report."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any


sys.path.insert(0, str(Path(__file__).resolve().parent))

from verificar_wiki import analizar_wiki  # noqa: E402


COLUMNAS_REQUERIDAS: tuple[str, ...] = (
    "fecha_utc",
    "modo",
    "perfil",
    "modelo",
    "lote",
    "reportes",
    "tokens_entrada",
    "tokens_salida",
    "costo_usd",
    "duracion_segundos",
    "archivos_creados",
    "archivos_modificados",
    "errores",
)

EXIT_OK = 0
EXIT_ERROR_INESPERADO = 1
EXIT_VEREDICTO_BLOQUEADO = 3
EXIT_ENTRADA_INVALIDA = 4
EXIT_COLUMNA_FALTANTE = 5

USD_STEP = Decimal("0.000001")
SECOND_STEP = Decimal("0.01")
TOKEN_STEP = Decimal("0.01")
NOT_AVAILABLE = "not available"
MIN_QUESTIONS = 30


class ErrorEntradaInvalida(Exception):
    """Record file missing, empty, or unparseable."""


class ErrorColumnaFaltante(Exception):
    """Required column absent from the record header."""

    def __init__(self, columna: str) -> None:
        super().__init__(f"Falta la columna requerida: {columna}")
        self.columna = columna


def _lista(valor: str) -> list[str]:
    return [parte.strip() for parte in valor.split(";") if parte.strip()]


def _entero(valor: str, campo: str) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError) as error:
        raise ErrorEntradaInvalida(f"Valor entero inválido en {campo}: {valor!r}") from error


def _decimal(valor: str, campo: str) -> Decimal:
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError) as error:
        raise ErrorEntradaInvalida(f"Valor decimal inválido en {campo}: {valor!r}") from error


def cargar_registros(ruta: Path) -> list[dict[str, str]]:
    """Read the record CSV, validating the header before parsing any row."""
    if not ruta.is_file():
        raise ErrorEntradaInvalida(f"No existe el archivo de registros: {ruta}")
    try:
        with ruta.open("r", encoding="utf-8", newline="") as archivo:
            lector = csv.DictReader(archivo)
            campos = lector.fieldnames
            if not campos:
                raise ErrorEntradaInvalida(f"El archivo de registros está vacío: {ruta}")
            for columna in COLUMNAS_REQUERIDAS:
                if columna not in campos:
                    raise ErrorColumnaFaltante(columna)
            registros: list[dict[str, str]] = []
            for numero, fila in enumerate(lector, start=2):
                if None in fila or any(fila.get(columna) is None for columna in COLUMNAS_REQUERIDAS):
                    raise ErrorEntradaInvalida(f"Fila {numero} incompleta en {ruta}")
                if not any((valor or "").strip() for valor in fila.values()):
                    continue
                registros.append(
                    {columna: (fila[columna] or "").strip() for columna in COLUMNAS_REQUERIDAS}
                )
    except csv.Error as error:
        raise ErrorEntradaInvalida(f"Registro ilegible {ruta}: {error}") from error
    except UnicodeError as error:
        raise ErrorEntradaInvalida(f"Registro con codificación inválida {ruta}: {error}") from error
    if not registros:
        raise ErrorEntradaInvalida(f"El archivo de registros no tiene filas: {ruta}")
    return registros


def agrupar_por_perfil(registros: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """Group rows by profile, returning profiles ascending and rows by (perfil, lote)."""
    agrupados: dict[str, list[dict[str, str]]] = {}
    for registro in registros:
        agrupados.setdefault(registro["perfil"], []).append(registro)
    return {
        perfil: sorted(agrupados[perfil], key=lambda fila: (fila["perfil"], fila["lote"]))
        for perfil in sorted(agrupados)
    }


def metricas_operativas(
    por_perfil: dict[str, list[dict[str, str]]],
) -> dict[str, dict[str, Any]]:
    """Aggregate operational metrics per profile from raw CSV strings."""
    metricas: dict[str, dict[str, Any]] = {}
    for perfil, filas in por_perfil.items():
        reportes: set[str] = set()
        entrada = 0
        salida = 0
        usd_total = Decimal("0")
        segundos_total = Decimal("0")
        errores = 0
        creados = 0
        modificados = 0
        for fila in filas:
            reportes.update(_lista(fila["reportes"]))
            entrada += _entero(fila["tokens_entrada"], "tokens_entrada")
            salida += _entero(fila["tokens_salida"], "tokens_salida")
            usd_total += _decimal(fila["costo_usd"], "costo_usd")
            segundos_total += _decimal(fila["duracion_segundos"], "duracion_segundos")
            errores += len(_lista(fila["errores"]))
            creados += len(_lista(fila["archivos_creados"]))
            modificados += len(_lista(fila["archivos_modificados"]))
        total_reportes = len(reportes)
        if total_reportes:
            entrada_por_reporte: Decimal | None = (Decimal(entrada) / total_reportes).quantize(
                TOKEN_STEP, ROUND_HALF_UP
            )
            salida_por_reporte: Decimal | None = (Decimal(salida) / total_reportes).quantize(
                TOKEN_STEP, ROUND_HALF_UP
            )
            usd_por_reporte: Decimal | None = (usd_total / total_reportes).quantize(
                USD_STEP, ROUND_HALF_UP
            )
        else:
            entrada_por_reporte = None
            salida_por_reporte = None
            usd_por_reporte = None
        media_segundos: Decimal | None = (
            (segundos_total / len(filas)).quantize(SECOND_STEP, ROUND_HALF_UP) if filas else None
        )
        metricas[perfil] = {
            "reports": total_reportes,
            "tokens_in_total": entrada,
            "tokens_out_total": salida,
            "usd_total": usd_total.quantize(USD_STEP, ROUND_HALF_UP),
            "seconds_mean": media_segundos,
            "errors": errores,
            "files_created": creados,
            "files_modified": modificados,
            "tokens_in_per_report": entrada_por_reporte,
            "tokens_out_per_report": salida_por_reporte,
            "usd_per_report": usd_por_reporte,
        }
    return metricas


def _ids_por_lote(registros: list[dict[str, str]]) -> dict[str, dict[str, set[str]]]:
    lotes: dict[str, dict[str, set[str]]] = {}
    for registro in registros:
        por_perfil = lotes.setdefault(registro["lote"], {})
        por_perfil.setdefault(registro["perfil"], set())
        por_perfil[registro["perfil"]].update(_lista(registro["reportes"]))
    return lotes


def contar_lotes_compartidos(registros: list[dict[str, str]]) -> int:
    return sum(1 for perfiles in _ids_por_lote(registros).values() if len(perfiles) >= 2)


def verificar_paridad_ids(registros: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Return every shared batch whose report-ID sets differ, with exclusive IDs."""
    divergencias: list[dict[str, Any]] = []
    for lote, perfiles in sorted(_ids_por_lote(registros).items()):
        if len(perfiles) < 2:
            continue
        exclusivos: dict[str, list[str]] = {}
        for perfil in sorted(perfiles):
            ajenos: set[str] = set()
            for otro, ids in perfiles.items():
                if otro != perfil:
                    ajenos.update(ids)
            exclusivos[perfil] = sorted(perfiles[perfil] - ajenos)
        if any(exclusivos.values()):
            divergencias.append({"lote": lote, "exclusive": exclusivos})
    return divergencias


def metricas_wiki(
    perfiles: list[str], raiz: Path
) -> dict[str, dict[str, Any] | None]:
    """Reuse analizar_wiki; return None whenever the wiki cannot be analyzed."""
    resultado: dict[str, dict[str, Any] | None] = {}
    for perfil in sorted(perfiles):
        try:
            datos = analizar_wiki(raiz / f"wiki-{perfil}", raiz / "fuentes")
        except ValueError:
            resultado[perfil] = None
            continue
        resultado[perfil] = {
            "pages": datos["total_paginas"],
            "broken_links": len(datos["enlaces_rotos"]),
            "pages_without_citations": len(datos["paginas_sin_citas"]),
            "missing_citations": len(datos["citas_inexistentes"]),
            "orphan_pages": len(datos["paginas_huerfanas"]),
        }
    return resultado


def _calidad_completa(calidad: Any, perfiles: list[str]) -> bool:
    """Apply the D4 predicate: object, every profile, numeric score, >= 30 questions."""
    if not isinstance(calidad, dict):
        return False
    por_perfil = calidad.get("perfiles")
    if not isinstance(por_perfil, dict):
        return False
    for perfil in perfiles:
        entrada = por_perfil.get(perfil)
        if not isinstance(entrada, dict):
            return False
        puntaje = entrada.get("puntaje_total")
        preguntas = entrada.get("n_preguntas")
        if isinstance(puntaje, bool) or not isinstance(puntaje, (int, float)):
            return False
        if isinstance(preguntas, bool) or not isinstance(preguntas, int):
            return False
        if preguntas < MIN_QUESTIONS:
            return False
    return True


def evaluar_recomendacion(
    registros: list[dict[str, str]], tarifas: Any, calidad: Any
) -> dict[str, Any]:
    """Evaluate the three-condition evidence gate and name every unmet input."""
    faltantes: list[str] = []
    if not registros or any(fila["modo"] != "real" for fila in registros):
        faltantes.append("Modo real en todas las filas comparadas (`modo=real`).")
    if not isinstance(tarifas, dict) or tarifas.get("tarifas_real_verificadas") is not True:
        faltantes.append("`tarifas_real_verificadas: true` en `config/tarifas.json`.")
    perfiles = sorted({fila["perfil"] for fila in registros})
    if not _calidad_completa(calidad, perfiles):
        faltantes.append("Resultados de calidad T08 en `metricas/calidad_t08.json`.")
    return {"recommended": not faltantes, "missing": faltantes}


def _formato(valor: Decimal | None, especificacion: str) -> str:
    return NOT_AVAILABLE if valor is None else format(valor, especificacion)


def _usd(valor: Decimal | None) -> str:
    return _formato(valor, ".6f")


def _segundos(valor: Decimal | None) -> str:
    return _formato(valor, ".2f")


def _tokens(valor: Decimal | None) -> str:
    return _formato(valor, ".2f")


def _lista_en_linea(valores: list[str]) -> str:
    if not valores:
        return "ninguno"
    return ", ".join(f"`{valor}`" for valor in valores)


def renderizar_informe(contexto: dict[str, Any]) -> str:
    """Render the six fixed report sections as Spanish Markdown."""
    perfiles: list[str] = contexto["perfiles"]
    metricas = contexto["metricas"]
    lineas: list[str] = []

    lineas.append("# Comparación de perfiles (T09)")
    lineas.append("")
    lineas.append(
        f"Registros: `{contexto['registro']}` ({contexto['n_filas']} filas). "
        f"Tarifas: `{contexto['tarifas']}`. "
        f"Perfiles comparados: {_lista_en_linea(perfiles)} ({len(perfiles)} perfiles)."
    )
    lineas.append("")

    lineas.append("## Veredicto")
    lineas.append("")
    veredicto = contexto["veredicto"]
    if veredicto["recommended"]:
        lineas.append(
            "La evidencia requerida está completa: es posible emitir una recomendación sustentada."
        )
        lineas.append("")
        lineas.append("- Evidencia:")
        lineas.append(
            f"  - Todas las filas comparadas tienen `modo=real` ({contexto['n_filas']} filas)."
        )
        lineas.append(f"  - `tarifas_real_verificadas: true` en `{contexto['tarifas']}`.")
        lineas.append(
            f"  - Calidad T08 disponible para {_lista_en_linea(perfiles)} "
            f"en `{contexto['calidad']}`."
        )
        lineas.append("- Estado: habilitado.")
    else:
        lineas.append("No es posible recomendar un modelo con los datos actuales.")
        lineas.append("")
        lineas.append("- Entradas faltantes:")
        for falta in veredicto["missing"]:
            lineas.append(f"  - {falta}")
        lineas.append("- Estado: bloqueado.")
    lineas.append("")

    lineas.append("## Métricas operativas")
    lineas.append("")
    if contexto["filas_simuladas"]:
        lineas.append(
            f"> Aviso: {contexto['filas_simuladas']} de {contexto['n_filas']} filas tienen "
            f"`modo=simulado` (perfiles: {_lista_en_linea(contexto['perfiles_simulados'])}). "
            "Las cifras derivadas son ilustrativas y no son mediciones de costo, calidad "
            "o velocidad de los proveedores reales."
        )
        lineas.append("")
    lineas.append(
        "| Perfil | Reportes | Tokens entrada/reporte | Tokens salida/reporte | USD/reporte "
        "| USD total | Duración media (s) | Errores | Archivos creados | Archivos modificados |"
    )
    lineas.append("|---|---|---|---|---|---|---|---|---|---|")
    for perfil in perfiles:
        datos = metricas[perfil]
        lineas.append(
            "| `{}` | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                perfil,
                datos["reports"],
                _tokens(datos["tokens_in_per_report"]),
                _tokens(datos["tokens_out_per_report"]),
                _usd(datos["usd_per_report"]),
                _usd(datos["usd_total"]),
                _segundos(datos["seconds_mean"]),
                datos["errors"],
                datos["files_created"],
                datos["files_modified"],
            )
        )
    lineas.append("")

    lineas.append("### Paridad de IDs por lote")
    lineas.append("")
    if contexto["paridad"]:
        lineas.append(
            f"Se detectaron diferencias en {len(contexto['paridad'])} lotes compartidos."
        )
        lineas.append("")
        for divergencia in contexto["paridad"]:
            detalle = "; ".join(
                f"solo en `{perfil}`: " + ", ".join(f"`{identificador}`" for identificador in ids)
                for perfil, ids in sorted(divergencia["exclusive"].items())
                if ids
            )
            lineas.append(f"- Lote `{divergencia['lote']}`: {detalle}.")
    elif contexto["lotes_compartidos"]:
        lineas.append(
            "La paridad de IDs de reportes se cumple en los "
            f"{contexto['lotes_compartidos']} lotes compartidos."
        )
    else:
        lineas.append("No hay lotes compartidos entre perfiles; no hay paridad que verificar.")
    lineas.append("")

    lineas.append("## Métricas estructurales")
    lineas.append("")
    lineas.append(
        "| Perfil | Páginas | Enlaces rotos | Páginas sin citas | Citas inexistentes "
        "| Páginas huérfanas |"
    )
    lineas.append("|---|---|---|---|---|---|")
    for perfil in perfiles:
        datos = contexto["estructura"].get(perfil)
        if datos is None:
            celdas = [NOT_AVAILABLE] * 5
        else:
            celdas = [
                str(datos["pages"]),
                str(datos["broken_links"]),
                str(datos["pages_without_citations"]),
                str(datos["missing_citations"]),
                str(datos["orphan_pages"]),
            ]
        lineas.append(f"| `{perfil}` | " + " | ".join(celdas) + " |")
    lineas.append("")
    lineas.append(
        "Las celdas `not available` indican que `analizar_wiki` no pudo leer la wiki del "
        "perfil con las fuentes disponibles; no se sustituyen por cero."
    )
    lineas.append("")

    lineas.append("## Entradas y método")
    lineas.append("")
    lineas.append(
        f"- Registros: `{contexto['registro']}`; tarifas: `{contexto['tarifas']}`; "
        f"calidad T08: `{contexto['calidad']}`; wikis: `wiki-<perfil>` con fuentes en `fuentes/`."
    )
    lineas.append(
        "- Agregación: perfiles en orden ascendente y filas ordenadas por `(perfil, lote)`; "
        "cada valor por reporte es el total del perfil dividido por su cantidad de IDs distintos."
    )
    lineas.append(
        "- Formatos: USD con 6 decimales; segundos con 2 decimales; tokens por reporte con "
        "2 decimales."
    )
    lineas.append(
        "- Condiciones de la recomendación: todas las filas con `modo=real`; "
        "`tarifas_real_verificadas: true` en `config/tarifas.json`; resultados T08 en "
        f"`{contexto['calidad']}` con `puntaje_total` numérico y `n_preguntas` entero "
        f"mayor o igual a {MIN_QUESTIONS} por perfil comparado."
    )
    lineas.append(
        "- Este informe no ordena ni clasifica modelos: presenta métricas descriptivas."
    )
    lineas.append("")
    return "\n".join(lineas)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registro", type=Path, default=Path("metricas/lotes.csv"))
    parser.add_argument("--tarifas", type=Path, default=Path("config/tarifas.json"))
    parser.add_argument("--calidad", type=Path, default=Path("metricas/calidad_t08.json"))
    parser.add_argument("--salida", type=Path, default=Path("docs/comparacion.md"))
    parser.add_argument("--exigir-recomendacion", action="store_true")
    opciones = parser.parse_args(argumentos)

    try:
        registros = cargar_registros(opciones.registro)
        por_perfil = agrupar_por_perfil(registros)
        perfiles = sorted(por_perfil)
        tarifas = json.loads(opciones.tarifas.read_text(encoding="utf-8"))
        calidad = (
            json.loads(opciones.calidad.read_text(encoding="utf-8"))
            if opciones.calidad.is_file()
            else None
        )
        veredicto = evaluar_recomendacion(registros, tarifas, calidad)
        contexto: dict[str, Any] = {
            "registro": opciones.registro.as_posix(),
            "tarifas": opciones.tarifas.as_posix(),
            "calidad": opciones.calidad.as_posix(),
            "n_filas": len(registros),
            "perfiles": perfiles,
            "filas_simuladas": sum(1 for fila in registros if fila["modo"] == "simulado"),
            "perfiles_simulados": sorted(
                {fila["perfil"] for fila in registros if fila["modo"] == "simulado"}
            ),
            "metricas": metricas_operativas(por_perfil),
            "paridad": verificar_paridad_ids(registros),
            "lotes_compartidos": contar_lotes_compartidos(registros),
            "estructura": metricas_wiki(perfiles, Path(".")),
            "veredicto": veredicto,
        }
        texto = renderizar_informe(contexto)
        opciones.salida.parent.mkdir(parents=True, exist_ok=True)
        with opciones.salida.open("w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(texto)
        print(texto, end="")
    except ErrorColumnaFaltante as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_COLUMNA_FALTANTE
    except ErrorEntradaInvalida as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_ENTRADA_INVALIDA
    except (OSError, csv.Error, json.JSONDecodeError, UnicodeError) as error:
        print(f"Error inesperado: {error}", file=sys.stderr)
        return EXIT_ERROR_INESPERADO

    if veredicto["recommended"]:
        return EXIT_OK
    return EXIT_VEREDICTO_BLOQUEADO if opciones.exigir_recomendacion else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
