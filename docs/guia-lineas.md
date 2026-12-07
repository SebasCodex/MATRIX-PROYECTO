# Guías de diagnóstico por línea

## Entradas y conteos

`scripts/guia_lineas.py` lee las páginas `falla-*.md` de ambas bóvedas,
`wiki-claude/` y `wiki-deepseek/`. Extrae solo afirmaciones estructuradas y
citadas bajo `## Evidencia`: síntoma, línea, causa, procedimiento, resultado y
repuestos. Une los reportes por ID, no suma dos veces las citas que aparecen en
ambas wikis y se detiene si Claude y DeepSeek discrepan para el mismo reporte y
campo. `fuentes/` se usa para comprobar que cada ID citado existe; no es la fuente
de los conteos.

El script rechaza wikis o páginas marcadas como simuladas. El piloto local está
marcado así y no sirve para afirmar frecuencias reales. La ingesta debe conservar
los campos estructurados de cada reporte en las páginas de falla; no se infiere
la línea desde el nombre del equipo ni se inventan síntomas para completar guías.

`contar_datos()` produce los conteos e IDs de cita de forma determinista. La
frecuencia se clasifica por cantidad de reportes distintos: `frecuente` desde 3
(umbral ya definido en `config/esquema_wiki.json`), `ocasional` con 2 y `raro`
con 1. `nivel_conocimiento: frecuente` es un metadato técnico provisional,
pendiente de validación, distinto de esa clasificación estadística. Causas,
pasos y repuestos se ordenan por cantidad descendente y desempate normalizado.

El nivel de un paso se calcula usando el campo explícito `Resultado` de los
reportes que citan ese procedimiento. Solo se clasifica como funcionó/no
funcionó cuando el resultado lo declara explícitamente. Cada afirmación renderizada
debe incluir cantidad de casos y citas existentes bajo `fuentes/`; el script no
realiza llamadas a IA. `validar_redaccion_con_evidencia()` rechaza cantidades
ausentes, citas ausentes y citas fuera del conjunto de fuentes.

## Generación

Las plantillas por línea están en `plantillas/guias/`: DTF, sublimación, UV,
ecosolvente y láser. `plantillas/guia-linea.md` conserva la estructura genérica.
Para generar las cinco páginas desde las dos wikis:

```sh
python scripts/guia_lineas.py \
  --wiki-claude wiki-claude \
  --wiki-deepseek wiki-deepseek \
  --fuentes fuentes \
  --salida wiki-claude/guias-lineas
```

El programa escribe una guía por línea más un índice. Exige al menos cinco
síntomas distintos con evidencia por línea; si falta el umbral, deja el resultado
parcial, enumera las líneas insuficientes y termina con código distinto de cero.
Los conteos y archivos deben ser idénticos al repetirlo con las mismas wikis y
fuentes.

## Verificación antes de generar y entregar

Revisar cada wiki por separado. El verificador devuelve código distinto de cero
si detecta enlaces rotos, citas inexistentes, páginas huérfanas, colisiones o
mapeos canónicos inválidos:

```sh
python scripts/verificar_wiki.py \
  --wiki wiki-claude \
  --fuentes fuentes \
  --catalogo-motivos config/catalogos/motivos.json \
  --informe docs/revision/wiki-claude.md

python scripts/verificar_wiki.py \
  --wiki wiki-deepseek \
  --fuentes fuentes \
  --catalogo-motivos config/catalogos/motivos.json \
  --informe docs/revision/wiki-deepseek.md
```

La verificación estructural no sustituye la revisión técnica de las afirmaciones.
No se deben distribuir las guías hasta comprobar las citas contra las fichas y
completar la validación técnica.
