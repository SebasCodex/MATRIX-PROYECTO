"""Pruebas del banco vacío y del conteo de frecuencias en fuentes sintéticas."""

from __future__ import annotations

import csv
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from banco_preguntas import COLUMNAS_BANCO, cargar_banco, campos_pendientes
from verificar_frecuencias import main as main_verificar_frecuencias
from verificar_frecuencias import verificar_banco


def crear_fuentes(directorio: Path) -> None:
    directorio.mkdir(parents=True)
    for numero, motivo in ((1, "Falla ficticia A"), (2, "Falla ficticia B")):
        (directorio / f"R-{numero:06d}.md").write_text(
            "# Reporte sintético\n"
            "- **origen**: sintetico\n"
            f"- **Número de reporte**: R-{numero:06d}\n"
            "- **Equipo (modelo)**: Bomba sintética MX-200\n"
            f"- **Motivo**: {motivo}\n"
            "- **Repuestos**: Filtro sintético F-01\n",
            encoding="utf-8",
        )


def crear_banco_completo(destino: Path, conteo: int = 2) -> None:
    categorias = (
        ["diagnostico"] * 12
        + ["frecuencia"] * 5
        + ["historia_maquina"] * 5
        + ["pendientes"] * 4
        + ["repuestos"] * 4
    )
    with destino.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=COLUMNAS_BANCO + ["origen"],
        )
        escritor.writeheader()
        for numero, categoria in enumerate(categorias, start=1):
            fila = {
                "id": f"Q{numero:02d}",
                "categoria": categoria,
                "pregunta": f"Pregunta sintética Q{numero:02d}",
                "respuesta_esperada": f"Respuesta sintética [R-000001]",
                "reportes_respaldo": (
                    "R-000001;R-000002" if categoria == "frecuencia" else "R-000001"
                ),
                "campo_frecuencia": "modelo" if categoria == "frecuencia" else "",
                "valor_frecuencia": (
                    "Bomba sintética MX-200" if categoria == "frecuencia" else ""
                ),
                "conteo_esperado": str(conteo) if categoria == "frecuencia" else "",
                "origen": "sintetico",
            }
            escritor.writerow(fila)


class PruebasBancoPreguntas(unittest.TestCase):
    def test_plantilla_tiene_cuotas_y_campos_vacios(self) -> None:
        filas = cargar_banco(RAIZ / "pruebas" / "banco_preguntas.csv")
        self.assertEqual(len(filas), 30)
        self.assertEqual(
            [fila["categoria"] for fila in filas].count("diagnostico"),
            12,
        )
        self.assertEqual(
            [fila["categoria"] for fila in filas].count("frecuencia"),
            5,
        )
        self.assertEqual(
            [fila["categoria"] for fila in filas].count("historia_maquina"),
            5,
        )
        self.assertEqual(
            [fila["categoria"] for fila in filas].count("pendientes"),
            4,
        )
        self.assertEqual(
            [fila["categoria"] for fila in filas].count("repuestos"),
            4,
        )
        self.assertEqual(len(campos_pendientes(filas)), 105)

    def test_frecuencias_se_cuentan_y_se_respaldan_con_fuentes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-frecuencias-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            banco = base / "banco.csv"
            crear_fuentes(fuentes)
            crear_banco_completo(banco)
            pendientes, errores = verificar_banco(banco, fuentes)
            self.assertEqual(pendientes, [])
            self.assertEqual(errores, [])

            crear_banco_completo(banco, conteo=3)
            _, errores = verificar_banco(banco, fuentes)
            self.assertEqual(len(errores), 5)
            self.assertTrue(all("conteo declarado 3, conteo en fuentes 2" in error
                                for error in errores))

    def test_banco_incompleto_no_se_marca_como_validado(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-frecuencias-vacio-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            crear_fuentes(fuentes)
            pendientes, errores = verificar_banco(
                RAIZ / "pruebas" / "banco_preguntas.csv",
                fuentes,
            )
            self.assertEqual(errores, [])
            self.assertEqual(len(pendientes), 105)
            with contextlib.redirect_stdout(io.StringIO()):
                codigo = main_verificar_frecuencias([
                    "--banco", str(RAIZ / "pruebas" / "banco_preguntas.csv"),
                    "--fuentes", str(fuentes),
                ])
            self.assertEqual(codigo, 2)


if __name__ == "__main__":
    unittest.main()
