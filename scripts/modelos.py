"""Cliente REST de Google Gemini con modo mock para pruebas."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
NO_DISPONIBLE = "no disponible"


class ErrorModelo(RuntimeError):
    """Error controlado de configuración o de llamada al modelo."""


@dataclass
class RespuestaModelo:
    perfil: str
    modelo: str
    texto: str
    tokens_entrada: int
    tokens_salida: int
    costo_usd: float
    modo: str


def cargar_env(ruta: Path = Path(".env")) -> None:
    """Carga variables KEY=VALUE sin sobrescribir el entorno existente."""
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave, valor = clave.strip(), valor.strip().strip("\"'")
        if clave:
            os.environ.setdefault(clave, valor)


def cargar_config(ruta: Path = Path("config/modelos.json")) -> dict[str, Any]:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise ErrorModelo(f"No se pudo leer {ruta}: {error}") from error
    if not isinstance(datos, dict) or not isinstance(datos.get("proveedores"), dict):
        raise ErrorModelo("config/modelos.json debe contener el objeto `proveedores`.")
    return datos


def calcular_costo(tokens_entrada: int, tokens_salida: int, tarifa: dict[str, Any]) -> float:
    entrada = tarifa.get("entrada_usd_por_millon_tokens")
    salida = tarifa.get("salida_usd_por_millon_tokens")
    if not isinstance(entrada, (int, float)) or not isinstance(salida, (int, float)):
        raise ErrorModelo("La tarifa de Gemini no está verificada.")
    return round(tokens_entrada / 1_000_000 * float(entrada) + tokens_salida / 1_000_000 * float(salida), 6)


def _parsear_gemini(datos: dict[str, Any]) -> tuple[str, int, int]:
    candidatos = datos.get("candidates")
    if not isinstance(candidatos, list) or not candidatos:
        detalle = datos.get("promptFeedback", {}).get("blockReason", "")
        raise ErrorModelo(f"Gemini no devolvió candidatos. {detalle}".strip())
    contenido = candidatos[0].get("content") or {}
    partes = contenido.get("parts") or []
    texto = "\n".join(
        str(parte.get("text", "")) for parte in partes
        if isinstance(parte, dict) and parte.get("text")
    ).strip()
    if not texto:
        razon = candidatos[0].get("finishReason", "respuesta vacía")
        raise ErrorModelo(f"Gemini devolvió una respuesta vacía ({razon}).")
    uso = datos.get("usageMetadata") or {}
    return texto, int(uso.get("promptTokenCount", 0)), int(uso.get("candidatesTokenCount", 0))


class ClienteModelos:
    ultimo_llamado_real = 0.0

    def __init__(self, perfil: str = "gemini", modo: str = "mock",
                 config: Path = Path("config/modelos.json"), env: Path = Path(".env"),
                 timeout: int = 60, reintentos: int = 2,
                 mock_respuesta: str | None = None) -> None:
        if perfil != "gemini":
            raise ErrorModelo("Perfil inválido: use gemini.")
        if modo not in {"mock", "real"}:
            raise ErrorModelo("Modo inválido: use mock o real.")
        cargar_env(env)
        self.perfil, self.modo = perfil, modo
        self.config = cargar_config(config)
        self.timeout, self.reintentos = timeout, reintentos
        self.mock_respuesta = mock_respuesta or '{"mock": true}'

    @property
    def proveedor(self) -> dict[str, Any]:
        datos = self.config["proveedores"].get("gemini")
        if not isinstance(datos, dict):
            raise ErrorModelo("Falta la configuración del proveedor Gemini.")
        return datos

    @property
    def modelo(self) -> str:
        modelo = self.proveedor.get("modelo_id")
        if not isinstance(modelo, str) or not modelo.strip():
            raise ErrorModelo("gemini: `modelo_id` no configurado en config/modelos.json.")
        return modelo.strip().removeprefix("models/")

    def _clave(self) -> str:
        claves = self._claves()
        return claves[0]

    def _claves(self) -> list[str]:
        claves: list[str] = []
        for nombre in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"):
            clave = os.environ.get(nombre, "").strip()
            if clave and clave not in claves:
                claves.append(clave)
        for clave in os.environ.get("GEMINI_API_KEYS", "").split(","):
            clave = clave.strip()
            if clave and clave not in claves:
                claves.append(clave)
        if not claves:
            raise ErrorModelo("Falta GEMINI_API_KEY en el entorno o en .env.")
        return claves

    def _post(self, url: str, cabeceras: dict[str, str], cuerpo: dict[str, Any],
              claves: list[str] | None = None) -> dict[str, Any]:
        datos = json.dumps(cuerpo).encode("utf-8")
        ultimo_error: Exception | None = None
        lista_claves = claves or [cabeceras.get("x-goog-api-key", "")]
        for indice_clave, clave in enumerate(lista_claves):
            cabeceras_autenticacion = [{**cabeceras, "x-goog-api-key": clave}]
            if clave.startswith(("AQ.", "ya29.", "1//")):
                cabeceras_oauth = {
                    clave_nombre: clave_valor
                    for clave_nombre, clave_valor in cabeceras.items()
                    if clave_nombre.lower() != "x-goog-api-key"
                }
                cabeceras_oauth["Authorization"] = f"Bearer {clave}"
                if clave.startswith(("ya29.", "1//")):
                    cabeceras_autenticacion = [cabeceras_oauth]
                else:
                    cabeceras_autenticacion.append(cabeceras_oauth)
            for indice_autenticacion, cabeceras_clave in enumerate(cabeceras_autenticacion):
                for intento in range(self.reintentos + 1):
                    peticion = urllib.request.Request(url, data=datos,
                        headers={**cabeceras_clave, "Content-Type": "application/json"}, method="POST")
                    try:
                        with urllib.request.urlopen(peticion, timeout=self.timeout) as respuesta:
                            return json.loads(respuesta.read().decode("utf-8"))
                    except urllib.error.HTTPError as error:
                        detalle = error.read().decode("utf-8", errors="replace")[:500]
                        ultimo_error = ErrorModelo(f"HTTP {error.code} de Gemini: {detalle}")
                        hay_siguiente_formato = indice_autenticacion < len(cabeceras_autenticacion) - 1
                        hay_siguiente_clave = indice_clave < len(lista_claves) - 1
                        if error.code in {401, 403, 429, 500, 502, 503, 504} and (hay_siguiente_formato or hay_siguiente_clave):
                            break
                        if error.code not in {429, 500, 502, 503, 504} or intento >= self.reintentos:
                            raise ultimo_error
                        time.sleep(12 * (2 ** intento))
                    except (urllib.error.URLError, TimeoutError) as error:
                        ultimo_error = ErrorModelo(f"No se pudo conectar con Gemini: {error}")
                        if intento >= self.reintentos:
                            break
                        time.sleep(12 * (2 ** intento))
        raise ultimo_error or ErrorModelo("Error desconocido al llamar a Gemini.")

    def completar(
        self,
        prompt: str,
        sistema: str = "",
        max_tokens: int = 2048,
        response_mime_type: str = "",
    ) -> RespuestaModelo:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ErrorModelo("El prompt no puede estar vacío.")
        if max_tokens < 1:
            raise ErrorModelo("max_tokens debe ser mayor que cero.")
        if self.modo == "mock":
            return RespuestaModelo("gemini", "gemini-mock", self.mock_respuesta,
                max(1, len(prompt) // 4), max(1, len(self.mock_respuesta) // 4), 0.0, "mock")
        proveedor = self.proveedor
        if not self.config.get("modo_real_habilitado"):
            raise ErrorModelo("El modo real está deshabilitado en config/modelos.json.")
        if proveedor.get("estado") != "verificado":
            raise ErrorModelo("Gemini no está verificado y autorizado en config/modelos.json.")
        ahora = time.monotonic()
        espera = 12.0 - (ahora - ClienteModelos.ultimo_llamado_real)
        if espera > 0:
            time.sleep(espera)
        ClienteModelos.ultimo_llamado_real = time.monotonic()
        modelo, claves = self.modelo, self._claves()
        tarifa = proveedor.get("tarifa", {})
        # Verificar tarifas antes de enviar una petición potencialmente facturable.
        calcular_costo(0, 0, tarifa)
        generacion = {
            "maxOutputTokens": max_tokens,
            "temperature": 0,
        }
        if response_mime_type:
            generacion["responseMimeType"] = response_mime_type
        cuerpo: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generacion,
        }
        if sistema:
            cuerpo["systemInstruction"] = {"parts": [{"text": sistema}]}
        datos = self._post(GEMINI_URL.format(modelo=modelo),
                           {"x-goog-api-key": claves[0]}, cuerpo, claves)
        texto, entrada, salida = _parsear_gemini(datos)
        costo = calcular_costo(entrada, salida, tarifa)
        modelo_usado = datos.get("modelVersion") or modelo
        return RespuestaModelo("gemini", str(modelo_usado), texto, entrada, salida, costo, "real")


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prueba el cliente de Google Gemini.")
    parser.add_argument("--perfil", choices=("gemini",), default="gemini")
    parser.add_argument("--modo", choices=("mock", "real"), default="mock")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--sistema", default="")
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--config", type=Path, default=Path("config/modelos.json"))
    parser.add_argument("--env", type=Path, default=Path(".env"))
    opciones = parser.parse_args(argumentos)
    try:
        respuesta = ClienteModelos(opciones.perfil, opciones.modo, opciones.config, opciones.env).completar(
            opciones.prompt, sistema=opciones.sistema, max_tokens=opciones.max_tokens)
        print(json.dumps(respuesta.__dict__, ensure_ascii=False, indent=2))
    except ErrorModelo as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
