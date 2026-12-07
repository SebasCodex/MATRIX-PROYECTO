"""Pruebas sintéticas del adaptador local para lectores T03 y T04."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import adaptar_entrada_p2
import catalogos


CAMPOS = {
    "motivo": "servicio.motivo",
    "causas": "servicio.causa",
    "equipos": "equipo.modelo",
    "tecnicos": "servicio.tecnico_codigo",
    "repuestos": "servicio.repuestos",
}


class PruebasAdaptadorEntradaP2(unittest.TestCase):
    def documento_sintetico(self) -> dict[str, object]:
        return {
            "lote": {
                "reportes": [
                    {
                        "servicio": {
                            "motivo": "Franja blanca en equipo ficticio",
                            "causa": "Cabezal seco por falta de uso",
                            "tecnico_codigo": "tec 01",
                            "repuestos": ["damper"],
                        },
                        "equipo": {"modelo": "Modelo sintético DTF"},
                    },
                    {
                        "servicio": {
                            "motivo": "",
                            "causa": "No se determinó",
                            "tecnico_codigo": "Técnico sintético reservado",
                            "repuestos": [],
                        },
                        "equipo": {},
                    },
                ]
            }
        }

    def test_adapta_sin_exponer_valores_y_preserva_entrada(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-adaptador-") as temporal:
            raiz = Path(temporal)
            privado = raiz / "datos_privados"
            privado.mkdir()
            entrada = privado / "entrada_sintetica.json"
            original = json.dumps(self.documento_sintetico(), ensure_ascii=False).encode("utf-8")
            entrada.write_bytes(original)
            salida = privado / "salida_sintetica"
            consola = StringIO()

            with redirect_stdout(consola):
                resumen = adaptar_entrada_p2.ejecutar_adaptacion(
                    entrada,
                    salida,
                    "lote.reportes",
                    CAMPOS,
                )

            self.assertEqual(entrada.read_bytes(), original)
            self.assertEqual(resumen["registros_entrada"], 2)
            self.assertEqual(resumen["reportes_t03_generados"], 1)
            self.assertEqual(resumen["registros_invalidos"], 1)
            self.assertNotIn("Técnico sintético reservado", consola.getvalue())

            t03 = catalogos.cargar_reportes(salida / "t03_reportes")
            self.assertEqual(t03[0]["reporte"], "R-000001")
            self.assertEqual(t03[0]["motivo"], "Franja blanca en equipo ficticio")
            self.assertFalse(t03[0]["sintetico"])

            datos_t04 = json.loads((salida / "t04_entradas" / "tecnicos.json").read_text(encoding="utf-8"))
            self.assertEqual(datos_t04["origen"], "local_no_verificado")
            self.assertEqual(datos_t04["valores"], ["TEC-01"])
            manifiesto = (salida / "manifiesto.json").read_text(encoding="utf-8")
            self.assertIn('"indice": 2', manifiesto)
            self.assertIn('"campos_ausentes"', manifiesto)
            self.assertNotIn("Técnico sintético reservado", manifiesto)

    def test_cli_muestra_solo_resumen_agregado(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-adaptador-") as temporal:
            privado = Path(temporal) / "datos_privados"
            privado.mkdir()
            entrada = privado / "entrada_sintetica.json"
            entrada.write_text(
                json.dumps(self.documento_sintetico(), ensure_ascii=False),
                encoding="utf-8",
            )
            salida = privado / "salida_sintetica"
            argumentos = [
                str(entrada),
                str(salida),
                "--ruta-registros",
                "lote.reportes",
                "--campo-motivo",
                CAMPOS["motivo"],
                "--campo-causas",
                CAMPOS["causas"],
                "--campo-equipos",
                CAMPOS["equipos"],
                "--campo-tecnicos",
                CAMPOS["tecnicos"],
                "--campo-repuestos",
                CAMPOS["repuestos"],
            ]
            consola = StringIO()
            with redirect_stdout(consola):
                codigo = adaptar_entrada_p2.main(argumentos)

            self.assertEqual(codigo, 0)
            self.assertIn("registros=2", consola.getvalue())
            self.assertIn("registros_inválidos=1", consola.getvalue())
            self.assertNotIn("Técnico sintético reservado", consola.getvalue())
            self.assertTrue((salida / "manifiesto.json").is_file())

    def test_adapta_un_objeto_raiz_y_marca_causa_no_disponible(self) -> None:
        documento = {
            "campos_extraidos": {
                "motivo": {"valor": "Falla sintética de impresión"},
                "equipo": {"valor": "Modelo ficticio DTF"},
                "tecnico": {"valor": "TEC 07"},
                "repuestos_tipo": {"valor": "damper"},
                "codigo_repuesto": {"valor": "REP-SINT-07"},
            }
        }
        campos = {
            "motivo": "campos_extraidos.motivo.valor",
            "causas": "",
            "equipos": "campos_extraidos.equipo.valor",
            "tecnicos": "campos_extraidos.tecnico.valor",
            "repuestos": "campos_extraidos.repuestos_tipo.valor",
            "codigo_repuesto": "campos_extraidos.codigo_repuesto.valor",
        }

        resultado = adaptar_entrada_p2.adaptar_documento(documento, "-", campos)

        self.assertEqual(list(resultado["reportes_t03"]), ["R-000001.md"])
        self.assertEqual(resultado["entradas_t04"]["causas"]["valores"], [])
        self.assertEqual(
            resultado["manifiesto"]["categorias_t04_no_disponibles"],
            ["causas"],
        )
        self.assertEqual(
            resultado["entradas_t04"]["tecnicos"]["valores"],
            ["TEC-07"],
        )
        self.assertEqual(resultado["codigos_repuesto"], ["REP-SINT-07"])

    def test_integracion_sintetica_adaptador_lectores_y_valores_pendientes(self) -> None:
        documento = [
            {
                "motivo": "Franjas blancas",
                "causa": "Cabezal seco por falta de uso",
                "equipo": "DTF 1 cabezal 300 mm",
                "tecnico": "TEC-01",
                "repuestos": ["dampers"],
            },
            {
                "motivo": "Falla sintética inédita",
                "causa": "Causa sintética no catalogada",
                "equipo": "Equipo sintético desconocido",
                "tecnico": "TEC-99",
                "repuestos": ["Pieza sintética desconocida"],
            },
            {
                "motivo": None,
                "causa": None,
                "equipo": None,
                "tecnico": None,
                "repuestos": None,
            },
            {
                "motivo": "   ",
                "causa": "",
                "equipo": "",
                "tecnico": "",
                "repuestos": [],
            },
            {
                "causa": "Desgaste normal",
                "equipo": "UV 2 cabezales 600 mm",
                "tecnico": "TEC-02",
                "repuestos": ["Tinta UV"],
            },
            {
                "motivo": 17,
                "causa": {"valor": "incorrecto"},
                "equipo": {"valor": "incorrecto"},
                "tecnico": 7,
                "repuestos": [{"valor": "incorrecto"}],
            },
        ]
        campos = {
            "motivo": "motivo",
            "causas": "causa",
            "equipos": "equipo",
            "tecnicos": "tecnico",
            "repuestos": "repuestos",
        }

        with tempfile.TemporaryDirectory(prefix="matrix-integracion-") as temporal:
            privado = Path(temporal) / "datos_privados"
            privado.mkdir()
            entrada = privado / "fixture_sintetico.json"
            entrada.write_text(json.dumps(documento, ensure_ascii=False), encoding="utf-8")
            salida = privado / "salida_sintetica"
            resumen = adaptar_entrada_p2.ejecutar_adaptacion(entrada, salida, "-", campos)

            catalogo_motivos = catalogos.cargar_catalogo(
                RAIZ / "config" / "catalogos" / "motivos.json"
            )
            reportes = catalogos.cargar_reportes(salida / "t03_reportes")
            self.assertEqual(len(reportes), 2)
            clasificacion_conocida = catalogos.clasificar_texto(
                reportes[0]["motivo"],
                catalogo_motivos,
            )
            clasificacion_pendiente = catalogos.clasificar_texto(
                reportes[1]["motivo"],
                catalogo_motivos,
            )
            self.assertEqual(clasificacion_conocida["motivo_id"], "MOT-01")
            self.assertEqual(clasificacion_pendiente["metodo"], "otro")
            self.assertEqual(
                clasificacion_pendiente["texto_otro"],
                "Falla sintética inédita",
            )

            desconocidos = {
                "causas": "Causa sintética no catalogada",
                "equipos": "Equipo sintético desconocido",
                "tecnicos": "TEC-99",
                "repuestos": "Pieza sintética desconocida",
            }
            reconocidos = {
                "causas": "CAU-01",
                "equipos": "EQM-01",
                "tecnicos": "TEC-01",
                "repuestos": "REP-01",
            }
            for tipo in ("causas", "equipos", "tecnicos", "repuestos"):
                with self.subTest(catalogo=tipo):
                    datos = json.loads(
                        (salida / "t04_entradas" / f"{tipo}.json").read_text(
                            encoding="utf-8"
                        )
                    )
                    catalogo = catalogos.cargar_catalogo_base(
                        tipo,
                        RAIZ / "config" / "catalogos",
                    )
                    cobertura = catalogos.calcular_cobertura_base(
                        tipo,
                        datos["valores"],
                        catalogo,
                        datos["origen"],
                    )
                    self.assertEqual(cobertura["reconocidos"], 2)
                    self.assertEqual(cobertura["sin_correspondencia"], 1)
                    self.assertEqual(
                        cobertura["conteos"][reconocidos[tipo]],
                        1,
                    )
                    self.assertEqual(
                        cobertura["variantes_huerfanas"][0]["texto"],
                        desconocidos[tipo],
                    )

            manifiesto = json.loads(
                (salida / "manifiesto.json").read_text(encoding="utf-8")
            )
            self.assertEqual(resumen["registros_invalidos"], 4)
            self.assertEqual(
                manifiesto["campos_vacios_por_registro"]["motivo"],
                2,
            )
            self.assertEqual(
                manifiesto["campos_ausentes_por_registro"]["motivo"],
                1,
            )
            invalido_por_tipo = next(
                registro
                for registro in manifiesto["registros_invalidos"]
                if registro["indice"] == 6
            )
            self.assertEqual(
                invalido_por_tipo["campos_invalidos"],
                ["causas", "equipos", "motivo", "repuestos", "tecnicos"],
            )

    def test_exige_mapeos_y_lista_de_registros(self) -> None:
        with self.assertRaisesRegex(ValueError, "rutas de campos obligatorias"):
            adaptar_entrada_p2.adaptar_documento({}, "-", {"motivo": "motivo"})

        with self.assertRaisesRegex(ValueError, "debe señalar una lista"):
            adaptar_entrada_p2.adaptar_documento(
                {"lote": {"reportes": {}}},
                "lote.reportes",
                CAMPOS,
            )

    def test_rechaza_tecnico_sin_codigo_anonimizado(self) -> None:
        registro = self.documento_sintetico()["lote"]["reportes"][0]
        registro["servicio"]["tecnico_codigo"] = "Identidad ficticia"
        resultado = adaptar_entrada_p2.adaptar_documento(
            {"lote": {"reportes": [registro]}},
            "lote.reportes",
            CAMPOS,
        )
        self.assertEqual(resultado["entradas_t04"]["tecnicos"]["valores"], [])
        invalido = resultado["manifiesto"]["registros_invalidos"][0]
        self.assertEqual(invalido["campos_invalidos"], ["tecnicos"])
        self.assertNotIn("Identidad ficticia", json.dumps(resultado, ensure_ascii=False))

    def test_rechaza_entrada_o_salida_fuera_de_datos_privados(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-adaptador-") as temporal:
            raiz = Path(temporal)
            entrada_publica = raiz / "entrada.json"
            entrada_publica.write_text("[]", encoding="utf-8")
            salida_privada = raiz / "datos_privados" / "salida"
            with self.assertRaisesRegex(ValueError, "entrada debe permanecer"):
                adaptar_entrada_p2.ejecutar_adaptacion(
                    entrada_publica,
                    salida_privada,
                    "-",
                    CAMPOS,
                )

            entrada_privada = raiz / "datos_privados" / "entrada.json"
            entrada_privada.parent.mkdir()
            entrada_privada.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "salida debe permanecer"):
                adaptar_entrada_p2.ejecutar_adaptacion(
                    entrada_privada,
                    raiz / "salida_publica",
                    "-",
                    CAMPOS,
                )

    def test_no_sobrescribe_directorio_de_salida_existente(self) -> None:
        with tempfile.TemporaryDirectory(prefix="matrix-adaptador-") as temporal:
            privado = Path(temporal) / "datos_privados"
            privado.mkdir()
            entrada = privado / "entrada.json"
            entrada.write_text("[]", encoding="utf-8")
            salida = privado / "existente"
            salida.mkdir()
            marcador = salida / "marcador.txt"
            marcador.write_text("sintético", encoding="utf-8")

            with self.assertRaisesRegex(FileExistsError, "ya existe"):
                adaptar_entrada_p2.ejecutar_adaptacion(
                    entrada,
                    salida,
                    "-",
                    CAMPOS,
                )
            self.assertEqual(marcador.read_text(encoding="utf-8"), "sintético")


if __name__ == "__main__":
    unittest.main()
