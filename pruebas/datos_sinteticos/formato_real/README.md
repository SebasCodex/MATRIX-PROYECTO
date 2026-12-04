# Fixture sintético de formato real (Sprint 2)

Todos los reportes, clientes, técnicos, series, teléfonos, correos y direcciones en esta carpeta son **100 % ficticios**. No provienen de exportaciones reales de RP-TECH ni SIREP.

## Archivos publicados (contrato base para T02, T03, T04 y T09)

- `sintetico_reportes.json`: 16 reportes sintéticos con la estructura real de exportación (`campos` + `campos_extraidos`).
- `sintetico_reportes.jsonl`: la misma muestra en formato JSON Lines (un objeto JSON por línea).
- `sintetico_reportes.csv`: representación tabular CSV con columnas `campos` y `campos_extraidos` serializadas como JSON.

## Casos límite incluidos

- Valores textuales `"null"`, `"NULL"`, `"None"`, `"NaN"`, `"\"null\""`, `" null "`, `"N/A"`, `"☐"` y campos con solo espacios (`"   "`).
- Horas con AM/PM explícito (incluyendo `12:00 a.m.` → `00:00` y `12:00 p.m.` / `12:45 p.m.` → `12:00` / `12:45`), horas 24 h inequívocas (`13:15`, `16:45`) y horas ambiguas sin AM/PM (`09:30`, `11:00`, `2:30`, `4:45`, `05:20`).
- Fechas imposibles: `2012-04-15`, `18/07/2016`, `2018-11-03`, `2028-02-20` y `2025-02-30`.
- Reporte sin fecha (`R-200009`).
- Reportes sin talonario (`R-200010` con `numero_reporte`, y `escaneo_sin_talonario_01` sin `numero_reporte` ni `talonario`).
- Campos repetidos entre `campos` y `campos_extraidos`: con valores distintos (`R-200012`) y con valor idéntico (`R-200013`).
- Campo nuevo no mapeado en `comun.ALIAS` (`voltaje_medido` en `R-200004`), conservado sin pérdida y reportado en `informe_calidad.py`.
- Nombres ficticios de técnicos y clientes dentro de texto libre (`procedimiento`, `conclusion`, `recomendaciones`) y variantes ortográficas de técnicos (`Adriana Sintética`, `ADRIANA SINTÉTICA`, `ADRIANA SINTÉTICA.`) para pruebas de T02 y T04.

## Códigos de problema emitidos por `scripts/limpieza.py` y `scripts/informe_calidad.py`

| Código | Significado |
|---|---|
| `fecha_imposible` | Fecha fuera de `2019–2026` o inexistente en el calendario (no se corrige ni se inventa) |
| `sin_fecha` | Reporte sin fecha registrada |
| `sin_talonario` | Reporte sin número de talonario |
| `hora_sin_am_pm` | Hora en rango 1–12 sin indicador AM/PM (`hora_llegada_sin_am_pm` / `hora_salida_sin_am_pm` en Markdown) |
| `hora_invalida` | Hora con formato o valor no interpretable |
| `campo_repetido` | Campo con contenido presente más de una vez en el mismo reporte |
| `campo_no_mapeado` | Campo con contenido sin alias en `comun.ALIAS` (conservado íntegramente) |
| `texto_null` | Texto `"null"` o equivalente limpiado a vacío real |
