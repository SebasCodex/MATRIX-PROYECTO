import json
import os
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ENV_PATH = ROOT_DIR / ".env"
CATALOGOS_DIR = ROOT_DIR / "config" / "catalogos"


def cargar_env(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


ENV = {**cargar_env(ENV_PATH), **os.environ}
SUPABASE_URL = ENV.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = (
    ENV.get("SUPABASE_SECRET_KEY")
    or ENV.get("SUPABASE_SERVICE_ROLE_KEY")
    or ENV.get("SUPABASE_KEY")
    or ENV.get("SUPABASE_ANON_KEY")
    or ""
)
TABLA_REPORTES = "reportes_matrix"


def supabase_get(query_string: str, count_exact: bool = False):
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "Faltan SUPABASE_URL o la clave de Supabase en el archivo .env."
        )
    url = f"{SUPABASE_URL}/rest/v1/{TABLA_REPORTES}?{query_string}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Accept": "application/json",
    }
    if count_exact:
        headers["Prefer"] = "count=exact"

    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        content_range = resp.headers.get("Content-Range", "")
        total = None
        if "/" in content_range:
            raw_total = content_range.split("/")[-1]
            if raw_total.isdigit():
                total = int(raw_total)
        return data, total


def detectar_campo_id(muestra: dict) -> str:
    for candidato in ("id_reporte", "codigo", "id", "reporte_id"):
        if candidato in muestra:
            val = str(muestra[candidato])
            if val.startswith("R-"):
                return candidato
    for k, v in muestra.items():
        if isinstance(v, str) and v.startswith("R-"):
            return k
    return "id"


def extraer_texto_reporte(row: dict) -> str:
    for k in (
        "contenido",
        "texto",
        "reporte",
        "descripcion",
        "detalle",
        "raw_text",
        "mensaje",
    ):
        if k in row and row[k]:
            return str(row[k])
    return json.dumps(row, ensure_ascii=False, indent=2)


def normalizar_reporte(row: dict, campo_id: str) -> dict:
    rid = str(row.get(campo_id, ""))
    texto = extraer_texto_reporte(row)
    origen = str(
        row.get("origen") or row.get("fuente") or row.get("canal") or "No especificado"
    )
    resumen = (
        (texto.replace("\n", " ").strip()[:180] + "...")
        if len(texto) > 180
        else texto.strip()
    )

    campos_organizados = {
        k: v
        for k, v in row.items()
        if v is not None and str(v).strip() != ""
    }
    return {
        "id": rid,
        "campo_id": campo_id,
        "origen": origen,
        "resumen": resumen,
        "contenido_original": texto,
        "campos": campos_organizados,
    }


def obtener_wikis_locales() -> list:
    wikis = []
    for carpeta in ("wiki-claude", "wiki-deepseek"):
        ruta = ROOT_DIR / carpeta
        if not ruta.exists():
            continue
        archivos = sorted(ruta.glob("*.md"))
        paginas = []
        for p in archivos:
            texto = p.read_text(encoding="utf-8", errors="ignore")
            paginas.append(
                {
                    "nombre": p.name,
                    "contenido": texto,
                    "ruta_relativa": f"{carpeta}/{p.name}",
                }
            )
        wikis.append({"carpeta": carpeta, "total": len(paginas), "paginas": paginas})
    return wikis


def obtener_catalogos() -> dict:
    res = {}
    if not CATALOGOS_DIR.exists():
        return res
    for p in sorted(CATALOGOS_DIR.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
            res[p.stem] = {
                "archivo": p.name,
                "cantidad": len(data) if isinstance(data, (list, dict)) else 0,
            }
        except Exception:
            res[p.stem] = {"archivo": p.name, "cantidad": 0}
    return res


class MatrixHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, filename: str, content_type: str):
        path = BASE_DIR / filename
        if not path.exists():
            self.send_error(404, "Archivo no encontrado")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/":
            return self._send_file("index.html", "text/html; charset=utf-8")
        if path == "/styles.css":
            return self._send_file("styles.css", "text/css; charset=utf-8")
        if path == "/app.js":
            return self._send_file("app.js", "application/javascript; charset=utf-8")

        if path == "/api/estado":
            return self._send_json(
                {
                    "supabase_configurado": bool(SUPABASE_URL and SUPABASE_KEY),
                    "tabla": TABLA_REPORTES,
                    "modo": "solo_lectura",
                    "ia_activa": False,
                    "catalogos": obtener_catalogos(),
                }
            )

        if path == "/api/reportes":
            try:
                page = max(1, int(qs.get("page", ["1"])[0]))
                limit = min(100, max(1, int(qs.get("limit", ["20"])[0])))
                search = qs.get("q", [""])[0].strip().lower()
                offset = (page - 1) * limit

                muestra_rows, total_raw = supabase_get(
                    "select=*&limit=20", count_exact=True
                )
                campo_id = "id"
                for r in muestra_rows:
                    cand = detectar_campo_id(r)
                    if str(r.get(cand, "")).startswith("R-"):
                        campo_id = cand
                        break

                if search:
                    todos, _ = supabase_get("select=*&limit=2000")
                    validos = [
                        normalizar_reporte(r, campo_id)
                        for r in todos
                        if str(r.get(campo_id, "")).startswith("R-")
                    ]
                    filtrados = [
                        item
                        for item in validos
                        if search in item["id"].lower()
                        or search in item["origen"].lower()
                        or search in item["contenido_original"].lower()
                    ]
                    total = len(filtrados)
                    slice_items = filtrados[offset : offset + limit]
                    return self._send_json(
                        {
                            "items": slice_items,
                            "total": total,
                            "page": page,
                            "limit": limit,
                            "campo_id": campo_id,
                        }
                    )

                query = (
                    f"select=*&{urllib.parse.quote(campo_id)}=like.R-*"
                    f"&limit={limit}&offset={offset}"
                )
                rows, total = supabase_get(query, count_exact=True)
                items = [normalizar_reporte(r, campo_id) for r in rows]
                return self._send_json(
                    {
                        "items": items,
                        "total": total if total is not None else len(items),
                        "total_tabla_bruto": total_raw,
                        "page": page,
                        "limit": limit,
                        "campo_id": campo_id,
                    }
                )
            except Exception as e:
                return self._send_json({"error": str(e)}, status=500)

        if path == "/api/wikis":
            return self._send_json({"wikis": obtener_wikis_locales()})

        self.send_error(404, "Ruta no encontrada")

    def log_message(self, format, *args):
        print(f"[MATRIX-FRONTEND] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    host, port = "127.0.0.1", 8080
    print(f"Iniciando frontend_matrix en http://{host}:{port}")
    print("Modo: SOLO LECTURA | Sin llamadas a IA | Claves protegidas en backend")
    ThreadingHTTPServer((host, port), MatrixHandler).serve_forever()