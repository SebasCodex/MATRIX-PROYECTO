"""Pruebas de fichas generadas con modelo en modo mock."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.fichas_modelo import (
    extraer_json,
    main,
    validar_ficha,
)


def ficha_valida() -> dict:
    evidencias = {
        "motivo_id": "Mantenimiento [R-000001]",
        "causa_id": "no registrado",
        "acciones": "Se limpió el cabezal [R-000001]",
        "resultado": "Quedó operativa [R-000001]",
        "repuestos_usados": "no registrado",
        "repuestos_recomendados": "no registrado",
        "pendiente": "no registrado",
        "tiempo_sitio": "no registrado",
    }
    return {
        "reporte_id": "R-000001",
        "motivo_id": "MOT-34",
        "causa_id": "no registrado",
        "acciones": "Se limpió el cabezal",
        "resultado": "Resuelto",
        "repuestos_usados": "no registrado",
        "repuestos_recomendados": "no registrado",
        "pendiente": "no registrado",
        "tiempo_sitio": "no registrado",
        "evidencias": evidencias,
    }


class PruebasFichasModelo(unittest.TestCase):
    def test_extrae_json_con_cerca(self) -> None:
        datos = extraer_json('```json\n{"a": 1}\n```')
        self.assertEqual(datos, {"a": 1})

    def test_valida_ficha_con_citas(self) -> None:
        ficha = validar_ficha(
            ficha_valida(),
            motivos={"MOT-34"},
            causas={"CAU-08"},
        )
        self.assertEqual(ficha["motivo_id"], "MOT-34")
        self.assertFalse(ficha["calidad"]["sin_resultado"])

    def test_rechaza_dato_sin_cita(self) -> None:
        datos = ficha_valida()
        datos["acciones"] = "Se limpió el cabezal"
        datos["evidencias"]["acciones"] = "sin cita"
        with self.assertRaisesRegex(ValueError, "cita"):
            validar_ficha(datos, motivos={"MOT-34"}, causas={"CAU-08"})

    def test_modo_mock_genera_ficha(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            fuentes = raiz / "fuentes"
            salida = raiz / "fichas"
            fuentes.mkdir()
            (fuentes / "R-000001.md").write_text(
                "# Reporte\n"
                "- **Número de reporte**: 000001\n"
                "- **Motivo**: Mantenimiento\n"
                "- **Procedimiento**: Se limpió el cabezal.\n"
                "- **Conclusión**: Quedó operativa.\n"
                "- **Hora de llegada**: 08:00\n"
                "- **Hora de salida**: 10:00\n"
                "- **Modelo**: DTF 2H\n",
                encoding="utf-8",
            )
            codigo = main([
                "--fuentes", str(fuentes),
                "--salida", str(salida),
                "--modo", "mock",
                "--metricas", str(raiz / "metricas.csv"),
            ])
            self.assertEqual(codigo, 0)
            texto = (salida / "R-000001.md").read_text(encoding="utf-8")
            self.assertIn("motivo_id: MOT-34", texto)
            self.assertIn("reporte_id: R-000001", texto)


if __name__ == "__main__":
    unittest.main()
