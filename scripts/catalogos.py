"""Clasificación determinista y revisión local del catálogo propuesto de motivos."""

from __future__ import annotations

import argparse
import difflib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from .comun import campo_canonico, leer_markdown, quitar_acentos
except ImportError:
    from comun import campo_canonico, leer_markdown, quitar_acentos


RUTA_CATALOGO = Path("config/catalogos/motivos.json")
RUTA_CANDIDATOS = Path("datos_privados/candidatos_motivos.json")
RUTA_CLASIFICACION = Path("datos_privados/clasificacion_motivos.jsonl")
RUTA_MUESTRA = Path("datos_privados/muestra_otro_motivos.jsonl")
RUTA_EXPORTACION = Path("config/catalogos/exportacion_motivos_v1.json")
REGEX_REPORTE = re.compile(r"R-[A-Za-z0-9][A-Za-z0-9-]*")
NOTA_EXPORTACION = "formato pendiente de confirmar con P3"
TIPOS_CATALOGOS_BASE = {
    "causas": "CAU",
    "equipos": "EQM",
    "tecnicos": "TEC",
    "repuestos": "REP",
}
CAUSAS_CERRADAS = {f"CAU-{numero:02d}" for numero in range(1, 9)}
NOMBRES_CAUSAS_CERRADAS = {
    "CAU-01": "cabezal seco por falta de uso",
    "CAU-02": "damper o filtro gastado",
    "CAU-03": "tinta de terceros",
    "CAU-04": "falla electrica del local",
    "CAU-05": "manipulacion del operador",
    "CAU-06": "desgaste normal",
    "CAU-07": "falla de fabrica",
    "CAU-08": "no se determino",
}


def normalizar(texto: Any) -> str:
    """Normaliza acentos, mayúsculas, puntuación y variantes de línea DTF."""
    plano = quitar_acentos("" if texto is None else str(texto)).lower()
    plano = re.sub(r"[^a-z0-9]+", " ", plano)
    plano = re.sub(
        r"\b(?:ploter|plotter)\s+dtf(?:\s+2h(?:d)?)?\b",
        "dtf",
        plano,
    )
    plano = re.sub(r"\bdtf\s+2h(?:d)?\b", "dtf", plano)
    return re.sub(r"\s+", " ", plano).strip()


def validar_catalogo(catalogo: dict[str, Any]) -> None:
    requeridos = {"version", "estado", "umbral_similitud", "motivos", "reglas_declarativas"}
    faltantes = sorted(requeridos - catalogo.keys())
    if faltantes:
        raise ValueError("Faltan campos de catálogo: " + ", ".join(faltantes))
    if not isinstance(catalogo["version"], str) or not catalogo["version"].strip():
        raise ValueError("`version` debe ser texto no vacío.")
    if not isinstance(catalogo["estado"], str) or not catalogo["estado"].strip():
        raise ValueError("`estado` debe ser texto no vacío.")
    umbral = catalogo["umbral_similitud"]
    if isinstance(umbral, bool) or not isinstance(umbral, (int, float)) or not 0 <= umbral <= 1:
        raise ValueError("`umbral_similitud` debe ser un número entre 0 y 1.")
    if not isinstance(catalogo["motivos"], list) or not catalogo["motivos"]:
        raise ValueError("`motivos` debe ser una lista no vacía.")
    if not isinstance(catalogo["reglas_declarativas"], list):
        raise ValueError("`reglas_declarativas` debe ser una lista.")

    ids: set[str] = set()
    variantes: dict[str, str] = {}
    otros = 0
    for indice, motivo in enumerate(catalogo["motivos"], start=1):
        if not isinstance(motivo, dict):
            raise ValueError(f"Motivo {indice}: se esperaba un objeto.")
        for campo in ("id", "nombre", "definicion", "variantes"):
            if campo not in motivo:
                raise ValueError(f"Motivo {indice}: falta `{campo}`.")
        if not all(
            isinstance(motivo[campo], str) and motivo[campo].strip()
            for campo in ("id", "nombre", "definicion")
        ):
            raise ValueError(f"Motivo {indice}: id, nombre y definicion no pueden estar vacíos.")
        if motivo["id"] in ids:
            raise ValueError(f"ID de motivo repetido: {motivo['id']}.")
        ids.add(motivo["id"])
        if not isinstance(motivo["variantes"], list):
            raise ValueError(f"{motivo['id']}: `variantes` debe ser una lista.")
        for variante in motivo["variantes"]:
            if not isinstance(variante, str) or not normalizar(variante):
                raise ValueError(f"{motivo['id']}: variante vacía o inválida.")
            clave = normalizar(variante)
            if clave in variantes:
                raise ValueError(
                    f"Variante repetida entre {variantes[clave]} y {motivo['id']}: "
                    f"{variante!r}."
                )
            variantes[clave] = motivo["id"]
        if normalizar(motivo["nombre"]) == "otro":
            otros += 1
            if motivo["variantes"]:
                raise ValueError("El motivo `otro` no debe tener variantes.")
        if "linea" in motivo and not isinstance(motivo["linea"], str):
            raise ValueError(f"{motivo['id']}: `linea` debe ser texto.")

    if otros != 1:
        raise ValueError("Debe existir exactamente un motivo llamado `otro`.")
    for indice, regla in enumerate(catalogo["reglas_declarativas"], start=1):
        if not isinstance(regla, dict) or regla.get("id") not in ids:
            raise ValueError(f"Regla {indice}: ID de motivo desconocido.")
        todas = regla.get("contiene_todas", [])
        alguna = regla.get("contiene_alguna", [])
        if not isinstance(todas, list) or not isinstance(alguna, list):
            raise ValueError(f"Regla {indice}: las condiciones deben ser listas.")
        terminos = todas + alguna
        if not terminos or any(not isinstance(termino, str) or not normalizar(termino) for termino in terminos):
            raise ValueError(f"Regla {indice}: debe tener términos de búsqueda válidos.")
        minimo = regla.get("minimo_coincidencias", len(todas) if todas else 1)
        if isinstance(minimo, bool) or not isinstance(minimo, int) or not 1 <= minimo <= len(terminos):
            raise ValueError(f"Regla {indice}: `minimo_coincidencias` es inválido.")


def cargar_catalogo(ruta: Path = RUTA_CATALOGO) -> dict[str, Any]:
    try:
        catalogo = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON inválido en {ruta}: {error}") from error
    if not isinstance(catalogo, dict):
        raise ValueError("El catálogo debe ser un objeto JSON.")
    validar_catalogo(catalogo)
    return catalogo


def clasificar_texto(texto: str, catalogo: dict[str, Any]) -> dict[str, Any]:
    validar_catalogo(catalogo)
    original = "" if texto is None else str(texto)
    normalizado = normalizar(original)
    motivos = sorted(catalogo["motivos"], key=lambda motivo: motivo["id"])
    otro = next(motivo for motivo in motivos if normalizar(motivo["nombre"]) == "otro")

    exactos = [
        motivo
        for motivo in motivos
        if normalizar(motivo["nombre"]) != "otro"
        and (
            normalizar(motivo["nombre"]) == normalizado
            or any(normalizar(variante) == normalizado for variante in motivo["variantes"])
        )
    ]
    if exactos:
        seleccionado = exactos[0]
        return _resultado(seleccionado, "variante_exacta", 1.0, original)

    palabras = set(normalizado.split())
    reglas_aplicables: list[tuple[int, str, dict[str, Any]]] = []
    for regla in catalogo["reglas_declarativas"]:
        todas = [palabra for termino in regla.get("contiene_todas", []) for palabra in normalizar(termino).split()]
        alguna = [palabra for termino in regla.get("contiene_alguna", []) for palabra in normalizar(termino).split()]
        coincidencias = sum(palabra in palabras for palabra in todas)
        coincidencias += sum(palabra in palabras for palabra in alguna)
        minimo = regla.get("minimo_coincidencias", len(todas) if todas else 1)
        todas_cumplidas = all(palabra in palabras for palabra in todas)
        alguna_cumplida = not alguna or any(palabra in palabras for palabra in alguna)
        if todas_cumplidas and alguna_cumplida and coincidencias >= minimo:
            seleccionado = next(motivo for motivo in motivos if motivo["id"] == regla["id"])
            reglas_aplicables.append((coincidencias, seleccionado["id"], seleccionado))
    if reglas_aplicables:
        _, _, seleccionado = sorted(reglas_aplicables, key=lambda item: (-item[0], item[1]))[0]
        return _resultado(seleccionado, "regla_declarativa", None, original)

    candidatos: list[tuple[float, str, dict[str, Any]]] = []
    for motivo in motivos:
        if motivo["id"] == otro["id"]:
            continue
        for variante in motivo["variantes"]:
            similitud = difflib.SequenceMatcher(
                None,
                normalizado,
                normalizar(variante),
            ).ratio()
            candidatos.append((similitud, motivo["id"], motivo))
    if candidatos:
        similitud, _, seleccionado = sorted(
            candidatos,
            key=lambda item: (-item[0], item[1]),
        )[0]
        if similitud >= float(catalogo["umbral_similitud"]):
            return _resultado(seleccionado, "similitud", similitud, original)
    return _resultado(otro, "otro", None, original)


def _resultado(motivo: dict[str, Any], metodo: str, similitud: float | None, texto: str) -> dict[str, Any]:
    resultado: dict[str, Any] = {
        "motivo_id": motivo["id"],
        "nombre": motivo["nombre"],
        "metodo": metodo,
        "similitud": similitud,
    }
    if normalizar(motivo["nombre"]) == "otro":
        resultado["texto_otro"] = texto
    return resultado


def nombre_archivo_motivo(motivo_id: str, nombre: str, prefijo: str = "falla") -> str:
    """Deriva un nombre estable que incluye el ID canónico y evita colisiones."""
    segmentos = (prefijo, normalizar(motivo_id), normalizar(nombre))
    return "-".join(segmento.replace(" ", "-") for segmento in segmentos) + ".md"


def cargar_reportes(carpeta: Path) -> list[dict[str, Any]]:
    if not carpeta.is_dir():
        raise ValueError(f"No existe la carpeta de reportes: {carpeta}")
    reportes: list[dict[str, Any]] = []
    for ruta in sorted(carpeta.rglob("*.md")):
        campos = leer_markdown(ruta)
        motivo = next(
            (valor.strip() for etiqueta, valor in campos if campo_canonico(etiqueta) == "motivo"),
            "",
        )
        if not motivo:
            continue
        origen = next(
            (
                valor.strip()
                for etiqueta, valor in campos
                if normalizar(etiqueta) in {"origen", "origen de fixture"}
            ),
            "",
        )
        coincidencia = REGEX_REPORTE.search(ruta.stem)
        reportes.append({
            "reporte": coincidencia.group(0) if coincidencia else ruta.stem,
            "motivo": motivo,
            "sintetico": "sintet" in normalizar(origen),
        })
    if not reportes:
        raise ValueError(f"No se encontraron archivos Markdown con un campo Motivo en {carpeta}.")
    return reportes


def _asegurar_salida_privada(ruta: Path) -> None:
    if "datos_privados" not in {parte.lower() for parte in ruta.resolve().parts}:
        raise ValueError("Los textos de reportes deben guardarse solo bajo datos_privados/.")


def _escribir_json(ruta: Path, contenido: Any, requiere_privacidad: bool = True) -> None:
    if requiere_privacidad:
        _asegurar_salida_privada(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps(contenido, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def generar_candidatos(carpeta: Path, catalogo: dict[str, Any], salida: Path) -> int:
    reportes = cargar_reportes(carpeta)
    conteo: Counter[str] = Counter(
        reporte["motivo"] for reporte in reportes
        if clasificar_texto(reporte["motivo"], catalogo)["metodo"] == "otro"
    )
    variantes = []
    for texto, cantidad in sorted(conteo.items(), key=lambda par: (-par[1], normalizar(par[0]), par[0])):
        sugerencias = _sugerencias(texto, catalogo)
        variantes.append({
            "texto": texto,
            "normalizado": normalizar(texto),
            "cantidad": cantidad,
            "sugerencias": sugerencias,
        })
    _escribir_json(salida, {
        "version": catalogo["version"],
        "origen": "sintético" if all(reporte["sintetico"] for reporte in reportes) else "local_no_verificado",
        "candidatos_otro": variantes,
    })
    print(f"Candidatos escritos bajo datos_privados/: {len(variantes)} texto(s) únicos.")
    return len(variantes)


def _sugerencias(texto: str, catalogo: dict[str, Any], limite: int = 3) -> list[dict[str, Any]]:
    candidatos = []
    for motivo in catalogo["motivos"]:
        if motivo["nombre"] == "otro":
            continue
        for variante in motivo["variantes"]:
            ratio = difflib.SequenceMatcher(None, normalizar(texto), normalizar(variante)).ratio()
            candidatos.append((ratio, motivo["id"], motivo["nombre"]))
    mejores: dict[str, tuple[float, str]] = {}
    for ratio, motivo_id, nombre in sorted(candidatos, key=lambda item: (-item[0], item[1])):
        if motivo_id not in mejores:
            mejores[motivo_id] = (ratio, nombre)
    return [
        {"id": motivo_id, "nombre": nombre, "similitud": ratio}
        for motivo_id, (ratio, nombre) in sorted(
            mejores.items(),
            key=lambda item: (-item[1][0], item[0]),
        )[:limite]
    ]


def generar_clasificaciones(carpeta: Path, catalogo: dict[str, Any], salida: Path) -> int:
    _asegurar_salida_privada(salida)
    reportes = cargar_reportes(carpeta)
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open("w", encoding="utf-8", newline="") as archivo:
        for reporte in reportes:
            clasificacion = clasificar_texto(reporte["motivo"], catalogo)
            fila = {
                "reporte": reporte["reporte"],
                "motivo_id": clasificacion["motivo_id"],
                "nombre": clasificacion["nombre"],
                "metodo": clasificacion["metodo"],
                "similitud": clasificacion["similitud"],
                "sintetico": reporte["sintetico"],
            }
            if clasificacion["metodo"] == "otro":
                fila["texto_otro"] = reporte["motivo"]
            archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"Clasificaciones escritas bajo datos_privados/: {len(reportes)} reporte(s).")
    return len(reportes)


def calcular_cobertura(carpeta: Path, catalogo: dict[str, Any]) -> dict[str, Any]:
    reportes = cargar_reportes(carpeta)
    conteos: Counter[str] = Counter()
    for reporte in reportes:
        conteos[clasificar_texto(reporte["motivo"], catalogo)["motivo_id"]] += 1
    id_otro = next(
        motivo["id"] for motivo in catalogo["motivos"]
        if normalizar(motivo["nombre"]) == "otro"
    )
    cantidad_otro = conteos[id_otro]
    porcentaje_otro = 100.0 * cantidad_otro / len(reportes)
    sintetico = all(reporte["sintetico"] for reporte in reportes)
    return {
        "origen": "sintético" if sintetico else "local_no_verificado",
        "reportes": len(reportes),
        "otro": cantidad_otro,
        "porcentaje_otro": porcentaje_otro,
        "conteos": dict(sorted(conteos.items())),
    }


def generar_muestra(carpeta: Path, catalogo: dict[str, Any], cantidad: int, salida: Path) -> int:
    if cantidad < 1:
        raise ValueError("La cantidad de muestra debe ser positiva.")
    _asegurar_salida_privada(salida)
    reportes = cargar_reportes(carpeta)
    otros = [
        reporte for reporte in reportes
        if clasificar_texto(reporte["motivo"], catalogo)["metodo"] == "otro"
    ]
    seleccion = random.SystemRandom().sample(otros, min(cantidad, len(otros)))
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open("w", encoding="utf-8", newline="") as archivo:
        for reporte in seleccion:
            archivo.write(json.dumps({
                "reporte": reporte["reporte"],
                "texto": reporte["motivo"],
                "sintetico": reporte["sintetico"],
            }, ensure_ascii=False) + "\n")
    print(
        f"Muestra escrita bajo datos_privados/: solicitadas={cantidad}; "
        f"disponibles={len(otros)}; seleccionadas={len(seleccion)}."
    )
    return len(seleccion)


def exportar_catalogo(catalogo: dict[str, Any], salida: Path) -> None:
    exportacion = {
        "version": catalogo["version"],
        "nota": NOTA_EXPORTACION,
        "motivos": [
            {
                campo: motivo[campo]
                for campo in ("id", "nombre", "definicion", "variantes", "linea")
                if campo in motivo
            }
            for motivo in catalogo["motivos"]
        ],
    }
    _escribir_json(salida, exportacion, requiere_privacidad=False)
    print(f"Catálogo exportado: versión={catalogo['version']}; nota={NOTA_EXPORTACION}.")


def cargar_catalogo_base(
    tipo: str,
    directorio: Path = Path("config/catalogos"),
) -> dict[str, Any]:
    if tipo not in TIPOS_CATALOGOS_BASE:
        raise ValueError(f"Tipo de catálogo base desconocido: {tipo}.")
    ruta = directorio / f"{tipo}.json"
    try:
        catalogo = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON inválido en {ruta}: {error}") from error
    if not isinstance(catalogo, dict):
        raise ValueError(f"El catálogo {tipo} debe ser un objeto JSON.")
    validar_catalogo_base(tipo, catalogo)
    return catalogo


def validar_catalogo_base(tipo: str, catalogo: dict[str, Any]) -> None:
    if tipo not in TIPOS_CATALOGOS_BASE:
        raise ValueError(f"Tipo de catálogo base desconocido: {tipo}.")
    requeridos = {"version", "estado", "origen", "items"}
    faltantes = sorted(requeridos - catalogo.keys())
    if faltantes:
        raise ValueError(f"{tipo}: faltan campos: {', '.join(faltantes)}.")
    if not all(
        isinstance(catalogo[campo], str) and catalogo[campo].strip()
        for campo in ("version", "estado", "origen")
    ):
        raise ValueError(f"{tipo}: versión, estado y origen deben ser texto no vacío.")
    if not isinstance(catalogo["items"], list):
        raise ValueError(f"{tipo}: `items` debe ser una lista.")
    if tipo != "tecnicos" and not catalogo["items"]:
        raise ValueError(f"{tipo}: el catálogo no puede estar vacío.")

    prefijo = TIPOS_CATALOGOS_BASE[tipo]
    ids: set[str] = set()
    variantes: dict[str, str] = {}
    patron_id = re.compile(rf"^{prefijo}-\d{{2}}$")
    for indice, item in enumerate(catalogo["items"], start=1):
        if not isinstance(item, dict):
            raise ValueError(f"{tipo}: el elemento {indice} debe ser un objeto.")
        if not {"id", "nombre", "variantes"}.issubset(item):
            raise ValueError(f"{tipo}: el elemento {indice} requiere id, nombre y variantes.")
        identificador = item["id"]
        nombre = item["nombre"]
        if not isinstance(identificador, str) or not patron_id.fullmatch(identificador):
            raise ValueError(f"{tipo}: ID inválido en el elemento {indice}.")
        if identificador in ids:
            raise ValueError(f"{tipo}: ID repetido {identificador}.")
        ids.add(identificador)
        if not isinstance(nombre, str) or not normalizar(nombre):
            raise ValueError(f"{tipo}: nombre vacío para {identificador}.")
        if not isinstance(item["variantes"], list):
            raise ValueError(f"{tipo}: variantes debe ser una lista para {identificador}.")
        if tipo == "tecnicos":
            if nombre != identificador:
                raise ValueError("El catálogo de técnicos solo puede contener códigos TEC-xx.")
            if not all(
                isinstance(variante, str)
                and re.fullmatch(r"TEC[\s-]*\d{2}", variante, re.IGNORECASE)
                for variante in item["variantes"]
            ):
                raise ValueError("Las variantes de técnicos solo pueden ser códigos TEC-xx.")
        for variante in [nombre, *item["variantes"]]:
            if not isinstance(variante, str) or not normalizar(variante):
                raise ValueError(f"{identificador}: variante vacía o inválida.")
            clave = normalizar(variante)
            propietario = variantes.get(clave)
            if propietario is not None and propietario != identificador:
                raise ValueError(
                    f"{tipo}: variante compartida por {propietario} y {identificador}."
                )
            variantes[clave] = identificador

        if tipo == "equipos":
            linea = item.get("linea")
            cabezales = item.get("cabezales")
            ancho_mm = item.get("ancho_mm")
            if not isinstance(linea, str) or not linea.strip():
                raise ValueError(f"{identificador}: falta línea de impresión.")
            if isinstance(cabezales, bool) or not isinstance(cabezales, int) or cabezales < 1:
                raise ValueError(f"{identificador}: cantidad de cabezales inválida.")
            if isinstance(ancho_mm, bool) or not isinstance(ancho_mm, int) or ancho_mm < 1:
                raise ValueError(f"{identificador}: ancho en mm inválido.")
        elif tipo == "repuestos" and item.get("tipo_repuesto") not in {
            "consumible",
            "no_consumible",
        }:
            raise ValueError(f"{identificador}: tipo de repuesto inválido.")

    if tipo == "causas":
        if ids != CAUSAS_CERRADAS:
            raise ValueError("Causas debe conservar la lista cerrada CAU-01 a CAU-08.")
        nombres = {item["id"]: normalizar(item["nombre"]) for item in catalogo["items"]}
        if nombres != NOMBRES_CAUSAS_CERRADAS:
            raise ValueError("Causas debe conservar los ocho nombres canónicos propuestos.")

    huerfanas = catalogo.get("variantes_huerfanas", [])
    if not isinstance(huerfanas, list) or huerfanas:
        raise ValueError(f"{tipo}: el catálogo contiene variantes huérfanas.")


def resolver_catalogo_base(texto: str, catalogo: dict[str, Any]) -> str | None:
    clave = normalizar(texto)
    if not clave:
        return None
    for item in catalogo["items"]:
        if clave == normalizar(item["nombre"]) or any(
            clave == normalizar(variante) for variante in item["variantes"]
        ):
            return item["id"]
    return None


def calcular_cobertura_base(
    tipo: str,
    valores: list[str],
    catalogo: dict[str, Any],
    origen: str,
) -> dict[str, Any]:
    validar_catalogo_base(tipo, catalogo)
    entradas = [valor for valor in valores if isinstance(valor, str) and normalizar(valor)]
    conteos: Counter[str] = Counter()
    huerfanas: Counter[str] = Counter()
    for valor in entradas:
        identificador = resolver_catalogo_base(valor, catalogo)
        if identificador is None:
            huerfanas[valor] += 1
        else:
            conteos[identificador] += 1
    reconocidos = sum(conteos.values())
    porcentaje = (100.0 * reconocidos / len(entradas)) if entradas else None
    return {
        "catalogo": tipo,
        "origen": origen,
        "total": len(entradas),
        "reconocidos": reconocidos,
        "sin_correspondencia": sum(huerfanas.values()),
        "porcentaje": porcentaje,
        "conteos": dict(sorted(conteos.items())),
        "variantes_huerfanas": [
            {"texto": valor, "cantidad": cantidad}
            for valor, cantidad in sorted(huerfanas.items())
        ],
    }


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogo", type=Path, default=RUTA_CATALOGO)
    subcomandos = parser.add_subparsers(dest="comando", required=True)

    candidatos = subcomandos.add_parser("candidatos", help="Guardar textos clasificados como otro en datos privados.")
    candidatos.add_argument("carpeta", type=Path)
    candidatos.add_argument("--salida", type=Path, default=RUTA_CANDIDATOS)

    clasificar = subcomandos.add_parser("clasificar", help="Clasificar motivos sin mostrar textos en consola.")
    clasificar.add_argument("carpeta", type=Path)
    clasificar.add_argument("--salida", type=Path, default=RUTA_CLASIFICACION)

    cobertura = subcomandos.add_parser("cobertura", help="Calcular cobertura y porcentaje clasificado como otro.")
    cobertura.add_argument("carpeta", type=Path)

    muestra = subcomandos.add_parser("muestra", help="Guardar una muestra aleatoria de otro en datos privados.")
    muestra.add_argument("carpeta", type=Path)
    muestra.add_argument("-n", type=int, default=50)
    muestra.add_argument("--salida", type=Path, default=RUTA_MUESTRA)

    exportar = subcomandos.add_parser("exportar", help="Exportar una versión neutra del catálogo.")
    exportar.add_argument("--salida", type=Path, default=RUTA_EXPORTACION)

    validar_base = subcomandos.add_parser(
        "base-validar",
        help="Validar los catálogos base de causas, equipos, técnicos y repuestos.",
    )
    validar_base.add_argument("--directorio", type=Path, default=Path("config/catalogos"))

    cobertura_base = subcomandos.add_parser(
        "base-cobertura",
        help="Medir cobertura desde una entrada JSON y guardar variantes desconocidas en privado.",
    )
    cobertura_base.add_argument("tipo", choices=sorted(TIPOS_CATALOGOS_BASE))
    cobertura_base.add_argument("entrada", type=Path)
    cobertura_base.add_argument("--directorio", type=Path, default=Path("config/catalogos"))
    cobertura_base.add_argument(
        "--salida",
        type=Path,
        default=Path("datos_privados/cobertura_catalogos.json"),
    )
    return parser


def main(argumentos: list[str] | None = None) -> int:
    opciones = crear_parser().parse_args(argumentos)
    try:
        if opciones.comando == "base-validar":
            for tipo in TIPOS_CATALOGOS_BASE:
                catalogo_base = cargar_catalogo_base(tipo, opciones.directorio)
                print(f"{tipo}: catálogo válido; elementos={len(catalogo_base['items'])}.")
            return 0
        if opciones.comando == "base-cobertura":
            entrada = json.loads(opciones.entrada.read_text(encoding="utf-8"))
            if not isinstance(entrada, dict) or not isinstance(entrada.get("valores"), list):
                raise ValueError("La entrada debe ser un JSON con una lista `valores`.")
            origen = entrada.get("origen", "local_no_verificado")
            if not isinstance(origen, str):
                raise ValueError("El campo `origen` debe ser texto.")
            resultado = calcular_cobertura_base(
                opciones.tipo,
                entrada["valores"],
                cargar_catalogo_base(opciones.tipo, opciones.directorio),
                origen,
            )
            _escribir_json(opciones.salida, resultado)
            etiqueta = (
                "Cobertura sintética"
                if normalizar(origen) == "sintetico"
                else "Cobertura local; origen no verificado"
            )
            porcentaje = (
                "sin entradas"
                if resultado["porcentaje"] is None
                else f"{resultado['porcentaje']:.2f}%"
            )
            print(
                f"{etiqueta} ({opciones.tipo}): "
                f"reconocidos={resultado['reconocidos']}/{resultado['total']}; "
                f"sin_correspondencia={resultado['sin_correspondencia']}; "
                f"cobertura={porcentaje}."
            )
            print("Variantes detalladas guardadas en datos_privados/.")
            return 0
        catalogo = cargar_catalogo(opciones.catalogo)
        if opciones.comando == "candidatos":
            generar_candidatos(opciones.carpeta, catalogo, opciones.salida)
        elif opciones.comando == "clasificar":
            generar_clasificaciones(opciones.carpeta, catalogo, opciones.salida)
        elif opciones.comando == "cobertura":
            resultado = calcular_cobertura(opciones.carpeta, catalogo)
            etiqueta = (
                "Cobertura sintética; no representa cobertura real"
                if resultado["origen"] == "sintético"
                else "Cobertura del conjunto local; origen no verificado"
            )
            print(
                f"{etiqueta}: reportes={resultado['reportes']}; "
                f"otro={resultado['otro']}; "
                f"porcentaje_otro={resultado['porcentaje_otro']:.2f}%."
            )
            for motivo_id, cantidad in resultado["conteos"].items():
                print(f"{motivo_id}: {cantidad}")
        elif opciones.comando == "muestra":
            generar_muestra(opciones.carpeta, catalogo, opciones.n, opciones.salida)
        elif opciones.comando == "exportar":
            exportar_catalogo(catalogo, opciones.salida)
        return 0
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
