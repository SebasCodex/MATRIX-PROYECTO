"""Pruebas de ingesta simulada con reportes sintéticos anonimizados."""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pruebas.generar_datos_prueba import crear_exportacion


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from ingesta import (
    campo_o_no_registrado,
    crear_paginas_simuladas,
    fusionar_pagina,
    validar_fuentes_anonimizadas,
)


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
    def test_uuid_de_reporte_no_activa_falsa_deteccion_telefono(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-ingesta-pii-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            privado = base / "datos_privados"
            fuentes.mkdir()
            privado.mkdir()
            ruta = fuentes / "R-337d07f3-428e-4036-8191-335da33c796b.md"
            ruta.write_text(
                "# Reporte de servicio\n"
                "- **Número de reporte**: 337d07f3-428e-4036-8191-335da33c796b\n"
                "- **Cliente/empresa**: CLI-0001\n",
                encoding="utf-8",
            )
            with (privado / "tabla_codigos.csv").open(
                "w", encoding="utf-8", newline=""
            ) as archivo:
                archivo.write(
                    "tipo,clave,valor_original,codigo\n"
                    "telefono,337d07f3428e4036,337d07f3428e4036,\n"
                )
            reportes = [{
                "id": ruta.stem,
                "ruta": ruta,
                "contenido": ruta.read_text(encoding="utf-8"),
                "campos": {"reporte": ruta.stem},
            }]
            validar_fuentes_anonimizadas(fuentes, privado, reportes)

    def test_linea_de_impresion_se_lee_como_linea_de_produccion(self) -> None:
        self.assertEqual(
            campo_o_no_registrado(
                {"línea de impresión": "DTF"},
                "linea",
            ),
            "DTF",
        )

    def test_fusiona_evidencia_y_actualiza_nivel_sin_romper_yaml(self) -> None:
        anterior = (
            "---\n"
            "tipo: falla\n"
            "origen: simulado\n"
            "perfil: gemini-sim\n"
            "catalogo_id: MOT-01\n"
            "nivel_conocimiento: registrado\n"
            "para_capacitacion: false\n"
            "---\n"
            "# Franjas blancas\n\n"
            "## Descripción\n"
            "- Descripción canónica — casos: 1 [R-000001]\n\n"
            "## Variantes observadas\n"
            "- Variante uno — casos: 1 [R-000001]\n\n"
            "## Evidencia\n"
            "- Reporte uno [R-000001]\n\n"
            "## Enlaces\n"
        )
        nueva = (
            "---\n"
            "tipo: falla\n"
            "origen: simulado\n"
            "perfil: gemini-sim\n"
            "catalogo_id: MOT-01\n"
            "nivel_conocimiento: frecuente\n"
            "para_capacitacion: false\n"
            "---\n"
            "# Franjas blancas\n\n"
            "## Descripción\n"
            "- Descripción canónica — casos: 2 [R-000001] [R-000002]\n\n"
            "## Variantes observadas\n"
            "- Variante uno — casos: 1 [R-000001]\n"
            "- Variante dos — casos: 1 [R-000002]\n\n"
            "## Evidencia\n"
            "- Reporte uno [R-000001]\n"
            "- Reporte dos [R-000002]\n\n"
            "## Enlaces\n"
        )

        fusionada = fusionar_pagina(anterior, nueva)

        self.assertIn("nivel_conocimiento: frecuente", fusionada)
        self.assertIn("## Descripción", fusionada)
        self.assertIn("## Variantes observadas", fusionada)
        self.assertEqual(fusionada.count("Descripción canónica"), 1)
        self.assertIn("- Variante uno — casos: 1 [R-000001]", fusionada)
        self.assertIn("- Variante dos — casos: 1 [R-000002]", fusionada)
        self.assertIn("- Reporte uno [R-000001]", fusionada)
        self.assertIn("- Reporte dos [R-000002]", fusionada)
        self.assertEqual(fusionada.count("---"), 2)

    def test_paginas_incrementales_actualizan_conteo_y_conservan_evidencia(self) -> None:
        todos = [
            {
                "id": f"R-{numero:06d}",
                "contenido": "",
                "campos": {
                    "motivo": "Fuga de aceite",
                    "linea": "DTF",
                    "causa": "Boquilla obstruida",
                    "procedimiento": "Limpieza del cabezal",
                    "conclusion": "Resuelto",
                    "repuestos": "Boquilla",
                },
            }
            for numero in (1, 2)
        ]
        primera = crear_paginas_simuladas(
            todos[:1], todos, "gemini-sim", "simulado"
        )
        segunda = crear_paginas_simuladas(
            todos[1:], todos, "gemini-sim", "simulado"
        )
        nombre_pagina = next(
            nombre for nombre in primera if nombre.startswith("falla-")
        )
        nombre_frecuencia = next(
            nombre for nombre in primera if nombre.startswith("frecuencia-")
        )

        fusionada = fusionar_pagina(
            primera[nombre_pagina][0],
            segunda[nombre_pagina][0],
        )
        frecuencia_fusionada = fusionar_pagina(
            primera[nombre_frecuencia][0],
            segunda[nombre_frecuencia][0],
        )

        self.assertEqual(fusionada.count("reportes clasificados: 2"), 1)
        self.assertIn("Línea: DTF [R-000001]", fusionada)
        self.assertIn("Línea: DTF [R-000002]", fusionada)
        self.assertIn("Causa: Boquilla obstruida [R-000001]", fusionada)
        self.assertIn("Procedimiento: Limpieza del cabezal [R-000002]", fusionada)
        self.assertIn("Repuestos: Boquilla [R-000002]", fusionada)
        self.assertEqual(
            frecuencia_fusionada.count(": 2 reportes en las fuentes seleccionadas"),
            1,
        )
        self.assertNotIn(
            ": 1 reportes en las fuentes seleccionadas",
            frecuencia_fusionada,
        )

    def test_ingesta_de_cinco_fuentes_con_gemini_simulado(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-ingesta-5-") as temporal:
            base = Path(temporal)
            exportacion = crear_exportacion(base / "fixture_sintetico.xlsx", 5)
            limpio = base / "limpio"
            fuentes = base / "fuentes"
            privados = base / "datos_privados"
            wikis = base / "wikis"
            registro = base / "metricas" / "lotes.csv"
            estado_lotes = base / "metricas" / "estado_ingesta.json"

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
                "--estado-lotes", str(estado_lotes),
                "--max-reportes", "5",
                "--lote", "10",
                cwd=base,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("reportes=5, lotes=1", resultado.stdout)
            self.assertIn("lotes_nuevos=1", resultado.stdout)

            reanudada = ejecutar(
                str(RAIZ / "scripts" / "ingesta.py"),
                "--fuentes", str(fuentes),
                "--datos-privados", str(privados),
                "--esquema", str(RAIZ / "esquema"),
                "--tarifas", str(RAIZ / "config" / "tarifas.json"),
                "--salida-raiz", str(wikis),
                "--registro-lotes", str(registro),
                "--estado-lotes", str(estado_lotes),
                "--max-reportes", "5",
                "--lote", "10",
                cwd=base,
            )
            self.assertEqual(reanudada.returncode, 0, reanudada.stderr)
            self.assertIn("lotes_nuevos=0", reanudada.stdout)
            with registro.open("r", encoding="utf-8", newline="") as archivo:
                self.assertEqual(len(list(csv.DictReader(archivo))), 1)

            ids_fuente = {ruta.stem for ruta in fuentes.glob("R-*.md")}
            self.assertEqual(len(ids_fuente), 5)
            for nombre in ("wiki-gemini",):
                wiki = wikis / nombre
                self.assertTrue((wiki / "index.md").is_file())
                self.assertTrue((wiki / "log.md").is_file())
                self.assertTrue((wiki / "SIMULADO.md").is_file())
                self.assertIn("origen: simulado", (wiki / "SIMULADO.md").read_text(
                    encoding="utf-8"
                ))
                fallas = list(wiki.glob("falla-*.md"))
                self.assertTrue(fallas)
                self.assertTrue(all("catalogo_id: MOT-" in ruta.read_text(
                    encoding="utf-8"
                ) for ruta in fallas))
                self.assertTrue(all("## Descripción" in ruta.read_text(
                    encoding="utf-8"
                ) for ruta in fallas))
                self.assertTrue(all("## Variantes observadas" in ruta.read_text(
                    encoding="utf-8"
                ) for ruta in fallas))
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
                resultado_revision = ejecutar(
                    str(RAIZ / "scripts" / "verificar_wiki.py"),
                    "--wiki", str(wiki),
                    "--fuentes", str(fuentes),
                    "--catalogo-motivos",
                    str(RAIZ / "config" / "catalogos" / "motivos.json"),
                    "--informe", str(base / f"{nombre}-revision.md"),
                    cwd=base,
                )
                self.assertEqual(
                    resultado_revision.returncode,
                    0,
                    resultado_revision.stdout + resultado_revision.stderr,
                )
                self.assertIn("Colisiones de motivos: 0", resultado_revision.stdout)

            with registro.open("r", encoding="utf-8", newline="") as archivo:
                filas = list(csv.DictReader(archivo))
            self.assertEqual(len(filas), 1)
            self.assertEqual({fila["perfil"] for fila in filas}, {"gemini-sim"})
            self.assertTrue(all(fila["modo"] == "simulado" for fila in filas))
            self.assertTrue(all(fila["tokens_entrada"] for fila in filas))
            self.assertTrue(all(fila["tokens_salida"] for fila in filas))
            self.assertTrue(all(fila["costo_usd"] for fila in filas))
            estado = json.loads(
                estado_lotes.read_text(encoding="utf-8")
            )
            self.assertEqual(
                {lote["estado"] for lote in estado["lotes"].values()},
                {"completado"},
            )

            fuente_existente = sorted(fuentes.glob("R-*.md"))[0]
            identificador_existente = fuente_existente.stem
            identificador_nuevo = "R-999999"
            contenido_nuevo = fuente_existente.read_text(
                encoding="utf-8"
            ).replace(identificador_existente, identificador_nuevo)
            (fuentes / f"{identificador_nuevo}.md").write_text(
                contenido_nuevo,
                encoding="utf-8",
            )
            incremental = ejecutar(
                str(RAIZ / "scripts" / "ingesta.py"),
                "--fuentes", str(fuentes),
                "--datos-privados", str(privados),
                "--esquema", str(RAIZ / "esquema"),
                "--tarifas", str(RAIZ / "config" / "tarifas.json"),
                "--salida-raiz", str(wikis),
                "--registro-lotes", str(registro),
                "--estado-lotes", str(estado_lotes),
                "--lote", "10",
                cwd=base,
            )
            self.assertEqual(incremental.returncode, 0, incremental.stderr)
            self.assertIn("lotes_nuevos=1", incremental.stdout)
            with registro.open("r", encoding="utf-8", newline="") as archivo:
                filas_incrementales = list(csv.DictReader(archivo))
            filas_nuevas = [
                fila for fila in filas_incrementales
                if fila["reportes"] == identificador_nuevo
            ]
            self.assertEqual(len(filas_incrementales), 2)
            self.assertEqual(len(filas_nuevas), 1)
            self.assertTrue(all(fila["lote"] == "002" for fila in filas_nuevas))
            for nombre in ("wiki-gemini",):
                wiki = wikis / nombre
                pagina_actualizada = next(
                    ruta for ruta in wiki.glob("falla-*.md")
                    if identificador_nuevo in ruta.read_text(encoding="utf-8")
                )
                texto_actualizado = pagina_actualizada.read_text(encoding="utf-8")
                self.assertIn(f"[{identificador_existente}]", texto_actualizado)
                self.assertIn(f"[{identificador_nuevo}]", texto_actualizado)
                self.assertIn("reportes clasificados: 6", texto_actualizado)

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
            self.assertIn("modo real requiere un adaptador de proveedor autorizado", resultado_real.stderr)
            self.assertFalse((base / "real.csv").exists())


class PruebasPatronesReporte(unittest.TestCase):
    def test_acepta_ids_reales(self) -> None:
        from ingesta import REGEX_CITA, REGEX_REPORTE

        for nombre in (
            "R-000001.md",
            "R-0005-C.md",
            "R-1e9fc06e-e007-460a-ba6b-919f2e4c7a89.md",
        ):
            self.assertIsNotNone(REGEX_REPORTE.fullmatch(nombre))
        self.assertIsNotNone(REGEX_CITA.search("[R-0005-C]"))
        self.assertIsNotNone(
            REGEX_CITA.search("[R-1e9fc06e-e007-460a-ba6b-919f2e4c7a89]")
        )


if __name__ == "__main__":
    unittest.main()
