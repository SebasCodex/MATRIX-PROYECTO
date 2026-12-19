"""Pruebas del esquema de instrucciones de MATRIX."""

from __future__ import annotations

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
    def test_agents_tiene_todos_los_tipos_y_secciones(self) -> None:
        ruta_agents = RAIZ / "esquema" / "AGENTS.md"

        self.assertTrue(ruta_agents.is_file())
        texto = ruta_agents.read_text(encoding="utf-8")

        self.assertTrue(texto.strip())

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
        self.assertIn("AGENTS.md presente", resultado.stdout)

    def test_verificador_falla_si_agents_no_existe(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-esquema-") as temporal:
            destino = Path(temporal)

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
        self.assertIn("AGENTS.md", resultado.stderr)


if __name__ == "__main__":
    unittest.main()
