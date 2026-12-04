"""Pruebas de limpieza, formato real, casos límite e informe de calidad."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from generar_datos_prueba import crear_exportacion


RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import comun  # noqa: E402
import informe_calidad  # noqa: E402
import limpieza  # noqa: E402


FIXTURE_REAL = RAIZ / "pruebas" / "datos_sinteticos" / "formato_real"


class PruebasLimpieza(unittest.TestCase):
    def test_limpia_cien_reportes_sin_perder_campos(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-t01-") as temporal:
            base = Path(temporal)
            entrada = crear_exportacion(base / "exportacion_sintetica.xlsx")
            salida = base / "limpio"
            resultado = subprocess.run(
                [
                    sys.executable, str(SCRIPTS / "limpieza.py"),
                    str(entrada), "--salida", str(salida), "--max", "100",
                ],
                cwd=base,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            reportes = sorted(salida.glob("R-*.md"))
            self.assertEqual(len(reportes), 100)
            self.assertIn("perdidos=0", resultado.stdout)
            self.assertIn("Tokens (", resultado.stdout)
            self.assertIn("| TOTAL |", resultado.stdout)

            primero = (salida / "R-000001.md").read_text(encoding="utf-8")
            self.assertIn("2026-01-02", primero)
            self.assertNotIn("AVISO LEGAL SINTÉTICO", primero)
            self.assertNotIn("PIE DE PÁGINA SINTÉTICO", primero)
            self.assertNotIn("☐", primero)

            sin_serie = (salida / "R-000003.md").read_text(encoding="utf-8")
            self.assertNotIn("SERIE-SINT-0003", sin_serie)
            self.assertIn("Bomba MX-200", sin_serie)

            empresa_direccion = (salida / "R-000002.md").read_text(encoding="utf-8")
            self.assertIn("Av. Ficticia 123, Lima", empresa_direccion)

    def test_null_variantes_y_solo_espacios_son_vacios_reales(self) -> None:
        for candidato in (
            None, "", "   ", "\t\n  ", "-", "--", "N/A", "na",
            "null", "NULL", " Null ", '"null"', "'null'",
            "None", "none", "NaN", "nan", "nil", "☐", "□",
        ):
            self.assertTrue(comun.es_vacio(candidato), f"Debió ser vacío: {candidato!r}")
            self.assertIsNone(comun.limpiar_valor(candidato))

        for texto_null in ("null", "NULL", " null ", '"null"', "'null'", "None", "NaN"):
            self.assertTrue(comun.es_texto_null(texto_null), texto_null)
        self.assertFalse(comun.es_texto_null("   "))
        self.assertFalse(comun.es_texto_null("-"))
        self.assertEqual(comun.limpiar_valor("  Cabezal I3200  "), "Cabezal I3200")

    def test_horas_24h_doce_am_pm_y_ambiguedad_explicita(self) -> None:
        casos_exactos = [
            ("12:00 a.m.", ("00:00", None)),
            ("12:30 AM", ("00:30", None)),
            ("12:00 p.m.", ("12:00", None)),
            ("12:45 PM", ("12:45", None)),
            ("9:15 a.m.", ("09:15", None)),
            ("2:10 p.m.", ("14:10", None)),
            ("4:11 p. m.", ("16:11", None)),
            ("13:15", ("13:15", None)),
            ("00:20", ("00:20", None)),
            ("23:55", ("23:55", None)),
        ]
        for entrada, esperado in casos_exactos:
            self.assertEqual(comun.normalizar_hora(entrada), esperado, entrada)

        casos_ambiguos = [
            ("09:30", ("09:30", "hora_sin_am_pm")),
            ("2:30", ("02:30", "hora_sin_am_pm")),
            ("4:45", ("04:45", "hora_sin_am_pm")),
            ("12:00", ("12:00", "hora_sin_am_pm")),
            ("05:20", ("05:20", "hora_sin_am_pm")),
        ]
        for entrada, esperado in casos_ambiguos:
            self.assertEqual(comun.normalizar_hora(entrada), esperado, entrada)

        self.assertEqual(comun.normalizar_hora("25:99"), ("25:99", "hora_invalida"))
        self.assertEqual(comun.normalizar_hora("por la tarde"), ("por la tarde", "hora_invalida"))

    def test_fechas_imposibles_se_marcan_sin_corregir_ni_inventar(self) -> None:
        for entrada, esperado in [
            ("2012-04-15", ("2012-04-15", "fecha_imposible")),
            ("18/07/2016", ("2016-07-18", "fecha_imposible")),
            ("2018-11-03", ("2018-11-03", "fecha_imposible")),
            ("2028-02-20", ("2028-02-20", "fecha_imposible")),
            ("2025-02-30", ("2025-02-30", "fecha_imposible")),
        ]:
            self.assertEqual(comun.normalizar_fecha(entrada), esperado, entrada)

        self.assertEqual(comun.normalizar_fecha("05/03/2026"), ("2026-03-05", None))
        self.assertEqual(comun.normalizar_fecha("2026-05-22"), ("2026-05-22", None))
        self.assertEqual(comun.normalizar_fecha("null"), (None, None))

    def test_fixture_formato_real_json_jsonl_y_csv_son_equivalentes(self) -> None:
        resumenes: dict[str, dict[str, object]] = {}
        for ext in ("json", "jsonl", "csv"):
            entrada = FIXTURE_REAL / f"sintetico_reportes.{ext}"
            self.assertTrue(entrada.is_file(), f"Falta fixture {entrada}")
            with tempfile.TemporaryDirectory(prefix=f"matrix-real-{ext}-") as temporal:
                salida = Path(temporal) / "limpio"
                resultado = subprocess.run(
                    [
                        sys.executable, str(SCRIPTS / "limpieza.py"),
                        str(entrada), "--salida", str(salida),
                    ],
                    cwd=temporal,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn("Reportes procesados: 16", resultado.stdout)
                self.assertIn("perdidos=0", resultado.stdout)
                archivos = sorted(p.name for p in salida.glob("*.md"))
                self.assertEqual(len(archivos), 16)

                # Casos límite verificados sobre el Markdown generado
                r1 = (salida / "R-200001.md").read_text(encoding="utf-8")
                self.assertIn("- **Hora de llegada**: 09:15", r1)
                self.assertIn("- **Hora de salida**: 11:45", r1)
                self.assertNotIn("Repuestos recomendados", r1)
                self.assertNotIn("Pendiente", r1)
                self.assertNotIn("Observaciones", r1)
                self.assertNotIn("Marcas de calidad", r1)

                r2 = (salida / "R-200002.md").read_text(encoding="utf-8")
                self.assertIn("- **Fecha**: 2026-03-05", r2)
                self.assertIn("- **Hora de llegada**: 14:10", r2)
                self.assertIn("- **Hora de salida**: 16:11", r2)

                r4 = (salida / "R-200004.md").read_text(encoding="utf-8")
                self.assertIn("- **Hora de llegada**: 02:30 [sin AM/PM]", r4)
                self.assertIn("- **Hora de salida**: 04:45 [sin AM/PM]", r4)
                self.assertIn("- **voltaje_medido**: 220V estable", r4)
                self.assertNotIn("- **Repuestos**:", r4)

                r5 = (salida / "R-200005.md").read_text(encoding="utf-8")
                self.assertIn("- **Fecha**: 2012-04-15 [fecha imposible]", r5)
                self.assertIn("fecha_imposible", r5)

                r7 = (salida / "R-200007.md").read_text(encoding="utf-8")
                self.assertIn("- **Fecha**: 2018-11-03 [fecha imposible]", r7)
                self.assertIn("- **Hora de llegada**: 00:00", r7)
                self.assertIn("- **Hora de salida**: 12:45", r7)

                r8 = (salida / "R-200008.md").read_text(encoding="utf-8")
                self.assertIn("- **Fecha**: 2028-02-20 [fecha imposible]", r8)

                r9 = (salida / "R-200009.md").read_text(encoding="utf-8")
                self.assertNotIn("- **Fecha**:", r9)
                self.assertIn("sin_fecha", r9)

                r10 = (salida / "R-200010.md").read_text(encoding="utf-8")
                self.assertNotIn("- **Talonario**:", r10)
                self.assertIn("sin_talonario", r10)

                r11 = (salida / "R-escaneo_sin_talonario_01.md").read_text(encoding="utf-8")
                self.assertNotIn("- **Talonario**:", r11)
                self.assertNotIn("- **Número de reporte**:", r11)
                self.assertIn("sin_talonario", r11)

                r12 = (salida / "R-200012.md").read_text(encoding="utf-8")
                self.assertIn("- **Motivo**: Cabezal tapado en canal magenta", r12)
                self.assertIn("- **Motivo**: Banding en pruebas de inyectores", r12)
                self.assertIn("campo_repetido", r12)

                r13 = (salida / "R-200013.md").read_text(encoding="utf-8")
                self.assertEqual(r13.count("- **Equipo (modelo)**: Ploter DTF 2H"), 1)
                self.assertIn("campo_repetido", r13)

                r15 = (salida / "R-200015.md").read_text(encoding="utf-8")
                self.assertIn("- **Fecha**: 2025-02-30 [fecha imposible]", r15)

                r16 = (salida / "R-200016.md").read_text(encoding="utf-8")
                self.assertNotIn("AVISO LEGAL", r16)
                self.assertIn("- **Hora de llegada**: 13:15", r16)
                self.assertIn("- **Hora de salida**: 16:45", r16)

            resumen = informe_calidad.generar_informe(entrada)
            resumen.pop("origen")
            resumenes[ext] = resumen

        self.assertEqual(resumenes["json"], resumenes["jsonl"])
        self.assertEqual(resumenes["json"], resumenes["csv"])

    def test_csv_plano_con_columna_repetida_conserva_ambos_valores(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-csv-dup-") as temporal:
            base = Path(temporal)
            entrada = base / "repetido.csv"
            entrada.write_text(
                "Número de reporte,Talonario,Fecha,Motivo,Motivo,Observaciones\n"
                "R-300001,001-003001,2026-06-01,Falla cabezal,Error encoder,   \n",
                encoding="utf-8",
            )
            salida = base / "limpio"
            with contextlib.redirect_stdout(io.StringIO()):
                codigo = limpieza.procesar(entrada, salida, None)
            self.assertEqual(codigo, 0)
            contenido = (salida / "R-300001.md").read_text(encoding="utf-8")
            self.assertIn("- **Motivo**: Falla cabezal", contenido)
            self.assertIn("- **Motivo**: Error encoder", contenido)
            self.assertNotIn("Observaciones", contenido)
            self.assertIn("campo_repetido", contenido)

    def test_verificacion_no_perdida_detecta_campo_faltante_y_falla(self) -> None:
        entrada = [
            ("Número de reporte", "R-400001"),
            ("Motivo", "Cabezal tapado"),
            ("Motivo", "Banding en cyan"),
            ("Procedimiento", "Se realizó purga completa"),
        ]
        salida_completa = [
            ("Número de reporte", "R-400001"),
            ("Motivo", "Cabezal tapado"),
            ("Motivo", "Banding en cyan"),
            ("Procedimiento", "Se realizó purga completa"),
            ("Marcas de calidad", "campo_repetido"),
        ]
        self.assertEqual(limpieza.verificar_no_perdida(entrada, salida_completa), [])

        salida_incompleta = [
            ("Número de reporte", "R-400001"),
            ("Motivo", "Cabezal tapado"),
            ("Procedimiento", "Se realizó purga completa"),
        ]
        faltantes = limpieza.verificar_no_perdida(entrada, salida_incompleta)
        self.assertEqual(faltantes, [("Motivo", "Banding en cyan")])

        with tempfile.TemporaryDirectory(prefix="matrix-perdida-") as temporal:
            base = Path(temporal)
            archivo = base / "uno.json"
            archivo.write_text(
                json.dumps([
                    {
                        "campos": {
                            "numero_reporte": "R-400099",
                            "talonario": "001-004099",
                            "fecha": "2026-06-10",
                            "motivo": "Cabezal seco",
                            "procedimiento": "Limpieza profunda",
                        }
                    }
                ]),
                encoding="utf-8",
            )
            salida = base / "limpio"
            errores = io.StringIO()
            with (
                mock.patch.object(
                    limpieza,
                    "leer_markdown",
                    return_value=[("Número de reporte", "R-400099"), ("Fecha", "2026-06-10")],
                ),
                contextlib.redirect_stderr(errores),
            ):
                codigo = limpieza.procesar(archivo, salida, None)
            self.assertEqual(codigo, 1)
            self.assertIn("R-400099", errores.getvalue())

    def test_informe_calidad_conteos_ids_y_sin_datos_personales(self) -> None:
        entrada = FIXTURE_REAL / "sintetico_reportes.json"
        with tempfile.TemporaryDirectory(prefix="matrix-calidad-") as temporal:
            base = Path(temporal)
            md_salida = base / "calidad.md"
            json_salida = base / "calidad.json"
            resultado = subprocess.run(
                [
                    sys.executable, str(SCRIPTS / "informe_calidad.py"),
                    str(entrada),
                    "--salida", str(md_salida),
                    "--json-salida", str(json_salida),
                ],
                cwd=base,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            resumen = json.loads(json_salida.read_text(encoding="utf-8"))
            self.assertEqual(resumen["total_reportes"], 16)
            self.assertEqual(
                resumen["problemas"]["fecha_imposible"]["ids"],
                ["R-200005", "R-200006", "R-200007", "R-200008", "R-200015"],
            )
            self.assertEqual(resumen["problemas"]["sin_fecha"]["ids"], ["R-200009"])
            self.assertEqual(
                resumen["problemas"]["sin_talonario"]["ids"],
                ["R-200010", "escaneo_sin_talonario_01"],
            )
            self.assertEqual(
                resumen["problemas"]["hora_sin_am_pm"]["ids"],
                ["R-200003", "R-200004", "R-200014"],
            )
            self.assertEqual(
                resumen["problemas"]["campo_repetido"]["ids"],
                ["R-200012", "R-200013"],
            )
            self.assertEqual(
                resumen["problemas"]["campo_no_mapeado"]["ids"],
                ["R-200004"],
            )

            informe_md = md_salida.read_text(encoding="utf-8")
            for dato_sensible in (
                "Estampados Sintéticos Norte",
                "Adriana Sintética",
                "Carlos Técnico Ficticio",
                "contacto01@example.invalid",
                "+51 900 000 0201",
                "Av. Industrial Ficticia",
            ):
                self.assertNotIn(dato_sensible, informe_md)


if __name__ == "__main__":
    unittest.main()
