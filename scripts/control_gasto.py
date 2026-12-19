"""Calcula el gasto real acumulado y bloquea lotes que puedan superar el 80%."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


COLUMNAS_LOTES = [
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
]


def gasto_acumulado(registro: Path, perfil: str) -> float:
    if not registro.is_file():
        return 0.0
    with registro.open("r", encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != COLUMNAS_LOTES:
            raise ValueError(f"Formato de CSV de lotes incompatible: {registro}")
        return sum(
            float(fila["costo_usd"])
            for fila in lector
            if fila["modo"] == "real" and fila["perfil"] == perfil
        )


def costo_maximo_lote(
    tokens_entrada_estimados: int,
    max_salida_tokens: int,
    tarifa: dict[str, Any],
) -> float:
    valor_entrada = tarifa.get("entrada_usd_por_millon_tokens")
    valor_salida = tarifa.get("salida_usd_por_millon_tokens")
    if not isinstance(valor_entrada, (int, float)) or not isinstance(valor_salida, (int, float)):
        raise ValueError("Las tarifas reales de Gemini no están verificadas; no se puede calcular el tope.")
    entrada = float(valor_entrada)
    salida = float(valor_salida)
    if min(entrada, salida) < 0:
        raise ValueError("Las tarifas no pueden ser negativas.")
    if tokens_entrada_estimados < 0 or max_salida_tokens < 0:
        raise ValueError("Los tokens estimados no pueden ser negativos.")
    return (
        tokens_entrada_estimados * entrada + max_salida_tokens * salida
    ) / 1_000_000


def comprobar_tope_antes_de_llamada(
    perfil: str,
    registro: Path,
    limite_usd: float,
    tokens_entrada_estimados: int,
    max_salida_tokens: int,
    tarifa: dict[str, Any],
) -> tuple[float, float]:
    if limite_usd <= 0:
        raise ValueError("El límite de gasto debe ser mayor que cero.")
    acumulado = gasto_acumulado(registro, perfil)
    maximo_lote = costo_maximo_lote(
        tokens_entrada_estimados,
        max_salida_tokens,
        tarifa,
    )
    umbral = limite_usd * 0.8
    print(
        f"Previsión antes de API {perfil}: lote hasta USD {maximo_lote:.6f}; "
        f"acumulado USD {acumulado:.6f}; umbral de parada USD {umbral:.2f}."
    )
    if acumulado + maximo_lote >= umbral:
        raise ValueError(
            f"Se detiene antes de la llamada: el máximo estimado alcanzaría el 80% "
            f"del límite de {perfil}."
        )
    return acumulado, maximo_lote


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registro", type=Path, default=Path("metricas/lotes.csv"))
    parser.add_argument("--tarifas", type=Path, default=Path("config/tarifas.json"))
    parser.add_argument("--perfil", choices=("gemini",), required=True)
    parser.add_argument("--limite-usd", type=float, required=True)
    parser.add_argument("--tokens-entrada-estimados", type=int, default=0)
    parser.add_argument("--max-salida-tokens", type=int, default=0)
    opciones = parser.parse_args(argumentos)
    try:
        with opciones.tarifas.open("r", encoding="utf-8") as archivo:
            tarifas = json.load(archivo)
        tarifa = tarifas["perfiles"][opciones.perfil]
        acumulado = gasto_acumulado(opciones.registro, opciones.perfil)
        print(f"Gasto real acumulado {opciones.perfil}: USD {acumulado:.6f}")
        if opciones.tokens_entrada_estimados or opciones.max_salida_tokens:
            comprobar_tope_antes_de_llamada(
                opciones.perfil,
                opciones.registro,
                opciones.limite_usd,
                opciones.tokens_entrada_estimados,
                opciones.max_salida_tokens,
                tarifa,
            )
        return 0
    except (OSError, KeyError, ValueError, json.JSONDecodeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
