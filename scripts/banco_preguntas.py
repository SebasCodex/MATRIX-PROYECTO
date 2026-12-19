"""Lectura y validación estructural compartida del banco de evaluación."""

from __future__ import annotations

import csv
import re
from pathlib import Path


REGEX_REPORTE = re.compile(r"^R-[A-Za-z0-9][A-Za-z0-9-]*$")
COLUMNAS_BANCO = [
    "id",
    "categoria",
    "pregunta",
    "respuesta_esperada",
    "reportes_respaldo",
    "campo_frecuencia",
    "valor_frecuencia",
    "conteo_esperado",
]
CUOTAS_CATEGORIAS = {
    "diagnostico": 12,
    "frecuencia": 5,
    "historia_maquina": 5,
    "pendientes": 4,
    "repuestos": 4,
}


def separar_reportes_respaldo(valor: str) -> set[str]:
    partes = [parte.strip() for parte in valor.split(";") if parte.strip()]
    if not partes or any(not REGEX_REPORTE.fullmatch(parte) for parte in partes):
        raise ValueError(
            "reportes_respaldo debe contener IDs R-###### separados por punto y coma."
        )
    if len(partes) != len(set(partes)):
        raise ValueError("reportes_respaldo no debe repetir reportes.")
    return set(partes)


def cargar_banco(ruta: Path) -> list[dict[str, str]]:
    if not ruta.is_file():
        raise ValueError(f"No existe el banco de preguntas: {ruta}")
    with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames not in (COLUMNAS_BANCO, COLUMNAS_BANCO + ["origen"]):
            raise ValueError(
                "Columnas incompatibles en el banco; esperadas: "
                + ", ".join(COLUMNAS_BANCO)
            )
        filas = list(lector)
    for numero_fila, fila in enumerate(filas, start=2):
        if None in fila or any(valor is None for valor in fila.values()):
            raise ValueError(f"Fila {numero_fila}: cantidad de columnas inválida.")
        if "origen" not in fila:
            fila["origen"] = ""
        elif fila["origen"].strip() not in {"sintetico", "tecnico"}:
            raise ValueError(
                f"Fila {numero_fila}: origen debe ser `sintetico` o `tecnico`."
            )
    if len(filas) != 30:
        raise ValueError(f"El banco debe tener 30 preguntas; tiene {len(filas)}.")
    ids = [fila["id"].strip() for fila in filas]
    ids_esperados = [f"Q{numero:02d}" for numero in range(1, 31)]
    if ids != ids_esperados:
        raise ValueError("Los IDs deben ser Q01..Q30, en ese orden, sin duplicados.")
    for categoria, cuota in CUOTAS_CATEGORIAS.items():
        actual = sum(fila["categoria"].strip() == categoria for fila in filas)
        if actual != cuota:
            raise ValueError(
                f"Categoría {categoria}: se requieren {cuota}; se encontraron {actual}."
            )
    categorias_desconocidas = sorted(
        {fila["categoria"].strip() for fila in filas} - set(CUOTAS_CATEGORIAS)
    )
    if categorias_desconocidas:
        raise ValueError(
            "Categorías desconocidas: " + ", ".join(categorias_desconocidas)
        )
    return filas


def campos_pendientes(filas: list[dict[str, str]]) -> list[str]:
    pendientes: list[str] = []
    for fila in filas:
        requeridos = [
            "pregunta",
            "respuesta_esperada",
            "reportes_respaldo",
        ]
        if fila["categoria"] == "frecuencia":
            requeridos.extend([
                "campo_frecuencia",
                "valor_frecuencia",
                "conteo_esperado",
            ])
        for campo in requeridos:
            if not fila.get(campo, "").strip():
                pendientes.append(f"{fila['id']}.{campo}")
    return pendientes
