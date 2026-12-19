
"""Pruebas sintéticas de la evaluación humana real de Gemini."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTA_SCRIPTS = RAIZ / "scripts"

if str(RUTA_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(RUTA_SCRIPTS))


from banco_preguntas import COLUMNAS_BANCO
from preparar_consulta_ciega_real import (
    preparar,
    COLUMNAS_PRESENTACION_REAL,
)
from resumir_consulta_ciega_real import resumir


def crear_banco(ruta: Path) -> None:
    categorias = (
        ["diagnostico"] * 12
        + ["frecuencia"] * 5
        + ["historia_maquina"] * 5
        + ["pendientes"] * 4
        + ["repuestos"] * 4
    )

    with ruta.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=COLUMNAS_BANCO + ["origen"],
        )

        escritor.writeheader()

        for numero, categoria in enumerate(
            categorias,
            start=1,
        ):
            escritor.writerow({
                "id": f"Q{numero:02d}",
                "categoria": categoria,
                "pregunta": f"Pregunta técnica {numero}",
                "respuesta_esperada": "Respuesta técnica [R-000001]",
                "reportes_respaldo": "R-000001",
                "campo_frecuencia": (
                    "modelo" if categoria == "frecuencia" else ""
                ),
                "valor_frecuencia": (
                    "Bomba sintética"
                    if categoria == "frecuencia"
                    else ""
                ),
                "conteo_esperado": (
                    "1" if categoria == "frecuencia" else ""
                ),
                "origen": "tecnico",
            })


def crear_respuestas(ruta: Path) -> None:
    with ruta.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as archivo:
        escritor = csv.writer(archivo)

        escritor.writerow([
            "id",
            "respuesta",
            "modo",
            "perfil",
        ])

        for numero in range(1, 31):
            escritor.writerow([
                f"Q{numero:02d}",
                "Respuesta de Gemini [R-000001]",
                "real",
                "gemini",
            ])


class PruebasConsultaCiegaReal(unittest.TestCase):

    def preparar_entorno(self, base: Path):
        fuentes = base / "fuentes"
        fuentes.mkdir()

        (fuentes / "R-000001.md").write_text(
            "# Reporte técnico\n"
            "- **Número de reporte**: R-000001\n",
            encoding="utf-8",
        )

        banco = base / "banco.csv"
        crear_banco(banco)

        gemini = base / "gemini.csv"
        crear_respuestas(gemini)

        salida = (
            base / "resultados_privados" / "presentacion.csv"
        )

        preparar(
            banco,
            gemini,
            fuentes,
            salida,
        )

        return fuentes, salida

    def guardar_presentacion(self, salida: Path, filas) -> None:
        with salida.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as archivo:
            escritor = csv.DictWriter(
                archivo,
                fieldnames=COLUMNAS_PRESENTACION_REAL,
            )
            escritor.writeheader()
            escritor.writerows(filas)

    def test_presentacion_y_resumen_humano(self):
        with tempfile.TemporaryDirectory(
            prefix="matrix-gemini-real-"
        ) as temporal:
            base = Path(temporal)

            fuentes, salida = self.preparar_entorno(base)

            with salida.open(
                "r",
                encoding="utf-8",
                newline="",
            ) as archivo:
                lector = csv.DictReader(archivo)
                filas = list(lector)

                self.assertEqual(
                    lector.fieldnames,
                    COLUMNAS_PRESENTACION_REAL,
                )

            self.assertEqual(len(filas), 30)

            self.assertEqual(
                {fila["modo"] for fila in filas},
                {"real"},
            )

            self.assertEqual(
                {fila["id"] for fila in filas},
                {f"Q{numero:02d}" for numero in range(1, 31)},
            )

            for fila in filas:
                fila["calificacion"] = "Acierto"
                fila["afirmaciones_inventadas"] = "0"
                fila["citas_correctas"] = "1"
                fila["citas_incorrectas"] = "0"

            self.guardar_presentacion(salida, filas)

            resultado = resumir(salida, fuentes)

            self.assertEqual(len(resultado), 1)
            self.assertEqual(resultado[0]["perfil"], "gemini")
            self.assertEqual(resultado[0]["Acierto"], 30)
            self.assertEqual(resultado[0]["Sirve"], 0)
            self.assertEqual(resultado[0]["No sirve"], 0)
            self.assertEqual(resultado[0]["correctas"], 30)
            self.assertEqual(resultado[0]["incorrectas"], 0)

    def test_resumen_sin_calificar_rechaza_presentacion(self):
        with tempfile.TemporaryDirectory(
            prefix="matrix-gemini-real-vacio-"
        ) as temporal:
            base = Path(temporal)

            fuentes, salida = self.preparar_entorno(base)

            with self.assertRaisesRegex(
                ValueError,
                "calificacion",
            ):
                resumir(salida, fuentes)

    def test_rechaza_cita_inexistente(self):
        with tempfile.TemporaryDirectory(
            prefix="matrix-gemini-cita-"
        ) as temporal:
            base = Path(temporal)

            fuentes, salida = self.preparar_entorno(base)

            with salida.open(
                "r",
                encoding="utf-8",
                newline="",
            ) as archivo:
                filas = list(csv.DictReader(archivo))

            filas[0]["respuesta"] = (
                "Respuesta de Gemini [R-999999]"
            )
            filas[0]["calificacion"] = "Acierto"
            filas[0]["afirmaciones_inventadas"] = "0"

            # La cita inexistente debe detectarse:
            # hay 0 citas correctas y 1 cita incorrecta.
            # Se declara un conteo incorrecto intencionalmente.
            filas[0]["citas_correctas"] = "0"
            filas[0]["citas_incorrectas"] = "0"

            self.guardar_presentacion(salida, filas)

            with self.assertRaisesRegex(
                ValueError,
                "conteo humano de citas",
            ):
                resumir(salida, fuentes)

    def test_no_sobrescribe_presentacion_existente(self):
        with tempfile.TemporaryDirectory(
            prefix="matrix-gemini-protegido-"
        ) as temporal:
            base = Path(temporal)

            fuentes = base / "fuentes"
            fuentes.mkdir()

            (fuentes / "R-000001.md").write_text(
                "# Reporte técnico\n",
                encoding="utf-8",
            )

            banco = base / "banco.csv"
            crear_banco(banco)

            gemini = base / "gemini.csv"
            crear_respuestas(gemini)

            salida = (
                base / "resultados_privados" / "presentacion.csv"
            )
            salida.parent.mkdir(parents=True)
            salida.write_text(
                "archivo protegido",
                encoding="utf-8",
            )

            with self.assertRaises(FileExistsError):
                preparar(
                    banco,
                    gemini,
                    fuentes,
                    salida,
                )

            self.assertEqual(
                salida.read_text(encoding="utf-8"),
                "archivo protegido",
            )


if __name__ == "__main__":
    unittest.main()
