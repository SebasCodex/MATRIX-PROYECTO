"""Pruebas reproducibles del generador de guías desde las dos wikis."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
LINEAS = ("DTF", "Sublimación", "UV", "Ecosolvente", "Láser")
sys.path.insert(0, str(RAIZ / "scripts"))

from guia_lineas import validar_redaccion_con_evidencia


def crear_wikis(
    wiki_claude: Path,
    wiki_deepseek: Path,
    fuentes: Path,
    reportes_por_linea: int,
) -> None:
    for directorio in (wiki_claude, wiki_deepseek, fuentes):
        directorio.mkdir(parents=True)

    numero = 1
    for linea in LINEAS:
        for indice in range(reportes_por_linea):
            if reportes_por_linea >= 8:
                if indice < 3:
                    numero_sintoma = 1
                elif indice < 5:
                    numero_sintoma = 2
                else:
                    numero_sintoma = indice - 2
            else:
                numero_sintoma = indice + 1
            identificador = f"R-{numero:06d}"
            sintoma = f"Síntoma {linea} {numero_sintoma}"
            procedimiento = (
                "Ajustar presión" if indice == reportes_por_linea - 1
                else "Limpieza de cabezal"
            )
            resultado = (
                "No funcionó" if indice == reportes_por_linea - 1
                else "Resuelto"
            )
            texto = (
                "---\n"
                "tipo: falla\n"
                "origen: real\n"
                "---\n"
                f"# {sintoma}\n\n"
                "## Evidencia\n"
                f"- Motivo observado: «{sintoma}» [{identificador}]\n"
                f"- Línea: {linea} [{identificador}]\n"
                f"- Causa: Causa de prueba {numero_sintoma} [{identificador}]\n"
                f"- Procedimiento: {procedimiento} [{identificador}]\n"
                f"- Resultado: {resultado} [{identificador}]\n"
                f"- Repuestos: Pieza de prueba [{identificador}]\n"
            )
            for wiki in (wiki_claude, wiki_deepseek):
                (wiki / f"falla-{identificador}.md").write_text(
                    texto, encoding="utf-8"
                )
            (fuentes / f"{identificador}.md").write_text(
                f"# Fuente {identificador}\n", encoding="utf-8"
            )
            numero += 1


def ejecutar(
    wiki_claude: Path,
    wiki_deepseek: Path,
    fuentes: Path,
    salida: Path,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(RAIZ / "scripts" / "guia_lineas.py"),
            "--wiki-claude", str(wiki_claude),
            "--wiki-deepseek", str(wiki_deepseek),
            "--fuentes", str(fuentes),
            "--salida", str(salida),
        ],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )


class PruebasGuiaLineas(unittest.TestCase):
    def test_redaccion_sin_conteo_o_cita_se_rechaza(self) -> None:
        errores = validar_redaccion_con_evidencia(
            "- La limpieza resolvió el problema.\n",
            {"R-000001"},
        )

        self.assertEqual(len(errores), 2)
        self.assertTrue(any("cantidad" in error for error in errores))
        self.assertTrue(any("cita" in error for error in errores))

    def test_redaccion_con_cita_de_fuente_no_permitida_se_rechaza(self) -> None:
        errores = validar_redaccion_con_evidencia(
            "- Ajuste aplicado — casos: 1 [R-999999]\n",
            {"R-000001"},
        )

        self.assertTrue(any("fuera de las fuentes" in error for error in errores))

    def test_conteos_frecuencia_deduplicacion_y_archivos_son_deterministas(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-guias-") as temporal:
            base = Path(temporal)
            claude = base / "wiki-claude"
            deepseek = base / "wiki-deepseek"
            fuentes = base / "fuentes"
            crear_wikis(claude, deepseek, fuentes, 8)

            primera = ejecutar(claude, deepseek, fuentes, base / "salida-a")
            segunda = ejecutar(claude, deepseek, fuentes, base / "salida-b")

            self.assertEqual(primera.returncode, 0, primera.stderr)
            self.assertEqual(segunda.returncode, 0, segunda.stderr)
            self.assertIn("DTF: síntomas=5", primera.stdout)
            self.assertIn("Sublimación: síntomas=5", primera.stdout)
            self.assertIn("Láser: síntomas=5", primera.stdout)
            archivos_a = sorted((base / "salida-a").glob("*.md"))
            archivos_b = sorted((base / "salida-b").glob("*.md"))
            self.assertEqual([ruta.name for ruta in archivos_a], [
                ruta.name for ruta in archivos_b
            ])
            for ruta_a, ruta_b in zip(archivos_a, archivos_b, strict=True):
                texto = ruta_a.read_text(encoding="utf-8")
                self.assertEqual(texto, ruta_b.read_text(encoding="utf-8"))
                if ruta_a.name == "guia-dtf.md":
                    self.assertIn("Casos incluidos: 8 ", texto)
                    self.assertIn("frecuencia: frecuente; casos: 3", texto)
                    self.assertIn("frecuencia: ocasional; casos: 2", texto)
                    self.assertIn("frecuencia: raro; casos: 1", texto)
                    self.assertIn("Limpieza de cabezal — frecuencia: frecuente", texto)
                if ruta_a.name == "guia-laser.md":
                    self.assertIn("Ajustar presión — frecuencia: raro; casos: 1", texto)
                    self.assertIn("pendiente_validacion_tecnica", texto)

    def test_cita_de_wiki_sin_fuente_se_rechaza(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-guias-cita-") as temporal:
            base = Path(temporal)
            claude = base / "wiki-claude"
            deepseek = base / "wiki-deepseek"
            fuentes = base / "fuentes"
            crear_wikis(claude, deepseek, fuentes, 1)
            (fuentes / "R-000001.md").unlink()

            resultado = ejecutar(claude, deepseek, fuentes, base / "salida")

            self.assertEqual(resultado.returncode, 1)
            self.assertIn("Citas de las wikis sin ficha fuente", resultado.stderr)

    def test_discrepancia_entre_wikis_se_rechaza(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-guias-conflicto-") as temporal:
            base = Path(temporal)
            claude = base / "wiki-claude"
            deepseek = base / "wiki-deepseek"
            fuentes = base / "fuentes"
            crear_wikis(claude, deepseek, fuentes, 1)
            pagina = deepseek / "falla-R-000001.md"
            contenido = pagina.read_text(encoding="utf-8").replace(
                "- Línea: DTF ", "- Línea: UV "
            )
            pagina.write_text(contenido, encoding="utf-8")

            resultado = ejecutar(claude, deepseek, fuentes, base / "salida")

            self.assertEqual(resultado.returncode, 1)
            self.assertIn("wikis Claude y DeepSeek discrepan", resultado.stderr)

    def test_wiki_simulada_se_rechaza_para_generacion_real(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-guias-sim-") as temporal:
            base = Path(temporal)
            claude = base / "wiki-claude"
            deepseek = base / "wiki-deepseek"
            fuentes = base / "fuentes"
            crear_wikis(claude, deepseek, fuentes, 1)
            (claude / "SIMULADO.md").write_text("simulado\n", encoding="utf-8")

            resultado = ejecutar(claude, deepseek, fuentes, base / "salida")

            self.assertEqual(resultado.returncode, 1)
            self.assertIn("está marcada como simulada", resultado.stderr)

    def test_falla_con_menos_de_cinco_sintomas_por_linea(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-guias-insuf-") as temporal:
            base = Path(temporal)
            claude = base / "wiki-claude"
            deepseek = base / "wiki-deepseek"
            fuentes = base / "fuentes"
            crear_wikis(claude, deepseek, fuentes, 1)

            resultado = ejecutar(claude, deepseek, fuentes, base / "salida")

            self.assertEqual(resultado.returncode, 1)
            self.assertIn("mínimo de 5 síntomas", resultado.stderr)
            self.assertTrue((base / "salida" / "guia-dtf.md").is_file())


if __name__ == "__main__":
    unittest.main()
