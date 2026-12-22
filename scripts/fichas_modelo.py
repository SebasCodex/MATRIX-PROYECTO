"""Genera fichas con un modelo real o simulado, validando citas y catálogos."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .comun import campo_canonico, leer_markdown
    from .fichas import (
        cargar_catalogos,
        construir_ficha,
        renderizar_ficha,
    )
    from .modelos import ClienteModelos, ErrorModelo
except ImportError:
    from comun import campo_canonico, leer_markdown
    from fichas import cargar_catalogos, construir_ficha, renderizar_ficha
    from modelos import ClienteModelos, ErrorModelo


RESULTADOS = {"Resuelto", "Parcial", "No resuelto", "No registrado"}
CAMPOS = (
    "motivo_id",
    "causa_id",
    "acciones",
    "resultado",
    "repuestos_usados",
    "repuestos_recomendados",
    "pendiente",
    "tiempo_sitio",
)
PATRON_CITA = re.compile(r"\[R-[A-Za-z0-9][A-Za-z0-9-]*\]")
COLUMNAS = (
    "fecha_utc",
    "perfil",
    "modo",
    "reportes",
    "tokens_entrada",
    "tokens_salida",
    "costo_usd",
    "duracion_segundos",
    "errores",
)


def cargar_reporte(ruta: Path) -> tuple[dict[str, str], str]:
    campos: dict[str, str] = {}
    for etiqueta, valor in leer_markdown(ruta):
        campos[campo_canonico(etiqueta)] = valor.strip()
    return campos, ruta.read_text(encoding="utf-8")


def resumen_catalogo(ruta: Path, clave: str) -> str:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    items = datos.get("motivos") or datos.get("items") or []
    return "\n".join(
        f"- {item['id']}: {item['nombre']}"
        for item in items
        if isinstance(item, dict) and item.get("id")
    )


def prompt_ficha(contenido: str, motivos: str, causas: str) -> str:
    return (
        "Reporte de servicio anonimizado:\n\n"
        f"{contenido}\n\n"
        "Catálogo de motivos:\n"
        f"{motivos}\n\n"
        "Catálogo de causas:\n"
        f"{causas}\n\n"
        "Devolvé SOLO un objeto JSON válido con estas claves: "
        "motivo_id, causa_id, acciones, resultado, repuestos_usados, "
        "repuestos_recomendados, pendiente, tiempo_sitio, evidencias. "
        "Usá los IDs del catálogo. Si no hay dato, usá \"no registrado\". "
        "resultado debe ser Resuelto, Parcial, No resuelto o No registrado. "
        "evidencias debe ser un objeto con la misma clave y una cita textual "
        "del reporte o \"no registrado\". No inventes datos."
    )


def extraer_json(texto: str) -> dict[str, Any]:
    limpio = texto.strip()
    if limpio.startswith("```"):
        limpio = re.sub(r"^```(?:json)?\s*", "", limpio)
        limpio = re.sub(r"\s*```$", "", limpio)
    inicio = limpio.find("{")
    fin = limpio.rfind("}")
    if inicio != -1 and fin > inicio:
        limpio = limpio[inicio:fin + 1]
    try:
        datos = json.loads(limpio)
    except json.JSONDecodeError as error:
        raise ValueError(f"El modelo no devolvió JSON válido: {error}") from error
    if not isinstance(datos, dict):
        raise ValueError("El modelo no devolvió un objeto JSON.")
    return datos


def _texto(valor: Any) -> str:
    if isinstance(valor, list):
        return ", ".join(str(item) for item in valor)
    return str(valor).strip() if valor is not None else ""


def validar_ficha(
    datos: dict[str, Any],
    motivos: set[str],
    causas: set[str],
) -> dict[str, Any]:
    faltantes = [campo for campo in CAMPOS if campo not in datos]
    if faltantes:
        raise ValueError(f"Faltan campos en la ficha: {', '.join(faltantes)}")
    motivo = _texto(datos["motivo_id"])
    if motivo not in motivos | {"otro", "no registrado"}:
        raise ValueError(f"motivo_id inválido: {motivo}")
    causa = _texto(datos["causa_id"])
    if causa not in causas | {"no registrado"}:
        raise ValueError(f"causa_id inválido: {causa}")
    resultado = _texto(datos["resultado"])
    if resultado not in RESULTADOS:
        raise ValueError(f"resultado inválido: {resultado}")

    evidencias = datos.get("evidencias")
    if not isinstance(evidencias, dict):
        raise ValueError("La ficha no trae `evidencias`.")
    for campo in CAMPOS:
        if campo not in evidencias:
            raise ValueError(f"Falta evidencia para {campo}.")
        valor = _texto(datos[campo])
        cita = _texto(evidencias[campo])
        if valor != "no registrado" and not PATRON_CITA.search(cita):
            raise ValueError(f"{campo} no tiene cita válida.")
        if valor == "no registrado" and not cita:
            evidencias[campo] = "no registrado"

    acciones = _texto(datos["acciones"])
    ficha = {
        "reporte_id": datos.get("reporte_id", ""),
        "origen": "modelo",
        "motivo_id": motivo,
        "causa_id": causa,
        "acciones": acciones,
        "resultado": resultado,
        "repuestos_usados": _texto(datos["repuestos_usados"]),
        "repuestos_recomendados": _texto(datos["repuestos_recomendados"]),
        "pendiente": _texto(datos["pendiente"]),
        "tiempo_sitio": _texto(datos["tiempo_sitio"]),
        "calidad": {
            "sin_causa": causa == "no registrado",
            "sin_resultado": resultado == "No registrado",
            "procedimiento_vago": acciones in {"", "no registrado"},
        },
        "evidencias": {campo: _texto(evidencias[campo]) for campo in CAMPOS},
    }
    return ficha


def generar_metricas(ruta: Path, fila: dict[str, Any]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    existe = ruta.is_file()
    with ruta.open("a", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
        if not existe:
            escritor.writeheader()
        escritor.writerow(fila)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera fichas con modelo real o mock.")
    parser.add_argument("--fuentes", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--perfil", choices=("gemini",), default="gemini")
    parser.add_argument("--modo", choices=("mock", "real"), default="mock")
    parser.add_argument("--config", type=Path, default=Path("config/modelos.json"))
    parser.add_argument("--env", type=Path, default=Path(".env"))
    parser.add_argument("--max-reportes", type=int)
    parser.add_argument("--limite-usd", type=float)
    parser.add_argument("--metricas", type=Path, default=Path("metricas/fichas_modelo.csv"))
    opciones = parser.parse_args(argumentos)

    try:
        catalogos = cargar_catalogos()
        cliente = ClienteModelos(
            perfil=opciones.perfil,
            modo=opciones.modo,
            config=opciones.config,
            env=opciones.env,
        )
        motivos_txt = resumen_catalogo(Path("config/catalogos/motivos.json"), "motivos")
        causas_txt = resumen_catalogo(Path("config/catalogos/causas.json"), "items")
        motivos = {
            item["id"]
            for item in catalogos["motivos_catalogo"]["motivos"]
        }
        causas = {
            item["id"]
            for item in json.loads(
                Path("config/catalogos/causas.json").read_text(encoding="utf-8")
            )["items"]
        }
        rutas = sorted(opciones.fuentes.glob("R-*.md"))
        if opciones.max_reportes is not None:
            rutas = rutas[:opciones.max_reportes]
        if not rutas:
            raise ValueError(f"No hay fuentes R-*.md en {opciones.fuentes}.")

        opciones.salida.mkdir(parents=True, exist_ok=True)
        inicio = time.perf_counter()
        tokens_entrada = 0
        tokens_salida = 0
        costo = 0.0
        errores = 0

        errores_consecutivos = 0
        for ruta in rutas:
            try:
                campos, contenido = cargar_reporte(ruta)
                if opciones.modo == "mock":
                    ficha = construir_ficha(campos, ruta.stem, catalogos)
                    ficha["origen"] = "modelo"
                    respuesta = cliente.completar("mock")
                    tokens_entrada += respuesta.tokens_entrada
                    tokens_salida += respuesta.tokens_salida
                else:
                    respuesta = cliente.completar(
                        prompt_ficha(contenido, motivos_txt, causas_txt),
                        sistema="Sos un analista técnico. Respondés solo JSON válido y no inventás datos.",
                        max_tokens=1024,
                        response_mime_type="application/json",
                    )
                    datos = extraer_json(respuesta.texto)
                    datos["reporte_id"] = ruta.stem
                    ficha = validar_ficha(datos, motivos, causas)
                    tokens_entrada += respuesta.tokens_entrada
                    tokens_salida += respuesta.tokens_salida
                    costo += respuesta.costo_usd
                    if opciones.limite_usd is not None and costo > opciones.limite_usd:
                        raise ErrorModelo(
                            f"Límite de gasto superado: USD {costo:.4f} > {opciones.limite_usd:.2f}."
                        )

                destino = opciones.salida / f"{ruta.stem}.md"
                destino.write_text(renderizar_ficha(ficha), encoding="utf-8")
                errores_consecutivos = 0
                print(f"Ficha {ruta.stem}: {ficha['motivo_id']} / {ficha['resultado']}")
            except (OSError, ValueError, ErrorModelo) as error:
                errores += 1
                errores_consecutivos += 1
                print(f"Error en {ruta.name}: {error}", file=sys.stderr)
                if opciones.modo == "real" and errores_consecutivos >= 3:
                    print(
                        "Se detiene el piloto: 3 errores consecutivos.",
                        file=sys.stderr,
                    )
                    break

        duracion = time.perf_counter() - inicio
        if opciones.metricas:
            generar_metricas(opciones.metricas, {
                "fecha_utc": datetime.now(timezone.utc).isoformat(),
                "perfil": opciones.perfil,
                "modo": opciones.modo,
                "reportes": len(rutas),
                "tokens_entrada": tokens_entrada,
                "tokens_salida": tokens_salida,
                "costo_usd": round(costo, 6),
                "duracion_segundos": round(duracion, 3),
                "errores": errores,
            })
        print(
            f"Terminado: reportes={len(rutas)} errores={errores} "
            f"tokens={tokens_entrada}/{tokens_salida} costo=USD {costo:.4f}"
        )
        return 1 if errores else 0
    except (OSError, ValueError, ErrorModelo, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
