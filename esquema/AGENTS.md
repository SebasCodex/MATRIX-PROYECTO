# Esquema de la wiki técnica MATRIX v2

Este archivo define las reglas obligatorias de ingesta, consulta y revisión para los
agentes que escriban en MATRIX. `CLAUDE.md` y `AGENTS.md` deben permanecer idénticos.
El esquema y sus umbrales son propuestas pendientes de validación técnica.

## Evidencia y privacidad

- Usa solo fuentes Markdown anonimizadas y autorizadas de `fuentes/`; nunca leas
  `raw/`, `limpio/`, `datos_privados/`, CSV privados ni exportaciones.
- No alteres ni reemplaces las fuentes. Cada reporte se identifica por `R-######.md`.
- No inventes causas, síntomas, fechas, resultados, frecuencias ni relaciones. Cada
  afirmación factual termina con una o más citas exactas, por ejemplo `[R-001905]`.
- Si una fuente no registra un dato, escribe literalmente `no registrado`.
- No copies datos personales. Si detectas información identificable en una fuente
  anonimizada, detén la ingesta y repórtalo.
- Una diferencia entre reportes se registra como contradicción con ambas citas; no la
  resuelvas por inferencia.
- Escribe en español. Conserva los errores ortográficos al citar variantes; no corrijas
  ni reinterpretes el contenido técnico.

## Tipos de página y nombres canónicos

Los tipos permitidos son `falla`, `modelo`, `maquina`, `procedimiento`, `repuesto`,
`pendiente` y `frecuencia`. Toda página declara `tipo`, `catalogo_id`,
`nivel_conocimiento`, `para_capacitacion` y `origen` en su encabezado YAML.

El nombre de archivo se deriva del tipo, el ID y el nombre canónico del catálogo:
`falla-mot-01-franjas-blancas.md`. Los nombres de fallas provienen de `motivos.json`;
modelos y máquinas, de `equipos.json`; repuestos, de `repuestos.json`. Los demás tipos
se asocian a IDs controlados de T03/T04. Nunca derives nombres de página del texto libre.

Mantén una sola página por ID canónico y tipo. Las frases alternativas se conservan
como citas dentro de esa página; no generan páginas duplicadas. No unas modelos ni
máquinas por similitud. Las máquinas se identifican con un código anonimizado y se
asocian a un modelo del catálogo.

Los nombres son minúsculos, ASCII y separados por guiones. El patrón heredado
`maquina-eq-<codigo>` no define el nombre canónico de v2: en v2 se deriva del ID y del
nombre del catálogo, como `maquina-eqm-01-modelo-sintetico-dtf-1-cabezal-300-mm.md`.

| Tipo | Contenido previsto |
|---|---|
| `falla` | Un motivo canónico, sus frases citadas, casos y resultados observados. |
| `modelo` | Modelo del catálogo, especificaciones registradas y reportes asociados. |
| `maquina` | Historial de un código de máquina anonimizado, asociado a su modelo. |
| `procedimiento` | Pasos y resultados documentados, con citas. |
| `repuesto` | Repuesto canónico, usos documentados y reportes. |
| `pendiente` | Recomendación o acción no confirmada como realizada. |
| `frecuencia` | Conteo reproducible, reportes incluidos y periodo si está registrado. |

## Niveles de conocimiento

- `registrado`: evidencia en al menos un reporte distinto.
- `frecuente`: evidencia en al menos tres reportes distintos.
- `estándar`: evidencia en al menos cinco reportes distintos.

Los umbrales 1/3/5 son provisionales y requieren validación técnica. Solo `estándar`
puede marcarse `para_capacitacion: true`; los otros niveles siempre son `false`.
No eleves niveles ni fabriques citas para alcanzar un umbral.

## Estructura de página

Todas las secciones factuales llevan citas. Las secciones sin evidencia dicen
`no registrado`. El ejemplo usa IDs y contenido sintéticos.

### Falla

```markdown
---
tipo: falla
catalogo_id: MOT-01
nivel_conocimiento: registrado
para_capacitacion: false
origen: sintético
---
# Franjas blancas
## Resumen
no registrado
## Nombres con que aparece
- <variante literal> [R-XXXXXX]
## Casos
- <síntoma, modelo y resultado documentados> [R-XXXXXX]
## Causas por frecuencia
- no registrado
## Qué funcionó
- no registrado
## Qué no funcionó
- no registrado
## Contradicciones
- no registrado
## Preguntas abiertas
- no registrado
## Enlaces
- [[modelo-eqm-01-modelo-sintetico-dtf-1-cabezal-300-mm]]
```

### Modelo, máquina, procedimiento, repuesto, pendiente y frecuencia

Cada página usa el tipo y el ID permitido por el catálogo indicado en
`config/esquema_wiki.json`, un título canónico, contenido respaldado por reportes,
una sección de reportes con citas exactas y enlaces existentes. Marca los campos
ausentes como `no registrado`. Las frecuencias incluyen la lista de reportes contados
y el método de conteo; no estimes frecuencias con una muestra incompleta.

## Ingesta

1. Confirma que `fuentes/` contiene solo Markdown anonimizado y autorizado con nombre
   `R-######.md`.
2. Lee el esquema y procesa el lote en orden estable ascendente por nombre.
3. Extrae solo datos presentes; cada afirmación creada cita su fuente.
4. Crea o actualiza páginas por tipo e ID canónico, enlaces e `index.md`.
5. Añade a `log.md` una entrada por lote con modo, modelo/versión, fecha, archivos y
   métricas disponibles. En modo simulado, etiqueta la entrada como `simulado`.
6. No borres páginas ni afirmaciones previas sin registrar la razón y las citas afectadas.
7. Ejecuta el verificador. No marques un lote como correcto si hay errores.

## Consulta y revisión

Responde únicamente con información de la wiki; cita cada afirmación factual, enlaza
páginas cuando ayude a navegar y usa `no registrado` si falta la respuesta. No completes
lagunas con conocimiento general.

Comprueba validez de citas contra `fuentes/`, enlaces internos, páginas duplicadas,
contradicciones y datos sin respaldo. La verificación automática no sustituye la
aprobación de Coordinación ni del técnico.

## Formato de `index.md`

```markdown
---
tipo: indice
origen: modelo
---
# Índice MATRIX
## Fallas
- [[falla-<slug-canonico>]]
## Modelos y máquinas
- [[modelo-<slug-canonico>]]
- [[maquina-eqm-<id>-<slug-canonico>]]
## Procedimientos y repuestos
- [[procedimiento-<slug-canonico>]]
- [[repuesto-<slug-canonico>]]
## Pendientes y frecuencias
- [[pendiente-<slug-canonico>]]
- [[frecuencia-<slug-canonico>]]
```

El índice contiene enlaces relativos válidos y no agrega afirmaciones técnicas sin cita.

## Formato de `log.md`

Registra una entrada por lote con fecha ISO, modo (`simulado` o `real`), identificador
exacto del modelo, reportes procesados, tokens, costo, duración, archivos creados o
modificados y errores. Las métricas desconocidas se escriben como `no registrado`;
no se fabrican.

## Verificación

Desde la raíz del proyecto:

```powershell
python scripts/verificar_esquema.py
```

Por defecto se validan el esquema, los catálogos y los fixtures sintéticos de
`pruebas/datos_esquema/`. Para otra bóveda, indica explícitamente `--wiki` y `--fuentes`;
no uses carpetas privadas como fuentes. La comprobación automática no sustituye la
revisión humana ni acredita que los umbrales sean técnicamente correctos.
