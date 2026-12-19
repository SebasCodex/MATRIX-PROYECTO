
"""Pruebas del generador de respuestas sintéticas con perfil Gemini."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from banco_preguntas import COLUMNAS_BANCO
from generar_respuestas_sinteticas import (
    generar,
    cargar_fuentes_sinteticas,
)
from preparar_consulta_ciega import COLUMNAS_RESPUESTAS, PERFIL


def crear_fuentes(directorio: Path) -> None:
    directorio.mkdir(parents=True)

    for numero in range(1, 16):
        (directorio / f"R-{numero:06d}.md").write_text(
            "# Reporte sintético\n"
            "- origen: sintetico\n"
            f"- **Número de reporte**: R-{numero:06d}\n"
            "- **Equipo (modelo)**: Bomba sintética MX-200\n"
            "- **Motivo**: Falla ficticia\n"
            "- **Repuestos**: Filtro sintético F-01\n",
            encoding="utf-8",
        )


def crear_banco(destino: Path) -> None:
    categorias = (
        ["diagnostico"] * 12
        + ["frecuencia"] * 5
        + ["historia_maquina"] * 5
        + ["pendientes"] * 4
        + ["repuestos"] * 4
    )

    destino.parent.mkdir(parents=True, exist_ok=True)

    with destino.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=COLUMNAS_BANCO + ["origen"],
        )
        escritor.writeheader()

        for numero, categoria in enumerate(categorias, start=1):
            escritor.writerow({
                "id": f"Q{numero:02d}",
                "categoria": categoria,
                "pregunta": f"Pregunta sintética Q{numero:02d}",
                "respuesta_esperada": "Respuesta sintética [R-000001]",
                "reportes_respaldo": (
                    "R-000001;R-000002"
                    if categoria == "frecuencia"
                    else "R-000001"
                ),
                "campo_frecuencia": (
                    "modelo" if categoria == "frecuencia" else ""
                ),
                "valor_frecuencia": (
                    "Bomba sintética MX-200"
                    if categoria == "frecuencia"
                    else ""
                ),
                "conteo_esperado": (
                    "15" if categoria == "frecuencia" else ""
                ),
                "origen": "sintetico",
            })


class PruebasGenerarRespuestasSinteticas(unittest.TestCase):

    def preparar_entorno(self, base: Path):
        fuentes = (
            base / "pruebas" / "datos_sinteticos" / "fuentes"
        )
        banco = (
            base / "pruebas" / "datos_sinteticos" / "banco.csv"
        )
        salida = (
            base / "resultados_privados" / "respuestas_gemini.csv"
        )

        crear_fuentes(fuentes)
        crear_banco(banco)

        return banco, fuentes, salida

    def test_genera_30_respuestas_con_perfil_gemini(self):
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            banco, fuentes, salida = self.preparar_entorno(base)

            cantidad = generar(banco, fuentes, salida)

            self.assertEqual(cantidad, 30)
            self.assertTrue(salida.is_file())

            with salida.open(
                "r", encoding="utf-8", newline=""
            ) as archivo:
                lector = csv.DictReader(archivo)
                filas = list(lector)

            self.assertEqual(lector.fieldnames, COLUMNAS_RESPUESTAS)
            self.assertEqual(len(filas), 30)
            self.assertEqual(
                {fila["perfil"] for fila in filas},
                {PERFIL},
            )
            self.assertEqual(
                {fila["modo"] for fila in filas},
                {"simulado"},
            )
            self.assertEqual(
                {fila["id"] for fila in filas},
                {f"Q{numero:02d}" for numero in range(1, 31)},
            )

    def test_frecuencias_cuentan_las_15_fuentes(self):
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            banco, fuentes, salida = self.preparar_entorno(base)

            generar(banco, fuentes, salida)

            with salida.open(
                "r", encoding="utf-8", newline=""
            ) as archivo:
                filas = list(csv.DictReader(archivo))

            frecuencias = [
                fila for fila in filas
                if fila["id"] in {
                    f"Q{numero:02d}" for numero in range(13, 18)
                }
            ]

            self.assertEqual(len(frecuencias), 5)

            for fila in frecuencias:
                self.assertIn(
                    "15 reportes coinciden",
                    fila["respuesta"],
                )
                self.assertEqual(
                    fila["respuesta"].count("[R-"),
                    15,
                )

    def test_rechaza_fuentes_fuera_de_carpeta_permitida(self):
        with tempfile.TemporaryDirectory() as temporal:
            fuentes = Path(temporal) / "fuentes"
            crear_fuentes(fuentes)

            with self.assertRaisesRegex(
                ValueError, "solo lee fixtures"
            ):
                cargar_fuentes_sinteticas(fuentes)

    def test_no_sobrescribe_respuestas_existentes(self):
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            banco, fuentes, salida = self.preparar_entorno(base)

            salida.parent.mkdir(parents=True)
            salida.write_text(
                "archivo protegido",
                encoding="utf-8",
            )

            with self.assertRaises(FileExistsError):
                generar(banco, fuentes, salida)

            self.assertEqual(
                salida.read_text(encoding="utf-8"),
                "archivo protegido",
            )

    def test_rechaza_salida_fuera_de_resultados_privados(self):
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            banco, fuentes, _ = self.preparar_entorno(base)
            salida = base / "respuestas.csv"

            with self.assertRaisesRegex(
                ValueError, "resultados_privados"
            ):
                generar(banco, fuentes, salida)


if __name__ == "__main__":
    unittest.main()
