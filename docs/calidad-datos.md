# Calidad de datos — MATRIX Sprint 2 (T01)

> **Estado de la fuente:** Al momento de esta entrega no existe todavía una exportación real de RP-TECH/SIREP en `raw/` dentro de este entorno local. Las cifras siguientes provienen de la ejecución verificada sobre el **fixture sintético de formato real** (`pruebas/datos_sinteticos/formato_real/sintetico_reportes.json`), equivalente bit a bit en `.jsonl` y `.csv`. Cuando Coordinación entregue la exportación real en `raw/`, este informe se recalcula ejecutando el comando de la última sección.

## Resumen de ejecución (fixture sintético de formato real)

- **Origen analizado**: `pruebas/datos_sinteticos/formato_real/sintetico_reportes.json`
- **Rango de años válido**: `2019–2026`
- **Reportes procesados**: `16` (1 archivo Markdown generado por reporte)
- **Campos con contenido**: `entrada=358`, `salida=358`, `perdidos=0`
- **Reportes sin alertas de calidad**: `3` (`R-200001`, `R-200002`, `R-200016`)
- **Reportes con al menos una alerta**: `13`
- **Valores textuales `null` convertidos a vacío real**: `13` (en `11` reportes)

## Conteo por tipo de problema

| Problema | Descripción | Reportes afectados | Ocurrencias | Números de reporte afectados |
|---|---|---:|---:|---|
| `fecha_imposible` | Fecha fuera de rango válido (`2019–2026`) o inexistente en el calendario | 5 | 5 | `R-200005`, `R-200006`, `R-200007`, `R-200008`, `R-200015` |
| `sin_fecha` | Reporte sin fecha registrada | 1 | 1 | `R-200009` |
| `sin_talonario` | Reporte sin número de talonario | 2 | 2 | `R-200010`, `escaneo_sin_talonario_01` |
| `hora_sin_am_pm` | Hora en rango 1–12 sin indicador AM/PM (ambigua) | 3 | 5 | `R-200003`, `R-200004`, `R-200014` |
| `hora_invalida` | Hora con formato o valor no interpretable | 0 | 0 | Ninguno |
| `campo_repetido` | Campo repetido con contenido en el mismo reporte | 2 | 2 | `R-200012`, `R-200013` |
| `campo_no_mapeado` | Campo con contenido sin alias en `comun.ALIAS` (conservado sin pérdida) | 1 | 1 | `R-200004` |
| `texto_null` | Valor textual `'null'` o equivalente convertido en vacío real | 11 | 13 | `R-200001`, `R-200002`, `R-200003`, `R-200004`, `R-200005`, `R-200008`, `R-200009`, `R-200010`, `R-200014`, `R-200015`, `escaneo_sin_talonario_01` |

## Detalle técnico por tipo de problema

Este documento no incluye nombres de clientes, técnicos ni datos personales; únicamente identificadores de reporte, nombres de campo y valores de fecha, hora o estructura.

### `fecha_imposible` (5 reportes, 5 ocurrencias)

No se corrige ni se inventa ninguna fecha; la decisión de corrección corresponde a Coordinación.

| Reporte | Campo | Valor registrado |
|---|---|---|
| `R-200005` | Fecha | `2012-04-15` |
| `R-200006` | Fecha | `2016-07-18` |
| `R-200007` | Fecha | `2018-11-03` |
| `R-200008` | Fecha | `2028-02-20` |
| `R-200015` | Fecha | `2025-02-30` |

### `sin_fecha` (1 reporte, 1 ocurrencia)

| Reporte | Campo | Detalle |
|---|---|---|
| `R-200009` | Fecha | `ausente o vacío` |

### `sin_talonario` (2 reportes, 2 ocurrencias)

| Reporte | Campo | Detalle |
|---|---|---|
| `R-200010` | Talonario | `ausente o vacío` |
| `escaneo_sin_talonario_01` | Talonario | `ausente o vacío` |

### `hora_sin_am_pm` (3 reportes, 5 ocurrencias)

Se formatea en 24 h (`HH:MM`) sin adivinar AM/PM y se marca explícitamente `[sin AM/PM]`.

| Reporte | Campo | Hora registrada |
|---|---|---|
| `R-200003` | Hora de llegada | `09:30` |
| `R-200003` | Hora de salida | `11:00` |
| `R-200004` | Hora de llegada | `02:30` |
| `R-200004` | Hora de salida | `04:45` |
| `R-200014` | Hora de salida | `05:20` |

### `campo_repetido` (2 reportes, 2 ocurrencias)

Cuando un campo se repite con valores distintos, ambos valores se conservan en el Markdown para evitar cualquier pérdida.

| Reporte | Campo | Detalle |
|---|---|---|
| `R-200012` | Motivo | `valores distintos` |
| `R-200013` | Equipo (modelo) | `valor idéntico` |

### `campo_no_mapeado` (1 reporte, 1 ocurrencia)

| Reporte | Campo | Detalle |
|---|---|---|
| `R-200004` | `voltaje_medido` | `sin alias (campos_extraidos)` |

### `texto_null` (11 reportes, 13 ocurrencias)

| Reporte | Campo | Texto original limpiado |
|---|---|---|
| `R-200001` | Pendiente | `null` |
| `R-200001` | Repuestos recomendados | `null` |
| `R-200002` | Pendiente | `None` |
| `R-200002` | Repuestos recomendados | `NULL` |
| `R-200003` | Observaciones | `null` |
| `R-200004` | Repuestos | `"null"` |
| `R-200005` | Repuestos | `null` |
| `R-200008` | Repuestos | `null` |
| `R-200009` | Fecha | `null` |
| `R-200010` | Talonario | `null` |
| `R-200014` | Repuestos recomendados | `NaN` |
| `R-200015` | Repuestos | `null` |
| `escaneo_sin_talonario_01` | Repuestos | `null` |

## Cómo regenerar con la exportación real local

Guarde la exportación aprobada en `raw/` (carpeta ignorada por Git) y ejecute:

```bash
python scripts/limpieza.py raw/exportacion_real.json --salida limpio
python scripts/informe_calidad.py raw/exportacion_real.json --salida resultados_privados/informe_calidad.md --json-salida resultados_privados/informe_calidad.json
```

También se admiten archivos `.jsonl`, `.csv`, `.xlsx` y `.xls`. Antes de actualizar `docs/calidad-datos.md` con los resultados reales, verifique que no exista ningún dato personal ni nombre de cliente o técnico en el informe generado.
