"""Reintenta serialmente las fichas pendientes del lote Standard."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
PENDIENTES = RAIZ / "salidas_standard_gemini_2026-12-22" / "reintento_pendiente.jsonl"
SALIDA = RAIZ / "salidas_standard_gemini_2026-12-22"
RECUPERADAS = SALIDA / "recuperadas"
MODELO = "gemini-3.5-flash-lite"
TOPE_USD = 0.10

if str(RAIZ / "scripts") not in sys.path:
    sys.path.insert(0, str(RAIZ / "scripts"))

from catalogos import cargar_catalogo


def cargar_key() -> str:
    ruta = RAIZ / ".env"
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


def validar(texto: str, catalogo_motivos: dict[str, Any], catalogo_causas: dict[str, Any]) -> tuple[bool, str]:
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError as error:
        return False, f"JSON inválido: línea {error.lineno}, columna {error.colno}"
    if not isinstance(datos, dict):
        return False, "La respuesta no es un objeto JSON."
    obligatorios = {
        "motivo_id", "causa_id", "acciones", "resultado",
        "repuestos_usados", "repuestos_recomendados", "pendiente",
        "tiempo_sitio", "evidencias",
    }
    faltantes = sorted(obligatorios - set(datos))
    if faltantes:
        return False, "Faltan campos: " + ", ".join(faltantes)
    motivos = {item["id"] for item in catalogo_motivos["motivos"]}
    causas = {item["id"] for item in catalogo_causas["items"]}
    motivo = str(datos["motivo_id"]).strip()
    causa = str(datos["causa_id"]).strip()
    if motivo not in motivos | {"otro", "no registrado"}:
        return False, "motivo_id no pertenece al catálogo."
    if causa not in causas | {"no registrado"}:
        return False, "causa_id no pertenece al catálogo."
    evidencias = datos["evidencias"]
    if not isinstance(evidencias, dict):
        return False, "evidencias no es un objeto."
    for campo in obligatorios - {"evidencias"}:
        valor = datos[campo]
        if not isinstance(valor, str):
            return False, f"{campo} no es texto."
        if valor != "no registrado":
            cita = str(evidencias.get(campo, "")).strip()
            if not cita or not re.search(r"R-[A-Za-z0-9][A-Za-z0-9-]*", cita):
                return False, f"cita inválida en evidencias.{campo}"
    return True, "OK"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limite-usd", type=float, default=TOPE_USD)
    parser.add_argument("--timeout", type=int, default=45)
    opciones = parser.parse_args()

    key = cargar_key()
    if not key:
        print("Error: falta GEMINI_API_KEY.", file=sys.stderr)
        return 1
    if not PENDIENTES.is_file():
        print("Error: no existe reintento_pendiente.jsonl.", file=sys.stderr)
        return 1

    solicitudes = []
    ids = set()
    for linea in PENDIENTES.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        solicitud = json.loads(linea)
        rid = str(solicitud["key"])
        if rid not in ids:
            ids.add(rid)
            solicitudes.append(solicitud)

    RECUPERADAS.mkdir(parents=True, exist_ok=True)
    catalogo_motivos = cargar_catalogo(RAIZ / "config/catalogos/motivos.json")
    catalogo_causas = json.loads(
        (RAIZ / "config/catalogos/causas.json").read_text(encoding="utf-8")
    )

    checkpoint_path = SALIDA / "reintento_checkpoint.json"
    checkpoint = {
        "model": MODELO,
        "workers": 1,
        "limit_usd": opciones.limite_usd,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "reports": {},
        "cost_usd": 0.0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_429": 0,
        "non429_consecutive": 0,
    }
    if checkpoint_path.is_file():
        anterior = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        checkpoint["cost_usd"] = float(anterior.get("cost_usd", 0.0))
        checkpoint["input_tokens"] = int(anterior.get("input_tokens", 0))
        checkpoint["output_tokens"] = int(anterior.get("output_tokens", 0))
        checkpoint["total_429"] = int(anterior.get("total_429", 0))
        checkpoint["reports"] = anterior.get("reports", {})

    start = time.monotonic()
    recuperadas = set()
    aun_pendientes = []

    for solicitud in solicitudes:
        rid = str(solicitud["key"])
        if checkpoint["reports"].get(rid, {}).get("status") == "success":
            recuperadas.add(rid)
            continue

        if checkpoint["cost_usd"] > opciones.limite_usd:
            checkpoint["stop_reason"] = "cost_limit"
            aun_pendientes.append(solicitud)
            continue
        if checkpoint["non429_consecutive"] >= 3:
            checkpoint["stop_reason"] = "3_consecutive_non429"
            aun_pendientes.append(solicitud)
            continue

        status = "pending"
        razon = ""
        costo = 0.0
        entrada = 0
        salida = 0
        texto = ""
        success = False

        for retry429 in range(5):
            request = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent",
                data=json.dumps(solicitud["request"], ensure_ascii=False).encode("utf-8"),
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=opciones.timeout) as respuesta:
                    data = json.loads(respuesta.read().decode("utf-8"))
                candidatos = data.get("candidates") or []
                if not candidatos:
                    status = "error"
                    razon = "respuesta sin candidatos"
                    checkpoint["non429_consecutive"] += 1
                    break
                partes = (candidatos[0].get("content") or {}).get("parts") or []
                texto = "".join(
                    str(parte.get("text", ""))
                    for parte in partes
                    if isinstance(parte, dict)
                ).strip()
                usage = data.get("usageMetadata") or {}
                entrada = int(usage.get("promptTokenCount", 0))
                salida = int(usage.get("candidatesTokenCount", 0))
                costo = entrada / 1_000_000 * 0.30 + salida / 1_000_000 * 2.50

                checkpoint["cost_usd"] = round(checkpoint["cost_usd"] + costo, 8)
                checkpoint["input_tokens"] += entrada
                checkpoint["output_tokens"] += salida
                success, razon = validar(texto, catalogo_motivos, catalogo_causas)
                status = "success" if success else "invalid"
                checkpoint["non429_consecutive"] = 0
                break
            except urllib.error.HTTPError as error:
                if error.code == 429:
                    checkpoint["total_429"] += 1
                    retry_after = error.headers.get("Retry-After")
                    if retry_after:
                        try:
                            delay = float(retry_after)
                        except ValueError:
                            delay = 5.0 * (2 ** retry429)
                    else:
                        delay = min(60.0, 5.0 * (2 ** retry429) * (0.75 + random.random() * 0.5))
                    razon = "HTTP 429"
                    if retry429 == 4:
                        status = "pending"
                        break
                    time.sleep(delay)
                    continue
                status = "error"
                razon = f"HTTP {error.code}"
                checkpoint["non429_consecutive"] += 1
                break
            except (urllib.error.URLError, TimeoutError):
                status = "error"
                razon = "timeout_or_connection"
                checkpoint["non429_consecutive"] += 1
                break

        if success:
            recuperadas.add(rid)
            data_guardada = json.loads(texto)
            (RECUPERADAS / f"{rid}.json").write_text(
                json.dumps({"reporte": rid, "data": data_guardada}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        else:
            aun_pendientes.append(solicitud)

        checkpoint["reports"][rid] = {
            "status": status,
            "reason": razon,
            "input_tokens": entrada,
            "output_tokens": salida,
            "cost_usd": round(costo, 8),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        guardar_json(checkpoint_path, checkpoint)

        if checkpoint["cost_usd"] > opciones.limite_usd:
            checkpoint["stop_reason"] = "cost_limit"
            for restante in solicitudes:
                if str(restante["key"]) not in recuperadas:
                    if not any(str(p["key"]) == str(restante["key"]) for p in aun_pendientes):
                        aun_pendientes.append(restante)
            break
        if checkpoint["non429_consecutive"] >= 3:
            checkpoint["stop_reason"] = "3_consecutive_non429"
            for restante in solicitudes:
                if str(restante["key"]) not in recuperadas:
                    if not any(str(p["key"]) == str(restante["key"]) for p in aun_pendientes):
                        aun_pendientes.append(restante)
            break

        if status == "success":
            time.sleep(2.5)

    PENDIENTES.write_text(
        "".join(json.dumps(solicitud, ensure_ascii=False) + "\n" for solicitud in aun_pendientes),
        encoding="utf-8",
    )

    elapsed = time.monotonic() - start
    checkpoint["finished_at"] = datetime.now(timezone.utc).isoformat()
    checkpoint["elapsed_seconds"] = round(elapsed, 3)
    checkpoint["recuperadas"] = len(recuperadas)
    checkpoint["aun_pendientes"] = len(aun_pendientes)
    guardar_json(checkpoint_path, checkpoint)

    print(
        f"total_reintentadas={len(ids)} "
        f"recuperadas_json_valido={len(recuperadas)} "
        f"aun_pendientes={len(aun_pendientes)} "
        f"total_429_encontrados={checkpoint['total_429']} "
        f"tokens_entrada={checkpoint['input_tokens']} "
        f"tokens_salida={checkpoint['output_tokens']} "
        f"costo_real_usd={checkpoint['cost_usd']:.8f} "
        f"tiempo_total={elapsed:.3f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
