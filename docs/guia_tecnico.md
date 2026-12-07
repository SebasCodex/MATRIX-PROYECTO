# Guía para completar el banco de preguntas

Esta guía es para el técnico. Trabaje solo con el CSV local y fuentes anonimizadas.

## Completar la plantilla

Abra `pruebas/banco_preguntas.csv`. Complete exactamente:

| Categoría | Cantidad |
|---|---:|
| Diagnóstico | 12 |
| Frecuencia | 5 |
| Historia de máquina | 5 |
| Pendientes | 4 |
| Repuestos | 4 |

Para cada fila complete:

- `pregunta`: pregunta escrita por el técnico.
- `respuesta_esperada`: respuesta correcta basada en las fuentes.
- `reportes_respaldo`: números como `R-001905;R-001906`.
- `origen`: escriba `tecnico`.

Para las cinco preguntas de frecuencia complete también `campo_frecuencia`,
`valor_frecuencia` y `conteo_esperado`.

No deje celdas requeridas vacías y no invente reportes.

## Validar

```powershell
python scripts/validar_banco_tecnico.py --banco pruebas/banco_preguntas.csv --fuentes fuentes
```

El script termina con código 1 si faltan datos, las cuotas no cumplen, un respaldo no
existe o una frecuencia no coincide con las fuentes.
