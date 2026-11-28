"""Tests for the T09 profile comparison script."""

from __future__ import annotations

import csv
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import comparar  # noqa: E402


FECHA = "2026-01-01T00:00:00+00:00"
REGISTRO_REAL = RAIZ / "metricas" / "lotes.csv"


def fila(
    perfil: str = "alpha",
    lote: str = "001",
    reportes: str = "R-000001;R-000002",
    *,
    modo: str = "real",
    entrada: str = "1000",
    salida: str = "400",
    costo: str = "1.00000000",
    duracion: str = "2.50",
    creados: str = "",
    modificados: str = "",
    errores: str = "",
) -> dict[str, str]:
    return {
        "fecha_utc": FECHA,
        "modo": modo,
        "perfil": perfil,
        "modelo": f"{perfil}-model",
        "lote": lote,
        "reportes": reportes,
        "tokens_entrada": entrada,
        "tokens_salida": salida,
        "costo_usd": costo,
        "duracion_segundos": duracion,
        "archivos_creados": creados,
        "archivos_modificados": modificados,
        "errores": errores,
    }


def escribir_csv(
    ruta: Path,
    filas: list[dict[str, str]],
    columnas: tuple[str, ...] | None = None,
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    campos = columnas if columnas is not None else comparar.COLUMNAS_REQUERIDAS
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(filas)


def ejecutar(*argumentos: str) -> subprocess.CompletedProcess[str]:
    entorno = dict(os.environ)
    entorno["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(RAIZ / "scripts" / "comparar.py"), *argumentos],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=entorno,
        check=False,
    )


def contexto_de(registros: list[dict[str, str]], tarifas: dict, calidad: dict | None,
                 perfiles: list[str] | None = None) -> dict:
    """Build the render context the same way the CLI does."""
    por_perfil = comparar.agrupar_por_perfil(registros)
    lista_perfiles = perfiles if perfiles is not None else sorted(por_perfil)
    return {
        "registro": "metricas/lotes.csv",
        "tarifas": "config/tarifas.json",
        "calidad": "metricas/calidad_t08.json",
        "n_filas": len(registros),
        "perfiles": lista_perfiles,
        "filas_simuladas": sum(1 for r in registros if r["modo"] == "simulado"),
        "perfiles_simulados": sorted({r["perfil"] for r in registros if r["modo"] == "simulado"}),
        "metricas": comparar.metricas_operativas(por_perfil),
        "paridad": comparar.verificar_paridad_ids(registros),
        "lotes_compartidos": comparar.contar_lotes_compartidos(registros),
        "estructura": comparar.metricas_wiki(lista_perfiles, Path(".")),
        "veredicto": comparar.evaluar_recomendacion(registros, tarifas, calidad),
    }


class PruebasCargador(unittest.TestCase):
    def test_columnas_requeridas_son_trece_en_orden(self) -> None:
        esperado = (
            "fecha_utc", "modo", "perfil", "modelo", "lote", "reportes",
            "tokens_entrada", "tokens_salida", "costo_usd",
            "duracion_segundos", "archivos_creados",
            "archivos_modificados", "errores",
        )
        self.assertEqual(comparar.COLUMNAS_REQUERIDAS, esperado)
        self.assertEqual(len(comparar.COLUMNAS_REQUERIDAS), 13)

    def test_codigos_de_salida(self) -> None:
        self.assertEqual(comparar.EXIT_OK, 0)
        self.assertEqual(comparar.EXIT_ERROR_INESPERADO, 1)
        self.assertEqual(comparar.EXIT_VEREDICTO_BLOQUEADO, 3)
        self.assertEqual(comparar.EXIT_ENTRADA_INVALIDA, 4)
        self.assertEqual(comparar.EXIT_COLUMNA_FALTANTE, 5)

    def test_columna_faltante_se_nombra(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            ruta = Path(temporal) / "lotes.csv"
            columnas = tuple(c for c in comparar.COLUMNAS_REQUERIDAS if c != "errores")
            escribir_csv(ruta, [fila()], columnas)
            with self.assertRaises(comparar.ErrorColumnaFaltante) as capturado:
                comparar.cargar_registros(ruta)
            self.assertIn("errores", str(capturado.exception))

    def test_archivo_inexistente_es_entrada_invalida(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            with self.assertRaises(comparar.ErrorEntradaInvalida):
                comparar.cargar_registros(Path(temporal) / "no-existe.csv")

    def test_archivo_vacio_es_entrada_invalida(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            ruta = Path(temporal) / "vacio.csv"
            ruta.write_text("", encoding="utf-8")
            with self.assertRaises(comparar.ErrorEntradaInvalida):
                comparar.cargar_registros(ruta)

    def test_costo_no_numerico_es_entrada_invalida(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            ruta = Path(temporal) / "lotes.csv"
            escribir_csv(ruta, [fila(costo="no-es-numero")])
            registros = comparar.cargar_registros(ruta)
            with self.assertRaises(comparar.ErrorEntradaInvalida):
                comparar.metricas_operativas(comparar.agrupar_por_perfil(registros))


class PruebasAgregacion(unittest.TestCase):
    def crear_perfiles(self) -> list[dict[str, str]]:
        return [
            fila("alpha", "001", "R-000001;R-000002", entrada="1000", salida="400",
                 costo="1.00000000", duracion="2.50"),
            fila("alpha", "002", "R-000003", entrada="500", salida="200",
                 costo="0.50000000", duracion="3.50"),
            fila("beta", "001", "R-000001;R-000002", entrada="200", salida="900",
                 costo="0.25000000", duracion="1.00"),
        ]

    def test_dos_perfiles_con_todas_las_metricas(self) -> None:
        por_perfil = comparar.agrupar_por_perfil(self.crear_perfiles())
        self.assertEqual(sorted(por_perfil), ["alpha", "beta"])
        metricas = comparar.metricas_operativas(por_perfil)
        alpha = metricas["alpha"]
        self.assertEqual(alpha["reports"], 3)
        self.assertEqual(alpha["tokens_in_total"], 1500)
        self.assertEqual(alpha["tokens_out_total"], 600)
        self.assertEqual(alpha["usd_total"], comparar.Decimal("1.5"))
        self.assertEqual(alpha["seconds_mean"], comparar.Decimal("3.00"))
        self.assertEqual(alpha["tokens_in_per_report"], comparar.Decimal("500"))
        self.assertEqual(alpha["tokens_out_per_report"], comparar.Decimal("200"))
        self.assertEqual(alpha["usd_per_report"], comparar.Decimal("0.5"))
        beta = metricas["beta"]
        self.assertEqual(beta["reports"], 2)
        self.assertEqual(beta["usd_per_report"], comparar.Decimal("0.125"))
        self.assertEqual(beta["tokens_out_per_report"], comparar.Decimal("450"))

    def test_errores_y_archivos_se_cuentan_por_entrada(self) -> None:
        registros = [
            fila("alpha", "001", creados="a.md;b.md", modificados="c.md",
                 errores="timeout;reintento"),
            fila("alpha", "002", creados="d.md", errores=""),
        ]
        metricas = comparar.metricas_operativas(comparar.agrupar_por_perfil(registros))
        self.assertEqual(metricas["alpha"]["files_created"], 3)
        self.assertEqual(metricas["alpha"]["files_modified"], 1)
        self.assertEqual(metricas["alpha"]["errors"], 2)

    def test_perfil_sin_reportes_no_divide_por_cero(self) -> None:
        registros = [fila("alpha", "001", reportes="", entrada="0", salida="0",
                          costo="0.00000000", duracion="0.00")]
        metricas = comparar.metricas_operativas(comparar.agrupar_por_perfil(registros))
        self.assertEqual(metricas["alpha"]["reports"], 0)
        self.assertIsNone(metricas["alpha"]["tokens_in_per_report"])
        self.assertIsNone(metricas["alpha"]["usd_per_report"])
        texto = comparar.renderizar_informe(contexto_de(registros, {}, None))
        self.assertIn(
            "| `alpha` | 0 | not available | not available | not available | 0.000000 |",
            texto,
        )

    def test_orden_de_perfiles_es_ascendente(self) -> None:
        registros = [
            fila("zeta", "002"), fila("zeta", "001"),
            fila("alfa", "002"), fila("alfa", "001"),
        ]
        por_perfil = comparar.agrupar_por_perfil(registros)
        self.assertEqual(list(por_perfil), ["alfa", "zeta"])
        self.assertEqual([r["lote"] for r in por_perfil["alfa"]], ["001", "002"])
        self.assertEqual([r["lote"] for r in por_perfil["zeta"]], ["001", "002"])


class PruebasParidad(unittest.TestCase):
    def test_paridad_satisfecha(self) -> None:
        registros = [
            fila("alpha", "001", "R-000001;R-000002"),
            fila("beta", "001", "R-000002;R-000001"),
        ]
        self.assertEqual(comparar.verificar_paridad_ids(registros), [])
        texto = comparar.renderizar_informe(contexto_de(registros, {}, None))
        self.assertIn("La paridad de IDs de reportes se cumple en los 1 lotes compartidos.", texto)

    def test_divergencia_nombra_lote_e_ids(self) -> None:
        registros = [
            fila("alpha", "001", "R-000001;R-000002"),
            fila("beta", "001", "R-000001"),
        ]
        divergencias = comparar.verificar_paridad_ids(registros)
        self.assertEqual(len(divergencias), 1)
        self.assertEqual(divergencias[0]["lote"], "001")
        self.assertEqual(divergencias[0]["exclusive"]["alpha"], ["R-000002"])
        self.assertEqual(divergencias[0]["exclusive"]["beta"], [])
        texto = comparar.renderizar_informe(contexto_de(registros, {}, None))
        self.assertIn("Lote `001`", texto)
        self.assertIn("solo en `alpha`: `R-000002`", texto)


class PruebasEstructura(unittest.TestCase):
    def test_wiki_ausente_devuelve_none(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            resultado = comparar.metricas_wiki(["alpha"], base)
            self.assertIsNone(resultado["alpha"])
            texto = comparar.renderizar_informe(contexto_de([fila()], {}, None))
            self.assertIn("| `alpha` | not available |", texto)

    def test_wiki_presente_igual_a_analizar_wiki(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            fuentes = base / "fuentes"
            fuentes.mkdir()
            (fuentes / "R-000001.md").write_text(
                "- **Causa**: falla sintética\n"
                "- **Procedimiento**: prueba\n"
                "- **Conclusión**: resuelto\n",
                encoding="utf-8",
            )
            wiki = base / "wiki-alpha"
            wiki.mkdir()
            (wiki / "index.md").write_text("# Índice\n- [[pagina]]\n", encoding="utf-8")
            (wiki / "pagina.md").write_text("# Página [R-000001]\n", encoding="utf-8")
            resultado = comparar.metricas_wiki(["alpha"], base)
            esperado = comparar.analizar_wiki(wiki, fuentes)
            self.assertEqual(resultado["alpha"]["pages"], esperado["total_paginas"])
            self.assertEqual(resultado["alpha"]["pages"], 2)
            self.assertEqual(resultado["alpha"]["broken_links"], 0)
            self.assertEqual(resultado["alpha"]["pages_without_citations"], 0)


class PruebasVeredicto(unittest.TestCase):
    def setUp(self) -> None:
        self.registros = [fila("alpha", "001"), fila("beta", "001")]
        self.tarifas = {"tarifas_real_verificadas": True}
        self.calidad = {
            "perfiles": {
                "alpha": {"puntaje_total": 81.5, "n_preguntas": 30},
                "beta": {"puntaje_total": 79.0, "n_preguntas": 40},
            }
        }

    def test_bloqueado_por_modo_simulado(self) -> None:
        registros = [fila("alpha", "001", modo="simulado"), fila("beta", "001")]
        veredicto = comparar.evaluar_recomendacion(registros, self.tarifas, self.calidad)
        self.assertFalse(veredicto["recommended"])
        self.assertTrue(any("modo=real" in falta for falta in veredicto["missing"]))

    def test_bloqueado_por_tarifas_no_verificadas(self) -> None:
        veredicto = comparar.evaluar_recomendacion(
            self.registros, {"tarifas_real_verificadas": False}, self.calidad
        )
        self.assertFalse(veredicto["recommended"])
        self.assertTrue(any("tarifas_real_verificadas" in falta for falta in veredicto["missing"]))

    def test_bloqueado_por_calidad_ausente(self) -> None:
        veredicto = comparar.evaluar_recomendacion(self.registros, self.tarifas, None)
        self.assertFalse(veredicto["recommended"])
        self.assertTrue(any("calidad_t08.json" in falta for falta in veredicto["missing"]))

    def test_bloqueado_por_perfil_sin_preguntas_suficientes(self) -> None:
        calidad = {
            "perfiles": {
                "alpha": {"puntaje_total": 81.5, "n_preguntas": 10},
                "beta": {"puntaje_total": 79.0, "n_preguntas": 40},
            }
        }
        veredicto = comparar.evaluar_recomendacion(self.registros, self.tarifas, calidad)
        self.assertFalse(veredicto["recommended"])

    def test_bloqueado_por_perfil_ausente_en_calidad(self) -> None:
        calidad = {"perfiles": {"alpha": {"puntaje_total": 81.5, "n_preguntas": 30}}}
        veredicto = comparar.evaluar_recomendacion(self.registros, self.tarifas, calidad)
        self.assertFalse(veredicto["recommended"])

    def test_recomienda_con_evidencia_completa(self) -> None:
        veredicto = comparar.evaluar_recomendacion(self.registros, self.tarifas, self.calidad)
        self.assertTrue(veredicto["recommended"])
        self.assertEqual(veredicto["missing"], [])
        texto = comparar.renderizar_informe(
            contexto_de(self.registros, self.tarifas, self.calidad)
        )
        self.assertIn("La evidencia requerida está completa: es posible emitir una recomendación sustentada.", texto)
        self.assertNotIn("no es posible", texto.lower())
        self.assertNotIn("Estado: bloqueado", texto)

    def test_bloqueo_nombra_las_tres_entradas(self) -> None:
        registros = [fila("alpha", "001", modo="simulado"), fila("beta", "001", modo="simulado")]
        texto = comparar.renderizar_informe(contexto_de(registros, {"tarifas_real_verificadas": False}, None))
        self.assertIn("No es posible recomendar un modelo con los datos actuales.", texto)
        self.assertIn("modo=real", texto)
        self.assertIn("tarifas_real_verificadas", texto)
        self.assertIn("calidad_t08.json", texto)
        self.assertIn("- Estado: bloqueado.", texto)


class PruebasInforme(unittest.TestCase):
    def test_formato_de_decimales(self) -> None:
        registros = [
            fila("alpha", "001", "R-000001;R-000002", entrada="1000", salida="400",
                 costo="1.00000000", duracion="2.50"),
            fila("alpha", "002", "R-000003", entrada="500", salida="200",
                 costo="0.50000000", duracion="3.50"),
            fila("beta", "001", "R-000001;R-000002", entrada="200", salida="900",
                 costo="0.25000000"),
        ]
        texto = comparar.renderizar_informe(contexto_de(registros, {}, None))
        self.assertIn("| `alpha` | 3 | 500.00 | 200.00 | 0.500000 | 1.500000 | 3.00 |", texto)
        self.assertIn("| `beta` | 2 | 100.00 | 450.00 | 0.125000 | 0.250000 | 2.50 |", texto)

    def test_aviso_de_simulacion(self) -> None:
        registros = [fila("alpha", modo="simulado"), fila("beta")]
        texto = comparar.renderizar_informe(contexto_de(registros, {}, None))
        self.assertIn("> Aviso: 1 de 2 filas tienen `modo=simulado`", texto)
        self.assertIn("perfiles: `alpha`", texto)
        self.assertIn("ilustrativas", texto)

    def test_sin_aviso_si_todo_es_real(self) -> None:
        texto = comparar.renderizar_informe(contexto_de([fila()], {}, None))
        self.assertNotIn("> Aviso:", texto)

    def test_sin_marca_de_tiempo_reloj(self) -> None:
        texto = comparar.renderizar_informe(contexto_de([fila()], {}, None))
        self.assertNotRegex(texto, r"\d{2}:\d{2}:\d{2}")
        self.assertNotIn("fecha_utc", texto)
        self.assertNotIn("mejor", texto.lower())
        self.assertNotIn("más barato", texto.lower())

    def test_determinista_con_filas_invertidas(self) -> None:
        registros = [fila("alpha", "001"), fila("beta", "001"), fila("alpha", "002")]
        invertidos = list(reversed(registros))
        self.assertEqual(
            comparar.renderizar_informe(contexto_de(registros, {}, None)),
            comparar.renderizar_informe(contexto_de(invertidos, {}, None)),
        )


class PruebasCLI(unittest.TestCase):
    def preparar(self, base: Path, *, calidad: bool = False) -> tuple[Path, Path, Path]:
        registro = base / "lotes.csv"
        tarifas = base / "tarifas.json"
        salida = base / "docs" / "comparacion.md"
        escribir_csv(registro, [fila("alpha", "001"), fila("beta", "001")])
        tarifas.write_text('{"tarifas_real_verificadas": false}', encoding="utf-8")
        if calidad:
            (base / "calidad_t08.json").write_text("{}", encoding="utf-8")
        return registro, tarifas, salida

    def test_codigo_cero_por_defecto(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            registro, tarifas, salida = self.preparar(base)
            resultado = ejecutar(
                "--registro", str(registro),
                "--tarifas", str(tarifas),
                "--calidad", str(base / "calidad_t08.json"),
                "--salida", str(salida),
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            contenido = salida.read_text(encoding="utf-8")
            self.assertIn("## Veredicto", contenido)
            self.assertIn("Estado: bloqueado.", contenido)
            self.assertEqual(resultado.stdout, contenido)

    def test_codigo_tres_con_bandera(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            registro, tarifas, salida = self.preparar(base)
            resultado = ejecutar(
                "--registro", str(registro),
                "--tarifas", str(tarifas),
                "--calidad", str(base / "calidad_t08.json"),
                "--salida", str(salida),
                "--exigir-recomendacion",
            )
            self.assertEqual(resultado.returncode, 3, resultado.stderr)
            self.assertTrue(salida.is_file())

    def test_codigo_cero_con_bandera_si_recomienda(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            registro = base / "lotes.csv"
            tarifas = base / "tarifas.json"
            calidad = base / "calidad_t08.json"
            salida = base / "comparacion.md"
            escribir_csv(registro, [fila("alpha", "001"), fila("beta", "001")])
            tarifas.write_text('{"tarifas_real_verificadas": true}', encoding="utf-8")
            calidad.write_text(
                '{"perfiles": {"alpha": {"puntaje_total": 80, "n_preguntas": 30},'
                ' "beta": {"puntaje_total": 70, "n_preguntas": 30}}}',
                encoding="utf-8",
            )
            resultado = ejecutar(
                "--registro", str(registro),
                "--tarifas", str(tarifas),
                "--calidad", str(calidad),
                "--salida", str(salida),
                "--exigir-recomendacion",
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("La evidencia requerida está completa", salida.read_text(encoding="utf-8"))

    def test_codigo_cuatro_y_salida_intacta(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            registro = base / "lotes.csv"
            registro.write_text("", encoding="utf-8")
            salida = base / "comparacion.md"
            salida.write_text("centinela\n", encoding="utf-8")
            resultado = ejecutar("--registro", str(registro), "--salida", str(salida))
            self.assertEqual(resultado.returncode, 4)
            self.assertIn("vacío", resultado.stderr)
            self.assertEqual(salida.read_text(encoding="utf-8"), "centinela\n")

    def test_codigo_cinco_nombra_la_columna(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            registro = base / "lotes.csv"
            columnas = tuple(c for c in comparar.COLUMNAS_REQUERIDAS if c != "costo_usd")
            escribir_csv(registro, [fila()], columnas)
            salida = base / "comparacion.md"
            salida.write_text("centinela\n", encoding="utf-8")
            resultado = ejecutar("--registro", str(registro), "--salida", str(salida))
            self.assertEqual(resultado.returncode, 5)
            self.assertIn("costo_usd", resultado.stderr)
            self.assertEqual(salida.read_text(encoding="utf-8"), "centinela\n")

    def test_lotes_csv_no_se_modifica(self) -> None:
        antes = hashlib.sha256(REGISTRO_REAL.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            salida = Path(temporal) / "comparacion.md"
            resultado = ejecutar("--salida", str(salida))
            self.assertIn(resultado.returncode, (0, 3))
        despues = hashlib.sha256(REGISTRO_REAL.read_bytes()).hexdigest()
        self.assertEqual(antes, despues)

    def test_dos_corridas_byte_identicas(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-comparar-") as temporal:
            base = Path(temporal)
            filas = [fila("alpha", "001"), fila("beta", "001"), fila("alpha", "002")]
            salida_a = base / "a.md"
            salida_b = base / "b.md"
            registro = base / "lotes.csv"
            tarifas = base / "tarifas.json"
            tarifas.write_text('{"tarifas_real_verificadas": false}', encoding="utf-8")
            for orden, salida in ((filas, salida_a), (list(reversed(filas)), salida_b)):
                escribir_csv(registro, orden)
                resultado = ejecutar(
                    "--registro", str(registro),
                    "--tarifas", str(tarifas),
                    "--calidad", str(base / "calidad_t08.json"),
                    "--salida", str(salida),
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(salida_a.read_bytes(), salida_b.read_bytes())
            self.assertTrue(salida_a.read_bytes().endswith(b"\n"))
            self.assertFalse(salida_a.read_bytes().endswith(b"\n\n"))


if __name__ == "__main__":
    unittest.main()
