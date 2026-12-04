# Cómo desbloquear y ejecutar el modo real

Esta guía no contiene claves ni tarifas oficiales. El modo real de llamadas a modelos permanece bloqueado hasta completar la importación real (T01), la anonimización de texto libre (T02) y la autorización de Coordinación.

## 1. Importación y diagnóstico de calidad local (T01)

Guarde la exportación real de RP-TECH o SIREP únicamente dentro de `raw/` (carpeta ignorada por Git). Formatos admitidos: `.json`, `.jsonl`, `.csv`, `.xlsx` y `.xls`, incluyendo bloques `campos` y `campos_extraidos`.

```bash
python scripts/limpieza.py raw/exportacion_real.json --salida limpio
python scripts/informe_calidad.py raw/exportacion_real.json --salida resultados_privados/informe_calidad.md --json-salida resultados_privados/informe_calidad.json
```

Reglas aplicadas automáticamente durante la importación:

- Valores textuales `"null"`, `"NULL"`, `"None"`, `"NaN"`, `"-"`, `"N/A"`, casillas vacías y cadenas con solo espacios se convierten en vacío real y no se escriben.
- Las horas se normalizan a formato 24 h (`HH:MM`). Si una hora está en rango 1–12 sin AM/PM, se marca explícitamente `[sin AM/PM]` sin adivinar.
- Las fechas válidas se normalizan a `AAAA-MM-DD`. Las fechas fuera de `2019–2026` o inexistentes en calendario se marcan como `[fecha imposible]` sin corregirse ni inventarse.
- Los reportes sin fecha (`sin_fecha`) o sin talonario (`sin_talonario`) se marcan explícitamente en `Marcas de calidad` sin inventar valores.
- Los campos repetidos con valores distintos y los campos nuevos sin alias en `scripts/comun.py` se conservan íntegramente y quedan registrados en el informe de calidad.
- El proceso compara campos con contenido antes y después de escribir cada Markdown y termina con código `1` nombrando el reporte si detecta cualquier pérdida.

> **Privacidad obligatoria:** `raw/`, `limpio/`, `fuentes/`, `datos_privados/` y `resultados_privados/` nunca deben entrar al staging ni al historial de Git.

## 2. Gate de privacidad antes de llamar a modelos (T02)

Ninguna llamada a API de modelo puede ejecutarse hasta anonimizar tanto campos estructurados como texto libre (`procedimiento`, `conclusión`, `recomendaciones`) y confirmar `0 coincidencias` con `scripts/verificar_anonimizacion.py` sobre `fuentes/` y `wiki-*`.

## 3. Variables necesarias para modelos

Copie `.env.example` a `.env` y complete solo localmente:

- `ANTHROPIC_API_KEY`
- `DEEPSEEK_API_KEY`
- `MODELO_CLAUDE`
- `MODELO_DEEPSEEK`
- `LIMITE_CLAUDE_USD=25` (o el techo autorizado por Coordinación para el piloto de Sprint 2, hasta USD 80)
- `LIMITE_DEEPSEEK_USD=10` (o el techo autorizado por Coordinación para el piloto de Sprint 2, hasta USD 15)
- `MATRIX_MODO=real`

No confirme `.env`, no lo imprima y no lo envíe a un modelo.

## 4. Antes de ejecutar llamadas a modelos

Coordinación debe autorizar las claves, verificar las páginas oficiales de tarifas y
anotar la versión exacta que devuelve cada proveedor. Esa versión debe quedar en
`metricas/lotes.csv` como `modelo`, sin abreviar ni tomarla de nombres comerciales.

## 5. Límites y parada

- En Sprint 1 el límite base fue USD 25 para Claude y USD 10 para DeepSeek; en Sprint 2 el piloto tiene techo duro de proyección de USD 80 (Claude) / USD 15 (DeepSeek) previa estimación con 5 reportes.
- El script debe detenerse antes de cruzar el 80% de cada límite configurado.
- Al llegar a 80%, Coordinación debe recibir un aviso y autorizar continuar.
- Cada lote debe registrar modelo exacto, entrada, salida, costo, tiempo, archivos y errores.

No se debe activar el modo real de modelos hasta disponer de datos reales, anonimización verificada en cero, claves, versiones, tarifas oficiales y autorización de Coordinación.
