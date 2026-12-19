
"""Genera respuestas sintéticas por reglas; no emula calidad de modelos."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from banco_preguntas import cargar_banco, separar_reportes_respaldo
from comun import campo_canonico, leer_markdown, normalizar
from preparar_consulta_ciega import COLUMNAS_RESPUESTAS, PERFIL


def cargar_fuentes_sinteticas(
    directorio: Path,
) -> dict[str, dict[str, str]]:
    partes = {parte.lower() for parte in directorio.resolve().parts}

    if "datos_sinteticos" not in partes or "fuentes" not in partes:
        raise ValueError(
            "El mock T08 solo lee fixtures bajo "
            "pruebas/datos_sinteticos/fuentes/."
        )

    if not directorio.is_dir():
        raise ValueError(
            f"No existe el directorio de fixtures: {directorio}"
        )

    registros: dict[str, dict[str, str]] = {}

    for ruta in sorted(directorio.glob("R-*.md")):
        if not re.fullmatch(r"R-\d{6}\.md", ruta.name):
            raise ValueError(f"Nombre de fixture inválido: {ruta.name}")

        contenido = ruta.read_text(encoding="utf-8")

        if "origen: sintetico" not in contenido:
            raise ValueError(
                f"{ruta.name}: falta la marca origen: sintetico."
            )

        campos = {
            campo_canonico(etiqueta): valor.strip()
            for etiqueta, valor in leer_markdown(ruta)
        }

        registros[ruta.stem] = campos

    if len(registros) != 15:
        raise ValueError(
            "El banco T08 de mock requiere 15 fuentes sintéticas; "
            f"tiene {len(registros)}."
        )

    return registros


def valor_o_no_registrado(
    campos: dict[str, str],
    campo: str,
) -> str:
    return campos.get(campo, "").strip() or "no registrado"


def responder(
    fila: dict[str, str],
    fuentes: dict[str, dict[str, str]],
) -> str:
    respaldos = separar_reportes_respaldo(
        fila["reportes_respaldo"]
    )

    inexistentes = respaldos - fuentes.keys()

    if inexistentes:
        raise ValueError(
            f"{fila['id']}: fuentes sintéticas inexistentes: "
            + ", ".join(sorted(inexistentes))
        )

    if fila["categoria"] == "frecuencia":
        campo = campo_canonico(fila["campo_frecuencia"])
        valor = normalizar(fila["valor_frecuencia"])

        coincidencias = sorted(
            reporte
            for reporte, campos in fuentes.items()
            if normalizar(campos.get(campo, "")) == valor
        )

        citas = " ".join(
            f"[{reporte}]"
            for reporte in coincidencias
        )

        return (
            f"Salida simulada por reglas: {len(coincidencias)} "
            f"reportes coinciden con "
            f"«{fila['valor_frecuencia']}». {citas}"
        )

    reporte = sorted(respaldos)[0]
    campos = fuentes[reporte]

    if fila["categoria"] == "diagnostico":
        evidencia = (
            f"Motivo: {valor_o_no_registrado(campos, 'motivo')}; "
            f"revisión inicial: "
            f"{valor_o_no_registrado(campos, 'revision_inicial')}"
        )

    elif fila["categoria"] == "historia_maquina":
        evidencia = (
            f"Máquina: {valor_o_no_registrado(campos, 'serie')}; "
            f"modelo: {valor_o_no_registrado(campos, 'modelo')}; "
            f"procedimiento: "
            f"{valor_o_no_registrado(campos, 'procedimiento')}; "
            f"conclusión: "
            f"{valor_o_no_registrado(campos, 'conclusion')}"
        )

    elif fila["categoria"] == "pendientes":
        evidencia = (
            "Recomendación: "
            + valor_o_no_registrado(campos, "recomendaciones")
        )

    elif fila["categoria"] == "repuestos":
        evidencia = (
            "Repuestos: "
            + valor_o_no_registrado(campos, "repuestos")
        )

    else:
        raise ValueError(
            f"{fila['id']}: categoría no soportada."
        )

    return f"Salida simulada por reglas: {evidencia} [{reporte}]"


def escribir_respuestas(
    ruta: Path,
    filas: list[dict[str, str]],
    perfil: str = PERFIL,
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)

    with ruta.open("x", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=COLUMNAS_RESPUESTAS,
        )

        escritor.writeheader()

        for fila in filas:
            escritor.writerow({
                "id": fila["id"],
                "respuesta": fila["respuesta"],
                "modo": "simulado",
                "perfil": perfil,
            })


def generar(
    banco_path: Path,
    fuentes_path: Path,
    gemini_path: Path,
) -> int:
    banco = cargar_banco(banco_path)

    if any(
        fila["origen"] != "sintetico"
        for fila in banco
    ):
        raise ValueError(
            "Solo se acepta banco con origen=sintetico."
        )

    fuentes = cargar_fuentes_sinteticas(fuentes_path)

    respuestas = [
        {
            "id": fila["id"],
            "respuesta": responder(fila, fuentes),
        }
        for fila in banco
    ]

    if "resultados_privados" not in {
        parte.lower()
        for parte in gemini_path.resolve().parts
    }:
        raise ValueError(
            "Las respuestas se deben guardar en "
            "resultados_privados/ ignorado por Git."
        )

    if gemini_path.exists():
        raise FileExistsError(
            f"No se sobrescriben respuestas existentes: {gemini_path}"
        )

    escribir_respuestas(
        gemini_path,
        respuestas,
        PERFIL,
    )

    print(
        f"Respuestas sintéticas generadas: {len(respuestas)}; "
        f"perfil={PERFIL}; modo=simulado."
    )

    print(
        "Generación mediante reglas deterministas; "
        "no se llamó a la API de Gemini ni a otros modelos."
    )

    print("No se calcularon métricas de calidad.")

    return len(respuestas)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--banco",
        type=Path,
        default=Path(
            "pruebas/datos_sinteticos/banco_sintetico.csv"
        ),
    )

    parser.add_argument(
        "--fuentes",
        type=Path,
        default=Path(
            "pruebas/datos_sinteticos/fuentes"
        ),
    )

    parser.add_argument(
        "--gemini-sim",
        type=Path,
        default=Path(
            "resultados_privados/respuestas_gemini_sim.csv"
        ),
    )

    opciones = parser.parse_args(argumentos)

    try:
        generar(
            opciones.banco,
            opciones.fuentes,
            opciones.gemini_sim,
        )

        return 0

    except (
        OSError,
        ValueError,
        UnicodeError,
        csv.Error,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
