"""Pruebas sintéticas del flujo humano real sin llamar proveedores."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from banco_preguntas import COLUMNAS_BANCO
from preparar_consulta_ciega_real import preparar
from resumir_consulta_ciega_real import resumir


def crear_banco(ruta: Path) -> None:
    categorias = ["diagnostico"] * 12 + ["frecuencia"] * 5 + ["historia_maquina"] * 5 + ["pendientes"] * 4 + ["repuestos"] * 4
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_BANCO + ["origen"])
        escritor.writeheader()
        for numero, categoria in enumerate(categorias, start=1):
            escritor.writerow({
                "id": f"Q{numero:02d}",
                "categoria": categoria,
                "pregunta": f"Pregunta técnica {numero}",
                "respuesta_esperada": "Respuesta técnica [R-000001]",
                "reportes_respaldo": "R-000001",
                "campo_frecuencia": "modelo" if categoria == "frecuencia" else "",
                "valor_frecuencia": "Bomba sintética" if categoria == "frecuencia" else "",
                "conteo_esperado": "1" if categoria == "frecuencia" else "",
                "origen": "tecnico",
            })


def crear_respuestas(ruta: Path, perfil: str) -> None:
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["id", "respuesta", "modo", "perfil"])
        for numero in range(1, 31):
            escritor.writerow([f"Q{numero:02d}", "Respuesta humana simulada [R-000001]", "real", perfil])


class PruebasConsultaCiegaReal(unittest.TestCase):
    def test_presentacion_clave_y_resumen_humano(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-t08-real-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            fuentes.mkdir()
            (fuentes / "R-000001.md").write_text(
                "# Sintética\n- **Número de reporte**: R-000001\n",
                encoding="utf-8",
            )
            banco = base / "banco.csv"
            crear_banco(banco)
            claude = base / "claude.csv"
            deepseek = base / "deepseek.csv"
            crear_respuestas(claude, "claude")
            crear_respuestas(deepseek, "deepseek")
            salida = base / "resultados_privados" / "presentacion.csv"
            clave = base / "datos_privados" / "clave.csv"
            preparar(banco, claude, deepseek, fuentes, salida, clave)
            with salida.open("r", encoding="utf-8", newline="") as archivo:
                filas = list(csv.DictReader(archivo))
            self.assertEqual(len(filas), 30)
            self.assertTrue(all(fila["modo"] == "real" for fila in filas))
            self.assertTrue(all(not fila["calificacion_A"] for fila in filas))
            for fila in filas:
                fila["calificacion_A"] = "Acierto"
                fila["calificacion_B"] = "Sirve"
                fila["afirmaciones_inventadas_A"] = "0"
                fila["afirmaciones_inventadas_B"] = "0"
                fila["citas_correctas_A"] = "1"
                fila["citas_correctas_B"] = "1"
                fila["citas_incorrectas_A"] = "0"
                fila["citas_incorrectas_B"] = "0"
            with salida.open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=filas[0].keys())
                escritor.writeheader()
                escritor.writerows(filas)
            filas_resultado = resumir(salida, clave, fuentes)
            self.assertEqual({fila["perfil"] for fila in filas_resultado}, {"claude", "deepseek"})
            self.assertEqual(
                sum(fila["Acierto"] + fila["Sirve"] + fila["No sirve"] for fila in filas_resultado),
                60,
            )

    def test_resumen_sin_calificar_rechaza_revelacion(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-t08-real-vacio-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            fuentes.mkdir()
            (fuentes / "R-000001.md").write_text("# Sintética\n", encoding="utf-8")
            banco = base / "banco.csv"
            crear_banco(banco)
            claude = base / "claude.csv"
            deepseek = base / "deepseek.csv"
            crear_respuestas(claude, "claude")
            crear_respuestas(deepseek, "deepseek")
            salida = base / "resultados_privados" / "presentacion.csv"
            clave = base / "datos_privados" / "clave.csv"
            preparar(banco, claude, deepseek, fuentes, salida, clave)
            with self.assertRaisesRegex(ValueError, "calificacion"):
                resumir(salida, clave, fuentes)


if __name__ == "__main__":
    unittest.main()
