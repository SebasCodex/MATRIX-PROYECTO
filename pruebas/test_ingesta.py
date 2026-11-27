"""Pruebas de ingesta simulada con reportes sintéticos anonimizados."""

from __future__ import annotations

import csv
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pruebas.generar_datos_prueba import crear_exportacion


RAIZ = Path(__file__).resolve().parents[1]
REGEX_CITA = re.compile(r"\[(R-\d{6})\]")
REGEX_ENLACE = re.compile(r"\[\[([^\]]+)\]\]")


def ejecutar(*argumentos: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *argumentos],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


class PruebasIngesta(unittest.TestCase):
    def test_ingesta_de_cinco_fuentes_en_ambos_perfiles_simulados(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-ingesta-5-") as temporal:
            base = Path(temporal)
            exportacion = crear_exportacion(base / "fixture_sintetico.xlsx", 5)
            limpio = base / "limpio"
            fuentes = base / "fuentes"
            privados = base / "datos_privados"
            wikis = base / "wikis"
            registro = base / "metricas" / "lotes.csv"

            resultado = ejecutar(
                str(RAIZ / "scripts" / "limpieza.py"),
                str(exportacion),
                "--salida", str(limpio),
                "--max", "5",
                cwd=base,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("perdidos=0", resultado.stdout)

            resultado = ejecutar(
                str(RAIZ / "scripts" / "anonimizar.py"),
                "--limpio", str(limpio),
                "--salida", str(fuentes),
                "--datos-privados", str(privados),
                cwd=base,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)

            resultado = ejecutar(
                str(RAIZ / "scripts" / "ingesta.py"),
                "--fuentes", str(fuentes),
                "--datos-privados", str(privados),
                "--esquema", str(RAIZ / "esquema"),
                "--tarifas", str(RAIZ / "config" / "tarifas.json"),
                "--salida-raiz", str(wikis),
                "--registro-lotes", str(registro),
                "--max-reportes", "5",
                "--lote", "10",
                cwd=base,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("reportes=5, lotes=1", resultado.stdout)

            ids_fuente = {ruta.stem for ruta in fuentes.glob("R-*.md")}
            self.assertEqual(len(ids_fuente), 5)
            for nombre in ("wiki-claude", "wiki-deepseek"):
                wiki = wikis / nombre
                self.assertTrue((wiki / "index.md").is_file())
                self.assertTrue((wiki / "log.md").is_file())
                self.assertTrue((wiki / "SIMULADO.md").is_file())
                self.assertIn("origen: simulado", (wiki / "SIMULADO.md").read_text(
                    encoding="utf-8"
                ))
                self.assertIn("simulado", (wiki / "log.md").read_text(encoding="utf-8"))
                for pagina in wiki.glob("*.md"):
                    texto = pagina.read_text(encoding="utf-8")
                    for cita in REGEX_CITA.findall(texto):
                        self.assertIn(cita, ids_fuente, f"Cita inválida en {pagina.name}")
                    for enlace in REGEX_ENLACE.findall(texto):
                        self.assertTrue(
                            (wiki / f"{enlace}.md").is_file(),
                            f"Enlace roto en {pagina.name}: {enlace}",
                        )
                    if pagina.name not in {"index.md", "log.md", "SIMULADO.md"}:
                        self.assertIn("origen: simulado", texto)
                        self.assertTrue(REGEX_CITA.search(texto), pagina.name)

            with registro.open("r", encoding="utf-8", newline="") as archivo:
                filas = list(csv.DictReader(archivo))
            self.assertEqual(len(filas), 2)
            self.assertEqual({fila["perfil"] for fila in filas}, {
                "claude-sim", "deepseek-sim"
            })
            self.assertTrue(all(fila["modo"] == "simulado" for fila in filas))
            self.assertTrue(all(fila["tokens_entrada"] for fila in filas))
            self.assertTrue(all(fila["tokens_salida"] for fila in filas))
            self.assertTrue(all(fila["costo_usd"] for fila in filas))
            self.assertEqual(filas[0]["reportes"], filas[1]["reportes"])

            resultado_real = ejecutar(
                str(RAIZ / "scripts" / "ingesta.py"),
                "--fuentes", str(fuentes),
                "--datos-privados", str(privados),
                "--esquema", str(RAIZ / "esquema"),
                "--tarifas", str(RAIZ / "config" / "tarifas.json"),
                "--salida-raiz", str(base / "real"),
                "--registro-lotes", str(base / "real.csv"),
                "--modo", "real",
                cwd=base,
            )
            self.assertEqual(resultado_real.returncode, 1)
            self.assertIn("modo real está deshabilitado", resultado_real.stderr)
            self.assertFalse((base / "real.csv").exists())


if __name__ == "__main__":
    unittest.main()
