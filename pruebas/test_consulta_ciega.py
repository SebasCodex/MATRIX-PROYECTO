"""Pruebas de aleatorización, protección de la clave y resumen de calificación."""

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
from resumir_consulta_ciega import resumir, escribir_informe

from pruebas.test_banco_preguntas import crear_banco_completo, crear_fuentes


def escribir_respuestas(ruta: Path, citar: str = "R-000001") -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["id", "respuesta"])
        for numero in range(1, 31):
            escritor.writerow([
                f"Q{numero:02d}",
                f"Respuesta de prueba {numero} [{citar}]",
            ])


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open("r", encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


class PruebasConsultaCiega(unittest.TestCase):
    def preparar_fixture(self, base: Path) -> tuple[Path, Path, Path, Path, Path]:
        fuentes = base / "fuentes"
        banco = base / "banco.csv"
        claude = base / "claude.csv"
        deepseek = base / "deepseek.csv"
        crear_fuentes(fuentes)
        crear_banco_completo(banco)
        escribir_respuestas(claude)
        escribir_respuestas(deepseek)
        return banco, claude, deepseek, fuentes, base

    def test_presentacion_ciega_balanceada_y_revelada_tras_calificar(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-ciega-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes, _ = self.preparar_fixture(base)
            salida = base / "resultados_privados" / "presentacion.csv"
            privados = base / "datos_privados"
            clave = privados / "asignacion.csv"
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
            self.assertNotIn("respuesta_esperada", presentacion[0])
            self.assertEqual(
                sum(fila["modelo_A"] == "claude" for fila in asignacion),
                15,
            )
            self.assertEqual(
                sum(fila["modelo_A"] == "deepseek" for fila in asignacion),
                15,
            )
            with self.assertRaisesRegex(ValueError, "calificacion_A"):
                resumir(salida, clave, fuentes)

            for indice, fila in enumerate(presentacion):
                fila["calificacion_A"] = "Acierto" if indice % 2 == 0 else "Sirve"
                fila["calificacion_B"] = "No sirve" if indice % 2 == 0 else "Sirve"
                fila["afirmaciones_inventadas_A"] = "0"
                fila["afirmaciones_inventadas_B"] = "1" if indice == 0 else "0"
            with salida.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_PRESENTACION)
                escritor.writeheader()
                escritor.writerows(presentacion)

            filas, _ = resumir(salida, clave, fuentes)
            self.assertEqual({fila["modelo"] for fila in filas}, {"claude", "deepseek"})
            self.assertTrue(all(
                sum(int(fila[campo]) for campo in ("Acierto", "Sirve", "No sirve")) == 30
                for fila in filas
            ))
            self.assertEqual(
                sum(int(fila["afirmaciones_inventadas"]) for fila in filas),
                1,
            )
            informe = base / "resultados_privados" / "resumen.md"
            escribir_informe(informe, filas)
            self.assertIn("calificaciones humanas", informe.read_text(encoding="utf-8"))

    def test_cita_inexistente_impide_generar_la_presentacion(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-cita-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes, _ = self.preparar_fixture(base)
            escribir_respuestas(deepseek, citar="R-999999")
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

    def test_respuesta_que_revela_proveedor_impide_el_cegamiento(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-identidad-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes, _ = self.preparar_fixture(base)
            escribir_respuestas(claude)
            with deepseek.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.writer(archivo)
                escritor.writerow(["id", "respuesta"])
                for numero in range(1, 31):
                    respuesta = "Soy DeepSeek; respuesta [R-000001]"
                    escritor.writerow([f"Q{numero:02d}", respuesta])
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

    def test_presentacion_no_se_guarda_en_ruta_versionable(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-consulta-ruta-") as temporal:
            base = Path(temporal)
            banco, claude, deepseek, fuentes, _ = self.preparar_fixture(base)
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
