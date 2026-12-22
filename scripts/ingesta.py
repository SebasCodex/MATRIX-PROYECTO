
"""Ingiere fuentes anonimizadas en wikis simuladas; el modo real sigue bloqueado."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from comun import campo_canonico, leer_markdown, normalizar, quitar_acentos
from catalogos import (
    cargar_catalogo,
    clasificar_texto,
    nombre_archivo_motivo,
)
from verificar_anonimizacion import claves_de_busqueda, leer_csv_privado
from anonimizar import COLUMNAS_TABLA


RAIZ = Path(__file__).resolve().parents[1]
RUTA_CATALOGO_MOTIVOS = RAIZ / "config" / "catalogos" / "motivos.json"
RUTA_ESQUEMA_WIKI = RAIZ / "config" / "esquema_wiki.json"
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
REGEX_REPORTE = re.compile(r"^R-[A-Za-z0-9][A-Za-z0-9-]*\.md$")
REGEX_CITA = re.compile(r"\[(R-[A-Za-z0-9][A-Za-z0-9-]*)\]")
VALORES_AUSENTES = {"", "no registrado", "n/a", "na", "null", "none"}


def cargar_json(ruta: Path) -> dict[str, Any]:
    with ruta.open("r", encoding="utf-8") as archivo:
        valor = json.load(archivo)
    if not isinstance(valor, dict):
        raise ValueError(f"El archivo debe contener un objeto JSON: {ruta}")
    return valor


def leer_fuentes(directorio: Path, max_reportes: int | None = None) -> list[dict[str, Any]]:
    if not directorio.is_dir():
        raise ValueError(f"No existe el directorio de fuentes anonimizadas: {directorio}")
    rutas = sorted(ruta for ruta in directorio.glob("*.md") if ruta.is_file())
    if not rutas:
        raise ValueError(f"No hay Markdown de reportes en {directorio}.")
    invalidas = [ruta.name for ruta in rutas if not REGEX_REPORTE.fullmatch(ruta.name)]
    if invalidas:
        raise ValueError(
            "Los reportes deben llamarse R-*.md: " + ", ".join(invalidas)
        )
    if max_reportes is not None:
        rutas = rutas[:max_reportes]

    registros: list[dict[str, Any]] = []
    for ruta in rutas:
        contenido = ruta.read_text(encoding="utf-8")
        campos: dict[str, str] = {}
        for etiqueta, valor in leer_markdown(ruta):
            canonico = campo_canonico(etiqueta)
            if canonico == "Código de equipo":
                canonico = "codigo_equipo"
            campos[canonico] = valor.strip()
        id_reporte = ruta.stem
        id_contenido = campos.get("reporte", "").strip()
        if id_contenido and id_reporte not in {id_contenido, f"R-{id_contenido}"}:
            uuid_reporte = re.fullmatch(
                r"R-[0-9a-f]{8}-[0-9a-f-]{27,}",
                id_reporte,
            )
            uuid_contenido = re.fullmatch(
                r"[0-9a-f-]{8,}",
                id_contenido,
            )
            if not (uuid_reporte and uuid_contenido):
                raise ValueError(
                    f"El número de reporte de {ruta.name} no coincide con su contenido."
                )
        for campo in ("cliente", "tecnico"):
            valor = campos.get(campo, "")
            if valor and not re.fullmatch(r"(?:CLI-\d{4}|TEC-\d{2,3})", valor):
                raise ValueError(
                    f"{ruta.name}: {campo} no tiene formato anonimizado conocido."
                )
        if any(campo in campos for campo in ("telefono", "correo", "contacto", "direccion", "firma")):
            raise ValueError(f"{ruta.name}: conserva un campo personal estructurado.")
        if not REGEX_REPORTE.fullmatch(ruta.name):
            raise ValueError(f"Nombre de fuente inválido: {ruta.name}")
        registros.append({
            "id": id_reporte,
            "ruta": ruta,
            "contenido": contenido,
            "campos": campos,
        })
    return registros


def validar_fuentes_anonimizadas(
    fuentes: Path,
    privados: Path,
    reportes: list[dict[str, Any]],
) -> None:
    ruta_tabla = privados / "tabla_codigos.csv"
    if not ruta_tabla.is_file():
        raise ValueError(
            "No se encontró la tabla privada; ingesta requiere fuentes anonimizadas "
            "por scripts/anonimizar.py."
        )
    filas = leer_csv_privado(ruta_tabla, COLUMNAS_TABLA)
    if not filas:
        raise ValueError("La tabla privada no contiene datos para verificar fuentes.")
    candidatos = claves_de_busqueda(filas)
    for registro in reportes:
        lineas: list[str] = []
        for linea in registro["contenido"].splitlines():
            etiqueta = (
                linea.strip().lstrip("- ").split(":", 1)[0].strip("* ")
                if ":" in linea
                else ""
            )
            canonico = campo_canonico(etiqueta) if etiqueta else ""
            if canonico in {
                "modelo",
                "marcas_calidad",
                "reporte",
                "serie",
                "codigo_equipo",
            }:
                continue
            lineas.append(linea)
        contenido = normalizar("\n".join(lineas))
        for tipo, dato, metodo in candidatos:
            if metodo == "telefono":
                digitos = re.sub(r"\D", "", "\n".join(lineas))
                encontrado = dato in digitos
            else:
                encontrado = re.search(
                    r"(?<!\w)" + re.escape(dato) + r"(?!\w)",
                    contenido,
                ) is not None
            if encontrado:
                raise ValueError(
                    f"{registro['id']}: la fuente conserva un dato de la tabla "
                    f"privada (tipo {tipo}); ingesta detenida."
                )


def estimar_tokens(texto: str) -> int:
    return math.ceil(len(texto) / 4)


def costo_usd(tokens_entrada: int, tokens_salida: int, tarifa: dict[str, Any]) -> float:
    return (
        tokens_entrada * float(tarifa["entrada_usd_por_millon_tokens"])
        + tokens_salida * float(tarifa["salida_usd_por_millon_tokens"])
    ) / 1_000_000


def slug(texto: str, limite: int = 72) -> str:
    plano = quitar_acentos(normalizar(texto))
    resultado = re.sub(r"[^a-z0-9]+", "-", plano).strip("-")
    return resultado[:limite].strip("-") or "no-registrado"


def campo_o_no_registrado(campos: dict[str, str], clave: str) -> str:
    valor = campos.get(clave, "").strip()
    if not valor and clave == "linea":
        valor = next(
            (
                contenido.strip()
                for etiqueta, contenido in campos.items()
                if normalizar(etiqueta) in {
                    "linea de impresion",
                    "linea de produccion",
                }
            ),
            "",
        )
    return valor or "no registrado"


def codigo_maquina(campos: dict[str, str]) -> str:
    for clave in ("serie", "codigo_equipo"):
        valor = campos.get(clave, "")
        coincidencia = re.search(r"EQ-\d{4}-\d{2}", valor)
        if coincidencia:
            return coincidencia.group(0)
    return "no registrado"


def links_reporte(campos: dict[str, str]) -> list[str]:
    enlaces: list[str] = []
    modelo = campos.get("modelo", "")
    maquina = codigo_maquina(campos)
    if modelo and modelo != "no registrado":
        enlaces.append(f"[[modelo-{slug(modelo)}]]")
    if maquina != "no registrado":
        enlaces.append(f"[[maquina-{slug(maquina)}]]")
    return enlaces


def crear_paginas_simuladas(
    lote: list[dict[str, Any]],
    todos: list[dict[str, Any]],
    perfil: str,
    modo: str,
    catalogo_motivos_path: Path = RUTA_CATALOGO_MOTIVOS,
) -> dict[str, tuple[str, set[str], set[str]]]:
    tipo_por_clave = {
        "motivo": ("falla", "Falla"),
        "modelo": ("modelo", "Modelo de equipo"),
        "maquina": ("maquina", "Máquina"),
        "procedimiento": ("procedimiento", "Procedimiento"),
        "repuestos": ("repuesto", "Repuesto"),
        "recomendaciones": ("pendiente", "Pendiente"),
        "frecuencia": ("frecuencia", "Frecuencia"),
    }
    agregados: dict[str, dict[str, Any]] = {}
    catalogo_motivos = cargar_catalogo(catalogo_motivos_path)
    motivo_por_reporte = {
        item["id"]: clasificar_texto(
            campo_o_no_registrado(item["campos"], "motivo"),
            catalogo_motivos,
        )
        for item in todos
    }
    catalogo_por_id = {
        item["id"]: item
        for item in catalogo_motivos["motivos"]
    }
    ids_frecuencia: dict[str, set[str]] = defaultdict(set)
    reportes_por_motivo: dict[str, set[str]] = defaultdict(set)
    variantes_por_motivo: dict[str, dict[str, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for item in todos:
        motivo_id = motivo_por_reporte[item["id"]]["motivo_id"]
        ids_frecuencia[motivo_id].add(item["id"])
        reportes_por_motivo[motivo_id].add(item["id"])
        variante = campo_o_no_registrado(item["campos"], "motivo")
        variantes_por_motivo[motivo_id][variante].add(item["id"])

    esquema_wiki = cargar_json(RUTA_ESQUEMA_WIKI)
    niveles = esquema_wiki["niveles_conocimiento"]

    def nivel_conocimiento(cantidad: int) -> str:
        aplicables = [
            (regla["minimo_reportes"], nivel)
            for nivel, regla in niveles.items()
            if cantidad >= regla["minimo_reportes"]
        ]
        return max(aplicables)[1] if aplicables else "registrado"

    for registro in lote:
        campos = registro["campos"]
        report_id = registro["id"]
        motivo = motivo_por_reporte[report_id]
        valores = {
            "motivo": motivo["nombre"],
            "modelo": campo_o_no_registrado(campos, "modelo"),
            "maquina": codigo_maquina(campos),
            "procedimiento": campo_o_no_registrado(campos, "procedimiento"),
            "repuestos": campo_o_no_registrado(campos, "repuestos"),
            "recomendaciones": campo_o_no_registrado(campos, "recomendaciones"),
            "frecuencia": motivo["nombre"],
        }
        for clave, valor in valores.items():
            if normalizar(valor) in VALORES_AUSENTES:
                continue
            tipo, titulo = tipo_por_clave[clave]
            if clave in {"motivo", "frecuencia"}:
                ruta = nombre_archivo_motivo(
                    motivo["motivo_id"],
                    motivo["nombre"],
                    tipo,
                )
            else:
                ruta = f"{tipo}-{slug(valor)}.md"
            if ruta not in agregados:
                agregados[ruta] = {
                    "tipo": tipo,
                    "titulo": (
                        valor if clave in {"motivo", "frecuencia"}
                        else f"{titulo}: {valor} [{report_id}]"
                    ),
                    "lineas": [],
                    "enlaces": set(),
                    "catalogo_id": (
                        motivo["motivo_id"]
                        if clave in {"motivo", "frecuencia"}
                        else None
                    ),
                    "reportes_motivo": set(),
                    "variantes_motivo": defaultdict(set),
                }
            if clave == "motivo":
                datos = agregados[ruta]
                motivo_id = motivo["motivo_id"]
                datos["reportes_motivo"].update(
                    reportes_por_motivo[motivo_id]
                )
                for variante, reportes_variante in variantes_por_motivo[
                    motivo_id
                ].items():
                    datos["variantes_motivo"][variante].update(
                        reportes_variante
                    )
            if clave == "frecuencia":
                ids = sorted(ids_frecuencia[motivo["motivo_id"]])
                lista_citas = " ".join(f"[{reporte}]" for reporte in ids)
                texto = (
                    f"- {valor}: {len(ids)} reportes "
                    f"en las fuentes seleccionadas. {lista_citas}"
                )
            elif clave == "motivo":
                observado = campo_o_no_registrado(campos, "motivo")
                texto = f"- Motivo observado: «{observado}» [{report_id}]"
            else:
                etiqueta = {
                    "motivo": "Motivo",
                    "modelo": "Modelo",
                    "maquina": "Código de máquina",
                    "procedimiento": "Procedimiento",
                    "repuestos": "Repuesto",
                    "recomendaciones": "Recomendación pendiente",
                }[clave]
                texto = f"- {etiqueta}: {valor} [{report_id}]"
            agregados[ruta]["lineas"].append(texto)
            if clave == "motivo":
                for campo, etiqueta in (
                    ("linea", "Línea"),
                    ("causa", "Causa"),
                    ("procedimiento", "Procedimiento"),
                    ("conclusion", "Resultado"),
                    ("repuestos", "Repuestos"),
                ):
                    valor = campo_o_no_registrado(campos, campo)
                    if normalizar(valor) not in VALORES_AUSENTES:
                        agregados[ruta]["lineas"].append(
                            f"- {etiqueta}: {valor} [{report_id}]"
                        )
            enlaces = set(links_reporte(campos))
            enlaces.add(
                f"[[falla-{slug(motivo['motivo_id'])}-"
                f"{slug(motivo['nombre'])}]]"
            )
            if campo_o_no_registrado(campos, "procedimiento") not in VALORES_AUSENTES:
                procedimiento = campo_o_no_registrado(campos, "procedimiento")
                enlaces.add(f"[[procedimiento-{slug(procedimiento)}]]")
            if campo_o_no_registrado(campos, "repuestos") not in VALORES_AUSENTES:
                repuestos = campo_o_no_registrado(campos, "repuestos")
                enlaces.add(f"[[repuesto-{slug(repuestos)}]]")
            agregados[ruta]["enlaces"].update(enlaces)

    resultado: dict[str, tuple[str, set[str], set[str]]] = {}
    for ruta, datos in agregados.items():
        metadatos = [
            "---",
            f"tipo: {datos['tipo']}",
            f"origen: {modo}",
            f"perfil: {perfil}",
        ]
        if datos["catalogo_id"]:
            conteo = len(ids_frecuencia[datos["catalogo_id"]])
            metadatos.extend([
                f"catalogo_id: {datos['catalogo_id']}",
                f"nivel_conocimiento: {nivel_conocimiento(conteo)}",
                "para_capacitacion: false",
            ])
        metadatos.append("---")
        frontmatter = (
            "---\n"
            + "\n".join(metadatos[1:-1])
            + "\n---\n"
        )
        secciones = []
        if datos["tipo"] == "falla":
            catalogo_motivo = catalogo_por_id[datos["catalogo_id"]]
            reportes_motivo = sorted(datos["reportes_motivo"])
            citas_motivo = " ".join(
                f"[{reporte}]" for reporte in reportes_motivo
            )
            variantes = [
                f"- «{variante}» — casos: {len(reportes)} "
                + " ".join(f"[{reporte}]" for reporte in sorted(reportes))
                for variante, reportes in sorted(
                    datos["variantes_motivo"].items(),
                    key=lambda elemento: (normalizar(elemento[0]), elemento[0]),
                )
            ]
            secciones.extend([
                "## Descripción",
                (
                    f"- Descripción canónica del catálogo: "
                    f"{catalogo_motivo['definicion']} — reportes clasificados: "
                    f"{len(reportes_motivo)} {citas_motivo}"
                ),
                "",
                "## Variantes observadas",
                *variantes,
                "",
            ])
        lineas = [
            frontmatter.rstrip(),
            f"# {datos['titulo']}",
            "",
            *secciones,
            "## Evidencia",
            *sorted(set(datos["lineas"])),
            "",
            "## Enlaces",
            *[f"- {enlace}" for enlace in sorted(datos["enlaces"])],
        ]
        resultado[ruta] = (("\n".join(lineas).rstrip() + "\n"), datos["enlaces"], set())
    return resultado


def fusionar_pagina(anterior: str, nueva: str) -> str:
    if not anterior:
        return nueva
    if "origen: simulado" not in anterior and "origen: real" not in anterior:
        raise ValueError("No se mezcla una wiki existente sin metadatos de origen.")
    lineas_anteriores = anterior.rstrip().splitlines()
    lineas_nuevas = nueva.rstrip().splitlines()

    def separar_encabezado(lineas: list[str]) -> tuple[list[str], list[str], dict[str, str]]:
        if not lineas or lineas[0].strip() != "---":
            raise ValueError("La página existente no tiene encabezado YAML.")
        cierre = next(
            (
                indice for indice in range(1, len(lineas))
                if lineas[indice].strip() == "---"
            ),
            None,
        )
        if cierre is None:
            raise ValueError("La página existente tiene encabezado YAML incompleto.")
        metadatos = {}
        for linea in lineas[1:cierre]:
            if ":" not in linea:
                raise ValueError("La página existente tiene metadatos YAML inválidos.")
            clave, valor = linea.split(":", 1)
            metadatos[clave.strip()] = valor.strip()
        return lineas[:cierre + 1], lineas[cierre + 1:], metadatos

    _, cuerpo_anterior, metadatos_anteriores = separar_encabezado(
        lineas_anteriores
    )
    encabezado_nuevo, cuerpo_nuevo, metadatos_nuevos = separar_encabezado(
        lineas_nuevas
    )
    for clave in ("tipo", "origen", "perfil", "catalogo_id"):
        if metadatos_anteriores.get(clave) != metadatos_nuevos.get(clave):
            raise ValueError("La página existente tiene metadatos incompatibles.")
    encabezado = encabezado_nuevo

    def extraer_secciones(lineas: list[str]) -> tuple[list[str], dict[str, list[str]]]:
        orden: list[str] = []
        secciones: dict[str, list[str]] = {}
        actual: str | None = None
        for linea in lineas:
            if linea.startswith("## "):
                actual = linea
                orden.append(actual)
                secciones[actual] = []
            elif actual is not None and linea:
                secciones[actual].append(linea)
        return orden, secciones

    orden_anterior, secciones_anteriores = extraer_secciones(cuerpo_anterior)
    orden_nuevo, secciones_nuevas = extraer_secciones(cuerpo_nuevo)
    orden = list(dict.fromkeys(orden_nuevo + orden_anterior))
    secciones_reemplazadas = {
        "## Descripción",
        "## Variantes observadas",
    }
    if metadatos_nuevos.get("tipo") == "frecuencia":
        secciones_reemplazadas.add("## Evidencia")
    secciones = [
        linea
        for encabezado in orden
        for linea in (
            encabezado,
            *dict.fromkeys(
                secciones_nuevas.get(encabezado, [])
                if encabezado in secciones_reemplazadas
                else (
                    secciones_anteriores.get(encabezado, [])
                    + secciones_nuevas.get(encabezado, [])
                )
            ),
            "",
        )
    ]
    titulo = next((linea for linea in cuerpo_anterior if linea.startswith("# ")), None)
    if titulo is None:
        titulo = next((linea for linea in cuerpo_nuevo if linea.startswith("# ")), "")
    return (
        "\n".join([
            *encabezado,
            titulo,
            "",
            *secciones,
        ]).rstrip()
        + "\n"
    )


def contenido_index(wiki: Path, modo: str) -> str:
    paginas = sorted(
        ruta.stem for ruta in wiki.glob("*.md")
        if ruta.name not in {"index.md", "log.md", "SIMULADO.md"}
    )
    lineas = [
        "---",
        "tipo: indice",
        f"origen: {modo}",
        "---",
        "# Índice MATRIX",
        "",
    ]
    for tipo, titulo in (
        ("falla-", "Fallas"),
        ("modelo-", "Modelos"),
        ("maquina-", "Máquinas"),
        ("procedimiento-", "Procedimientos"),
        ("repuesto-", "Repuestos"),
        ("pendiente-", "Pendientes"),
        ("frecuencia-", "Frecuencias"),
    ):
        enlaces = [nombre for nombre in paginas if nombre.startswith(tipo)]
        if enlaces:
            lineas.extend([f"## {titulo}", *[f"- [[{nombre}]]" for nombre in enlaces], ""])
    return "\n".join(lineas).rstrip() + "\n"


def guardar_si_cambia(ruta: Path, contenido: str) -> None:
    if ruta.is_file() and ruta.read_text(encoding="utf-8") == contenido:
        return
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido, encoding="utf-8")


def archivos_modificados(antes: dict[str, bytes], raiz: Path) -> tuple[list[str], list[str]]:
    despues = {
        ruta.relative_to(raiz).as_posix(): ruta.read_bytes()
        for ruta in raiz.rglob("*")
        if ruta.is_file()
    }
    creados = sorted(set(despues) - set(antes))
    modificados = sorted(
        nombre for nombre in set(antes) & set(despues)
        if antes[nombre] != despues[nombre]
    )
    return creados, modificados


def leer_todas_las_paginas(wiki: Path) -> str:
    return "\n".join(
        ruta.read_text(encoding="utf-8")
        for ruta in sorted(wiki.glob("*.md"))
    )


def guardar_registro(
    ruta: Path,
    fila: dict[str, Any],
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    existe = ruta.is_file()
    if existe:
        with ruta.open("r", encoding="utf-8", newline="") as archivo:
            lector = csv.reader(archivo)
            encabezado = next(lector, [])
        if encabezado != COLUMNAS_LOTES:
            raise ValueError(f"Encabezado de registro no compatible: {ruta}")
    with ruta.open("a", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_LOTES)
        if not existe:
            escritor.writeheader()
        escritor.writerow(fila)


def cargar_estado_lotes(ruta: Path) -> dict[str, Any]:
    if not ruta.is_file():
        return {"version": 1, "lotes": {}}
    estado = cargar_json(ruta)
    if estado.get("version") != 1 or not isinstance(estado.get("lotes"), dict):
        raise ValueError(f"Formato de estado de lotes incompatible: {ruta}")
    return estado


def guardar_estado_lotes(ruta: Path, estado: dict[str, Any]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(f".{ruta.name}.tmp")
    temporal.write_text(
        json.dumps(estado, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporal.replace(ruta)


def clave_lote(
    lote: list[dict[str, Any]],
    perfil: str,
    numero: int,
    modelo: str,
    version: str,
) -> str:
    digest = hashlib.sha256()
    digest.update(perfil.encode("utf-8"))
    digest.update(str(numero).encode("ascii"))
    digest.update(modelo.encode("utf-8"))
    digest.update(version.encode("utf-8"))
    for reporte in lote:
        digest.update(reporte["id"].encode("ascii"))
        digest.update(reporte["contenido"].encode("utf-8"))
    return f"{perfil}:{numero:03d}:{digest.hexdigest()}"


def huella_fuente(reporte: dict[str, Any]) -> str:
    return hashlib.sha256(reporte["contenido"].encode("utf-8")).hexdigest()


def planificar_lotes(
    reportes: list[dict[str, Any]],
    perfil: str,
    lote_tamano: int,
    modelo: str,
    version: str,
    estado: dict[str, Any],
) -> list[tuple[int, list[dict[str, Any]]]]:
    reportes_por_id = {reporte["id"]: reporte for reporte in reportes}
    entradas = [
        (identificador, lote)
        for identificador, lote in estado["lotes"].items()
        if lote.get("perfil") == perfil
    ]
    numero_maximo = 0
    completados: set[str] = set()
    lotes_pendientes: list[tuple[int, list[dict[str, Any]]]] = []
    ids_en_lotes_pendientes: set[str] = set()
    for identificador, estado_lote in entradas:
        numero = int(estado_lote.get("lote", 0))
        numero_maximo = max(numero_maximo, numero)
        if estado_lote.get("modelo") != modelo or estado_lote.get("version") != version:
            if estado_lote.get("estado") in {"en_progreso", "fallido"}:
                raise ValueError(
                    f"Hay un lote {estado_lote.get('estado')} de {perfil} "
                    "con otra versión de modelo; revísalo antes de continuar."
                )
            continue
        ids = estado_lote.get("reportes", [])
        if not isinstance(ids, list) or not all(isinstance(item, str) for item in ids):
            raise ValueError(f"Estado de lote inválido para {perfil}: {identificador}")
        if estado_lote.get("estado") == "completado":
            huellas = estado_lote.get("huellas_fuente", {})
            for reporte_id in ids:
                reporte = reportes_por_id.get(reporte_id)
                if reporte is None:
                    continue
                huella_anterior = huellas.get(reporte_id)
                if huella_anterior and huella_anterior != huella_fuente(reporte):
                    raise ValueError(
                        f"{reporte_id} cambió después de completar un lote; "
                        "no se reingesta automáticamente para evitar un cargo duplicado."
                    )
                completados.add(reporte_id)
        elif estado_lote.get("estado") in {"en_progreso", "fallido"}:
            lote = [reportes_por_id.get(reporte_id) for reporte_id in ids]
            if any(reporte is None for reporte in lote):
                raise ValueError(
                    f"Faltan fuentes del lote {numero:03d} {perfil}; "
                    "restaura las fuentes antes de reintentar."
                )
            fuentes_lote = [reporte for reporte in lote if reporte is not None]
            if clave_lote(fuentes_lote, perfil, numero, modelo, version) != identificador:
                raise ValueError(
                    f"Las fuentes del lote {numero:03d} {perfil} cambiaron; "
                    "revisa el cargo antes de continuar."
                )
            lotes_pendientes.append((numero, fuentes_lote))
            ids_en_lotes_pendientes.update(ids)

    nuevas = [
        reporte
        for reporte in reportes
        if reporte["id"] not in completados
        and reporte["id"] not in ids_en_lotes_pendientes
    ]
    siguiente = numero_maximo + 1
    for inicio in range(0, len(nuevas), lote_tamano):
        lote = nuevas[inicio:inicio + lote_tamano]
        lotes_pendientes.append((siguiente, lote))
        siguiente += 1
    return sorted(lotes_pendientes, key=lambda elemento: elemento[0])


def actualizar_wiki(
    wiki: Path,
    perfil: str,
    modo: str,
    lote_id: int,
    paginas: dict[str, tuple[str, set[str], set[str]]] | dict[str, str],
    linea_log: str,
    *,
    simulado: bool,
) -> tuple[list[str], list[str]]:
    antes = {
        ruta.relative_to(wiki).as_posix(): ruta.read_bytes()
        for ruta in wiki.rglob("*")
        if ruta.is_file()
    } if wiki.exists() else {}
    wiki.mkdir(parents=True, exist_ok=True)
    for nombre, pagina in paginas.items():
        texto = pagina[0] if isinstance(pagina, tuple) else pagina
        destino = wiki / nombre
        anterior = destino.read_text(encoding="utf-8") if destino.exists() else ""
        if anterior:
            if simulado:
                texto = fusionar_pagina(anterior, texto)
            elif "origen: real" not in anterior:
                raise ValueError("No se mezcla contenido simulado con una wiki real.")
        guardar_si_cambia(destino, texto)

    guardar_si_cambia(wiki / "index.md", contenido_index(wiki, modo))
    if simulado:
        guardar_si_cambia(
            wiki / "SIMULADO.md",
            (
                "---\n"
                "tipo: aviso\n"
                "origen: simulado\n"
                "---\n"
                "# Wiki simulada\n\n"
                "Este contenido se generó por reglas deterministas, sin llamadas a modelos. "
                "No es evidencia de calidad ni de rendimiento de un modelo real.\n"
            ),
        )
    log_path = wiki / "log.md"
    log_previo = log_path.read_text(encoding="utf-8") if log_path.exists() else (
        "# Registro de ingestas\n"
    )
    log_linea = f"- {linea_log}"
    if log_linea not in log_previo.splitlines():
        guardar_si_cambia(log_path, log_previo.rstrip() + "\n" + log_linea + "\n")
    return archivos_modificados(antes, wiki)


def ejecutar_lote_simulado(
    lote: list[dict[str, Any]],
    todos: list[dict[str, Any]],
    perfil: str,
    wiki: Path,
    registro_lotes: Path,
    tarifas: dict[str, Any],
    lote_id: int,
    esquema: str,
    modelo: str,
    version: str,
    estado_path: Path,
    estado: dict[str, Any],
    *,
    reintentar_fallidos: bool = False,
) -> bool:
    identificador = clave_lote(lote, perfil, lote_id, modelo, version)
    estado_lote = estado["lotes"].get(identificador, {})
    if estado_lote.get("estado") == "completado":
        print(f"Lote {lote_id:03d} {perfil}: ya completado; no se vuelve a procesar.")
        return False
    if estado_lote.get("estado") in {"en_progreso", "fallido"}:
        if not reintentar_fallidos:
            raise ValueError(
                f"El lote {lote_id:03d} {perfil} quedó "
                f"{estado_lote['estado']}; revisa el resultado antes de "
                "reintentar. Usa --reintentar-fallidos solo tras confirmar "
                "que no hubo un cargo."
            )

    estado["lotes"][identificador] = {
        "estado": "en_progreso",
        "perfil": perfil,
        "modelo": modelo,
        "version": version,
        "lote": f"{lote_id:03d}",
        "reportes": [item["id"] for item in lote],
        "huellas_fuente": {
            item["id"]: huella_fuente(item)
            for item in lote
        },
        "actualizado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    guardar_estado_lotes(estado_path, estado)
    inicio = time.perf_counter()
    antes = {
        ruta.relative_to(wiki).as_posix(): ruta.read_bytes()
        for ruta in wiki.rglob("*")
        if ruta.is_file()
    } if wiki.exists() else {}
    paginas = crear_paginas_simuladas(lote, todos, perfil, "simulado")
    texto_salida = "\n".join(pagina[0] for pagina in paginas.values())
    texto_entrada = esquema + "\n" + "\n".join(
        registro["contenido"] for registro in lote
    )
    tokens_entrada = estimar_tokens(texto_entrada)
    tokens_salida = estimar_tokens(texto_salida)
    costo = costo_usd(tokens_entrada, tokens_salida, tarifas)
    marca = datetime.now(timezone.utc).isoformat(timespec="seconds")
    error: Exception | None = None
    try:
        actualizar_wiki(
            wiki,
            perfil,
            "simulado",
            lote_id,
            paginas,
            (
                f"simulado; lote {lote_id:03d}; perfil {perfil}; versión simulado; "
                f"reportes {', '.join(item['id'] for item in lote)}; "
                f"tokens estimados entrada/salida {tokens_entrada}/{tokens_salida}; "
                f"costo ilustrativo USD {costo:.8f}; no representa una llamada a modelo"
            ),
            simulado=True,
        )
    except Exception as excepcion:
        error = excepcion

    duracion = time.perf_counter() - inicio
    creados, modificados = archivos_modificados(antes, wiki)
    guardar_registro(registro_lotes, {
        "fecha_utc": marca,
        "modo": "simulado",
        "perfil": perfil,
        "modelo": modelo,
        "lote": f"{lote_id:03d}",
        "reportes": ";".join(item["id"] for item in lote),
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "costo_usd": f"{costo:.8f}",
        "duracion_segundos": f"{duracion:.6f}",
        "archivos_creados": ";".join(creados),
        "archivos_modificados": ";".join(modificados),
        "errores": (
            f"{type(error).__name__}: {error}" if error is not None else ""
        ),
    })
    if error is not None:
        estado["lotes"][identificador].update({
            "estado": "fallido",
            "error": f"{type(error).__name__}: {error}",
            "actualizado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        guardar_estado_lotes(estado_path, estado)
        raise error
    estado["lotes"][identificador].update({
        "estado": "completado",
        "actualizado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    guardar_estado_lotes(estado_path, estado)
    return True


def ejecutar(
    fuentes: Path,
    privados: Path,
    esquema_dir: Path,
    salida_raiz: Path,
    registro_lotes: Path,
    tarifas_path: Path,
    modo: str,
    perfiles: list[str],
    lote_tamano: int,
    max_reportes: int | None,
    modelos_path: Path = Path("config/modelos.json"),
    estado_lotes_path: Path = Path("metricas/estado_ingesta.json"),
    reintentar_fallidos: bool = False,
) -> int:
    if modo == "real":
        raise ValueError(
            "El modo real requiere un adaptador de proveedor autorizado; "
            "esta versión no realiza llamadas de red."
        )
    if lote_tamano < 1:
        raise ValueError("El tamaño del lote debe ser positivo.")
    if modo == "simulado":
        perfiles_modo = [
            f"{perfil}-sim" for perfil in perfiles
        ]
    modelos = cargar_json(modelos_path)
    perfiles_simulados = modelos.get("perfiles_simulados", {})
    for perfil in perfiles_modo:
        if perfil not in perfiles_simulados:
            raise ValueError(f"Falta configuración del perfil simulado {perfil}.")

    from verificar_esquema import verificar as verificar_esquema

    if verificar_esquema(esquema_dir) != 0:
        raise ValueError("Esquema inválido; ingesta cancelada.")

    # Las instrucciones del esquema son neutrales respecto al proveedor.
    esquema = (esquema_dir / "AGENTS.md").read_text(encoding="utf-8")

    tarifas = cargar_json(tarifas_path)
    reportes = leer_fuentes(fuentes, max_reportes)
    validar_fuentes_anonimizadas(fuentes, privados, reportes)

    lotes_fuente = math.ceil(len(reportes) / lote_tamano)
    salidas = {
        "gemini-sim": "wiki-gemini",
    }
    tarifas_perfiles = tarifas["perfiles"]
    estado_lotes = cargar_estado_lotes(estado_lotes_path)
    procesados = 0
    for perfil in perfiles_modo:
        wiki = salida_raiz / salidas[perfil]
        modelo = perfiles_simulados[perfil].get("modelo_id")
        if not isinstance(modelo, str) or not modelo:
            raise ValueError(f"Falta modelo_id en config/modelos.json para {perfil}.")
        version = perfiles_simulados[perfil].get("version")
        if not isinstance(version, str) or not version:
            raise ValueError(f"Falta version en config/modelos.json para {perfil}.")
        lotes = planificar_lotes(
            reportes,
            perfil,
            lote_tamano,
            modelo,
            version,
            estado_lotes,
        )
        for numero_lote, lote in lotes:
            if ejecutar_lote_simulado(
                lote, reportes, perfil, wiki, registro_lotes,
                tarifas_perfiles[perfil], numero_lote, esquema,
                modelo, version,
                estado_lotes_path, estado_lotes,
                reintentar_fallidos=reintentar_fallidos,
            ):
                procesados += 1
                print(
                    f"Lote {numero_lote} {perfil}: {len(lote)} reportes; "
                    f"modelo={modelo}; modo={modo}."
                )
    print(
        f"Ingesta terminada: reportes={len(reportes)}, lotes={lotes_fuente}, "
        f"perfiles={','.join(perfiles_modo)}, modo={modo}, "
        f"lotes_nuevos={procesados}."
    )
    return 0


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fuentes", type=Path, default=Path("fuentes"))
    parser.add_argument("--datos-privados", type=Path, default=Path("datos_privados"))
    parser.add_argument("--esquema", type=Path, default=Path("esquema"))
    parser.add_argument("--salida-raiz", type=Path, default=Path("."))
    parser.add_argument("--registro-lotes", type=Path, default=Path("metricas/lotes.csv"))
    parser.add_argument("--tarifas", type=Path, default=Path("config/tarifas.json"))
    parser.add_argument(
        "--modelos",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "config" / "modelos.json",
    )
    parser.add_argument(
        "--estado-lotes",
        type=Path,
        default=Path("metricas/estado_ingesta.json"),
    )
    parser.add_argument(
        "--reintentar-fallidos",
        action="store_true",
        help="Reintenta lotes fallidos solo después de confirmar que no hubo cargo.",
    )
    parser.add_argument("--modo", choices=("simulado", "real"), default="simulado")
    parser.add_argument(
        "--perfiles",
        nargs="+",
        choices=("gemini",),
        default=["gemini"],
    )
    parser.add_argument("--lote", type=int, default=10)
    parser.add_argument("--max-reportes", type=int)
    opciones = parser.parse_args(argumentos)
    if len(set(opciones.perfiles)) != len(opciones.perfiles):
        parser.error("--perfiles no debe repetir valores.")
    try:
        return ejecutar(
            opciones.fuentes,
            opciones.datos_privados,
            opciones.esquema,
            opciones.salida_raiz,
            opciones.registro_lotes,
            opciones.tarifas,
            opciones.modo,
            opciones.perfiles,
            opciones.lote,
            opciones.max_reportes,
            opciones.modelos,
            opciones.estado_lotes,
            opciones.reintentar_fallidos,
        )
    except (
        OSError,
        ValueError,
        KeyError,
        json.JSONDecodeError,
        UnicodeError,
        csv.Error,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
