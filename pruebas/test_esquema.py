"""Pruebas del esquema de instrucciones para ambos perfiles."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
RUTAS_ESQUEMA = (
    "falla-",
    "modelo-",
    "maquina-eq-",
    "procedimiento-",
    "repuesto-",
    "pendiente-",
    "frecuencia-",
)


class PruebasEsquema(unittest.TestCase):
    def test_archivos_idénticos_y_con_todos_los_tipos(self) -> None:
        claude = (RAIZ / "esquema" / "CLAUDE.md").read_bytes()
        agents = (RAIZ / "esquema" / "AGENTS.md").read_bytes()
        self.assertEqual(claude, agents)
        texto = claude.decode("utf-8")
        for ruta in RUTAS_ESQUEMA:
            with self.subTest(tipo=ruta):
                self.assertIn(ruta, texto)
        for seccion in (
            "Causas por frecuencia",
            "Nombres con que aparece",
            "Contradicciones",
            "Preguntas abiertas",
            "Formato de `index.md`",
            "Formato de `log.md`",
        ):
            with self.subTest(seccion=seccion):
                self.assertIn(seccion, texto)

        resultado = subprocess.run(
            [sys.executable, str(RAIZ / "scripts" / "verificar_esquema.py")],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("son idénticos", resultado.stdout)

    def test_verificador_falla_si_los_archivos_difieren(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-esquema-") as temporal:
            destino = Path(temporal)
            shutil.copy2(RAIZ / "esquema" / "CLAUDE.md", destino / "CLAUDE.md")
            (destino / "AGENTS.md").write_text("contenido distinto\n", encoding="utf-8")
            resultado = subprocess.run(
                [
                    sys.executable,
                    str(RAIZ / "scripts" / "verificar_esquema.py"),
                    "--esquema",
                    str(destino),
                ],
                cwd=RAIZ,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("no son idénticos", resultado.stderr)


if __name__ == "__main__":
    unittest.main()
