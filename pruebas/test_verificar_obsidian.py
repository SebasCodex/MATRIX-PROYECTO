"""Pruebas sintéticas de enlaces para bóvedas Obsidian."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from verificar_obsidian import verificar_wiki


class PruebasVerificadorObsidian(unittest.TestCase):
    def test_boveda_sana_tiene_cero_enlaces_rotos(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-obsidian-ok-") as temporal:
            wiki = Path(temporal) / "wiki-claude"
            wiki.mkdir()
            (wiki / "index.md").write_text("# Índice\n- [[falla-a]]\n", encoding="utf-8")
            (wiki / "falla-a.md").write_text("# Falla\n", encoding="utf-8")
            self.assertEqual(verificar_wiki(wiki), [])

    def test_boveda_detecta_enlace_inexistente(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-obsidian-error-") as temporal:
            wiki = Path(temporal) / "wiki-deepseek"
            wiki.mkdir()
            (wiki / "index.md").write_text(
                "# Índice\n- [[pagina-inexistente]]\n",
                encoding="utf-8",
            )
            problemas = verificar_wiki(wiki)
            self.assertEqual(len(problemas), 1)
            self.assertIn("[[pagina-inexistente]]", problemas[0])


if __name__ == "__main__":
    unittest.main()
