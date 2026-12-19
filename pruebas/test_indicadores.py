"""Pruebas de indicadores calculados con scripts."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.indicadores import (
    horas_facturables,
    main,
    parsear_tiempo_sitio,
    percentil,
    tarifa,
)


class PruebasIndicadores(unittest.TestCase):
    def test_parsea_tiempo_en_sitio(self) -> None:
        self.assertEqual(parsear_tiempo_sitio("2 h 22 min [hora ambigua]"), 142)
        self.assertEqual(parsear_tiempo_sitio("0 h 05 min"), 5)
        self.assertIsNone(parsear_tiempo_sitio("no registrado"))

    def test_horas_por_hora_o_fraccion(self) -> None:
        self.assertEqual(horas_facturables(0), 1)
        self.assertEqual(horas_facturables(60), 1)
        self.assertEqual(horas_facturables(61), 2)
        self.assertEqual(horas_facturables(121), 3)

    def test_tarifa_con_igv(self) -> None:
        self.assertEqual(tarifa(121, 40, 0.18), 141.6)
        self.assertEqual(tarifa(60, 40, 0.18), 47.2)

    def test_percentil(self) -> None:
        self.assertEqual(percentil([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(percentil([1, 2, 3, 4], 0.75), 3.25)
        self.assertIsNone(percentil([], 0.75))

    def test_genera_reporte_con_tablas(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            fichas = raiz / "fichas"
            fuentes = raiz / "fuentes"
            privados = raiz / "datos_privados"
            fichas.mkdir()
            fuentes.mkdir()
            privados.mkdir()
            (fichas / "R-000001.md").write_text(
                "# Ficha\n"
                "- reporte_id: R-000001\n"
                "- motivo_id: MOT-34\n"
                "- causa_id: no registrado\n"
                "- resultado: Resuelto\n"
                "- tiempo_sitio: 2 h 01 min [hora ambigua]\n"
                "- repuestos_usados: no registrado\n"
                "- repuestos_recomendados: no registrado\n"
                "- pendiente: no registrado\n",
                encoding="utf-8",
            )
            (fuentes / "R-000001.md").write_text(
                "# Reporte\n"
                "- **Modelo**: DTF 2H\n"
                "- **Fecha**: 2026-12-07\n"
                "- **Hora de llegada**: 08:00 [sin AM/PM]\n"
                "- **Técnico**: TEC-01\n"
                "- **Cliente/empresa**: CLI-0001\n"
                "- **Motivo**: Mantenimiento\n",
                encoding="utf-8",
            )
            salida = raiz / "indicadores.md"
            json_salida = raiz / "indicadores.json"
            codigo = main([
                "--fichas", str(fichas),
                "--fuentes", str(fuentes),
                "--salida", str(salida),
                "--json-salida", str(json_salida),
                "--datos-privados", str(privados),
                "--salida-posventa", str(raiz / "posventa.csv"),
            ])

            self.assertEqual(codigo, 0)
            texto = salida.read_text(encoding="utf-8")
            self.assertIn("Tiempo en sitio por tipo y línea", texto)
            self.assertIn("USD 141.60", texto)
            self.assertIn("Facturación mensual estimada", texto)
            self.assertIn("TEC-01", texto)
            self.assertTrue(json_salida.is_file())


if __name__ == "__main__":
    unittest.main()
