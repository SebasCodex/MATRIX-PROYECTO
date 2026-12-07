"""Calcula indicadores de servicio desde fichas y fuentes reales, sin IA."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import median
from typing import Any

try:
    from .comun import campo_canonico, leer_markdown
    from .guia_lineas import linea_de_modelo
except ImportError:
    from comun import campo_canonico, leer_markdown
    from guia_lineas import linea_de_modelo


NO_REGISTRADO = "no registrado"
PATRON_TIEMPO = re.compile(r"(\d+)\s*h\s*(\d{1,2})\s*min")
PATRON_HORA = re.compile(r"(\d{1,2}):(\d{2})")
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def grupo_servicio(motivo_id: str) -> str:
    if motivo_id == NO_REGISTRADO:
        return "sin motivo"
    if motivo_id in {"MOT-30", "MOT-34", "MOT-52"}:
        return "mantenimiento"
    if motivo_id in {"MOT-35", "MOT-37"}:
        return "instalación"
    if motivo_id in {"MOT-12", "MOT-32", "MOT-33", "MOT-51"}:
        return "calibración"
    if motivo_id in {"MOT-31", "MOT-36"}:
        return "diagnóstico"
    return "reparación"


def parsear_tiempo_sitio(texto: str) -> int | None:
    match = PATRON_TIEMPO.search(texto or "")
    if not match:
        return None
    return int(match.group(1)) * 60 + int(match.group(2))


def horas_facturables(minutos: int) -> int:
    return max(1, math.ceil(minutos / 60))


def tarifa(minutos: int, tarifa_hora: float, igv: float) -> float:
    return round(horas_facturables(minutos) * tarifa_hora * (1 + igv), 2)


def percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    if len(ordenados) == 1:
        return float(ordenados[0])
    posicion = (len(ordenados) - 1) * p
    base = int(math.floor(posicion))
    resto = posicion - base
    if base + 1 < len(ordenados):
        return ordenados[base] + resto * (ordenados[base + 1] - ordenados[base])
    return float(ordenados[base])


def _campo(texto: str, nombre: str) -> str:
    match = re.search(rf"- {re.escape(nombre)}: (.*)", texto)
    return match.group(1).strip() if match else ""


def leer_ficha(ruta: Path) -> dict[str, str]:
    texto = ruta.read_text(encoding="utf-8")
    return {
        "reporte": _campo(texto, "reporte_id") or ruta.stem,
        "motivo_id": _campo(texto, "motivo_id"),
        "causa_id": _campo(texto, "causa_id"),
        "resultado": _campo(texto, "resultado"),
        "tiempo_sitio": _campo(texto, "tiempo_sitio"),
        "repuestos_usados": _campo(texto, "repuestos_usados"),
        "repuestos_recomendados": _campo(texto, "repuestos_recomendados"),
        "pendiente": _campo(texto, "pendiente"),
    }


def leer_fuente(ruta: Path) -> dict[str, str]:
    campos: dict[str, str] = {}
    for etiqueta, valor in leer_markdown(ruta):
        campos[campo_canonico(etiqueta)] = valor.strip()
    return campos


def cargar_nombres(catalogo_motivos: Path, catalogo_causas: Path) -> tuple[dict[str, str], dict[str, str]]:
    motivos = json.loads(catalogo_motivos.read_text(encoding="utf-8"))
    causas = json.loads(catalogo_causas.read_text(encoding="utf-8"))
    nombres_motivos = {item["id"]: item["nombre"] for item in motivos["motivos"]}
    nombres_causas = {item["id"]: item["nombre"] for item in causas["items"]}
    return nombres_motivos, nombres_causas


def cargar_registros(
    fichas: Path,
    fuentes: Path,
    nombres_motivos: dict[str, str],
) -> tuple[list[dict[str, Any]], Counter[str]]:
    registros: list[dict[str, Any]] = []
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
        minutos = parsear_tiempo_sitio(ficha["tiempo_sitio"])
        fecha_texto = campos.get("fecha", "")
        fecha = None
        try:
            fecha = date.fromisoformat(fecha_texto) if fecha_texto else None
        except ValueError:
            descartes["fecha_invalida"] += 1
        motivo_id = ficha["motivo_id"]
        tipo = grupo_servicio(motivo_id)
        if minutos is None:
            descartes["sin_tiempo"] += 1
        registros.append({
            **ficha,
            "linea": linea,
            "tipo_servicio": tipo,
            "minutos": minutos,
            "fecha": fecha,
            "mes": fecha.strftime("%Y-%m") if fecha else None,
            "dia_semana": DIAS[fecha.weekday()] if fecha else None,
            "hora_llegada": campos.get("hora_llegada", ""),
            "tecnico": campos.get("tecnico", ""),
            "cliente": campos.get("cliente", ""),
        })
    return registros, descartes


def agrupar_tiempos(registros: list[dict[str, Any]]) -> dict[tuple[str, str], list[int]]:
    grupos: dict[tuple[str, str], list[int]] = defaultdict(list)
    for registro in registros:
        if registro["minutos"] is not None:
            grupos[(registro["tipo_servicio"], registro["linea"])].append(registro["minutos"])
    return grupos


def resumen_tiempos(grupos: dict[tuple[str, str], list[int]]) -> list[dict[str, Any]]:
    filas = []
    for (tipo, linea), valores in sorted(grupos.items()):
        filas.append({
            "tipo_servicio": tipo,
            "linea": linea,
            "casos": len(valores),
            "mediana_min": round(median(valores), 1),
            "p75_min": round(percentil(valores, 0.75), 1),
        })
    return filas


def resumen_tarifario(
    grupos: dict[tuple[str, str], list[int]],
    tarifa_hora: float,
    igv: float,
) -> list[dict[str, Any]]:
    filas = []
    for (tipo, linea), valores in sorted(grupos.items()):
        mediana = median(valores)
        filas.append({
            "tipo_servicio": tipo,
            "linea": linea,
            "horas_estandar": horas_facturables(round(mediana)),
            "tarifa_sin_igv": round(horas_facturables(round(mediana)) * tarifa_hora, 2),
            "tarifa_con_igv": tarifa(round(mediana), tarifa_hora, igv),
        })
    return filas


def resumen_mensual(
    registros: list[dict[str, Any]],
    tarifa_hora: float,
    igv: float,
) -> list[dict[str, Any]]:
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for registro in registros:
        if registro["mes"] and registro["minutos"] is not None:
            grupos[registro["mes"]].append(registro)
    filas = []
    for mes, items in sorted(grupos.items()):
        horas = sum(horas_facturables(item["minutos"]) for item in items)
        monto = sum(tarifa(item["minutos"], tarifa_hora, igv) for item in items)
        filas.append({
            "mes": mes,
            "casos": len(items),
            "horas_facturables": horas,
            "monto_estimado": round(monto, 2),
        })
    return filas


def resumen_dia_hora(registros: list[dict[str, Any]]) -> tuple[Counter[str], Counter[str]]:
    dias: Counter[str] = Counter()
    horas: Counter[str] = Counter()
    for registro in registros:
        if registro["dia_semana"]:
            dias[registro["dia_semana"]] += 1
        match = PATRON_HORA.search(registro["hora_llegada"])
        if match:
            horas[f"{int(match.group(1)):02d}:00"] += 1
    return dias, horas


def resumen_fallas(
    registros: list[dict[str, Any]],
    nombres_motivos: dict[str, str],
    nombres_causas: dict[str, str],
) -> dict[str, Any]:
    por_linea: dict[str, Any] = {}
    for linea in ("DTF", "Sublimación", "UV", "Láser", "Ecosolvente"):
        items = [registro for registro in registros if registro["linea"] == linea]
        motivos = Counter(
            nombres_motivos.get(registro["motivo_id"], registro["motivo_id"])
            for registro in items
            if registro["motivo_id"] not in {NO_REGISTRADO, "MOT-31"}
        )
        causas = Counter(
            nombres_causas.get(registro["causa_id"], registro["causa_id"])
            for registro in items
            if registro["causa_id"] not in {NO_REGISTRADO, ""}
        )
        repuestos = Counter(
            registro["repuestos_usados"]
            for registro in items
            if registro["repuestos_usados"] not in {NO_REGISTRADO, ""}
        )
        por_linea[linea] = {
            "motivos": motivos.most_common(5),
            "causas": causas.most_common(5),
            "repuestos": repuestos.most_common(5),
        }
    return por_linea


def indice_tecnicos(registros: list[dict[str, Any]]) -> list[dict[str, Any]]:
    con_tiempo = [registro for registro in registros if registro["minutos"] is not None]
    medianas_tipo: dict[str, float] = {}
    por_tipo: dict[str, list[int]] = defaultdict(list)
    for registro in con_tiempo:
        por_tipo[registro["tipo_servicio"]].append(registro["minutos"])
    for tipo, valores in por_tipo.items():
        medianas_tipo[tipo] = median(valores)

    por_tecnico: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for registro in con_tiempo:
        if registro["tecnico"]:
            por_tecnico[registro["tecnico"]].append(registro)

    filas = []
    for tecnico, items in sorted(por_tecnico.items()):
        ratios = [
            item["minutos"] / medianas_tipo[item["tipo_servicio"]]
            for item in items
            if medianas_tipo.get(item["tipo_servicio"], 0) > 0
        ]
        filas.append({
            "tecnico": tecnico,
            "casos": len(items),
            "mediana_min": round(median([item["minutos"] for item in items]), 1),
            "indice_ajustado": round(median(ratios), 3) if ratios else None,
        })
    return filas


def cargar_clientes(datos_privados: Path) -> dict[str, str]:
    ruta = datos_privados / "tabla_codigos.csv"
    if not ruta.is_file():
        return {}
    with ruta.open("r", encoding="utf-8", newline="") as archivo:
        return {
            fila["codigo"]: fila["valor_original"]
            for fila in csv.DictReader(archivo)
            if fila.get("tipo") == "cliente"
        }


def posventa(
    registros: list[dict[str, Any]],
    datos_privados: Path,
    salida: Path,
) -> list[dict[str, str]]:
    clientes = cargar_clientes(datos_privados)
    filas = []
    for registro in registros:
        abierto = registro["resultado"] in {"Parcial", "No resuelto"}
        recomendado = registro["repuestos_recomendados"] not in {NO_REGISTRADO, ""}
        if not (abierto or recomendado):
            continue
        filas.append({
            "reporte": registro["reporte"],
            "cliente": clientes.get(registro["cliente"], registro["cliente"]),
            "resultado": registro["resultado"],
            "pendiente": registro["pendiente"],
            "repuestos_recomendados": registro["repuestos_recomendados"],
        })
    if filas:
        salida.parent.mkdir(parents=True, exist_ok=True)
        with salida.open("w", encoding="utf-8-sig", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=list(filas[0].keys()))
            escritor.writeheader()
            escritor.writerows(filas)
    return filas


def resumen_global(
    registros: list[dict[str, Any]],
    tarifa_hora: float,
    igv: float,
) -> dict[str, Any]:
    con_tiempo = [registro for registro in registros if registro["minutos"] is not None]
    valores = [registro["minutos"] for registro in con_tiempo]
    lineas = Counter(registro["linea"] for registro in con_tiempo)
    return {
        "servicios": len(con_tiempo),
        "mediana_min": round(median(valores), 1) if valores else None,
        "p75_min": round(percentil(valores, 0.75), 1) if valores else None,
        "horas_facturables": sum(horas_facturables(valor) for valor in valores),
        "monto_estimado": round(
            sum(tarifa(valor, tarifa_hora, igv) for valor in valores),
            2,
        ),
        "linea_top": lineas.most_common(1)[0] if lineas else ("sin línea", 0),
    }


def renderizar(
    tiempos: list[dict[str, Any]],
    tarifario: list[dict[str, Any]],
    mensual: list[dict[str, Any]],
    dias: Counter[str],
    horas: Counter[str],
    fallas: dict[str, Any],
    tecnicos: list[dict[str, Any]],
    posventa_total: int,
    descartes: Counter[str],
    igv: float,
    resumen: dict[str, Any],
) -> str:
    lineas = [
        "# Indicadores de servicio",
        "",
        "> Calculado con scripts sobre fichas y fuentes reales anonimizadas. No usa IA.",
        f"> Tarifa base: USD 40 por hora o fracción; IGV {igv * 100:.0f} %.",
        "",
        "## Cobertura",
        "",
        f"- Reportes con línea y tiempo: {sum(fila['casos'] for fila in tiempos)}.",
        f"- Descartados: {', '.join(f'{k}={v}' for k, v in sorted(descartes.items())) or 'ninguno'}.",
        "",
        "## Resumen ejecutivo",
        "",
        f"- Servicios con tiempo: {resumen['servicios']}.",
        f"- Mediana global: {resumen['mediana_min']} min; P75: {resumen['p75_min']} min.",
        f"- Horas facturables: {resumen['horas_facturables']}; monto estimado: USD {resumen['monto_estimado']:.2f}.",
        f"- Línea con más casos: {resumen['linea_top'][0]} ({resumen['linea_top'][1]}).",
        f"- Posventa local: {posventa_total} casos.",
        "",
        "## Tiempo en sitio por tipo y línea",
        "",
        "| Tipo | Línea | Casos | Mediana | P75 |",
        "|---|---|---:|---:|---:|",
    ]
    for fila in tiempos:
        lineas.append(
            f"| {fila['tipo_servicio']} | {fila['linea']} | {fila['casos']} | "
            f"{fila['mediana_min']} min | {fila['p75_min']} min |"
        )
    lineas.extend([
        "",
        "## Tarifario base",
        "",
        "| Tipo | Línea | Horas estándar | Sin IGV | Con IGV |",
        "|---|---|---:|---:|---:|",
    ])
    for fila in tarifario:
        lineas.append(
            f"| {fila['tipo_servicio']} | {fila['linea']} | {fila['horas_estandar']} | "
            f"USD {fila['tarifa_sin_igv']:.2f} | USD {fila['tarifa_con_igv']:.2f} |"
        )
    lineas.extend([
        "",
        "## Facturación mensual estimada",
        "",
        "> La muestra depende de qué carpetas se digitalizaron; no representa la facturación total.",
        "",
        "| Mes | Casos | Horas facturables | Monto estimado |",
        "|---|---:|---:|---:|",
    ])
    for fila in mensual:
        lineas.append(
            f"| {fila['mes']} | {fila['casos']} | {fila['horas_facturables']} | "
            f"USD {fila['monto_estimado']:.2f} |"
        )
    lineas.extend([
        "",
        "## Servicios por día y hora",
        "",
        "**Día:** " + ", ".join(f"{dia}: {dias[dia]}" for dia in DIAS if dias[dia]) + ".",
        "",
        "**Hora de llegada:** " + ", ".join(f"{hora}: {horas[hora]}" for hora in sorted(horas)) + ".",
        "",
        "## Fallas, causas y repuestos por línea",
        "",
    ])
    for linea, datos in fallas.items():
        lineas.append(f"### {linea}")
        lineas.append("")
        lineas.append("- Motivos: " + (", ".join(f"{n} ({c})" for n, c in datos["motivos"]) or "no registrado") + ".")
        lineas.append("- Causas: " + (", ".join(f"{n} ({c})" for n, c in datos["causas"]) or "no registrado") + ".")
        lineas.append("- Repuestos: " + (", ".join(f"{n} ({c})" for n, c in datos["repuestos"]) or "no registrado") + ".")
        lineas.append("")
    lineas.extend([
        "## Índice de tiempo por técnico",
        "",
        "> Uso interno de Coordinación. Índice 1,0 = tiempo esperado para el mismo tipo de servicio.",
        "",
        "| Técnico | Casos | Mediana | Índice ajustado |",
        "|---|---:|---:|---:|",
    ])
    for fila in tecnicos[:10]:
        lineas.append(
            f"| {fila['tecnico']} | {fila['casos']} | {fila['mediana_min']} min | "
            f"{fila['indice_ajustado'] if fila['indice_ajustado'] is not None else 'n/d'} |"
        )
    lineas.extend([
        "",
        "## Posventa",
        "",
        f"- Casos abiertos o con repuesto recomendado: {posventa_total}. El detalle con nombres se guarda solo en local.",
        "",
        "## Confianza",
        "",
        "- Los tiempos ambiguos se calculan y quedan marcados en la ficha; no se corrigieron.",
        "- La facturación es una estimación, no una liquidación.",
        "- Las cifras se recalculan ejecutando el script; no se editan a mano.",
        "",
    ])
    return "\n".join(lineas) + "\n"


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Calcula indicadores desde fichas reales.")
    parser.add_argument("--fichas", type=Path, required=True)
    parser.add_argument("--fuentes", type=Path, required=True)
    parser.add_argument("--catalogo-motivos", type=Path, default=Path("config/catalogos/motivos.json"))
    parser.add_argument("--catalogo-causas", type=Path, default=Path("config/catalogos/causas.json"))
    parser.add_argument("--salida", type=Path, default=Path("docs/indicadores.md"))
    parser.add_argument("--json-salida", type=Path)
    parser.add_argument("--datos-privados", type=Path, default=Path("datos_privados"))
    parser.add_argument("--salida-posventa", type=Path, default=Path("resultados_privados/posventa.csv"))
    parser.add_argument("--tarifa-hora", type=float, default=40.0)
    parser.add_argument("--igv", type=float, default=0.18)
    opciones = parser.parse_args(argumentos)

    try:
        nombres_motivos, nombres_causas = cargar_nombres(
            opciones.catalogo_motivos,
            opciones.catalogo_causas,
        )
        registros, descartes = cargar_registros(
            opciones.fichas,
            opciones.fuentes,
            nombres_motivos,
        )
        grupos = agrupar_tiempos(registros)
        tiempos = resumen_tiempos(grupos)
        tarifario = resumen_tarifario(grupos, opciones.tarifa_hora, opciones.igv)
        mensual = resumen_mensual(registros, opciones.tarifa_hora, opciones.igv)
        dias, horas = resumen_dia_hora(registros)
        fallas = resumen_fallas(registros, nombres_motivos, nombres_causas)
        tecnicos = indice_tecnicos(registros)
        filas_posventa = posventa(registros, opciones.datos_privados, opciones.salida_posventa)
        resumen = resumen_global(registros, opciones.tarifa_hora, opciones.igv)

        contenido = renderizar(
            tiempos,
            tarifario,
            mensual,
            dias,
            horas,
            fallas,
            tecnicos,
            len(filas_posventa),
            descartes,
            opciones.igv,
            resumen,
        )
        opciones.salida.parent.mkdir(parents=True, exist_ok=True)
        opciones.salida.write_text(contenido, encoding="utf-8")
        if opciones.json_salida:
            opciones.json_salida.parent.mkdir(parents=True, exist_ok=True)
            opciones.json_salida.write_text(
                json.dumps(
                    {
                        "tiempos": tiempos,
                        "tarifario": tarifario,
                        "mensual": mensual,
                        "dias": dict(dias),
                        "horas": dict(horas),
                        "fallas": fallas,
                        "tecnicos": tecnicos,
                        "posventa_casos": len(filas_posventa),
                        "descartes": dict(descartes),
                    },
                    ensure_ascii=False,
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )
        print(f"Indicadores generados: {opciones.salida} registros={len(registros)}")
        print(f"Posventa local: {len(filas_posventa)} casos en {opciones.salida_posventa}")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
