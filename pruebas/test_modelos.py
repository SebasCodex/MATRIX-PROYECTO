"""Pruebas del cliente de modelos en modo mock."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from scripts.modelos import (
    ClienteModelos,
    ErrorModelo,
    _parsear_anthropic,
    _parsear_deepseek,
    calcular_costo,
    cargar_env,
)


class PruebasModelos(unittest.TestCase):
    def test_mock_no_requiere_clave(self) -> None:
        cliente = ClienteModelos(perfil="claude", modo="mock")
        respuesta = cliente.completar("hola")
        self.assertEqual(respuesta.modo, "mock")
        self.assertEqual(respuesta.texto, '{"mock": true}')
        self.assertEqual(respuesta.costo_usd, 0.0)

    def test_costo_por_millon(self) -> None:
        tarifa = {
            "entrada_usd_por_millon_tokens": 3.0,
            "salida_usd_por_millon_tokens": 15.0,
        }
        self.assertEqual(calcular_costo(1_000_000, 1_000_000, tarifa), 18.0)
        self.assertEqual(calcular_costo(500_000, 0, tarifa), 1.5)

    def test_parsea_anthropic(self) -> None:
        texto, entrada, salida = _parsear_anthropic({
            "content": [{"type": "text", "text": "hola"}],
            "usage": {"input_tokens": 10, "output_tokens": 5},
        })
        self.assertEqual(texto, "hola")
        self.assertEqual((entrada, salida), (10, 5))

    def test_parsea_deepseek(self) -> None:
        texto, entrada, salida = _parsear_deepseek({
            "choices": [{"message": {"content": "hola"}}],
            "usage": {"prompt_tokens": 7, "completion_tokens": 3},
        })
        self.assertEqual(texto, "hola")
        self.assertEqual((entrada, salida), (7, 3))

    def test_real_sin_modelo_falla(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({
                "modo_real_habilitado": True,
                "proveedores": {
                    "claude": {
                        "modelo_id": None,
                        "estado": "verificado",
                        "tarifa": {
                            "entrada_usd_por_millon_tokens": 3,
                            "salida_usd_por_millon_tokens": 15,
                        },
                    }
                },
            }), encoding="utf-8")
            cliente = ClienteModelos(
                perfil="claude",
                modo="real",
                config=config,
                env=Path(temporal) / ".env",
            )
            with self.assertRaisesRegex(ErrorModelo, "modelo_id"):
                cliente.completar("hola")

    def test_real_sin_clave_falla(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({
                "modo_real_habilitado": True,
                "proveedores": {
                    "claude": {
                        "modelo_id": "modelo-prueba",
                        "estado": "verificado",
                        "tarifa": {
                            "entrada_usd_por_millon_tokens": 3,
                            "salida_usd_por_millon_tokens": 15,
                        },
                    }
                },
            }), encoding="utf-8")
            cliente = ClienteModelos(
                perfil="claude",
                modo="real",
                config=config,
                env=Path(temporal) / ".env",
            )
            variable = "ANTHROPIC_API_KEY"
            anterior = os.environ.pop(variable, None)
            try:
                with self.assertRaisesRegex(ErrorModelo, variable):
                    cliente.completar("hola")
            finally:
                if anterior is not None:
                    os.environ[variable] = anterior

    def test_carga_env_sin_sobrescribir(self) -> None:
        variable = "MATRIX_TEST_MODELOS"
        anterior = os.environ.pop(variable, None)
        try:
            with tempfile.TemporaryDirectory() as temporal:
                ruta = Path(temporal) / ".env"
                ruta.write_text(f"{variable}=desde_archivo\n", encoding="utf-8")
                cargar_env(ruta)
                self.assertEqual(os.environ[variable], "desde_archivo")
                os.environ[variable] = "desde_entorno"
                cargar_env(ruta)
                self.assertEqual(os.environ[variable], "desde_entorno")
        finally:
            os.environ.pop(variable, None)
            if anterior is not None:
                os.environ[variable] = anterior


if __name__ == "__main__":
    unittest.main()
