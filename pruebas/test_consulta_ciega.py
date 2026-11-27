"""Pruebas del mock sintético, el cegamiento y la ausencia de evaluación inventada."""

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
    COLUMNAS_CLAVE,
    COLUMNAS_PRESENTACION,
    preparar,
)
from resumir_consulta_ciega import revisar_presentacion, escribir_informe

from pruebas.test_banco_preguntas import crear_banco_completo, crear_fuentes


def escribir_respuestas(
    ruta: Path,
    perfil: str,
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
    def preparar_fixture(self, base: Path) -> tuple[Path, Path, Path, Path]:
        fuentes = base / "fuentes"
        banco = base / "banco.csv"
        claude = base / "claude.csv"
        deepseek = base / "deepseek.csv"
        crear_fuentes(fuentes)
        crear_banco_completo(banco)
        escribir_respuestas(claude, "claude-sim")
        escribir_respuestas(deepseek, "deepseek-sim")
        return banco, claude, deepseek, fuentes

    def test_presentacion_sintetica_balanceada_y_sin_calificaciones(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-ciega-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes = self.preparar_fixture(base)
            salida = base / "resultados_privados" / "presentacion.csv"
            clave = base / "datos_privados" / "asignacion.csv"
            preparar(
                banco,
                claude,
                deepseek,
                fuentes,
                salida,
                clave,
                generador=random.Random(44),
            )
            presentacion = leer_csv(salida)
            asignacion = leer_csv(clave)
            self.assertEqual(len(presentacion), 30)
            self.assertEqual(len(asignacion), 30)
            self.assertEqual(list(presentacion[0]), COLUMNAS_PRESENTACION)
            self.assertEqual(list(asignacion[0]), COLUMNAS_CLAVE)
            self.assertNotIn("claude", salida.read_text(encoding="utf-8").lower())
            self.assertNotIn("deepseek", salida.read_text(encoding="utf-8").lower())
            self.assertTrue(all(fila["modo"] == "simulado" for fila in presentacion))
            self.assertTrue(all(
                not fila[campo].strip()
                for fila in presentacion
                for campo in (
                    "calificacion_A",
                    "calificacion_B",
                    "afirmaciones_inventadas_A",
                    "afirmaciones_inventadas_B",
                    "comentario",
                )
            ))
            self.assertEqual(
                sum(fila["perfil_A"] == "claude-sim" for fila in asignacion),
                15,
            )
            self.assertEqual(
                sum(fila["perfil_A"] == "deepseek-sim" for fila in asignacion),
                15,
            )
            preguntas, citas = revisar_presentacion(salida, fuentes)
            self.assertEqual(preguntas, 30)
            self.assertEqual(citas, 60)

            informe = base / "resultados_privados" / "estado.md"
            escribir_informe(informe, preguntas, citas)
            contenido = informe.read_text(encoding="utf-8").lower()
            self.assertIn("pendiente", contenido)
            self.assertIn("no se calcularon calificaciones", contenido)
            self.assertNotIn("claude-sim", contenido)
            self.assertNotIn("deepseek-sim", contenido)

    def test_cita_inexistente_impide_generar_la_presentacion(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-cita-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes = self.preparar_fixture(base)
            escribir_respuestas(deepseek, "deepseek-sim", citar="R-999999")
            salida = base / "resultados_privados" / "presentacion.csv"
            clave = base / "datos_privados" / "asignacion.csv"
            with self.assertRaisesRegex(ValueError, "inexistentes"):
                preparar(
                    banco,
                    claude,
                    deepseek,
                    fuentes,
                    salida,
                    clave,
                    generador=random.Random(4),
                )
            self.assertFalse(salida.exists())
            self.assertFalse(clave.exists())

    def test_respuesta_que_revela_perfil_impide_el_cegamiento(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-identidad-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes = self.preparar_fixture(base)
            escribir_respuestas(
                deepseek,
                "deepseek-sim",
                texto="Soy DeepSeek; respuesta",
            )
            with self.assertRaisesRegex(ValueError, "rompe el cegamiento"):
                preparar(
                    banco,
                    claude,
                    deepseek,
                    fuentes,
                    base / "resultados_privados" / "presentacion.csv",
                    base / "datos_privados" / "asignacion.csv",
                    generador=random.Random(9),
                )

    def test_hoja_con_evaluacion_no_se_resume_automaticamente(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-evaluacion-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes = self.preparar_fixture(base)
            salida = base / "resultados_privados" / "presentacion.csv"
            preparar(
                banco,
                claude,
                deepseek,
                fuentes,
                salida,
                base / "datos_privados" / "asignacion.csv",
                generador=random.Random(11),
            )
            filas = leer_csv(salida)
            filas[0]["calificacion_A"] = "Acierto"
            with salida.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_PRESENTACION)
                escritor.writeheader()
                escritor.writerows(filas)
            with self.assertRaisesRegex(ValueError, "no se calculan métricas"):
                revisar_presentacion(salida, fuentes)

    def test_presentacion_no_se_guarda_en_ruta_versionable(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-ruta-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes = self.preparar_fixture(base)
            with self.assertRaisesRegex(ValueError, "resultados_privados"):
                preparar(
                    banco,
                    claude,
                    deepseek,
                    fuentes,
                    base / "presentacion.csv",
                    base / "datos_privados" / "asignacion.csv",
                    generador=random.Random(10),
                )


if __name__ == "__main__":
    unittest.main()
