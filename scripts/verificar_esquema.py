
"""Verifica el esquema v2 y una bóveda wiki con fuentes indicadas explícitamente."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from catalogos import (
    cargar_catalogo,
    cargar_catalogo_base,
    clasificar_texto,
    normalizar,
)


RAIZ = Path(__file__).resolve().parents[1]
RUTA_CONFIG = RAIZ / "config" / "esquema_wiki.json"
RUTA_ESQUEMA = RAIZ / "esquema"
RUTA_WIKI_SINTETICA = RAIZ / "pruebas" / "datos_esquema" / "wiki_sintetica"
RUTA_FUENTES_SINTETICAS = RAIZ / "pruebas" / "datos_esquema" / "fichas_sinteticas"
RUTA_CATALOGOS = RAIZ / "config" / "catalogos"
REGEX_ENLACE = re.compile(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]")
ARCHIVOS_INFRAESTRUCTURA = {"index.md", "log.md", "SIMULADO.md"}
NIVELES_ESPERADOS = {"registrado", "frecuente", "estándar"}
ORIGENES_VALIDOS = {"sintético", "modelo", "fichas", "simulado"}
TIPOS_ESPERADOS = {
    "falla",
    "modelo",
    "maquina",
    "procedimiento",
    "repuesto",
    "pendiente",
    "frecuencia",
}


def verificar(esquema: Path) -> int:
    """Verifica que exista el archivo de instrucciones AGENTS.md."""
    agents = esquema / "AGENTS.md"

    if not agents.is_file():
        print(
            "Falta el archivo de instrucciones: AGENTS.md",
            file=sys.stderr,
        )
        return 1

    try:
        contenido = agents.read_text(encoding="utf-8").strip()
        if not contenido:
            print("Error: AGENTS.md está vacío.", file=sys.stderr)
            return 1
    except OSError as error:
        print(f"Error al leer AGENTS.md: {error}", file=sys.stderr)
        return 1

    print("Instrucciones válidas: AGENTS.md.")
    return 0


def _slug(texto: str) -> str:
    return normalizar(texto).replace(" ", "-")


def _validar_configuracion(configuracion: Any) -> list[str]:
    errores: list[str] = []
    if not isinstance(configuracion, dict):
        return ["El esquema debe ser un objeto JSON."]
    requeridos = {
        "version",
        "estado",
        "nivel_capacitacion",
        "patron_cita",
        "tipos_pagina",
        "niveles_conocimiento",
    }
    faltantes = sorted(requeridos - configuracion.keys())
    if faltantes:
        return ["Faltan campos de esquema: " + ", ".join(faltantes)]
    if not isinstance(configuracion["version"], str) or not configuracion["version"]:
        errores.append("La versión del esquema debe ser texto no vacío.")
    if not isinstance(configuracion["estado"], str) or not configuracion["estado"]:
        errores.append("El estado del esquema debe ser texto no vacío.")
    tipos = configuracion["tipos_pagina"]
    if not isinstance(tipos, dict) or set(tipos) != TIPOS_ESPERADOS:
        errores.append("El esquema debe declarar exactamente los siete tipos de página.")
    else:
        catalogos_validos = {"motivos", "causas", "equipos", "tecnicos", "repuestos"}
        for tipo, definicion in tipos.items():
            if not isinstance(definicion, dict):
                errores.append(f"Tipo de página inválido: {tipo}.")
                continue
            prefijo = definicion.get("prefijo_archivo")
            permitidos = definicion.get("catalogos")
            if prefijo != tipo:
                errores.append(f"{tipo}: el prefijo del archivo no coincide con el tipo.")
            if (
                not isinstance(permitidos, list)
                or not permitidos
                or not all(isinstance(nombre, str) for nombre in permitidos)
                or not set(permitidos).issubset(catalogos_validos)
            ):
                errores.append(f"{tipo}: debe indicar catálogos permitidos.")
    niveles = configuracion["niveles_conocimiento"]
    if not isinstance(niveles, dict) or set(niveles) != NIVELES_ESPERADOS:
        errores.append("El esquema debe declarar registrado, frecuente y estándar.")
    else:
        umbrales: list[int] = []
        for nivel, definicion in niveles.items():
            if not isinstance(definicion, dict):
                errores.append(f"Definición inválida para el nivel {nivel}.")
                continue
            minimo = definicion.get("minimo_reportes")
            capacitacion = definicion.get("capacitacion")
            if isinstance(minimo, bool) or not isinstance(minimo, int) or minimo < 1:
                errores.append(f"{nivel}: mínimo de reportes inválido.")
            else:
                umbrales.append(minimo)
            if not isinstance(capacitacion, bool):
                errores.append(f"{nivel}: `capacitacion` debe ser booleano.")
            elif capacitacion != (nivel == "estándar"):
                errores.append("Solo el nivel estándar puede habilitar capacitación.")
        if len(umbrales) == 3 and umbrales != sorted(set(umbrales)):
            errores.append("Los umbrales de niveles deben aumentar estrictamente.")
    if configuracion["nivel_capacitacion"] != "estándar":
        errores.append("El único nivel permitido para capacitación es estándar.")
    patron_cita = configuracion["patron_cita"]
    if not isinstance(patron_cita, str) or not patron_cita:
        errores.append("El patrón de citas debe ser texto no vacío.")
    else:
        try:
            re.compile(patron_cita)
        except re.error:
            errores.append("El patrón de citas no es una expresión regular válida.")
    return errores


def nombre_pagina_canonica(
    tipo: str,
    catalogo_id: str,
    configuracion: dict[str, Any],
    catalogos: dict[str, dict[str, Any]],
) -> str:
    definicion_tipo = configuracion["tipos_pagina"].get(tipo)
    if not isinstance(definicion_tipo, dict):
        raise ValueError(f"Tipo de página no reconocido: {tipo}.")
    for nombre_catalogo in definicion_tipo["catalogos"]:
        catalogo = catalogos.get(nombre_catalogo)
        if catalogo is None:
            continue
        items = catalogo.get("items", catalogo.get("motivos", []))
        for item in items:
            if item["id"] == catalogo_id:
                return (
                    f"{definicion_tipo['prefijo_archivo']}-"
                    f"{_slug(catalogo_id)}-{_slug(item['nombre'])}"
                )
    raise ValueError(f"ID no permitido para el tipo {tipo}: {catalogo_id}.")


def nombre_pagina_falla(texto: str, catalogo_motivos: dict[str, Any]) -> str:
    resultado = clasificar_texto(texto, catalogo_motivos)
    return (
        f"falla-{_slug(resultado['motivo_id'])}-"
        f"{_slug(resultado['nombre'])}"
    )


def extraer_citas(texto: str, patron_cita: str) -> set[str]:
    regex = re.compile(
        r"(?<![A-Za-z0-9])(?:"
        + patron_cita
        + r")(?![A-Za-z0-9-])"
    )
    return set(regex.findall(texto))


def _leer_metadatos(texto: str) -> tuple[dict[str, str], str]:
    lineas = texto.splitlines()
    if not lineas or lineas[0].strip() != "---":
        raise ValueError("falta encabezado YAML.")
    try:
        cierre = next(indice for indice in range(1, len(lineas)) if lineas[indice].strip() == "---")
    except StopIteration as error:
        raise ValueError("encabezado YAML sin cierre.") from error
    metadatos: dict[str, str] = {}
    for linea in lineas[1:cierre]:
        if ":" not in linea:
            raise ValueError("línea inválida en encabezado YAML.")
        clave, valor = linea.split(":", 1)
        clave = clave.strip()
        if not clave or clave in metadatos:
            raise ValueError("clave YAML vacía o duplicada.")
        metadatos[clave] = valor.strip().strip("\"'")
    return metadatos, "\n".join(lineas[cierre + 1 :])


def _cargar_catalogos(directorio: Path) -> dict[str, dict[str, Any]]:
    return {
        "motivos": cargar_catalogo(directorio / "motivos.json"),
        "causas": cargar_catalogo_base("causas", directorio),
        "equipos": cargar_catalogo_base("equipos", directorio),
        "tecnicos": cargar_catalogo_base("tecnicos", directorio),
        "repuestos": cargar_catalogo_base("repuestos", directorio),
    }


def _indice_catalogos(
    catalogos: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    indice: dict[str, dict[str, Any]] = {}
    for nombre_catalogo, catalogo in catalogos.items():
        items = catalogo.get("items", catalogo.get("motivos", []))
        for item in items:
            if item["id"] in indice:
                raise ValueError(f"ID de catálogo duplicado: {item['id']}.")
            indice[item["id"]] = {
                "catalogo": nombre_catalogo,
                "nombre": item["nombre"],
            }
    return indice


def verificar_esquema(
    ruta_config: Path = RUTA_CONFIG,
    ruta_esquema: Path = RUTA_ESQUEMA,
    ruta_wiki: Path = RUTA_WIKI_SINTETICA,
    ruta_fuentes: Path = RUTA_FUENTES_SINTETICAS,
    directorio_catalogos: Path = RUTA_CATALOGOS,
) -> list[str]:
    errores: list[str] = []
    try:
        configuracion = json.loads(ruta_config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"No se pudo cargar el JSON del esquema: {error}"]
    errores.extend(_validar_configuracion(configuracion))
    if errores:
        return errores

    agents = ruta_esquema / "AGENTS.md"
    try:
        contenido_instrucciones = agents.read_text(encoding="utf-8").strip()
        if not contenido_instrucciones:
            errores.append("AGENTS.md está vacío.")
    except OSError as error:
        errores.append(f"No se pudieron leer las instrucciones AGENTS.md: {error}.")
    if not ruta_wiki.is_dir():
        errores.append(f"No existe la carpeta wiki: {ruta_wiki}.")
    if not ruta_fuentes.is_dir():
        errores.append(f"No existe la carpeta de fichas fuente: {ruta_fuentes}.")
    if errores:
        return errores

    try:
        catalogos = _cargar_catalogos(directorio_catalogos)
        indice_catalogos = _indice_catalogos(catalogos)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        return [f"No se pudieron validar los catálogos: {error}"]
    fuentes = {
        ruta.stem
        for ruta in ruta_fuentes.rglob("*.md")
        if re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9-]*", ruta.stem)
    }
    if not fuentes:
        errores.append("No se encontraron fichas fuente R-*.")
        return errores

    archivos_wiki = sorted(
        ruta
        for ruta in ruta_wiki.rglob("*.md")
        if ruta.name not in ARCHIVOS_INFRAESTRUCTURA
    )
    if not archivos_wiki:
        errores.append("La wiki no contiene archivos Markdown.")
        return errores
    paginas: set[str] = {ruta.stem for ruta in archivos_wiki}
    entidades: set[tuple[str, str]] = set()
    niveles = configuracion["niveles_conocimiento"]
    tipos = configuracion["tipos_pagina"]
    total_citas = 0

    for ruta in archivos_wiki:
        try:
            texto = ruta.read_text(encoding="utf-8")
            metadatos, cuerpo = _leer_metadatos(texto)
        except (OSError, ValueError) as error:
            errores.append(f"{ruta.name}: {error}")
            continue
        tipo = metadatos.get("tipo", "")
        catalogo_id = metadatos.get("catalogo_id", "")
        nivel = metadatos.get("nivel_conocimiento", "")
        if tipo not in tipos:
            errores.append(f"{ruta.name}: tipo de página inválido.")
            continue
        if nivel not in niveles:
            errores.append(f"{ruta.name}: nivel de conocimiento inválido.")
            continue
        catalogo_no_registrado = (
            tipo in {"maquina", "modelo", "procedimiento", "pendiente", "repuesto", "frecuencia"}
            and catalogo_id == "no registrado"
        )
        if catalogo_no_registrado:
            nombre_canonico = ""
        else:
            try:
                nombre_canonico = indice_catalogos[catalogo_id]["nombre"]
            except KeyError:
                nombre_canonico = ""
        try:
            if catalogo_no_registrado:
                esperado = ruta.stem
            else:
                esperado = nombre_pagina_canonica(tipo, catalogo_id, configuracion, catalogos)
        except (KeyError, ValueError) as error:
            errores.append(f"{ruta.name}: {error}")
            continue
        permitido = tipos[tipo]["catalogos"]
        catalogo_permitido = (
            catalogo_no_registrado
            or indice_catalogos.get(catalogo_id, {}).get("catalogo") in permitido
        )
        if not catalogo_permitido:
            errores.append(f"{ruta.name}: ID fuera del catálogo permitido para {tipo}.")
        if ruta.stem != esperado:
            errores.append(f"{ruta.name}: nombre no derivado del ID y nombre canónico.")
        entidad = (tipo, catalogo_id)
        if not catalogo_no_registrado and entidad in entidades:
            errores.append(f"{ruta.name}: hay más de una página para {tipo} / {catalogo_id}.")
        if not catalogo_no_registrado:
            entidades.add(entidad)

        titulos = [linea[2:].strip() for linea in cuerpo.splitlines() if linea.startswith("# ")]
        if (
            not catalogo_no_registrado
            and (not titulos or normalizar(titulos[0]) != normalizar(nombre_canonico))
        ):
            errores.append(f"{ruta.name}: el título debe ser el nombre canónico del catálogo.")
        if metadatos.get("origen") not in ORIGENES_VALIDOS:
            errores.append(
                f"{ruta.name}: origen debe identificar datos sintéticos, de modelo o de fichas."
            )

        citas = extraer_citas(cuerpo, configuracion["patron_cita"])
        total_citas += len(citas)
        if not citas:
            errores.append(f"{ruta.name}: no contiene citas.")
        faltantes = sorted(cita for cita in citas if cita not in fuentes)
        if faltantes:
            errores.append(f"{ruta.name}: contiene citas sin ficha fuente.")
        minimo = niveles[nivel]["minimo_reportes"]
        nivel_esperado = max(
            (
                nombre
                for nombre, regla in niveles.items()
                if len(citas) >= regla["minimo_reportes"]
            ),
            key=lambda nombre: niveles[nombre]["minimo_reportes"],
            default=None,
        )
        if nivel != nivel_esperado or len(citas) < minimo:
            errores.append(f"{ruta.name}: el nivel no coincide con sus citas distintas.")
        capacitacion = metadatos.get("para_capacitacion", "").lower() == "true"
        if metadatos.get("para_capacitacion", "").lower() not in {"true", "false"}:
            errores.append(f"{ruta.name}: para_capacitacion debe ser true o false.")
        if capacitacion and nivel != configuracion["nivel_capacitacion"]:
            errores.append(f"{ruta.name}: solo estándar puede usarse en capacitación.")

        for enlace in REGEX_ENLACE.findall(cuerpo):
            destino = enlace.strip().replace("\\", "/").split("/")[-1]
            if destino.endswith(".md"):
                destino = destino[:-3]
            if destino not in paginas:
                errores.append(f"{ruta.name}: enlace [[{destino}]] no resuelto.")

    return errores


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=RUTA_CONFIG)
    parser.add_argument("--esquema", type=Path, default=RUTA_ESQUEMA)
    parser.add_argument("--wiki", type=Path, default=RUTA_WIKI_SINTETICA)
    parser.add_argument("--fuentes", type=Path, default=RUTA_FUENTES_SINTETICAS)
    parser.add_argument("--catalogos", type=Path, default=RUTA_CATALOGOS)
    opciones = parser.parse_args(argumentos)
    errores = verificar_esquema(
        opciones.config,
        opciones.esquema,
        opciones.wiki,
        opciones.fuentes,
        opciones.catalogos,
    )
    if errores:
        print("Esquema inválido:", file=sys.stderr)
        for error in errores:
            print(f"- {error}", file=sys.stderr)
        return 1
    fuentes = sum(
        1
        for ruta in opciones.fuentes.rglob("*.md")
        if re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9-]*", ruta.stem)
    )
    paginas = sum(1 for _ in opciones.wiki.rglob("*.md"))
    es_fixture = (
        opciones.wiki.resolve() == RUTA_WIKI_SINTETICA.resolve()
        and opciones.fuentes.resolve() == RUTA_FUENTES_SINTETICAS.resolve()
    )
    origen = "sintético" if es_fixture else "local_no_verificado"
    print(
        "Esquema válido: AGENTS.md presente; "
        f"páginas={paginas}; fichas_fuente={fuentes}; origen={origen}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
