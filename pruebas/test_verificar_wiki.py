"""Pruebas del verificador estructural de wiki con fuentes ficticias."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import json
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


def ejecutar(
    wiki: Path,
    fuentes: Path,
    informe: Path,
    catalogo: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    argumentos = [
        sys.executable,
        str(RAIZ / "scripts" / "verificar_wiki.py"),
        "--wiki", str(wiki),
        "--fuentes", str(fuentes),
        "--informe", str(informe),
    ]
    if catalogo is not None:
        argumentos.extend(["--catalogo-motivos", str(catalogo)])
    return subprocess.run(
        argumentos,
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
            "- **Motivo**: Franja blanca en impresión [R-000001]\n"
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
                "# Índice\n"
                "- [[falla-mot-01-franjas-blancas]]\n"
                "- [[frecuencia-mot-01-franjas-blancas]]\n",
                encoding="utf-8",
            )
            (wiki / "falla-mot-01-franjas-blancas.md").write_text(
                "---\ntipo: falla\ncatalogo_id: MOT-01\norigen: simulado\n---\n"
                "# Franjas blancas\n"
                "Motivo observado [R-000001]\n",
                encoding="utf-8",
            )
            (wiki / "frecuencia-mot-01-franjas-blancas.md").write_text(
                "---\ntipo: frecuencia\ncatalogo_id: MOT-01\norigen: simulado\n---\n"
                "# Frecuencia: franjas blancas\n"
                "1 reporte [R-000001]\n",
                encoding="utf-8",
            )
            (wiki / "SIMULADO.md").write_text("origen: simulado\n", encoding="utf-8")
            resultado = ejecutar(wiki, fuentes, informe)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("Enlaces rotos: 0", resultado.stdout)
            self.assertIn("Colisiones de motivos: 0", resultado.stdout)
            self.assertIn("Mapeos de motivos inválidos: 0", resultado.stdout)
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
                "# Índice\n"
                "- [[falla-mot-01-franjas-blancas]]\n"
                "- [[frecuencia-mot-01-franjas-blancas]]\n",
                encoding="utf-8",
            )
            (wiki / "falla-mot-01-franjas-blancas.md").write_text(
                "---\ntipo: falla\ncatalogo_id: MOT-01\norigen: simulado\n---\n"
                "# Franjas blancas\n"
                "Cita válida: [R-000001]\n"
                "- [[pagina-sana]]\n",
                encoding="utf-8",
            )
            (wiki / "frecuencia-mot-01-franjas-blancas.md").write_text(
                "---\ntipo: frecuencia\ncatalogo_id: MOT-01\norigen: simulado\n---\n"
                "# Frecuencia: franjas blancas\n"
                "1 reporte [R-000001]\n",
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
            self.assertIn("Páginas canónicas de motivos faltantes: 0", resultado.stdout)
            self.assertIn("Mapeos de motivos inválidos: 0", resultado.stdout)

    def test_detecta_colision_de_dos_motivos_en_una_pagina(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-wiki-colision-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            fuentes.mkdir()
            for reporte, motivo in (
                ("R-000001", "problema alpha"),
                ("R-000002", "problema beta"),
            ):
                (fuentes / f"{reporte}.md").write_text(
                    f"# Reporte sintético\n- **Motivo**: {motivo}\n",
                    encoding="utf-8",
                )
            catalogo = base / "motivos.json"
            catalogo.write_text(json.dumps({
                "version": "1",
                "estado": "fixture",
                "umbral_similitud": 0.9,
                "motivos": [
                    {
                        "id": "MOT-01",
                        "nombre": "motivo uno",
                        "definicion": "fixture",
                        "variantes": ["problema alpha"],
                    },
                    {
                        "id": "MOT 01",
                        "nombre": "motivo uno",
                        "definicion": "fixture",
                        "variantes": ["problema beta"],
                    },
                    {
                        "id": "MOT-99",
                        "nombre": "otro",
                        "definicion": "fixture",
                        "variantes": [],
                    },
                ],
                "reglas_declarativas": [],
            }, ensure_ascii=False), encoding="utf-8")
            wiki = base / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_text("# Índice\n", encoding="utf-8")
            informe = base / "revision.md"

            resultado = ejecutar(wiki, fuentes, informe, catalogo)

            self.assertEqual(resultado.returncode, 1)
            self.assertIn("Colisiones de motivos: 2", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
