"""Utilidades compartidas para procesar reportes RP-TECH."""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import pandas as pd


ALIAS = {
    "reporte": [
        "numero de reporte", "número de reporte", "nro reporte", "n° reporte",
        "no reporte", "reporte", "orden de servicio", "numero de servicio",
        "número de servicio", "id reporte", "numero reporte", "codigo reporte",
        "código de reporte", "n reporte", "report id",
    ],
    "talonario": [
        "talonario", "numero de talonario", "número de talonario",
        "nro talonario", "n° talonario", "no talonario", "nro de talonario",
        "numero talonario", "folio", "nro folio", "numero de folio",
    ],
    "fecha": [
        "fecha", "fecha de servicio", "fecha del reporte", "fecha servicio",
        "fecha reporte", "fecha de atencion", "fecha de atención", "fecha atencion",
    ],
    "tipo_servicio": [
        "tipo de servicio", "tipo servicio", "modalidad", "clase de servicio",
        "servicio tipo",
    ],
    "linea": [
        "linea", "línea", "linea de maquina", "línea de máquina",
        "linea de equipo", "línea de equipo", "linea maquina",
    ],
    "tecnico": [
        "tecnico", "técnico", "tecnico responsable", "tecnico de servicio",
        "técnico responsable", "técnico de servicio", "nombre tecnico",
        "tecnico asignado", "técnico asignado",
    ],
    "cliente": [
        "cliente", "empresa", "cliente/empresa", "cliente empresa",
        "razon social", "razón social", "nombre cliente",
    ],
    "modelo": [
        "equipo", "modelo", "modelo de equipo", "equipo (modelo)",
        "equipo modelo", "marca y modelo", "maquina", "máquina",
    ],
    "serie": [
        "serie", "numero de serie", "número de serie", "n° de serie",
        "nro serie", "numero serie", "serie equipo", "serial",
    ],
    "motivo": [
        "motivo", "motivo de servicio", "motivo servicio", "motivo de visita",
        "motivo visita", "solicitud", "falla reportada", "problema reportado",
    ],
    "revision_inicial": [
        "revision inicial", "revisión inicial", "diagnostico inicial",
        "diagnóstico inicial", "inspeccion inicial", "inspección inicial",
    ],
    "procedimiento": [
        "procedimiento", "trabajo realizado", "servicio realizado",
        "acciones realizadas", "detalle del servicio", "detalle servicio",
    ],
    "conclusion": [
        "conclusion", "conclusión", "resultado", "diagnostico final",
        "diagnóstico final", "resultado servicio", "estado final",
    ],
    "recomendaciones": [
        "recomendaciones", "recomendacion", "recomendación",
        "recomendacion tecnica", "recomendaciones tecnicas",
    ],
    "causa": ["causa", "causa raiz", "causa raíz", "causa de la falla"],
    "repuestos": [
        "repuestos", "repuestos utilizados", "repuestos usados",
        "materiales", "partes utilizadas",
    ],
    "repuestos_recomendados": [
        "repuestos recomendados", "repuestos sugeridos", "cotizar repuestos",
    ],
    "pendiente": [
        "pendiente", "pendientes", "trabajo pendiente", "acciones pendientes",
    ],
    "observaciones": [
        "observaciones", "observacion", "observación", "notas", "comentarios",
    ],
    "hora_llegada": [
        "hora de llegada", "hora llegada", "llegada", "hora inicio",
        "hora de inicio", "hora ingreso", "hora de ingreso",
    ],
    "hora_salida": [
        "hora de salida", "hora salida", "salida", "hora fin",
        "hora de fin", "hora termino", "hora de termino", "hora de término",
        "hora egreso",
    ],
    "garantia": ["garantia", "garantía", "en garantia", "en garantía"],
    "facturado": [
        "facturado", "factura", "estado de facturacion", "estado de facturación",
    ],
    "telefono": [
        "telefono", "teléfono", "celular", "movil", "móvil", "telefono cliente",
    ],
    "correo": [
        "correo", "email", "e-mail", "correo electronico", "correo electrónico",
    ],
    "contacto": [
        "contacto", "persona de contacto", "nombre de contacto", "atendido por",
    ],
    "direccion": [
        "direccion", "dirección", "domicilio", "direccion del cliente",
        "dirección del cliente",
    ],
    "firma": ["firma", "firma del cliente", "firma de conformidad"],
    "carpeta": ["carpeta", "carpeta origen", "carpeta digitalizada"],
    "archivo_origen": ["archivo", "archivo origen", "archivo fuente", "pdf"],
    "estado_equipo": [
        "estado equipo", "estado del equipo", "estado de la maquina",
        "estado de la máquina", "estado maquina",
    ],
    "cabezales": ["cabezales", "cantidad de cabezales", "numero de cabezales"],
    "tinta": ["tinta", "tipo de tinta"],
    "sistema_proteccion": ["sistema proteccion", "sistema de proteccion", "sistema de protección"],
    "limpieza_equipo": ["limpieza equipo", "limpieza del equipo"],
    "ultimo_mantenimiento": ["ultimo mantenimiento", "último mantenimiento"],
    "revision_linea_ln": ["revision linea ln", "revisión línea ln"],
    "revision_linea_lt": ["revision linea lt", "revisión línea lt"],
    "revision_linea_nt": ["revision linea nt", "revisión línea nt"],
    "operador": ["operador", "nombre operador"],
    "codigo_repuesto": ["codigo repuesto", "código repuesto", "codigo de repuesto"],
    "repuestos_tipo": ["repuestos tipo", "tipo de repuesto"],
    "repuestos_descripcion": ["repuestos descripcion", "descripcion de repuestos"],
    "repuestos_cantidad": ["repuestos cantidad", "cantidad de repuestos"],
    "marcas_calidad": [
        "marcas de calidad", "marca de calidad", "alertas de calidad",
    ],
}

NOMBRES_CAMPOS = {
    "reporte": "Número de reporte",
    "talonario": "Talonario",
    "fecha": "Fecha",
    "tipo_servicio": "Tipo de servicio",
    "linea": "Línea",
    "tecnico": "Técnico",
    "cliente": "Cliente/empresa",
    "modelo": "Equipo (modelo)",
    "serie": "Serie",
    "motivo": "Motivo",
    "revision_inicial": "Revisión inicial",
    "procedimiento": "Procedimiento",
    "conclusion": "Conclusión",
    "recomendaciones": "Recomendaciones",
    "causa": "Causa",
    "repuestos": "Repuestos",
    "repuestos_recomendados": "Repuestos recomendados",
    "pendiente": "Pendiente",
    "observaciones": "Observaciones",
    "hora_llegada": "Hora de llegada",
    "hora_salida": "Hora de salida",
    "garantia": "Garantía",
    "facturado": "Facturado",
    "telefono": "Teléfono",
    "correo": "Correo electrónico",
    "contacto": "Contacto",
    "direccion": "Dirección",
    "firma": "Firma",
    "carpeta": "Carpeta",
    "archivo_origen": "Archivo origen",
    "estado_equipo": "Estado del equipo",
    "cabezales": "Cabezales",
    "tinta": "Tinta",
    "sistema_proteccion": "Sistema de protección",
    "limpieza_equipo": "Limpieza del equipo",
    "ultimo_mantenimiento": "Último mantenimiento",
    "revision_linea_ln": "Revisión línea LN",
    "revision_linea_lt": "Revisión línea LT",
    "revision_linea_nt": "Revisión línea NT",
    "operador": "Operador",
    "codigo_repuesto": "Código de repuesto",
    "repuestos_tipo": "Tipo de repuesto",
    "repuestos_descripcion": "Descripción de repuestos",
    "repuestos_cantidad": "Cantidad de repuestos",
    "marcas_calidad": "Marcas de calidad",
}

VALORES_NULL_TEXTO = {
    "null", "none", "nil", "nan", "undefined", "<null>", "(null)",
}
VACIOS = {
    "", "-", "--", "---", "n/a", "na", "n.a.", "☐", "□", *VALORES_NULL_TEXTO,
}
ANIO_FECHA_MIN = 2019
ANIO_FECHA_MAX = 2026
CLAVES_CONTENEDOR_JSON = (
    "reportes", "registros", "items", "data", "resultados", "records",
)
CAMPOS_HORA = {"hora_llegada", "hora_salida"}


def quitar_acentos(valor: str) -> str:
    return "".join(
        caracter for caracter in unicodedata.normalize("NFKD", valor)
        if not unicodedata.combining(caracter)
    )


def _clave_alias(texto_clave: str) -> str:
    sin_guion = texto_clave.replace("_", " ")
    return re.sub(r"\s+", " ", quitar_acentos(sin_guion).lower()).strip()


CAMPOS_METADATOS = {
    "id", "empresa id", "escaneo id", "origen", "estado reporte",
    "campos dudosos", "corregido por", "fecha correccion", "creado en",
    "actualizado en", "cliente id", "equipo id", "tecnico perfil id",
    "datos originales", "bloqueado", "importado en", "fotos ingreso",
    "fotos salida", "firmas digitales pad", "numero caso crm", "rptech id",
    "rptech error", "rptech enviado en", "reservado por id", "reservado por",
    "reservado en", "doble revision estado", "doble revision por",
    "doble revision coincidencia", "firma operador", "firma cliente",
}


def es_metadato(encabezado: Any) -> bool:
    """True para campos internos de RP-TECH que no son contenido del reporte."""
    return _clave_alias(str(encabezado)) in CAMPOS_METADATOS


_ALIAS_NORMALIZADOS = {
    normalizado: campo
    for campo, alias in ALIAS.items()
    for valor in [campo, *alias]
    for normalizado in [_clave_alias(valor)]
}
_COLUMNAS_LEGALES = (
    "aviso legal", "texto legal", "terminos y condiciones", "pie de pagina",
    "footer", "legal", "casilla", "checkbox",
)
_PATRON_MARCA_INLINE = re.compile(
    r"\s*\[(?:sin AM/PM|fecha imposible|hora inválida)\]\s*$",
    re.IGNORECASE,
)


def normalizar(valor: Any) -> str:
    texto_valor = "" if valor is None else str(valor)
    return re.sub(r"\s+", " ", quitar_acentos(texto_valor).lower()).strip()


def _desentrecomillar(valor: str) -> str:
    limpio = valor.strip()
    while len(limpio) >= 2 and limpio[0] == limpio[-1] and limpio[0] in {'"', "'"}:
        limpio = limpio[1:-1].strip()
    return limpio


def es_texto_null(valor: Any) -> bool:
    if not isinstance(valor, str):
        return False
    candidato = normalizar(_desentrecomillar(valor))
    return candidato in VALORES_NULL_TEXTO


def es_vacio(valor: Any) -> bool:
    if valor is None:
        return True
    if isinstance(valor, (list, tuple, set, dict)):
        if not valor:
            return True
        if isinstance(valor, dict):
            return all(es_vacio(item) for item in valor.values())
        return all(es_vacio(item) for item in valor)
    if not isinstance(valor, (str, bytes)):
        try:
            if pd.isna(valor):
                return True
        except (TypeError, ValueError):
            pass
    crudo = str(valor).strip()
    desentrecomillado = _desentrecomillar(crudo)
    if normalizar(crudo) in VACIOS or normalizar(desentrecomillado) in VACIOS:
        return True
    return bool(re.fullmatch(r"[☐□\s]+", crudo))


def limpiar_valor(valor: Any) -> str | None:
    if es_vacio(valor):
        return None
    return texto(valor)


def texto(valor: Any) -> str:
    if isinstance(valor, (datetime, date, pd.Timestamp)):
        return valor.isoformat()
    if isinstance(valor, time):
        return valor.strftime("%H:%M")
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    if isinstance(valor, (list, tuple)):
        partes = [texto(item) for item in valor if not es_vacio(item)]
        return "; ".join(partes)
    return str(valor).strip()


def quitar_marca_inline(valor: str) -> str:
    return _PATRON_MARCA_INLINE.sub("", valor).strip()


_MESES_ES = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "set": 9, "sep": 9, "oct": 10, "nov": 11, "dic": 12,
}


def _normalizar_meses_es(valor: str) -> str:
    """Convierte '24-dic-2025' o '3/set/2025' a formato numérico."""
    def reemplazo(coincidencia: re.Match[str]) -> str:
        mes = _MESES_ES.get(
            quitar_acentos(coincidencia.group(3)).lower()[:3]
        )
        if mes is None:
            return coincidencia.group(0)
        return (
            f"{coincidencia.group(1)}{coincidencia.group(2)}"
            f"{mes:02d}{coincidencia.group(4)}{coincidencia.group(5)}"
        )

    return re.sub(
        r"(\d{1,2})([-/.])([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{3,})\.?([-/.])(\d{2,4})",
        reemplazo,
        valor,
    )


def normalizar_fecha(
    valor: Any,
    anio_min: int = ANIO_FECHA_MIN,
    anio_max: int = ANIO_FECHA_MAX,
) -> tuple[str | None, str | None]:
    """Normaliza una fecha a AAAA-MM-DD y marca fechas imposibles sin inventar valores."""
    if es_vacio(valor):
        return (None, None)
    if isinstance(valor, (datetime, date, pd.Timestamp)):
        anio = valor.year
        formateada = valor.strftime("%Y-%m-%d")
        problema = None if anio_min <= anio <= anio_max else "fecha_imposible"
        return (formateada, problema)

    bruto = quitar_marca_inline(texto(valor))
    if es_vacio(bruto):
        return (None, None)
    bruto = _normalizar_meses_es(bruto)

    fecha_detectada: date | None = None
    coincidencia_iso = re.fullmatch(
        r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[ T].*)?",
        bruto,
    )
    coincidencia_latam = re.fullmatch(
        r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})(?:[ T].*)?",
        bruto,
    )
    if coincidencia_iso:
        anio, mes, dia = (int(coincidencia_iso.group(i)) for i in (1, 2, 3))
        try:
            fecha_detectada = date(anio, mes, dia)
        except ValueError:
            return (bruto, "fecha_imposible")
    elif coincidencia_latam:
        dia, mes, anio = (int(coincidencia_latam.group(i)) for i in (1, 2, 3))
        if anio < 100:
            anio += 2000
        try:
            fecha_detectada = date(anio, mes, dia)
        except ValueError:
            if mes > 12 and dia <= 12:
                try:
                    fecha_detectada = date(anio, dia, mes)
                except ValueError:
                    return (bruto, "fecha_imposible")
            else:
                return (bruto, "fecha_imposible")
    else:
        convertido = pd.to_datetime(bruto, dayfirst=True, errors="coerce")
        if pd.isna(convertido):
            return (bruto, "fecha_imposible")
        fecha_detectada = convertido.date()

    formateada = fecha_detectada.strftime("%Y-%m-%d")
    if not (anio_min <= fecha_detectada.year <= anio_max):
        return (formateada, "fecha_imposible")
    return (formateada, None)


def fecha_iso(valor: Any) -> str:
    normalizada, _ = normalizar_fecha(valor)
    if normalizada is None:
        return ""
    return normalizada


def normalizar_hora(valor: Any) -> tuple[str | None, str | None]:
    """Convierte horas a formato 24 h (HH:MM) y marca explícitamente falta de AM/PM."""
    if es_vacio(valor):
        return (None, None)
    if isinstance(valor, (datetime, pd.Timestamp)):
        hora, minuto = valor.hour, valor.minute
        etiqueta = f"{hora:02d}:{minuto:02d}"
        if 1 <= hora <= 12:
            return (etiqueta, "hora_sin_am_pm")
        return (etiqueta, None)
    if isinstance(valor, time):
        etiqueta = f"{valor.hour:02d}:{valor.minute:02d}"
        if 1 <= valor.hour <= 12:
            return (etiqueta, "hora_sin_am_pm")
        return (etiqueta, None)

    bruto = quitar_marca_inline(texto(valor)).strip().rstrip(".")
    if es_vacio(bruto):
        return (None, None)

    patron = re.fullmatch(
        r"(\d{1,2})(?:\s*[:.hH]\s*(\d{1,2})?)?\s*"
        r"(?:(a\.?\s*m\.?|p\.?\s*m\.?)|(hrs?|hs|h))?",
        bruto,
        flags=re.IGNORECASE,
    )
    if not patron and re.fullmatch(r"\d{3,4}", bruto):
        digitos = bruto.zfill(4)
        hora = int(digitos[:2])
        minuto = int(digitos[2:])
        if 0 <= hora <= 23 and 0 <= minuto <= 59:
            formateada = f"{hora:02d}:{minuto:02d}"
            return (
                (formateada, "hora_sin_am_pm")
                if 1 <= hora <= 12
                else (formateada, None)
            )
    if not patron:
        return (bruto, "hora_invalida")

    hora = int(patron.group(1))
    minuto_str = patron.group(2)
    meridiano = patron.group(3)
    sufijo_h = patron.group(4)
    if minuto_str is None and meridiano is None and sufijo_h is None:
        return (bruto, "hora_invalida")
    minuto = int(minuto_str) if minuto_str is not None else 0

    if minuto < 0 or minuto > 59 or hora < 0 or hora > 23:
        return (bruto, "hora_invalida")

    if meridiano:
        es_pm = meridiano.lower().startswith("p")
        if hora == 0:
            return (bruto, "hora_invalida")
        if hora > 12:
            if not es_pm:
                return (bruto, "hora_invalida")
            return (f"{hora:02d}:{minuto:02d}", None)
        if es_pm and hora < 12:
            hora += 12
        elif not es_pm and hora == 12:
            hora = 0
        return (f"{hora:02d}:{minuto:02d}", None)

    formateada = f"{hora:02d}:{minuto:02d}"
    if 1 <= hora <= 12:
        return (formateada, "hora_sin_am_pm")
    return (formateada, None)


def campo_canonico(encabezado: Any) -> str:
    bruto = str(encabezado).strip()
    sin_sufijo = re.sub(r"\.\d+$", "", bruto)
    clave = _clave_alias(bruto)
    if clave in _ALIAS_NORMALIZADOS:
        return _ALIAS_NORMALIZADOS[clave]
    if sin_sufijo != bruto:
        clave_base = _clave_alias(sin_sufijo)
        if clave_base in _ALIAS_NORMALIZADOS:
            return _ALIAS_NORMALIZADOS[clave_base]
    return bruto


def encabezado_excluible(encabezado: Any) -> bool:
    clave = normalizar(encabezado)
    if not clave or clave.startswith("unnamed:") or clave.startswith("sin nombre"):
        return True
    return any(indicador in clave for indicador in _COLUMNAS_LEGALES)


def contenido_legal(valor: str) -> bool:
    clave = normalizar(valor)
    frases = (
        "aviso legal", "terminos y condiciones", "todos los derechos reservados",
        "politica de privacidad", "proteccion de datos personales",
        "documento generado automaticamente por rp-tech",
    )
    return any(frase in clave for frase in frases)


def leer_exportacion(ruta: Path) -> list[tuple[str, pd.DataFrame]]:
    extension = ruta.suffix.lower()
    if extension == ".csv":
        return [("CSV", pd.read_csv(
            ruta, dtype=object, keep_default_na=False, encoding="utf-8-sig",
            sep=None, engine="python",
        ))]
    if extension not in {".xlsx", ".xls"}:
        raise ValueError("Formato no compatible. Use un archivo .xlsx, .xls o .csv.")
    hojas = pd.read_excel(ruta, sheet_name=None, dtype=object, keep_default_na=False)
    return list(hojas.items())


def _valor_ocr(valor: Any) -> Any:
    """Extrae el valor real de un campo OCR con metadatos de caja/confianza."""
    if isinstance(valor, dict) and "valor" in valor:
        return valor.get("valor")
    return valor


def _extraer_pares_bloque(
    bloque: Any,
    origen: str,
) -> list[tuple[str, Any, str]]:
    pares: list[tuple[str, Any, str]] = []
    if isinstance(bloque, dict):
        for clave, valor in bloque.items():
            pares.append((str(clave), _valor_ocr(valor), origen))
        return pares
    if isinstance(bloque, list):
        for elemento in bloque:
            if not isinstance(elemento, dict):
                continue
            clave = (
                elemento.get("campo")
                or elemento.get("etiqueta")
                or elemento.get("nombre")
                or elemento.get("key")
            )
            if clave is not None:
                pares.append((
                    str(clave),
                    _valor_ocr(elemento.get("valor", elemento.get("value"))),
                    origen,
                ))
        return pares
    return pares


def _parsear_json_si_aplica(valor: Any) -> Any:
    if not isinstance(valor, str):
        return valor
    limpio = valor.strip()
    if not limpio or limpio[0] not in "{[":
        return valor
    try:
        return json.loads(limpio)
    except json.JSONDecodeError:
        return valor


def _normalizar_registro_json(
    objeto: dict[str, Any],
    hoja: str,
    indice: int,
) -> dict[str, Any]:
    pares_raiz: list[tuple[str, Any, str]] = []
    pares_extraidos: list[tuple[str, Any, str]] = []
    id_externo = ""
    archivo_origen = ""
    for clave, valor in objeto.items():
        clave_norm = _clave_alias(str(clave))
        if clave_norm in {"campos", "campos extraidos"}:
            origen_bloque = "campos" if clave_norm == "campos" else "campos_extraidos"
            bloque = _parsear_json_si_aplica(valor)
            pares_extraidos.extend(_extraer_pares_bloque(bloque, origen_bloque))
        elif clave_norm == "id":
            if not es_vacio(valor):
                id_externo = texto(valor)
        elif clave_norm in {"aviso sintetico", "aviso", "sintetico", "esquema version"}:
            continue
        else:
            if clave_norm in {"archivo", "archivo origen"} and not es_vacio(valor):
                archivo_origen = texto(valor)
            pares_raiz.append((str(clave), valor, "raiz"))
    claves_raiz = {
        campo_canonico(encabezado)
        for encabezado, valor, _ in pares_raiz
        if not es_vacio(valor)
    }
    pares_extraidos = [
        par for par in pares_extraidos
        if campo_canonico(par[0]) not in claves_raiz
    ]
    return {
        "hoja": hoja,
        "indice": indice,
        "id_externo": id_externo,
        "archivo_origen": archivo_origen,
        "pares": pares_raiz + pares_extraidos,
    }


def _leer_csv_con_duplicados(ruta: Path) -> list[dict[str, Any]]:
    contenido = ruta.read_text(encoding="utf-8-sig")
    if not contenido.strip():
        return []
    muestra = "\n".join(contenido.splitlines()[:10])
    delimitador = ","
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t|")
        delimitador = dialecto.delimiter
    except csv.Error:
        if ";" in muestra and "," not in muestra:
            delimitador = ";"

    filas_csv = list(csv.reader(contenido.splitlines(), delimiter=delimitador))
    if not filas_csv:
        return []
    encabezados = filas_csv[0]
    registros: list[dict[str, Any]] = []
    for numero_fila, fila in enumerate(filas_csv[1:], start=2):
        if not any(celda.strip() for celda in fila):
            continue
        pares: list[tuple[str, Any, str]] = []
        id_externo = ""
        archivo_origen = ""
        for pos, encabezado in enumerate(encabezados):
            valor = fila[pos] if pos < len(fila) else ""
            clave_norm = _clave_alias(encabezado)
            if clave_norm in {"campos", "campos extraidos"}:
                origen_bloque = "campos" if clave_norm == "campos" else "campos_extraidos"
                bloque = _parsear_json_si_aplica(valor)
                if isinstance(bloque, (dict, list)):
                    pares.extend(_extraer_pares_bloque(bloque, origen_bloque))
                    continue
            if clave_norm == "id" and not es_vacio(valor):
                id_externo = texto(valor)
                continue
            if clave_norm in {"archivo", "archivo origen"} and not es_vacio(valor):
                archivo_origen = texto(valor)
            pares.append((encabezado, valor, "columna"))
        registros.append({
            "hoja": "CSV",
            "indice": numero_fila,
            "id_externo": id_externo,
            "archivo_origen": archivo_origen,
            "pares": pares,
        })
    return registros


def cargar_registros_exportacion(ruta: Path) -> list[dict[str, Any]]:
    """Carga reportes desde JSON, JSONL, CSV, XLSX o XLS en estructura uniforme."""
    extension = ruta.suffix.lower()
    if extension == ".json":
        bruto = json.loads(ruta.read_text(encoding="utf-8-sig"))
        objetos: list[dict[str, Any]]
        if isinstance(bruto, list):
            objetos = [item for item in bruto if isinstance(item, dict)]
        elif isinstance(bruto, dict):
            lista_encontrada = None
            for clave in CLAVES_CONTENEDOR_JSON:
                if isinstance(bruto.get(clave), list):
                    lista_encontrada = bruto[clave]
                    break
            if lista_encontrada is not None:
                objetos = [item for item in lista_encontrada if isinstance(item, dict)]
            else:
                objetos = [bruto]
        else:
            raise ValueError("El archivo JSON debe contener una lista o un objeto de reportes.")
        return [
            _normalizar_registro_json(obj, "JSON", idx)
            for idx, obj in enumerate(objetos, start=1)
        ]

    if extension in {".jsonl", ".ndjson"}:
        registros_jsonl: list[dict[str, Any]] = []
        for numero_linea, linea in enumerate(
            ruta.read_text(encoding="utf-8-sig").splitlines(),
            start=1,
        ):
            if not linea.strip():
                continue
            try:
                objeto = json.loads(linea)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"JSON inválido en {ruta.name}, línea {numero_linea}: {error}"
                ) from error
            if not isinstance(objeto, dict):
                raise ValueError(
                    f"Cada línea de {ruta.name} debe ser un objeto JSON (línea {numero_linea})."
                )
            registros_jsonl.append(_normalizar_registro_json(objeto, "JSONL", numero_linea))
        return registros_jsonl

    if extension == ".csv":
        return _leer_csv_con_duplicados(ruta)

    if extension in {".xlsx", ".xls"}:
        hojas = leer_exportacion(ruta)
        registros_excel: list[dict[str, Any]] = []
        for nombre_hoja, tabla in hojas:
            for numero_fila, (_, fila) in enumerate(tabla.iterrows(), start=2):
                pares: list[tuple[str, Any, str]] = []
                id_externo = ""
                archivo_origen = ""
                for encabezado, valor in fila.items():
                    clave_norm = _clave_alias(str(encabezado))
                    if clave_norm in {"campos", "campos extraidos"}:
                        origen_bloque = (
                            "campos" if clave_norm == "campos" else "campos_extraidos"
                        )
                        bloque = _parsear_json_si_aplica(valor)
                        if isinstance(bloque, (dict, list)):
                            pares.extend(_extraer_pares_bloque(bloque, origen_bloque))
                            continue
                    if clave_norm == "id" and not es_vacio(valor):
                        id_externo = texto(valor)
                        continue
                    if clave_norm in {"archivo", "archivo origen"} and not es_vacio(valor):
                        archivo_origen = texto(valor)
                    pares.append((str(encabezado), valor, "columna"))
                registros_excel.append({
                    "hoja": nombre_hoja,
                    "indice": numero_fila,
                    "id_externo": id_externo,
                    "archivo_origen": archivo_origen,
                    "pares": pares,
                })
        return registros_excel

    raise ValueError(
        "Formato no compatible. Use un archivo .json, .jsonl, .csv, .xlsx o .xls."
    )


def leer_markdown(ruta: Path) -> list[tuple[str, str]]:
    campos: list[tuple[str, str]] = []
    actual: int | None = None
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        coincidencia = re.match(r"^- \*\*(.+?)\*\*: ?(.*)$", linea)
        if coincidencia:
            campos.append((coincidencia.group(1), coincidencia.group(2)))
            actual = len(campos) - 1
        elif actual is not None and linea.startswith("  "):
            etiqueta, valor = campos[actual]
            campos[actual] = (etiqueta, valor + "\n" + linea[2:])
    return campos


def renderizar_markdown(campos: list[tuple[str, str]]) -> str:
    lineas = ["# Reporte de servicio"]
    for etiqueta, valor in campos:
        lineas.append(f"- **{etiqueta}**: {valor.replace(chr(10), chr(10) + '  ')}")
    return "\n".join(lineas) + "\n"
