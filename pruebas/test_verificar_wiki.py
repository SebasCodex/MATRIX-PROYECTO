"""Pruebas del verificador estructural de wiki con fuentes ficticias."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


def ejecutar(wiki: Path, fuentes: Path, informe: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(RAIZ / "scripts" / "verificar_wiki.py"),
            "--wiki", str(wiki),
            "--fuentes", str(fuentes),
            "--informe", str(informe),
        ],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )


class PruebasVerificadorWiki(unittest.TestCase):
    def crear_fuente(self, directorio: Path) -> None:
        directorio.mkdir(parents=True)
        (directorio / "R-000001.md").write_text(
            "# Reporte sintético\n"
            "- **Número de reporte**: R-000001\n"
            "- **Motivo**: Falla sintética [R-000001]\n"
            "- **Causa**: no registrado\n"
            "- **Procedimiento**: prueba sintética\n"
            "- **Conclusión**: resuelto en fixture\n",
            encoding="utf-8",
        )

    def test_wiki_valida_y_cobertura_de_causa(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-wiki-ok-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            wiki = base / "wiki-claude"
            informe = base / "revision.md"
            self.crear_fuente(fuentes)
            wiki.mkdir()
            (wiki / "index.md").write_text(
                "# Índice\n- [[falla-sintetica]]\n",
                encoding="utf-8",
            )
            (wiki / "falla-sintetica.md").write_text(
                "---\ntipo: falla\norigen: simulado\n---\n"
                "# Falla sintética [R-000001]\n",
                encoding="utf-8",
            )
            (wiki / "SIMULADO.md").write_text("origen: simulado\n", encoding="utf-8")
            resultado = ejecutar(wiki, fuentes, informe)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("Enlaces rotos: 0", resultado.stdout)
            self.assertIn("Reportes sin causa explícita: 1", resultado.stdout)
            self.assertIn("Reportes sin solución registrada: 0", resultado.stdout)
            self.assertTrue(informe.is_file())

    def test_detecta_enlace_cita_y_pagina_huerfana(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-wiki-error-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            wiki = base / "wiki-deepseek"
            informe = base / "revision.md"
            self.crear_fuente(fuentes)
            wiki.mkdir()
            (wiki / "index.md").write_text(
                "# Índice\n- [[pagina-a]]\n",
                encoding="utf-8",
            )
            (wiki / "pagina-a.md").write_text(
                "# Página [R-999999]\n- [[no-existe]]\n",
                encoding="utf-8",
            )
            (wiki / "huérfana.md").write_text(
                "# Sin respaldo\n",
                encoding="utf-8",
            )
            resultado = ejecutar(wiki, fuentes, informe)
            self.assertEqual(resultado.returncode, 1)
            self.assertIn("Enlaces rotos: 1", resultado.stdout)
            self.assertIn("Páginas sin citas: 1", resultado.stdout)
            self.assertIn("Citas a reportes inexistentes: 1", resultado.stdout)
            self.assertIn("Páginas huérfanas: 1", resultado.stdout)
            self.assertTrue(informe.is_file())

    def test_sana_sin_problemas_y_regeneracion_usa_ids_reales_del_fixture(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-wiki-sana-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            wiki = base / "wiki-claude"
            informe = base / "revision.md"
            self.crear_fuente(fuentes)
            wiki.mkdir()
            (wiki / "index.md").write_text(
                "# Índice\n- [[falla-sintetica]]\n",
                encoding="utf-8",
            )
            (wiki / "falla-sintetica.md").write_text(
                "---\ntipo: falla\norigen: simulado\n---\n"
                "# Falla sintética\n"
                "Cita válida: [R-000001]\n"
                "- [[pagina-sana]]\n",
                encoding="utf-8",
            )
            (wiki / "pagina-sana.md").write_text(
                "---\ntipo: procedimiento\norigen: simulado\n---\n"
                "# Página sana [R-000001]\n",
                encoding="utf-8",
            )
            (wiki / "SIMULADO.md").write_text("origen: simulado\n", encoding="utf-8")
            resultado = ejecutar(wiki, fuentes, informe)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("Enlaces rotos: 0", resultado.stdout)
            self.assertIn("Páginas sin citas: 0", resultado.stdout)
            self.assertIn("Citas a reportes inexistentes: 0", resultado.stdout)
            self.assertIn("Páginas huérfanas: 0", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
