
"""Pruebas de generación de fichas técnicas MATRIX."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.fichas import (
    NO_REGISTRADO,
    construir_ficha,
    clasificar_resultado,
    leer_origen_yaml,
    leer_reporte,
    renderizar_ficha,
    guardar_si_cambia,
)


class PruebasFichas(unittest.TestCase):

    def crear_reporte(self, carpeta: Path) -> Path:
        ruta = carpeta / "R-900001.md"
        contenido = """---
origen: sintetico
tipo: fixture
---
# Reporte sintético
- **Número de reporte**: R-900001
- **Motivo**: Pérdida de presión
- **Causa**: Filtro obstruido
- **Procedimiento**: Se cambió el filtro y se midió el caudal.
- **Conclusión**: La presión volvió al rango de prueba.
- **Repuestos**: Filtro sintético FS-01
"""
        ruta.write_text(contenido, encoding="utf-8")
        return ruta

    def test_lee_origen_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = self.crear_reporte(Path(temporal))
            self.assertEqual(leer_origen_yaml(ruta), "sintetico")

    def test_lee_campos_del_reporte(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = self.crear_reporte(Path(temporal))
            campos = leer_reporte(ruta)

            self.assertEqual(campos["motivo"], "Pérdida de presión")
            self.assertEqual(campos["causa"], "Filtro obstruido")
            self.assertEqual(campos["origen"], "sintetico")

    def test_clasifica_resultado_explicito(self) -> None:
        self.assertEqual(
            clasificar_resultado(
                "La presión volvió al rango de prueba."
            ),
            "Resuelto",
        )

        self.assertEqual(
            clasificar_resultado(
                "No se observó fuga en la prueba final."
            ),
            "Resuelto",
        )

    def test_no_inventa_resultado_ambiguo(self) -> None:
        self.assertEqual(
            clasificar_resultado(
                "El motor inició durante la prueba."
            ),
            "No registrado",
        )

    def test_resultado_vacio_es_no_registrado(self) -> None:
        self.assertEqual(
            clasificar_resultado(NO_REGISTRADO),
            "No registrado",
        )

    def test_construye_ficha_con_evidencias(self) -> None:
        campos = {
            "origen": "sintetico",
            "motivo": "Pérdida de presión",
            "causa": "Filtro obstruido",
            "procedimiento": "Se cambió el filtro.",
            "conclusion": "La presión volvió al rango de prueba.",
            "repuestos": "Filtro sintético FS-01",
        }

        ficha = construir_ficha(campos, "R-900001")

        self.assertEqual(ficha["origen"], "sintetico")
        self.assertEqual(ficha["resultado"], "Resuelto")
        self.assertEqual(
            ficha["evidencias"]["acciones"],
            "Se cambió el filtro. [R-900001]",
        )
        self.assertEqual(
            ficha["evidencias"]["resultado"],
            "La presión volvió al rango de prueba. [R-900001]",
        )

    def test_campos_vacios_quedan_no_registrados(self) -> None:
        ficha = construir_ficha({}, "R-900001")

        self.assertEqual(ficha["acciones"], NO_REGISTRADO)
        self.assertEqual(ficha["resultado"], "No registrado")
        self.assertEqual(ficha["repuestos_usados"], NO_REGISTRADO)
        self.assertTrue(ficha["calidad"]["sin_causa"])
        self.assertTrue(ficha["calidad"]["sin_resultado"])
        self.assertTrue(ficha["calidad"]["procedimiento_vago"])

    def test_asigna_motivo_y_causa_desde_catalogos(self) -> None:
        campos = {
            "motivo": "Franjas blancas en la impresión",
            "causa": "Damper gastado",
            "procedimiento": "Se cambió el damper.",
            "conclusion": "Quedó operativa sin fallas.",
        }

        ficha = construir_ficha(campos, "R-900001")

        self.assertEqual(ficha["motivo_id"], "MOT-01")
        self.assertEqual(ficha["causa_id"], "CAU-02")
        self.assertFalse(ficha["calidad"]["sin_causa"])

    def test_motivo_desconocido_va_a_otro(self) -> None:
        ficha = construir_ficha({"motivo": "Mantenimiento"}, "R-900001")
        self.assertEqual(ficha["motivo_id"], "otro")

    def test_clasifica_parcial_y_no_resuelto(self) -> None:
        self.assertEqual(
            clasificar_resultado(
                "Quedó operativa con una limitación."
            ),
            "Parcial",
        )
        self.assertEqual(
            clasificar_resultado("Se tiene que volver a revisar."),
            "No resuelto",
        )

    def test_calcula_tiempo_en_sitio(self) -> None:
        ficha = construir_ficha(
            {
                "hora_llegada": "08:00 [sin AM/PM]",
                "hora_salida": "10:22 [sin AM/PM]",
            },
            "R-900001",
        )

        self.assertEqual(
            ficha["tiempo_sitio"],
            "2 h 22 min [hora ambigua]",
        )
        self.assertIn("llegada 08:00", ficha["evidencias"]["tiempo_sitio"])

    def test_sin_resultado_es_coherente(self) -> None:
        sin_dato = construir_ficha({}, "R-900001")
        con_dato = construir_ficha(
            {"conclusion": "Se tiene que volver a revisar."},
            "R-900001",
        )

        self.assertTrue(sin_dato["calidad"]["sin_resultado"])
        self.assertFalse(con_dato["calidad"]["sin_resultado"])
        self.assertEqual(con_dato["resultado"], "No resuelto")

    def test_renderiza_markdown_con_tildes_y_citas(self) -> None:
        campos = {
            "origen": "sintetico",
            "motivo": "Pérdida de presión",
            "causa": "Filtro obstruido",
            "procedimiento": "Se cambió el filtro.",
            "conclusion": "La presión volvió al rango de prueba.",
            "repuestos": "Filtro sintético FS-01",
        }

        ficha = construir_ficha(campos, "R-900001")
        contenido = renderizar_ficha(ficha)

        self.assertIn("Ficha técnica R-900001", contenido)
        self.assertIn("Pérdida de presión [R-900001]", contenido)
        self.assertIn("Filtro sintético FS-01 [R-900001]", contenido)
        self.assertIn("origen: sintetico", contenido)

    def test_guardar_si_cambia_es_idempotente(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "ficha.md"

            guardar_si_cambia(ruta, "Primera versión\n")
            primera_modificacion = ruta.stat().st_mtime_ns

            guardar_si_cambia(ruta, "Primera versión\n")
            segunda_modificacion = ruta.stat().st_mtime_ns

            self.assertEqual(
                primera_modificacion,
                segunda_modificacion,
            )

            guardar_si_cambia(ruta, "Segunda versión\n")
            self.assertEqual(
                ruta.read_text(encoding="utf-8"),
                "Segunda versión\n",
            )


if __name__ == "__main__":
    unittest.main()