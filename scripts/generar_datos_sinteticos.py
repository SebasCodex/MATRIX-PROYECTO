"""Crea quince reportes, fuentes y banco de consulta exclusivamente sintéticos."""

from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any


RAIZ = Path(__file__).resolve().parents[1]
DESTINO_PREDETERMINADO = RAIZ / "pruebas" / "datos_sinteticos"
COLUMNAS_REPORTE = [
    "Origen de fixture",
    "Número de reporte",
    "Fecha",
    "Técnico",
    "Cliente/empresa",
    "Equipo (modelo)",
    "Número de serie",
    "Motivo",
    "Causa",
    "Revisión inicial",
    "Procedimiento",
    "Conclusión",
    "Recomendaciones",
    "Repuestos",
    "Teléfono",
    "Correo electrónico",
    "Contacto",
    "Dirección",
    "Firma",
    "Aviso legal",
    "Pie de página",
    "Casilla vacía",
]
COLUMNAS_BANCO = [
    "id",
    "categoria",
    "pregunta",
    "respuesta_esperada",
    "reportes_respaldo",
    "campo_frecuencia",
    "valor_frecuencia",
    "conteo_esperado",
    "origen",
]
GRUPOS = [
    {
        "modelo": "Bomba MX-200",
        "motivo": "Pérdida de presión",
        "causa": "Filtro obstruido",
        "repuestos": "Filtro sintético FS-01",
        "revision": "Revición inicial: presión bajo el rango.",
        "procedimiento": "Se canbio el filtro y se midió el caudal.",
        "conclusion": "La presión volvió al rango de prueba.",
        "recomendaciones": "Revisar el filtro en 90 días.",
    },
    {
        "modelo": "Compresor SX-10",
        "motivo": "Motor no arranca",
        "causa": "Terminales flojos",
        "repuestos": "Terminal sintético TS-02",
        "revision": "Revisión inicial: conexión intermitente.",
        "procedimiento": "Se ajustaron los terminales; prueba sintética normal.",
        "conclusion": "El motor inició durante la prueba.",
        "recomendaciones": "Verificar el apriete en la próxima visita.",
    },
    {
        "modelo": "Válvula VR-30",
        "motivo": "Fuga de aceite",
        "causa": "Empaque gastado",
        "repuestos": "Empaque sintético ES-03",
        "revision": "Inspección sintética: fuga en el empaque.",
        "procedimiento": "Se remplazó el empaque de prueba.",
        "conclusion": "No se observó fuga en la prueba final.",
        "recomendaciones": "Inspeccionar el empaque en 60 días.",
    },
]


def sin_acentos(valor: str) -> str:
    return "".join(
        caracter
        for caracter in unicodedata.normalize("NFKD", valor)
        if not unicodedata.combining(caracter)
    )


def normalizar(valor: str) -> str:
    return re.sub(r"\s+", " ", sin_acentos(valor).lower()).strip()


def crear_reportes() -> list[dict[str, str]]:
    filas: list[dict[str, str]] = []
    for numero in range(1, 16):
        grupo = GRUPOS[(numero - 1) // 5]
        id_reporte = f"R-{900000 + numero}"
        cliente = (
            "Av. Sintética 123, Lima"
            if numero == 2
            else f"Empresa Sintética {(numero - 1) % 4 + 1:02d} S.A.C."
        )
        serie = "" if numero in {4, 8, 12, 15} else f"SERIE-FICTICIA-{numero:04d}"
        revision = "" if numero in {3, 10} else grupo["revision"]
        procedimiento = "" if numero in {5, 13} else grupo["procedimiento"]
        conclusion = "" if numero in {9, 15} else grupo["conclusion"]
        recomendaciones = "" if numero in {5, 10, 15} else grupo["recomendaciones"]
        repuesto = "" if numero in {4, 11} else grupo["repuestos"]
        filas.append({
            "Origen de fixture": "SINTÉTICO — NO ES UN REPORTE REAL",
            "Número de reporte": id_reporte,
            "Fecha": date(2026, 1, (numero % 28) + 1).isoformat(),
            "Técnico": f"Técnico Ficticio {(numero - 1) % 3 + 1:02d}",
            "Cliente/empresa": cliente,
            "Equipo (modelo)": grupo["modelo"],
            "Número de serie": serie,
            "Motivo": (
                f"{grupo['motivo']}; visita ficticia de Ana Sintética {numero:04d}."
            ),
            "Causa": grupo["causa"],
            "Revisión inicial": revision,
            "Procedimiento": procedimiento,
            "Conclusión": conclusion,
            "Recomendaciones": recomendaciones,
            "Repuestos": repuesto,
            "Teléfono": f"+1 202 555 01{numero:02d}",
            "Correo electrónico": f"contacto{numero:02d}@example.invalid",
            "Contacto": f"Ana Sintética {numero:04d}",
            "Dirección": f"Calle Inventada {numero:03d}, Lima",
            "Firma": f"Firma ficticia {numero:04d}",
            "Aviso legal": "Texto legal sintético para descartarse en la limpieza.",
            "Pie de página": "Pie sintético para descartarse en la limpieza.",
            "Casilla vacía": "☐",
        })
    return filas


def campos_fuente(fila: dict[str, str], numero: int) -> dict[str, str]:
    grupo = GRUPOS[(numero - 1) // 5]
    return {
        "Número de reporte": fila["Número de reporte"],
        "Fecha": fila["Fecha"],
        "Técnico": f"TEC-{(numero - 1) % 3 + 1:03d}",
        "Cliente/empresa": f"CLI-{(numero - 1) % 4 + 1:04d}",
        "Equipo (modelo)": fila["Equipo (modelo)"],
        "Serie": f"EQ-9001-{(numero - 1) // 5 + 1:02d}",
        "Motivo": grupo["motivo"],
        "Causa": grupo["causa"],
        "Revisión inicial": fila["Revisión inicial"],
        "Procedimiento": fila["Procedimiento"],
        "Conclusión": fila["Conclusión"],
        "Recomendaciones": fila["Recomendaciones"],
        "Repuestos": fila["Repuestos"],
    }


def crear_banco(fuentes: list[dict[str, str]]) -> list[dict[str, str]]:
    banco: list[dict[str, str]] = []
    etiquetas = {
        "modelo": "Equipo (modelo)",
        "motivo": "Motivo",
        "causa": "Causa",
        "repuestos": "Repuestos",
    }

    def leer_campo(fila: dict[str, str], campo: str) -> str:
        return fila[etiquetas[campo]]

    def agregar(
        categoria: str,
        pregunta: str,
        respuesta: str,
        respaldos: list[str],
        campo_frecuencia: str = "",
        valor_frecuencia: str = "",
        conteo: int | str = "",
    ) -> None:
        banco.append({
            "id": f"Q{len(banco) + 1:02d}",
            "categoria": categoria,
            "pregunta": pregunta,
            "respuesta_esperada": respuesta,
            "reportes_respaldo": ";".join(respaldos),
            "campo_frecuencia": campo_frecuencia,
            "valor_frecuencia": valor_frecuencia,
            "conteo_esperado": str(conteo),
            "origen": "sintetico",
        })

    for fila in fuentes[:12]:
        reporte = fila["Número de reporte"]
        respuesta = (
            f"Motivo registrado: {fila['Motivo']} [{reporte}]"
        )
        agregar(
            "diagnostico",
            f"¿Qué motivo se registró en {reporte}?",
            respuesta,
            [reporte],
        )

    frecuencias = [
        ("modelo", GRUPOS[0]["modelo"]),
        ("motivo", GRUPOS[0]["motivo"]),
        ("causa", GRUPOS[1]["causa"]),
        ("repuestos", GRUPOS[2]["repuestos"]),
        ("modelo", GRUPOS[2]["modelo"]),
    ]
    for campo, valor in frecuencias:
        coincidencias = [
            fila["Número de reporte"]
            for fila in fuentes
            if normalizar(leer_campo(fila, campo)) == normalizar(valor)
        ]
        citas = " ".join(f"[{reporte}]" for reporte in coincidencias)
        agregar(
            "frecuencia",
            f"¿Cuántos reportes registran {campo} «{valor}»?",
            f"Se cuentan {len(coincidencias)} reportes para «{valor}». {citas}",
            coincidencias,
            campo,
            valor,
            len(coincidencias),
        )

    for fila in (fuentes[0], fuentes[1], fuentes[5], fuentes[6], fuentes[10]):
        reporte = fila["Número de reporte"]
        maquina = fila["Serie"]
        respuesta = (
            f"Máquina {maquina}, modelo {fila['Equipo (modelo)']}; "
            f"procedimiento: {fila['Procedimiento'] or 'no registrado'}; "
            f"conclusión: {fila['Conclusión'] or 'no registrado'} [{reporte}]"
        )
        agregar(
            "historia_maquina",
            f"¿Qué procedimiento consta para {maquina} en {reporte}?",
            respuesta,
            [reporte],
        )

    for fila in (fuentes[1], fuentes[2], fuentes[6], fuentes[11]):
        reporte = fila["Número de reporte"]
        agregar(
            "pendientes",
            f"¿Qué recomendación quedó registrada en {reporte}?",
            f"Recomendación: {fila['Recomendaciones'] or 'no registrado'} [{reporte}]",
            [reporte],
        )

    for fila in (fuentes[0], fuentes[5], fuentes[10], fuentes[14]):
        reporte = fila["Número de reporte"]
        agregar(
            "repuestos",
            f"¿Qué repuesto se registró en {reporte}?",
            f"Repuesto: {fila['Repuestos'] or 'no registrado'} [{reporte}]",
            [reporte],
        )
    return banco


def escribir_fuente_sintetica(ruta: Path, campos: dict[str, str]) -> None:
    lineas = [
        "---",
        "origen: sintetico",
        "tipo: fixture",
        "---",
        "> SINTÉTICO — DATOS FICTICIOS PARA PRUEBAS; NO ES UN REPORTE REAL.",
        "",
        "# Reporte sintético",
    ]
    lineas.extend(
        f"- **{etiqueta}**: {valor}"
        for etiqueta, valor in campos.items()
    )
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def generar(destino: Path) -> None:
    filas = crear_reportes()
    fuentes = [
        campos_fuente(fila, numero)
        for numero, fila in enumerate(filas, start=1)
    ]
    directorio_fuentes = destino / "fuentes"
    directorio_fuentes.mkdir(parents=True, exist_ok=True)
    for fila, fuente in zip(filas, fuentes):
        escribir_fuente_sintetica(
            directorio_fuentes / f"{fila['Número de reporte']}.md",
            fuente,
        )
    with (destino / "sintetico_reportes.csv").open(
        "w", encoding="utf-8", newline=""
    ) as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_REPORTE)
        escritor.writeheader()
        escritor.writerows(filas)
    banco = crear_banco(fuentes)
    with (destino / "banco_sintetico.csv").open(
        "w", encoding="utf-8", newline=""
    ) as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_BANCO)
        escritor.writeheader()
        escritor.writerows(banco)
    (destino / "README.md").write_text(
        "# Datos sintéticos de prueba\n\n"
        "Todos los reportes, nombres, teléfonos, direcciones y hallazgos de esta carpeta "
        "son ficticios. No corresponden a clientes ni exportaciones de RP-TECH. "
        "`sintetico_reportes.csv` contiene 15 filas con errores intencionales, campos "
        "vacíos y una dirección mal ubicada. `fuentes/` contiene sus fixtures "
        "anonimizados, y `banco_sintetico.csv` contiene 30 preguntas exclusivamente "
        "sintéticas para probar T08. No usar estos resultados para evaluar proveedores.\n",
        encoding="utf-8",
    )
    print(
        f"Generados: reportes={len(filas)}, fuentes_anonimizadas={len(fuentes)}, "
        f"preguntas_sinteticas={len(banco)}; origen=sintetico."
    )


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=DESTINO_PREDETERMINADO)
    opciones = parser.parse_args(argumentos)
    try:
        generar(opciones.salida)
        return 0
    except OSError as error:
        print(f"Error al generar fixtures sintéticos: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
