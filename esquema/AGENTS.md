# Esquema de la wiki técnica MATRIX

Este archivo define las reglas obligatorias de ingesta, consulta y revisión para cualquier
modelo o agente que escriba en MATRIX. `CLAUDE.md` y `AGENTS.md` deben permanecer idénticos.

## Reglas de evidencia y privacidad

- Usa exclusivamente archivos Markdown anonimizados de `fuentes/`; nunca `raw/`,
  `limpio/`, `datos_privados/`, archivos CSV privados ni exportaciones.
- No alteres ni reemplaces las fuentes. Cada reporte se identifica por el nombre
  `R-######.md`.
- No inventes causas, síntomas, fechas, resultados, frecuencias ni relaciones. Cada
  afirmación factual termina con una o más citas exactas, por ejemplo `[R-001905]`.
- Si el reporte no contiene el dato, escribe literalmente `no registrado`.
- Escribe todo el contenido de la wiki en español. Usa enlaces `[[nombre-de-pagina]]`
  para relacionar páginas existentes o que se crearán en el mismo lote.
- Conserva los errores ortográficos del reporte cuando se reproduzcan como nombres
  alternativos. No corrijas ni reinterpretes el contenido técnico.
- Una diferencia entre reportes se registra como contradicción con ambas citas; no la
  resuelvas por inferencia.
- No copies datos personales. Si aparece información identificable en una fuente
  anonimizada, detén la ingesta y repórtalo.

## Tipos de página y nombres

Usa nombres de archivo en minúsculas, ASCII, sin espacios, con guiones. Mantén un nombre
estable para cada entidad normalizada y enlaza las variantes a la página canónica.

| Tipo | Nombre de archivo | Contenido |
|---|---|---|
| Falla o síntoma | `falla-<slug>.md` | Síntoma observado, casos, causas registradas y resolución. |
| Modelo de equipo | `modelo-<slug>.md` | Modelo literal, reportes asociados y procedimientos citados. |
| Máquina por código EQ | `maquina-eq-####-##.md` | Código EQ, modelo conservado e historial citado. |
| Procedimiento | `procedimiento-<slug>.md` | Pasos documentados, resultados y reportes de respaldo. |
| Repuesto | `repuesto-<slug>.md` | Nombre literal, usos documentados y reportes. |
| Pendiente | `pendiente-<slug>.md` | Recomendación o acción no confirmada como realizada. |
| Frecuencia | `frecuencia-<slug>.md` | Conteo verificable, periodo si está registrado y reportes. |

No unas modelos distintos ni máquinas distintas por similitud de texto. Usa el código EQ
como identificador de máquina.

## Plantillas

Todas las secciones factuales llevan citas. Las secciones sin evidencia dicen `no
registrado`.

### Falla o síntoma

```markdown
---
tipo: falla
origen: modelo
---
# Falla: <nombre canónico>
## Resumen
<resumen respaldado por citas o «no registrado»>
## Nombres con que aparece
- <variante literal> [R-XXXXXX]
## Casos
- <síntoma, modelo y resultado; no agregar datos no registrados> [R-XXXXXX]
## Causas por frecuencia
- <causa>: <conteo calculado> reportes [R-XXXXXX]
## Qué funcionó
- <acción y resultado> [R-XXXXXX]
## Qué no funcionó
- <acción y resultado> [R-XXXXXX]
## Contradicciones
- <versiones incompatibles y sus citas, o «no registrado»>
## Preguntas abiertas
- <dato no resuelto, o «no registrado»>
## Enlaces
- [[modelo-<slug>]]
```

### Modelo, máquina, procedimiento, repuesto, pendiente y frecuencia

Cada página incluye `tipo` y `origen: modelo` en YAML, título, descripción basada en
reportes, una sección `Reportes` con citas exactas, enlaces `[[...]]` y campos no presentes
marcados como `no registrado`. Las frecuencias incluyen la lista de reportes contados y el
método de conteo; no estimes frecuencia a partir de una muestra incompleta.

## Ingesta

1. Verifica que `fuentes/` contiene solo Markdown anonimizados con nombre `R-######.md`.
2. Lee este esquema y el lote en orden estable ascendente por nombre de archivo.
3. Extrae solo campos presentes; cada afirmación creada debe citar el reporte de origen.
4. Crea o actualiza las páginas por tipo, sus enlaces y `index.md`.
5. Añade a `log.md` una entrada por lote con modo, modelo/versión, fecha, archivos y
   métricas disponibles. En modo simulado, etiqueta cada entrada como `simulado`.
6. No borres páginas ni afirmaciones previas sin registrar la razón y las citas afectadas.
7. Ejecuta el verificador de wiki; no marques un lote como correcto si hay errores.

## Consulta

Responde únicamente con información de la wiki. Añade citas a cada afirmación factual,
usa enlaces `[[...]]` cuando ayuden a navegar y escribe `no registrado` si falta la
respuesta. No completes lagunas con conocimiento general.

## Revisión

Comprueba validez de citas contra `fuentes/`, enlaces internos, páginas huérfanas,
contradicciones y datos sin respaldo. La revisión automática no sustituye la aprobación
de Coordinación ni del técnico.

## Formato de `index.md`

```markdown
---
tipo: indice
origen: modelo
---
# Índice MATRIX
## Fallas
- [[falla-<slug>]]
## Modelos y máquinas
- [[modelo-<slug>]]
- [[maquina-eq-####-##]]
## Procedimientos y repuestos
- [[procedimiento-<slug>]]
- [[repuesto-<slug>]]
## Pendientes y frecuencias
- [[pendiente-<slug>]]
- [[frecuencia-<slug>]]
```

El índice contiene enlaces relativos válidos, sin afirmaciones técnicas no citadas.

## Formato de `log.md`

Una entrada por lote con fecha ISO, modo (`simulado` o `real`), identificador exacto del
modelo, reportes procesados, tokens, costo, duración, archivos creados/modificados y
errores. Las métricas desconocidas se escriben como `no registrado`; no se fabrican.
