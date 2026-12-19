"""Pruebas del catálogo T03 con reportes sintéticos."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import catalogos


class PruebasCatalogoMotivos(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalogo = catalogos.cargar_catalogo(RAIZ / "config" / "catalogos" / "motivos.json")
        cls.reportes_sinteticos = RAIZ / "pruebas" / "datos_catalogos" / "reportes_sinteticos"

    def test_normaliza_variantes_de_linea_dtf(self) -> None:
        esperado = catalogos.normalizar("DTF")
        for texto in ("Plóter DTF", "DTF 2H", "DTF 2HD"):
            with self.subTest(texto=texto):
                self.assertEqual(catalogos.normalizar(texto), esperado)

    def test_clasifica_variante_regla_similitud_y_otro(self) -> None:
        variante = catalogos.clasificar_texto("franja blanca", self.catalogo)
        self.assertEqual((variante["motivo_id"], variante["metodo"]), ("MOT-01", "variante_exacta"))

        regla = catalogos.clasificar_texto(
            "Tinta blanca no circula en el equipo",
            self.catalogo,
        )
        self.assertEqual((regla["motivo_id"], regla["metodo"]), ("MOT-17", "regla_declarativa"))

        similitud = catalogos.clasificar_texto("franja blnca", self.catalogo)
        self.assertEqual((similitud["motivo_id"], similitud["metodo"]), ("MOT-01", "similitud"))
        self.assertGreaterEqual(similitud["similitud"], self.catalogo["umbral_similitud"])

        texto_otro = "Vibración sintética sin categoría conocida"
        otro = catalogos.clasificar_texto(texto_otro, self.catalogo)
        self.assertEqual(otro["motivo_id"], "MOT-31")
        self.assertEqual(otro["texto_otro"], texto_otro)
        literal_otro = catalogos.clasificar_texto("otro", self.catalogo)
        self.assertEqual(literal_otro["metodo"], "otro")
        self.assertEqual(literal_otro["texto_otro"], "otro")

    def test_desempate_por_id_es_determinista(self) -> None:
        catalogo = {
            "version": "prueba",
            "estado": "sintético",
            "umbral_similitud": 0.7,
            "motivos": [
                {"id": "MOT-02", "nombre": "beta", "definicion": "sintética", "variantes": ["abcx"]},
                {"id": "MOT-01", "nombre": "alfa", "definicion": "sintética", "variantes": ["abcy"]},
                {"id": "MOT-03", "nombre": "otro", "definicion": "sintética", "variantes": []},
            ],
            "reglas_declarativas": [],
        }
        resultados = [
            catalogos.clasificar_texto("abcz", catalogo)["motivo_id"]
            for _ in range(5)
        ]
        self.assertEqual(resultados, ["MOT-01"] * 5)

    def test_validacion_rechaza_ids_y_variantes_repetidas(self) -> None:
        duplicado_id = copy.deepcopy(self.catalogo)
        duplicado_id["motivos"][1]["id"] = duplicado_id["motivos"][0]["id"]
        with self.assertRaisesRegex(ValueError, "ID de motivo repetido"):
            catalogos.validar_catalogo(duplicado_id)

        duplicado_variante = copy.deepcopy(self.catalogo)
        duplicado_variante["motivos"][1]["variantes"][0] = (
            duplicado_variante["motivos"][0]["variantes"][0]
        )
        with self.assertRaisesRegex(ValueError, "Variante repetida"):
            catalogos.validar_catalogo(duplicado_variante)

    def test_cobertura_y_salida_privada_sinteticas(self) -> None:
        cobertura = catalogos.calcular_cobertura(self.reportes_sinteticos, self.catalogo)
        self.assertEqual(cobertura["origen"], "sintético")
        self.assertEqual(cobertura["reportes"], 10)
        self.assertEqual(sum(cobertura["conteos"].values()), 10)
        self.assertGreater(cobertura["otro"], 0)

        with tempfile.TemporaryDirectory(prefix="matrix-t03-") as temporal:
            privado = Path(temporal) / "datos_privados"
            candidatos = privado / "candidatos.json"
            muestra = privado / "muestra.jsonl"
            clasificacion = privado / "clasificacion.jsonl"
            catalogos.generar_candidatos(self.reportes_sinteticos, self.catalogo, candidatos)
            catalogos.generar_muestra(self.reportes_sinteticos, self.catalogo, 50, muestra)
            catalogos.generar_clasificaciones(
                self.reportes_sinteticos,
                self.catalogo,
                clasificacion,
            )
            datos_candidatos = json.loads(candidatos.read_text(encoding="utf-8"))
            self.assertEqual(datos_candidatos["origen"], "sintético")
            self.assertTrue(muestra.is_file())
            self.assertEqual(len(clasificacion.read_text(encoding="utf-8").splitlines()), 10)

            exportacion = Path(temporal) / "exportacion.json"
            catalogos.exportar_catalogo(self.catalogo, exportacion)
            datos_exportados = json.loads(exportacion.read_text(encoding="utf-8"))
            self.assertEqual(datos_exportados["nota"], catalogos.NOTA_EXPORTACION)
            self.assertEqual(datos_exportados["version"], self.catalogo["version"])

            with self.assertRaisesRegex(ValueError, "solo bajo datos_privados"):
                catalogos.generar_candidatos(
                    self.reportes_sinteticos,
                    self.catalogo,
                    Path(temporal) / "expuesto.json",
                )


if __name__ == "__main__":
    unittest.main()
