"""Pruebas del validador humano de T07."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from banco_preguntas import COLUMNAS_BANCO
from validar_banco_tecnico import validar_banco


class PruebasBancoTecnico(unittest.TestCase):
    def crear_fuentes(self, base: Path) -> Path:
        fuentes = base / "fuentes"
        fuentes.mkdir()
        (fuentes / "R-000001.md").write_text(
            "# Reporte sintético\n"
            "- **Número de reporte**: R-000001\n"
            "- **Motivo**: Falla sintética\n"
            "- **Modelo**: Bomba sintética\n"
            "- **Repuestos**: Filtro sintético\n",
            encoding="utf-8",
        )
        (fuentes / "R-000002.md").write_text(
            "# Reporte sintético\n"
            "- **Número de reporte**: R-000002\n"
            "- **Motivo**: Falla sintética\n"
            "- **Modelo**: Bomba sintética\n"
            "- **Repuestos**: Filtro sintético\n",
            encoding="utf-8",
        )
        return fuentes

    def escribir_banco(self, ruta: Path) -> None:
        categorias = (
            ["diagnostico"] * 12
            + ["frecuencia"] * 5
            + ["historia_maquina"] * 5
            + ["pendientes"] * 4
            + ["repuestos"] * 4
        )
        with ruta.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(
                archivo,
                fieldnames=COLUMNAS_BANCO + ["origen"],
            )
            escritor.writeheader()
            for numero, categoria in enumerate(categorias, start=1):
                respaldo = "R-000001;R-000002" if categoria == "frecuencia" else "R-000001"
                escritor.writerow({
                    "id": f"Q{numero:02d}",
                    "categoria": categoria,
                    "pregunta": f"Pregunta técnica {numero}",
                    "respuesta_esperada": f"Respuesta técnica [R-000001]",
                    "reportes_respaldo": respaldo,
                    "campo_frecuencia": "modelo" if categoria == "frecuencia" else "",
                    "valor_frecuencia": "Bomba sintética" if categoria == "frecuencia" else "",
                    "conteo_esperado": "2" if categoria == "frecuencia" else "",
                    "origen": "tecnico",
                })

    def test_banco_completo_es_valido(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-banco-tecnico-ok-") as temporal:
            base = Path(temporal)
            fuentes = self.crear_fuentes(base)
            banco = base / "banco.csv"
            self.escribir_banco(banco)
            self.assertEqual(validar_banco(banco, fuentes), [])

    def test_vacio_e_inexistente_son_rechazados(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-banco-tecnico-error-") as temporal:
            base = Path(temporal)
            fuentes = self.crear_fuentes(base)
            banco = base / "banco.csv"
            self.escribir_banco(banco)
            with banco.open("r", encoding="utf-8", newline="") as archivo:
                filas = list(csv.DictReader(archivo))
            filas[0]["pregunta"] = ""
            filas[0]["reportes_respaldo"] = "R-999999"
            with banco.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=COLUMNAS_BANCO + ["origen"],
                )
                escritor.writeheader()
                escritor.writerows(filas)
            errores = validar_banco(banco, fuentes)
            self.assertTrue(any("falta pregunta" in error for error in errores))
            self.assertTrue(any("R-999999" in error for error in errores))


if __name__ == "__main__":
    unittest.main()
