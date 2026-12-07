"""Cliente mínimo para Claude y DeepSeek con modo mock para pruebas."""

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


ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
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
        clave = clave.strip()
        valor = valor.strip().strip("\"'")
        if clave:
            os.environ.setdefault(clave, valor)


def cargar_config(ruta: Path = Path("config/modelos.json")) -> dict[str, Any]:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ErrorModelo(f"No se pudo leer {ruta}: {error}") from error
    if not isinstance(datos, dict):
        raise ErrorModelo("config/modelos.json debe ser un objeto JSON.")
    if "proveedores" not in datos or not isinstance(datos["proveedores"], dict):
        raise ErrorModelo("config/modelos.json no contiene `proveedores`.")
    return datos


def calcular_costo(
    tokens_entrada: int,
    tokens_salida: int,
    tarifa: dict[str, Any],
) -> float:
    entrada = tarifa.get("entrada_usd_por_millon_tokens")
    salida = tarifa.get("salida_usd_por_millon_tokens")
    if not isinstance(entrada, (int, float)) or not isinstance(salida, (int, float)):
        raise ErrorModelo("La tarifa del proveedor no está verificada.")
    return round(
        (tokens_entrada / 1_000_000) * float(entrada)
        + (tokens_salida / 1_000_000) * float(salida),
        6,
    )


def _parsear_anthropic(datos: dict[str, Any]) -> tuple[str, int, int]:
    bloques = datos.get("content")
    if not isinstance(bloques, list):
        raise ErrorModelo("Respuesta de Anthropic sin `content`.")
    textos = [
        bloque.get("text", "")
        for bloque in bloques
        if isinstance(bloque, dict) and bloque.get("type") == "text"
    ]
    texto = "\n".join(parte for parte in textos if parte).strip()
    if not texto:
        raise ErrorModelo("Anthropic devolvió una respuesta vacía.")
    uso = datos.get("usage") or {}
    return texto, int(uso.get("input_tokens", 0)), int(uso.get("output_tokens", 0))


def _parsear_deepseek(datos: dict[str, Any]) -> tuple[str, int, int]:
    opciones = datos.get("choices")
    if not isinstance(opciones, list) or not opciones:
        raise ErrorModelo("Respuesta de DeepSeek sin `choices`.")
    mensaje = opciones[0].get("message") or {}
    texto = str(mensaje.get("content", "")).strip()
    if not texto:
        raise ErrorModelo("DeepSeek devolvió una respuesta vacía.")
    uso = datos.get("usage") or {}
    return (
        texto,
        int(uso.get("prompt_tokens", 0)),
        int(uso.get("completion_tokens", 0)),
    )


class ClienteModelos:
    def __init__(
        self,
        perfil: str,
        modo: str = "mock",
        config: Path = Path("config/modelos.json"),
        env: Path = Path(".env"),
        timeout: int = 60,
        reintentos: int = 2,
        mock_respuesta: str | None = None,
    ) -> None:
        if perfil not in {"claude", "deepseek"}:
            raise ErrorModelo("Perfil inválido: use claude o deepseek.")
        if modo not in {"mock", "real"}:
            raise ErrorModelo("Modo inválido: use mock o real.")
        cargar_env(env)
        self.perfil = perfil
        self.modo = modo
        self.config = cargar_config(config)
        self.timeout = timeout
        self.reintentos = reintentos
        self.mock_respuesta = mock_respuesta or '{"mock": true}'

    @property
    def proveedor(self) -> dict[str, Any]:
        datos = self.config["proveedores"].get(self.perfil)
        if not isinstance(datos, dict):
            raise ErrorModelo(f"Falta la configuración del perfil {self.perfil}.")
        return datos

    @property
    def modelo(self) -> str:
        modelo = self.proveedor.get("modelo_id")
        if not isinstance(modelo, str) or not modelo.strip():
            raise ErrorModelo(
                f"{self.perfil}: `modelo_id` no configurado. Complete config/modelos.json."
            )
        return modelo.strip()

    def _clave(self) -> str:
        variable = {
            "claude": "ANTHROPIC_API_KEY",
            "deepseek": "DEEPSEEK_API_KEY",
        }[self.perfil]
        clave = os.environ.get(variable, "").strip()
        if not clave:
            raise ErrorModelo(f"Falta {variable} en el entorno o en .env.")
        return clave

    def _post(self, url: str, cabeceras: dict[str, str], cuerpo: dict[str, Any]) -> dict[str, Any]:
        datos = json.dumps(cuerpo).encode("utf-8")
        ultimo_error: Exception | None = None
        for intento in range(self.reintentos + 1):
            peticion = urllib.request.Request(
                url,
                data=datos,
                headers={**cabeceras, "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(peticion, timeout=self.timeout) as respuesta:
                    return json.loads(respuesta.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                detalle = error.read().decode("utf-8", errors="replace")[:500]
                ultimo_error = ErrorModelo(
                    f"HTTP {error.code} del proveedor: {detalle}"
                )
                if error.code not in {429, 500, 502, 503, 504} or intento >= self.reintentos:
                    break
            except (urllib.error.URLError, TimeoutError) as error:
                ultimo_error = ErrorModelo(f"No se pudo conectar con el proveedor: {error}")
                if intento >= self.reintentos:
                    break
            time.sleep(1 + intento)
        raise ultimo_error or ErrorModelo("Error desconocido al llamar al proveedor.")

    def completar(
        self,
        prompt: str,
        sistema: str = "",
        max_tokens: int = 2048,
    ) -> RespuestaModelo:
        if self.modo == "mock":
            return RespuestaModelo(
                perfil=self.perfil,
                modelo=f"{self.perfil}-mock",
                texto=self.mock_respuesta,
                tokens_entrada=max(1, len(prompt) // 4),
                tokens_salida=max(1, len(self.mock_respuesta) // 4),
                costo_usd=0.0,
                modo="mock",
            )

        proveedor = self.proveedor
        if not self.config.get("modo_real_habilitado"):
            raise ErrorModelo("El modo real está deshabilitado en config/modelos.json.")
        if proveedor.get("estado") != "verificado":
            raise ErrorModelo(
                f"{self.perfil}: el proveedor no está verificado en config/modelos.json."
            )
        modelo = self.modelo
        clave = self._clave()

        if self.perfil == "claude":
            texto, entrada, salida = _parsear_anthropic(self._post(
                ANTHROPIC_URL,
                {
                    "x-api-key": clave,
                    "anthropic-version": ANTHROPIC_VERSION,
                },
                {
                    "model": modelo,
                    "max_tokens": max_tokens,
                    "messages": [{"role": "user", "content": prompt}],
                    **({"system": sistema} if sistema else {}),
                },
            ))
        else:
            mensajes = []
            if sistema:
                mensajes.append({"role": "system", "content": sistema})
            mensajes.append({"role": "user", "content": prompt})
            texto, entrada, salida = _parsear_deepseek(self._post(
                DEEPSEEK_URL,
                {"Authorization": f"Bearer {clave}"},
                {
                    "model": modelo,
                    "messages": mensajes,
                    "max_tokens": max_tokens,
                    "temperature": 0,
                    "stream": False,
                },
            ))

        costo = calcular_costo(entrada, salida, proveedor.get("tarifa", {}))
        return RespuestaModelo(
            perfil=self.perfil,
            modelo=modelo,
            texto=texto,
            tokens_entrada=entrada,
            tokens_salida=salida,
            costo_usd=costo,
            modo="real",
        )


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prueba el cliente de modelos.")
    parser.add_argument("--perfil", choices=("claude", "deepseek"), default="claude")
    parser.add_argument("--modo", choices=("mock", "real"), default="mock")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--sistema", default="")
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--config", type=Path, default=Path("config/modelos.json"))
    parser.add_argument("--env", type=Path, default=Path(".env"))
    opciones = parser.parse_args(argumentos)

    try:
        cliente = ClienteModelos(
            perfil=opciones.perfil,
            modo=opciones.modo,
            config=opciones.config,
            env=opciones.env,
        )
        respuesta = cliente.completar(
            opciones.prompt,
            sistema=opciones.sistema,
            max_tokens=opciones.max_tokens,
        )
        print(json.dumps({
            "perfil": respuesta.perfil,
            "modelo": respuesta.modelo,
            "modo": respuesta.modo,
            "tokens_entrada": respuesta.tokens_entrada,
            "tokens_salida": respuesta.tokens_salida,
            "costo_usd": respuesta.costo_usd,
            "texto": respuesta.texto,
        }, ensure_ascii=False, indent=2))
    except ErrorModelo as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
