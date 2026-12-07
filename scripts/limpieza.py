"""Convierte exportaciones de RP-TECH en un Markdown por reporte."""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from comun import (
    ANIO_FECHA_MAX,
    ANIO_FECHA_MIN,
    CAMPOS_HORA,
    NOMBRES_CAMPOS,
    campo_canonico,
    cargar_registros_exportacion,
    contenido_legal,
    encabezado_excluible,
    es_metadato,
    es_texto_null,
    es_vacio,
    leer_markdown,
    normalizar,
    normalizar_fecha,
    normalizar_hora,
    quitar_marca_inline,
    renderizar_markdown,
    texto,
)


@dataclass
class ReporteProcesado:
    reporte_id: str
    nombre_archivo: str
    hoja: str
    indice: int
    campos_entrada: list[tuple[str, str]]
    campos_salida: list[tuple[str, str]]
    entrada_cruda: str
    marcas_calidad: list[str] = field(default_factory=list)
    problemas: list[dict[str, str]] = field(default_factory=list)
    campos_null_texto: list[str] = field(default_factory=list)


def contador_tokens(contenido: str) -> tuple[int, str]:
    try:
        import tiktoken
    except ImportError:
        return (math.ceil(len(contenido) / 4), "caracteres/4 (estimado)")
    codificacion = tiktoken.get_encoding("cl100k_base")
    return (len(codificacion.encode(contenido)), "tiktoken cl100k_base")


def nombre_archivo(reporte: str) -> str:
    limpio = re.sub(r"[^A-Za-z0-9._-]+", "-", reporte.strip()).strip("-.")
    if not limpio:
        raise ValueError("El número de reporte no puede convertirse en nombre de archivo.")
    if limpio.isdigit():
        limpio = f"R-{limpio.zfill(6)}"
    elif not limpio.upper().startswith("R-"):
        limpio = f"R-{limpio}"
    return limpio + ".md"


def valores_equivalentes(valor: str, canonico: str) -> str:
    sin_marca = quitar_marca_inline(valor)
    if canonico == "fecha":
        normalizada, _ = normalizar_fecha(sin_marca)
        return normalizar(normalizada or sin_marca)
    if canonico in CAMPOS_HORA:
        normalizada, _ = normalizar_hora(sin_marca)
        return normalizar(normalizada or sin_marca)
    return normalizar(sin_marca)


def verificar_no_perdida(
    campos_entrada: list[tuple[str, str]],
    campos_salida: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """Compara campos con contenido antes y después; devuelve los faltantes."""
    pares_salida = [
        (etiqueta, valor)
        for etiqueta, valor in campos_salida
        if campo_canonico(etiqueta) != "marcas_calidad"
    ]
    conteo_salida = Counter(
        (normalizar(etiqueta), valores_equivalentes(valor, campo_canonico(etiqueta)))
        for etiqueta, valor in pares_salida
    )
    claves_salida = set(conteo_salida.keys())
    faltantes: list[tuple[str, str]] = []
    vistos_faltantes: set[tuple[str, str]] = set()
    for etiqueta, valor in campos_entrada:
        canonico = campo_canonico(etiqueta)
        if canonico == "marcas_calidad":
            continue
        clave = (normalizar(etiqueta), valores_equivalentes(valor, canonico))
        if clave not in claves_salida and clave not in vistos_faltantes:
            vistos_faltantes.add(clave)
            faltantes.append((etiqueta, valor))
    return faltantes


def _resolver_id_reporte(
    reporte: str | None,
    talonario: str | None,
    id_externo: str,
    archivo_origen: str,
    contador_sin_id: int,
) -> tuple[str, int]:
    if reporte:
        return (reporte, contador_sin_id)
    if talonario:
        return (talonario, contador_sin_id)
    if id_externo:
        return (id_externo, contador_sin_id)
    if archivo_origen:
        stem = Path(archivo_origen).stem.strip()
        if stem:
            return (stem, contador_sin_id)
    siguiente = contador_sin_id + 1
    return (f"SIN-TALONARIO-{siguiente:04d}", siguiente)


def analizar_exportacion(
    ruta: Path,
    maximo: int | None = None,
    anio_min: int = ANIO_FECHA_MIN,
    anio_max: int = ANIO_FECHA_MAX,
) -> list[ReporteProcesado]:
    """Lee y normaliza una exportación completa preservando diagnósticos de calidad."""
    registros = cargar_registros_exportacion(ruta)
    procesados: list[ReporteProcesado] = []
    contador_sin_id = 0

    for registro in registros:
        pares = registro["pares"]
        originales = [
            f"{encabezado}: {texto(valor)}"
            for encabezado, valor, _ in pares
            if not es_vacio(valor) and not es_metadato(encabezado)
        ]
        if not originales and not any(es_texto_null(v) for _, v, _ in pares):
            continue

        campos_entrada: list[tuple[str, str]] = []
        campos_salida: list[tuple[str, str]] = []
        vistos_por_campo: dict[str, set[str]] = {}
        marcas: set[str] = set()
        problemas: list[dict[str, str]] = []
        campos_null_texto: list[str] = []
        reporte: str | None = None
        talonario: str | None = None
        tiene_fecha = False

        for encabezado, valor_bruto, origen in pares:
            if encabezado_excluible(encabezado):
                continue
            if es_metadato(encabezado):
                continue
            canonico = campo_canonico(encabezado)
            etiqueta = NOMBRES_CAMPOS.get(canonico, str(encabezado).strip())

            if es_texto_null(valor_bruto):
                campos_null_texto.append(etiqueta)
                problemas.append({
                    "tipo": "texto_null",
                    "campo": etiqueta,
                    "detalle": str(valor_bruto).strip(),
                    "origen": origen,
                })
                continue

            if es_vacio(valor_bruto):
                continue

            contenido_bruto = texto(valor_bruto)
            if contenido_legal(contenido_bruto):
                continue

            if canonico not in NOMBRES_CAMPOS:
                problemas.append({
                    "tipo": "campo_no_mapeado",
                    "campo": etiqueta,
                    "detalle": f"sin alias ({origen})",
                    "origen": origen,
                })

            contenido_final = contenido_bruto
            if canonico == "fecha":
                tiene_fecha = True
                fecha_norm, prob_fecha = normalizar_fecha(
                    valor_bruto,
                    anio_min=anio_min,
                    anio_max=anio_max,
                )
                if fecha_norm is None:
                    tiene_fecha = False
                    continue
                if prob_fecha == "fecha_imposible":
                    contenido_final = f"{fecha_norm} [fecha imposible]"
                    marcas.add("fecha_imposible")
                    problemas.append({
                        "tipo": "fecha_imposible",
                        "campo": etiqueta,
                        "detalle": fecha_norm,
                        "origen": origen,
                    })
                else:
                    contenido_final = fecha_norm
            elif canonico in CAMPOS_HORA:
                hora_norm, prob_hora = normalizar_hora(valor_bruto)
                if hora_norm is None:
                    continue
                if prob_hora == "hora_sin_am_pm":
                    contenido_final = f"{hora_norm} [sin AM/PM]"
                    marcas.add(f"{canonico}_sin_am_pm")
                    problemas.append({
                        "tipo": "hora_sin_am_pm",
                        "campo": etiqueta,
                        "detalle": hora_norm,
                        "origen": origen,
                    })
                elif prob_hora == "hora_invalida":
                    contenido_final = f"{hora_norm} [hora inválida]"
                    marcas.add("hora_invalida")
                    problemas.append({
                        "tipo": "hora_invalida",
                        "campo": etiqueta,
                        "detalle": hora_norm,
                        "origen": origen,
                    })
                else:
                    contenido_final = hora_norm

            campos_entrada.append((etiqueta, contenido_bruto))

            clave_campo = normalizar(etiqueta)
            clave_valor = valores_equivalentes(contenido_final, canonico)
            if clave_campo in vistos_por_campo:
                marcas.add("campo_repetido")
                es_identico = clave_valor in vistos_por_campo[clave_campo]
                problemas.append({
                    "tipo": "campo_repetido",
                    "campo": etiqueta,
                    "detalle": "valor idéntico" if es_identico else "valores distintos",
                    "origen": origen,
                })
                if es_identico:
                    continue
                vistos_por_campo[clave_campo].add(clave_valor)
                campos_salida.append((etiqueta, contenido_final))
            else:
                vistos_por_campo[clave_campo] = {clave_valor}
                campos_salida.append((etiqueta, contenido_final))

            if canonico == "reporte" and not reporte:
                reporte = contenido_final
            elif canonico == "talonario" and not talonario:
                talonario = contenido_final

        if not campos_salida:
            continue

        if not tiene_fecha:
            marcas.add("sin_fecha")
            problemas.append({
                "tipo": "sin_fecha",
                "campo": NOMBRES_CAMPOS["fecha"],
                "detalle": "ausente o vacío",
                "origen": "validacion",
            })

        if not talonario:
            marcas.add("sin_talonario")
            problemas.append({
                "tipo": "sin_talonario",
                "campo": NOMBRES_CAMPOS["talonario"],
                "detalle": "ausente o vacío",
                "origen": "validacion",
            })

        marcas_ordenadas = sorted(marcas)
        if marcas_ordenadas:
            campos_salida.append((
                NOMBRES_CAMPOS["marcas_calidad"],
                ", ".join(marcas_ordenadas),
            ))

        reporte_id, contador_sin_id = _resolver_id_reporte(
            reporte=reporte,
            talonario=talonario,
            id_externo=registro["id_externo"],
            archivo_origen=registro["archivo_origen"],
            contador_sin_id=contador_sin_id,
        )
        if (
            (reporte or talonario or registro["id_externo"])
            and not any(campo_canonico(etiqueta) == "reporte" for etiqueta, _ in campos_salida)
        ):
            campos_salida.insert(0, (NOMBRES_CAMPOS["reporte"], reporte_id))
        archivo_md = nombre_archivo(reporte_id)
        procesados.append(
            ReporteProcesado(
                reporte_id=reporte_id,
                nombre_archivo=archivo_md,
                hoja=registro["hoja"],
                indice=registro["indice"],
                campos_entrada=campos_entrada,
                campos_salida=campos_salida,
                entrada_cruda="\n".join(originales),
                marcas_calidad=marcas_ordenadas,
                problemas=problemas,
                campos_null_texto=campos_null_texto,
            )
        )

    if maximo is not None:
        procesados = procesados[:maximo]
    if not procesados:
        raise ValueError("La exportación no contiene reportes con campos poblados.")
    return procesados


def procesar(
    ruta: Path,
    salida: Path,
    maximo: int | None,
    anio_min: int = ANIO_FECHA_MIN,
    anio_max: int = ANIO_FECHA_MAX,
) -> int:
    reportes = analizar_exportacion(
        ruta,
        maximo=maximo,
        anio_min=anio_min,
        anio_max=anio_max,
    )

    salida.mkdir(parents=True, exist_ok=True)
    nombres_vistos: set[str] = set()
    fallos: set[str] = set()
    total_entrada = 0
    total_salida = 0
    tokens_antes = 0
    tokens_despues = 0
    metodo_tokens = ""
    tabla_tokens: list[tuple[str, int, int]] = []

    for item in reportes:
        if item.nombre_archivo.casefold() in nombres_vistos:
            raise ValueError(
                f"Número de reporte duplicado: {item.reporte_id!r} (hoja {item.hoja})."
            )
        nombres_vistos.add(item.nombre_archivo.casefold())
        markdown = renderizar_markdown(item.campos_salida)
        destino = salida / item.nombre_archivo
        destino.write_text(markdown, encoding="utf-8")

        campos_leidos = leer_markdown(destino)
        perdidos = verificar_no_perdida(item.campos_entrada, campos_leidos)
        perdidos_escritura = verificar_no_perdida(item.campos_salida, campos_leidos)
        if perdidos or perdidos_escritura:
            fallos.add(item.reporte_id)

        entrada_unicos = {
            (normalizar(etiqueta), valores_equivalentes(valor, campo_canonico(etiqueta)))
            for etiqueta, valor in item.campos_entrada
            if campo_canonico(etiqueta) != "marcas_calidad"
        }
        salida_contenido = [
            (etiqueta, valor)
            for etiqueta, valor in campos_leidos
            if campo_canonico(etiqueta) != "marcas_calidad"
        ]
        total_entrada += len(entrada_unicos)
        total_salida += len(salida_contenido)

        antes, metodo_tokens = contador_tokens(item.entrada_cruda)
        despues, metodo_tokens = contador_tokens(markdown)
        tokens_antes += antes
        tokens_despues += despues
        tabla_tokens.append((item.reporte_id, antes, despues))

    if fallos:
        print(
            "Error: se perdieron campos con contenido en los reportes: "
            + ", ".join(sorted(fallos)),
            file=sys.stderr,
        )
        return 1

    print(f"Reportes procesados: {len(reportes)}")
    print(f"Campos con contenido: entrada={total_entrada}, salida={total_salida}, perdidos=0")
    print(f"Tokens ({metodo_tokens}):")
    print("| Reporte | Antes | Después |")
    print("|---|---:|---:|")
    for reporte_id, antes, despues in tabla_tokens:
        print(f"| {reporte_id} | {antes} | {despues} |")
    print(f"| TOTAL | {tokens_antes} | {tokens_despues} |")
    if tokens_antes:
        reduccion = (tokens_antes - tokens_despues) * 100 / tokens_antes
        print(f"Reducción estimada: {reduccion:.1f}%")
    return 0


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "entrada",
        type=Path,
        help="Exportación .json, .jsonl, .csv, .xlsx o .xls",
    )
    parser.add_argument("--salida", type=Path, default=Path("limpio"))
    parser.add_argument("--max", dest="maximo", type=int)
    parser.add_argument("--anio-min", type=int, default=ANIO_FECHA_MIN)
    parser.add_argument("--anio-max", type=int, default=ANIO_FECHA_MAX)
    opciones = parser.parse_args(argumentos)
    if opciones.maximo is not None and opciones.maximo < 1:
        parser.error("--max debe ser un entero positivo.")
    if not opciones.entrada.is_file():
        parser.error(f"No existe el archivo de entrada: {opciones.entrada}")
    try:
        return procesar(
            opciones.entrada,
            opciones.salida,
            opciones.maximo,
            anio_min=opciones.anio_min,
            anio_max=opciones.anio_max,
        )
    except (OSError, ValueError, ImportError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
