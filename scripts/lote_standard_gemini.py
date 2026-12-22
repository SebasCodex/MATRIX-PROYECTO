"""Ejecuta las 1316 fichas anonimizadas con Gemini Standard y checkpoint."""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
FUENTE_JSONL = RAIZ / "salidas_batch_gemini_2026-12-22" / "lote_1316.jsonl"
SALIDA = RAIZ / "salidas_standard_gemini_2026-12-22"
MODELO = "gemini-3.5-flash-lite"
TOPE_USD = 2.00
ERRORES_CORTE = 5

OBLIGATORIOS = {
    "motivo_id",
    "causa_id",
    "acciones",
    "resultado",
    "repuestos_usados",
    "repuestos_recomendados",
    "pendiente",
    "tiempo_sitio",
    "evidencias",
}

if str(RAIZ / "scripts") not in sys.path:
    sys.path.insert(0, str(RAIZ / "scripts"))

from catalogos import cargar_catalogo


def cargar_key(ruta: Path) -> str:
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip("\"'"))
    return os.environ.get("GEMINI_API_KEY", "").strip()


def guardar_json(path: Path, data: dict[str, Any]) -> None:
    temporal = path.with_suffix(path.suffix + ".tmp")
    temporal.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(path)


def validar_resultado(texto: str, catalogo_motivos: dict[str, Any], catalogo_causas: dict[str, Any]) -> tuple[bool, str]:
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError as error:
        return False, f"JSON inválido: línea {error.lineno}, columna {error.colno}"
    if not isinstance(datos, dict):
        return False, "La respuesta no es un objeto JSON."
    faltantes = sorted(OBLIGATORIOS - set(datos))
    if faltantes:
        return False, "Faltan campos: " + ", ".join(faltantes)
    motivo = str(datos["motivo_id"]).strip()
    causa = str(datos["causa_id"]).strip()
    motivos = {item["id"] for item in catalogo_motivos["motivos"]}
    causas = {item["id"] for item in catalogo_causas["items"]}
    if motivo not in motivos | {"otro", "no registrado"}:
        return False, "motivo_id no pertenece al catálogo."
    if causa not in causas | {"no registrado"}:
        return False, "causa_id no pertenece al catálogo."
    if not isinstance(datos["evidencias"], dict):
        return False, "evidencias no es un objeto."
    for campo in OBLIGATORIOS - {"evidencias"}:
        if not isinstance(datos[campo], str):
            return False, f"{campo} no es texto."
    for campo in OBLIGATORIOS - {"evidencias"}:
        if datos[campo] != "no registrado" and campo in datos["evidencias"]:
            evidencia = str(datos["evidencias"][campo]).strip()
            if evidencia and not (evidencia == "no registrado" or "R-" in evidencia):
                return False, f"cita inválida en evidencias.{campo}"
    return True, "OK"


def llamada_standard(
    solicitud: dict[str, Any],
    key: str,
    timeout: int = 45,
) -> tuple[str, int, int, float, str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
    ultimo_error = ""
    for intento in range(4):
        req = urllib.request.Request(
            url,
            data=json.dumps(solicitud["request"], ensure_ascii=False).encode("utf-8"),
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            method="POST",
        )
        inicio = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as respuesta:
                datos = json.loads(respuesta.read().decode("utf-8"))
            candidatos = datos.get("candidates") or []
            if not candidatos:
                return "", 0, 0, 0.0, "respuesta sin candidatos"
            partes = (candidatos[0].get("content") or {}).get("parts") or []
            texto = "".join(
                str(parte.get("text", ""))
                for parte in partes
                if isinstance(parte, dict)
            ).strip()
            usage = datos.get("usageMetadata") or {}
            entrada = int(usage.get("promptTokenCount", 0))
            salida = int(usage.get("candidatesTokenCount", 0))
            costo = entrada / 1_000_000 * 0.30 + salida / 1_000_000 * 2.50
            return texto, entrada, salida, costo, ""
        except urllib.error.HTTPError as error:
            ultimo_error = f"HTTP {error.code}"
            if error.code not in {429, 500, 502, 503, 504} or intento == 3:
                return "", 0, 0, 0.0, ultimo_error
        except (urllib.error.URLError, TimeoutError):
            ultimo_error = "timeout_or_connection"
            if intento == 3:
                return "", 0, 0, 0.0, ultimo_error
        time.sleep(1 * (2 ** intento))
    return "", 0, 0, 0.0, ultimo_error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--limite-usd", type=float, default=TOPE_USD)
    opciones = parser.parse_args()
    if not 3 <= opciones.workers <= 5:
        print("Error: workers debe estar entre 3 y 5.", file=sys.stderr)
        return 1

    key = cargar_key(RAIZ / ".env")
    if not key:
        print("Error: falta GEMINI_API_KEY.", file=sys.stderr)
        return 1

    if not FUENTE_JSONL.is_file():
        print("Error: no existe el JSONL preparado.", file=sys.stderr)
        return 1

    solicitudes: list[dict[str, Any]] = []
    ids: list[str] = []
    with FUENTE_JSONL.open("r", encoding="utf-8") as archivo:
        for linea in archivo:
            solicitud = json.loads(linea)
            solicitudes.append(solicitud)
            ids.append(str(solicitud["key"]))
    if len(solicitudes) != 1316 or len(set(ids)) != 1316:
        print("Error: el JSONL no contiene exactamente 1316 IDs únicos.", file=sys.stderr)
        return 1

    SALIDA.mkdir(parents=True, exist_ok=True)
    checkpoint_path = SALIDA / "checkpoint.json"
    if checkpoint_path.is_file():
        checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    else:
        checkpoint = {
            "model": MODELO,
            "limit_usd": opciones.limite_usd,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "reports": {},
        }
    checkpoint.setdefault("reports", {})

    catalogo_motivos = cargar_catalogo(RAIZ / "config/catalogos/motivos.json")
    catalogo_causas = json.loads(
        (RAIZ / "config/catalogos/causas.json").read_text(encoding="utf-8")
    )

    pendientes = [
        solicitud
        for solicitud in solicitudes
        if checkpoint["reports"].get(str(solicitud["key"]), {}).get("status") != "success"
    ]

    lock = threading.Lock()
    cost_acc = float(checkpoint.get("cost_usd", 0.0))
    input_acc = int(checkpoint.get("input_tokens", 0))
    output_acc = int(checkpoint.get("output_tokens", 0))
    consecutive_errors = 0
    processed = set(
        rid for rid, row in checkpoint["reports"].items()
        if row.get("status") in {"success", "invalid"}
    )
    start = time.monotonic()
    reintentos: list[dict[str, Any]] = []

    def ejecutar(solicitud: dict[str, Any]) -> dict[str, Any]:
        nonlocal cost_acc, input_acc, output_acc, consecutive_errors
        rid = str(solicitud["key"])
        texto, entrada, salida, costo, error = llamada_standard(
            solicitud,
            key,
            timeout=opciones.timeout,
        )
        valido = False
        razon = error
        datos = None
        if not error:
            valido, razon = validar_resultado(texto, catalogo_motivos, catalogo_causas)
            if valido:
                datos = json.loads(texto)

        with lock:
            cost_acc += costo
            input_acc += entrada
            output_acc += salida
            if valido:
                status = "success"
                consecutive_errors = 0
            elif error:
                status = "error"
                consecutive_errors += 1
            else:
                status = "invalid"
                consecutive_errors = 0
            processed.add(rid)
            checkpoint["reports"][rid] = {
                "status": status,
                "attempts": int(checkpoint["reports"].get(rid, {}).get("attempts", 0)) + 1,
                "reason": razon,
                "input_tokens": entrada,
                "output_tokens": salida,
                "cost_usd": round(costo, 8),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            checkpoint["cost_usd"] = round(cost_acc, 8)
            checkpoint["input_tokens"] = input_acc
            checkpoint["output_tokens"] = output_acc
            guardar_json(checkpoint_path, checkpoint)
            if valido:
                (SALIDA / "resultados").mkdir(parents=True, exist_ok=True)
                (SALIDA / "resultados" / f"{rid}.json").write_text(
                    json.dumps({"reporte": rid, "data": datos}, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            else:
                reintentos.append(solicitud)

        return {
            "rid": rid,
            "status": status,
            "valid": valido,
            "reason": razon,
            "input_tokens": entrada,
            "output_tokens": salida,
            "cost_usd": costo,
        }

    with ThreadPoolExecutor(max_workers=opciones.workers) as executor:
        future_to_rid = {
            executor.submit(ejecutar, solicitud): str(solicitud["key"])
            for solicitud in pendientes
        }
        for future in as_completed(future_to_rid):
            result = future.result()
            print(
                f"{result['rid']}: status={result['status']} "
                f"valid={result['valid']} cost_usd={result['cost_usd']:.8f}"
            )
            with lock:
                if cost_acc >= opciones.limite_usd:
                    checkpoint["stop_reason"] = "cost_limit"
                    guardar_json(checkpoint_path, checkpoint)
                    for f in future_to_rid:
                        f.cancel()
                    break
                if consecutive_errors >= ERRORES_CORTE:
                    checkpoint["stop_reason"] = "5_consecutive_errors"
                    guardar_json(checkpoint_path, checkpoint)
                    for f in future_to_rid:
                        f.cancel()
                    break

    reintento_path = SALIDA / "reintento_pendiente.jsonl"
    with reintento_path.open("w", encoding="utf-8", newline="\n") as archivo:
        for solicitud in reintentos:
            archivo.write(json.dumps(solicitud, ensure_ascii=False) + "\n")

    total_success = sum(
        1 for row in checkpoint["reports"].values()
        if row.get("status") == "success"
    )
    invalid_or_error = sum(
        1 for row in checkpoint["reports"].values()
        if row.get("status") in {"invalid", "error"}
    )
    elapsed = time.monotonic() - start
    checkpoint["finished_at"] = datetime.now(timezone.utc).isoformat()
    checkpoint["processed"] = len(checkpoint["reports"])
    checkpoint["json_validos"] = total_success
    checkpoint["invalidos_o_errores"] = invalid_or_error
    checkpoint["cost_usd"] = round(cost_acc, 8)
    checkpoint["input_tokens"] = input_acc
    checkpoint["output_tokens"] = output_acc
    checkpoint["elapsed_seconds"] = round(elapsed, 3)
    guardar_json(checkpoint_path, checkpoint)

    print(
        f"procesados={len(processed)} json_validos={total_success} "
        f"invalidos_o_errores={invalid_or_error} "
        f"tokens_entrada={input_acc} tokens_salida={output_acc} "
        f"costo_real_usd={cost_acc:.8f} tiempo_total={elapsed:.3f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
