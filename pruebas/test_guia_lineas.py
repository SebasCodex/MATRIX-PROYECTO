"""Pruebas de la guía de diagnóstico por línea."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.guia_lineas import linea_de_modelo, main


class PruebasGuiaLineas(unittest.TestCase):
    def crear_ficha(self, carpeta: Path, reporte: str, motivo: str, resultado: str, acciones: str) -> None:
        (carpeta / f"{reporte}.md").write_text(
            "# Ficha\n"
            f"- reporte_id: {reporte}\n"
            f"- motivo_id: {motivo}\n"
            "- causa_id: no registrado\n"
            f"- acciones: {acciones}\n"
            f"- resultado: {resultado}\n"
            "- repuestos_usados: Damper\n",
            encoding="utf-8",
        )

    def crear_fuente(self, carpeta: Path, reporte: str, modelo: str, conclusion: str) -> None:
        (carpeta / f"{reporte}.md").write_text(
            "# Reporte\n"
            f"- **Modelo**: {modelo}\n"
            f"- **Conclusión**: {conclusion}\n",
            encoding="utf-8",
        )

    def test_detecta_lineas(self) -> None:
        self.assertEqual(linea_de_modelo("Ploter DTF 2H"), "DTF")
        self.assertEqual(linea_de_modelo("Sublimadora 4H"), "Sublimación")
        self.assertEqual(linea_de_modelo("Impresora UV"), "UV")
        self.assertEqual(linea_de_modelo("Ecosolvente 1.6m"), "Ecosolvente")
        self.assertEqual(linea_de_modelo("Laser de corte"), "Láser")
        self.assertIsNone(linea_de_modelo(""))

    def test_genera_guia_con_citas_y_conteos(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            fichas = raiz / "fichas"
            fuentes = raiz / "fuentes"
            fichas.mkdir()
            fuentes.mkdir()
            self.crear_ficha(fichas, "R-000001", "MOT-34", "Resuelto", "Se cambió el damper.")
            self.crear_ficha(fichas, "R-000002", "MOT-35", "No resuelto", "Se reinstaló el software.")
            self.crear_fuente(fuentes, "R-000001", "DTF 2H", "Quedó operativa.")
            self.crear_fuente(fuentes, "R-000002", "DTF 4H", "Sigue la falla.")
            salida = raiz / "guia.md"

            codigo = main([
                "--fichas", str(fichas),
                "--fuentes", str(fuentes),
                "--salida", str(salida),
            ])

            self.assertEqual(codigo, 0)
            texto = salida.read_text(encoding="utf-8")
            self.assertIn("## DTF", texto)
            self.assertIn("Casos en la línea: **2**", texto)
            self.assertIn("mantenimiento", texto)
            self.assertIn("[R-000001]", texto)
            self.assertIn("instalación", texto)
            self.assertIn("[R-000002]", texto)
            self.assertIn("## Ecosolvente", texto)
            self.assertIn("Sin síntomas registrados.", texto)


if __name__ == "__main__":
    unittest.main()
