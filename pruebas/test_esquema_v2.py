"""Pruebas del esquema v2 sobre fuentes y páginas sintéticas."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import catalogos
import verificar_esquema


class PruebasEsquemaV2(unittest.TestCase):
    def test_extraer_citas_no_confunde_sprinter_180_con_reporte(self) -> None:
        citas = verificar_esquema.extraer_citas(
            "SPRINTER-180 DX5 [R-001416]",
            "R-[A-Za-z0-9][A-Za-z0-9-]*",
        )
        self.assertEqual(citas, {"R-001416"})

    def test_boveda_sintetica_valida_diez_fichas_siete_tipos_y_tres_niveles(self) -> None:
        errores = verificar_esquema.verificar_esquema()
        self.assertEqual(errores, [])

        fuentes = list(verificar_esquema.RUTA_FUENTES_SINTETICAS.glob("R-*.md"))
        paginas = list(verificar_esquema.RUTA_WIKI_SINTETICA.glob("*.md"))

        self.assertEqual(len(fuentes), 10)
        self.assertEqual(len(paginas), 7)

        self.assertEqual(
            {
                verificar_esquema._leer_metadatos(
                    ruta.read_text(encoding="utf-8")
                )[0]["tipo"]
                for ruta in paginas
            },
            verificar_esquema.TIPOS_ESPERADOS,
        )

        self.assertEqual(
            {
                verificar_esquema._leer_metadatos(
                    ruta.read_text(encoding="utf-8")
                )[0]["nivel_conocimiento"]
                for ruta in paginas
            },
            verificar_esquema.NIVELES_ESPERADOS,
        )

    def test_dos_frases_diferentes_comparten_la_misma_pagina_canonica(self) -> None:
        motivos = catalogos.cargar_catalogo(
            RAIZ / "config" / "catalogos" / "motivos.json"
        )

        primera = verificar_esquema.nombre_pagina_falla(
            "Franja blanca en impresión", motivos
        )
        segunda = verificar_esquema.nombre_pagina_falla(
            "Líneas blancas", motivos
        )

        self.assertEqual(primera, "falla-mot-01-franjas-blancas")
        self.assertEqual(primera, segunda)

        variantes = (
            "franja blanca en impresión",
            "Líneas blancas",
            "Franjas blancas",
            "Bandas blancas",
            "Franja blanca repetida",
        )

        self.assertEqual(
            {
                catalogos.clasificar_texto(texto, motivos)["motivo_id"]
                for texto in variantes
            },
            {"MOT-01"},
        )

    def test_rechaza_nombre_derivado_de_texto_libre_y_nivel_capacitacion_invalido(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-t06-") as temporal:
            temporal_path = Path(temporal)
            wiki = temporal_path / "wiki"

            shutil.copytree(
                verificar_esquema.RUTA_WIKI_SINTETICA,
                wiki,
            )

            pagina = wiki / "maquina-eqm-01-modelo-sintetico-dtf-1-cabezal-300-mm.md"
            contenido = pagina.read_text(encoding="utf-8")

            pagina.write_text(
                contenido.replace(
                    "para_capacitacion: false",
                    "para_capacitacion: true",
                ),
                encoding="utf-8",
            )

            falla = wiki / "falla-mot-01-franjas-blancas.md"
            texto_falla = falla.read_text(encoding="utf-8")

            falla.write_text(
                texto_falla.replace("[R-940001]", "[R-999999]").replace(
                    "[[modelo-eqm-01-modelo-sintetico-dtf-1-cabezal-300-mm]]",
                    "[[modelo-no-existente]]",
                ),
                encoding="utf-8",
            )

            nombre_libre = wiki / "falla-mot-01-texto-del-reporte.md"
            nombre_libre.write_text(
                texto_falla,
                encoding="utf-8",
            )

            errores = verificar_esquema.verificar_esquema(
                ruta_wiki=wiki
            )

            self.assertTrue(
                any("solo estándar puede usarse" in error for error in errores)
            )
            self.assertTrue(
                any("nombre no derivado" in error for error in errores)
            )
            self.assertTrue(
                any("citas sin ficha fuente" in error for error in errores)
            )
            self.assertTrue(
                any("enlace [[modelo-no-existente]]" in error for error in errores)
            )

    def test_detecta_agents_vacio(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-esquema-") as temporal:
            esquema = Path(temporal) / "esquema"

            shutil.copytree(
                verificar_esquema.RUTA_ESQUEMA,
                esquema,
            )

            (esquema / "AGENTS.md").write_text(
                "",
                encoding="utf-8",
            )

            errores = verificar_esquema.verificar_esquema(
                ruta_esquema=esquema
            )

            self.assertTrue(
                any("AGENTS.md" in error for error in errores)
            )


if __name__ == "__main__":
    unittest.main()