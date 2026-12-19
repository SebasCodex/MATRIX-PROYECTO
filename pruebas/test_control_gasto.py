"""Pruebas del límite preventivo de gasto, sin llamadas a proveedores."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from scripts.control_gasto import (
    COLUMNAS_LOTES,
    comprobar_tope_antes_de_llamada,
    gasto_acumulado,
)


class PruebasControlGasto(unittest.TestCase):
    def crear_registro(self, ruta: Path) -> None:
        filas = [
            {
                "fecha_utc": "2026-11-27T00:00:00+00:00",
                "modo": "real",
                "perfil": "gemini",
                "modelo": "modelo-real",
                "lote": "001",
                "reportes": "R-000001",
                "tokens_entrada": "10",
                "tokens_salida": "10",
                "costo_usd": "19.999",
                "duracion_segundos": "1.0",
                "archivos_creados": "",
                "archivos_modificados": "",
                "errores": "",
            },
            {
                "fecha_utc": "2026-11-27T00:00:00+00:00",
                "modo": "simulado",
                "perfil": "gemini-sim",
                "modelo": "gemini-sim",
                "lote": "001",
                "reportes": "R-000001",
                "tokens_entrada": "10",
                "tokens_salida": "10",
                "costo_usd": "1000",
                "duracion_segundos": "1.0",
                "archivos_creados": "",
                "archivos_modificados": "",
                "errores": "",
            },
        ]
        with ruta.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_LOTES)
            escritor.writeheader()
            escritor.writerows(filas)

    def test_acumulado_ignora_costos_simulados(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-gasto-") as temporal:
            ruta = Path(temporal) / "lotes.csv"
            self.crear_registro(ruta)
            self.assertEqual(gasto_acumulado(ruta, "gemini"), 19.999)
            self.assertEqual(gasto_acumulado(ruta, "otro-perfil"), 0.0)

    def test_bloquea_lote_antes_de_superar_el_ochenta_por_ciento(self) -> None:
        tarifa = {
            "entrada_usd_por_millon_tokens": 3.0,
            "salida_usd_por_millon_tokens": 15.0,
        }
        with tempfile.TemporaryDirectory(prefix="matrix-gasto-") as temporal:
            ruta = Path(temporal) / "lotes.csv"
            self.crear_registro(ruta)
            with self.assertRaisesRegex(ValueError, "80%"):
                comprobar_tope_antes_de_llamada(
                    "gemini",
                    ruta,
                    25.0,
                    1000,
                    4000,
                    tarifa,
                )


if __name__ == "__main__":
    unittest.main()
