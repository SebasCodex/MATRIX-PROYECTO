import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ENV_PATH = ROOT_DIR / ".env"
CATALOGOS_DIR = ROOT_DIR / "config" / "catalogos"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.modelos import ClienteModelos, ErrorModelo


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
    ruta = ROOT_DIR / "wiki-gemini"
    if ruta.is_dir():
        paginas = []
        for pagina in sorted(ruta.glob("*.md")):
            texto = pagina.read_text(encoding="utf-8", errors="ignore")
            paginas.append({
                "nombre": pagina.name,
                "contenido": texto,
                "ruta_relativa": f"wiki-gemini/{pagina.name}",
            })
        wikis.append({"carpeta": "wiki-gemini", "total": len(paginas), "paginas": paginas})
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


PALABRAS_VACIAS = {
    "a", "al", "aparece", "como", "con", "cuando", "cual", "cuales",
    "de", "del", "el", "en", "esta", "este", "la", "las", "los",
    "o", "por", "que", "se", "si", "sus", "una", "uno", "un",
    "y", "que",
}

SINONIMOS_MATRIZ = {
    "franja": ["franja", "banding", "linea blanca", "raya", "rayas"],
    "franjas": ["franja", "banding", "linea blanca", "raya", "rayas"],
    "blanca": ["blanca", "banding", "linea blanca", "raya", "rayas"],
    "blanco": ["blanco", "banding", "linea blanca", "raya", "rayas"],
    "banding": ["banding", "franja", "linea blanca", "raya", "rayas"],
    "dtf": ["dtf", "ploter dtf", "dtf 2h", "impresora dtf"],
    "cabezal": ["cabezal", "cabezal tapado", "obstruccion"],
    "impresion": ["impresion", "fallo impresion", "problema impresion"],
}


def normalizar_texto_busqueda(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return " ".join(texto.split())


def _extraer_frases(pregunta: str) -> list[str]:
    normalizada = normalizar_texto_busqueda(pregunta)
    palabras = normalizada.split()
    frases = []
    for palabra in palabras:
        if len(palabra) >= 3 and palabra not in PALABRAS_VACIAS:
            for sinonimo in SINONIMOS_MATRIZ.get(palabra, [palabra]):
                frase = normalizar_texto_busqueda(sinonimo)
                if frase and frase not in frases:
                    frases.append(frase)
    return frases


def buscar_fuentes_relevantes(pregunta: str, limite: int = 8) -> list[dict]:
    resultados = []
    id_requerido = re.search(r"\bR-[A-Za-z0-9_-]+\b", pregunta.upper())
    frases = _extraer_frases(pregunta)

    if SUPABASE_URL and SUPABASE_KEY:
        try:
            filas, _ = supabase_get("select=*&limit=2000")
            for fila in filas:
                campo_id = detectar_campo_id(fila)
                rid = str(fila.get(campo_id, "")).strip()
                if not re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9_-]*", rid):
                    continue
                texto = extraer_texto_reporte(fila)
                texto_normalizado = normalizar_texto_busqueda(texto)
                coincidencias = sum(
                    1 for frase in frases
                    if frase in texto_normalizado
                )
                puntuacion = coincidencias
                puntuacion += texto_normalizado.count("franja blanca") * 3
                puntuacion += texto_normalizado.count("banding") * 3
                puntuacion += texto_normalizado.count("linea blanca") * 2
                if id_requerido and rid.upper() == id_requerido.group(0):
                    puntuacion += 100
                if puntuacion > 0:
                    resultados.append({
                        "id": rid,
                        "tipo": "reporte",
                        "texto": texto.strip()[:6000],
                        "puntaje": puntuacion,
                    })
        except Exception:
            pass

    wiki = ROOT_DIR / "wiki-gemini"
    if wiki.is_dir():
        for ruta in sorted(wiki.glob("*.md")):
            texto = ruta.read_text(encoding="utf-8", errors="ignore").strip()
            texto_normalizado = normalizar_texto_busqueda(texto)
            coincidencias = sum(
                1 for frase in frases
                if frase in texto_normalizado
            )
            puntuacion = coincidencias
            puntuacion += texto_normalizado.count("franja blanca") * 3
            puntuacion += texto_normalizado.count("banding") * 3
            puntuacion += texto_normalizado.count("linea blanca") * 2
            id_en_texto = re.search(r"\bR-[A-Za-z0-9_-]+\b", texto.upper())
            rid = id_en_texto.group(0) if id_en_texto else ruta.stem
            if puntuacion > 0:
                resultados.append({
                    "id": rid,
                    "tipo": "wiki",
                    "texto": texto[:6000],
                    "puntaje": puntuacion,
                })

    resultados.sort(key=lambda item: item["puntaje"], reverse=True)
    return resultados[:limite]


def responder_con_gemini(pregunta: str) -> dict:
    fuentes = buscar_fuentes_relevantes(pregunta)
    print(
        "[MATRIX-FRONTEND] /api/ask fragmentos="
        f"{len(fuentes)} ids={[fuente['id'] for fuente in fuentes]}"
    )
    if not fuentes:
        return {
            "respuesta": "<<no registrado>>",
            "citas": [],
            "fuentes_usadas": [],
            "fragmentos_encontrados": 0,
            "ids_encontrados": [],
        }

    fragmentos = []
    fuentes_usadas = []
    citas_disponibles = []
    for fuente in fuentes:
        rid = fuente["id"]
        if re.fullmatch(r"R-[A-Za-z0-9][A-Za-z0-9_-]*", rid):
            citas_disponibles.append(rid)
        fuentes_usadas.append(rid)
        fragmentos.append(f"[{rid}]\n{fuente['texto']}")

    sistema = (
        "Eres un asistente técnico de MATRIX. Responde únicamente en español, "
        "de forma clara y directa. Usa exclusivamente los fragmentos proporcionados."
    )
    prompt = (
        "Pregunta técnica:\n"
        f"{pregunta}\n\n"
        "Fragmentos anonimizados disponibles:\n"
        + "\n\n".join(fragmentos)
        + "\n\nInstrucciones obligatorias:\n"
        "- Cita obligatoriamente cada afirmación con el formato [R-XXXXXX]. "
        "Solo cita IDs presentes en los fragmentos.\n"
        "- No inventes datos ni completes información ausente.\n"
        "- Si la respuesta no está contenida en los fragmentos, responde exactamente "
        "<<no registrado>>.\n"
        "- No menciones nombres reales, datos personales, claves, rutas internas ni "
        "contenido privado.\n"
    )

    cliente = ClienteModelos(
        perfil="gemini",
        modo="real",
        config=ROOT_DIR / "config" / "modelos.json",
        env=ENV_PATH,
        timeout=60,
        reintentos=2,
    )
    respuesta = cliente.completar(
        prompt,
        sistema=sistema,
        max_tokens=2048,
        response_mime_type="text/plain",
    )
    texto = respuesta.texto.strip() or "<<no registrado>>"
    citas_detectadas = re.findall(r"\[R-[A-Za-z0-9_-]+\]", texto)
    citas_detectadas = [cita[1:-1] for cita in citas_detectadas]
    citas_validas = [
        rid for rid in list(dict.fromkeys(citas_detectadas))
        if rid in citas_disponibles
    ]
    return {
        "respuesta": texto,
        "citas": citas_validas,
        "fuentes_usadas": list(dict.fromkeys(fuentes_usadas)),
        "fragmentos_encontrados": len(fuentes),
        "ids_encontrados": list(dict.fromkeys(fuentes_usadas)),
    }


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
                    "ia_activa": True,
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

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/ask":
            self.send_error(404, "Ruta no encontrada")
            return

        try:
            longitud = int(self.headers.get("Content-Length", "0"))
            if longitud > 10000:
                return self._send_json(
                    {"error": "La pregunta excede el límite permitido."},
                    status=413,
                )
            cuerpo = json.loads(self.rfile.read(longitud).decode("utf-8"))
            pregunta = str(cuerpo.get("pregunta", "")).strip()
            if not pregunta:
                return self._send_json(
                    {"error": "Debes escribir una pregunta técnica."},
                    status=400,
                )
            if len(pregunta) > 3000:
                return self._send_json(
                    {"error": "La pregunta excede 3000 caracteres."},
                    status=400,
                )
            return self._send_json(responder_con_gemini(pregunta))
        except json.JSONDecodeError:
            return self._send_json(
                {"error": "El cuerpo debe ser JSON válido."},
                status=400,
            )
        except ErrorModelo as error:
            mensaje = str(error)
            if "HTTP 429" in mensaje or "quota" in mensaje.lower():
                respuesta = "Gemini rechazó la consulta por límite o cuota agotada (429)."
            elif "HTTP 503" in mensaje or "HTTP 500" in mensaje:
                respuesta = "El servicio Gemini no está disponible temporalmente (503/500)."
            elif "HTTP 401" in mensaje or "UNAUTHENTICATED" in mensaje:
                respuesta = "Las claves Gemini no son válidas o expiraron. Revise el archivo .env."
            elif "Timeout" in mensaje or "tiempo" in mensaje.lower():
                respuesta = "La consulta a Gemini excedió el tiempo de espera."
            elif "Falta GEMINI_API_KEY" in mensaje:
                respuesta = "Falta GEMINI_API_KEY en el archivo .env."
            else:
                respuesta = f"No se pudo consultar Gemini: {mensaje}"
            return self._send_json(
                {
                    "respuesta": respuesta,
                    "citas": [],
                    "fuentes_usadas": [],
                    "fragmentos_encontrados": 0,
                    "ids_encontrados": [],
                },
                status=503,
            )
        except Exception as error:
            print(f"[MATRIX-FRONTEND] Error /api/ask: {error}")
            return self._send_json(
                {
                    "respuesta": "Ocurrió un error interno al procesar la consulta.",
                    "citas": [],
                    "fuentes_usadas": [],
                    "fragmentos_encontrados": 0,
                    "ids_encontrados": [],
                },
                status=500,
            )

    def log_message(self, format, *args):
        print(f"[MATRIX-FRONTEND] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    host, port = "127.0.0.1", 8080
    print(f"Iniciando frontend_matrix en http://{host}:{port}")
    print("Modo: SOLO LECTURA | Sin llamadas a IA | Claves protegidas en backend")
    ThreadingHTTPServer((host, port), MatrixHandler).serve_forever()