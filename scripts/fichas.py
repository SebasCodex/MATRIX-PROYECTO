
"""Generación de fichas técnicas MATRIX."""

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

# Permite ejecutar el archivo directamente o importarlo desde las pruebas.
try:
    from .catalogos import (
        cargar_catalogo as cargar_catalogo_motivos,
        clasificar_texto,
    )
    from .comun import campo_canonico, leer_markdown, normalizar
except ImportError:
    from catalogos import (
        cargar_catalogo as cargar_catalogo_motivos,
        clasificar_texto,
    )
    from comun import campo_canonico, leer_markdown, normalizar


NO_REGISTRADO = "no registrado"
DIRECTORIO_CATALOGOS = Path(__file__).resolve().parent.parent / "config" / "catalogos"

CAMPOS_FICHA = (
    "motivo_id",
    "causa_id",
    "acciones",
    "resultado",
    "repuestos_usados",
    "repuestos_recomendados",
    "pendiente",
    "tiempo_sitio",
)

COLUMNAS_METRICAS = (
    "fecha_utc",
    "perfil",
    "lote",
    "reportes",
    "tokens_entrada",
    "tokens_salida",
    "costo_usd",
    "duracion_segundos",
    "errores",
)

_CATALOGOS: dict[str, Any] | None = None


def _leer_catalogo(nombre: str, clave_lista: str) -> list[tuple[str, list[str]]]:
    ruta = DIRECTORIO_CATALOGOS / nombre
    if not ruta.is_file():
        return []
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    items = datos.get(clave_lista) or datos.get("items") or []
    entradas: list[tuple[str, list[str]]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        identificador = str(item.get("id", "")).strip()
        if not identificador:
            continue
        frases = [
            str(valor)
            for valor in [item.get("nombre", ""), *item.get("variantes", [])]
            if str(valor).strip()
        ]
        frases = sorted(
            {normalizar(frase) for frase in frases},
            key=len,
            reverse=True,
        )
        if frases:
            entradas.append((identificador, frases))
    return entradas


def cargar_catalogos() -> dict[str, Any]:
    global _CATALOGOS
    if _CATALOGOS is None:
        _CATALOGOS = {
            "motivos": _leer_catalogo("motivos.json", "motivos"),
            "causas": _leer_catalogo("causas.json", "items"),
            "motivos_catalogo": cargar_catalogo_motivos(),
        }
    return _CATALOGOS


def buscar_catalogo(
    texto: str,
    entradas: list[tuple[str, list[str]]],
) -> str | None:
    if not texto or texto == NO_REGISTRADO:
        return None
    normalizado = normalizar(texto)
    if not normalizado:
        return None
    for identificador, frases in entradas:
        for frase in frases:
            if re.search(
                r"(?<!\w)" + re.escape(frase) + r"(?!\w)",
                normalizado,
            ):
                return identificador
    return None


def leer_origen_yaml(ruta: Path) -> str:
    """Lee el campo origen del encabezado YAML."""
    lineas = ruta.read_text(encoding="utf-8").splitlines()

    if not lineas or lineas[0].strip() != "---":
        return NO_REGISTRADO

    for linea in lineas[1:]:
        if linea.strip() == "---":
            break

        if ":" not in linea:
            continue

        clave, valor = linea.split(":", 1)

        if clave.strip() == "origen":
            return valor.strip().strip("\"'") or NO_REGISTRADO

    return NO_REGISTRADO


def leer_reporte(ruta: Path) -> dict[str, str]:
    """Lee un reporte y normaliza sus etiquetas."""
    campos: dict[str, str] = {}

    for etiqueta, valor in leer_markdown(ruta):
        clave = campo_canonico(etiqueta)
        campos[clave] = valor.strip()

    campos["origen"] = leer_origen_yaml(ruta)

    return campos


def obtener_campo(campos: dict[str, str], clave: str) -> str:
    """Devuelve un campo o 'no registrado' si está vacío."""
    return campos.get(clave, "").strip() or NO_REGISTRADO


def clasificar_resultado(conclusion: str) -> str:
    """Clasifica solo conclusiones o estados con evidencia explícita."""
    if conclusion == NO_REGISTRADO:
        return "No registrado"

    texto = conclusion.casefold()

    no_resuelto = (
        "no se resolvió",
        "no se resolvio",
        "no se pudo",
        "no se logró",
        "no se logro",
        "continúa la falla",
        "continua la falla",
        "sigue la falla",
        "persiste",
        "sigue igual",
        "no volvió al rango",
        "no volvio al rango",
        "no funcionó",
        "no funciono",
        "se tiene que volver a revisar",
        "volver a revisar",
        "queda pendiente",
        "quedó pendiente",
        "quedo pendiente",
        "inoperativo",
        "falta poner",
        "falta instalar",
        "falta licencia",
    )

    if any(frase in texto for frase in no_resuelto):
        return "No resuelto"

    parcial = (
        "parcial",
        "con limitación",
        "con limitacion",
        "queda operativa con",
        "quedó operativa con",
        "quedo operativa con",
        "temporal",
        "provisional",
    )

    if any(frase in texto for frase in parcial):
        return "Parcial"

    resuelto = (
        "resuelto",
        "solucionado",
        "se solucionó",
        "se soluciono",
        "volvió al rango",
        "volvio al rango",
        "no se observó fuga",
        "no se observo fuga",
        "quedó operativo",
        "quedo operativo",
        "quedó operativa",
        "quedo operativa",
        "operativo",
        "maquina operativa",
        "máquina operativa",
        "instalación concluida",
        "instalacion concluida",
        "se recuperó",
        "se recupero",
        "funcionando correctamente",
        "sin fallas",
    )

    if any(frase in texto for frase in resuelto):
        return "Resuelto"

    return "No registrado"


def evidencia(valor: str, reporte_id: str) -> str:
    """Asocia el texto original con su reporte de procedencia."""
    if valor == NO_REGISTRADO:
        return NO_REGISTRADO

    return f"{valor} [{reporte_id}]"


_PATRON_HORA = re.compile(r"(\d{1,2}):(\d{2})")


def calcular_tiempo_sitio(
    llegada: str,
    salida: str,
    reporte_id: str,
) -> tuple[str, str]:
    """Calcula la diferencia entre llegada y salida, marcando horas ambiguas."""
    if llegada == NO_REGISTRADO or salida == NO_REGISTRADO:
        return NO_REGISTRADO, NO_REGISTRADO

    inicio = _PATRON_HORA.search(llegada)
    fin = _PATRON_HORA.search(salida)
    if not inicio or not fin:
        return NO_REGISTRADO, NO_REGISTRADO

    minutos_inicio = int(inicio.group(1)) * 60 + int(inicio.group(2))
    minutos_fin = int(fin.group(1)) * 60 + int(fin.group(2))
    duracion = minutos_fin - minutos_inicio
    if duracion < 0:
        duracion += 24 * 60

    texto = f"{duracion // 60} h {duracion % 60:02d} min"
    if "[sin AM/PM]" in llegada or "[sin AM/PM]" in salida:
        texto += " [hora ambigua]"
    detalle = f"llegada {llegada}; salida {salida} [{reporte_id}]"
    return texto, detalle


def construir_ficha(
    campos: dict[str, str],
    reporte_id: str,
    catalogos: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construye una ficha sin inventar información."""

    catalogos = catalogos or cargar_catalogos()
    motivo = obtener_campo(campos, "motivo")
    causa = obtener_campo(campos, "causa")
    procedimiento = obtener_campo(campos, "procedimiento")
    conclusion = obtener_campo(campos, "conclusion")
    estado_equipo = obtener_campo(campos, "estado_equipo")
    repuestos = obtener_campo(campos, "repuestos")
    repuestos_recomendados = obtener_campo(
        campos, "repuestos_recomendados"
    )
    pendiente = obtener_campo(campos, "pendiente")
    modelo = obtener_campo(campos, "modelo")
    maquina = ""
    for clave in ("serie", "codigo_equipo"):
        valor = campos.get(clave, "")
        coincidencia = re.search(r"EQ-\d{4}-\d{2}", valor)
        if coincidencia:
            maquina = coincidencia.group(0)
            break
    if not maquina:
        maquina = NO_REGISTRADO

    if motivo == NO_REGISTRADO:
        motivo_id = NO_REGISTRADO
    else:
        motivo_id = clasificar_texto(
            motivo,
            catalogos["motivos_catalogo"],
        )["motivo_id"]

    causa_texto = causa if causa != NO_REGISTRADO else conclusion
    causa_id = (
        buscar_catalogo(causa_texto, catalogos["causas"])
        or NO_REGISTRADO
    )

    texto_resultado = (
        conclusion if conclusion != NO_REGISTRADO else estado_equipo
    )
    resultado = clasificar_resultado(texto_resultado)
    texto_evidencia_resultado = texto_resultado
    if resultado == "No registrado" and estado_equipo != NO_REGISTRADO:
        resultado_estado = clasificar_resultado(estado_equipo)
        if resultado_estado != "No registrado":
            resultado = resultado_estado
            texto_evidencia_resultado = estado_equipo

    tiempo_sitio, evidencia_tiempo = calcular_tiempo_sitio(
        obtener_campo(campos, "hora_llegada"),
        obtener_campo(campos, "hora_salida"),
        reporte_id,
    )

    ficha = {
        "reporte_id": reporte_id,
        "origen": obtener_campo(campos, "origen"),
        "modelo": modelo,
        "maquina": maquina,
        "motivo_id": motivo_id,
        "causa_id": causa_id,
        "acciones": procedimiento,
        "resultado": resultado,
        "repuestos_usados": repuestos,
        "repuestos_recomendados": repuestos_recomendados,
        "pendiente": pendiente,
        "tiempo_sitio": tiempo_sitio,
        "calidad": {
            "sin_causa": causa_id == NO_REGISTRADO,
            "sin_resultado": resultado == "No registrado",
            "procedimiento_vago": procedimiento == NO_REGISTRADO,
        },
        "evidencias": {
            "motivo_id": evidencia(motivo, reporte_id),
            "causa_id": evidencia(causa_texto, reporte_id),
            "acciones": evidencia(procedimiento, reporte_id),
            "resultado": evidencia(texto_evidencia_resultado, reporte_id),
            "repuestos_usados": evidencia(repuestos, reporte_id),
            "repuestos_recomendados": evidencia(
                repuestos_recomendados, reporte_id
            ),
            "pendiente": evidencia(pendiente, reporte_id),
            "tiempo_sitio": evidencia_tiempo,
        },
    }

    return ficha


def renderizar_ficha(ficha: dict[str, Any]) -> str:
    """Convierte una ficha en un documento Markdown."""
    lineas = [
        f"# Ficha técnica {ficha['reporte_id']}",
        "",
        "## Identificación",
        "",
        f"- reporte_id: {ficha['reporte_id']}",
        f"- origen: {ficha['origen']}",
        f"- modelo: {ficha.get('modelo', NO_REGISTRADO)}",
        f"- maquina: {ficha.get('maquina', NO_REGISTRADO)}",
        "",
        "## Información técnica",
        "",
    ]

    for campo in CAMPOS_FICHA:
        lineas.append(f"- {campo}: {ficha[campo]}")

    lineas.extend([
        "",
        "## Calidad de la información",
        "",
    ])

    for campo, valor in ficha["calidad"].items():
        lineas.append(f"- {campo}: {str(valor).lower()}")

    lineas.extend([
        "",
        "## Evidencias",
        "",
    ])

    for campo in CAMPOS_FICHA:
        lineas.append(f"- {campo}: {ficha['evidencias'][campo]}")

    enlaces: list[str] = []
    motivo_id = ficha.get("motivo_id", NO_REGISTRADO)
    if motivo_id != NO_REGISTRADO:
        nombre_motivo = next(
            (
                item["nombre"]
                for item in cargar_catalogos()["motivos_catalogo"]["motivos"]
                if item["id"] == motivo_id
            ),
            NO_REGISTRADO,
        )
        if nombre_motivo != NO_REGISTRADO:
            enlaces.append(
                f"[[falla-{normalizar(motivo_id).replace(' ', '-')}-"
                f"{normalizar(nombre_motivo).replace(' ', '-')}]]"
            )
    modelo = ficha.get("modelo", NO_REGISTRADO)
    if modelo != NO_REGISTRADO:
        enlaces.append(f"[[modelo-{normalizar(modelo).replace(' ', '-')}]]")
    maquina = ficha.get("maquina", NO_REGISTRADO)
    if maquina != NO_REGISTRADO:
        enlaces.append(f"[[maquina-{normalizar(maquina).replace(' ', '-')}]]")
    procedimiento = ficha.get("acciones", NO_REGISTRADO)
    if procedimiento != NO_REGISTRADO:
        enlaces.append(
            f"[[procedimiento-{normalizar(procedimiento).replace(' ', '-')}]]"
        )
    for campo in ("repuestos_usados", "repuestos_recomendados"):
        repuesto = ficha.get(campo, NO_REGISTRADO)
        if repuesto != NO_REGISTRADO:
            enlaces.append(
                f"[[repuesto-{normalizar(repuesto).replace(' ', '-')}]]"
            )
    if enlaces:
        lineas.extend(["", "## Enlaces wiki", "", *[f"- {enlace}" for enlace in dict.fromkeys(enlaces)]])

    return "\n".join(lineas) + "\n"


def guardar_si_cambia(ruta: Path, contenido: str) -> None:
    """Evita reescribir archivos cuyo contenido no cambió."""
    ruta.parent.mkdir(parents=True, exist_ok=True)

    if ruta.is_file():
        anterior = ruta.read_text(encoding="utf-8")
        if anterior == contenido:
            return

    ruta.write_text(contenido, encoding="utf-8")


def registrar_metricas(
    ruta: Path,
    perfil: str,
    reportes: int,
    tokens_entrada: int,
    tokens_salida: int,
    duracion: float,
    errores: int,
) -> None:
    """Registra métricas del procesamiento local."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    existe = ruta.is_file()

    with ruta.open("a", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=COLUMNAS_METRICAS,
        )

        if not existe:
            escritor.writeheader()

        escritor.writerow({
            "fecha_utc": datetime.now(timezone.utc).isoformat(),
            "perfil": perfil,
            "lote": 1,
            "reportes": reportes,
            "tokens_entrada": tokens_entrada,
            "tokens_salida": tokens_salida,
            "costo_usd": "no_aplica_procesamiento_local",
            "duracion_segundos": round(duracion, 3),
            "errores": errores,
        })


def ejecutar(
    fuentes: Path,
    salida: Path,
    perfil: str,
    metricas: Path,
    max_reportes: int | None,
) -> int:
    """Procesa reportes y genera sus fichas locales."""

    if not fuentes.is_dir():
        raise ValueError(f"No existe el directorio de fuentes: {fuentes}")

    rutas = sorted(
        ruta for ruta in fuentes.glob("R-*.md")
        if ruta.is_file()
    )

    if not rutas:
        raise ValueError(f"No se encontraron reportes en {fuentes}.")

    if max_reportes is not None:
        if max_reportes < 1:
            raise ValueError("--max-reportes debe ser positivo.")
        rutas = rutas[:max_reportes]

    inicio = time.perf_counter()
    tokens_entrada = 0
    tokens_salida = 0
    errores = 0

    for ruta in rutas:
        try:
            campos = leer_reporte(ruta)
            ficha = construir_ficha(campos, ruta.stem)
            contenido = renderizar_ficha(ficha)

            guardar_si_cambia(
                salida / f"{ruta.stem}.md",
                contenido,
            )

            tokens_entrada += (
                len(ruta.read_text(encoding="utf-8")) + 3
            ) // 4

            tokens_salida += (len(contenido) + 3) // 4

            print(f"Ficha generada: {ruta.stem}")

        except (OSError, ValueError, KeyError) as error:
            errores += 1
            print(f"Error en {ruta.name}: {error}", file=sys.stderr)

    duracion = time.perf_counter() - inicio

    registrar_metricas(
        metricas,
        perfil,
        len(rutas),
        tokens_entrada,
        tokens_salida,
        duracion,
        errores,
    )

    print(
        f"Proceso terminado: reportes={len(rutas)}, "
        f"errores={errores}, duracion={duracion:.2f}s"
    )

    return 1 if errores else 0


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generación de fichas técnicas MATRIX."
    )

    parser.add_argument("--fuentes", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument(
        "--perfil",
        choices=("gemini",),
        default="gemini",
    )
    parser.add_argument(
        "--metricas",
        type=Path,
        default=Path("metricas/fichas.csv"),
    )
    parser.add_argument("--max-reportes", type=int)

    opciones = parser.parse_args(argumentos)

    try:
        return ejecutar(
            opciones.fuentes,
            opciones.salida,
            opciones.perfil,
            opciones.metricas,
            opciones.max_reportes,
        )
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
