"""Ingiere fuentes anonimizadas en wikis simuladas o, con autorización, mediante API."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from comun import campo_canonico, leer_markdown, normalizar, quitar_acentos
from verificar_anonimizacion import claves_de_busqueda, leer_csv_privado
from anonimizar import COLUMNAS_TABLA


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
REGEX_REPORTE = re.compile(r"^R-\d{6}\.md$")
REGEX_CITA = re.compile(r"\[(R-\d{6})\]")


def cargar_json(ruta: Path) -> dict[str, Any]:
    with ruta.open("r", encoding="utf-8") as archivo:
        valor = json.load(archivo)
    if not isinstance(valor, dict):
        raise ValueError(f"El archivo debe contener un objeto JSON: {ruta}")
    return valor


def cargar_env(ruta: Path) -> dict[str, str]:
    if not ruta.is_file():
        raise ValueError(
            f"No existe {ruta}; el modo real requiere claves y modelos en .env."
        )
    valores: dict[str, str] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        valores[clave.strip()] = valor.strip().strip("\"'")
    return valores


def leer_fuentes(directorio: Path, max_reportes: int | None = None) -> list[dict[str, Any]]:
    if not directorio.is_dir():
        raise ValueError(f"No existe el directorio de fuentes anonimizadas: {directorio}")
    rutas = sorted(ruta for ruta in directorio.glob("*.md") if ruta.is_file())
    if not rutas:
        raise ValueError(f"No hay Markdown de reportes en {directorio}.")
    invalidas = [ruta.name for ruta in rutas if not REGEX_REPORTE.fullmatch(ruta.name)]
    if invalidas:
        raise ValueError(
            "Los reportes deben llamarse R-######.md: " + ", ".join(invalidas)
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
        if campos.get("reporte") and campos["reporte"] != id_reporte:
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
        contenido = normalizar(registro["contenido"])
        for tipo, dato, metodo in candidatos:
            if metodo == "telefono":
                digitos = re.sub(r"\D", "", registro["contenido"])
                encontrado = dato in digitos
            else:
                encontrado = dato in contenido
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
    return campos.get(clave, "").strip() or "no registrado"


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
    frecuencias = Counter(
        slug(campo_o_no_registrado(item["campos"], "motivo"))
        for item in todos
    )
    ids_frecuencia: dict[str, list[str]] = defaultdict(list)
    for item in todos:
        clave = slug(campo_o_no_registrado(item["campos"], "motivo"))
        ids_frecuencia[clave].append(item["id"])

    for registro in lote:
        campos = registro["campos"]
        report_id = registro["id"]
        valores = {
            "motivo": campo_o_no_registrado(campos, "motivo"),
            "modelo": campo_o_no_registrado(campos, "modelo"),
            "maquina": codigo_maquina(campos),
            "procedimiento": campo_o_no_registrado(campos, "procedimiento"),
            "repuestos": campo_o_no_registrado(campos, "repuestos"),
            "recomendaciones": campo_o_no_registrado(campos, "recomendaciones"),
            "frecuencia": campo_o_no_registrado(campos, "motivo"),
        }
        for clave, valor in valores.items():
            tipo, titulo = tipo_por_clave[clave]
            ruta = f"{tipo}-{slug(valor)}.md"
            if ruta not in agregados:
                agregados[ruta] = {
                    "tipo": tipo,
                    "titulo": f"{titulo}: {valor} [{report_id}]",
                    "lineas": [],
                    "enlaces": set(),
                }
            if clave == "frecuencia":
                ids = ids_frecuencia[slug(valor)]
                lista_citas = " ".join(f"[{reporte}]" for reporte in ids)
                texto = (
                    f"- Motivo «{valor}»: {frecuencias[slug(valor)]} reportes "
                    f"en las fuentes seleccionadas. {lista_citas}"
                )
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
            enlaces = set(links_reporte(campos))
            enlaces.discard(f"[[{Path(ruta).stem}]]")
            agregados[ruta]["enlaces"].update(enlaces)

    resultado: dict[str, tuple[str, set[str], set[str]]] = {}
    for ruta, datos in agregados.items():
        frontmatter = (
            "---\n"
            f"tipo: {datos['tipo']}\n"
            f"origen: {modo}\n"
            f"perfil: {perfil}\n"
            "---\n"
        )
        lineas = [
            frontmatter.rstrip(),
            f"# {datos['titulo']}",
            "",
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
    if lineas_anteriores[0:5] != lineas_nuevas[0:5]:
        raise ValueError("La página existente tiene metadatos incompatibles.")
    encabezado = lineas_anteriores[:5]
    seccion_evidencia = "## Evidencia"
    seccion_enlaces = "## Enlaces"

    def extraer(lineas: list[str], inicio: str, fin: str) -> list[str]:
        try:
            indice_inicio = lineas.index(inicio)
        except ValueError:
            return []
        try:
            indice_fin = lineas.index(fin, indice_inicio + 1)
        except ValueError:
            indice_fin = len(lineas)
        return [linea for linea in lineas[indice_inicio + 1:indice_fin] if linea]

    evidencia = list(dict.fromkeys(
        extraer(lineas_anteriores, seccion_evidencia, seccion_enlaces)
        + extraer(lineas_nuevas, seccion_evidencia, seccion_enlaces)
    ))
    enlaces = list(dict.fromkeys(
        extraer(lineas_anteriores, seccion_enlaces, "")
        + extraer(lineas_nuevas, seccion_enlaces, "")
    ))
    titulo = next((linea for linea in lineas_anteriores if linea.startswith("# ")), None)
    if titulo is None:
        titulo = next((linea for linea in lineas_nuevas if linea.startswith("# ")), "")
    return (
        "\n".join([
            *encabezado,
            titulo,
            "",
            seccion_evidencia,
            *evidencia,
            "",
            seccion_enlaces,
            *enlaces,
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


def prompt_real(
    esquema: str,
    lote: list[dict[str, Any]],
    existentes: str,
) -> str:
    reportes = "\n\n".join(
        f"### {reporte['id']}\n{reporte['contenido']}"
        for reporte in lote
    )
    return (
        "Lee el esquema y los reportes anonimizados siguientes. Devuelve únicamente "
        "JSON válido con la forma {\"pages\":[{\"filename\":\"falla-slug.md\","
        "\"content\":\"contenido Markdown\"}]}. Solo incluye páginas Markdown nuevas "
        "o actualizadas, no sobrescribas index.md ni log.md. Cada afirmación debe citar "
        "solo reportes de este lote con [R-######]; usa «no registrado» si falta el dato. "
        "No inventes frecuencias ni hechos. No incluyas datos personales.\n\n"
        f"WIKI EXISTENTE:\n{existentes}\n\n"
        f"ESQUEMA:\n{esquema}\n\nREPORTES ANONIMIZADOS:\n{reportes}"
    )


def llamada_anthropic(
    api_key: str,
    modelo: str,
    esquema: str,
    lote: list[dict[str, Any]],
    existentes: str,
    max_salida: int,
) -> tuple[str, int, int]:
    prompt = prompt_real(esquema, lote, existentes)
    cuerpo = json.dumps({
        "model": modelo,
        "max_tokens": max_salida,
        "system": esquema,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    solicitud = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=cuerpo,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(solicitud, timeout=120) as respuesta:
        datos = json.loads(respuesta.read().decode("utf-8"))
    contenido = "\n".join(
        bloque.get("text", "")
        for bloque in datos.get("content", [])
        if bloque.get("type") == "text"
    )
    uso = datos.get("usage", {})
    return contenido, int(uso["input_tokens"]), int(uso["output_tokens"])


def llamada_deepseek(
    api_key: str,
    modelo: str,
    esquema: str,
    lote: list[dict[str, Any]],
    existentes: str,
    max_salida: int,
) -> tuple[str, int, int]:
    prompt = prompt_real(esquema, lote, existentes)
    cuerpo = json.dumps({
        "model": modelo,
        "max_tokens": max_salida,
        "messages": [
            {"role": "system", "content": esquema},
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
    }).encode("utf-8")
    solicitud = urllib.request.Request(
        "https://api.deepseek.com/chat/completions",
        data=cuerpo,
        headers={
            "Authorization": f"Bearer {api_key}",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(solicitud, timeout=120) as respuesta:
        datos = json.loads(respuesta.read().decode("utf-8"))
    contenido = datos["choices"][0]["message"]["content"]
    uso = datos.get("usage", {})
    return contenido, int(uso["prompt_tokens"]), int(uso["completion_tokens"])


def analizar_respuesta_real(
    contenido: str,
    ids_lote: set[str],
    modelo: str,
) -> dict[str, str]:
    datos = json.loads(contenido)
    paginas = datos.get("pages")
    if not isinstance(paginas, list):
        raise ValueError("La respuesta del modelo no contiene una lista `pages`.")
    resultado: dict[str, str] = {}
    for pagina in paginas:
        if not isinstance(pagina, dict):
            raise ValueError("Página JSON inválida.")
        nombre = pagina.get("filename")
        texto = pagina.get("content")
        if (
            not isinstance(nombre, str)
            or Path(nombre).name != nombre
            or not nombre.endswith(".md")
            or nombre in {"index.md", "log.md", "SIMULADO.md"}
            or not re.fullmatch(r"[a-z0-9-]+\.md", nombre)
        ):
            raise ValueError(f"Nombre de página no permitido: {nombre!r}")
        if not isinstance(texto, str):
            raise ValueError(f"Contenido Markdown inválido para {nombre}.")
        citas = set(REGEX_CITA.findall(texto))
        if not citas:
            raise ValueError(f"{nombre}: página factual sin citas.")
        invalidas = citas - ids_lote
        if invalidas:
            raise ValueError(
                f"{nombre}: citas fuera del lote: {', '.join(sorted(invalidas))}."
            )
        if nombre in resultado:
            raise ValueError(f"Página duplicada en respuesta: {nombre}.")
        texto = texto.lstrip()
        if texto.startswith("---"):
            partes = texto.split("---", 2)
            if len(partes) != 3:
                raise ValueError(f"{nombre}: front matter incompleto.")
            metadatos = partes[1].strip().splitlines()
            if "origen: real" not in metadatos:
                raise ValueError(f"{nombre}: front matter inválido para una salida real.")
            modelo_existente = next(
                (linea.split(":", 1)[1].strip() for linea in metadatos if linea.startswith("modelo:")),
                "",
            )
            if modelo_existente and modelo_existente != modelo:
                raise ValueError(f"{nombre}: versión de modelo incompatible.")
            if not modelo_existente:
                metadatos.append(f"modelo: {modelo}")
            texto = f"---\n{chr(10).join(metadatos)}\n---{partes[2]}"
        else:
            texto = (
                f"---\ntipo: página\norigen: real\nmodelo: {modelo}\n---\n\n{texto}"
            )
        resultado[nombre] = texto
    return resultado


def cargar_gasto_real(registro: Path, perfil: str) -> float:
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


def comprobar_tope_antes_de_llamada(
    perfil: str,
    registro: Path,
    limite: float,
    entrada_estimada: int,
    tarifa: dict[str, Any],
    max_salida: int,
) -> None:
    gasto = cargar_gasto_real(registro, perfil)
    techo = limite * 0.8
    costo_maximo_lote = costo_usd(entrada_estimada, max_salida, tarifa)
    print(
        f"Previsión antes de API {perfil}: lote hasta USD {costo_maximo_lote:.6f}; "
        f"acumulado USD {gasto:.6f}; umbral de parada USD {techo:.2f}."
    )
    if gasto + costo_maximo_lote >= techo:
        raise ValueError(
            f"Se detiene antes de la llamada: el máximo estimado alcanzaría el 80% "
            f"del límite de {perfil}."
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
) -> None:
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
    error = ""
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
        error = f"{type(excepcion).__name__}: {excepcion}"
        raise
    finally:
        duracion = time.perf_counter() - inicio
        creados, modificados = archivos_modificados(antes, wiki)
        guardar_registro(registro_lotes, {
            "fecha_utc": marca,
            "modo": "simulado",
            "perfil": perfil,
            "modelo": "claude-sim" if perfil == "claude-sim" else "deepseek-sim",
            "lote": f"{lote_id:03d}",
            "reportes": ";".join(item["id"] for item in lote),
            "tokens_entrada": tokens_entrada,
            "tokens_salida": tokens_salida,
            "costo_usd": f"{costo:.8f}",
            "duracion_segundos": f"{duracion:.6f}",
            "archivos_creados": ";".join(creados),
            "archivos_modificados": ";".join(modificados),
            "errores": error,
        })


def ejecutar_lote_real(
    lote: list[dict[str, Any]],
    perfil: str,
    wiki: Path,
    registro_lotes: Path,
    tarifas: dict[str, Any],
    lote_id: int,
    esquema: str,
    env: dict[str, str],
    limite: float,
) -> None:
    mapa = {
        "claude": ("ANTHROPIC_API_KEY", "MODELO_CLAUDE"),
        "deepseek": ("DEEPSEEK_API_KEY", "MODELO_DEEPSEEK"),
    }
    nombre_clave, nombre_modelo = mapa[perfil]
    api_key = env[nombre_clave]
    modelo = env[nombre_modelo]
    tarifa = tarifas["perfiles"][perfil]
    if tarifa.get("modelo") and tarifa["modelo"] != modelo:
        raise ValueError(f"La tarifa configurada no corresponde al modelo {modelo}.")
    existentes = leer_todas_las_paginas(wiki) if wiki.exists() else ""
    entrada_estimada = estimar_tokens(
        esquema + "\n" + prompt_real(esquema, lote, existentes)
    )
    max_salida = int(tarifas["maximo_salida_tokens_real_por_lote"])
    comprobar_tope_antes_de_llamada(
        perfil, registro_lotes, limite, entrada_estimada, tarifa, max_salida
    )

    inicio = time.perf_counter()
    antes = {
        ruta.relative_to(wiki).as_posix(): ruta.read_bytes()
        for ruta in wiki.rglob("*")
        if ruta.is_file()
    } if wiki.exists() else {}
    try:
        if perfil == "claude":
            contenido, tokens_entrada, tokens_salida = llamada_anthropic(
                api_key, modelo, esquema, lote, existentes, max_salida
            )
        else:
            contenido, tokens_entrada, tokens_salida = llamada_deepseek(
                api_key, modelo, esquema, lote, existentes, max_salida
            )
        paginas = analizar_respuesta_real(
            contenido,
            {item["id"] for item in lote},
            modelo,
        )
        costo = costo_usd(tokens_entrada, tokens_salida, tarifa)
        marca = datetime.now(timezone.utc).isoformat(timespec="seconds")
        actualizar_wiki(
            wiki,
            perfil,
            "real",
            lote_id,
            paginas,
            (
                f"real; lote {lote_id:03d}; perfil {perfil}; versión {modelo}; "
                f"reportes {', '.join(item['id'] for item in lote)}; "
                f"tokens entrada/salida {tokens_entrada}/{tokens_salida}; "
                f"costo USD {costo:.8f}"
            ),
            simulado=False,
        )
        error = ""
    except Exception as excepcion:
        tokens_entrada = tokens_salida = 0
        costo = 0.0
        error = f"{type(excepcion).__name__}: {excepcion}"
        raise
    finally:
        duracion = time.perf_counter() - inicio
        creados, modificados = archivos_modificados(antes, wiki)
        guardar_registro(registro_lotes, {
            "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "modo": "real",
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
            "errores": error,
        })
    gasto = cargar_gasto_real(registro_lotes, perfil)
    if gasto >= limite * 0.8:
        raise ValueError(
            f"Umbral del 80% alcanzado para {perfil}: USD {gasto:.4f}; ingesta detenida."
        )


def preparar_configuracion_real(
    env: dict[str, str],
    perfiles: list[str],
    tarifas: dict[str, Any],
) -> dict[str, float]:
    limites: dict[str, float] = {}
    variables = {
        "claude": ("ANTHROPIC_API_KEY", "MODELO_CLAUDE", "LIMITE_CLAUDE_USD"),
        "deepseek": ("DEEPSEEK_API_KEY", "MODELO_DEEPSEEK", "LIMITE_DEEPSEEK_USD"),
    }
    for perfil in perfiles:
        clave, modelo, limite = variables[perfil]
        if not env.get(clave) or not env.get(modelo):
            raise ValueError(
                f"Modo real requiere {clave} y {modelo} definidos en .env."
            )
        limites[perfil] = float(env.get(limite, "0"))
        if limites[perfil] <= 0:
            raise ValueError(f"{limite} debe ser mayor que cero.")
        tarifa = tarifas.get("perfiles", {}).get(perfil)
        if not isinstance(tarifa, dict):
            raise ValueError(f"Falta tarifa para {perfil}.")
        if not tarifas.get("tarifas_real_verificadas"):
            raise ValueError(
                "Modo real detenido: config/tarifas.json marca tarifas no verificadas. "
                "Verifica los precios oficiales y actualiza la configuración antes de "
                "permitir cualquier llamada con costo."
            )
    return limites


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
    env_path: Path,
) -> int:
    if lote_tamano < 1:
        raise ValueError("El tamaño del lote debe ser positivo.")
    if perfiles != ["claude", "deepseek"] and modo == "real":
        raise ValueError("El modo real requiere ambos perfiles para mantener la comparación.")
    if modo == "simulado":
        perfiles_modo = [
            f"{perfil}-sim" for perfil in perfiles
        ]
    else:
        perfiles_modo = perfiles

    from verificar_esquema import verificar as verificar_esquema

    if verificar_esquema(esquema_dir) != 0:
        raise ValueError("Esquema inválido; ingesta cancelada.")
    esquema = (esquema_dir / "CLAUDE.md").read_text(encoding="utf-8")
    tarifas = cargar_json(tarifas_path)
    reportes = leer_fuentes(fuentes, max_reportes)
    validar_fuentes_anonimizadas(fuentes, privados, reportes)

    env: dict[str, str] = {}
    limites: dict[str, float] = {}
    if modo == "real":
        env = cargar_env(env_path)
        limites = preparar_configuracion_real(env, perfiles_modo, tarifas)

    lotes = [
        reportes[inicio:inicio + lote_tamano]
        for inicio in range(0, len(reportes), lote_tamano)
    ]
    salidas = {
        "claude-sim": "wiki-claude",
        "deepseek-sim": "wiki-deepseek",
        "claude": "wiki-claude",
        "deepseek": "wiki-deepseek",
    }
    tarifas_perfiles = tarifas["perfiles"]
    for numero_lote, lote in enumerate(lotes, start=1):
        for perfil in perfiles_modo:
            wiki = salida_raiz / salidas[perfil]
            if modo == "simulado":
                ejecutar_lote_simulado(
                    lote, reportes, perfil, wiki, registro_lotes,
                    tarifas_perfiles[perfil], numero_lote, esquema,
                )
            else:
                ejecutar_lote_real(
                    lote, perfil, wiki, registro_lotes,
                    tarifas_perfiles[perfil], numero_lote, esquema,
                    env, limites[perfil],
                )
            print(
                f"Lote {numero_lote}/{len(lotes)} {perfil}: "
                f"{len(lote)} reportes; modo={modo}."
            )
    print(
        f"Ingesta terminada: reportes={len(reportes)}, lotes={len(lotes)}, "
        f"perfiles={','.join(perfiles_modo)}, modo={modo}."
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
    parser.add_argument("--modo", choices=("simulado", "real"), default="simulado")
    parser.add_argument(
        "--perfiles",
        nargs="+",
        choices=("claude", "deepseek"),
        default=["claude", "deepseek"],
    )
    parser.add_argument("--lote", type=int, default=10)
    parser.add_argument("--max-reportes", type=int)
    parser.add_argument("--env", type=Path, default=Path(".env"))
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
            opciones.env,
        )
    except (
        OSError,
        ValueError,
        KeyError,
        json.JSONDecodeError,
        urllib.error.URLError,
        UnicodeError,
        csv.Error,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
