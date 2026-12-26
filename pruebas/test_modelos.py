"""Pruebas del cliente Google Gemini en modo mock y de sus respuestas REST."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
import urllib.error
from io import BytesIO
from unittest.mock import patch
from pathlib import Path

from scripts.modelos import ClienteModelos, ErrorModelo, _parsear_gemini, calcular_costo, cargar_env


class PruebasModelos(unittest.TestCase):
    def test_mock_no_requiere_clave(self) -> None:
        respuesta = ClienteModelos(perfil="gemini", modo="mock").completar("hola")
        self.assertEqual(respuesta.modo, "mock")
        self.assertEqual(respuesta.texto, '{"mock": true}')
        self.assertEqual(respuesta.costo_usd, 0.0)
        self.assertEqual(respuesta.perfil, "gemini")

    def test_parsea_gemini(self) -> None:
        texto, entrada, salida = _parsear_gemini({
            "candidates": [{"content": {"parts": [{"text": "hola"}]}}],
            "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5},
        })
        self.assertEqual(texto, "hola")
        self.assertEqual((entrada, salida), (10, 5))

    def test_gemini_sin_candidatos_falla(self) -> None:
        with self.assertRaisesRegex(ErrorModelo, "no devolvió candidatos"):
            _parsear_gemini({"candidates": []})

    def test_costo_por_millon(self) -> None:
        tarifa = {"entrada_usd_por_millon_tokens": 3.0, "salida_usd_por_millon_tokens": 15.0}
        self.assertEqual(calcular_costo(1_000_000, 1_000_000, tarifa), 18.0)
        self.assertEqual(calcular_costo(500_000, 0, tarifa), 1.5)

    def test_real_sin_modelo_falla(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({"modo_real_habilitado": True, "proveedores": {
                "gemini": {"modelo_id": None, "estado": "verificado", "tarifa": {
                    "entrada_usd_por_millon_tokens": 3, "salida_usd_por_millon_tokens": 15}}
            }}), encoding="utf-8")
            cliente = ClienteModelos("gemini", "real", config, Path(temporal) / ".env")
            with self.assertRaisesRegex(ErrorModelo, "modelo_id"):
                cliente.completar("hola")

    def test_real_sin_clave_falla(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({"modo_real_habilitado": True, "proveedores": {
                "gemini": {"modelo_id": "gemini-test", "estado": "verificado", "tarifa": {
                    "entrada_usd_por_millon_tokens": 3, "salida_usd_por_millon_tokens": 15}}
            }}), encoding="utf-8")
            nombres = ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEYS")
            anteriores = {nombre: os.environ.pop(nombre, None) for nombre in nombres}
            try:
                cliente = ClienteModelos("gemini", "real", config, Path(temporal) / ".env")
                with self.assertRaisesRegex(ErrorModelo, "GEMINI_API_KEY"):
                    cliente.completar("hola")
            finally:
                for nombre, anterior in anteriores.items():
                    if anterior is not None:
                        os.environ[nombre] = anterior


    def test_llamada_real_usa_endpoint_y_formato_gemini(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({"modo_real_habilitado": True, "proveedores": {
                "gemini": {"modelo_id": "gemini-test", "estado": "verificado", "tarifa": {
                    "entrada_usd_por_millon_tokens": 1, "salida_usd_por_millon_tokens": 2}}
            }}), encoding="utf-8")
            respuesta_api = {
                "modelVersion": "gemini-test-version",
                "candidates": [{"content": {"parts": [{"text": "MATRIX OK"}]}}],
                "usageMetadata": {"promptTokenCount": 4, "candidatesTokenCount": 2},
            }
            with patch.dict(os.environ, {"GEMINI_API_KEY": "clave-prueba"}), \
                 patch("scripts.modelos.urllib.request.urlopen", return_value=BytesIO(json.dumps(respuesta_api).encode())) as llamada:
                cliente = ClienteModelos("gemini", "real", config, Path(temporal) / ".env")
                resultado = cliente.completar(
                    "hola",
                    sistema="responde",
                    max_tokens=20,
                    response_mime_type="application/json",
                )
            peticion = llamada.call_args.args[0]
            cuerpo = json.loads(peticion.data.decode("utf-8"))
            self.assertIn("/models/gemini-test:generateContent", peticion.full_url)
            self.assertEqual(peticion.get_header("X-goog-api-key"), "clave-prueba")
            self.assertEqual(cuerpo["systemInstruction"]["parts"][0]["text"], "responde")
            self.assertEqual(cuerpo["generationConfig"]["maxOutputTokens"], 20)
            self.assertEqual(
                cuerpo["generationConfig"]["responseMimeType"],
                "application/json",
            )
            self.assertEqual(resultado.texto, "MATRIX OK")
            self.assertEqual((resultado.tokens_entrada, resultado.tokens_salida), (4, 2))
            self.assertEqual(resultado.modelo, "gemini-test-version")

    def test_real_usa_bearer_con_token_oauth(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({"modo_real_habilitado": True, "proveedores": {
                "gemini": {"modelo_id": "gemini-test", "estado": "verificado", "tarifa": {
                    "entrada_usd_por_millon_tokens": 1, "salida_usd_por_millon_tokens": 2}}
            }}), encoding="utf-8")
            respuesta_api = {
                "candidates": [{"content": {"parts": [{"text": "OAuth OK"}]}}],
                "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2},
            }
            with patch.dict(os.environ, {"GEMINI_API_KEY": "ya29.oauth-test"}), patch(
                "scripts.modelos.urllib.request.urlopen",
                return_value=BytesIO(json.dumps(respuesta_api).encode())
            ) as llamada:
                cliente = ClienteModelos("gemini", "real", config, Path(temporal) / ".env")
                resultado = cliente.completar("hola")
            peticion = llamada.call_args.args[0]
            self.assertEqual(peticion.get_header("Authorization"), "Bearer ya29.oauth-test")
            self.assertIsNone(peticion.get_header("X-goog-api-key"))
            self.assertEqual(resultado.texto, "OAuth OK")

    def test_real_falla_sobre_clave_429_y_prueba_siguiente_clave(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            config = Path(temporal) / "modelos.json"
            config.write_text(json.dumps({"modo_real_habilitado": True, "proveedores": {
                "gemini": {"modelo_id": "gemini-test", "estado": "verificado", "tarifa": {
                    "entrada_usd_por_millon_tokens": 1, "salida_usd_por_millon_tokens": 2}}
            }}), encoding="utf-8")
            respuesta_api = {
                "candidates": [{"content": {"parts": [{"text": "clave alterna OK"}]}}],
                "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2},
            }
            error_429 = urllib.error.HTTPError(
                "https://generativelanguage.googleapis.com", 429, "Too Many Requests", {}, BytesIO(b"limite"))
            with patch.dict(os.environ, {
                "GEMINI_API_KEY": "clave-uno",
                "GEMINI_API_KEY_2": "clave-dos",
                "GEMINI_API_KEY_3": "",
            }), patch("scripts.modelos.time.sleep"), patch(
                "scripts.modelos.urllib.request.urlopen",
                side_effect=[error_429, BytesIO(json.dumps(respuesta_api).encode())]
            ) as llamada:
                cliente = ClienteModelos("gemini", "real", config, Path(temporal) / ".env")
                resultado = cliente.completar("hola")
            claves_usadas = [
                llamada.call_args_list[indice].args[0].get_header("X-goog-api-key")
                for indice in range(2)
            ]
            self.assertEqual(claves_usadas, ["clave-uno", "clave-dos"])
            self.assertEqual(resultado.texto, "clave alterna OK")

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
