"""Pruebas de catálogos base con entradas inventadas."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import catalogos


class PruebasCatalogosBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.directorio = RAIZ / "config" / "catalogos"
        cls.entradas = RAIZ / "pruebas" / "datos_catalogos_base"

    def cargar_entrada(self, tipo: str) -> dict[str, object]:
        return json.loads((self.entradas / f"{tipo}.json").read_text(encoding="utf-8"))

    def test_catalogos_cargan_y_cumplen_restricciones(self) -> None:
        causas = catalogos.cargar_catalogo_base("causas", self.directorio)
        self.assertEqual(
            {item["id"] for item in causas["items"]},
            {f"CAU-{numero:02d}" for numero in range(1, 9)},
        )

        tecnicos = catalogos.cargar_catalogo_base("tecnicos", self.directorio)
        for item in tecnicos["items"]:
            self.assertEqual(item["nombre"], item["id"])
            self.assertRegex(item["id"], r"^TEC-\d{2}$")
            self.assertIsInstance(item.get("sintetico"), bool)

        equipos = catalogos.cargar_catalogo_base("equipos", self.directorio)
        self.assertTrue(all(item["cabezales"] > 0 and item["ancho_mm"] > 0 for item in equipos["items"]))

        repuestos = catalogos.cargar_catalogo_base("repuestos", self.directorio)
        self.assertEqual(
            {item["tipo_repuesto"] for item in repuestos["items"]},
            {"consumible", "no_consumible"},
        )

    def test_variantes_conocidas_se_unifican_y_las_desconocidas_no(self) -> None:
        repuestos = catalogos.cargar_catalogo_base("repuestos", self.directorio)
        self.assertEqual(catalogos.resolver_catalogo_base("DAMPERS", repuestos), "REP-01")
        self.assertEqual(catalogos.resolver_catalogo_base("dampers DX5", repuestos), "REP-02")
        self.assertIsNone(catalogos.resolver_catalogo_base("damper DX5 extra", repuestos))

        tecnicos = catalogos.cargar_catalogo_base("tecnicos", self.directorio)
        self.assertEqual(catalogos.resolver_catalogo_base("tec 01", tecnicos), "TEC-01")
        self.assertEqual(catalogos.resolver_catalogo_base("TEC-01", tecnicos), "TEC-01")
        self.assertIsNone(catalogos.resolver_catalogo_base("técnico sin código", tecnicos))

    def test_rechaza_ids_ambiguos_y_variantes_huerfanas(self) -> None:
        repuestos = copy.deepcopy(catalogos.cargar_catalogo_base("repuestos", self.directorio))
        repuestos["items"][1]["variantes"].append("damper")
        with self.assertRaisesRegex(ValueError, "variante compartida"):
            catalogos.validar_catalogo_base("repuestos", repuestos)

        equipos = copy.deepcopy(catalogos.cargar_catalogo_base("equipos", self.directorio))
        equipos["variantes_huerfanas"] = ["modelo sin asignar"]
        with self.assertRaisesRegex(ValueError, "variantes huérfanas"):
            catalogos.validar_catalogo_base("equipos", equipos)

    def test_cobertura_por_catalogo_es_sintetica_y_cuenta_desconocidos(self) -> None:
        esperados = {
            "causas": (8, 9),
            "equipos": (3, 4),
            "tecnicos": (3, 4),
            "repuestos": (5, 6),
        }
        for tipo, (reconocidos, total) in esperados.items():
            with self.subTest(tipo=tipo):
                entrada = self.cargar_entrada(tipo)
                resultado = catalogos.calcular_cobertura_base(
                    tipo,
                    entrada["valores"],
                    catalogos.cargar_catalogo_base(tipo, self.directorio),
                    entrada["origen"],
                )
                self.assertEqual(resultado["origen"], "sintetico")
                self.assertEqual((resultado["reconocidos"], resultado["total"]), (reconocidos, total))
                self.assertEqual(resultado["sin_correspondencia"], total - reconocidos)
                self.assertEqual(len(resultado["variantes_huerfanas"]), total - reconocidos)


if __name__ == "__main__":
    unittest.main()
