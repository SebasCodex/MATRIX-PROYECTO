
"""Pruebas de evaluación individual, cegamiento y respuestas sintéticas."""

from __future__ import annotations

import csv
import random
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from preparar_consulta_ciega import (
    COLUMNAS_PRESENTACION,
    preparar,
)

from resumir_consulta_ciega import (
    revisar_presentacion,
    escribir_informe,
)

from pruebas.test_banco_preguntas import (
    crear_banco_completo,
    crear_fuentes,
)


def escribir_respuestas(
    ruta: Path,
    perfil: str = "gemini-sim",
    citar: str = "R-000001",
    texto: str = "Respuesta de prueba",
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)

    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["id", "respuesta", "modo", "perfil"])

        for numero in range(1, 31):
            escritor.writerow([
                f"Q{numero:02d}",
                f"{texto} {numero} [{citar}]",
                "simulado",
                perfil,
            ])


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open("r", encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


class PruebasConsultaCiega(unittest.TestCase):

    def preparar_fixture(self, base: Path):
        fuentes = base / "fuentes"
        banco = base / "banco.csv"
        respuestas = base / "gemini.csv"

        crear_fuentes(fuentes)
        crear_banco_completo(banco)
        escribir_respuestas(respuestas)

        return banco, respuestas, fuentes

    def test_presentacion_individual_sin_calificaciones(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="matrix-consulta-gemini-"
        ) as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)

            salida = (
                base / "resultados_privados" / "evaluacion.csv"
            )

            cantidad, citas = preparar(
                banco,
                respuestas,
                fuentes,
                salida,
                generador=random.Random(44),
            )

            presentacion = leer_csv(salida)

            self.assertEqual(cantidad, 30)
            self.assertEqual(len(presentacion), 30)
            self.assertEqual(citas, 30)
            self.assertEqual(
                list(presentacion[0]),
                COLUMNAS_PRESENTACION,
            )

            self.assertTrue(all(
                fila["modo"] == "simulado"
                for fila in presentacion
            ))

            self.assertTrue(all(
                not fila["calificacion"].strip()
                and not fila["afirmaciones_inventadas"].strip()
                and not fila["comentario"].strip()
                for fila in presentacion
            ))

            contenido = salida.read_text(
                encoding="utf-8"
            ).lower()

            self.assertNotIn("claude", contenido)
            self.assertNotIn("deepseek", contenido)

    def test_cita_inexistente_impide_generar_presentacion(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="matrix-consulta-cita-"
        ) as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)

            escribir_respuestas(
                respuestas,
                citar="R-999999",
            )

            salida = (
                base / "resultados_privados" / "evaluacion.csv"
            )

            with self.assertRaisesRegex(ValueError, "inexistentes"):
                preparar(
                    banco,
                    respuestas,
                    fuentes,
                    salida,
                    generador=random.Random(4),
                )

            self.assertFalse(salida.exists())

    def test_respuesta_que_revela_proveedor_impide_cegamiento(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="matrix-consulta-identidad-"
        ) as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)

            escribir_respuestas(
                respuestas,
                texto="Soy Gemini; respuesta",
            )

            salida = (
                base / "resultados_privados" / "evaluacion.csv"
            )

            with self.assertRaisesRegex(
                ValueError,
                "rompe el cegamiento",
            ):
                preparar(
                    banco,
                    respuestas,
                    fuentes,
                    salida,
                    generador=random.Random(9),
                )

            self.assertFalse(salida.exists())

    def test_perfil_incorrecto_impide_generar_presentacion(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="matrix-consulta-perfil-"
        ) as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)

            escribir_respuestas(
                respuestas,
                perfil="claude-sim",
            )

            salida = (
                base / "resultados_privados" / "evaluacion.csv"
            )

            with self.assertRaisesRegex(ValueError, "gemini-sim"):
                preparar(
                    banco,
                    respuestas,
                    fuentes,
                    salida,
                )

            self.assertFalse(salida.exists())

    def test_presentacion_no_se_guarda_fuera_de_ruta_privada(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="matrix-consulta-ruta-"
        ) as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)

            salida = base / "presentacion.csv"

            with self.assertRaisesRegex(
                ValueError,
                "resultados_privados",
            ):
                preparar(
                    banco,
                    respuestas,
                    fuentes,
                    salida,
                    generador=random.Random(10),
                )

            self.assertFalse(salida.exists())

    def test_no_permite_sobrescribir_presentacion(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="matrix-consulta-sobrescritura-"
        ) as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)

            salida = (
                base / "resultados_privados" / "evaluacion.csv"
            )

            salida.parent.mkdir(parents=True)
            salida.write_text("archivo anterior", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                preparar(
                    banco,
                    respuestas,
                    fuentes,
                    salida,
                )

            self.assertEqual(
                salida.read_text(encoding="utf-8"),
                "archivo anterior",
            )

    def test_resumen_verifica_presentacion_gemini(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)
            salida = base / "resultados_privados" / "evaluacion.csv"

            preparar(banco, respuestas, fuentes, salida)

            preguntas, citas = revisar_presentacion(salida, fuentes)

            self.assertEqual(preguntas, 30)
            self.assertEqual(citas, 30)

    def test_resumen_rechaza_calificaciones_no_vacias(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            base = Path(temporal)
            banco, respuestas, fuentes = self.preparar_fixture(base)
            salida = base / "resultados_privados" / "evaluacion.csv"

            preparar(banco, respuestas, fuentes, salida)

            filas = leer_csv(salida)
            filas[0]["calificacion"] = "Acierto"

            with salida.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(
                    archivo,
                    fieldnames=COLUMNAS_PRESENTACION,
                )
                escritor.writeheader()
                escritor.writerows(filas)

            with self.assertRaisesRegex(
                ValueError,
                "evaluación debe permanecer vacía",
            ):
                revisar_presentacion(salida, fuentes)

    def test_informe_indica_que_respuestas_son_sinteticas(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            informe = Path(temporal) / "estado.md"

            escribir_informe(informe, 30, 30)

            contenido = informe.read_text(encoding="utf-8").lower()

            self.assertIn("sintéticas", contenido)
            self.assertIn("no fueron generadas", contenido)
            self.assertIn("evaluación humana: pendiente", contenido)
            self.assertIn("no se calcularon calificaciones", contenido)


if __name__ == "__main__":
    unittest.main()
