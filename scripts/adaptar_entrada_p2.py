"""Adaptador configurable de JSON privado para los lectores T03 y T04."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from comun import es_vacio, renderizar_markdown


CAMPOS_T04 = ("causas", "equipos", "tecnicos", "repuestos")
CAMPOS_REQUERIDOS = ("motivo", "equipos", "tecnicos", "repuestos")
CAMPOS_CONFIGURABLES = ("motivo", *CAMPOS_T04)
CAMPO_AUXILIAR = "codigo_repuesto"
PATRON_TECNICO = re.compile(r"TEC[\s-]*(\d{2})", re.IGNORECASE)
ORIGEN_LOCAL = "local_no_verificado"
FALTA = object()


def _esta_en_datos_privados(ruta: Path) -> bool:
    return any(parte.casefold() == "datos_privados" for parte in ruta.resolve().parts)


def _obtener_ruta(objeto: Any, ruta: str) -> Any:
    actual = objeto
    for componente in ruta.split("."):
        if not componente or not isinstance(actual, dict) or componente not in actual:
            return FALTA
        actual = actual[componente]
    return actual


def _registros_de(documento: Any, ruta_registros: str) -> list[Any]:
    if ruta_registros == "-":
        if isinstance(documento, list):
            registros = documento
        elif isinstance(documento, dict):
            registros = [documento]
        else:
            registros = FALTA
    else:
        registros = _obtener_ruta(documento, ruta_registros)
    if registros is FALTA:
        raise ValueError("No se encontró la ruta configurada para la lista de registros.")
    if not isinstance(registros, list):
        raise ValueError("La ruta configurada debe señalar una lista JSON.")
    if len(registros) > 999999:
        raise ValueError("La lista supera el máximo de 999999 registros.")
    return registros


def _texto_o_vacio(valor: Any) -> tuple[str | None, bool]:
    if es_vacio(valor):
        return None, True
    if not isinstance(valor, str):
        return None, False
    texto = valor.strip()
    return (texto or None), True


def _textos_catalogo(valor: Any) -> tuple[list[str], bool]:
    elementos = valor if isinstance(valor, list) else [valor]
    textos: list[str] = []
    for elemento in elementos:
        texto, valido = _texto_o_vacio(elemento)
        if not valido:
            return [], False
        if texto is not None:
            textos.append(texto)
    return textos, True


def adaptar_documento(
    documento: Any,
    ruta_registros: str,
    campos: dict[str, str],
) -> dict[str, Any]:
    """Transforma registros en memoria; los textos fuente no se imprimen."""
    faltan_mapeos = [campo for campo in CAMPOS_REQUERIDOS if not campos.get(campo, "").strip()]
    if faltan_mapeos:
        raise ValueError("Faltan rutas de campos obligatorias: " + ", ".join(faltan_mapeos) + ".")

    registros = _registros_de(documento, ruta_registros)
    markdown_t03: dict[str, str] = {}
    valores_t04 = {campo: [] for campo in CAMPOS_T04}
    codigos_repuesto: list[str] = []
    invalidos: list[dict[str, Any]] = []
    ausencias_por_campo = {campo: 0 for campo in CAMPOS_CONFIGURABLES + (CAMPO_AUXILIAR,)}
    vacios_por_campo = {campo: 0 for campo in CAMPOS_CONFIGURABLES + (CAMPO_AUXILIAR,)}
    valores_tecnico_invalidos = 0
    causas_no_disponibles = not campos.get("causas", "").strip()
    codigo_repuesto_mapeado = bool(campos.get(CAMPO_AUXILIAR, "").strip())

    for indice, registro in enumerate(registros, start=1):
        ausentes: list[str] = []
        invalidos_campo: list[str] = []
        if not isinstance(registro, dict):
            invalidos.append({"indice": indice, "campos_invalidos": ["registro"]})
            continue

        valor_motivo = _obtener_ruta(registro, campos["motivo"])
        if valor_motivo is FALTA:
            ausentes.append("motivo")
            ausencias_por_campo["motivo"] += 1
        else:
            motivo, valido = _texto_o_vacio(valor_motivo)
            if not valido:
                invalidos_campo.append("motivo")
            elif motivo is None:
                ausentes.append("motivo")
                vacios_por_campo["motivo"] += 1
            else:
                nombre = f"R-{indice:06d}.md"
                markdown_t03[nombre] = renderizar_markdown([
                    ("Motivo", motivo),
                    ("Origen de fixture", ORIGEN_LOCAL),
                ])

        for campo in CAMPOS_T04:
            if campo == "causas" and causas_no_disponibles:
                continue
            valor = _obtener_ruta(registro, campos[campo])
            if valor is FALTA:
                ausentes.append(campo)
                ausencias_por_campo[campo] += 1
                continue
            textos, valido = _textos_catalogo(valor)
            if not valido:
                invalidos_campo.append(campo)
                continue
            if not textos:
                vacios_por_campo[campo] += 1
                continue
            if campo == "tecnicos":
                codigos: list[str] = []
                for texto in textos:
                    coincidencia = PATRON_TECNICO.fullmatch(texto)
                    if coincidencia is None:
                        break
                    codigos.append(f"TEC-{coincidencia.group(1)}")
                if len(codigos) != len(textos):
                    invalidos_campo.append(campo)
                    valores_tecnico_invalidos += 1
                    continue
                valores_t04[campo].extend(codigos)
                continue
            valores_t04[campo].extend(textos)

        ruta_codigo = campos.get(CAMPO_AUXILIAR, "").strip()
        if ruta_codigo:
            valor_codigo = _obtener_ruta(registro, ruta_codigo)
            if valor_codigo is FALTA:
                ausentes.append(CAMPO_AUXILIAR)
                ausencias_por_campo[CAMPO_AUXILIAR] += 1
            else:
                codigos, valido = _textos_catalogo(valor_codigo)
                if not valido:
                    invalidos_campo.append(CAMPO_AUXILIAR)
                elif codigos:
                    codigos_repuesto.extend(codigos)
                else:
                    vacios_por_campo[CAMPO_AUXILIAR] += 1

        if ausentes or invalidos_campo:
            invalidos.append({
                "indice": indice,
                **({"campos_ausentes": sorted(set(ausentes))} if ausentes else {}),
                **({"campos_invalidos": sorted(set(invalidos_campo))} if invalidos_campo else {}),
            })

    entradas_t04 = {
        campo: {"origen": ORIGEN_LOCAL, "valores": valores}
        for campo, valores in valores_t04.items()
    }
    manifiesto = {
        "version": "1.0",
        "origen": ORIGEN_LOCAL,
        "registros_entrada": len(registros),
        "reportes_t03_generados": len(markdown_t03),
        "valores_t04": {campo: len(valores) for campo, valores in valores_t04.items()},
        "categorias_t04_no_disponibles": ["causas"] if causas_no_disponibles else [],
        "valores_codigo_repuesto_auxiliares": len(codigos_repuesto),
        "campo_codigo_repuesto_mapeado": codigo_repuesto_mapeado,
        "campos_ausentes_por_registro": ausencias_por_campo,
        "campos_vacios_por_registro": vacios_por_campo,
        "valores_tecnico_invalidos": valores_tecnico_invalidos,
        "registros_invalidos": invalidos,
        "rutas_de_campos": campos,
        "ruta_registros": ruta_registros,
    }
    return {
        "reportes_t03": markdown_t03,
        "entradas_t04": entradas_t04,
        "codigos_repuesto": codigos_repuesto,
        "manifiesto": manifiesto,
    }


def _escribir_json_nuevo(ruta: Path, contenido: Any) -> None:
    with ruta.open("x", encoding="utf-8", newline="") as archivo:
        json.dump(contenido, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


def ejecutar_adaptacion(
    entrada: Path,
    salida: Path,
    ruta_registros: str,
    campos: dict[str, str],
) -> dict[str, Any]:
    if entrada.suffix.lower() != ".json":
        raise ValueError("La entrada debe tener extensión .json.")
    if not _esta_en_datos_privados(entrada):
        raise ValueError("La entrada debe permanecer bajo datos_privados/.")
    if not _esta_en_datos_privados(salida):
        raise ValueError("La salida debe permanecer bajo datos_privados/.")
    if entrada.resolve() == salida.resolve() or entrada.resolve() in salida.resolve().parents:
        raise ValueError("La carpeta de salida no puede contener ni reemplazar la entrada.")
    if salida.exists():
        raise FileExistsError("La carpeta de salida ya existe; no se sobrescribió.")

    try:
        documento = json.loads(entrada.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(
            f"El JSON no es válido (línea {error.lineno}, columna {error.colno})."
        ) from error
    except UnicodeDecodeError as error:
        raise ValueError("El JSON no usa una codificación UTF-8 válida.") from error

    adaptacion = adaptar_documento(documento, ruta_registros, campos)
    salida.mkdir(parents=True, exist_ok=False)
    directorio_t03 = salida / "t03_reportes"
    directorio_t03.mkdir()
    for nombre, contenido in adaptacion["reportes_t03"].items():
        with (directorio_t03 / nombre).open("x", encoding="utf-8", newline="") as archivo:
            archivo.write(contenido)

    directorio_t04 = salida / "t04_entradas"
    directorio_t04.mkdir()
    for campo, contenido in adaptacion["entradas_t04"].items():
        _escribir_json_nuevo(directorio_t04 / f"{campo}.json", contenido)
    if adaptacion["manifiesto"]["campo_codigo_repuesto_mapeado"]:
        _escribir_json_nuevo(
            directorio_t04 / "codigos_repuesto.json",
            {"origen": ORIGEN_LOCAL, "valores": adaptacion["codigos_repuesto"]},
        )

    _escribir_json_nuevo(salida / "manifiesto.json", adaptacion["manifiesto"])
    resumen = {
        "registros_entrada": adaptacion["manifiesto"]["registros_entrada"],
        "reportes_t03_generados": adaptacion["manifiesto"]["reportes_t03_generados"],
        "registros_invalidos": len(adaptacion["manifiesto"]["registros_invalidos"]),
        "valores_t04": adaptacion["manifiesto"]["valores_t04"],
    }
    return resumen


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("salida", type=Path)
    parser.add_argument(
        "--ruta-registros",
        default="-",
        help="Ruta separada por puntos a la lista; use '-' si la raíz JSON ya es una lista.",
    )
    for campo in CAMPOS_CONFIGURABLES:
        parser.add_argument(
            f"--campo-{campo}",
            required=campo in CAMPOS_REQUERIDOS,
            default="",
            help=f"Ruta del campo {campo}; omítalo si no está disponible.",
        )
    parser.add_argument(
        f"--campo-{CAMPO_AUXILIAR}",
        default="",
        help="Ruta auxiliar de código de repuesto; no se usa en cobertura T04.",
    )
    return parser


def main(argumentos: list[str] | None = None) -> int:
    opciones = crear_parser().parse_args(argumentos)
    campos = {
        campo: getattr(opciones, f"campo_{campo}")
        for campo in CAMPOS_CONFIGURABLES + (CAMPO_AUXILIAR,)
    }
    campos = {campo: ("" if ruta == "-" else ruta) for campo, ruta in campos.items()}
    try:
        resumen = ejecutar_adaptacion(
            opciones.entrada,
            opciones.salida,
            opciones.ruta_registros,
            campos,
        )
    except OSError:
        print(
            "Error local de lectura o escritura; no se imprimieron rutas ni valores.",
            file=sys.stderr,
        )
        return 1
    except ValueError as error:
        print(f"Error de adaptación: {error}", file=sys.stderr)
        return 1

    print(
        "Adaptación local terminada: "
        f"registros={resumen['registros_entrada']}; "
        f"reportes_T03={resumen['reportes_t03_generados']}; "
        f"registros_inválidos={resumen['registros_invalidos']}."
    )
    for campo, cantidad in resumen["valores_t04"].items():
        print(f"valores_T04_{campo}={cantidad}.")
    print("Detalles de registros inválidos: manifiesto privado; no se imprimieron valores.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
