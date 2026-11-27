# MATRIX

Base de conocimiento técnica de GO Service LATAM construida a partir de reportes de
servicio exportados de RP-TECH.

## Preparación

Desde la raíz del proyecto, instale las dependencias:

```powershell
python -m pip install -r requirements.txt
```

`tiktoken` es opcional; sin él se estima el conteo con caracteres/4. Para archivos `.xls`
se incluye `xlrd`.

## Limpieza de exportaciones

Guarde la exportación en `raw/` (carpeta local ignorada por Git) y ejecute:

```powershell
python scripts/limpieza.py raw/exportacion.xlsx --salida limpio --max 100
python scripts/anonimizar.py
python scripts/verificar_anonimizacion.py
```

También se aceptan archivos `.xls` y `.csv`. La limpieza genera un Markdown por reporte,
con fecha ISO, sin campos vacíos, casillas vacías, texto legal ni pie de página. El
contenido técnico y la ortografía no se corrigen. El programa compara los campos con
contenido antes y después de escribirlos y falla indicando los reportes si detecta
pérdidas. Los alias de encabezados se pueden extender en `scripts/comun.py`, en el
diccionario `ALIAS`; se comparan sin distinguir acentos ni mayúsculas.

La anonimización transforma cliente, técnico y máquina a códigos persistentes; conserva
el modelo del equipo y el número de reporte, y elimina teléfono, contacto, dirección y
firma. La verificación busca los datos reales conocidos en `fuentes/` y en las carpetas
`wiki-*`; sale con código 1 si encuentra coincidencias. Para revertir un código solo cuando
está asociado al reporte indicado:

```powershell
python scripts/verificar_anonimizacion.py --revertir CLI-0003 R-001905
```

La reversión y los códigos solo funcionan en la máquina que conserva los archivos
privados. `limpio/` todavía contiene datos personales y no debe compartirse ni subirse a
Git. `raw/`, `limpio/`, `fuentes/`, `datos_privados/`, archivos `.env`, hojas de cálculo y
CSV también están excluidos por `.gitignore`.

## Pruebas sintéticas

Las pruebas generan sus propios reportes ficticios y no leen exportaciones reales:

```powershell
python -m unittest discover -s pruebas -v
```

Para generar manualmente 100 filas sintéticas:

```powershell
python pruebas/generar_datos_prueba.py --salida $env:TEMP\exportacion_sintetica.xlsx --cantidad 100
```

## Esquema para agentes

Las reglas de escritura, citas y privacidad están en `esquema/CLAUDE.md` y
`esquema/AGENTS.md`. Deben ser idénticos para que ambos perfiles reciban el mismo esquema.
Verifíquelo antes de una ingesta:

```powershell
python scripts/verificar_esquema.py
```

La ingesta debe recibir únicamente Markdown anonimizados de `fuentes/`; no debe leer
`raw/`, `limpio/` ni `datos_privados/`.

## Ingesta dual (modo simulado predeterminado)

Al recibir fuentes anonimizadas y su tabla local de códigos, el flujo determinista de
prueba se ejecuta con ambos perfiles, sin conexión ni claves:

```powershell
python scripts/ingesta.py --modo simulado --perfiles claude deepseek --lote 10 --max-reportes 5
```

El ejemplo limita el conjunto a cinco reportes para validar el esquema antes del piloto.
El proceso escribe `wiki-claude/`, `wiki-deepseek/` y `metricas/lotes.csv`. La versión se
marca `claude-sim` o `deepseek-sim`; tokens se estiman con caracteres/4 y costos se
calculan usando tarifas ilustrativas, no oficiales. Todas las páginas simuladas incluyen
`origen: simulado` y cada wiki tiene `SIMULADO.md`.

El modo real permanece bloqueado hasta disponer de claves, versión exacta de cada modelo y
tarifas verificadas oficialmente. Solo entonces, con autorización de Coordinación, se
configura `.env` a partir de `.env.example` y se ejecuta:

```powershell
python scripts/ingesta.py --modo real --perfiles claude deepseek --lote 10
```

El modo real comprueba el gasto máximo previsto de cada lote y se detiene antes de la API
si alcanzar ese lote podría llegar al 80% del límite. Ninguna clave debe pegarse en la
terminal compartida, documentación o control de versiones.

Para ejecutar el piloto simulado de 100 reportes, primero limpia y anonimiza la
exportación; después pasa solamente `fuentes/` al ingestor:

```powershell
python scripts/limpieza.py raw/exportacion.xlsx --salida limpio --max 100
python scripts/anonimizar.py
python scripts/verificar_anonimizacion.py
python scripts/ingesta.py --modo simulado --perfiles claude deepseek --lote 10
```

La corrida simulada registra cada lote en `metricas/lotes.csv`. No es una medición de
calidad, costo o velocidad de los proveedores reales.

## Revisión automática de wikis

Después de la ingesta, revise citas, enlaces internos, páginas huérfanas y cobertura de
causa y solución contra las fuentes anonimizadas:

```powershell
python scripts/verificar_wiki.py --wiki wiki-claude --fuentes fuentes --informe docs/entregas/revision-claude.md
python scripts/verificar_wiki.py --wiki wiki-deepseek --fuentes fuentes --informe docs/entregas/revision-deepseek.md
```

El verificador termina con código `1` si encuentra enlaces rotos, páginas factuales sin
citas, citas a reportes inexistentes o páginas huérfanas. La ausencia de una causa o de
procedimiento y conclusión se informa por separado y no se infiere de otros campos. Esta
comprobación automática no sustituye la revisión técnica de una persona.

## Banco de evaluación y consulta ciega

`pruebas/banco_preguntas.csv` contiene 30 filas vacías distribuidas en 12 de diagnóstico,
5 de frecuencia, 5 de historia de máquina, 4 de pendientes y 4 de repuestos. El técnico
debe completar las preguntas, respuestas esperadas y reportes de respaldo; no se deben
inventar preguntas ni respuestas para llenar la plantilla. Para frecuencias, use un campo
admitido (`motivo`, `causa`, `modelo` o `repuestos`), el valor exacto del campo y todos
los IDs de reportes coincidentes separados por punto y coma:

```powershell
python scripts/verificar_frecuencias.py --banco pruebas/banco_preguntas.csv --fuentes fuentes
```

La verificación cuenta cada reporte una vez por coincidencia exacta normalizada. Un banco
incompleto termina con código `2`; un conteo o respaldo incorrecto, con código `1`.

Para T08, cree una copia por perfil de `pruebas/respuestas_modelo_plantilla.csv` y
complétela con respuestas obtenidas de ambas wikis usando el mismo banco. MATRIX no
consulta modelos automáticamente en estos pasos. Prepare el orden ciego con:

```powershell
New-Item -ItemType Directory -Force resultados_privados | Out-Null
Copy-Item pruebas\respuestas_modelo_plantilla.csv resultados_privados\respuestas_claude.csv
Copy-Item pruebas\respuestas_modelo_plantilla.csv resultados_privados\respuestas_deepseek.csv
python scripts/preparar_consulta_ciega.py --claude resultados_privados/respuestas_claude.csv --deepseek resultados_privados/respuestas_deepseek.csv --fuentes fuentes
```

El script exige citas existentes, distribuye 15 respuestas de cada perfil en cada lado y
guarda la asignación solo en `datos_privados/asignacion_ciega.csv`. La hoja
`resultados_privados/presentacion_ciega.csv` omite las respuestas esperadas y contiene
campos para `Acierto`, `Sirve` o `No sirve`, más el conteo de afirmaciones inventadas que
debe ingresar el evaluador. Después de completar todas las calificaciones y conteos:

```powershell
python scripts/resumir_consulta_ciega.py --presentacion resultados_privados/presentacion_ciega.csv --clave datos_privados/asignacion_ciega.csv --fuentes fuentes
```

El resumen revela la asignación solo después de comprobar que toda la hoja fue calificada.
Las citas se validan mecánicamente contra los nombres de fuentes; determinar invenciones y
calidad requiere evaluación humana. Las entradas y salidas de la evaluación quedan en
carpetas locales ignoradas por Git. Sin preguntas del técnico, respuestas de los perfiles
y calificación humana no se pueden reportar resultados T08 ni recomendar un modelo.

## Privacidad y entrega

`datos_privados/tabla_codigos.csv` mantiene los códigos entre exportaciones y
`datos_privados/reportes_codigos.csv` permite la reversión por reporte. Son archivos
locales sensibles. La tabla de códigos se entrega a Coordinación por un canal autorizado y
nunca se sube a Git. No se deben incluir exportaciones reales, tablas de códigos ni datos
de clientes en las pruebas o en el control de versiones. La verificación no sustituye la
revisión de Coordinación ni detecta nombres que nunca aparecieron en campos conocidos.

El código de este proyecto fue generado con asistencia de inteligencia artificial.
