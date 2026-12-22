"""Prepara, envia, monitorea y valida un lote Batch de Gemini."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
RUTA_SOURCES = RAIZ / "fuentes"
RUTA_PRIVADA = RAIZ / "datos_privados"
RUTA_SALIDA = RAIZ / "salidas_batch_gemini_2026-12-22"
MODELO = "gemini-3.5-flash-lite"
MAX_OUTPUT_TOKENS = 1024
TOPE_ESTIMADO_USD = 1.50

if str(RAIZ / "scripts") not in sys.path:
    sys.path.insert(0, str(RAIZ / "scripts"))

from fichas_modelo import cargar_reporte, prompt_ficha, resumen_catalogo
from comun import campo_canonico


def cargar_env(ruta: Path) -> str:
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            clave = clave.strip()
            valor = valor.strip().strip("\"'")
            os.environ.setdefault(clave, valor)
    return os.environ.get("GEMINI_API_KEY", "").strip()


def post_json(url: str, key: str, body: dict[str, Any], timeout: int = 45) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {error.code}: {detalle}") from error


def get_json(url: str, key: str, timeout: int = 45) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"x-goog-api-key": key},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as respuesta:
        return json.loads(respuesta.read().decode("utf-8"))


def cargar_mapa_codigos_privados() -> list[tuple[str, str]]:
    ruta = RUTA_PRIVADA / "tabla_codigos.csv"
    if not ruta.is_file():
        return []
    with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    return [
        (fila.get("tipo", "").strip(), fila.get("valor_original", "").strip())
        for fila in filas
        if fila.get("valor_original", "").strip()
    ]


def contiene_pii(texto: str, valores_privados: list[tuple[str, str]]) -> bool:
    campos_personales = {
        "cliente", "tecnico", "contacto", "operador", "telefono",
        "correo", "direccion", "firma",
    }
    valores_personales = {
        valor.lower()
        for tipo, valor in valores_privados
        if tipo in {"cliente", "cliente_alias", "tecnico", "contacto", "correo", "telefono"}
        and len(valor.strip()) >= 4
    }
    for linea in texto.splitlines():
        etiqueta = linea.strip().lstrip("- ").split(":", 1)[0].strip("* ")
        valor = linea.split(":", 1)[1].strip() if ":" in linea else ""
        canonico = campo_canonico(etiqueta)
        if canonico not in campos_personales:
            continue
        if valor.lower() in valores_personales:
            return True
        if canonico in {"correo", "telefono"}:
            if re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", valor, re.I):
                return True
            digitos = "".join(caracter for caracter in valor if caracter.isdigit())
            if canonico == "telefono" and 8 <= len(digitos) <= 15:
                return True
    return False


def extraer_citas(texto: str) -> set[str]:
    return set(re.findall(r"\[?(R-[A-Za-z0-9][A-Za-z0-9-]*)\]?", texto))


def subir_jsonl(ruta: Path, key: str) -> str:
    tamano = ruta.stat().st_size
    metadata = json.dumps({
        "file": {
            "display_name": "MATRIX-1316-2026-12-22",
            "mime_type": "application/jsonl",
        }
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/upload/v1beta/files",
        data=metadata,
        headers={
            "x-goog-api-key": key,
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            "X-Goog-Upload-Header-Content-Length": str(tamano),
            "X-Goog-Upload-Header-Content-Type": "application/jsonl",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as respuesta:
            upload_url = respuesta.headers.get("x-goog-upload-url")
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {error.code}: {detalle}") from error
    if not upload_url:
        raise RuntimeError("Google no devolvió una URL de carga.")

    datos = ruta.read_bytes()
    req = urllib.request.Request(
        upload_url,
        data=datos,
        headers={
            "x-goog-api-key": key,
            "Content-Length": str(tamano),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize",
            "Content-Type": "application/jsonl",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as respuesta:
            archivo = json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {error.code}: {detalle}") from error
    nombre = (archivo.get("file") or {}).get("name", "")
    if not nombre:
        raise RuntimeError("La carga JSONL no devolvió el nombre del archivo.")
    return nombre


def crear_batch(nombre_archivo: str, key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:batchGenerateContent"
    body = {
        "batch": {
            "display_name": "MATRIX-1316-2026-12-22",
            "input_config": {"file_name": nombre_archivo},
        }
    }
    respuesta = post_json(url, key, body)
    nombre = respuesta.get("name", "")
    if not nombre:
        raise RuntimeError("BatchGenerateContent no devolvió un batch_id.")
    return nombre


def esperar_archivo_activo(nombre_archivo: str, key: str, timeout: int = 300) -> None:
    inicio = time.monotonic()
    while time.monotonic() - inicio < timeout:
        archivo = get_json(
            f"https://generativelanguage.googleapis.com/v1beta/{nombre_archivo}",
            key,
        )
        estado = archivo.get("state", "")
        print(f"Archivo entrada: estado={estado}")
        if estado == "ACTIVE":
            return
        if estado == "FAILED":
            raise RuntimeError("El archivo de entrada terminó en estado FAILED.")
        time.sleep(10)
    raise RuntimeError("El archivo de entrada no quedó ACTIVE antes del timeout.")


def estado_batch(nombre: str, key: str) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/{nombre}"
    return get_json(url, key)


def preparar_jsonl(ruta_salida: Path) -> tuple[Path, int, float, dict[str, Any]]:
    ruta_salida.mkdir(parents=True, exist_ok=True)
    rutas = sorted(RUTA_SOURCES.glob("R-*.md"))
    rutas = [
        ruta for ruta in rutas
        if re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9-]*\.md", ruta.name)
    ]
    if len(rutas) != 1316:
        raise RuntimeError(f"Se encontraron {len(rutas)} fuentes anonimizadas; se requieren 1316.")

    ids = [ruta.stem for ruta in rutas]
    if len(ids) != len(set(ids)):
        raise RuntimeError("Se encontraron IDs duplicados en las fuentes.")

    motivos_txt = resumen_catalogo(RAIZ / "config/catalogos/motivos.json", "motivos")
    causas_txt = resumen_catalogo(RAIZ / "config/catalogos/causas.json", "items")
    valores_privados = cargar_mapa_codigos_privados()
    sistema = "Sos un analista técnico. Respondés únicamente un objeto JSON válido con motivo_id, causa_id, acciones, resultado, repuestos_usados, repuestos_recomendados, pendiente, tiempo_sitio y evidencias. No inventés datos."

    jsonl = ruta_salida / "lote_1316.jsonl"
    pii = 0
    entrada_estimada = 1095.90
    salida_estimada = 309.40
    with jsonl.open("w", encoding="utf-8", newline="\n") as archivo:
        for ruta in rutas:
            _, contenido = cargar_reporte(ruta)
            if contiene_pii(contenido, valores_privados):
                pii += 1
            solicitud = {
                "key": ruta.stem,
                "request": {
                    "systemInstruction": {
                        "parts": [{"text": sistema}],
                    },
                    "contents": [
                        {
                            "role": "user",
                            "parts": [
                                {"text": prompt_ficha(contenido, motivos_txt, causas_txt)},
                            ],
                        }
                    ],
                    "generationConfig": {
                        "maxOutputTokens": MAX_OUTPUT_TOKENS,
                        "temperature": 0,
                        "responseMimeType": "application/json",
                    },
                },
            }
            archivo.write(json.dumps(solicitud, ensure_ascii=False) + "\n")

    lineas = sum(1 for _ in jsonl.open("r", encoding="utf-8"))
    costo = 1316 * (
        entrada_estimada / 1_000_000 * 0.15
        + salida_estimada / 1_000_000 * 1.25
    )
    if pii:
        raise RuntimeError("Se detectaron posibles PII en claro en el JSONL.")
    if lineas != 1316:
        raise RuntimeError(f"El JSONL tiene {lineas} líneas; se requieren 1316.")
    resumen = {
        "model": MODELO,
        "line_count": lineas,
        "duplicate_ids": 0,
        "pii_detected": pii,
        "estimated_input_tokens": entrada_estimada,
        "estimated_output_tokens": salida_estimada,
        "estimated_batch_cost_usd": round(costo, 8),
    }
    (ruta_salida / "preparacion.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return jsonl, lineas, costo, resumen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--poll-seconds", type=int, default=30)
    parser.add_argument("--poll-timeout", type=int, default=600)
    parser.add_argument(
        "--preparar-only",
        action="store_true",
        help="Solo prepara y valida el JSONL; no crea ni envía el Batch.",
    )
    opciones = parser.parse_args()

    key = cargar_env(RAIZ / ".env")
    if not key:
        print("Error: falta GEMINI_API_KEY.", file=sys.stderr)
        return 1

    ruta_salida = RUTA_SALIDA
    try:
        _, lineas, costo, resumen = preparar_jsonl(ruta_salida)
        print(f"JSONL: líneas={lineas}; IDs duplicados=0; PII claro=0")
        print(
            "Costo estimado Batch: "
            f"USD {costo:.6f} "
            f"(entrada~{resumen['estimated_input_tokens']:.2f}/ficha, "
            f"salida~{resumen['estimated_output_tokens']:.2f}/ficha)"
        )
        if costo > TOPE_ESTIMADO_USD:
            print(
                f"DETENIDO: costo estimado USD {costo:.6f} supera "
                f"el tope USD {TOPE_ESTIMADO_USD:.2f}.",
                file=sys.stderr,
            )
            return 2
        if opciones.preparar_only:
            return 0

        checkpoint = ruta_salida / "checkpoint.json"
        estado = {
            "model": MODELO,
            "batch_id": "",
            "state": "PENDING_UPLOAD",
            "reports": {
                ruta.stem: {"status": "pending", "attempts": 0}
                for ruta in sorted(RUTA_SOURCES.glob("R-*.md"))
            },
        }
        if checkpoint.is_file():
            estado = json.loads(checkpoint.read_text(encoding="utf-8"))

        nombre_archivo = estado.get("input_file", "")
        if not nombre_archivo:
            nombre_archivo = subir_jsonl(ruta_salida / "lote_1316.jsonl", key)
            estado["input_file"] = nombre_archivo
        checkpoint.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
        esperar_archivo_activo(nombre_archivo, key)

        if estado.get("batch_id"):
            batch_id = estado["batch_id"]
        else:
            batch_id = crear_batch(nombre_archivo, key)
            estado["batch_id"] = batch_id
            estado["state"] = "PENDING"
            estado["started_at"] = datetime.now(timezone.utc).isoformat()
            checkpoint.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Batch enviado: batch_id={batch_id}")

        inicio = time.monotonic()
        while time.monotonic() - inicio < opciones.poll_timeout:
            lote = estado_batch(batch_id, key)
            estado_api = lote.get("metadata", {}).get("state") or lote.get("state") or "UNKNOWN"
            estado["state"] = estado_api
            estado["last_polled_at"] = datetime.now(timezone.utc).isoformat()
            estado["batch_stats"] = lote.get("batchStats") or lote.get("metadata", {}).get("batchStats", {})
            checkpoint.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Batch estado={estado_api}")
            if estado_api in {"BATCH_STATE_SUCCEEDED", "JOB_STATE_SUCCEEDED"}:
                (ruta_salida / "estado_batch.json").write_text(
                    json.dumps(lote, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                break
            if estado_api in {
                "BATCH_STATE_FAILED",
                "BATCH_STATE_CANCELLED",
                "BATCH_STATE_EXPIRED",
                "JOB_STATE_FAILED",
                "JOB_STATE_CANCELLED",
                "JOB_STATE_EXPIRED",
            }:
                print("Batch terminó sin éxito.", file=sys.stderr)
                return 3
            time.sleep(opciones.poll_seconds)
        else:
            print("Batch sigue RUNNING/PENDING; se conserva el checkpoint sin abortar.")
            return 0

        output = lote.get("response", {}).get("output") or lote.get("output") or {}
        output_file = output.get("responsesFile") or lote.get("metadata", {}).get("responsesFile")
        if not output_file:
            raise RuntimeError("El Batch terminó pero no devolvió responsesFile.")

        file_info = get_json(
            f"https://generativelanguage.googleapis.com/v1beta/{output_file}",
            key,
        )
        download_url = file_info.get("downloadUri")
        if not download_url:
            raise RuntimeError("El archivo de resultados no tiene downloadUri.")
        req = urllib.request.Request(download_url, headers={"x-goog-api-key": key})
        with urllib.request.urlopen(req, timeout=300) as respuesta:
            contenido = respuesta.read()
        resultados_dir = ruta_salida / "resultados"
        resultados_dir.mkdir(parents=True, exist_ok=True)
        (resultados_dir / "respuestas.jsonl").write_bytes(contenido)

        catalogo_motivos = json.loads((RAIZ / "config/catalogos/motivos.json").read_text(encoding="utf-8"))
        ids_motivo = {item["id"] for item in catalogo_motivos["motivos"]}
        catalogo_causas = json.loads((RAIZ / "config/catalogos/causas.json").read_text(encoding="utf-8"))
        ids_causa = {item["id"] for item in catalogo_causas["items"]}
        requeridos = {
            "motivo_id", "causa_id", "acciones", "resultado",
            "repuestos_usados", "repuestos_recomendados", "pendiente",
            "tiempo_sitio", "evidencias",
        }
        pendientes = []
        exitosos = 0
        invalidos = 0
        entradas_totales = 0
        salidas_totales = 0
        for linea in contenido.decode("utf-8").splitlines():
            if not linea.strip():
                continue
            item = json.loads(linea)
            rid = item.get("key") or item.get("metadata", {}).get("key") or ""
            if not rid:
                rid = "desconocido"
            error = item.get("error")
            response = item.get("response") or {}
            usage = response.get("usageMetadata") or {}
            entradas_totales += int(usage.get("promptTokenCount", 0))
            salidas_totales += int(usage.get("candidatesTokenCount", 0))
            valido = error is None
            texto = ""
            if valido:
                candidatos = response.get("candidates") or []
                if candidatos:
                    partes = (candidatos[0].get("content") or {}).get("parts") or []
                    texto = "".join(
                        str(parte.get("text", ""))
                        for parte in partes
                        if isinstance(parte, dict)
                    ).strip()
                try:
                    datos = json.loads(texto)
                    if not isinstance(datos, dict) or not requeridos.issubset(datos):
                        valido = False
                    elif datos["motivo_id"] not in ids_motivo | {"otro", "no registrado"}:
                        valido = False
                    elif datos["causa_id"] not in ids_causa | {"no registrado"}:
                        valido = False
                    elif not isinstance(datos["evidencias"], dict):
                        valido = False
                except json.JSONDecodeError:
                    valido = False
            if valido:
                exitosos += 1
                estado["reports"][rid] = {"status": "success", "attempts": 1}
                (resultados_dir / f"{rid}.json").write_text(
                    json.dumps({"reporte": rid, "data": datos}, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            else:
                invalidos += 1
                estado["reports"][rid] = {"status": "invalid", "attempts": 1}
                pendientes.append({"key": rid, "request": item})

        reintento = ruta_salida / "reintento_pendiente.jsonl"
        with reintento.open("w", encoding="utf-8", newline="\n") as archivo:
            for fila in pendientes:
                archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")
        costo_real = (
            entradas_totales / 1_000_000 * 0.15
            + salidas_totales / 1_000_000 * 1.25
        )
        estado["state"] = "SUCCEEDED_VALIDATED"
        estado["metrics"] = {
            "total": 1316,
            "success": exitosos,
            "invalid": invalidos,
            "input_tokens": entradas_totales,
            "output_tokens": salidas_totales,
            "cost_usd": round(costo_real, 8),
        }
        checkpoint.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"Validación: exitosos={exitosos}; inválidos={invalidos}; "
            f"tokens={entradas_totales}/{salidas_totales}; "
            f"costo_real=USD {costo_real:.6f}"
        )
        return 0
    except (OSError, UnicodeError, ValueError, RuntimeError, urllib.error.URLError, urllib.error.HTTPError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
