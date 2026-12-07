# Procedimiento T08 — consulta ciega

## Participantes

- **Técnico:** escribe las 30 preguntas y califica las respuestas.
- **Operador local:** genera las respuestas desde las wikis reales sin mostrar la clave.
- **Coordinación:** conserva los archivos privados y autoriza el uso de fuentes.

## Preparación

1. Complete y valide `pruebas/banco_preguntas.csv`.
2. Prepare dos CSV locales con encabezado `id,respuesta,modo,perfil`.
3. Use `modo=real`, `perfil=claude` y `perfil=deepseek`.
4. Incluya una respuesta por las 30 preguntas y cite `[R-######]` cuando corresponda.
5. No incluya nombres de proveedores dentro del texto de respuesta.

## Presentación ciega

```powershell
python scripts/preparar_consulta_ciega_real.py --banco pruebas/banco_preguntas.csv --claude respuestas_claude.csv --deepseek respuestas_deepseek.csv --fuentes fuentes
```

El script crea la presentación dentro de `resultados_privados/` y la clave dentro de
`datos_privados/`. No publica ni revela el perfil asignado.

## Calificación humana

El técnico completa solamente la presentación:

- `Acierto / Sirve / No sirve`
- `afirmaciones_inventadas_A/B`
- `citas_correctas_A/B`
- `citas_incorrectas_A/B`
- Comentario opcional

No se permite aceptar una hoja incompleta. La calificación, las citas correctas,
las citas incorrectas y las afirmaciones inventadas deben venir del técnico.

## Revelación y resumen

Solo después de completar las 30 filas:

```powershell
python scripts/resumir_consulta_ciega_real.py --presentacion resultados_privados/presentacion_real.csv --clave datos_privados/asignacion_real.csv --fuentes fuentes --salida resultados_privados/resumen_t08_real.md
```

El resumen revela la asignación únicamente después de validar todas las calificaciones
y conteos. El script no usa modelos ni genera respuestas.
